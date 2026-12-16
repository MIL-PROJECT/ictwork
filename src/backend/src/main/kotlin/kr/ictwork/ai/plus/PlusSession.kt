package kr.ictwork.ai.plus

import kr.ictwork.admin.badRequest
import kr.ictwork.admin.conflict
import java.util.UUID
import javax.servlet.http.HttpSession
import javax.servlet.http.HttpSessionBindingEvent
import javax.servlet.http.HttpSessionBindingListener

// Do not serialize keys to disk or expose them in data class toString(), the DB or HTTP responses.
class KeyInput(val provider: String = "", val apiKey: String = "")
data class RatingInput(val runId: String = "", val rating: String = "")
data class ProviderView(val configured: List<String>, val used: Int, val limit: Int, val model: String)
data class FeedbackView(val total: Int, val useful: Int, val edit: Int, val unsuitable: Int)
data class Transmission(val ticket: String, val provider: String, val model: String, val payload: String, val expiresSeconds: Int)
class PlusSession private constructor(private val owner: String) : HttpSessionBindingListener {
    companion object {
        private const val NAME = "omnis.plus.private"
        private const val LIMIT = 12
        private const val TTL = 120
        val vendors = setOf("OPENAI", "ANTHROPIC", "GEMINI")
        fun of(session: HttpSession, login: String): PlusSession = synchronized(session) {
            (session.getAttribute(NAME) as? PlusSession)?.takeIf { it.owner == login }
                ?: PlusSession(login).also { session.setAttribute(NAME, it) }
        }
    }

    private data class History(val expires:Long,val value:OfficePlan)
    private val plans=linkedMapOf<String,History>()
    @Synchronized fun rememberPlan(id:String, plan:OfficePlan) {
        if (plans.size>=16) plans.remove(plans.keys.first())
        plans[id]=History(System.nanoTime()+900_000_000_000L,plan)
    }
    @Synchronized fun plan(id:String?):OfficePlan? {
        if(id.isNullOrEmpty()) return null
        plans.entries.removeIf { it.value.expires<=System.nanoTime() }
        return plans[id]?.value ?: throw conflict("PLUS_CONTEXT","이어갈 질문이 만료되었거나 다른 세션입니다. 새 대화로 시작하세요.")
    }
    private val keys = mutableMapOf<String, CharArray>()
    private var used = 0
    private data class Intent(val digest: String, val until: Long)
    private val pending = linkedMapOf<String, Intent>()
    private data class Verdict(val provider: String, val model: String, var rating: String? = null)
    private val results = linkedMapOf<String, Verdict>()
    @Synchronized override fun valueUnbound(event: HttpSessionBindingEvent) {
        keys.values.forEach { it.fill(' ') }
        keys.clear()
        pending.clear()
        results.clear()
        plans.clear()
    }
    @Synchronized fun status(local: String) = ProviderView(keys.keys.sorted(), used, LIMIT, local)
    @Synchronized fun setKey(input: KeyInput) {
        if (input.provider !in vendors) throw badRequest("PLUS_PROVIDER", "제공사를 선택하세요.")
        if (input.apiKey.isNotEmpty() && !Regex("[!-~]{10,512}").matches(input.apiKey))
            throw badRequest("PLUS_KEY", "공백 없는 API 키를 입력하세요.")
        pending.clear()
        keys.remove(input.provider)?.fill(' ')
        if (input.apiKey.isNotEmpty()) keys[input.provider] = input.apiKey.toCharArray()
    }
    private fun checkReady(provider: String) {
        if (provider !in keys) throw badRequest("PLUS_NO_KEY", "선택한 제공사의 API 키를 먼저 등록하세요.")
        if (used >= LIMIT) throw conflict("PLUS_LIMIT", "로그인 세션의 외부 호출 한도를 모두 사용했습니다.")
    }
    @Synchronized fun preview(input: PlusInput, digest: String, payload: String): Transmission {
        checkReady(input.provider)
        val ticket = UUID.randomUUID().toString()
        pending.entries.removeIf { it.value.until <= System.nanoTime() }
        if (pending.size >= 6) pending.remove(pending.keys.first())
        pending[ticket] = Intent(digest, System.nanoTime() + TTL * 1_000_000_000L)
        return Transmission(ticket, input.provider, input.model, payload, TTL)
    }
    @Synchronized fun consume(input: PlusInput, digest: String): String {
        checkReady(input.provider)
        val intent = pending.remove(input.ticket)
        if (intent == null || intent.until <= System.nanoTime() || intent.digest != digest)
            throw conflict("PLUS_CONFIRM", "전송 확인이 만료되었거나 내용이 바뀌었습니다. 다시 확인하세요.")
        used++
        return String(keys.getValue(input.provider))
    }
    @Synchronized fun remember(id: String, provider: String, model: String) {
        if (results.size >= 256) results.remove(results.keys.first())
        results[id] = Verdict(provider, model)
    }
    @Synchronized fun rate(input: RatingInput): FeedbackView {
        val v = results[input.runId] ?: throw badRequest("PLUS_RUN", "현재 세션의 결과가 아닙니다.")
        if (input.rating !in setOf("USEFUL", "EDIT", "UNSUITABLE")) throw badRequest("PLUS_RATING", "적합성 평가를 선택하세요.")
        v.rating = input.rating
        return feedback(v.provider, v.model)
    }
    @Synchronized fun feedback(provider: String, model: String): FeedbackView {
        val ratings = results.values.filter { it.provider == provider && it.model == model }.mapNotNull { it.rating }
        return FeedbackView(ratings.size, ratings.count { it == "USEFUL" }, ratings.count { it == "EDIT" }, ratings.count { it == "UNSUITABLE" })
    }
}
