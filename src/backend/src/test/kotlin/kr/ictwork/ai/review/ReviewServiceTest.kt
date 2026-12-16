package kr.ictwork.ai.review

import kr.ictwork.account.Account
import kr.ictwork.admin.AccessPolicy
import kr.ictwork.admin.Actor
import kr.ictwork.admin.DepartmentTree
import kr.ictwork.approval.ApplicantView
import kr.ictwork.common.TimeConfig
import kr.ictwork.common.error.ApiException
import kr.ictwork.work.ItemDetail
import kr.ictwork.work.RequestSummary
import kr.ictwork.work.ScheduleView
import kr.ictwork.work.WorkItem
import kr.ictwork.work.WorkQueryService
import org.assertj.core.api.Assertions.assertThat
import org.junit.jupiter.api.Test
import org.junit.jupiter.api.assertThrows
import org.mockito.Mockito.doAnswer
import org.mockito.Mockito.mock
import org.mockito.Mockito.`when`
import org.mockito.ArgumentMatchers.any
import java.time.Clock
import java.time.Instant
import javax.persistence.EntityManager
import javax.persistence.LockModeType

/** 실제 DB 잠금·flush는 통합 시험 대상. 여기서는 트랜잭션 사이의 요청 순서를 직접 바꾼다. */
class ReviewServiceTest {
    private val item = WorkItem(1, 2).apply { id = 3L }
    private val account = Account("reviewer", "", "지원 담당", personnelId = 4).apply { id = 5L }
    private val query = mock(WorkQueryService::class.java)
    private val access = mock(AccessPolicy::class.java)
    private val em = mock(EntityManager::class.java)
    private val events = mock(ReviewEventRepository::class.java)
    private val history = mutableListOf<ReviewEvent>()
    private var current: ReviewRun? = null
    private val clock = Clock.fixed(Instant.EPOCH, TimeConfig.ZONE)
    private val service = ReviewService(em, query, access, events, clock)
    private var detail = ItemDetail(
        id = 3, status = "RECEIVED", departmentId = 2, approvalRejected = false, rejectReason = null,
        request = RequestSummary(
            1, "REQUEST", "인쇄 문의", "사무실", "인쇄 대기", emptyList(), ApplicantView("지원", "", "신청인", null),
            ScheduleView(null, null, null, null), emptyList(), "신청인", 9, null, emptyList(), emptyMap(),
        ),
        plan = null, receivedByName = null, receivedAt = null, plannedByName = null, completedAt = null,
        transferredFromDepartmentId = null, transferredToDepartmentId = null, docs = emptyList(), canProcess = true,
        approvalInProgress = false, notes = emptyList(), canWriteNote = false, priority = "NORMAL", version = 0,
        attachments = emptyList(), canAttach = true,
    )

    init {
        `when`(em.find(WorkItem::class.java, 3L, LockModeType.PESSIMISTIC_WRITE)).thenReturn(item)
        `when`(em.find(ReviewRun::class.java, 3L)).thenAnswer { current }
        doAnswer {
            when (val row = it.arguments[0]) {
                is ReviewRun -> current = row
                is ReviewEvent -> history.add(row)
            }
            null
        }.`when`(em).persist(any())
        doAnswer {
            check(it.arguments[0] === current)
            current = null
            null
        }.`when`(em).remove(any())
        `when`(events.findByWorkItemIdOrderByIdAsc(3)).thenReturn(history)
        `when`(events.existsByWorkItemIdAndAction(3, "CLOSE")).thenAnswer { history.any { it.action == "CLOSE" } }
        `when`(query.item("reviewer", 3)).thenAnswer { detail }
        `when`(query.item("other", 3)).thenAnswer { detail }
        `when`(access.actor("reviewer")).thenReturn(actor(account))
        `when`(access.actor("other")).thenReturn(actor(Account("other", "", "다른 담당", personnelId = 7).apply { id = 8L }))
    }

    private fun actor(user: Account, department: Long = 2) = Actor(user, emptyList(), DepartmentTree(emptyList()), department)
    private fun reserve() = service.reserve("reviewer", 3, ReviewAnalysisInput(detail.version, "합성 입력"))
    private fun publish(pending: ReviewPending, suggestion: String = "URGENT") =
        service.publish("reviewer", 3, pending, ImpactResult(suggestion, "인쇄 대기", "", emptyList(), "OLLAMA",
            "test", false, null, 1, 2, 3, "test-B"))
    private fun accept(pending: ReviewPending) = ReviewDecisionInput(detail.version, pending.runId, "ACCEPT", "URGENT", "")
    private fun fails(code: String, block: () -> Unit) {
        assertThat(assertThrows<ApiException> { block() }.code).isEqualTo(code)
    }

    @Test
    fun `서버 원문으로 생성하고 같은 검토자가 한 번만 반영한다`() {
        val pending = reserve()
        assertThat(pending.title).isEqualTo("인쇄 문의")
        assertThat(pending.content).isEqualTo("인쇄 대기")
        fails("REVIEW_STALE") { service.decide("reviewer", 3, accept(pending)) }
        publish(pending)
        assertThat(item.version).isZero()
        assertThat(item.priority).isEqualTo("NORMAL")
        fails("REVIEW_STALE") { service.decide("other", 3, accept(pending)) }
        fails("REVIEW_STALE") { service.decide("reviewer", 3, accept(pending).copy(runId = "foreign")) }
        fails("REVIEW_PRIORITY") { service.decide("reviewer", 3, accept(pending).copy(priority = "NORMAL")) }
        service.decide("reviewer", 3, accept(pending))
        fails("REVIEW_STALE") { service.decide("reviewer", 3, accept(pending)) }
        assertThat(item.priority).isEqualTo("URGENT")
        assertThat(item.status).isEqualTo("RECEIVED")
        val rows = service.history("reviewer", 3).history
        assertThat(rows.map { it.action }).containsExactly("GENERATE", "ACCEPT")
        assertThat(rows.first().priority).isNull()
        assertThat(rows.last().actor).isEqualTo("지원 담당")
        assertThat(rows.last().runId).isEqualTo(pending.runId)
    }

    @Test
    fun `생성 이력은 근거와 판정 질문 오류 및 모델 정보를 보존한다`() {
        val pending = reserve()
        val result = ImpactResult("REVIEW", "인쇄 대기", "영향 범위 불명", listOf("다른 인쇄기도 멈췄나요?", "언제 시작했나요?"),
            "LOCAL", "local-review-v1", true, "TIMEOUT", 1, 0, 0, "triage-v4-B")
        service.publish("reviewer", 3, pending, result)
        val event = service.history("reviewer", 3).history.single()
        assertThat(event.note).contains("대체 판정", "REVIEW", "인쇄 대기", "영향 범위 불명", "다른 인쇄기도 멈췄나요?",
            "언제 시작했나요?", "LOCAL", "local-review-v1", "TIMEOUT", "triage-v4-B")
        assertThat(event.note).doesNotContain("합성 입력")
        assertThat(event.decision).isEqualTo("REVIEW")
        assertThat(event.priority).isNull()
    }

    @Test
    fun `민감한 구절을 제외하고 긴 질문도 마지막 항목까지 기록한다`() {
        val result = ImpactResult("REVIEW", "연락 010-0000-0000", "password=example",
            listOf("test@example.invalid", "192.0.2.1", "인증번호 0000"), "OLLAMA", "test", false, null, 0, 0, 0, "v1")
        val masked = ReviewAudit.generate(result)
        assertThat(masked).contains("[민감정보 제외]").doesNotContain("010", "example", "192.0", "0000")
        val long = ReviewAudit.generate(result.copy(
            quote = "가".repeat(200), impact = "나".repeat(500), model = "m".repeat(100),
            questions = (1..5).map { "질문$it" + "💻".repeat(190) },
        ))
        assertThat(long.length).isLessThanOrEqualTo(1000)
        assertThat(long).contains("질문1", "질문5", "가".repeat(200), "나", "…")
        assertThat(long.toByteArray().toString(Charsets.UTF_8)).isEqualTo(long)
    }

    @Test
    fun `새 요청은 이전 결과와 느린 응답 모두 무효화한다`() {
        val first = reserve()
        publish(first)
        val slow = reserve()
        fails("REVIEW_STALE") { service.decide("reviewer", 3, accept(first)) }
        val latest = reserve()
        publish(latest)
        fails("REVIEW_STALE") { publish(slow) }
        fails("REVIEW_STALE") { publish(latest) }
        service.decide("reviewer", 3, accept(latest))
        assertThat(history.map { it.runId }).containsExactly(first.runId, latest.runId, latest.runId)
    }

    @Test
    fun `확인 필요는 채택 불가하며 근거를 남겨 사람이 직접 정한다`() {
        val pending = reserve()
        publish(pending, "REVIEW")
        val input = accept(pending)
        fails("REVIEW_PRIORITY") { service.decide("reviewer", 3, input.copy(priority = "REVIEW")) }
        fails("REVIEW_ACTION") { service.decide("reviewer", 3, input.copy(action = "CLOSE")) }
        val edit = input.copy(action = "EDIT", note = "  ")
        fails("REVIEW_NOTE") { service.decide("reviewer", 3, edit) }
        fails("PRIORITY_INVALID") { service.decide("reviewer", 3, edit.copy(priority = "REVIEW", note = "확인")) }
        service.decide("reviewer", 3, edit.copy(note = " 전체 부서 출력 중단 확인 "))
        assertThat(history.last().action).isEqualTo("EDIT")
        assertThat(history.last().decision).isEqualTo("REVIEW")
        assertThat(history.last().priority).isEqualTo("URGENT")
        assertThat(history.last().note).isEqualTo("전체 부서 출력 중단 확인")
    }

    @Test
    fun `보류는 우선순위를 바꾸지 않고 실행을 소비한다`() {
        val pending = reserve()
        publish(pending)
        val hold = accept(pending).copy(action = "HOLD")
        fails("REVIEW_PRIORITY") { service.decide("reviewer", 3, hold) }
        service.decide("reviewer", 3, hold.copy(priority = null))
        fails("REVIEW_STALE") { service.decide("reviewer", 3, accept(pending)) }
        assertThat(item.priority).isEqualTo("NORMAL")
        assertThat(history.last().action).isEqualTo("HOLD")
        assertThat(history.last().priority).isNull()
    }

    @Test
    fun `원본 버전과 실행 버전을 모두 확인한다`() {
        fails("REVIEW_VERSION") { service.reserve("reviewer", 3, ReviewAnalysisInput(null, "")) }
        val pending = reserve()
        publish(pending)
        val oldInput = accept(pending)
        item.version++
        detail = detail.copy(version = item.version)
        fails("WORK_CONFLICT") { publish(pending) }
        fails("WORK_CONFLICT") { service.decide("reviewer", 3, oldInput) }
        fails("REVIEW_STALE") { service.decide("reviewer", 3, accept(pending)) }
    }

    @Test
    fun `권한과 결재 상태를 매번 다시 읽는다`() {
        val pending = reserve()
        detail = detail.copy(canProcess = false)
        fails("ACCESS_DENIED") { service.history("reviewer", 3) }
        fails("ACCESS_DENIED") { publish(pending) }
        fails("ACCESS_DENIED") { reserve() }
        detail = detail.copy(canProcess = true)
        publish(pending)
        account.active = false
        fails("ACCESS_DENIED") { service.decide("reviewer", 3, accept(pending)) }
        account.active = true
        detail = detail.copy(approvalInProgress = true)
        fails("WORK_STATE") { service.decide("reviewer", 3, accept(pending)) }
        for (status in listOf("IN_APPROVAL", "TRANSFERRED", "REJECTED", "DONE")) {
            detail = detail.copy(status = status, approvalInProgress = false)
            assertThat(service.history("reviewer", 3).canAnalyze).isFalse()
            fails("WORK_STATE") { reserve() }
        }
        `when`(access.actor("reviewer")).thenReturn(actor(account, 99))
        fails("ACCESS_DENIED") { service.history("reviewer", 3) }
    }

    @Test
    fun `완료 처리 건에만 사후 확인을 한 번 남긴다`() {
        val close = ReviewCloseInput(0, "정상 출력 확인")
        fails("WORK_STATE") { service.close("reviewer", 3, close) }
        item.status = "DONE"
        detail = detail.copy(status = item.status)
        assertThat(service.history("reviewer", 3).canClose).isTrue()
        fails("REVIEW_NOTE") { service.close("reviewer", 3, close.copy(note = " ")) }
        service.close("reviewer", 3, close)
        fails("WORK_STATE") { service.close("reviewer", 3, close) }
        val state = service.history("reviewer", 3)
        assertThat(state.closed).isTrue()
        assertThat(state.canClose).isFalse()
        assertThat(state.history.single().action).isEqualTo("CLOSE")
        assertThat(state.history.single().runId).isNull()
        assertThat(item.status).isEqualTo("DONE")
    }
}
