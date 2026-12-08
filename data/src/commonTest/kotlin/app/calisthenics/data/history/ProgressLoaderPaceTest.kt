package app.calisthenics.data.history

import app.calisthenics.domain.model.*
import app.calisthenics.domain.planner.SessionPace
import app.calisthenics.domain.planner.estimateDurationSeconds
import kotlinx.coroutines.test.runTest
import kotlinx.datetime.TimeZone
import kotlinx.serialization.json.Json
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertTrue

/** 9.6 T08/T09e: ProgressLoader computes SessionPace from completed history >= 10 min without duplicating blockResults reads. */
class ProgressLoaderPaceTest {
    private val json = Json { encodeDefaults = true }

    private fun sampleCatalog(): Catalog {
        val v = ExerciseVariation(
            id = "pushup-standard",
            familyId = "pushup",
            name = "Push-Up",
            kind = Kind.REPS,
            patterns = setOf(Pattern.PUSH_HORIZONTAL),
            areas = setOf(Area.UPPER_BODY),
            difficultyRank = 1,
            progressionPolicyId = "pol-push",
        )
        val tiers = (1..5).map { i -> Tier(i, Target(TargetType.REPS, 6 + i * 2), 80, 90, 2) }
        val policy = ProgressionPolicy("pol-push", "pushup-standard", 1, tiers)
        return Catalog(1, listOf(v), listOf(policy))
    }

    @Test
    fun loadsPersonalPaceFromCompletedWorkoutsAndCallsBlockResultsOncePerSession() = runTest {
        val blocks = (1..6).flatMap { i ->
            listOf(
                TimelineBlock("w$i", BlockType.WORK, 80, i, "push", "pushup-standard", target = Target(TargetType.REPS, 10)),
                TimelineBlock("r$i", BlockType.PASSIVE_RECOVERY, 120, i, "push"),
            )
        }
        val plan = WorkoutPlan(
            id = "p1", routineId = "usual", routineRevision = 1, catalogVersion = 1, createdAtEpochMs = 0L,
            profileId = "home", requestedDurationSeconds = 1200, plannedDurationSeconds = blocks.sumOf { it.durationSeconds },
            focus = setOf(StrengthFocus.FULL_BODY), stretchOn = false, goalId = "general", rounds = 6,
            changesExplained = emptyList(), warnings = emptyList(), needsAcceptance = false, usesDraftContent = false,
            blocks = blocks,
        )
        val planJson = json.encodeToString(WorkoutPlan.serializer(), plan)
        val inner = InMemoryHistoryRepository()
        // Save 3 completed sessions (wall = 900 s, fast rep sets = 25 s each) and 1 short aborted session (30 s, ignored)
        for (k in 1..3) {
            val sid = "s$k"
            val start = k * 86_400_000L
            inner.saveFinishedSession(
                PlanRecord("p1", 0L, "usual", 1, 1, "home", planJson),
                SessionRow(sid, "p1", start, start + 900_000L, "COMPLETED"),
                (1..6).map { i -> BlockRow(sid, "w$i", "MET", 25, 10) },
                emptyList(),
            )
        }
        inner.saveFinishedSession(
            PlanRecord("p1", 0L, "usual", 1, 1, "home", planJson),
            SessionRow("s-short", "p1", 4 * 86_400_000L, 4 * 86_400_000L + 30_000L, "PARTIAL_FINISHED"),
            listOf(BlockRow("s-short", "w1", "SKIPPED", 0, null)),
            emptyList(),
        )

        var blockResultsCalls = 0
        val countingRepo = object : HistoryRepository by inner {
            override suspend fun blockResults(id: String): List<BlockRow> {
                blockResultsCalls++
                return inner.blockResults(id)
            }
        }

        val snap = ProgressLoader.load(countingRepo, sampleCatalog(), TimeZone.UTC, 0L, emptyList(), true)
        assertEquals(3, snap.sessionPace.sampleCount)
        assertTrue(snap.sessionPace.repFactor < 1.0, "repFactor shrunk below 1.0: ${snap.sessionPace.repFactor}")
        assertTrue(estimateDurationSeconds(plan, snap.sessionPace) < estimateDurationSeconds(plan, SessionPace.DEFAULT),
            "estimated duration shorter than cold-start")
        // 4 sessions total (3 COMPLETED + 1 PARTIAL_FINISHED) -> exactly 4 blockResults queries (1 per session, no duplicate)
        assertEquals(4, blockResultsCalls)
    }
}
