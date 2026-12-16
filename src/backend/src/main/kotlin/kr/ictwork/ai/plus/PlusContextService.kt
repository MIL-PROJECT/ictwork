package kr.ictwork.ai.plus

import kr.ictwork.admin.AccessPolicy
import kr.ictwork.admin.badRequest
import kr.ictwork.ai.AiSourceAccess
import kr.ictwork.approval.ApprovalService
import kr.ictwork.approval.DocStatuses
import kr.ictwork.approval.DocTypes
import kr.ictwork.calendar.CalendarEventResponse
import kr.ictwork.calendar.CalendarEventService
import kr.ictwork.docbox.DocBoxService
import kr.ictwork.docbox.DocKinds
import kr.ictwork.docbox.DocSearchItem
import kr.ictwork.equipment.CarryOuts
import kr.ictwork.equipment.Equipment
import kr.ictwork.equipment.EquipmentListQuery
import kr.ictwork.equipment.EquipmentService
import kr.ictwork.equipment.EquipmentStatuses
import kr.ictwork.holiday.PublicHolidayRepository
import kr.ictwork.org.PersonnelRepository
import kr.ictwork.work.Priorities
import kr.ictwork.work.WorkFacts
import kr.ictwork.work.WorkItemRepository
import kr.ictwork.work.WorkJudge
import kr.ictwork.work.WorkQueryService
import kr.ictwork.work.WorkStatuses
import kr.ictwork.work.facts
import org.springframework.stereotype.Service
import org.springframework.transaction.annotation.Transactional
import java.time.Clock
import java.time.LocalDate
import java.time.LocalDateTime
import java.time.LocalTime
import java.time.temporal.ChronoUnit

/** Source ids stay in local routes. No request bodies, file contents or contact fields enter the draft. */
@Service
@Transactional(readOnly = true)
class PlusContextService(
    private val access: AccessPolicy,
    private val aiAccess: AiSourceAccess,
    private val work: WorkQueryService,
    private val items: WorkItemRepository,
    private val approvals: ApprovalService,
    private val calendar: CalendarEventService,
    private val holidays: PublicHolidayRepository,
    private val personnel: PersonnelRepository,
    private val equipment: EquipmentService,
    private val docs: DocBoxService,
    private val clock: Clock,
) {
    fun collect(login: String, input: PlusInput): PlusContext {
        val term = input.text.trim()
        val result = when (input.mode) {
            "TODAY" -> today(login, term, input.focusId)
            "APPROVAL" -> approval(login, term)
            "SCHEDULE" -> schedule(login, term)
            "PEOPLE" -> people(login, term)
            "ASSET" -> assets(login, term)
            "DOCS" -> documents(login, term)
            else -> throw badRequest("PLUS_MODE", "지원하지 않는 조회입니다.")
        }
        return if (result.sources.isNotEmpty()) result else result.copy(
            actions = listOf("현재 계정이 열람할 수 있는 사무 자료 중 조건에 맞는 출처가 없습니다. 조회 범위와 검색어를 확인하세요.")
        )
    }

    // Only use office titles. Exclude technical identifiers, contact strings and sensitive labels
    // before matching the query or counting rows, so queries cannot probe omitted fields.
    private val office = Regex("사무|사내|문서|공유|프린터|인쇄|복합기|노트북|모니터|스캐너|교육|설문|회의|발표|좌석|입사|업무 보고|자료 정리|자료 배포|접수 지원|일정 조율|대여 현황표")
    private val excluded = Regex(
        """(?i)대대|중대|부대|장병|훈련|전술|전장|국방|작전|무전|무기|탄약|전투|사격|지휘|군사|당직|경계|""" +
            """간부|신병|전입|정신전력|분대|부사관|보급|기밀|비밀|보안|암호|인증|연락처|전화번호|주민|계정|비번|토큰|일련번호|사번|아이디|""" +
            """password|passwd|secret|token|api.?key|bearer|https?://|@|ip[_ ]|(?:pwd|id|login|user|serial)\s*[:=]|""" +
            """\d{5}|(?:\d{1,3}\.){3}\d|(?:\d[ .()-]?){9,}|(?:[a-f0-9]{2}[:-]){5}[a-f0-9]{2}|[a-z0-9_-]{16,}|[\p{C}]"""
    )
    fun officeTitle(title: String) = office.containsMatchIn(title) && !excluded.containsMatchIn(title)
    private fun matches(term: String, vararg fields: String) =
        term.isEmpty() || fields.any { it.contains(term, ignoreCase = true) }

    private val states = mapOf(
        WorkStatuses.RECEIVED to "접수 대기", WorkStatuses.APPROVED to "접수", WorkStatuses.IN_APPROVAL to "결재 중",
        WorkStatuses.PLANNED to "계획", WorkStatuses.DONE to "완료", WorkStatuses.REJECTED to "반려", WorkStatuses.TRANSFERRED to "이송"
    )
    private fun priority(value: String?) = when (value) {
        Priorities.URGENT -> "긴급"
        Priorities.NORMAL -> "일반"
        else -> ""
    }
    private data class Task(val title: String, val facts: WorkFacts, val preferred: LocalDate?)

    fun dueTasks(login: String, missing: Boolean) = today(login, "", null, missing)

    private fun today(login: String, term: String, focus: Long?, missingDeadline: Boolean? = null): PlusContext {
        val now = LocalDateTime.now(clock)
        val date = now.toLocalDate()
        fun accepts(title: String, status: String, level: String) =
            officeTitle(title) && matches(term, title, states[status].orEmpty(), priority(level))
        val rows = if (focus != null) {
            // A receiving department cannot use requester-side access to see another recipient's item.
            val judge = aiAccess.judge(access.actor(login))
            val item = items.findById(focus).orElse(null)?.takeIf { judge.itemOk(it) }
            listOfNotNull(item?.let {
                val request = work.item(login, focus).request
                if (accepts(request.title, it.status, it.priority)) Task(request.title, it.facts(), request.schedule.startDate) else null
            })
        } else {
            // Department list already enforces workScope. Load only matching facts in one batch
            // to use exactly the dashboard deadline rules, including end time and midnight.
            val visible = work.departmentItems(login).filter {
                it.status in WorkJudge.OPEN && accepts(it.title, it.status, it.priority)
            }.associateBy { it.id }
            items.findByIdIn(visible.keys).map { item ->
                val f = item.facts()
                val row = visible.getValue(f.id)
                Task(row.title, f, row.requestedSchedule?.startDate)
            }.filter { row ->
                when (missingDeadline) {
                    true -> row.facts.endDate == null
                    false -> row.facts.endDate == date
                    null -> true
                }
            }
        }
        val ordered = rows.sortedWith(compareByDescending<Task> { WorkJudge.isUrgentOpen(it.facts) }
            .thenByDescending { WorkJudge.isOverdue(it.facts, now) }
            .thenBy { it.facts.endDate ?: it.preferred ?: LocalDate.MAX }.thenBy { it.facts.id })
        val urgent = rows.count { WorkJudge.isUrgentOpen(it.facts) }
        val overdue = rows.count { WorkJudge.isOverdue(it.facts, now) }
        val waiting = rows.count { it.facts.status == WorkStatuses.RECEIVED }
        val sources = ordered.take(6).map { (title, f, preferred) ->
            val timing = when {
                WorkJudge.isOverdue(f, now) -> "기한 경과 " + f.endDate
                f.endDate != null -> "종료 예정 " + f.endDate
                preferred != null -> "희망일 " + preferred
                else -> "일정 미정"
            }
            PlusSource(title, listOf(states.getValue(f.status), priority(f.priority), timing).joinToString(" · "), "/work/items/" + f.id)
        }
        val heading = when {
            missingDeadline == true -> "종료 예정일 미등록 업무 · $date"
            missingDeadline == false -> "오늘 종료 예정 업무 · $date"
            focus == null -> "오늘의 업무 브리핑 · $date"
            else -> "선택한 처리 건"
        }
        return PlusContext(heading,
            listOf(PlusFact(if (focus == null) "부서 미완료" else "선택 업무", "${rows.size}건"),
                PlusFact("미완료 긴급", "${urgent}건"), PlusFact("기한 경과", "${overdue}건"), PlusFact("접수 대기", "${waiting}건")),
            sources, buildList {
                if (urgent > 0) add("긴급으로 등록된 건의 요청 사유와 담당자를 먼저 대조하세요.")
                if (overdue > 0) add("종료 예정이 지난 건의 진행 상황과 변경 일정을 확인하세요.")
                if (waiting > 0) add("접수 전 요청자가 적은 희망일과 실제 가능한 일정을 비교하세요.")
                if (isEmpty()) add("상세 화면에서 최신 상태와 처리 이력을 확인하세요.")
            })
    }

    fun approvalEvidence(login: String, label: String) = approval(login, "", label)

    private fun approval(login: String, term: String, label: String? = null): PlusContext {
        val kinds = mapOf(DocTypes.SEND to "발송", DocTypes.RECEIVE to "접수", DocTypes.COMPLETE to "완료")
        val rows = approvals.myTurn(login).filter {
            officeTitle(it.title) && matches(term, it.title, kinds[it.docType].orEmpty(), priority(it.priority))
        }
        fun isReturned(status: String) = status == DocStatuses.REJECTED || status == DocStatuses.WITHDRAWN
        val returned = rows.count { isReturned(it.status) }
        // The inbox includes returned documents as well as pending approvals. Match before taking examples.
        val matching = when (label) {
            "내 차례" -> rows.filterNot { isReturned(it.status) }
            "반려·회수" -> rows.filter { isReturned(it.status) }
            "긴급 표시" -> rows.filter { it.priority == Priorities.URGENT }
            else -> rows
        }
        val sources = matching.take(6).map { row ->
            val detail = approvals.detail(login, row.id)
            val subject = detail.subject
            val check = when {
                detail.resubmittable -> "수정 사유 확인"
                row.docType == DocTypes.COMPLETE -> "완료 근거 대조"
                subject?.request?.assignees.isNullOrEmpty() -> "담당자 확인"
                subject?.request?.startDate == null -> "요청 일정 확인"
                else -> "요청 시작일 " + subject.request.startDate
            }
            val files = subject?.let { "첨부 " + (it.requestAttachments.size + it.itemAttachments.size) + "건" }
            PlusSource(row.title, listOfNotNull(kinds[row.docType], label, check, files).joinToString(" · "), "/approvals/docs/" + row.id)
        }
        return PlusContext("내 결재 검토 체크리스트",
            listOf(PlusFact("내 차례", (rows.size - returned).toString() + "건"), PlusFact("반려·회수", returned.toString() + "건"),
                PlusFact("긴급 표시", rows.count { it.priority == Priorities.URGENT }.toString() + "건")),
            sources, buildList {
                if (returned > 0) add("반려·회수 이력에서 수정할 항목을 확인하세요.")
                add("원문에서 요청 목적과 담당자, 일정이 일치하는지 대조하세요.")
                add("첨부가 필요한 문서인지 확인하고 결재선과 수신 범위를 검토하세요.")
            })
    }

    private val timeRange = Regex("""^([01]?\d|2[0-3]):([0-5]\d)\s*[~～–-]\s*([01]?\d|2[0-3]):([0-5]\d)(?!\d)""")
    private data class Appointment(val event: CalendarEventResponse, val days: List<LocalDate>, val start: LocalTime?, val end: LocalTime?)

    fun todaySchedule(login: String, meetingsOnly: Boolean) =
        schedule(login, "", todayOnly = true, meetingsOnly = meetingsOnly)

    private val meeting = Regex("회의(?!록|실)|미팅")
    private fun schedule(login: String, term: String, todayOnly: Boolean = false, meetingsOnly: Boolean = false): PlusContext {
        val first = LocalDate.now(clock)
        val days = if (todayOnly) listOf(first) else (0L..13L).map { first.plusDays(it) }
        val closed = holidays.findByDateBetweenOrderByDateAsc(first, days.last()).map { it.date }.toSet()
        val events = calendar.list(login).mapNotNull { event ->
            if (!officeTitle(event.title) || (meetingsOnly && !meeting.containsMatchIn(event.title))) return@mapNotNull null
            val active = days.filter { it in event.startDate..event.endDate && (!event.weekdaysOnly || it.dayOfWeek.value <= 5 && it !in closed) }
            if (active.isEmpty()) return@mapNotNull null
            // The calendar stores dates only. A single-day, explicit title range gives a time hint.
            val range = timeRange.find(event.title)?.groupValues?.takeIf { event.startDate == event.endDate }
            val start = range?.let { LocalTime.of(it[1].toInt(), it[2].toInt()) }
            val end = range?.let { LocalTime.of(it[3].toInt(), it[4].toInt()) }
            val valid = start != null && end != null && end > start
            Appointment(event, active, start.takeIf { valid }, end.takeIf { valid })
        }.sortedWith(compareBy<Appointment> { it.days.first() }.thenBy { it.start ?: LocalTime.MAX }.thenBy { it.event.id })
        val found = events.filter { matches(term, it.event.title, it.days.first().toString()) }
        val selected = found.map { it.event.id }.toSet()
        var conflicts = 0
        var uncertain = 0
        val overlap = linkedMapOf<Appointment, String>()
        for ((index, a) in events.withIndex()) for (i in index + 1 until events.size) {
            val b = events[i]
            if (b.days.first() > a.days.last()) break
            if (a.event.id !in selected && b.event.id !in selected) continue
            val day = a.days.firstOrNull { it in b.days } ?: continue
            if (a.start == null || a.end == null || b.start == null || b.end == null) {
                uncertain++
                continue
            }
            val start = maxOf(a.start, b.start)
            val end = minOf(a.end, b.end)
            if (start >= end) continue
            conflicts++
            val note = "$day $start~$end (" + ChronoUnit.MINUTES.between(start, end) + "분 겹침)"
            overlap.putIfAbsent(a, note)
            overlap.putIfAbsent(b, note)
        }
        val sources = (overlap.keys + found).take(6).map { a ->
            val dates = listOf(a.days.first(), a.days.last()).distinct().joinToString("~")
            val detail = overlap[a] ?: dates + if (a.start == null) " · 시간 확인 필요" else ""
            PlusSource(a.event.title, detail + if (a.event.important) " · 중요" else "", "/calendar")
        }
        val heading = when {
            meetingsOnly -> "오늘 회의 · $first"
            todayOnly -> "오늘 일정 · $first"
            else -> "개인 일정 · 오늘부터 14일"
        }
        val facts = mutableListOf(PlusFact("검색 일정", found.size.toString() + "건"),
            PlusFact("제목상 시간 겹침", conflicts.toString() + "쌍"), PlusFact("같은 날 시간 미상", uncertain.toString() + "쌍"))
        if (todayOnly) {
            // Sweep half-open time ranges before the source limit. Three concurrent events count each minute once.
            val changes = IntArray(24 * 60)
            for (a in found) if (a.start != null && a.end != null) {
                changes[a.start.toSecondOfDay() / 60]++
                changes[a.end.toSecondOfDay() / 60]--
            }
            var active = 0
            val minutes = changes.count { delta ->
                active += delta
                active >= 2
            }
            facts.add(PlusFact("확인된 겹침 시간", "${minutes}분"))
        }
        return PlusContext(heading, facts, sources,
            listOf(if (conflicts > 0) "겹친 시간은 제목 기준입니다. 상대 일정과 실제 예약 시간을 달력에서 확인하세요."
                else "제목에 시간이 없는 일정은 참석 시간을 따로 확인하세요.",
                "개인 달력의 사무 일정 기준입니다. 참석자와 장소, 공유 자료를 확인하세요."))
    }

    private val role = Regex("""(?:\[가상] )?(문서 편집|공유 자료 정리|접수 지원|회의실 예약|교육 안내|일정 조율) 담당""")
    private val displayName = Regex("[가-힣]{2,10}")

    fun teamPeople(login: String, term: String) = people(login, term, teamOnly = true)

    private fun people(login: String, term: String, teamOnly: Boolean = false): PlusContext {
        val actor = access.actor(login)
        // A role is derived from the memo, so the public org chart alone never grants access.
        val scope = actor.affiliationScope()
        val rows = personnel.findAllByOrderByUpdatedAtDescIdDesc().mapNotNull { person ->
            if (!person.active || person.departmentId !in scope || actor.tree.find(person.departmentId)?.active != true) return@mapNotNull null
            if (teamOnly && person.departmentId != actor.personnelDepartmentId) return@mapNotNull null
            if (!displayName.matches(person.name)) return@mapNotNull null
            val task = role.matchEntire(person.memo.orEmpty())?.groupValues?.get(1) ?: return@mapNotNull null
            val team = if (person.departmentId == actor.personnelDepartmentId) "내 부서" else "조회 가능 부서"
            if (!matches(term, person.name, task + " 담당", team)) return@mapNotNull null
            PlusSource(person.name, "$task 담당 · $team", "/department/people")
        }.sortedWith(compareBy<PlusSource> { it.detail }.thenBy { it.title })
        val duplicates = rows.groupingBy { it.title }.eachCount().count { it.value > 1 }
        return PlusContext("사무 업무 담당자 찾기",
            listOf(PlusFact("담당자", rows.size.toString() + "명"), PlusFact("담당 업무", rows.map { it.detail.substringBefore(" ·") }.distinct().size.toString() + "종"),
                PlusFact("동명이인", duplicates.toString() + "그룹")),
            rows.take(6), listOf("인원 목록에서 이름과 담당 업무를 함께 확인하세요.", "배정 전 당사자의 가능 일정과 담당 범위를 확인하세요."))
    }

    private val assetNames = Regex("""(?:사무용 |공용 |회의실 |교육용 |문서 )?(?:모니터|프린터|스캐너|복합기|노트북|데스크톱|키보드|마우스)(?: \d{1,3}호?)?""")
    private val officeAlias = Regex("""(?:문서 편집석|교육실 보조 화면|공용 흑백 프린터|자료실 컬러 프린터|신청서 스캐너|(?:교육 실습|공용 대여) \d{1,2}호)""")
    private val assetStates = mapOf(EquipmentStatuses.IN_USE to "사용 중", EquipmentStatuses.UNUSED to "미사용",
        EquipmentStatuses.MAINTENANCE to "정비 입고", EquipmentStatuses.BROKEN to "고장",
        EquipmentStatuses.DISPOSAL_PENDING to "불용 대기", EquipmentStatuses.DISPOSED to "불용")
    private val checks = setOf(EquipmentStatuses.BROKEN, EquipmentStatuses.MAINTENANCE, EquipmentStatuses.DISPOSAL_PENDING)
    private val carryLabels = mapOf(CarryOuts.OUT to "반출 중", CarryOuts.RESERVED to "반출 예정")
    private fun assetTitle(asset: Equipment) = listOfNotNull(asset.name, asset.commonName?.takeIf(officeAlias::matches)).joinToString(" · ")

    private fun assets(login: String, term: String): PlusContext {
        val rows = equipment.listed(access.actor(login), EquipmentListQuery()).filter {
            val state = assetStates[it.status].orEmpty()
            assetNames.matches(it.name) && matches(term, assetTitle(it), state, state.replace(" ", ""), carryLabels[it.carryOut].orEmpty())
        }.sortedWith(compareByDescending<Equipment> { it.status in checks }
            .thenByDescending { it.status == EquipmentStatuses.UNUSED }.thenByDescending { it.editedAt }.thenBy { it.id })
        val review = rows.count { it.status in checks }
        return PlusContext("사무 IT 자산 현황",
            listOf(PlusFact("소속 범위", rows.size.toString() + "대"), PlusFact("사용 중", rows.count { it.status == EquipmentStatuses.IN_USE }.toString() + "대"),
                PlusFact("고장·입고·불용 대기", review.toString() + "대"), PlusFact("반출 중", rows.count { it.carryOut == CarryOuts.OUT }.toString() + "대")),
            rows.take(6).map { asset ->
                PlusSource(assetTitle(asset), listOfNotNull(assetStates[asset.status], carryLabels[asset.carryOut], "수정 " + asset.editedAt.toLocalDate()).joinToString(" · "),
                    "/department/equipment/" + asset.id)
            }, listOf(if (review > 0) "고장·입고·불용 대기 표시를 상세 기록과 대조하세요." else "최근 수정일과 현재 등록 상태를 대조하세요.",
                "반출 여부와 사용 상태는 별도 항목입니다. 대여 가능 여부는 담당자에게 확인하세요."))
    }

    private fun documents(login: String, term: String): PlusContext {
        // Search uses the native box/shared-root ACL and excludes trash. '.' finds filenames with extensions.
        val query = term.ifEmpty { "." }
        val results = if (query.codePointCount(0, query.length) <= DocBoxService.MAX_NAME) docs.search(login, query, null) else emptyList()
        val rows = results.filter { it.node.kind == DocKinds.FILE && it.node.system == null && officeTitle(it.node.name) }
            .sortedWith(compareByDescending<DocSearchItem> { it.node.updatedAt }.thenBy { it.node.id })
        val sources = rows.take(6).map { row ->
            val shared = row.via == DocBoxService.VIA_SHARED
            val box = if (shared) "shared=1" else "box=" + row.departmentId
            val parent = row.path.lastOrNull()?.let { "&folder=" + it.id }.orEmpty()
            val where = if (shared) "공유받은 문서" else "부서 문서함"
            PlusSource(row.node.name, "$where · 수정 " + row.node.updatedAt.toLocalDate(), "/department/docs?$box$parent&file=" + row.node.id)
        }
        return PlusContext("사무 문서 찾기 · 최근 수정순",
            listOf(PlusFact("파일명 일치", rows.size.toString() + "건"), PlusFact("공유 경로", rows.count { it.via == DocBoxService.VIA_SHARED }.toString() + "건"),
                PlusFact("바로 보기", rows.count { it.node.viewable }.toString() + "건")),
            sources, listOf("파일명 검색 결과에서 원문을 열고 최신 판인지 확인하세요.",
                "정리하거나 전달하기 전에 공유 범위와 같은 이름의 다른 파일을 확인하세요.") +
                if (results.size == DocBoxService.MAX_SEARCH) listOf("문서함 검색 상한에 도달했습니다. 검색어를 좁혀 주세요.") else emptyList())
    }
}
