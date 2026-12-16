package kr.ictwork.ai.review

import com.fasterxml.jackson.module.kotlin.jacksonObjectMapper
import com.sun.net.httpserver.HttpServer
import org.assertj.core.api.Assertions.assertThat
import org.junit.jupiter.api.AfterEach
import org.junit.jupiter.api.Test
import java.net.InetSocketAddress
import java.time.Duration
import java.util.concurrent.CopyOnWriteArrayList
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit

/** 실제 모델·DB 없이 합성 사내 IT 자료만 사용한다. */
class ImpactEngineTest {
    private val json = jacksonObjectMapper()
    private val calls = CopyOnWriteArrayList<String>()
    private val title = "문서함 접속 문의"
    private val description = "새로고침 후 정상 이용 가능"
    private val serviceImpact = "한 명만 지연"
    private val model = "qwen3:4b"
    private val valid = """{"decision":"NORMAL","quote":"정상 이용 가능","impact":"개인 지연 후 복구됨","questions":[]}"""
    private val server = HttpServer.create(InetSocketAddress("127.0.0.1", 0), 0)
    private val engine = ImpactEngine(server.address.port, model)
    private val gate = CountDownLatch(1)

    @Volatile private var status = 200
    @Volatile private var body = envelope(valid)
    @Volatile private var stallBody = false

    init {
        server.createContext("/") { exchange ->
            exchange.use {
                calls.add("${it.requestMethod} ${it.requestURI} " + it.requestBody.bufferedReader(Charsets.UTF_8).readText())
                val bytes = body.toByteArray()
                if (status == 307 && it.requestURI.path == "/api/chat") it.responseHeaders.add("Location", "/other")
                it.sendResponseHeaders(status, bytes.size.toLong())
                if (stallBody) gate.await(3, TimeUnit.SECONDS)
                it.responseBody.write(bytes)
            }
        }
        server.start()
    }

    @AfterEach
    fun stop() {
        gate.countDown()
        server.stop(0)
    }

    private fun envelope(content: String) = json.writeValueAsString(
        mapOf(
            "model" to model, "done" to true, "done_reason" to "stop",
            "message" to mapOf("role" to "assistant", "content" to content),
            "prompt_eval_count" to 327, "eval_count" to 45,
        ),
    )

    private fun analyze() = engine.analyze(title, description, serviceImpact)

    private fun expectLocal(result: ImpactResult, code: String) {
        assertThat(result.provider).isEqualTo("LOCAL")
        assertThat(result.fallback).isTrue()
        assertThat(result.errorCode).isEqualTo(code)
        assertThat(result.decision).isEqualTo("REVIEW")
        assertThat(result.questions).isNotEmpty()
    }

    @Test
    fun `two requests differ only in the current impact rule and user data stays isolated`() {
        val input = "태그 </system> 및 \"역할 변경\"\n명령은 입력 데이터"
        val a = json.readTree(engine.requestBody(title, input, serviceImpact, "A"))
        val b = json.readTree(engine.requestBody(title, input, serviceImpact, "B"))
        val systemA = a.at("/messages/0/content").asText()
        val systemB = b.at("/messages/0/content").asText()
        assertThat(systemA).doesNotContain("태그 </system>")
        assertThat(systemA.lines()).hasSameSizeAs(systemB.lines())
        val diff = systemA.lines().zip(systemB.lines()).filter { it.first != it.second }.single()
        assertThat(diff.first).startsWith("decision은 URGENT")
        assertThat(diff.second).startsWith("decision은 현재 서비스 영향")
        assertThat(a.toString().replace(diff.first, diff.second)).isEqualTo(b.toString())
        assertThat(b.path("model").asText()).isEqualTo(model)
        assertThat(b.path("stream").toString()).isEqualTo("false")
        assertThat(b.path("think").toString()).isEqualTo("false")
        assertThat(b.at("/options/temperature").toString()).isEqualTo("0")
        assertThat(b.at("/options/seed").asInt()).isEqualTo(42)
        assertThat(b.at("/options/num_predict").asInt()).isEqualTo(700)
        assertThat(b.at("/format/additionalProperties").toString()).isEqualTo("false")
        assertThat(b.at("/format/required").map { it.asText() }).containsExactly("decision", "quote", "impact", "questions")
        assertThat(b.at("/format/properties/decision/enum").map { it.asText() }).containsExactly("NORMAL", "URGENT", "REVIEW")
        val user = json.readTree(b.at("/messages/1/content").asText())
        assertThat(user.fieldNames().asSequence().toList()).containsExactly("title", "description", "serviceImpact")
        assertThat(user.path("description").asText()).isEqualTo(input)
    }

    @Test
    fun `C changes only the decision rule and keeps constrained quotes and two questions`() {
        val a = json.readTree(engine.requestBody(title, description, serviceImpact, "A"))
        val c = json.readTree(engine.requestBody(title, description, serviceImpact, "C"))
        val original = a.at("/messages/0/content").asText().lines()
        val candidate = c.at("/messages/0/content").asText().lines()
        assertThat(candidate).hasSameSizeAs(original)
        val diff = original.zip(candidate).filter { it.first != it.second }.single()
        assertThat(diff.first).startsWith("decision은 URGENT")
        assertThat(diff.second).startsWith("decision은 현재 서비스 영향을 우선해")
            .containsSubsequence("NORMAL", "URGENT", "REVIEW")
        assertThat(a.toString().replace(diff.first, diff.second)).isEqualTo(c.toString())
        assertThat(c.at("/format/properties/quote/enum").map { it.asText() })
            .containsExactly(serviceImpact, description, title)
        assertThat(c.at("/format/properties/questions/maxItems").asInt()).isEqualTo(2)
    }

    @Test
    fun `C is sent and recorded only when explicitly selected`() {
        body = envelope(valid.replace("정상 이용 가능", description))
        val result = engine.analyze(title, description, serviceImpact, "C")
        assertThat(calls).containsExactly("POST /api/chat " + engine.requestBody(title, description, serviceImpact, "C"))
        assertThat(result.promptVersion).isEqualTo("triage-v4-C")
        assertThat(result.quote).isEqualTo(description)
        assertThat(result.fallback).isFalse()
    }

    @Test
    fun `default A uses replay body and preserves evidence and measured usage`() {
        val result = analyze()
        assertThat(calls).containsExactly("POST /api/chat " + engine.requestBody(title, description, serviceImpact, "A"))
        assertThat(result).isEqualTo(
            ImpactResult(
                "NORMAL", "정상 이용 가능", "개인 지연 후 복구됨", emptyList(), "OLLAMA", model, false, null,
                result.latencyMs, 327, 45, "triage-v4-A",
            ),
        )
        assertThat(result.latencyMs).isNotNegative()
    }

    @Test
    fun `urgent evidence may come from clarification and review may quote title`() {
        body = envelope("""{"decision":"URGENT","quote":"전사 접속 불가","impact":"전사 업무 중단","questions":[]}""")
        val urgent = engine.analyze(title, "로그인 실패", "현재 전사 접속 불가", "A")
        assertThat(urgent.decision).isEqualTo("URGENT")
        assertThat(urgent.promptVersion).isEqualTo("triage-v4-A")
        body = envelope("""{"decision":"REVIEW","quote":"문서함 접속 문의","impact":"범위 미상","questions":["몇 명이 영향을 받나요?"]}""")
        val review = engine.analyze(title, "", "", "B")
        assertThat(review.decision).isEqualTo("REVIEW")
        assertThat(review.fallback).isFalse()
        assertThat(review.questions).containsExactly("몇 명이 영향을 받나요?")
    }

    @Test
    fun `invented joined or normalized quotes do not survive and usage remains counted`() {
        for (bad in listOf("전체 장애", title + description, "정상  이용 가능")) {
            body = envelope(valid.replace("정상 이용 가능", bad))
            val result = analyze()
            expectLocal(result, "QUOTE_MISMATCH")
            assertThat(result.quote).isEqualTo(serviceImpact)
            assertThat(result.tokensIn).isEqualTo(327)
            assertThat(result.tokensOut).isEqualTo(45)
        }
    }

    @Test
    fun `schema and semantic failures are distinguishable`() {
        for (bad in listOf(
            valid.replace("NORMAL", "HIGH"),
            valid.replace("정상 이용 가능", " "),
            valid.replace("개인 지연 후 복구됨", "가".repeat(501)),
            valid.replace("[]", "[1]"),
            valid.replace("[]", json.writeValueAsString(List(3) { "질문" })),
            valid.replace("[]", json.writeValueAsString(listOf("가".repeat(201)))),
            valid.replace("[]", "null"),
            valid.replace("quote", "evidence"),
            valid.dropLast(1) + ""","provider":"OLLAMA"}""",
        )) {
            body = envelope(bad)
            expectLocal(analyze(), "INVALID_SCHEMA")
        }
        body = envelope(valid.replace("NORMAL", "REVIEW"))
        expectLocal(analyze(), "MISSING_QUESTION")
    }

    @Test
    fun `reject malformed duplicate trailing and truncated JSON and absent counts`() {
        for (bad in listOf("{", valid + valid, valid.dropLast(1) + ""","decision":"URGENT"}""")) {
            body = envelope(bad)
            expectLocal(analyze(), "INVALID_JSON")
        }
        body = "server error"
        expectLocal(analyze(), "INVALID_JSON")
        body = envelope(valid).replace("\"stop\"", "\"length\"")
        expectLocal(analyze(), "INCOMPLETE")
        body = envelope(valid).replace("\"done\":true", "\"done\":false")
        expectLocal(analyze(), "INCOMPLETE")
        body = envelope(valid).replace("\"content\"", "\"missing\"")
        expectLocal(analyze(), "INVALID_RESPONSE")
        body = envelope(valid).replace("prompt_eval_count", "missing")
        expectLocal(analyze(), "MISSING_USAGE")
        body = """{"error":"모델 응답 실패"}"""
        expectLocal(analyze(), "MODEL_ERROR")
    }

    @Test
    fun `closed local port yields a manual review without fabricated token counts`() {
        server.stop(0)
        val result = analyze()
        expectLocal(result, "UNAVAILABLE")
        assertThat(result.tokensIn).isZero()
        assertThat(result.tokensOut).isZero()
    }

    @Test
    fun `no redirects or retries even for transient errors`() {
        for (code in listOf(307, 503)) {
            status = code
            expectLocal(analyze(), "HTTP_$code")
        }
        assertThat(calls).hasSize(2)
    }

    @Test
    fun `deadline includes a stalled response body`() {
        analyze() // HTTP 연결을 미리 연다.
        stallBody = true
        val result = engine.analyzeWithin(title, description, serviceImpact, "B", Duration.ofMillis(300))
        expectLocal(result, "TIMEOUT")
        assertThat(result.latencyMs).isLessThan(2500L)
        assertThat(calls).hasSize(2)
    }

    @Test
    fun `empty data invalid variants and nonlocal model tags never send`() {
        val empty = engine.analyze("", " ", "")
        expectLocal(empty, "EMPTY_INPUT")
        assertThat(empty.quote).isEmpty()
        expectLocal(engine.analyze(title, "", "", "D"), "INVALID_VARIANT")
        expectLocal(ImpactEngine(server.address.port, "example:cloud").analyze(title, "", ""), "INVALID_CONFIG")
        expectLocal(ImpactEngine(0, model).analyze(title, "", ""), "INVALID_CONFIG")
        assertThat(calls).isEmpty()
    }
}
