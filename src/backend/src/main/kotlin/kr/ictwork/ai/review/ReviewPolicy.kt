package kr.ictwork.ai.review

import org.springframework.beans.factory.annotation.Value
import org.springframework.stereotype.Component
import org.springframework.web.bind.annotation.GetMapping
import org.springframework.web.bind.annotation.RestController

/** Generating a suggestion alone must not change the completion rules of a work item. */
@Component
class ReviewPolicy(
    @Value("\${ictwork.review.enabled:false}") val enabled: Boolean,
    private val events: ReviewEventRepository,
) {
    fun requiresSecondReviewer(itemId: Long?): Boolean =
        enabled && itemId != null && events.existsByWorkItemIdAndActionIn(itemId, listOf("ACCEPT", "EDIT", "HOLD"))
}

@RestController
class ReviewConfigController(private val policy: ReviewPolicy) {
    @GetMapping("/api/ai/review/config")
    fun config() = mapOf("enabled" to policy.enabled)
}
