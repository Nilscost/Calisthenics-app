package app.calisthenics.domain

import app.calisthenics.domain.content.parseCatalog
import app.calisthenics.domain.equipment.SeedProfiles
import app.calisthenics.domain.feedback.Execution
import app.calisthenics.domain.feedback.Feedback
import app.calisthenics.domain.feedback.Rating
import app.calisthenics.domain.feedback.SessionEvidence
import app.calisthenics.domain.feedback.deriveEvidence
import app.calisthenics.domain.feedback.resolveFeedback
import app.calisthenics.domain.model.*
import app.calisthenics.domain.planner.PlanEdits
import app.calisthenics.domain.planner.PlanInput
import app.calisthenics.domain.planner.PlanResult
import app.calisthenics.domain.planner.generate
import app.calisthenics.domain.progression.ProgressionEngine
import app.calisthenics.domain.progression.UserAction
import app.calisthenics.domain.routine.*
import app.calisthenics.domain.session.NextTimeKind
import app.calisthenics.domain.session.summarizeSessionProgress
import kotlin.test.Test

/**
 * Release 9.6 T06 (R4, R5, D2, D3, D6, D10):
 * - Slow-step progression (+1 rep after SLOW_STEP_SESSIONS clean sessions within SLOW_STEP_WINDOW_DAYS, no ramp, no pooling)
 * - Ramped targets on standard exercises must be met to count (judged against prescribed target, not levelTarget)
 * - Missed-set average rule (small miss holds once, 2nd steps -1; larger miss drops to floor mean; 2 clean sessions to rebuild)
 * - Level-up window: 3 good sessions within 28 days (no 4-in-30 variant)
 * - Same-day replay ordering by recordedAtEpochMs before sessionId
 */
class Release96T06ProgressionRulesTest {
    private val catalog = parseCatalog(fixtureText("content/starter/catalog.json"))
    private val engine = ProgressionEngine(catalog)

    private fun planFor(vid: String, snapshot: app.calisthenics.domain.progression.ProgressSnapshot, day: Int = 1): WorkoutPlan {
        val v = catalog.variation(vid)!!
        val r = Routine("t", 1, "T", listOf(RoutineSlot("s1", v.patterns.first(), v.areas.first(), vid, progressionRouteId = catalog.mainRouteFor(vid)?.id)))
        val d = SessionDraft(600, false, emptySet(), false, false, setOf(StrengthFocus.FULL_BODY), SeedProfiles.home.id, rounds = 3, swaps = mapOf("s1" to vid))
        return (generate(PlanInput("p$day", day * 86_400_000L, day, catalog, r, d, SeedProfiles.home, progress = snapshot)) as PlanResult.Ready).plan
    }

    private fun session(
        day: Int,
        plan: WorkoutPlan,
        vid: String,
        repsPerBlock: List<Int?>,
        recordedAtMs: Long = day * 86_400_000L,
        sessionId: String = "s-$day-$vid-$recordedAtMs",
    ): SessionEvidence {
        val work = plan.blocks.filter { it.type == BlockType.WORK && it.variationId == vid }
        require(work.size == repsPerBlock.size) { "Expected ${work.size} blocks for $vid, got ${repsPerBlock.size}" }
        val exec = work.associate { it.id to Execution.COMPLETED }
        val fb = work.mapIndexedNotNull { i, b ->
            val v = repsPerBlock[i] ?: return@mapIndexedNotNull null
            val isHold = b.target?.type == TargetType.HOLD_SECONDS
            b.id to if (isHold) Feedback(actualHoldSeconds = v) else Feedback(actualReps = v)
        }.toMap()
        val logged = fb.keys
        val outcomes = resolveFeedback(plan, exec, fb)
        return deriveEvidence(
            sessionId = sessionId,
            day = day,
            plan = plan,
            outcomes = outcomes,
            familyOf = { catalog.variation(it)!!.familyId },
            minQualifyingBlocksOf = { id, t -> catalog.policyForVariation(id)?.tiers?.firstOrNull { it.index == (t ?: 1) }?.minQualifyingBlocks ?: 2 },
            recordedAtEpochMs = recordedAtMs,
            loggedBlockIds = logged,
            effectivePolicyOf = { catalog.policyForVariation(it) },
        ).single { it.variationId == vid }
    }

    @Test
    fun slowStepFlagAppliedToD2ListAndNotHolds() {
        val expectedSlow = listOf(
            "pullup-full", "chinup-full", "pullup-chest-to-bar", "pullup-sternum",
            "pullup-commando", "pullup-archer", "pullup-typewriter", "pullup-uneven", "pullup-l-sit",
            "pullup-one-arm-assisted", "pullup-one-arm-negative", "pullup-one-arm",
            "muscle-up-negative", "muscle-up-bar", "ring-muscle-up-negative", "ring-muscle-up", "weighted-pullup",
            "dip-parallel", "dip-straight-bar", "ring-dip", "ring-dip-rto", "dip-russian", "dip-korean", "weighted-dip",
            "pushup-archer", "pushup-one-arm-elevated", "pushup-half-one-arm", "pushup-one-arm-negative", "pushup-one-arm",
            "hspu-wall-negative", "hspu-wall", "hspu-wall-deficit", "hspu-free-head", "hspu-free",
            "squat-pistol-assisted", "squat-pistol", "squat-shrimp", "squat-shrimp-advanced",
            "nordic-negative-banded", "nordic-banded", "nordic-curl",
            "archer-row", "row-one-arm-straddle", "row-one-arm",
            "front-lever-row-tuck", "front-lever-row",
            "dragon-flag-negative", "dragon-flag",
        )
        for (vid in expectedSlow) {
            val pol = catalog.policyForVariation(vid) ?: error("Missing policy for $vid")
            assertEquals("$vid should be SLOW_STEP", ProgressionPace.SLOW_STEP, pol.pace)
        }
        // Holds and ordinary reps must remain STANDARD
        assertEquals(ProgressionPace.STANDARD, catalog.policyForVariation("plank")!!.pace)
        assertEquals(ProgressionPace.STANDARD, catalog.policyForVariation("side-plank")!!.pace)
        assertEquals(ProgressionPace.STANDARD, catalog.policyForVariation("pushup-standard")!!.pace)
        assertEquals(ProgressionPace.STANDARD, catalog.policyForVariation("inverted-row")!!.pace)
    }

    @Test
    fun slowStepPullupClimbsOneRepAtATimeWithoutSkippingOrPoolingChinups() {
        val actions = listOf(
            UserAction.SelfAssessment(0, "pullup-full", 3),
            UserAction.SelfAssessment(0, "chinup-full", 3),
        )
        val evs = mutableListOf<SessionEvidence>()

        fun snap() = engine.replay(evs, actions)
        fun targetOf(vid: String, day: Int) = planFor(vid, snap(), day).blocks.first { it.type == BlockType.WORK }.target!!.value

        // Starts at L3 workingTarget = 5
        assertEquals(5, targetOf("pullup-full", 1))
        // Session 1: pullup 5,5,5 (1 of 2 at 5)
        evs += session(1, planFor("pullup-full", snap(), 1), "pullup-full", listOf(5, 5, 5))
        assertEquals(5, targetOf("pullup-full", 2))
        assertEquals(3, snap().tierFor("pullup-full"))

        // Chin-up 5,5,5 must NOT pool into pull-up!
        evs += session(2, planFor("chinup-full", snap(), 2), "chinup-full", listOf(5, 5, 5))
        assertEquals(5, targetOf("pullup-full", 3))
        assertEquals(listOf(1), engine.qualifyingDays(snap(), "pullup-full"))

        // Session 2: pullup 5,5,5 -> 2 clean at 5 -> workingTarget rises to 6 (still L3!)
        evs += session(4, planFor("pullup-full", snap(), 4), "pullup-full", listOf(5, 5, 5))
        assertEquals(6, targetOf("pullup-full", 5))
        assertEquals(3, snap().tierFor("pullup-full"))
        assertTrue(planFor("pullup-full", snap(), 5).blocks.filter { it.type == BlockType.WORK }.all { it.levelTarget == null })

        // Miss 6,6,5 (small miss) -> holds 6, does not advance
        evs += session(6, planFor("pullup-full", snap(), 6), "pullup-full", listOf(6, 6, 5))
        assertEquals(6, targetOf("pullup-full", 7))

        // 2 clean at 6 -> workingTarget rises to 7 (still L3)
        evs += session(8, planFor("pullup-full", snap(), 8), "pullup-full", listOf(6, 6, 6))
        assertEquals(6, targetOf("pullup-full", 9))
        evs += session(11, planFor("pullup-full", snap(), 11), "pullup-full", listOf(6, 6, 6))
        assertEquals(7, targetOf("pullup-full", 12))
        assertEquals(3, snap().tierFor("pullup-full"))

        // 2 clean at 7 -> workingTarget rises to 8 -> unlocks Level 4 and earns star 3!
        evs += session(14, planFor("pullup-full", snap(), 14), "pullup-full", listOf(7, 7, 7))
        assertEquals(7, targetOf("pullup-full", 15))
        evs += session(17, planFor("pullup-full", snap(), 17), "pullup-full", listOf(7, 7, 7))
        val afterL4 = snap()
        assertEquals(4, afterL4.tierFor("pullup-full"))
        assertEquals(8, targetOf("pullup-full", 18))
        assertTrue(3 in afterL4.variations.getValue("pullup-full").achievedTiers)
    }

    @Test
    fun slowStepMasteryAtLevel5AndDemonstratedRepsJump() {
        // Demonstrated reps jump from L1 (1 rep) -> L3 (5 reps)
        val actions1 = listOf(UserAction.SelfAssessment(0, "pullup-full", 1))
        val p1 = planFor("pullup-full", engine.replay(emptyList(), actions1), 1)
        val evJump = session(1, p1, "pullup-full", listOf(5, 5, 5))
        val jumped = engine.replay(listOf(evJump), actions1)
        assertEquals(3, jumped.tierFor("pullup-full"))
        assertEquals(5, jumped.variations.getValue("pullup-full").workingTarget)

        // Mastery at L5 (10 reps): 2 clean sessions hand over to pullup-chest-to-bar
        val actions5 = listOf(UserAction.SelfAssessment(0, "pullup-full", 5))
        val evs = mutableListOf<SessionEvidence>()
        evs += session(1, planFor("pullup-full", engine.replay(evs, actions5), 1), "pullup-full", listOf(10, 10, 10))
        assertFalse(5 in engine.replay(evs, actions5).variations.getValue("pullup-full").achievedTiers)
        evs += session(4, planFor("pullup-full", engine.replay(evs, actions5), 4), "pullup-full", listOf(10, 10, 10))
        val mastered = engine.replay(evs, actions5)
        assertTrue(5 in mastered.variations.getValue("pullup-full").achievedTiers)
        assertEquals("pullup-chest-to-bar", mastered.activeInFamily["pullup"])
    }

    @Test
    fun standardExerciseRampedTargetMustBeMetToCount() {
        // calf-raise is STANDARD: tiers [20, 25, 30, 35, 40]. At L2 (25 -> 30, gap 5), ramp climbs 26 -> 28.
        val l2 = catalog.policyForVariation("calf-raise")!!.tier(2).target.value
        val actions = listOf(UserAction.SelfAssessment(0, "calf-raise", 2))
        val evs = mutableListOf<SessionEvidence>()
        fun snap() = engine.replay(evs, actions)
        evs += session(1, planFor("calf-raise", snap(), 1), "calf-raise", listOf(l2, l2, l2))
        val plan2 = planFor("calf-raise", snap(), 3)
        val tgt2 = plan2.blocks.first { it.type == BlockType.WORK }.target!!.value
        assertTrue("Expected ramped target > $l2, got $tgt2", tgt2 > l2)
        evs += session(3, plan2, "calf-raise", listOf(tgt2, tgt2, tgt2))
        val plan3 = planFor("calf-raise", snap(), 5)
        val tgt3 = plan3.blocks.first { it.type == BlockType.WORK }.target!!.value
        assertTrue("Expected ramped target > $l2, got $tgt3", tgt3 > l2)
        // Failing the ramped target (e.g. tgt3, tgt3-1, l2) must NOT count as qualifying and must NOT level up!
        evs += session(5, plan3, "calf-raise", listOf(tgt3, tgt3 - 1, l2))
        assertEquals(2, snap().tierFor("calf-raise"))
        assertTrue(evs.last().anyBelow)
        assertFalse(evs.last().qualifying)
    }

    @Test
    fun missedSetsAverageRuleWithUnloggedMetSetAndTwoCleanRebuild() {
        // Owner's exact 8, 6, 4 case on pullup-full L4 (target 8) with Set 1 unlogged MET -> avg = floor((8+6+4)/3) = 6
        val actions = listOf(UserAction.SelfAssessment(0, "pullup-full", 4))
        val before = engine.replay(emptyList(), actions)
        val plan1 = planFor("pullup-full", before, 1)
        assertEquals(8, plan1.blocks.first { it.type == BlockType.WORK }.target!!.value)
        val evMiss = session(1, plan1, "pullup-full", listOf(null, 6, 4))
        assertEquals(6, evMiss.shortfallAvg)
        assertFalse(evMiss.shortfallSmallMiss)

        val afterMiss = engine.replay(listOf(evMiss), actions)
        // 9.7 D5: pullup-full L4 (8) big miss avg=6 -> moves to level 3 (workingTarget 6), stars kept
        assertEquals(3, afterMiss.tierFor("pullup-full"))
        assertEquals(6, afterMiss.variations.getValue("pullup-full").workingTarget)
        assertEquals(6, planFor("pullup-full", afterMiss, 3).blocks.first { it.type == BlockType.WORK }.target!!.value)

        val summary = summarizeSessionProgress(catalog, before, afterMiss, listOf("pullup-full"))
        val ep = summary.exercises.single()
        assertTrue(ep.movedToLowerLevel)
        assertEquals(6, ep.nextTime!!.value)
        assertEquals(NextTimeKind.NORMAL, ep.nextTime!!.kind)

        // Rebuild requires 2 clean sessions at 6 before stepping to 7
        val ev1 = session(3, planFor("pullup-full", afterMiss, 3), "pullup-full", listOf(6, 6, 6))
        val after1 = engine.replay(listOf(evMiss, ev1), actions)
        assertEquals(6, after1.variations.getValue("pullup-full").workingTarget)

        val ev2 = session(5, planFor("pullup-full", after1, 5), "pullup-full", listOf(6, 6, 6))
        val after2 = engine.replay(listOf(evMiss, ev1, ev2), actions)
        assertEquals(7, after2.variations.getValue("pullup-full").workingTarget)
    }

    @Test
    fun smallMissHoldsOnceAndSecondStepsDownUnilateralUsesWeakerSideAndHoldsRoundDownToFive() {
        // Standard exercise small miss: 1 set short by 1 rep holds once, 2nd steps -1
        val actions = listOf(UserAction.SelfAssessment(0, "pushup-standard", 3)) // L3 target 8
        val evs = mutableListOf<SessionEvidence>()
        fun snap() = engine.replay(evs, actions)
        evs += session(1, planFor("pushup-standard", snap(), 1), "pushup-standard", listOf(8, 8, 7))
        assertTrue(evs.last().shortfallSmallMiss)
        assertNull(snap().variations.getValue("pushup-standard").reducedTarget)
        assertEquals(8, snap().variations.getValue("pushup-standard").missedTarget)
        evs += session(3, planFor("pushup-standard", snap(), 3), "pushup-standard", listOf(8, 8, 7))
        // 9.7 D5: 2nd small miss drops pushup-standard (4/6/8/10/12) from L3 (8) to L2 (7)
        assertEquals(2, snap().tierFor("pushup-standard"))
        assertEquals(7, snap().variations.getValue("pushup-standard").reducedTarget)

        // Rebuild on STANDARD requires 2 clean sessions at 7 before advancing to L3 (8)
        evs += session(5, planFor("pushup-standard", snap(), 5), "pushup-standard", listOf(7, 7, 7))
        assertEquals(7, snap().variations.getValue("pushup-standard").reducedTarget)
        evs += session(7, planFor("pushup-standard", snap(), 7), "pushup-standard", listOf(7, 7, 7))
        assertEquals(3, snap().tierFor("pushup-standard"))
        assertNull(snap().variations.getValue("pushup-standard").reducedTarget)

        // Unilateral SPLIT exercise uses weaker side's mean (9.7 D6: split-squat L3 = 15 per side; Left 15,15,15 / Right 15,12,9 -> 12 = L2)
        val splitAct = listOf(UserAction.SelfAssessment(0, "split-squat", 3)) // L3 = 15 per side
        val splitPlan = planFor("split-squat", engine.replay(emptyList(), splitAct), 1)
        val splitWork = splitPlan.blocks.filter { it.type == BlockType.WORK && it.variationId == "split-squat" }
        // 3 rounds x (L, R) = 6 blocks: L=15, R=15, L=15, R=12, L=15, R=9
        val splitVals = listOf(15, 15, 15, 12, 15, 9)
        assertEquals(6, splitWork.size)
        val splitEv = session(1, splitPlan, "split-squat", splitVals)
        assertEquals(12, splitEv.shortfallAvg)
        val splitAfter = engine.replay(listOf(splitEv), splitAct).variations.getValue("split-squat")
        assertEquals(2, splitAfter.tier)
        assertNull(splitAfter.reducedTarget)

        // Hold rounding down to multiple of 5 s: plank L3 = 30 s, logged 30, 22, 15 -> mean 22.3 -> 20 s
        val plankAct = listOf(UserAction.SelfAssessment(0, "plank", 3))
        val plankPlan = planFor("plank", engine.replay(emptyList(), plankAct), 1)
        val plankEv = session(1, plankPlan, "plank", listOf(30, 22, 15))
        assertEquals(20, plankEv.shortfallAvg)
        val plankAfter = engine.replay(listOf(plankEv), plankAct).variations.getValue("plank")
        assertEquals(2, plankAfter.tier)
        assertNull(plankAfter.reducedTarget)
    }

    @Test
    fun levelUpWindowIs28DaysWithNoFourInThirtyVariant() {
        val pol = ProgressionPolicy("x", 1, (1..5).map { Tier(it, it * 5, 40, 20) })
        fun eval(vararg days: Int) = evaluateAdvancement(
            AdvancementInput(pol, 2, 0, days.max(), days.map { QualifyingExposure("x", it) }, null)
        )
        assertTrue(eval(0, 12, 25) is AdvancementResult.Advance)
        assertTrue(eval(0, 14, 27) is AdvancementResult.Advance)
        assertEquals(AdvancementResult.NoChange, eval(0, 14, 28))
        // 4 sessions over 30 days (not 3 within 28) no longer advances
        assertEquals(AdvancementResult.NoChange, eval(0, 15, 29, 44))
    }

    @Test
    fun sameDayReplayOrdersByRecordedAtBeforeSessionId() {
        // On day 10, two sessions: "z-first" at 08:00 (miss -> reduced to 6) then "a-second" at 18:00 (clean -> 1 of 2 rebuild).
        // If sorted by sessionId alone, "a-second" would run before "z-first" and leave rebuildCleanCount = 0!
        val act = listOf(UserAction.SelfAssessment(0, "pushup-standard", 3)) // L3 = 8
        val miss = SessionEvidence(
            sessionId = "z-first", variationId = "pushup-standard", familyId = "pushup", day = 10,
            prescribedTier = 3, completedWorkBlocks = 3, skippedOrPartial = false, anyBelow = true,
            discomfort = false, discomfortReportedDay = null, easierOverride = false, assumedBlocks = 0,
            confirmedBlocks = 3, minQualifyingBlocks = 2, recordedAtEpochMs = 1_000L,
            shortfallValue = 4, shortfallAvg = 6, shortfallSmallMiss = false, prescribedTargetValue = 8,
        )
        val clean = SessionEvidence(
            sessionId = "a-second", variationId = "pushup-standard", familyId = "pushup", day = 10,
            prescribedTier = 2, completedWorkBlocks = 3, skippedOrPartial = false, anyBelow = false,
            discomfort = false, discomfortReportedDay = null, easierOverride = false, assumedBlocks = 0,
            confirmedBlocks = 3, minQualifyingBlocks = 2, recordedAtEpochMs = 2_000L,
            reducedPrescription = false, prescribedTargetValue = 6,
        )
        val snap = engine.replay(listOf(clean, miss), act)
        val p = snap.variations.getValue("pushup-standard")
        // 9.7 D5: miss avg=6 drops pushup-standard L3->L2 (target 6, reducedTarget=null); then clean session at L2 starts streak [10]
        assertEquals(2, p.tier)
        assertNull(p.reducedTarget)
        assertEquals(listOf(10), p.streakDays)
    }

    @Test
    fun resolveFeedbackDoesNotBroadcastRowMinimumOverUnloggedMetBlock() {
        // Mirrors ProgressLoader on owner's 2026-12-07 pullup-full (8 unlogged MET, 6, 4 + row-level BELOW/4):
        // effectiveRounds marks Set 1 BELOW via rowRev, yet Set 1 was COMPLETED unlogged so it counts as 8 -> avg = 6!
        val actions = listOf(UserAction.SelfAssessment(0, "pullup-full", 4))
        val plan = planFor("pullup-full", engine.replay(emptyList(), actions), 1)
        val work = plan.blocks.filter { it.type == BlockType.WORK && it.variationId == "pullup-full" }
        val exec = work.associate { it.id to Execution.COMPLETED }
        val achieved = mapOf(work[0].id to null, work[1].id to 6, work[2].id to 4)
        val fbRows = listOf(app.calisthenics.domain.feedback.FeedbackRow("pullup-full", null, 1, Rating.BELOW, false, 4))
        val rowFb = app.calisthenics.domain.feedback.effectiveFeedback(plan, achieved, fbRows)
        val blockFb = app.calisthenics.domain.feedback.effectiveRounds(plan, "pullup-full", achieved, fbRows).associate { r ->
            r.blockId to Feedback(rating = r.rating, actualReps = r.value, discomfort = r.discomfort, revision = 1)
        }
        val outcomes = resolveFeedback(plan, exec, blockFb, rowFb)
        val ev = deriveEvidence(
            "s-loader", 1, plan, outcomes,
            { catalog.variation(it)!!.familyId },
            { _, _ -> 2 },
            loggedBlockIds = setOf(work[1].id, work[2].id),
            effectivePolicyOf = { catalog.policyForVariation(it) },
        ).single()
        assertEquals(6, ev.shortfallAvg)
        assertEquals(6, engine.replay(listOf(ev), actions).variations.getValue("pullup-full").workingTarget)
    }
}
