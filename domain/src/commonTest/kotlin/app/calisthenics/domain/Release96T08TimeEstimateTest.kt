package app.calisthenics.domain

import app.calisthenics.domain.content.parseCatalog
import app.calisthenics.domain.equipment.SeedProfiles
import app.calisthenics.domain.model.*
import app.calisthenics.domain.planner.*
import app.calisthenics.domain.progression.ProgressSnapshot
import app.calisthenics.domain.routine.StarterRoutine
import kotlin.math.abs
import kotlin.test.Test

/**
 * Release 9.6 T08 (R9, D9):
 * - Pure estimateDurationSeconds(plan, pace) using 3.5 s/rep + 8 s cold-start for rep work (alternating counts both sides),
 *   holds/rest/transitions as planned, calibrated from the last 10 completed sessions >= 10 min.
 * - Live block.durationSeconds timer caps remain unchanged.
 */
class Release96T08TimeEstimateTest {
    private val catalog = parseCatalog(fixtureText("content/starter/catalog.json"))

    private fun repBlock(id: String, reps: Int, alternating: Boolean = false, capSec: Int = 90) =
        TimelineBlock(id, BlockType.WORK, capSec, roundIndex = 1, slotId = id, variationId = "pushup-standard",
            target = Target(TargetType.REPS, reps), alternating = alternating)

    private fun holdBlock(id: String, holdSec: Int) =
        TimelineBlock(id, BlockType.WORK, holdSec + 3, roundIndex = 1, slotId = id, variationId = "plank",
            target = Target(TargetType.HOLD_SECONDS, holdSec))

    private fun restBlock(id: String, sec: Int) =
        TimelineBlock(id, BlockType.PASSIVE_RECOVERY, sec, roundIndex = 1, slotId = id)

    private fun samplePlan(timed: Boolean = false): WorkoutPlan {
        val blocks = listOf(
            repBlock("b1", reps = 10, alternating = false, capSec = 75),          // base = 10*3.5 + 8 = 43 s
            restBlock("r1", 90),
            repBlock("b2", reps = 8, alternating = true, capSec = 130),           // base = 16*3.5 + 8 = 64 s
            restBlock("r2", 90),
            holdBlock("b3", holdSec = 30),                                         // hold = 33 s
            restBlock("r3", 90),
            repBlock("b4", reps = 1, alternating = false, capSec = 30),           // base = max(15, 11.5) = 15 s
        )
        return WorkoutPlan(
            id = "p1", routineId = "r1", routineRevision = 1, catalogVersion = 1, createdAtEpochMs = 0L,
            profileId = "home", requestedDurationSeconds = 1800, plannedDurationSeconds = blocks.sumOf { it.durationSeconds },
            focus = setOf(StrengthFocus.FULL_BODY), stretchOn = false, goalId = "general", rounds = 1,
            changesExplained = emptyList(), warnings = emptyList(), needsAcceptance = false, usesDraftContent = false,
            blocks = blocks, timed = timed,
        )
    }

    @Test
    fun coldStartUsesThreePointFivePerRepPlusEightAndKeepsHoldsAndRestAsPlanned() {
        val plan = samplePlan(timed = false)
        // Expected cold-start: repBase = 43 + 64 + 15 = 122 s; hold = 33 s; rest = 270 s; total = 425 s
        assertEquals(425, estimateDurationSeconds(plan, SessionPace.DEFAULT))
        // Live block caps are NOT shortened
        assertEquals(75, plan.blocks[0].durationSeconds)
        assertEquals(130, plan.blocks[2].durationSeconds)
        // Timed mode keeps block.durationSeconds as planned
        val timedPlan = samplePlan(timed = true)
        assertEquals(timedPlan.plannedDurationSeconds, estimateDurationSeconds(timedPlan, SessionPace.DEFAULT))
    }

    @Test
    fun personalPaceCalibratesFromLastTenQualifyingSessionsAndFiltersOutliers() {
        // Build a bigger plan (~30 min planned) so wall >= 600s and <= 2*planned
        val bigBlocks = (1..6).flatMap { i ->
            listOf(
                repBlock("w$i", reps = 10, alternating = false, capSec = 90),     // base = 43 s each -> 258 s total rep base
                restBlock("r$i", 120),                                            // 720 s rest
            )
        } + listOf(holdBlock("h1", 45))                                           // 48 s hold
        val plan = WorkoutPlan(
            id = "p-big", routineId = "r1", routineRevision = 1, catalogVersion = 1, createdAtEpochMs = 0L,
            profileId = "home", requestedDurationSeconds = 1800, plannedDurationSeconds = bigBlocks.sumOf { it.durationSeconds },
            focus = setOf(StrengthFocus.FULL_BODY), stretchOn = false, goalId = "general", rounds = 1,
            changesExplained = emptyList(), warnings = emptyList(), needsAcceptance = false, usesDraftContent = false,
            blocks = bigBlocks,
        )
        // Fast lifter: rep work takes 26 s per block (~0.60x of 43 s), rest takes ~680 s (~0.94x of 720 s), hold = 48 s -> wall = 884 s
        val fastActuals = (1..6).associate { "w$it" to 26 } + ("h1" to 48)
        val samples = mutableListOf<SessionTimingSample>()
        // 2 ignored outliers: one too short (< 600 s), one forgotten (> 2 * planned)
        samples += SessionTimingSample(plan, wallSeconds = 120, actualSecondsByBlock = fastActuals)
        samples += SessionTimingSample(plan, wallSeconds = plan.plannedDurationSeconds * 3, actualSecondsByBlock = fastActuals)
        // 12 fast sessions (only last 10 used)
        repeat(12) {
            samples += SessionTimingSample(plan, wallSeconds = 884, actualSecondsByBlock = fastActuals)
        }

        val pace = computeSessionPace(samples)
        assertEquals(10, pace.sampleCount)
        assertTrue("repFactor shrunk between 0.60 and 1.0: ${pace.repFactor}", pace.repFactor in 0.70..0.92)
        assertTrue("otherFactor near 0.96: ${pace.otherFactor}", pace.otherFactor in 0.90..1.02)

        val cold = estimateDurationSeconds(plan, SessionPace.DEFAULT)
        val calibrated = estimateDurationSeconds(plan, pace)
        assertTrue("calibrated ($calibrated s) should be shorter than cold-start ($cold s) and closer to actual 884 s",
            calibrated < cold && abs(calibrated - 884) < abs(cold - 884))
    }

    @Test
    fun factorsAreClampedToSafeBounds() {
        val blocks = listOf(repBlock("w1", 20, capSec = 300), restBlock("r1", 600))
        val plan = WorkoutPlan(
            id = "p-clamp", routineId = "r1", routineRevision = 1, catalogVersion = 1, createdAtEpochMs = 0L,
            profileId = "home", requestedDurationSeconds = 1800, plannedDurationSeconds = 900,
            focus = setOf(StrengthFocus.FULL_BODY), stretchOn = false, goalId = "general", rounds = 1,
            changesExplained = emptyList(), warnings = emptyList(), needsAcceptance = false, usesDraftContent = false,
            blocks = blocks,
        )
        // Extremely fast rep work (1 s) and extremely fast rest -> clamped at [0.40, 1.80] and [0.70, 1.25]
        val extremeFast = List(10) { SessionTimingSample(plan, wallSeconds = 600, actualSecondsByBlock = mapOf("w1" to 1)) }
        val fastPace = computeSessionPace(extremeFast)
        assertTrue(fastPace.repFactor >= SessionPace.MIN_REP_FACTOR)
        assertTrue(fastPace.otherFactor >= SessionPace.MIN_OTHER_FACTOR)

        // Extremely slow rep work -> clamped at upper bounds
        val extremeSlow = List(10) { SessionTimingSample(plan, wallSeconds = 1799, actualSecondsByBlock = mapOf("w1" to 500)) }
        val slowPace = computeSessionPace(extremeSlow)
        assertTrue(slowPace.repFactor <= SessionPace.MAX_REP_FACTOR)
        assertTrue(slowPace.otherFactor <= SessionPace.MAX_OTHER_FACTOR)
    }

    @Test
    fun defaultExercisesPerRoundUsesEstimatedDurationNotRawTimerCap() {
        val customBase = StarterRoutine.routine.copy(id = "custom-est-test")
        val fastSnap = ProgressSnapshot(emptyMap(), emptyMap(), emptyMap(), emptyList(), sessionPace = SessionPace(repFactor = 0.5, otherFactor = 0.85, sampleCount = 10))
        val slowSnap = ProgressSnapshot(emptyMap(), emptyMap(), emptyMap(), emptyList(), sessionPace = SessionPace(repFactor = 1.6, otherFactor = 1.20, sampleCount = 10))
        val settings = TrainSettings(goalId = "general", rounds = 3, stretchOn = false)
        val fastCount = defaultExercisesPerRound(catalog, customBase, fastSnap, SeedProfiles.home, settings)!!
        val slowCount = defaultExercisesPerRound(catalog, customBase, slowSnap, SeedProfiles.home, settings)!!
        assertTrue("faster lifter fits at least as many exercises in 30..45 min ($fastCount vs $slowCount)", fastCount >= slowCount)
    }
}
