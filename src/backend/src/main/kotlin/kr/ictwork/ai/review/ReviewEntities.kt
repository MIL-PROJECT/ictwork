package kr.ictwork.ai.review

import org.springframework.data.repository.Repository
import java.time.LocalDateTime
import javax.persistence.Column
import javax.persistence.Entity
import javax.persistence.GeneratedValue
import javax.persistence.GenerationType
import javax.persistence.Id
import javax.persistence.Table

@Entity
@Table(name = "ai_review_run")
class ReviewRun(
    @Id @Column(name = "work_item_id") val workItemId: Long,
    @Column(name = "run_id", nullable = false, length = 36) var runId: String,
    @Column(name = "item_version", nullable = false) var itemVersion: Long,
    @Column(name = "reviewer_id", nullable = false) var reviewerId: Long,
    @Column(length = 10) var decision: String? = null,
)

@Entity
@Table(name = "ai_review_event")
class ReviewEvent(
    @Column(name = "work_item_id", nullable = false) val workItemId: Long,
    @Column(name = "item_version", nullable = false) val itemVersion: Long,
    @Column(name = "run_id", length = 36) val runId: String?,
    @Column(name = "event_action", nullable = false, length = 10) val action: String,
    @Column(name = "occurred_at", nullable = false) val occurredAt: LocalDateTime,
    @Column(name = "actor_id", nullable = false) val actorId: Long,
    @Column(name = "actor_name", nullable = false, length = 50) val actorName: String,
    @Column(nullable = false, length = 1000) val note: String,
    @Column(length = 10) val decision: String?,
    @Column(length = 10) val priority: String?,
) {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    var id: Long? = null
}

interface ReviewEventRepository : Repository<ReviewEvent, Long> {
    fun findByWorkItemIdOrderByIdAsc(workItemId: Long): List<ReviewEvent>
    fun existsByWorkItemIdAndActionIn(workItemId: Long, actions: Collection<String>): Boolean
    fun existsByWorkItemIdAndAction(workItemId: Long, action: String): Boolean
}
