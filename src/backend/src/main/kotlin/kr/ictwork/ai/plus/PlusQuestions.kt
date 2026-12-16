package kr.ictwork.ai.plus

import com.fasterxml.jackson.core.JsonProcessingException
import com.fasterxml.jackson.databind.DeserializationFeature
import com.fasterxml.jackson.module.kotlin.jacksonObjectMapper
import org.springframework.beans.factory.annotation.Value
import org.springframework.stereotype.Service

/** ASK shares the ordinary, per-login office lookups. Only fixed labels and counts cross the model boundary. */
@Service
class PlusQuestions(
    private val context: PlusContextService,
    private val catalog: PlusCatalog,
    @Value("\${ictwork.review.model:qwen2.5:3b}") private val model: String,
) {
    private val json = jacksonObjectMapper()
        .enable(DeserializationFeature.FAIL_ON_TRAILING_TOKENS)
        .enable(DeserializationFeature.FAIL_ON_READING_DUP_TREE_KEY)

    private enum class Topic(val scope: String, val check: String, vararg val tags: String) {
        TODAY("현재 부서의 미완료 사무 업무 기준입니다.", "업무 상세 화면에서 종료 예정일과 진행 상태를 확인하세요.",
            "접수 대기", "긴급", "일반", "기한 경과", "일정 미정"),
        APPROVAL("내 결재함의 사무 문서 기준입니다.", "결재 순서와 반려·회수 이력을 원문에서 확인하세요.",
            "발송", "접수", "완료", "수정 사유 확인", "내 차례", "반려·회수", "긴급 표시"),
        SCHEDULE("개인 달력에 등록된 사무 일정의 제목 기준입니다.", "실제 회의 시각은 달력과 예약 내역에서 확인하세요.",
            "중요", "시간 확인 필요"),
        PEOPLE("열람할 수 있는 부서에서 담당 업무가 등록된 인원만 집계합니다.", "동명이인은 부서와 담당 업무로 구분하세요.",
            "문서 편집", "회의실 예약", "접수 지원", "공유 자료 정리", "교육 안내", "일정 조율"),
        ASSET("소속 범위에 등록된 사무용 IT 자산 기준입니다.", "대여 가능 여부는 사용 상태와 반출 기록을 함께 확인하세요.",
            "사용 중", "미사용", "정비 입고", "고장", "불용 대기", "반출 중"),
        DOCS("문서함의 파일명 검색 결과입니다. 본문은 검색하지 않습니다.", "수정일과 저장 위치를 원문에서 확인하세요.",
            "공유받은 문서", "부서 문서함"),
        OPS("담당자가 기록한 사무 서비스 상태 기준입니다.", "실시간 상태는 서비스별 최신 기록과 대조하세요.",
            "정상", "주의", "점검 중", "중단", "미사용"),
        DIAGRAM("현재 계정으로 열 수 있는 사무 구성도 기준입니다.", "원본에서 최근 저장 버전과 편집 권한을 확인하세요.",
            "저장 전", "편집 가능", "열람 가능"),
    }

    private data class Query(
        val topic: Topic, val label: String, val subject: String, val term: String = "", val requiredTag: String? = null,
        val teamOnly: Boolean = false,
    )

    // Whole-question matching keeps arbitrary search terms, names and instructions out of every model request.
    private val ending = Regex(
        """[이가은는을를]?(?:총|모두|현재|지금)?(?:몇[개건명대쌍]|건수|개수|수량|수|목록|현황|찾기|누구|어디)?""" +
            """(?:이나|정도|[이가은는을를])?(?:얼마나|몇분|언제)?(?:겹치|겹쳐|있|되|돼|인가|이야|인지|예|야|줘|죠|입니까)?""" +
            """(?:나요|는지|니|어|어요|요|가요|을까요|습니까|인데요)?(?:좀)?(?:알려|찾아|보여|확인해|정리해|검색해)?""" +
            """(?:줘|주세요|주실래요|줄래|줄래요|주실수있나요|봐|부탁드립니다|부탁해요)?$"""
    )

    private fun resolve(input: PlusInput): Query? {
        if (input.mode != "ASK") return null
        val question = input.text.replace(Regex("""\s+"""), "").trimEnd('?', '？', '.', '!')
            .replace("미팅", "회의").replace("금일", "오늘").replace("우리팀", "내부서")
            .replace("우리부서", "내부서").replace("내부서의", "내부서").replace("내부서에서", "내부서")
            .removePrefix("지금").removePrefix("현재")
            .replace("아직끝나지않은", "미완료").replace("끝내지못한", "미완료")
            .replace("부서의미완료", "부서미완료").removePrefix("볼수있는").removePrefix("열람가능한")
            .replace(Regex("""[은는을를]?누가(?:담당|맡)(?:하|했|고있|고계시)?(?:나요|죠|습니까|세요|해요|해)?$"""), "담당자")
            .replace(Regex("""[을를]?담당하는(?:사람|분)"""), "담당자")
        val key = when (question.lowercase()) {
            "howmanyurgenttasksaretheretoday" -> "긴급업무"
            "howmuchdotoday'smeetingsoverlap", "howmuchdotoday’smeetingsoverlap" -> "회의시간겹침"
            "howmanydiagramsarethere" -> "구성도"
            "반려·회수", "반려회수" -> question
            else -> question.replace(ending, "").removePrefix("오늘").removePrefix("현재")
                .removePrefix("기준으로").removePrefix("기준")
        }
        return when (key) {
            "긴급", "긴급업무", "긴급한업무", "미완료긴급업무", "부서긴급업무", "긴급한일", "내부서긴급업무", "긴급업무중미완료", "긴급요청" ->
                Query(Topic.TODAY, "미완료 긴급", "현재 부서의 미완료 긴급 사무 업무는", requiredTag = "긴급")
            "기한경과", "기한경과업무", "기한이지난업무", "기한지난업무", "마감이지난업무", "마감기한이지난업무", "기한을넘긴업무", "지연업무", "연체업무" ->
                Query(Topic.TODAY, "기한 경과", "기한을 넘긴 미완료 사무 업무는", requiredTag = "기한 경과")
            "마감", "마감업무", "마감인업무", "마감되는업무", "마감예정업무", "종료예정업무", "까지인업무" ->
                Query(Topic.TODAY, "부서 미완료", "오늘이 종료 예정일인 미완료 사무 업무는", term = "오늘 마감")
            "마감일누락", "마감일누락업무", "마감일이없는업무", "기한이없는업무", "기한누락업무", "종료예정일이없는업무", "마감일이누락된업무" ->
                Query(Topic.TODAY, "부서 미완료", "종료 예정일이 등록되지 않은 미완료 사무 업무는", term = "마감일 누락")
            "접수대기", "접수대기업무" -> Query(Topic.TODAY, "접수 대기", "접수 대기 중인 사무 업무는", requiredTag = "접수 대기")
            "미완료업무", "부서미완료업무", "내부서미완료업무", "미처리업무", "남은업무" -> Query(Topic.TODAY, "부서 미완료", "부서의 미완료 사무 업무는")
            "내결재", "결재대기", "내결재대기", "내결재대기문서", "결재대기문서", "내가결재할문서", "결재할문서",
            "내가결재해야할문서", "결재대기중인문서", "내결재차례인문서", "내결재함에대기중인문서", "결재대기중", "내결재대기중인문서",
            "내결재를기다리는문서", "결재를기다리는문서", "내결재함", "결재대기건", "내결재대기건" ->
                Query(Topic.APPROVAL, "내 차례", "지금 내 결재 차례인 사무 문서는")
            "긴급결재", "내긴급결재" -> Query(Topic.APPROVAL, "긴급 표시", "내 결재함에서 긴급 표시된 사무 문서는")
            "반려회수", "반려·회수", "반려회수문서" -> Query(Topic.APPROVAL, "반려·회수", "반려·회수된 사무 문서는")
            "회의", "회의시간", "회의겹침", "회의시간겹침", "회의충돌", "겹치는회의", "겹치는회의시간", "일정", "일정충돌", "겹치는일정", "일정겹침",
            "회의일정", "회의시간이겹치는구간", "겹치는회의일정", "개인일정", "내일정", "예정된회의", "등록된일정", "등록된회의" -> {
                val meeting = "회의" in key
                val overlap = "겹" in question || "충돌" in question || "겹" in key
                val name = if (meeting) "회의" else "일정"
                Query(Topic.SCHEDULE, if (overlap) "확인된 겹침 시간" else "검색 일정",
                    if (overlap) "오늘 시간이 겹치는 $name" else if (meeting) "오늘 등록된 회의는" else "오늘 등록된 일정은", name)
            }
            "내부서인원", "내부서담당자", "내부서팀원", "팀인원", "팀원", "내부서구성원", "내부서역할", "내부서사람", "내부서" ->
                Query(Topic.PEOPLE, "담당자", "내 부서에서 사무 담당 업무가 등록된 인원은", teamOnly = true)
            "내부서사무자산", "내부서사무용자산", "사무자산", "사무용자산", "사무it자산", "사무IT자산", "자산", "IT자산", "사무장비" ->
                Query(Topic.ASSET, "소속 범위", "등록된 사무용 IT 자산은")
            "사용중인사무자산", "사용중인자산", "사용중자산" -> Query(Topic.ASSET, "사용 중", "사용 중인 사무 자산은", requiredTag = "사용 중")
            "반출중인사무자산", "반출중인자산", "반출중자산" -> Query(Topic.ASSET, "반출 중", "반출 중인 사무 자산은", requiredTag = "반출 중")
            "사무서비스", "서비스" -> Query(Topic.OPS, "조회 범위", "조회 가능한 사무 서비스는")
            "정상서비스", "정상사무서비스", "사무서비스정상", "사무서비스중정상", "정상인사무서비스", "정상상태인사무서비스", "사무서비스중정상인것" ->
                Query(Topic.OPS, "정상", "정상으로 기록된 사무 서비스는", term = "정상", requiredTag = "정상")
            "구성도", "사무구성도", "사무용구성도" -> Query(Topic.DIAGRAM, "구성도", "조회 가능한 사무 구성도는")
            "편집가능한구성도", "편집가능한사무구성도", "편집가능구성도" ->
                Query(Topic.DIAGRAM, "편집 가능", "편집 가능한 사무 구성도는", requiredTag = "편집 가능")
            else -> search(key)
        }
    }

    private fun search(key: String): Query? {
        val ownTeam = key.startsWith("내부서")
        val job = key.removePrefix("내부서").removeSuffix("담당자").removeSuffix("담당")
        val role = Topic.PEOPLE.tags.firstOrNull { it.replace(" ", "") == job && "담당" in key }
        if (role != null || key in setOf("담당자", "사무담당자", "업무담당자")) {
            val subject = (if (ownTeam) "내 부서의 " else "") + (role?.plus(" ") ?: "사무 업무 ") + "담당자는"
            return Query(Topic.PEOPLE, "담당자", subject, role.orEmpty(), teamOnly = ownTeam)
        }
        val asset = listOf("노트북", "모니터", "프린터", "스캐너", "복합기", "데스크톱", "키보드", "마우스")
            .firstOrNull { it == key.removePrefix("사무용") }
        if (asset != null) return Query(Topic.ASSET, "소속 범위", "‘$asset’ 검색 결과는", asset)
        if (key in setOf("문서", "사무문서", "파일", "최근문서")) return Query(Topic.DOCS, "파일명 일치", "파일명 검색 결과는")
        val title = key.removePrefix("문서함에서").removePrefix("문서함").removeSuffix("문서")
            .removeSuffix("파일").removeSuffix("관련").trim('‘', '’', '"', '\'')
        val doc = listOf("회의록", "주간 회의록", "회의실 예약", "회의실 예약 안내", "회의", "교육", "교육 자료", "프린터", "프린터 이용 현황",
            "노트북 대여 신청서", "노트북 대여", "신청서", "신규 입사자 교육 일정", "문서함 분류 기준")
            .firstOrNull { it.replace(" ", "") == title || it.replace(" ", "") == key }
        return doc?.let { Query(Topic.DOCS, "파일명 일치", "파일명에 ‘$it’이 포함된 검색 결과는", it) }
    }

    private val unsupported = "부서 업무, 내 결재, 오늘 일정, 담당자, 사무 자산, 문서, 서비스, 구성도 중 한 가지를 질문해 주세요. " +
        "예를 들어 ‘오늘 회의는 몇 건인가요?’ 또는 ‘교육 관련 문서를 찾아줘’처럼 입력하세요."
    private val noEvidence = "현재 권한과 검색 조건으로 답을 확인할 근거가 부족합니다."

    fun collect(login: String, input: PlusInput): PlusContext {
        val query = resolve(input) ?: return PlusContext("근거 질의응답", emptyList(), emptyList(),
            listOf(unsupported, "예를 들어 ‘오늘 긴급 업무가 몇 건인가요?’라고 질문해 보세요."))
        return when (query.topic) {
            Topic.OPS -> catalog.operations(login, query.term)
            Topic.DIAGRAM -> catalog.diagrams(login, query.term)
            Topic.APPROVAL -> context.approvalEvidence(login, query.label)
            Topic.SCHEDULE -> context.todaySchedule(login, query.term == "회의")
            Topic.PEOPLE -> if (query.teamOnly) context.teamPeople(login, query.term)
                else context.collect(login, PlusInput("PEOPLE", query.term))
            Topic.TODAY -> if (query.term.isEmpty()) context.collect(login, PlusInput("TODAY"))
                else context.dueTasks(login, missing = query.term == "마감일 누락")
            else -> context.collect(login, PlusInput(query.topic.name, query.term))
        }
    }

    fun answer(input: PlusInput, context: PlusContext, generate: (String) -> String): PlusDraft {
        fun abstain(text: String) = PlusDraft(text, "LOCAL", "local", "근거를 확인할 수 없어 생성을 생략했습니다.")
        val query = resolve(input) ?: return abstain(unsupported)
        val fact = context.facts.singleOrNull { it.label == query.label } ?: return abstain(noEvidence)
        val count = fact.value.removePrefix("사무 서비스 ")
        val unit = when {
            query.topic == Topic.PEOPLE -> "명"
            query.topic == Topic.ASSET -> "대"
            query.label == "확인된 겹침 시간" -> "분"
            else -> "건"
        }
        if (!count.matches(Regex("""(?:0|[1-9]\d{0,8})$unit""")) || context.sources.isEmpty()) return abstain(noEvidence)
        val overlap = query.label == "확인된 겹침 시간"
        val direct = if (overlap) {
            val uncertain = context.facts.any { it.label == "같은 날 시간 미상" && it.value != "0쌍" }
            if (uncertain && count == "0분") return abstain("시간이 등록되지 않은 일정이 있어 겹침 여부를 판단하기 어렵습니다.")
            "오늘 ${query.term} 제목에 적힌 시간 기준으로 총 ${count} 겹칩니다." +
                if (uncertain) " 시간이 불명확한 일정은 제외했습니다." else ""
        } else "${query.subject} ${count}입니다."
        val candidates = context.sources.take(6).mapIndexedNotNull { i, row ->
            val parts = row.detail.split(" · ").map { it.removeSuffix(" 담당").substringBefore(" 20") }
            val tags = query.topic.tags.filter { it in parts }
            val required = if (query.topic == Topic.APPROVAL) query.label else query.requiredTag
            if ((required != null && required !in tags) || (overlap && "분 겹침)" !in row.detail)) null else i to tags
        }
        val notes = listOf(query.topic.scope, query.topic.check)
        fun render(index: Int?, check: Int): String = buildString {
            appendLine(direct)
            if (index != null) {
                val row = context.sources[index]
                appendLine("관련 자료 [${index + 1}] ${row.title} · ${row.detail}")
                if (overlap) {
                    val interval = row.detail.substringBefore(" · ")
                    context.sources.firstOrNull { it !== row && it.detail.substringBefore(" · ") == interval }
                        ?.let { appendLine("함께 확인  " + it.title) }
                }
            } else appendLine("집계 근거  ${fact.label} ${fact.value}")
            append(notes[check])
        }
        fun local(reason: String) = PlusDraft(render(candidates.firstOrNull()?.first, 0), "LOCAL", "local", reason)
        if (candidates.isEmpty() || count.startsWith('0')) return local("조회한 집계로 답했습니다.")

        // The callback also handles the external preview handshake. Do not catch its exceptions.
        val raw = generate(body(query, count, candidates, notes))
        val selection = parse(raw, candidates.size, notes.size)
            ?: return local("모델 선택을 확인하지 못해 조회한 자료와 규칙으로 답했습니다.")
        return PlusDraft(render(candidates[selection.first].first, selection.second), "MODEL", "",
            "조회 수치로 답하고 AI가 관련 자료와 설명을 골랐습니다.")
    }

    private fun body(query: Query, count: String, candidates: List<Pair<Int, List<String>>>, notes: List<String>): String {
        val data = mapOf(
            "항목" to query.subject, "조회값" to count,
            "자료" to candidates.mapIndexed { i, entry -> mapOf("pick" to i + 1, "분류" to entry.second) },
            "설명" to notes.mapIndexed { i, note -> mapOf("check" to i + 1, "내용" to note) },
        )
        fun choice(n: Int) = mapOf("type" to "integer", "enum" to (1..n).toList())
        return json.writeValueAsString(mapOf(
            "model" to model, "stream" to false, "think" to false,
            "messages" to listOf(
                mapOf("role" to "system", "content" to "사무 질의의 조회값과 가장 관련 있는 자료 pick과 설명 check를 선택한다. JSON 객체 하나만 출력한다."),
                mapOf("role" to "user", "content" to json.writeValueAsString(data)),
            ),
            "format" to mapOf("type" to "object", "additionalProperties" to false, "required" to listOf("pick", "check"),
                "properties" to mapOf("pick" to choice(candidates.size), "check" to choice(notes.size))),
            "options" to mapOf("temperature" to 0, "seed" to 42, "num_predict" to 65),
        ))
    }

    private fun parse(raw: String, rows: Int, notes: Int): Pair<Int, Int>? {
        if (raw.isBlank() || raw.length > 65536) return null
        return try {
            val reply = json.readTree(raw)
            if (reply.hasNonNull("error") || !reply.path("done").booleanValue() ||
                reply.has("done_reason") && reply.path("done_reason").textValue() != "stop") return null
            val content = reply.at("/message/content").textValue() ?: return null
            val choice = json.readTree(content)
            val pick = choice.path("pick")
            val check = choice.path("check")
            if (choice.size() != 2 || !pick.isInt || !check.isInt ||
                pick.intValue() !in 1..rows || check.intValue() !in 1..notes) return null
            (pick.intValue() - 1) to (check.intValue() - 1)
        } catch (_: JsonProcessingException) {
            null
        }
    }
}
