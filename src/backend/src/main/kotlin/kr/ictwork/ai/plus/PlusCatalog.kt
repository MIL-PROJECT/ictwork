package kr.ictwork.ai.plus

import kr.ictwork.diagram.DiagramService
import kr.ictwork.operations.OperationsService
import org.springframework.stereotype.Service
import org.springframework.transaction.annotation.Transactional

@Service
@Transactional(readOnly = true)
class PlusCatalog(private val ops: OperationsService, private val drawings: DiagramService) {
    private val states = mapOf("NORMAL" to "정상", "WATCH" to "주의", "INSPECTION" to "점검 중", "FAULT" to "중단", "OFFLINE" to "미사용")

    // Allow only synthetic office services in the AI+ dataset. Use the user's ordinary scope.
    fun operations(login: String, term: String): PlusContext {
        val all = ops.list(login).items.filter { it.code.startsWith("OFFICE-") && it.category in setOf("문서 협업","사무 환경","회의 지원","교육 지원") }
        val rows = all.filter { listOf(it.name, it.category, states[it.status].orEmpty()).any { s -> s.contains(term, true) } }
        val normal = rows.count { it.status == "NORMAL" }
        val stats = rows.groupingBy { states[it.status].orEmpty() }.eachCount()
        return PlusContext("사무 서비스 현황",
            listOf(PlusFact("조회 범위", "사무 서비스 ${rows.size}건"), PlusFact("정상", "${normal}건"),
                PlusFact("상태 분포", stats.entries.joinToString(" · ") { "${it.key} ${it.value}" }.ifEmpty { "없음" })),
            rows.sortedBy { it.status == "NORMAL" }.take(6).map {
                PlusSource(it.name, "${it.category} · ${states[it.status]} · 기록 가동률 ${it.uptimePct}% · ${it.updatedAt.toLocalDate()}", "/operations")
            }, listOf("담당자가 기록한 가동률입니다. 실시간 측정값과 구분하세요.", "공유 전 최신 변경 기록을 확인하세요."))
    }

    fun diagrams(login: String, term: String): PlusContext {
        val rows = drawings.list(login).filter { it.name.startsWith("사무 · ") && it.name.contains(term, true) }
        val sources = rows.take(6).map {
            val latest = drawings.versions(login, it.id).firstOrNull()
            val version = if (latest == null) "저장 전" else "v${latest.versionNo} · ${latest.savedAt.toLocalDate()}"
            PlusSource(it.name, version + if (it.permission == "EDIT") " · 편집 가능" else " · 열람 가능", "/department/diagrams/${it.id}")
        }
        return PlusContext("사무 구성도 목록", listOf(PlusFact("구성도", "${rows.size}건"),
            PlusFact("편집 가능", "${rows.count { it.permission == "EDIT" }}건")), sources,
            listOf("도면 내부를 분석하지 않습니다. 이름과 최근 저장 이력을 사용합니다.", "원본을 열어 필요한 버전을 확인하세요."))
    }
}
