package kr.ictwork.ai.plus

import com.fasterxml.jackson.databind.ObjectMapper
import com.fasterxml.jackson.databind.DeserializationFeature
import kr.ictwork.admin.badRequest
import kr.ictwork.admin.conflict
import kr.ictwork.ai.AiSettings
import org.slf4j.LoggerFactory
import org.springframework.beans.factory.annotation.Value
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty
import org.springframework.web.bind.annotation.*
import java.security.MessageDigest
import java.security.Principal
import java.util.UUID
import javax.servlet.http.HttpSession
import java.time.Duration
import java.util.concurrent.Semaphore
import javax.servlet.http.HttpServletResponse

data class ProbeInput(val provider: String="",val action: String="",val model: String="",val ticket: String="")
data class ProbeView(val provider: String,val model: String,val action: String,
    val preview: Transmission?=null, val elapsedMs: Long?=null, val models: ModelPage?=null)

data class PlusInput(val mode:String="",val text:String="",val focusId:Long?=null,
    val provider:String="OLLAMA", val model:String="", val ticket:String="")
data class PlusFact(val label:String,val value:String)
data class PlusSource(val title:String,val detail:String,val href:String)
data class PlusContext(val heading:String,val facts:List<PlusFact>,val sources:List<PlusSource>,val actions:List<String>)
data class PlusResult(val mode:String,val heading:String,val facts:List<PlusFact>,val sources:List<PlusSource>,val actions:List<String>,val draft:String,val provider:String,val model:String,val elapsedMs:Long,val warning:String?,val runId:String)

@RestController
@RequestMapping("/api/ai/plus")
@ConditionalOnProperty(name = ["ictwork.plus.enabled"], havingValue = "true")
class PlusController(
    private val settings: AiSettings,
    private val context: PlusContextService,
    private val catalog: PlusCatalog,
    private val questions: PlusQuestions,
    private val agent: OfficeAgent,
    private val cloud: CloudTransport,
    @Value("\${ictwork.plus.cloud-enabled:false}") private val cloudEnabled: Boolean,
    private val writer: PlusWriter,
    private val json: ObjectMapper,
    @Value("\${ictwork.review.model:qwen2.5:3b}") private val model: String,
) {
    private val strictJson = json.copy().enable(DeserializationFeature.FAIL_ON_TRAILING_TOKENS)
        .enable(DeserializationFeature.FAIL_ON_READING_DUP_TREE_KEY)
    private val log = LoggerFactory.getLogger(javaClass)
    private val sources = setOf("TODAY", "APPROVAL", "SCHEDULE", "PEOPLE", "ASSET", "DOCS", "OPS", "DIAGRAM")
    private val writing = mapOf("WRITE" to "업무 요청서 초안", "MINUTES" to "회의 결정과 후속 작업", "REPLY" to "회신 초안")
    private val slot = Semaphore(1)
    // Keep at most 24 successful snippets, in memory only. Never cache user-authored text.
    private data class Cached(val until: Long, val draft: PlusDraft)
    private val drafts = linkedMapOf<String, Cached>()

    @GetMapping("/config")
    fun config() = mapOf("enabled" to settings.active, "model" to model)

    @GetMapping("/providers")
    fun providers(user: Principal, session: HttpSession) = PlusSession.of(session, user.name).status(model)

    @PostMapping("/key")
    fun key(user: Principal, session: HttpSession, @RequestBody input: KeyInput): ProviderView {
        settings.requireActive()
        if (input.apiKey.isNotEmpty()) checkExternal()
        return PlusSession.of(session, user.name).run { setKey(input); status(model) }
    }

    @PostMapping("/feedback")
    fun rate(user: Principal, session: HttpSession, @RequestBody input: RatingInput) =
        PlusSession.of(session, user.name).rate(input)

    @GetMapping("/feedback")
    fun feedback(user: Principal, session: HttpSession, @RequestParam provider: String, @RequestParam model: String) =
        PlusSession.of(session, user.name).feedback(provider, model)

    private fun checkExternal() {
        val global = settings.runtime?.value()
        if (!cloudEnabled || global?.provider != null &&
            (!global.externalAiEnabled || global.externalAiConsentAt.isNullOrBlank())) {
            throw conflict("PLUS_EXTERNAL_OFF", "외부 전송이 비활성 상태입니다. AI+ 실행 옵션과 관리자의 AI 설정을 확인하세요.")
        }
    }

    private class ShowPreview(val value: Transmission) : RuntimeException()

    private fun cloudError(e: CloudFailure): RuntimeException {
        val reason = when (e.code) {
            "AUTH" -> "API 키와 접근 권한을 확인하세요."
            "QUOTA" -> "제공사의 호출 한도나 잔액을 확인하세요."
            "MODEL" -> "모델 ID와 구조화 출력 지원 여부를 확인하세요."
            "BLOCKED" -> "제공사가 응답을 거부했습니다."
            "TOKENS" -> "응답이 토큰 한도에서 중단됐습니다."
            "FORMAT" -> "제공사 응답 형식을 확인할 수 없습니다."
            "TIMEOUT" -> "제공사 응답 시간이 초과됐습니다."
            else -> "제공사 연결에 실패했습니다."
        }
        return conflict("PLUS_API_" + e.code, reason + " 자동 재시도하지 않았습니다.")
    }

    /** No free text, source material, or endpoint is accepted here. Both external actions
     * use the same single-use, payload-bound consent and quota as normal generation. */
    @PostMapping("/diagnostics")
    fun diagnostics(principal: Principal, session: HttpSession, @RequestBody request: ProbeInput, response: HttpServletResponse): ProbeView {
        response.setHeader("Cache-Control", "no-store")
        settings.requireActive()
        val state = PlusSession.of(session, principal.name)
        val local = request.provider == "OLLAMA"
        val list = request.action == "LIST"
        if (request.action !in setOf("LIST","ECHO") || (local && (list || request.ticket.isNotEmpty()))) {
            throw badRequest("PLUS_CHECK", "지원하지 않는 연결 검사입니다.")
        }
        val id = when {
            local -> model
            list -> ""
            else -> request.model
        }
        val provider = request.provider
        val input = PlusInput("CHECK_" + request.action, provider = provider, model = id)
        val message = "Return the JSON object {\"status\":\"OK\"} only."
        val packet = json.writeValueAsString(mapOf(
            "model" to model, "stream" to false, "think" to false,
            "messages" to listOf(mapOf("role" to "system","content" to "Connection test."),
                mapOf("role" to "user","content" to message)),
            "format" to mapOf("type" to "object", "additionalProperties" to false, "required" to listOf("status"),
                "properties" to mapOf("status" to mapOf("type" to "string", "enum" to listOf("OK")))),
            "options" to mapOf("temperature" to 0, "num_predict" to 32)
        ))
        val digest = hash("probe-v1",principal.name,input,if(list) "GET_MODELS" else packet)
        if (!local) {
            checkExternal()
            if (provider !in PlusSession.vendors) throw badRequest("PLUS_PROVIDER", "외부 제공사를 확인하세요.")
            if (!list) try { cloud.validate(provider, id) }
            catch (_: CloudFailure) { throw badRequest("PLUS_MODEL", "모델 ID를 확인하세요.") }
            if (request.ticket.isEmpty()) {
                val preview = state.preview(input,digest,if (list) "GET models" else "Connection test.\n$message")
                return ProbeView(provider,id,request.action,preview=preview)
            }
        }
        if (!slot.tryAcquire()) throw conflict("PLUS_BUSY", "다른 요청이 진행 중입니다. 잠시 후 다시 시도하세요.")
        try {
            val start = System.nanoTime()
            val key = if (local) "" else state.consume(input.copy(ticket=request.ticket),digest)
            val models = if (list) cloud.catalog(provider,key) else null
            if (!list) {
                val packetOut = if (local) writer.localResponse(packet) else cloud.generate(provider,id,key,packet)
                if (!validEcho(packetOut)) throw CloudFailure("FORMAT")
            }
            val ms=(System.nanoTime()-start)/1_000_000
            return ProbeView(provider,id,request.action,elapsedMs=ms,models=models)
        } catch (e: CloudFailure) {
            throw cloudError(e)
        } catch (_: PlusWriter.LocalFailure) {
            throw conflict("PLUS_LOCAL_DOWN","로컬 모델에 연결하지 못했습니다. Ollama 실행 상태를 확인하세요.")
        } finally { slot.release() }
    }

    private fun validEcho(raw: String): Boolean = try {
        val reply = strictJson.readTree(raw)
        val text = reply.at("/message/content").textValue()
        reply.path("done").asBoolean(false) && !reply.hasNonNull("error") &&
            reply.path("done_reason").asText("stop")=="stop" && text!=null &&
            strictJson.readTree(text)==strictJson.createObjectNode().put("status","OK")
    } catch (_: Exception) { false }

    @PostMapping("/agent/preview")
    fun previewAgent(user:Principal, session:HttpSession, @RequestBody body:AgentInput, response:HttpServletResponse):Transmission {
        if(body.provider !in PlusSession.vendors) throw badRequest("PLUS_PROVIDER","외부 제공사를 선택하세요.")
        try { executeAgent(user,session,body.copy(ticket=""),response,true) }
        catch (e:ShowPreview) { return e.value }
        throw badRequest("PLUS_EMPTY","전송할 근거가 없습니다.")
    }

    @PostMapping("/agent")
    fun runAgent(user:Principal, session:HttpSession, @RequestBody body:AgentInput, response:HttpServletResponse) =
        executeAgent(user,session,body,response,false)

    private fun executeAgent(user:Principal,session:HttpSession,body:AgentInput,response:HttpServletResponse,preview:Boolean):OfficeAnswer {
        response.setHeader("Cache-Control","no-store")
        settings.requireActive()
        val started=System.nanoTime()
        val state=PlusSession.of(session,user.name)
        val external=body.provider!="OLLAMA"
        if(external) {
            checkExternal()
            if(body.provider !in PlusSession.vendors) throw badRequest("PLUS_PROVIDER","제공사를 확인하세요.")
            try { cloud.validate(body.provider,body.model) }
            catch (_:CloudFailure) { throw badRequest("PLUS_MODEL","모델 ID를 확인하세요.") }
        }
        val plan=agent.plan(body,state.plan(body.previousRunId))
        fun read()=agent.collect(user.name,plan,body.text.trim(),!external)
        val data=read()
        val size=data.citations.size
        if(size==0 && external) throw badRequest("PLUS_EMPTY","근거가 없어 전송하지 않았습니다. 다른 주제로 검색하세요.")
        var choice:Int?=null
        if(size>0) {
            val packet=agent.packet(plan,data,model)
            val input=PlusInput("AGENT_"+plan.mode,provider=body.provider,model=body.model,ticket=body.ticket)
            val digest=hash("agent-v1",user.name,body.copy(ticket=""),plan,data.groups,packet)
            if(preview) {
                val payload=json.readTree(packet).path("messages").joinToString("\n") { it.path("content").asText() }
                throw ShowPreview(state.preview(input,digest,payload))
            }
            if(!slot.tryAcquire()) throw conflict("PLUS_BUSY","다른 질문에 답변 중입니다. 잠시 후 다시 시도하세요.")
            try {
                val raw=if(external) {
                    checkExternal()
                    cloud.generate(body.provider,body.model,state.consume(input,digest),packet)
                } else writer.localResponse(packet)
                choice=agent.parse(raw,size)
                if(choice==null && external) throw CloudFailure("FORMAT")
            } catch(e:CloudFailure) { throw cloudError(e) }
              catch(_:PlusWriter.LocalFailure) { /* Preserve verified facts independently of local inference. */ }
              finally { slot.release() }
        }
        settings.requireActive()
        if(data.groups!=read().groups || PlusSession.of(session,user.name)!==state)
            throw conflict("PLUS_CHANGED","자료 또는 권한이 변경되었습니다. 다시 조회하세요.")
        val id=UUID.randomUUID().toString()
        val ms=(System.nanoTime()-started)/1_000_000
        val result=agent.render(plan,data,choice,if(choice==null) "LOCAL" else body.provider,
            if(external) body.model else if(choice!=null) model else "local",ms,id)
        state.remember(id,result.provider,result.model)
        state.rememberPlan(id,plan)
        log.info("AI+ agent={} mode={} provider={} sources={} ms={}",id,plan.mode,result.provider,size,ms)
        return result
    }

    @PostMapping("/preview")
    fun preview(principal: Principal, session: HttpSession, @RequestBody body: PlusInput, response: HttpServletResponse): Transmission {
        if (body.provider !in PlusSession.vendors) throw badRequest("PLUS_PROVIDER", "외부 제공사를 선택하세요.")
        try {
            execute(principal, session, body.copy(ticket = ""), response, true)
        } catch (e: ShowPreview) { return e.value }
        throw badRequest("PLUS_EMPTY", "보낼 수 있는 자료가 없습니다. 검색어나 원문을 확인하세요.")
    }

    @PostMapping
    fun run(principal: Principal, session: HttpSession, @RequestBody body: PlusInput, response: HttpServletResponse) =
        execute(principal, session, body, response, false)

    private fun hash(vararg values: Any) = MessageDigest.getInstance("SHA-256")
        .digest(json.writeValueAsBytes(values)).joinToString("") { "%02x".format(it) }

    private fun execute(principal: Principal, session: HttpSession, body: PlusInput, response: HttpServletResponse, preview: Boolean): PlusResult {
        response.setHeader("Cache-Control", "no-store")
        settings.requireActive()
        val state = PlusSession.of(session, principal.name)
        val external = body.provider != "OLLAMA"
        if (external) {
            checkExternal()
            if (body.provider !in PlusSession.vendors) throw badRequest("PLUS_PROVIDER", "지원하지 않는 제공사입니다.")
            try { cloud.validate(body.provider, body.model) }
            catch (_: CloudFailure) { throw badRequest("PLUS_MODEL", "제공사에 맞는 모델 ID를 확인하세요.") }
        }
        val started = System.nanoTime()
        val id = UUID.randomUUID().toString()
        val lookup = body.mode in sources
        val ask = body.mode == "ASK"
        if (!ask && !lookup && body.mode !in writing) throw badRequest("PLUS_MODE", "지원하지 않는 작업입니다.")
        if (body.text.length > 2000 || (!lookup && body.text.isBlank())) {
            throw badRequest("PLUS_INPUT", "원문은 1~2,000자로 입력하세요.")
        }
        val input = body.copy(text = body.text.trim(), focusId = body.focusId?.takeIf { body.mode == "TODAY" })
        if (input.focusId != null && input.focusId <= 0) throw badRequest("PLUS_ITEM", "잘못된 처리 건입니다.")
        fun collect() = when (input.mode) {
            "OPS" -> catalog.operations(principal.name, input.text)
            "DIAGRAM" -> catalog.diagrams(principal.name, input.text)
            "ASK" -> questions.collect(principal.name, input)
            else -> if (lookup) context.collect(principal.name, input) else compose(input)
        }
        val data = collect()
        val key = if (!external && lookup && input.text.isEmpty()) hash(principal.name, input, data, model) else null
        val cached = synchronized(drafts) {
            drafts.entries.removeIf { it.value.until <= started }
            key?.let { drafts[it]?.draft }
        }
        var sent = false
        fun generate(packet: String): String {
            if (!external) return try { writer.localResponse(packet) } catch (_: PlusWriter.LocalFailure) { "" }
            if (sent) throw conflict("PLUS_ONCE", "중복 요청을 차단했습니다.")
            val digest = hash(principal.name, input.copy(ticket = ""), data, packet)
            if (preview) {
                val messages = json.readTree(packet).path("messages")
                val payload = messages.filter { it.path("role").asText() != "system" }
                    .joinToString("\n") { it.path("content").asText() }
                if (payload.isBlank()) throw badRequest("PLUS_EMPTY", "전송할 자료가 없습니다.")
                throw ShowPreview(state.preview(input, digest, payload))
            }
            checkExternal()
            val secret = state.consume(input, digest)
            sent = true
            return try {
                cloud.generate(input.provider, input.model, secret, packet)
            } catch (e: CloudFailure) {
                throw cloudError(e)
            }
        }
        fun infer(): PlusDraft {
            val draft = when {
                ask -> questions.answer(input, data, ::generate)
                external -> writer.writeWithin(input, data, Duration.ofSeconds(35), ::generate)
                else -> writer.write(input, data)
            }
            if (external) {
                if (!sent) throw badRequest("PLUS_EMPTY", "전송 가능한 근거가 없습니다. 원문을 점검하거나 로컬 모드를 선택하세요.")
                if (draft.provider == "LOCAL") throw conflict("PLUS_OUTPUT", "외부 응답의 형식이나 근거 검증에 실패했습니다. 자동 재시도하지 않았습니다.")
                return draft.copy(provider = input.provider, model = input.model)
            }
            return if (draft.provider == "MODEL") draft.copy(provider = "OLLAMA", model = model) else draft
        }
        val result = when {
            cached != null -> cached
            lookup && data.sources.isEmpty() && !external ->
                PlusDraft("조회한 자료가 없습니다. 조회 범위와 검색어를 확인하세요.", "LOCAL", "local", "근거가 없어 생성을 생략했습니다.")
            lookup && data.sources.isEmpty() -> throw badRequest("PLUS_EMPTY", "검색 결과가 없어 외부 전송을 생략했습니다.")
            preview -> infer()
            !slot.tryAcquire() -> throw conflict("PLUS_BUSY", "다른 초안을 작성 중입니다. 잠시 후 다시 시도하세요.")
            else -> try { infer() } finally { slot.release() }
        }
        settings.requireActive()
        if ((lookup || ask) && cached == null && data != collect()) {
            throw conflict("PLUS_CHANGED", "조회 중 자료가 바뀌었습니다. 최신 자료로 다시 실행하세요.")
        }
        if (key != null && cached == null && result.provider == "OLLAMA") synchronized(drafts) {
            if (drafts.size >= 24) drafts.remove(drafts.keys.first())
            drafts[key] = Cached(System.nanoTime() + 90_000_000_000L, result)
        }
        val ms = (System.nanoTime() - started) / 1_000_000
        state.remember(id, result.provider, result.model)
        log.info("AI+ run={} mode={} provider={} cache={} sources={} ms={}", id, input.mode, result.provider, cached != null, data.sources.size, ms)
        return PlusResult(input.mode, data.heading, data.facts, data.sources, data.actions, result.draft, result.provider,
            result.model, ms, if (cached != null) listOfNotNull("같은 자료로 90초 안에 만든 초안입니다.", result.warning).joinToString(" ") else result.warning, id)
    }

    private fun compose(input: PlusInput): PlusContext {
        val dates = Regex("""(?:\d{4}[./-])?\d{1,2}[./-]\d{1,2}|\d{1,2}월\s*\d{1,2}일|오늘|내일|모레|[월화수목금토일]요일|\d{1,2}[:시]\s*\d{0,2}""")
            .findAll(input.text).map { it.value.trim() }.distinct().take(5).toList()
        val checks = when (input.mode) {
            "MINUTES" -> listOf("확정 사항과 논의 중인 안건을 구분하세요.", "담당자와 완료 기한을 원문과 대조하세요.")
            "WRITE" -> listOf("요청 대상과 원하는 결과를 확인하세요.", "민감한 연락처와 불필요한 개인정보를 제외하세요.")
            else -> listOf("완료 여부를 원문에서 확인하세요.", "확정되지 않은 약속과 회신 기한을 검토하세요.")
        }
        return PlusContext(writing.getValue(input.mode), listOf(PlusFact("입력", input.text.length.toString() + "자"),
            PlusFact("일시 표현", dates.joinToString(", ").ifEmpty { "명시되지 않음" })), emptyList(), checks)
    }
}
