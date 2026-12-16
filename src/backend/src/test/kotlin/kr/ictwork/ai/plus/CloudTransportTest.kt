package kr.ictwork.ai.plus

import com.fasterxml.jackson.databind.JsonNode
import com.fasterxml.jackson.module.kotlin.jacksonObjectMapper
import org.assertj.core.api.Assertions.assertThat
import org.junit.jupiter.api.Test
import org.junit.jupiter.api.assertThrows
import org.mockito.Mockito
import java.io.IOException
import java.net.http.HttpRequest
import java.net.http.HttpResponse
import java.net.http.HttpTimeoutException
import java.nio.ByteBuffer
import java.time.Duration
import java.util.concurrent.CompletableFuture
import java.util.concurrent.Flow

class CloudTransportTest {
    private val json = jacksonObjectMapper()
    private val fakeKey = "test-header-value"
    private val systemText = "사무 자료에서 항목을 선택하세요."
    private val userText = """{"원문":"회의실 예약 확인"}"""
    private val subject = mapOf("draft" to mapOf("type" to "string", "minLength" to 2, "maxLength" to 280))
    private val title = """{ "draft": "회의실 예약 확인" }"""
    private val stub = Stub()

    private class Stub : CloudTransport() {
        val requests = mutableListOf<HttpRequest>()
        var status = 200
        var reply = ""
        var failure: Exception? = null

        @Suppress("UNCHECKED_CAST")
        override fun send(request: HttpRequest): CompletableFuture<HttpResponse<String>> {
            requests.add(request)
            failure?.let { return CompletableFuture.failedFuture(it) }
            val response = Mockito.mock(HttpResponse::class.java) as HttpResponse<String>
            Mockito.`when`(response.statusCode()).thenReturn(status)
            Mockito.`when`(response.body()).thenReturn(reply)
            return CompletableFuture.completedFuture(response)
        }
    }

    private fun source(fields: Map<String, Any> = subject) = json.writeValueAsString(mapOf(
        "model" to "local-only-model", "options" to mapOf("seed" to 42), "think" to false,
        "messages" to listOf(
            mapOf("role" to "system", "content" to systemText),
            mapOf("role" to "user", "content" to userText),
        ),
        "format" to mapOf("type" to "object", "additionalProperties" to false,
            "properties" to fields, "required" to fields.keys.toList()),
    ))

    private fun sent(url: String, header: String, value: String): JsonNode {
        val request = stub.requests.single()
        assertThat(request.uri().toString()).isEqualTo(url)
        assertThat(request.method()).isEqualTo("POST")
        assertThat(request.timeout().get()).isEqualTo(Duration.ofSeconds(35))
        assertThat(request.headers().allValues(header)).containsExactly(value)
        assertThat(request.headers().allValues("Content-Type")).containsExactly("application/json")
        val reader = HttpResponse.BodySubscribers.ofString(Charsets.UTF_8)
        request.bodyPublisher().get().subscribe(object : Flow.Subscriber<ByteBuffer> {
            override fun onSubscribe(subscription: Flow.Subscription) = reader.onSubscribe(subscription)
            override fun onNext(item: ByteBuffer) = reader.onNext(listOf(item))
            override fun onError(error: Throwable) = reader.onError(error)
            override fun onComplete() = reader.onComplete()
        })
        val body = reader.body.toCompletableFuture().join()
        assertThat(body).doesNotContain(fakeKey, "local-only-model", "options", "minLength", "maxLength")
        return json.readTree(body)
    }

    private fun checkWrapper(result: String, expected: String) {
        val wrapped = json.readTree(result)
        assertThat(wrapped.path("done").booleanValue()).isTrue()
        assertThat(wrapped.path("done_reason").asText()).isEqualTo("stop")
        assertThat(wrapped.at("/message/content").textValue()).isEqualTo(expected)
    }

    @Test
    fun openAiUsesStrictResponsesAndDoesNotStorePrompts() {
        stub.reply = """{"status":"completed","output":[{"type":"reasoning"},{"type":"message",
            "status":"completed","content":[{"type":"output_text","text":${json.writeValueAsString(title)}}]}]}"""
        checkWrapper(stub.generate("OPENAI", "gpt-4.1-mini", fakeKey, source()), title)
        val body = sent("https://api.openai.com/v1/responses", "Authorization", "Bearer $fakeKey")
        assertThat(body.path("model").asText()).isEqualTo("gpt-4.1-mini")
        assertThat(body.path("store").asBoolean(true)).isFalse()
        assertThat(body.path("max_output_tokens").intValue()).isEqualTo(512)
        assertThat(body.path("instructions").asText()).isEqualTo(systemText)
        assertThat(body.path("input").asText()).isEqualTo(userText)
        assertThat(body.at("/text/format/type").asText()).isEqualTo("json_schema")
        assertThat(body.at("/text/format/strict").booleanValue()).isTrue()
        assertThat(body.at("/text/format/schema/properties/draft/type").asText()).isEqualTo("string")
        assertThat(body.at("/text/format/schema/additionalProperties").asBoolean(true)).isFalse()
    }

    @Test
    fun claudeUsesMessagesWithSeparateSystemAndPreservesStringEnums() {
        val fields = mapOf("s0" to mapOf("type" to "string", "enum" to listOf("TASK", "DECIDED", "OPEN")))
        val raw = """{"s0":"OPEN"}"""
        stub.reply = """{"stop_reason":"end_turn","content":[{"type":"thinking","thinking":"ignored"},
            {"type":"text","text":${json.writeValueAsString(raw)}}]}"""
        checkWrapper(stub.generate("ANTHROPIC", "claude-haiku-4-5", fakeKey, source(fields)), raw)
        val body = sent("https://api.anthropic.com/v1/messages", "x-api-key", fakeKey)
        assertThat(stub.requests.single().headers().allValues("anthropic-version")).containsExactly("2023-06-01")
        assertThat(body.path("model").asText()).isEqualTo("claude-haiku-4-5")
        assertThat(body.path("max_tokens").intValue()).isEqualTo(512)
        assertThat(body.path("system").asText()).isEqualTo(systemText)
        assertThat(body.path("messages").size()).isEqualTo(1)
        assertThat(body.at("/messages/0/role").asText()).isEqualTo("user")
        assertThat(body.at("/messages/0/content").asText()).isEqualTo(userText)
        assertThat(body.at("/output_config/format/type").asText()).isEqualTo("json_schema")
        assertThat(body.at("/output_config/format/schema/properties/s0/enum").map { it.asText() })
            .containsExactly("TASK", "DECIDED", "OPEN")
    }

    @Test
    fun geminiUsesKeyHeaderAndPreservesIntegerEnums() {
        val fields = mapOf(
            "pick" to mapOf("type" to "integer", "enum" to listOf(1, 2)),
            "check" to mapOf("type" to "integer", "enum" to listOf(1, 2, 3)),
        )
        val model = "gemini-3.1-flash-lite"
        val raw = """{"pick":2,"check":1}"""
        stub.reply = """{"candidates":[{"finishReason":"STOP","content":{"parts":[
            {"thought":true,"text":"ignored"},{"text":${json.writeValueAsString(raw)}}]}}]}"""
        checkWrapper(stub.generate("GEMINI", model, fakeKey, source(fields)), raw)
        val body = sent("https://generativelanguage.googleapis.com/v1beta/models/$model:generateContent",
            "x-goog-api-key", fakeKey)
        assertThat(body.at("/systemInstruction/parts/0/text").asText()).isEqualTo(systemText)
        assertThat(body.at("/contents/0/parts/0/text").asText()).isEqualTo(userText)
        assertThat(body.at("/generationConfig/maxOutputTokens").intValue()).isEqualTo(512)
        assertThat(body.at("/generationConfig/responseMimeType").asText()).isEqualTo("application/json")
        val schema = body.at("/generationConfig/responseJsonSchema")
        assertThat(schema.path("required").map { it.asText() }).containsExactly("pick", "check")
        assertThat(schema.at("/properties/pick/enum").map { it.intValue() }).containsExactly(1, 2)
        assertThat(schema.at("/properties/check/enum").map { it.intValue() }).containsExactly(1, 2, 3)
    }

    private fun fails(code: String, provider: String = "OPENAI", model: String = "custom_model-1.0",
                      key: String = fakeKey, body: String = source()) {
        val error = assertThrows<CloudFailure> { stub.generate(provider, model, key, body) }
        assertThat(error.code).isEqualTo(code)
        assertThat(error.message).isEqualTo(code)
        assertThat(error.cause).isNull()
    }

    @Test
    fun invalidInputsNeverReachTransport() {
        fails("MODEL", "OLLAMA")
        listOf("", ".", "..", "bad..name", "/models/name", "name?key=x", "bad:name", "bad%2Fname",
            "a".repeat(101), "bad\r\nheader").forEach { fails("MODEL", "GEMINI", model = it) }
        listOf("", "short", "a".repeat(513), "$fakeKey ", "$fakeKey\r\nheader").forEach { fails("AUTH", key = it) }
        fails("FORMAT", body = source().replace("\"system\"", "\"assistant\""))
        fails("FORMAT", body = source() + "{}")
        fails("FORMAT", body = "{}")
        assertThat(stub.requests).isEmpty()
    }

    @Test
    fun doesNotRetryOrRevealHttpAndNetworkErrors() {
        stub.reply = """{"error":{"message":"$fakeKey","details":[{"reason":"API_KEY_INVALID"}]}}"""
        val codes = mapOf(307 to "BLOCKED", 400 to "AUTH", 401 to "AUTH", 403 to "AUTH", 404 to "MODEL",
            408 to "TIMEOUT", 429 to "QUOTA", 503 to "NETWORK")
        codes.forEach { (status, code) ->
            stub.status = status
            fails(code, "GEMINI")
        }
        stub.failure = IOException(fakeKey)
        fails("NETWORK")
        stub.failure = HttpTimeoutException(fakeKey)
        fails("TIMEOUT")
        assertThat(stub.requests).hasSize(codes.size + 2)
    }

    @Test
    fun refusalsTruncationAndAmbiguousResultsNeverLookComplete() {
        stub.reply = """{"status":"completed","output":[{"type":"message","content":[{"type":"refusal"}]}]}"""
        fails("BLOCKED")
        stub.reply = """{"status":"incomplete","output":[{"type":"message","content":[{"type":"output_text","text":"{}"}]}]}"""
        fails("FORMAT")
        stub.reply = """{"stop_reason":"refusal","content":[]}"""
        fails("BLOCKED", "ANTHROPIC")
        stub.reply = """{"stop_reason":"max_tokens","content":[{"type":"text","text":"{}"}]}"""
        fails("FORMAT", "ANTHROPIC")
        stub.reply = """{"promptFeedback":{"blockReason":"SAFETY"}}"""
        fails("BLOCKED", "GEMINI")
        stub.reply = """{"candidates":[{"finishReason":"MAX_TOKENS"}]}"""
        fails("FORMAT", "GEMINI")
        stub.reply = """{"candidates":[{"finishReason":"STOP","content":{"parts":[{"text":"{}"},{"text":"{}"}]}}]}"""
        fails("FORMAT", "GEMINI")
        stub.reply = """{"status":"completed","status":"incomplete"}"""
        fails("FORMAT")
        stub.reply = " ".repeat(65_536) + """{"stop_reason":"end_turn","content":[{"type":"text","text":"{}"}]}"""
        fails("FORMAT", "ANTHROPIC")
        stub.reply = "bad response $fakeKey"
        fails("FORMAT")
    }
}
