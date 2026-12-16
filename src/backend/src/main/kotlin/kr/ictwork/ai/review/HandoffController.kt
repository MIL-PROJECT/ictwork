package kr.ictwork.ai.review

import kr.ictwork.admin.*
import kr.ictwork.work.*
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty
import org.springframework.http.HttpStatus
import org.springframework.transaction.annotation.Isolation
import org.springframework.transaction.annotation.Transactional
import org.springframework.web.bind.annotation.*
import java.security.Principal
import java.text.Normalizer
import java.time.Clock
import java.time.LocalDateTime
import javax.persistence.EntityManager
import javax.persistence.LockModeType

data class Related(val id: Long, val title: String, val status: String, val reason: String, val href: String)
data class Support(val similar: List<Related>, val draft: String, val missing: List<String>,
                   val facts: List<String>, val next: String, val similarError: String?)
data class HandoffInput(val version: Long? = null, val note: String = "")

/** Local lexical retrieval. The model never receives other tickets. */
object RelatedTitles {
    private val noise = setOf("문의", "신청", "관련", "장애", "확인", "요청", "사용", "안내", "지원")
    private val aliases = mapOf("와이파이" to "무선인터넷", "wifi" to "무선인터넷", "프린트" to "인쇄", "출력" to "인쇄")
    fun terms(s: String): Set<String> = Normalizer.normalize(s, Normalizer.Form.NFKC).lowercase()
        .replace("wi-fi", "wifi").split(Regex("[^\\p{L}\\p{N}]+"))
        .map { aliases[it] ?: it }.filter { it.length >= 2 && it !in noise }.toSet()

    fun rank(title: String, rows: List<ItemListItem>): List<Related> {
        val q = terms(title)
        if (q.isEmpty()) return emptyList()
        val documents = rows.associateWith { terms(it.title) }
        // Inverse document frequency is computed over the visible set only.
        val weights = q.associateWith { word -> 1.0 + kotlin.math.ln((rows.size + 1.0) / (1 + documents.values.count { word in it })) }
        return documents.mapNotNull { (r, words) ->
            val common = q.intersect(words).sortedByDescending { weights.getValue(it) }
            if (common.isEmpty()) null else Triple(r, common.sumOf { weights.getValue(it) } / kotlin.math.sqrt(words.size.toDouble()), common)
        }.sortedWith(compareByDescending<Triple<ItemListItem, Double, List<String>>> { it.second }
            .thenByDescending { it.first.updatedAt }.thenBy { it.first.id }).take(3)
            .map { (r, _, terms) -> Related(r.id, r.title, r.status, "제목 공통어 · " + terms.take(3).joinToString(", "),
                "/work/items/${r.id}?from=department") }
    }
}

@RestController
@ConditionalOnProperty(name = ["ictwork.review.enabled"], havingValue = "true")
@RequestMapping("/api/ai/review/{id}")
class HandoffController(private val query: WorkQueryService, private val access: AccessPolicy,
                        private val events: ReviewEventRepository, private val em: EntityManager, private val clock: Clock) {
    private fun allowed(login: String, id: Long): Pair<ItemDetail, Actor> {
        val item = query.item(login, id)
        val actor = access.actor(login)
        if (!item.canProcess || !actor.account.active || !actor.personnelActive || actor.personnelDepartmentId != item.departmentId) throw denied()
        return item to actor
    }

    @GetMapping("/support")
    fun support(principal: Principal, @PathVariable id: Long): Support {
        val login = principal.name
        val (item, _) = allowed(login, id)
        val related = runCatching {
            RelatedTitles.rank(item.request.title, query.departmentItems(login).filter { it.id != id })
                .filter { query.item(login, it.id, ViewFroms.DEPARTMENT).request.title == it.title }
        }
        val state = when (item.status) {
            WorkStatuses.RECEIVED -> "접수 대기"
            WorkStatuses.APPROVED -> "접수"
            WorkStatuses.IN_APPROVAL -> "결재 중"
            WorkStatuses.PLANNED -> "계획 확정"
            WorkStatuses.DONE -> "완료"
            WorkStatuses.REJECTED -> "반려"
            WorkStatuses.TRANSFERRED -> "이송"
            else -> item.status
        }
        val history = events.findByWorkItemIdOrderByIdAsc(id)
        val checked = history.lastOrNull { it.action in setOf("ACCEPT", "EDIT", "HOLD") }
        val facts = listOfNotNull("처리 건 #$id · $state", "요청 · ${item.request.title}",
            "기록 우선순위 · " + if (item.priority == "URGENT") "긴급" else "일반",
            item.receivedByName?.let { "접수자 · $it" }, item.receivedAt?.let { "접수일 · ${it.toLocalDate()}" },
            item.request.assignees.takeIf { it.isNotEmpty() }?.joinToString(", ", "요청 담당 · ") { it.name },
            checked?.let { "최근 검토 · " + when { it.action=="HOLD" -> "보류"; it.priority=="URGENT" -> "긴급"; else -> "일반" } })
        val missing = listOfNotNull(
            "현재 영향과 범위".takeIf { checked == null || checked.action == "HOLD" },
            "접수자".takeIf { item.receivedByName == null }, "작업 계획".takeIf { item.plan == null && item.status !in WorkStatuses.CLOSED },
            "사후 확인".takeIf { item.status == WorkStatuses.DONE && history.none { it.action == "CLOSE" } })
        val next = when {
            history.any { it.action == "CLOSE" } -> "사후 확인 기록을 열어 보세요."
            item.approvalInProgress -> "결재 결과를 확인하세요."
            item.status == WorkStatuses.DONE -> "요청자에게 정상 사용 여부를 확인하세요."
            item.status in WorkStatuses.CLOSED -> "처리 이력을 확인하세요."
            checked?.action == "HOLD" || checked == null -> "지금 사용이 불가능한 범위와 대체 수단을 확인하세요."
            item.status == WorkStatuses.RECEIVED -> "접수 후 작업 담당자와 일정을 정하세요."
            item.status == WorkStatuses.APPROVED -> "지원 인원과 일정을 작업 계획에 기록하세요."
            else -> "조치 결과를 확인하고 별도 검토자에게 완료 결재를 요청하세요."
        }
        val draft = facts.joinToString("\n") + "\n미확인 · " + missing.joinToString(", ").ifEmpty { "기록상 누락 없음" } + "\n다음 조치 · $next"
        return Support(related.getOrDefault(emptyList()), draft, missing, facts, next,
            if (related.isFailure) "유사 사례를 불러오지 못했습니다. 원문과 검토 결과는 계속 사용할 수 있습니다." else null)
    }

    @PostMapping("/handoff")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    @Transactional(isolation = Isolation.READ_COMMITTED)
    fun save(principal: Principal, @PathVariable id: Long, @RequestBody body: HandoffInput) {
        val locked = em.find(WorkItem::class.java, id, LockModeType.PESSIMISTIC_WRITE) ?: throw notFound()
        val (item, actor) = allowed(principal.name, id)
        val note = body.note.trim()
        if (note.isEmpty() || note.length > 1000) throw badRequest("HANDOFF_LENGTH", "인계 내용은 1~1,000자로 입력하세요.")
        if (locked.version != body.version || item.approvalInProgress ||
            item.status !in setOf(WorkStatuses.RECEIVED, WorkStatuses.APPROVED, WorkStatuses.PLANNED))
            throw conflict("HANDOFF_STALE","업무 상태가 변경되었습니다. 새로고침하세요.")
        if (events.findByWorkItemIdOrderByIdAsc(id).lastOrNull { it.action == "HANDOFF" }?.note == note)
            throw conflict("HANDOFF_REPEAT","이미 저장된 인계입니다.")
        em.persist(ReviewEvent(id, item.version, null, "HANDOFF", LocalDateTime.now(clock),
            checkNotNull(actor.account.id), actor.account.displayName, note, null, null))
    }
}
