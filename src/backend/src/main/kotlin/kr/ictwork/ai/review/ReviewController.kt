package kr.ictwork.ai.review

import org.springframework.beans.factory.annotation.Value
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty
import org.springframework.http.HttpStatus
import org.springframework.web.bind.annotation.GetMapping
import org.springframework.web.bind.annotation.PathVariable
import org.springframework.web.bind.annotation.PostMapping
import org.springframework.web.bind.annotation.RequestBody
import org.springframework.web.bind.annotation.RequestMapping
import org.springframework.web.bind.annotation.ResponseStatus
import org.springframework.web.bind.annotation.RestController
import java.security.Principal
import java.time.OffsetDateTime

// 누락된 version이 최초 버전 0으로 역직렬화되지 않도록 nullable로 받아 검사한다.
data class ReviewAnalysisInput(val version: Long?, val serviceImpact: String)
data class ReviewDecisionInput(
    val version: Long?,
    val runId: String,
    val action: String,
    val priority: String?,
    val note: String,
)
data class ReviewCloseInput(val version: Long?, val note: String)
data class ReviewAnalysis(val runId: String, val version: Long, val result: ImpactResult)
data class ReviewEventView(
    val action: String,
    val at: OffsetDateTime,
    val actor: String,
    val note: String,
    val decision: String?,
    val priority: String?,
    val runId: String?,
)
data class ReviewHistory(
    val history: List<ReviewEventView>,
    val closed: Boolean,
    val canAnalyze: Boolean,
    val canClose: Boolean,
)

@RestController
@ConditionalOnProperty(name = ["ictwork.review.enabled"], havingValue = "true")
@RequestMapping("/api/ai/review/{id}")
class ReviewController(
    private val service: ReviewService,
    private val engine: ImpactEngine,
    @Value("\${ictwork.review.variant:A}") private val variant: String,
) {
    init {
        require(variant in ImpactEnginePrompt.variants) { "ictwork.review.variant 값은 A, B, C 중 하나여야 합니다." }
    }

    @GetMapping
    fun history(principal: Principal, @PathVariable id: Long) = service.history(principal.name, id)

    @PostMapping("/analyze")
    fun analyze(principal: Principal, @PathVariable id: Long, @RequestBody body: ReviewAnalysisInput): ReviewAnalysis {
        val pending = service.reserve(principal.name, id, body)
        // 두 트랜잭션 사이에서만 추론한다. 모델 지연 중에는 업무 행 잠금과 DB 연결을 잡지 않는다.
        val result = engine.analyze(pending.title, pending.content, body.serviceImpact, variant)
        service.publish(principal.name, id, pending, result)
        return ReviewAnalysis(pending.runId, pending.version, result)
    }

    @PostMapping("/decide")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    fun decide(principal: Principal, @PathVariable id: Long, @RequestBody body: ReviewDecisionInput) =
        service.decide(principal.name, id, body)

    @PostMapping("/close")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    fun close(principal: Principal, @PathVariable id: Long, @RequestBody body: ReviewCloseInput) =
        service.close(principal.name, id, body)
}
