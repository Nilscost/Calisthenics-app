package app.calisthenics.data.history

import app.calisthenics.domain.backup.BackupPayload
import app.calisthenics.domain.backup.FeedbackRecord
import app.calisthenics.domain.content.parseCatalog
import app.calisthenics.domain.model.*
import kotlinx.coroutines.test.runTest
import kotlinx.datetime.TimeZone
import kotlinx.serialization.json.Json
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertNull
import kotlin.test.assertTrue

class Release97T08DeleteTest {
    private val json = Json { ignoreUnknownKeys = true }

    private fun samplePlan(id: String) = WorkoutPlan(
        id = id,
        routineId = "r",
        routineRevision = 1,
        catalogVersion = 1,
        createdAtEpochMs = 1_000L,
        profileId = "home",
        requestedDurationSeconds = 600,
        plannedDurationSeconds = 600,
        focus = setOf(StrengthFocus.FULL_BODY),
        stretchOn = false,
        goalId = "general",
        rounds = 2,
        changesExplained = emptyList(),
        warnings = emptyList(),
        needsAcceptance = false,
        usesDraftContent = false,
        blocks = listOf(
            TimelineBlock("b1", BlockType.WORK, 30, 1, "push", "pushup-standard", target = Target(TargetType.REPS, 8), prescriptionTier = 3),
            TimelineBlock("b2", BlockType.WORK, 30, 2, "push", "pushup-standard", target = Target(TargetType.REPS, 8), prescriptionTier = 3),
        ),
    )

    private fun planRecord(p: WorkoutPlan) = PlanRecord(p.id, p.createdAtEpochMs, p.routineId, p.routineRevision, p.catalogVersion, p.profileId, json.encodeToString(WorkoutPlan.serializer(), p))

    @Test fun deletingSessionRemovesPlanBlocksFeedbackAndMatchesNeverDone() = runTest {
        val repo = InMemoryHistoryRepository()
        val p1 = samplePlan("plan-1")
        val p2 = samplePlan("plan-2")
        val s1 = SessionRow("s1", "plan-1", 100_000L, 400_000L, "COMPLETED")
        val s2 = SessionRow("s2", "plan-2", 200_000L, 500_000L, "COMPLETED")
        val b1 = listOf(BlockRow("s1", "b1", "MET", 30, 8), BlockRow("s1", "b2", "MET", 30, 8))
        val b2 = listOf(BlockRow("s2", "b1", "MET", 30, 8), BlockRow("s2", "b2", "MET", 30, 8))
        val f1 = listOf(FeedbackRow("s1", "pushup-standard", 1, "MET", false, false, 400_000L, 8))
        val f2 = listOf(FeedbackRow("s2", "pushup-standard", 1, "MET", true, false, 500_000L, 8))

        // Baseline: only s1 ever existed.
        val baseline = InMemoryHistoryRepository()
        baseline.saveFinishedSession(planRecord(p1), s1, b1, f1)

        // Real store: s1 then s2 (s2 reports pain!), then delete s2.
        repo.saveFinishedSession(planRecord(p1), s1, b1, f1)
        repo.saveFinishedSession(planRecord(p2), s2, b2, f2)
        repo.deleteSession("s2")

        assertEquals(listOf("s1"), repo.sessions().map { it.sessionId })
        assertNull(repo.plan("plan-2"))
        assertTrue(repo.blockResults("s2").isEmpty())
        assertTrue(repo.feedbackForSession("s2").isEmpty())
        assertEquals(baseline.allFeedback(), repo.allFeedback())

        // Recomputed levels equal never having done s2.
        val catalog = Catalog(1, listOf(
            ExerciseVariation("pushup-standard", "pushup", "Push-Up", setOf(Pattern.PUSH_HORIZONTAL), setOf(Area.UPPER_BODY), kind = Kind.REPS),
        ), listOf(
            ProgressionPolicy("pol-push", "pushup-standard", 1, (1..5).map { Tier(it, Target(TargetType.REPS, it * 2 + 2), 40, 20) }),
        ))
        val baseSnap = ProgressLoader.load(baseline, catalog, TimeZone.UTC, 0L, emptyList(), true)
        val afterDeleteSnap = ProgressLoader.load(repo, catalog, TimeZone.UTC, 0L, emptyList(), true)
        assertEquals(baseSnap.variations, afterDeleteSnap.variations)
        assertEquals(baseSnap.holds, afterDeleteSnap.holds)

        // Backup built from repo after deletion must not contain s2, plan-2, or f2.
        val backupSessions = repo.sessions().map { it.sessionId }
        val backupPlans = repo.sessions().mapNotNull { repo.plan(it.planId)?.planId }.distinct()
        val backupFeedback = repo.allFeedback().map { it.sessionId }
        assertTrue("s2" !in backupSessions)
        assertTrue("plan-2" !in backupPlans)
        assertTrue("s2" !in backupFeedback)
    }

    @Test fun deletingOneSessionSharingAPlanKeepsTheSharedPlan() = runTest {
        val repo = InMemoryHistoryRepository()
        val shared = samplePlan("shared-plan")
        repo.saveFinishedSession(planRecord(shared), SessionRow("s1", "shared-plan", 100L, 200L, "COMPLETED"), emptyList(), emptyList())
        repo.saveFinishedSession(planRecord(shared), SessionRow("s2", "shared-plan", 300L, 400L, "COMPLETED"), emptyList(), emptyList())
        repo.deleteSession("s2")
        assertEquals(listOf("s1"), repo.sessions().map { it.sessionId })
        assertEquals("shared-plan", repo.plan("shared-plan")?.planId)
    }
}
