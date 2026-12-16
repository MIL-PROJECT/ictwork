package kr.ictwork.ai.plus

import com.fasterxml.jackson.core.JsonProcessingException
import com.fasterxml.jackson.databind.DeserializationFeature
import com.fasterxml.jackson.databind.JsonNode
import com.fasterxml.jackson.databind.node.ObjectNode
import com.fasterxml.jackson.module.kotlin.jacksonObjectMapper
import org.springframework.stereotype.Service
import java.net.URI
import java.net.http.HttpClient
import java.net.http.HttpRequest
import java.net.http.HttpResponse
import java.net.http.HttpTimeoutException
import java.time.Duration
import java.util.concurrent.CompletableFuture
import java.util.concurrent.ExecutionException
import java.util.concurrent.TimeUnit
import java.util.concurrent.TimeoutException

// Never attach provider error text, request headers or a transport exception to a public failure.
class CloudFailure(val code: String) : RuntimeException(code)

data class ModelPage(val ids: List<String>, val partial: Boolean)

@Service
open class CloudTransport {
    private val json = jacksonObjectMapper()
        .enable(DeserializationFeature.FAIL_ON_TRAILING_TOKENS)
        .enable(DeserializationFeature.FAIL_ON_READING_DUP_TREE_KEY)
    private val timeout = Duration.ofSeconds(35)
    private val excluded = Regex("(^|[-.])(embed(ding)?|image|tts|realtime|audio|transcribe|live|moderation|computer-use|search-preview)([-.]|$)",RegexOption.IGNORE_CASE)
    private val modelId = Regex("[A-Za-z0-9][A-Za-z0-9_.-]{0,99}")
    private val client by lazy {
        HttpClient.newBuilder().proxy(HttpClient.Builder.NO_PROXY)
            .followRedirects(HttpClient.Redirect.NEVER)
            .connectTimeout(Duration.ofSeconds(5))
            .version(HttpClient.Version.HTTP_1_1).build()
    }

    fun validate(provider: String, model: String) {
        if (provider !in PlusSession.vendors ||
            !modelId.matches(model) || ".." in model
        ) throw CloudFailure("MODEL")
    }

    // One metadata request per approved action. Do not follow links in a model listing.
    fun catalog(provider: String, apiKey: String): ModelPage {
        if (apiKey.length !in 10..512 || apiKey.any { it.code !in 33..126 }) throw CloudFailure("AUTH")
        val builder = HttpRequest.newBuilder().timeout(timeout).GET()
        when (provider) {
            "OPENAI" -> builder.uri(URI.create("https://api.openai.com/v1/models"))
                .header("Authorization", "Bearer $apiKey")
            "ANTHROPIC" -> builder.uri(URI.create("https://api.anthropic.com/v1/models?limit=1000"))
                .header("x-api-key", apiKey).header("anthropic-version", "2023-06-01")
            "GEMINI" -> builder.uri(URI.create("https://generativelanguage.googleapis.com/v1beta/models?pageSize=1000"))
                .header("x-goog-api-key", apiKey)
            else -> throw CloudFailure("MODEL")
        }
        try {
            val response = exchange(builder.build(), System.nanoTime())
            if (response.body().length > 2_097_152) invalid()
            if (response.statusCode() != 200) throw httpFailure(response.statusCode(), response.body())
            val body = json.readTree(response.body())
            val gemini = provider == "GEMINI"
            val data = body?.path(if (gemini) "models" else "data") ?: invalid()
            if (body.hasNonNull("error") || !data.isArray) invalid()
            val ids = data.mapNotNull { item ->
                val methods = item.path("supportedGenerationMethods")
                if (gemini && methods.isArray && methods.none { it.textValue()=="generateContent" }) return@mapNotNull null
                val id = (if (gemini) item.path("name").textValue()?.removePrefix("models/")
                          else item.path("id").textValue()) ?: return@mapNotNull null
                if (!modelId.matches(id) || ".." in id || id.contains(apiKey) || id.startsWith("sk-")) return@mapNotNull null
                if (excluded.containsMatchIn(id)) return@mapNotNull null
                val matches = when (provider) {
                    "OPENAI" -> id.startsWith("gpt-") || Regex("o[1-9].*").matches(id) || id.startsWith("chatgpt-")
                    "ANTHROPIC" -> id.startsWith("claude-")
                    else -> id.startsWith("gemini-") || id.startsWith("gemma-")
                }
                id.takeIf { matches }
            }.distinct().sorted()
            if (data.size()>0 && data.none { it.path(if (gemini) "name" else "id").isTextual }) invalid()
            return ModelPage(ids.take(400), ids.size>400 || body.path("has_more").asBoolean() ||
                body.path("nextPageToken").asText("").isNotBlank())
        } catch (e: CloudFailure) { throw e }
          catch (_: JsonProcessingException) { throw CloudFailure("FORMAT") }
          catch (_: Exception) { throw CloudFailure("NETWORK") }
    }

    fun generate(provider: String, model: String, apiKey: String, ollamaBody: String): String {
        validate(provider, model)
        if (apiKey.length !in 10..512 || apiKey.any { it.code !in 33..126 }) throw CloudFailure("AUTH")
        val started = System.nanoTime()
        try {
            val request = request(provider, model, apiKey, json.readTree(ollamaBody))
            val response = exchange(request, started)
            if (response.body().length > 65_536) invalid()
            if (response.statusCode() != 200) throw httpFailure(response.statusCode(), response.body())
            val text = extract(provider, json.readTree(response.body()))
            // PlusWriter applies the same strict JSON, enum and source checks as for local drafts.
            return json.writeValueAsString(mapOf(
                "done" to true, "done_reason" to "stop", "message" to mapOf("content" to text),
            ))
        } catch (e: CloudFailure) {
            throw e
        } catch (_: JsonProcessingException) {
            throw CloudFailure("FORMAT")
        } catch (_: Exception) {
            throw CloudFailure("NETWORK")
        }
    }

    private fun request(provider: String, model: String, apiKey: String, source: JsonNode): HttpRequest {
        // Leave room for internal reasoning before the small JSON answer on newer families.
        val outputTokens = if (Regex("^(gpt-[56]|o[1-9]|claude-(fable|opus|sonnet|haiku)-5|gemini-4)").containsMatchIn(model)) 2048 else 512
        val messages = source.path("messages")
        if (!messages.isArray || messages.size() != 2 ||
            messages.at("/0/role").textValue() != "system" || messages.at("/1/role").textValue() != "user"
        ) invalid()
        val system = messages.at("/0/content").textValue()?.takeIf(String::isNotBlank) ?: invalid()
        val user = messages.at("/1/content").textValue()?.takeIf(String::isNotBlank) ?: invalid()
        val schema = source.path("format")
        val fields = schema.path("properties")
        if (schema.path("type").textValue() != "object" || !fields.isObject || fields.isEmpty ||
            !schema.path("required").isArray || schema.path("additionalProperties").asBoolean(true)
        ) invalid()
        // PlusWriter produces flat schemas. Length bounds are enforced locally and unsupported by Claude.
        fields.forEach { (it as? ObjectNode ?: invalid()).retain("type", "enum") }
        val request = HttpRequest.newBuilder().timeout(timeout).header("Content-Type", "application/json")
        val body = when (provider) {
            "OPENAI" -> {
                request.uri(URI.create("https://api.openai.com/v1/responses"))
                    .header("Authorization", "Bearer $apiKey")
                mapOf(
                    "model" to model, "store" to false, "max_output_tokens" to outputTokens,
                    "instructions" to system, "input" to user,
                    "text" to mapOf("format" to mapOf(
                        "type" to "json_schema", "name" to "office_draft", "strict" to true, "schema" to schema,
                    )),
                )
            }
            "ANTHROPIC" -> {
                request.uri(URI.create("https://api.anthropic.com/v1/messages"))
                    .header("x-api-key", apiKey).header("anthropic-version", "2023-06-01")
                mapOf(
                    "model" to model, "max_tokens" to outputTokens, "system" to system,
                    "messages" to listOf(mapOf("role" to "user", "content" to user)),
                    "output_config" to mapOf("format" to mapOf("type" to "json_schema", "schema" to schema)),
                )
            }
            "GEMINI" -> {
                request.uri(URI.create("https://generativelanguage.googleapis.com/v1beta/models/$model:generateContent"))
                    .header("x-goog-api-key", apiKey)
                mapOf(
                    "systemInstruction" to mapOf("parts" to listOf(mapOf("text" to system))),
                    "contents" to listOf(mapOf("role" to "user", "parts" to listOf(mapOf("text" to user)))),
                    "generationConfig" to mapOf(
                        "maxOutputTokens" to outputTokens, "responseMimeType" to "application/json",
                        "responseJsonSchema" to schema,
                    ),
                )
            }
            else -> throw CloudFailure("MODEL")
        }
        return request.POST(HttpRequest.BodyPublishers.ofString(json.writeValueAsString(body))).build()
    }

    internal open fun send(request: HttpRequest): CompletableFuture<HttpResponse<String>> =
        client.sendAsync(request, HttpResponse.BodyHandlers.ofString(Charsets.UTF_8))

    private fun exchange(request: HttpRequest, started: Long): HttpResponse<String> {
        val pending = send(request)
        return try {
            // Bound the entire body read, even when the server has already returned headers.
            pending.get(timeout.toNanos() - (System.nanoTime() - started), TimeUnit.NANOSECONDS)
        } catch (_: TimeoutException) {
            pending.cancel(true)
            throw CloudFailure("TIMEOUT")
        } catch (_: InterruptedException) {
            pending.cancel(true)
            Thread.currentThread().interrupt()
            throw CloudFailure("NETWORK")
        } catch (e: ExecutionException) {
            throw CloudFailure(if (e.cause is HttpTimeoutException) "TIMEOUT" else "NETWORK")
        }
    }

    private fun httpFailure(status: Int, response: String): CloudFailure = CloudFailure(when (status) {
        in 300..399 -> "BLOCKED"
        401, 403 -> "AUTH"
        402, 429 -> "QUOTA"
        404 -> "MODEL"
        408, 504 -> "TIMEOUT"
        400, 422 -> {
            val error = runCatching { json.readTree(response).path("error") }.getOrNull() ?: json.createObjectNode()
            when {
                error.path("details").any { it.path("reason").asText() == "API_KEY_INVALID" } -> "AUTH"
                error.path("param").asText() == "model" || error.path("code").asText() == "model_not_found" -> "MODEL"
                else -> "FORMAT"
            }
        }
        else -> "NETWORK"
    })

    private fun extract(provider: String, response: JsonNode): String {
        if (!response.isObject || response.hasNonNull("error")) invalid()
        val block = when (provider) {
            "OPENAI" -> {
                if (response.at("/incomplete_details/reason").asText() == "content_filter") blocked()
                if (response.at("/incomplete_details/reason").asText()=="max_output_tokens") throw CloudFailure("TOKENS")
                if (response.path("status").asText() != "completed") invalid()
                val output = response.path("output")
                if (!output.isArray) invalid()
                val message = output.singleOrNull { it.path("type").asText() != "reasoning" } ?: invalid()
                if (message.path("type").asText() != "message" ||
                    message.path("status").asText("completed") != "completed"
                ) invalid()
                val content = message.path("content")
                if (content.any { it.path("type").asText() == "refusal" }) blocked()
                content.singleBlock("output_text")
            }
            "ANTHROPIC" -> {
                when (response.path("stop_reason").asText()) {
                    "refusal" -> blocked()
                    "end_turn" -> response.path("content").singleBlock("text", "thinking", "redacted_thinking")
                    else -> invalid()
                }
            }
            "GEMINI" -> {
                if (response.at("/promptFeedback/blockReason").isTextual) blocked()
                val candidates = response.path("candidates")
                if (!candidates.isArray || candidates.size() != 1) invalid()
                val candidate = candidates[0]
                when (candidate.path("finishReason").asText()) {
                    "STOP" -> Unit
                    "SAFETY", "BLOCKLIST", "PROHIBITED_CONTENT", "SPII", "RECITATION" -> blocked()
                    else -> invalid()
                }
                val parts = candidate.at("/content/parts")
                if (!parts.isArray) invalid()
                parts.singleOrNull { !it.path("thought").asBoolean(false) } ?: invalid()
            }
            else -> throw CloudFailure("MODEL")
        }
        return block.path("text").textValue()?.takeIf(String::isNotBlank) ?: invalid()
    }

    private fun JsonNode.singleBlock(type: String, vararg ignored: String): JsonNode {
        if (!isArray) invalid()
        val block = singleOrNull { it.path("type").asText() !in ignored } ?: invalid()
        if (block.path("type").asText() != type) invalid()
        return block
    }

    private fun invalid(): Nothing = throw CloudFailure("FORMAT")
    private fun blocked(): Nothing = throw CloudFailure("BLOCKED")
}
