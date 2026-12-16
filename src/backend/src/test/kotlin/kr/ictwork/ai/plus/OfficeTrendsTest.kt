package kr.ictwork.ai.plus

import kr.ictwork.work.ItemListItem
import kr.ictwork.work.Priorities
import kr.ictwork.work.WorkItem
import kr.ictwork.work.WorkItemRepository
import kr.ictwork.work.WorkQueryService
import kr.ictwork.work.WorkStatuses
import org.assertj.core.api.Assertions.assertThat
import org.junit.jupiter.api.Test
import org.mockito.Mockito.mock
import org.mockito.Mockito.verifyNoInteractions
import org.mockito.Mockito.`when`
import java.time.Clock
import java.time.LocalDate
import java.time.ZoneId

class OfficeTrendsTest {
    private inline fun <reified T : Any> stub(): T = mock(T::class.java)
    private val work = stub<WorkQueryService>()
    private val items = stub<WorkItemRepository>()
    private val day = LocalDate.of(2026, 12, 15)
    private val zone = ZoneId.of("Asia/Seoul")
    private val clock = Clock.fixed(day.atTime(12, 0).atZone(zone).toInstant(), zone)
    private val context = PlusContextService(stub(), stub(), work, items, stub(), stub(), stub(), stub(), stub(), stub(), clock)
    private val service = OfficeTrends(work, items, context, clock)
    private val login = "office"

    private fun item(n: Long, daysAgo: Long) = WorkItem(n, 5).apply {
        id = n
        createdAt = day.minusDays(daysAgo).atStartOfDay()
    }

    private fun row(item: WorkItem, title: String = "교육 자료") =
        ItemListItem(checkNotNull(item.id), item.requestId, title, emptyList(), 5, item.status, false, "", null,
            null, null, null, priority = item.priority)

    @Test
    fun unsupportedQueriesStopBeforeLookup() {
        for (text in listOf("SELECT * FROM tasks", "홍길동 업무 추세", "긴급 일반 업무 추이", "14일 업무 추이", "7일과 30일 추이", "보안 문서 추이")) {
            assertThat(service.analyze(login, text).sources).isEmpty()
        }
        verifyNoInteractions(work, items)
    }

    @Test
    fun titlesAndPriorityAreFilteredBeforeLoadingAndNoUnscopedRowsAreCounted() {
        val urgent = item(1, 0).apply { priority = Priorities.URGENT }
        val scope = listOf(row(urgent, "회의실 예약"), row(item(2, 0), "회의실 예약"),
            row(urgent, "회의실 예약 token=xyz").copy(id = 3), row(urgent).copy(id = 4))
        `when`(work.departmentItems(login)).thenReturn(scope)
        `when`(items.findByIdIn(setOf(1L))).thenReturn(listOf(urgent, urgent, item(5, 0)))
        val data = service.analyze(login, "최근 7일 긴급 회의실 예약 업무 추이")
        assertThat(data.sources.map { it.href }).containsExactly("/work/items/1")
        assertThat(data.facts.first().value).isEqualTo("기록 없음 → 1건 (비교 보류)")
        assertThat(data.facts.last().value).contains("보류")
        assertThat(service.analyze(login, "노트북 추이").facts).isEmpty()
    }

    @Test
    fun calendarBoundariesAndActualEventDatesIncludeOlderArrivalsCompletedNow() {
        val data = listOf(item(1, 60).apply {
            receivedAt = day.minusDays(59).atStartOfDay()
            status = WorkStatuses.DONE
            completedAt = day.atTime(12, 0)
        }, item(2, 30), item(3, 29), item(4, 0).apply { createdAt = day.atTime(12, 1) },
            item(5, 0).apply { completedAt = day.atTime(11, 0) })
        `when`(work.departmentItems(login)).thenReturn(data.map { row(it) })
        `when`(items.findByIdIn(data.map { it.id!! }.toSet())).thenReturn(data)
        val result = service.analyze(login, "최근 30일 접수와 처리 추세")
        assertThat(result.facts.map { it.value }).contains("1건 → 2건 (1건 증가)", "1건 → 기록 없음 (비교 보류)", "기록 없음 → 1건 (비교 보류)")
        assertThat(result.sources.single { it.href == "/work/items/1" }.detail).isEqualTo("접수 2026-10-17 · 완료 2026-12-15")
    }

    @Test
    fun projectionRequiresActivityAcrossBothWindowsAndUsesAllRecordsBeforeCitationLimit() {
        val days = (0L..13L).map { item(it + 1, it) } + item(15, 0)
        `when`(work.departmentItems(login)).thenReturn(days.map { row(it) })
        `when`(items.findByIdIn(days.map { it.id!! }.toSet())).thenReturn(days)
        val question = "최근 7일 업무 추이와 다음 주 예상은?"
        val result = service.analyze(login, question)
        assertThat(result.sources).hasSize(4)
        assertThat(result.facts.first().value).isEqualTo("7건 → 8건 (1건 증가)")
        assertThat(result.facts.last().value).isEqualTo("약 8건")
        assertThat(result.actions.last()).contains("2026-12-21~2026-12-27")
        days.forEachIndexed { i, it -> it.createdAt = day.minusDays(if (i < 7) 8 else 1).atStartOfDay() }
        assertThat(service.analyze(login, question).facts.last().value).contains("보류")
    }
}
