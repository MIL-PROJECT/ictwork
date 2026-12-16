package kr.ictwork.ai.plus

import kr.ictwork.admin.AccessPolicy
import kr.ictwork.ai.AiSourceAccess
import kr.ictwork.ai.AiSourceCatalog
import kr.ictwork.ai.AiSourceKey
import kr.ictwork.ai.AiSourceTypes
import kr.ictwork.ai.AiTextExtractor
import kr.ictwork.ai.ExtractFailedException
import kr.ictwork.docbox.DocBoxService
import kr.ictwork.docbox.DocKinds
import kr.ictwork.docbox.DocNodeRepository
import kr.ictwork.file.FilePurposes
import org.springframework.stereotype.Service
import org.springframework.transaction.annotation.Transactional
import java.security.MessageDigest
import java.text.Normalizer
import java.time.LocalDate
import java.time.format.DateTimeParseException
import java.util.HexFormat

/** Read the current file bodies even when the embedding runtime is offline. Nothing is cached across requests. */
@Service
class OfficeRetrieval(
    private val access: AccessPolicy,
    private val docs: DocBoxService,
    private val nodes: DocNodeRepository,
    private val ai: AiSourceAccess,
    private val catalog: AiSourceCatalog,
    private val extractor: AiTextExtractor,
) {
    @Transactional(readOnly = true)
    fun search(login: String, question: String): PlusContext = find(login,question,false)

    @Transactional(readOnly = true)
    fun local(login: String, question: String): PlusContext = find(login,question,true)

    private fun find(login: String, question: String, includeLocal:Boolean): PlusContext {
        val judge = ai.judge(access.actor(login))
        // Search the namespace, not the question. A body match need not occur in the filename.
        val visible = docs.search(login, "사내 IT", null)
        val candidates = visible.map { it.node }.filter {
            it.kind == DocKinds.FILE && it.system == null && it.size in 1L..4096 &&
                (it.name in OfficeCorpus.fingerprints || includeLocal && OfficeCorpus.localName.matches(it.name))
        }.associateBy { it.id }
        val files = nodes.findAllById(candidates.keys.take(MAX_FILES))
        var unreadable = false
        val verified = files.mapNotNull { node ->
            val view = candidates[node.id] ?: return@mapNotNull null
            val id = node.fileId ?: return@mapNotNull null
            if (node.name != view.name || node.systemKind != null || node.trashedAt != null) return@mapNotNull null
            val key = AiSourceKey(AiSourceTypes.FILE, id)
            if (!judge.canUse(key)) return@mapNotNull null
            val file = catalog.file(id) ?: return@mapNotNull null
            if (file.purpose != FilePurposes.DOC_BOX || file.extension != "txt" || file.size !in 1..4096) return@mapNotNull null
            // The provider omits ancestor folders above a shared root. Never reconstruct a path from hidden parents.
            val link = judge.ref(key, view.name).link ?: return@mapNotNull null
            if (!link.startsWith("/department/docs?") || !link.endsWith("&file=${view.id}")) return@mapNotNull null
            val bytes = catalog.content(key)?.bytes
            val text = try {
                bytes?.takeIf { it.size == file.size }?.let { extractor.extract("txt", it).singleOrNull()?.text }
            } catch (_: ExtractFailedException) {
                null
            }
            if (text == null) {
                unreadable = true
                return@mapNotNull null
            }
            OfficeCorpus.verify(view.name, text, link) ?: if(includeLocal) OfficeCorpus.optIn(view.name,text,link) else null
        }.sortedBy { it.href }.distinctBy { it.href }
        val matches = OfficeCorpus.rank(question, verified)
        val sources = matches.distinctBy { it.detail }.take(4)
        return PlusContext("사내 IT 문서 본문 검색",
            listOf(
                PlusFact("검색 범위", if(includeLocal) "사내 IT 예시 및 로컬 지정 문서" else "열람 가능한 사내 IT 가상 문서"),
                PlusFact("검색 대상 본문", "${verified.size}건"),
                PlusFact("일치 문서", "${matches.distinctBy { it.href }.size}건"),
                PlusFact("인용 구절", "${sources.size}개"),
            ), sources, buildList {
                if (sources.isEmpty()) add("현재 권한으로 검증된 문서에서 질문에 맞는 구절을 찾지 못했습니다.")
                else add("인용한 행을 원문과 대조하세요. ‘지난주’ 같은 표현은 문서 작성 시점 기준입니다.")
                if (unreadable || candidates.size > MAX_FILES || visible.size == DocBoxService.MAX_SEARCH)
                    add("일부 자료는 읽지 못했거나 문서함 조회 한도에 도달해 검색에서 빠졌습니다.")
            })
    }

    private companion object {
        const val MAX_FILES = 24
    }
}

/** Only reviewed synthetic bodies in db/plus/R__zz_plus.sql may become excerpts.
 * Check the live extracted text, not the user-editable name, a synthetic marker, or a stored hash alone.
 * The one variable field is the ISO date generated at seed time. A changed fixture needs a new review. */
internal object OfficeCorpus {
    val localName=Regex("""사내 IT 로컬 [가-힣A-Za-z0-9 _-]{2,48}\.txt""")
    private val unsafe=Regex("""(?i)비번|비밀번호|주민번호|연락처|기밀|군사|전투|무기|작전|사격|무전|탄약|보안|토큰|암호|passwd|password|bearer|secret|api.?key|https?://|@|(?:\d[ ()-]?){8}|\d{1,3}(\.\d{1,3}){3}|[\p{C}&&[^\n]]""")
    fun optIn(name:String,text:String,href:String):Document? {
        val body=text.replace("\r\n","\n").removePrefix("\uFEFF")
        if(!localName.matches(name) || unsafe.containsMatchIn(name+body) || body.isBlank() ||
            body.toByteArray().size>4096 || body.lines().any { it.length>220 }) return null
        return Document(name,body.lines(),href)
    }
    val fingerprints = mapOf(
        "사내 IT 문서함 분류 기준.txt" to "945108249ac0643c986ca213a0ec54445607aad67af4fb5f1cead1c2fb631ceb",
        "사내 IT 프린터 이용 현황.txt" to "880245196d25657a63a72a28da777a57ee17227db6bf79642c73894aded9ecc7",
        "사내 IT 회의실 예약 안내.txt" to "2b8a06be3af1907db018cb3033a680926309ec0337e824ffc1cd6df8f6661369",
        "사내 IT 노트북 대여 신청서.txt" to "49f2630065b26e77e1e6906c7825799859b0481df6233ba6879cfaac35bff61f",
        "사내 IT 신규 입사자 교육 일정.txt" to "5832bd107a5c6ee100422f840581c3d9cf876dd7614747eb636b9e1c9649d93f",
        "사내 IT 주간 회의록.txt" to "df030b39cc56ba6cac2cffbb329e551094750c0ff2302cf31ebcefd7382c1ce6",
    )
    private val date = Regex("""(?m)^[0-9]{4}-[0-9]{2}-[0-9]{2}(?= )""")
    data class Document(val name: String, val lines: List<String>, val href: String)

    fun verify(name: String, text: String, href: String): Document? {
        val expected = fingerprints[name] ?: return null
        val canonical = text.replace("\r\n", "\n")
        val normalized = try {
            date.replace(canonical) {
                LocalDate.parse(it.value)
                "YYYY-MM-DD"
            }
        } catch (_: DateTimeParseException) {
            return null
        }
        val hash = MessageDigest.getInstance("SHA-256").digest(normalized.toByteArray())
        if (HexFormat.of().formatHex(hash) != expected) return null
        return Document(name, canonical.lines(), href)
    }

    private val words = Regex("[가-힣a-z0-9]+")
    private val endings = Regex("""(?:에서는|에서|으로|부터|까지|에는|이라면|인가요|이야|해야|할때|하려면|하면|할|하는|한|이|가|은|는|을|를|의|에|와|과|도)$""")
    private val questionWords = Regex(
        """^(?:총|모두|몇|얼마|얼마나|무엇|뭐|언제|어디|어떻게|어떤|무슨|어느|무엇을|왜|뭘|때|좀|한번|관련|내용|본문|자료|원문|사내|it|건수|합계|수|함께|같이|""" +
            """(?:몇)?(?:건|개|시|명|분)(?:인가요|이야|이었나요|이었어|이죠|입니까|이나|이었죠|이에요|이었습니까)?|""" +
            """(?:알려|보여|찾아|설명해|확인해|정리해|요약해|검색해|해)?(?:줘|줘요|주세요|줄래|줄래요|주실래요)|""" +
            """(?:뭐|무엇|언제|어디|얼마|있|하|되|해|해야하|해야|돼|됐|했|였|이|인가)(?:야|죠|나요|예요|이에요|인가요|일까|인가|요|습니까|입니까))$"""
    )
    private val conflict = Regex("""겹치[가-힣]*|겹쳐[가-힣]*|겹침|충돌[가-힣]*|중복예약""")
    private val crossQuery = Regex("""(?:업무|문서|일정|자료|파일)(?:와|과|랑|하고)\s*(?:업무|문서|일정|자료|파일)[을를도]?""")

    private fun normalize(value: String) = Normalizer.normalize(value, Normalizer.Form.NFKC).lowercase()
        .replace("지난 주", "지난주").replace("저번주", "지난주").replace("신입사원", "신규 입사자")
        .replace("인쇄", "출력").replace("프린트", "프린터")
        .replace(conflict, "겹치")

    private fun terms(question: String): List<String> {
        val input = normalize(question).replace(crossQuery, " ").replace("문서함에서", " ").replace("문서에서", " ")
        return words.findAll(input).map { it.value }.filterNot(questionWords::matches).map { word ->
            word.replace(endings, "").takeIf { it.length >= 2 } ?: word
        }.filterNot(questionWords::matches).distinct().toList()
    }

    private fun compact(text: String) = words.findAll(normalize(text)).joinToString("") { it.value }

    /** Require all content terms in the same line and its title. Exact phrases and title matches
     * outrank incidental mentions. Rank normalized strings but return unmodified, numbered lines. */
    fun rank(question: String, docs: List<Document>): List<PlusSource> {
        val terms = terms(question)
        if (terms.none { it.length >= 2 } || terms.size > 20) return emptyList()
        val phrase = terms.joinToString("")
        val hits = docs.flatMap { doc ->
            val title = compact(doc.name.removePrefix("사내 IT ").removeSuffix(".txt"))
            val inTitle = terms.filter { it in title }
            val required = terms - inTitle.toSet()
            doc.lines.mapIndexedNotNull { index, line ->
                if ((index == 0 && !localName.matches(doc.name)) || line.isBlank()) return@mapIndexedNotNull null
                val body = compact(line)
                if (!required.all { it in body }) return@mapIndexedNotNull null
                val score = 5 * inTitle.size + 2 * terms.count { it in body } +
                    (if (phrase in title) 6 else 0) + (if (phrase in body) 3 else 0)
                score to PlusSource("${doc.name} · ${index + 1}행", line, doc.href)
            }
        }
        return hits.sortedByDescending { it.first }.map { it.second }
    }
}
