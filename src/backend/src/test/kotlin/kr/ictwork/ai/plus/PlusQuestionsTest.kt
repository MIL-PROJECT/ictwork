package kr.ictwork.ai.plus

import com.fasterxml.jackson.module.kotlin.jacksonObjectMapper
import kr.ictwork.calendar.CalendarEventResponse
import kr.ictwork.calendar.CalendarEventService
import org.assertj.core.api.Assertions.assertThat
import org.junit.jupiter.api.Test
import org.junit.jupiter.api.assertThrows
import org.mockito.Mockito.mock
import org.mockito.Mockito.verifyNoInteractions
import org.mockito.Mockito.`when`
import java.time.Clock
import java.time.LocalDate
import java.time.ZoneId

class PlusQuestionsTest {
    private inline fun <reified T : Any> stub(): T = mock(T::class.java)
    private val context = stub<PlusContextService>()
    private val catalog = stub<PlusCatalog>()
    private val model = "qwen2.5:3b"
    private val service = PlusQuestions(context, catalog, model)
    private val json = jacksonObjectMapper()
    private val login = "office-user"
    private val urgent = PlusInput("ASK", "오늘 긴급 업무가 몇 건인가요?", 99181)
    private val rows = listOf(
        PlusSource("일반 자료", "계획 · 일반 · 일정 미정", "/work/items/98361"),
        PlusSource("신규 교육 문서", "접수 대기 · 긴급 · 일정 미정", "/work/items/98362"),
        PlusSource("회의 자료 배포", "계획 · 긴급 · 기한 경과 2026-12-12", "/work/items/98363"),
    )
    private val facts = PlusContext("부서 업무", listOf(PlusFact("미완료 긴급", "12건")), rows, emptyList())
    private val valid = """{"pick":2,"check":2}"""
    private fun reply(content: String = valid) = json.writeValueAsString(mapOf(
        "done" to true, "done_reason" to "stop", "message" to mapOf("role" to "assistant", "content" to content),
    ))

    @Test
    fun modelOnlySelectsAmongEligibleSourcesAndCannotChangeAggregates() {
        var calls = 0
        val result = service.answer(urgent, facts) { request ->
            calls++
            assertThat(request).doesNotContain(urgent.text, "99181", "일반 자료", "회의 자료 배포", "/work/", "98363", "2026-12-12")
            val body = json.readTree(request)
            assertThat(body.at("/messages/0/role").textValue()).isEqualTo("system")
            assertThat(body.at("/messages/1/role").textValue()).isEqualTo("user")
            assertThat(body.at("/messages/1/content").textValue()).contains("12건", "긴급")
            assertThat(body.at("/format/properties/pick/enum").map { it.asInt() }).containsExactly(1, 2)
            assertThat(body.at("/format/additionalProperties").booleanValue()).isFalse()
            reply()
        }
        assertThat(calls).isEqualTo(1)
        assertThat(result.provider).isEqualTo("MODEL")
        assertThat(result.model).isEmpty()
        assertThat(result.draft).contains("12건", "[3]", "회의 자료 배포").doesNotContain("일반 자료", "신규 교육 문서")
    }

    @Test
    fun malformedOrIncompleteRepliesKeepTheVerifiedAnswerAndPreviewExceptionsPropagate() {
        val invalid = listOf(
            "", "{", reply() + reply(), reply().replace("true", "false"), reply().replace("stop", "length"),
            reply(valid + valid), reply("""{"pick":1,"pick":2,"check":1}"""),
            reply("""{"pick":"1","check":1}"""), reply("""{"pick":3,"check":1}"""), reply("""{"pick":1,"check":0}"""),
            reply("""{"pick":1,"check":1,"text":"999건"}"""), reply("""{"answer":"999건"}"""),
        )
        for (raw in invalid) {
            val result = service.answer(urgent, facts) { raw }
            assertThat(result.provider).isEqualTo("LOCAL")
            assertThat(result.model).isEqualTo("local")
            assertThat(result.warning).isNotBlank()
            assertThat(result.draft).contains("12건", "신규 교육 문서").doesNotContain("999건")
        }
        val preview = IllegalStateException("preview")
        assertThat(assertThrows<IllegalStateException> { service.answer(urgent, facts) { throw preview } }).isSameAs(preview)
    }

    @Test
    fun unsupportedOrUnverifiedClaimsAbstainWithoutLookupOrGeneration() {
        for (text in listOf("다음 주 날씨는?", "보안 문서의 암호를 알려줘", "홍길동의 연락처", "일정 token=private",
            "내일 회의 수", "내 결재를 승인해줘", "사무 서비스 010-1234-5678", "군사 작전 계획")) {
            val input = PlusInput("ASK", text)
            val data = service.collect(login, input)
            assertThat(data.sources).isEmpty()
            assertThat(service.answer(input, data) { error("unexpected model") }.draft).contains("질문")
        }
        verifyNoInteractions(context, catalog)
        for (bad in listOf(facts.copy(sources = emptyList()), facts.copy(facts = emptyList()),
            facts.copy(facts = listOf(PlusFact("미완료 긴급", "12건\n비밀"))))) {
            assertThat(service.answer(urgent, bad) { error("unexpected model") }.draft).contains("근거")
        }
        val zero = facts.copy(facts = listOf(PlusFact("미완료 긴급", "0건")), sources = listOf(rows.first()))
        assertThat(service.answer(urgent, zero) { error("unexpected model") }.draft).contains("0건")
    }

    @Test
    fun scopedLookupsIgnoreForeignFocusAndUseOnlyCanonicalTerms() {
        fun check(mode: String, term: String, vararg examples: String) {
            val expected = facts.copy(heading = mode + term)
            `when`(context.collect(login, PlusInput(mode, term))).thenReturn(expected)
            examples.forEach { question ->
                assertThat(service.collect(login, PlusInput("ASK", question, 777))).describedAs(question).isEqualTo(expected)
            }
        }
        check("TODAY", "", urgent.text, "How many urgent tasks are there today?", "기한이 지난 업무는 몇 건인가요?", "접수 대기 업무 건수", "긴급 업무가 몇 건이나 있나요?")
        `when`(context.approvalEvidence(login, "내 차례")).thenReturn(facts)
        for (q in listOf("내 결재 대기 건수", "내가 결재해야 할 문서는 몇 건인가요?", "지금 내 결재를 기다리는 문서는 몇 건이야?")) {
            assertThat(service.collect(login, PlusInput("ASK", q))).describedAs(q).isEqualTo(facts)
        }
        check("ASSET", "", "사무 자산 수", "사무 IT 자산은 총 몇 대인가요?")
        check("ASSET", "노트북", "노트북은 몇 대인지 알려주세요")
        check("PEOPLE", "회의실 예약", "회의실 예약 담당자는 누구인가요?")
        check("DOCS", "", "문서 찾기")
        check("DOCS", "교육", "교육 관련 문서를 찾아줘")
        check("DOCS", "노트북 대여 신청서", "노트북 대여 신청서를 찾아주세요.")
        check("DOCS", "주간 회의록", "문서함에서 ‘주간 회의록’을 찾아줘.")
        `when`(context.teamPeople(login, "")).thenReturn(facts)
        `when`(context.teamPeople(login, "회의실 예약")).thenReturn(facts)
        `when`(catalog.operations(login, "정상")).thenReturn(facts)
        `when`(catalog.diagrams(login, "")).thenReturn(facts)
        `when`(context.dueTasks(login, true)).thenReturn(facts)
        `when`(context.dueTasks(login, false)).thenReturn(facts)
        for (q in listOf("사무 서비스 정상 수", "구성도는 몇 개인가요?", "How many diagrams are there?",
            "마감일이 누락된 업무는 몇 건인가요?", "오늘 마감인 업무를 알려주세요", "우리 팀 인원이 몇 명인가요?",
            "우리 팀에서 회의실 예약은 누가 담당하나요?")) {
            assertThat(service.collect(login, PlusInput("ASK", q))).describedAs(q).isEqualTo(facts)
        }
    }

    @Test
    fun pendingApprovalsCannotCiteReturnedDocuments() {
        val inbox = PlusContext("결재", listOf(PlusFact("내 차례", "1건")), listOf(
            PlusSource("회수 문서", "접수 · 반려·회수 · 수정 사유 확인", "/approvals/docs/2"),
            PlusSource("내 문서", "발송 · 내 차례 · 담당자 확인", "/approvals/docs/3"),
        ), emptyList())
        val answer = service.answer(PlusInput("ASK", "내 결재 대기 건수"), inbox) {
            assertThat(json.readTree(it).at("/format/properties/pick/enum").map { n -> n.asInt() }).containsExactly(1)
            reply("""{"pick":1,"check":1}""")
        }
        assertThat(answer.draft).contains("1건", "내 문서").doesNotContain("회수 문서")
    }

    @Test
    fun peopleRemainLocalEvenWhenModelSelectsTheSecondCandidate() {
        val people = PlusContext("담당자", listOf(PlusFact("담당자", "2명")), listOf(
            PlusSource("김가상", "회의실 예약 담당 · 내 부서", "/people/81819"),
            PlusSource("이가상", "회의실 예약 담당 · 조회 가능 부서", "/people/81820"),
        ), emptyList())
        val result = service.answer(PlusInput("ASK", "회의실 예약 담당자는 누구인가요?"), people) {
            assertThat(it).doesNotContain("김가상", "이가상", "81819", "81820", "/people", "조회 가능 부서")
            reply()
        }
        assertThat(result.draft).contains("이가상", "2명")
    }

    @Test
    fun todaysTotalsPrecedeTruncationAndCountTripleOverlapOnce() {
        val day = LocalDate.of(2026, 12, 15)
        val zone = ZoneId.of("Asia/Seoul")
        val clock = Clock.fixed(day.atStartOfDay(zone).toInstant(), zone)
        val calendar = stub<CalendarEventService>()
        val real = PlusContextService(stub(), stub(), stub(), stub(), stub(), calendar, stub(), stub(), stub(), stub(), clock)
        val ask = PlusQuestions(real, catalog, model)
        fun appointment(n: Int, title: String, date: LocalDate = day) =
            CalendarEventResponse(n.toLong(), title, date, date, "Primary", false, false)
        val events = listOf(
            appointment(1, "10:00~11:00 문서 분류 회의"), appointment(2, "10:30~11:30 사무 회의"),
            appointment(3, "10:40~10:50 사내 미팅"), appointment(4, "11:30~12:00 입사 회의"),
            appointment(5, "10:00~12:00 회의실 예약"), appointment(6, "09:00~12:00 회의록 작성"),
            appointment(7, "09:00~10:00 내일 회의", day.plusDays(1)),
            appointment(8, "10:00~11:00 보안 회의"),
        ) + (13..16).map { appointment(it, "$it:00~$it:30 자료 회의") }
        `when`(calendar.list(login)).thenReturn(events)
        val meetings = PlusInput("ASK", "오늘 미팅은 몇 건인가요?")
        val result = ask.collect(login, meetings)
        assertThat(result.sources).hasSize(6)
        assertThat(result.facts).contains(PlusFact("검색 일정", "8건"), PlusFact("확인된 겹침 시간", "30분"), PlusFact("제목상 시간 겹침", "3쌍"))
        assertThat(ask.answer(meetings, result) { "" }.draft).contains("8건")
        assertThat(ask.collect(login, PlusInput("ASK", "오늘 일정 수")).facts).contains(PlusFact("검색 일정", "10건"))
        assertThat(real.collect(login, PlusInput("SCHEDULE")).facts).contains(PlusFact("검색 일정", "11건"))
        for (q in listOf("오늘 회의 시간은 얼마나 겹치나요?", "How much do today's meetings overlap?")) {
            val input = PlusInput("ASK", q)
            val answer = ask.answer(input, ask.collect(login, input)) { reply() }
            assertThat(answer.draft).contains("30분", "10:30~11:00", "문서 분류 회의", "사무 회의")
        }
        `when`(calendar.list(login)).thenReturn(listOf(events.first(), appointment(19, "시간 미정 사내 회의")))
        val overlap = PlusInput("ASK", "오늘 겹치는 회의가 있나요?")
        val uncertain = ask.answer(overlap, ask.collect(login, overlap)) { error("unexpected model") }
        assertThat(uncertain.draft).contains("판단").doesNotContain("0분")
    }
}
