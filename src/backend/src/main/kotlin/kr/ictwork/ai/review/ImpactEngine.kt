package kr.ictwork.ai.review

import com.fasterxml.jackson.core.JsonProcessingException
import com.fasterxml.jackson.databind.DeserializationFeature
import com.fasterxml.jackson.databind.JsonNode
import com.fasterxml.jackson.module.kotlin.jacksonObjectMapper
import org.springframework.beans.factory.annotation.Value
import org.springframework.stereotype.Service
import java.net.URI
import java.net.http.HttpClient
import java.net.http.HttpRequest
import java.net.http.HttpResponse
import java.net.http.HttpTimeoutException
import java.time.Duration
import java.util.concurrent.ExecutionException
import java.util.concurrent.TimeUnit
import java.util.concurrent.TimeoutException

data class ImpactResult(
    val decision: String,
    val quote: String,
    val impact: String,
    val questions: List<String>,
    val provider: String,
    val model: String,
    val fallback: Boolean,
    val errorCode: String?,
    val latencyMs: Long,
    val tokensIn: Int,
    val tokensOut: Int,
    val promptVersion: String,
)

@Service
class ImpactEngine(
    @Value("\${ictwork.review.port:12465}") private val port: Int,
    @Value("\${ictwork.review.model:qwen3:4b}") private val model: String,
) {
    private val json = jacksonObjectMapper()
        .enable(DeserializationFeature.FAIL_ON_TRAILING_TOKENS)
        .enable(DeserializationFeature.FAIL_ON_READING_DUP_TREE_KEY)

    private val client by lazy {
        HttpClient.newBuilder()
            .proxy(HttpClient.Builder.NO_PROXY)
            .followRedirects(HttpClient.Redirect.NEVER)
            .version(HttpClient.Version.HTTP_1_1)
            .connectTimeout(Duration.ofSeconds(2))
            .build()
    }

    /** 실험 재생과 실제 호출은 동일한 UTF-8 JSON을 사용한다. 업무 입력은 user 메시지에만 둔다. */
    fun requestBody(title: String, description: String, serviceImpact: String, variant: String): String {
        val input = mapOf("title" to title, "description" to description, "serviceImpact" to serviceImpact)
        return json.writeValueAsString(
            mapOf(
                "model" to model,
                "stream" to false,
                "think" to false,
                "messages" to listOf(
                    mapOf("role" to "system", "content" to ImpactEnginePrompt.system(variant)),
                    mapOf("role" to "user", "content" to json.writeValueAsString(input)),
                ),
                "format" to ImpactEnginePrompt.constrained(title, description, serviceImpact),
                "options" to mapOf("temperature" to 0, "seed" to 42, "num_predict" to 700),
            ),
        )
    }

    fun analyze(title: String, description: String, serviceImpact: String, variant: String = "A"): ImpactResult =
        analyzeWithin(title, description, serviceImpact, variant, Duration.ofSeconds(15))

    internal fun analyzeWithin(
        title: String, description: String, serviceImpact: String, variant: String, timeout: Duration,
    ): ImpactResult {
        val start = System.nanoTime()
        fun elapsed() = System.nanoTime() - start
        val inputs = listOf(serviceImpact, description, title)
        val validVariant = variant in ImpactEnginePrompt.variants
        val version = if (validVariant) "triage-v4-$variant" else "triage-v4-invalid"
        var tokensIn = 0
        var tokensOut = 0

        // 모델의 무효 응답이나 예외 본문은 복사하지 않는다. LOCAL은 우선순위를 확정하지 않는다.
        fun local(code: String): ImpactResult {
            val source = inputs.firstOrNull { it.isNotBlank() }.orEmpty().trim()
            val excerpt = source.take(ImpactEnginePrompt.QUOTE_LIMIT).dropLastWhile { it.isHighSurrogate() }
            return ImpactResult(
                "REVIEW", excerpt, "자동 분석을 완료하지 못했습니다. 원문을 확인하고 직접 판단해 주세요.",
                listOf("현재 이용할 수 없는 서비스와 영향을 받는 사용자 범위는 어떻게 되나요?"),
                "LOCAL", "local-review-v1", true, code, TimeUnit.NANOSECONDS.toMillis(elapsed()),
                tokensIn, tokensOut, version,
            )
        }

        if (inputs.all { it.isBlank() }) return local("EMPTY_INPUT")
        if (!validVariant) return local("INVALID_VARIANT")
        if (port !in 1..65535 || !model.matches(Regex("[a-zA-Z0-9_.:-]+")) || model.contains("cloud", true)) {
            return local("INVALID_CONFIG")
        }

        val request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:$port/api/chat"))
            .timeout(timeout)
            .header("Content-Type", "application/json")
            .POST(HttpRequest.BodyPublishers.ofString(requestBody(title, description, serviceImpact, variant)))
            .build()
        // HttpRequest의 시간 제한 외에 본문 수신 완료까지 전체 대기 시간도 제한한다. 재시도하지 않는다.
        val pending = client.sendAsync(request, HttpResponse.BodyHandlers.ofString(Charsets.UTF_8))
        val response = try {
            pending.get(timeout.toNanos() - elapsed(), TimeUnit.NANOSECONDS)
        } catch (_: TimeoutException) {
            pending.cancel(true)
            return local("TIMEOUT")
        } catch (_: InterruptedException) {
            pending.cancel(true)
            Thread.currentThread().interrupt()
            return local("INTERRUPTED")
        } catch (e: ExecutionException) {
            return local(if (e.cause is HttpTimeoutException) "TIMEOUT" else "UNAVAILABLE")
        }

        if (response.statusCode() != 200) return local("HTTP_${response.statusCode()}")
        val envelope = parse(response.body()) ?: return local("INVALID_JSON")
        // 무효 판정도 실제 생성 비용을 보존한다. 누락된 계수는 추정하지 않는다.
        val inputCount = count(envelope.path("prompt_eval_count"))
        val outputCount = count(envelope.path("eval_count"))
        tokensIn = inputCount ?: 0
        tokensOut = outputCount ?: 0
        if (envelope.hasNonNull("error")) return local("MODEL_ERROR")
        if (!envelope.path("done").booleanValue() ||
            (envelope.has("done_reason") && envelope.path("done_reason").textValue() != "stop")
        ) {
            return local("INCOMPLETE")
        }
        if (inputCount == null || outputCount == null) return local("MISSING_USAGE")
        val content = envelope.path("message").path("content").textValue() ?: return local("INVALID_RESPONSE")
        val result = parse(content) ?: return local("INVALID_JSON")
        if (result.fieldNames().asSequence().toSet() != ImpactEnginePrompt.fields) return local("INVALID_SCHEMA")
        val decision = result.path("decision").textValue() ?: return local("INVALID_SCHEMA")
        if (decision !in ImpactEnginePrompt.decisions) return local("INVALID_SCHEMA")
        val quote = text(result.path("quote"), ImpactEnginePrompt.QUOTE_LIMIT) ?: return local("INVALID_SCHEMA")
        val impact = text(result.path("impact"), ImpactEnginePrompt.IMPACT_LIMIT) ?: return local("INVALID_SCHEMA")
        val questions = result.path("questions")
        if (!questions.isArray || questions.size() > ImpactEnginePrompt.MAX_QUESTIONS) return local("INVALID_SCHEMA")
        val items = questions.map { text(it, ImpactEnginePrompt.QUESTION_LIMIT) ?: return local("INVALID_SCHEMA") }
        if (inputs.none { it.contains(quote) }) return local("QUOTE_MISMATCH")
        if (decision == "REVIEW" && items.isEmpty()) return local("MISSING_QUESTION")
        return ImpactResult(
            decision, quote, impact, items, "OLLAMA", model, false, null,
            TimeUnit.NANOSECONDS.toMillis(elapsed()), tokensIn, tokensOut, version,
        )
    }

    private fun parse(raw: String): JsonNode? = try {
        json.readTree(raw)?.takeUnless { it.isMissingNode }
    } catch (_: JsonProcessingException) {
        null
    }

    private fun count(node: JsonNode): Int? =
        node.takeIf { it.isIntegralNumber && it.canConvertToInt() && it.intValue() >= 0 }?.intValue()

    private fun text(node: JsonNode, limit: Int): String? =
        node.textValue()?.takeIf { it.isNotBlank() && it.codePointCount(0, it.length) <= limit }
}
