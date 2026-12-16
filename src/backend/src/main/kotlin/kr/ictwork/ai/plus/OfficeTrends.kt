package kr.ictwork.ai.plus

import kr.ictwork.work.Priorities
import kr.ictwork.work.WorkItemRepository
import kr.ictwork.work.WorkQueryService
import kr.ictwork.work.WorkStatuses
import org.springframework.stereotype.Service
import org.springframework.transaction.annotation.Transactional
import java.time.Clock
import java.time.DayOfWeek
import java.time.LocalDate
import java.time.LocalDateTime
import java.time.temporal.TemporalAdjusters
import kotlin.math.roundToInt

/** Fixed dimensions and event timestamps only. No prompt text becomes a query or a route. */
@Service
class OfficeTrends(
    private val work: WorkQueryService,
    private val items: WorkItemRepository,
    private val context: PlusContextService,
    private val clock: Clock,
) {
    private data class Plan(
        val days: Int, val title: String?, val priority: String?, val projection: String, val nextWeek: Boolean,
    )

    private val periods = mapOf("7일" to 7, "일주일" to 7, "1주일" to 7, "1주" to 7, "주간" to 7,
        "30일" to 30, "한달" to 30, "1개월" to 30, "월간" to 30)
    private val titles = listOf("회의실예약", "회의실", "회의록", "회의", "교육", "문서함", "문서", "프린터", "인쇄", "대여",
        "노트북", "모니터", "스캐너", "복합기", "좌석", "설문", "발표", "공유", "입사", "일정조율")
    private val priorities = mapOf("긴급" to Priorities.URGENT, "일반" to Priorities.NORMAL)
    private val events = mapOf("접수" to "접수", "처리" to "완료", "완료" to "완료", "유입" to "유입", "신규" to "유입", "등록" to "유입")
    private val intents = listOf("추이", "추세", "동향", "변화", "증감", "비교", "전망", "예상", "예측", "통계", "분석", "보고서", "보고", "현황", "건수", "몇건")
    private val words = (periods.keys + titles + priorities.keys + events.keys + intents + listOf(
        "다음주", "다음7일", "향후7일", "앞으로7일", "최근", "지난", "이번", "직전", "이전", "대비", "동안", "간", "오늘포함",
        "우리부서", "내부서", "부서", "조회가능한", "사무", "업무량", "업무", "요청", "관련", "우선순위", "기준", "전체",
        "건수", "규모", "수", "량", "건", "과", "와", "의", "가", "이", "도", "은", "는", "을", "를", "만", "한", "된", "및", "하고",
        "으로", "로", "까지", "어떻게", "되나요", "어때", "얼마나", "될까", "몇건", "인가요", "인지", "해", "정리해", "만들어",
        "작성해", "알려", "보여", "줘", "주세요", "요", "줘요", "부탁해", "부탁드립니다", "줘봐", ",", "·", "/",
    )).sortedByDescending { it.length }

    // Consume the whole question. Unknown names, dimensions, unsupported dates and instructions fail closed.
    private fun parse(question: String): Plan? {
        val text = question.replace(Regex("""\s+"""), "").trimEnd('?', '？', '.', '!')
        val tokens = mutableSetOf<String>()
        var index = 0
        while (index < text.length) {
            val token = words.firstOrNull { text.startsWith(it, index) } ?: return null
            tokens.add(token)
            index += token.length
        }
        if (tokens.none { it in intents }) return null
        val lengths = tokens.mapNotNull(periods::get).distinct()
        val subjects = tokens.filter { it in titles }
        val levels = tokens.mapNotNull(priorities::get)
        if (lengths.size > 1 || subjects.size > 1 || levels.size > 1) return null
        val metric = tokens.mapNotNull(events::get).distinct().singleOrNull() ?: "유입"
        return Plan(lengths.firstOrNull() ?: 7, subjects.firstOrNull(), levels.firstOrNull(), metric, "다음주" in tokens)
    }

    private data class Event(val id: Long, val title: String, val kind: String, val at: LocalDateTime) {
        val date: LocalDate get() = at.toLocalDate()
    }

    @Transactional(readOnly = true)
    fun analyze(login: String, question: String): PlusContext {
        val plan = parse(question) ?: return PlusContext("사무 업무 추이", emptyList(), emptyList(),
            listOf("기간은 최근 7일 또는 30일로 지정하세요. 예를 들어 ‘최근 7일 긴급 업무 추이와 다음 주 예상은?’이라고 물어보세요."))
        val now = LocalDateTime.now(clock)
        val today = now.toLocalDate()
        val days = plan.days.toLong()
        val start = today.minusDays(days - 1)
        val prior = start.minusDays(days)
        val forecastStart = if (plan.nextWeek) today.with(TemporalAdjusters.next(DayOfWeek.MONDAY)) else today.plusDays(1)
        val topic = when (plan.title) {
            "회의실예약" -> "회의실 예약"
            "일정조율" -> "일정 조율"
            else -> plan.title
        }
        val scope = listOfNotNull(priorities.entries.firstOrNull { it.value == plan.priority }?.key, topic, "사무 업무").joinToString(" ")
        val heading = "$scope 추이 · 최근 ${days}일"
        val period = "직전 $prior~${start.minusDays(1)} · 최근 $start~$today (오늘은 조회 시점까지)"
        val visible = work.departmentItems(login).filter { row ->
            context.officeTitle(row.title) && (plan.priority == null || row.priority == plan.priority) &&
                (plan.title == null || plan.title in row.title.replace(" ", ""))
        }.associateBy { it.id }
        val rows = if (visible.isEmpty()) emptyList() else items.findByIdIn(visible.keys)
        val records = buildList<Event> {
            for (item in rows.distinctBy { it.id }) {
                val id = item.id ?: continue
                val row = visible[id] ?: continue
                if (row.departmentId != item.departmentId || row.requestId != item.requestId ||
                    row.priority != item.priority || row.status != item.status) continue
                val created = item.createdAt ?: continue
                fun record(kind: String, at: LocalDateTime?) {
                    if (at != null && at >= created && at <= now && at.toLocalDate() >= prior) {
                        add(Event(id, row.title, kind, at))
                    }
                }
                record("유입", created)
                record("접수", item.receivedAt)
                if (item.status == WorkStatuses.DONE) record("완료", item.completedAt)
            }
        }.sortedWith(compareByDescending<Event> { it.at }.thenBy { it.id })
        if (records.isEmpty()) return PlusContext(heading, emptyList(), emptyList(),
            listOf("열람 가능한 사무 처리 건에서 해당 기간의 이력을 확인하지 못해 비교와 전망을 보류합니다.", period))

        val split = records.groupBy { it.kind to (it.date >= start) }
        val facts = mutableListOf<PlusFact>()
        val examples = linkedMapOf<Long, Event>()
        for (kind in listOf(plan.projection, "유입", "접수", "완료").distinct()) {
            val before = split[kind to false].orEmpty()
            val after = split[kind to true].orEmpty()
            for (group in listOf(after, before)) {
                group.firstOrNull { it.id !in examples }?.let { examples[it.id] = it }
            }
            fun count(group: List<Event>) = if (group.isEmpty()) "기록 없음" else "${group.size}건"
            val change = after.size - before.size
            val delta = when {
                before.isEmpty() || after.isEmpty() -> "비교 보류"
                change > 0 -> "${change}건 증가"
                change < 0 -> "${-change}건 감소"
                else -> "동일"
            }
            facts.add(PlusFact("$kind · 직전 → 최근", "${count(before)} → ${count(after)} ($delta)"))
        }
        // Do not extrapolate from a single import burst. A projection is a volume baseline, not a prediction of capacity.
        val sample = records.filter { it.kind == plan.projection }
        val dates = sample.map { it.date }.toSet()
        val enough = sample.size >= 14 && dates.count { it < start } * 2 >= days && dates.count { it >= start } * 2 >= days
        val metric = plan.projection
        val baseline = if (enough) "약 ${(sample.size * 7.0 / (2 * days)).roundToInt()}건" else "이력 부족 · 보류"
        facts.add(PlusFact("$metric 전망 · 7일", baseline))
        val sources = (examples.values + records).distinctBy { it.id }.take(4).map { event ->
            val detail = records.filter { it.id == event.id }.sortedBy { it.at }.joinToString(" · ") { "${it.kind} ${it.date}" }
            PlusSource(event.title, detail, "/work/items/${event.id}")
        }
        return PlusContext(heading, facts, sources, listOf(
            period,
            "열람 가능한 부서의 처리 건별로 생성일(유입), 접수일, 완료일을 따로 셉니다. 우선순위는 현재 값입니다.",
            "기록이 없으면 0건으로 단정하지 않습니다. 링크는 집계에 포함된 사례입니다.",
            if (enough) "$forecastStart~${forecastStart.plusDays(6)} $metric 전망은 ${days * 2}일간 ${sample.size}건의 " +
                "일평균에 7을 곱해 반올림했습니다. 휴일과 계절성은 반영하지 않았습니다."
            else "$metric 전망은 두 기간에 각각 절반 이상의 날짜에 기록이 있고 합계가 14건 이상일 때만 계산합니다.",
        ))
    }
}
