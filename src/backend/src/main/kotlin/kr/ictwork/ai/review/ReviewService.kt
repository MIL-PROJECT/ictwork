package kr.ictwork.ai.review

import kr.ictwork.account.Account
import kr.ictwork.admin.AccessPolicy
import kr.ictwork.admin.badRequest
import kr.ictwork.admin.conflict
import kr.ictwork.admin.denied
import kr.ictwork.admin.notFound
import kr.ictwork.work.ItemDetail
import kr.ictwork.work.Priorities
import kr.ictwork.work.WorkItem
import kr.ictwork.work.WorkQueryService
import kr.ictwork.work.WorkStatuses
import org.springframework.stereotype.Service
import org.springframework.transaction.annotation.Isolation
import org.springframework.transaction.annotation.Transactional
import java.time.Clock
import java.time.LocalDateTime
import java.util.UUID
import javax.persistence.EntityManager
import javax.persistence.LockModeType

data class ReviewPending(val runId: String, val version: Long, val title: String, val content: String)

@Service
@Transactional(isolation = Isolation.READ_COMMITTED)
class ReviewService(
    private val em: EntityManager,
    private val query: WorkQueryService,
    private val access: AccessPolicy,
    private val events: ReviewEventRepository,
    private val clock: Clock,
) {
    @Transactional(readOnly = true)
    fun history(loginId: String, id: Long): ReviewHistory {
        val (detail, _) = authorized(loginId, id)
        val history = events.findByWorkItemIdOrderByIdAsc(id).map {
            ReviewEventView(it.action, it.occurredAt.atZone(clock.zone).toOffsetDateTime(), it.actorName,
                it.note, it.decision, it.priority, it.runId)
        }
        val closed = history.any { it.action == "CLOSE" }
        return ReviewHistory(history, closed, !closed && detail.canAnalyze(), !closed && detail.canClose())
    }

    fun reserve(loginId: String, id: Long, input: ReviewAnalysisInput): ReviewPending {
        val ctx = locked(loginId, id, input.version)
        if (input.serviceImpact.length > 2000) throw badRequest("REVIEW_INPUT", "서비스 영향은 2,000자 이내로 작성하세요.")
        val runId = UUID.randomUUID().toString()
        // 같은 버전·다른 검토자도 포함하여 앞선 실행을 추론 시작 전에 무효화한다.
        val current = em.find(ReviewRun::class.java, id)
        if (current == null) {
            em.persist(ReviewRun(id, runId, ctx.detail.version, ctx.actorId))
        } else {
            current.runId = runId
            current.itemVersion = ctx.detail.version
            current.reviewerId = ctx.actorId
            current.decision = null
        }
        val request = ctx.detail.request
        return ReviewPending(runId, ctx.detail.version, request.title, request.content)
    }

    fun publish(loginId: String, id: Long, pending: ReviewPending, result: ImpactResult) {
        val ctx = locked(loginId, id, pending.version)
        val run = ctx.currentRun(pending.runId)
        if (run.decision != null) throw stale()
        check(result.decision in Priorities.ALL || result.decision == "REVIEW")
        run.decision = result.decision
        ctx.record("GENERATE", ReviewAudit.generate(result), run)
    }

    fun decide(loginId: String, id: Long, input: ReviewDecisionInput) {
        val ctx = locked(loginId, id, input.version)
        if (ctx.item.autoComplete) {
            throw conflict("REVIEW_AUTO_COMPLETE", "자동 완료를 끈 뒤 다시 분석해 주세요. 검토한 건은 다른 결재자의 승인이 필요합니다.")
        }
        val run = ctx.currentRun(input.runId)
        val proposal = run.decision ?: throw stale()
        val note = checkedNote(input.note, required = input.action == "EDIT")
        val priority = when (input.action) {
            "ACCEPT" -> {
                if (proposal !in Priorities.ALL || input.priority != proposal) {
                    throw badRequest("REVIEW_PRIORITY", "일반 또는 긴급 제안만 원안대로 채택할 수 있습니다.")
                }
                proposal
            }
            "EDIT" -> Priorities.valid(input.priority ?: throw badRequest("REVIEW_PRIORITY", "우선순위를 선택하세요."))
            "HOLD" -> {
                if (input.priority != null) throw badRequest("REVIEW_PRIORITY", "보류에는 우선순위를 지정할 수 없습니다.")
                null
            }
            else -> throw badRequest("REVIEW_ACTION", "채택, 수정, 보류 중 하나를 선택하세요.")
        }
        // WorkItem은 영속 상태이므로 실제 우선순위 변경에만 기존 @Version 검사가 적용된다.
        if (priority != null) ctx.item.priority = priority
        ctx.record(input.action, note, run, priority)
        em.remove(run) // 보류 및 같은 우선순위 선택도 일회성이다.
    }

    fun close(loginId: String, id: Long, input: ReviewCloseInput) {
        val ctx = locked(loginId, id, input.version, closing = true)
        ctx.record("CLOSE", checkedNote(input.note, required = true))
        em.find(ReviewRun::class.java, id)?.let { em.remove(it) }
    }

    private fun authorized(loginId: String, id: Long): Pair<ItemDetail, Account> {
        val detail = query.item(loginId, id)
        if (!detail.canProcess) throw denied()
        val actor = access.actor(loginId)
        if (!actor.account.active || !actor.personnelActive || actor.personnelDepartmentId != detail.departmentId) throw denied()
        return detail to actor.account
    }

    // 기존 행을 먼저 잠가 아직 실행 행이 없는 최초 생성도 직렬화한다. 잠금 대기 뒤 권한·결재·버전을 새로 읽는다.
    private fun locked(loginId: String, id: Long, version: Long?, closing: Boolean = false): Context {
        if (version == null || version < 0) throw badRequest("REVIEW_VERSION", "현재 업무 버전이 필요합니다.")
        val item = em.find(WorkItem::class.java, id, LockModeType.PESSIMISTIC_WRITE) ?: throw notFound()
        val (detail, account) = authorized(loginId, id)
        if (version != item.version || version != detail.version) {
            throw conflict("WORK_CONFLICT", "업무가 변경되었습니다. 새로 불러온 뒤 다시 시도하세요.")
        }
        val allowed = if (closing) detail.canClose() else detail.canAnalyze()
        if (!allowed || events.existsByWorkItemIdAndAction(id, "CLOSE")) {
            throw conflict("WORK_STATE", "지금 상태에서는 이 처리를 할 수 없습니다.")
        }
        return Context(item, detail, account)
    }

    private fun ItemDetail.canAnalyze() = !approvalInProgress &&
        status in setOf(WorkStatuses.RECEIVED, WorkStatuses.APPROVED, WorkStatuses.PLANNED)

    private fun ItemDetail.canClose() = !approvalInProgress && status == WorkStatuses.DONE

    private inner class Context(val item: WorkItem, val detail: ItemDetail, val account: Account) {
        val actorId = checkNotNull(account.id)

        fun currentRun(runId: String): ReviewRun {
            val run = em.find(ReviewRun::class.java, detail.id) ?: throw stale()
            if (run.runId != runId || run.itemVersion != detail.version || run.reviewerId != actorId) throw stale()
            return run
        }

        fun record(action: String, note: String, run: ReviewRun? = null, priority: String? = null) {
            em.persist(ReviewEvent(detail.id, detail.version, run?.runId, action, LocalDateTime.now(clock),
                actorId, account.displayName, note, run?.decision, priority))
        }
    }

    private fun checkedNote(raw: String, required: Boolean): String {
        if (raw.length > 1000 || (required && raw.isBlank())) {
            throw badRequest("REVIEW_NOTE", "검토 근거 또는 확인 내용을 1~1,000자로 작성하세요.")
        }
        return raw.trim()
    }

    private fun stale() = conflict("REVIEW_STALE", "현재 반영할 수 없는 제안입니다. 다시 분석하세요.")
}
