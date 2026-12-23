package io.github.gonbei774.calisthenicsmemory.session

import app.calisthenics.data.history.InMemoryHistoryRepository
import app.calisthenics.domain.model.*
import app.calisthenics.domain.session.BlockLog
import app.calisthenics.domain.session.CueKind
import app.calisthenics.domain.session.SessionState
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.test.StandardTestDispatcher
import kotlinx.coroutines.test.advanceTimeBy
import kotlinx.coroutines.test.runCurrent
import kotlinx.coroutines.test.runTest
import kotlinx.serialization.json.Json
import org.junit.After
import org.junit.Assert.*
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.RuntimeEnvironment
import org.robolectric.annotation.Config

@OptIn(ExperimentalCoroutinesApi::class)
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34])
class Release97P206DiscardTest {
    private val json = Json { encodeDefaults = true }

    private fun testPlan(id: String = "plan-discard") = WorkoutPlan(
        id = id,
        routineId = "r",
        routineRevision = 1,
        catalogVersion = 1,
        createdAtEpochMs = 1_000L,
        profileId = "home",
        requestedDurationSeconds = 120,
        plannedDurationSeconds = 120,
        focus = setOf(StrengthFocus.UPPER_BODY),
        stretchOn = false,
        goalId = "general",
        rounds = 1,
        changesExplained = emptyList(),
        warnings = emptyList(),
        needsAcceptance = false,
        usesDraftContent = false,
        blocks = listOf(
            TimelineBlock("b1", BlockType.WORK, 30, 1, "push", "pushup-standard", target = Target(TargetType.REPS, 8), prescriptionTier = 3),
            TimelineBlock("b2", BlockType.PASSIVE_RECOVERY, 20, 1, "push"),
            TimelineBlock("b3", BlockType.WORK, 30, 1, "squat", "squat-air", target = Target(TargetType.REPS, 15), prescriptionTier = 1),
        ),
    )

    private class FakeCuePlayer : CuePlayer {
        var released = false
        override fun load() {}
        override fun refreshPreferences() {}
        override fun cue(kind: CueKind) {}
        override fun say(text: String) {}
        override fun release() { released = true }
    }

    private class FakeHost : SessionHost {
        override val cues = FakeCuePlayer()
        var finished = false
        override fun keepAwakeStart(maxMs: Long) {}
        override fun keepAwakeEnsure() {}
        override fun onFinished() { finished = true }
    }

    @After
    fun cleanUp() {
        SessionBus.clear()
        CheckpointStore.clear(RuntimeEnvironment.getApplication())
    }

    @Test
    fun discardBeforeAnyCompletedWorkLeavesNoRepositoryRowsAndClearsState() = runTest {
        val ctx = RuntimeEnvironment.getApplication()
        val repo = InMemoryHistoryRepository()
        val host = FakeHost()
        val dispatcher = StandardTestDispatcher(testScheduler)
        var mono = 1_000L
        val plan = testPlan("plan-discard-0")
        val planJson = json.encodeToString(WorkoutPlan.serializer(), plan)

        val runner = SessionRunner(
            ctx = ctx,
            host = host,
            dispatcher = dispatcher,
            now = { mono },
            wall = { 100_000L + mono },
            tickMs = 200L,
            historyRepo = { repo },
        )
        runner.start(planJson, "s-discard-0")
        runCurrent()
        mono += 5_000L
        runner.tick()
        runCurrent()

        assertNotNull(SessionBus.state.value)
        assertNotNull(CheckpointStore.read(ctx))

        runner.discard()
        runCurrent()

        assertTrue(host.finished)
        assertTrue(host.cues.released)
        assertNull(CheckpointStore.read(ctx))
        assertNull(SessionBus.state.value)
        assertTrue(repo.sessions().isEmpty())
        assertNull(repo.plan(plan.id))
        assertTrue(repo.allFeedback().isEmpty())
        assertTrue(repo.blockResults("s-discard-0").isEmpty())
    }

    @Test
    fun discardAfterCompletedAndLoggedWorkStillLeavesNoSessionPlanOrFeedbackRows() = runTest {
        val ctx = RuntimeEnvironment.getApplication()
        val repo = InMemoryHistoryRepository()
        val host = FakeHost()
        val dispatcher = StandardTestDispatcher(testScheduler)
        var mono = 1_000L
        val plan = testPlan("plan-discard-1")
        val planJson = json.encodeToString(WorkoutPlan.serializer(), plan)

        val runner = SessionRunner(
            ctx = ctx,
            host = host,
            dispatcher = dispatcher,
            now = { mono },
            wall = { 200_000L + mono },
            tickMs = 200L,
            historyRepo = { repo },
        )
        runner.start(planJson, "s-discard-1")
        runCurrent()
        mono += 2_000L
        runner.earlyDone()
        runCurrent()
        runner.log("b1", BlockLog(reps = 6, tooHard = true, discomfort = true))
        advanceTimeBy(400L)
        runCurrent()

        assertNotNull(CheckpointStore.read(ctx))
        runner.discard()
        runCurrent()

        assertTrue(host.finished)
        assertTrue(host.cues.released)
        assertNull(CheckpointStore.read(ctx))
        assertNull(SessionBus.state.value)
        assertTrue(repo.sessions().isEmpty())
        assertNull(repo.plan(plan.id))
        assertTrue(repo.allFeedback().isEmpty())
        assertTrue(repo.blockResults("s-discard-1").isEmpty())
    }
}
