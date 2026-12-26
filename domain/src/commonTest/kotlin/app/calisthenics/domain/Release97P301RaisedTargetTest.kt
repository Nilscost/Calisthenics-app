package app.calisthenics.domain

import app.calisthenics.domain.content.parseCatalog
import app.calisthenics.domain.feedback.*
import app.calisthenics.domain.model.*
import app.calisthenics.domain.planner.*
import app.calisthenics.domain.progression.*
import app.calisthenics.domain.routine.*
import kotlinx.serialization.json.Json
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertNull
import kotlin.test.assertTrue

class Release97P301RaisedTargetTest {
    private val catalog = parseCatalog(fixtureText("content/starter/catalog.json"))
    private val engine = ProgressionEngine(catalog)

    private val noSlidersProfile = EquipmentProfile(
        id = "test-no-sliders",
        name = "No sliders",
        items = listOf(
            EquipmentItem("pullup-bar"),
            EquipmentItem("low-bar"),
            EquipmentItem("dip-support"),
            EquipmentItem("resistance-band", strengthLabel = "assorted", suitability = setOf("stable-anchor")),
            EquipmentItem("mat"),
        ),
        capabilities = setOf("floor-space", "wall"),
    )

    private val floorOnlyProfile = EquipmentProfile(
        id = "test-floor",
        name = "Floor only",
        items = emptyList(),
        capabilities = setOf("floor-space", "wall"),
    )

    private fun singleRoutine(slotId: String, vid: String, pattern: Pattern, area: Area, routeId: String? = null) =
        Routine("r-$vid", 1, vid, listOf(RoutineSlot(slotId, pattern, area, vid, progressionRouteId = routeId)))

    private fun planFor(
        routine: Routine,
        snap: ProgressSnapshot,
        profile: EquipmentProfile,
        day: Int,
        edits: PlanEdits = PlanEdits(),
        excludedVariationIds: Set<String> = emptySet(),
    ): WorkoutPlan {
        val res = if (excludedVariationIds.isEmpty()) {
            buildTrainPlan(
                catalog,
                routine,
                snap,
                profile,
                TrainSettings(goalId = "general", profileId = profile.id, rounds = 3, format = WorkoutFormat.STRAIGHT, exercisesPerRound = 1),
                nowDay = day,
                edits = edits,
            )
        } else {
            generate(
                PlanInput(
                    planId = "p-$day",
                    createdAtEpochMs = day * 86_400_000L,
                    nowDay = day,
                    catalog = catalog,
                    routine = routine,
                    draft = SessionDraft(durationSeconds = 30 * 60, rounds = 3, focus = setOf(StrengthFocus.FULL_BODY), stretchAreas = emptySet(), profileId = profile.id, stretchOn = false, warmupOn = false, cooldownOn = false, format = WorkoutFormat.STRAIGHT),
                    profile = profile,
                    progress = snap,
                    excludedVariationIds = excludedVariationIds,
                ),
            )
        }
        assertTrue(res is PlanResult.Ready, "plan failed: $res")
        return res.plan
    }

    private fun doneWithoutLogs(
        sessionId: String,
        day: Int,
        plan: WorkoutPlan,
        blockFeedback: Map<String, Feedback> = emptyMap(),
        skipBlockId: String? = null,
    ): List<SessionEvidence> {
        val exec = plan.blocks.filter { it.type == BlockType.WORK }.associate {
            it.id to if (it.id == skipBlockId) Execution.SKIPPED else Execution.COMPLETED
        }
        val outcomes = resolveFeedback(plan, exec, blockFeedback = blockFeedback)
        return deriveEvidence(
            sessionId = sessionId,
            day = day,
            plan = plan,
            outcomes = outcomes,
            familyOf = { catalog.variation(it)?.familyId ?: it },
            minQualifyingBlocksOf = { v, t -> catalog.policyForVariation(v)?.tiers?.firstOrNull { it.index == t }?.minQualifyingBlocks ?: 2 },
            recordedAtEpochMs = day * 86_400_000L,
            loggedBlockIds = blockFeedback.keys,
            effectivePolicyOf = catalog::policyForVariation,
        )
    }

    private fun masterToTopTarget(
        vid: String,
        routine: Routine,
        profile: EquipmentProfile,
        startDay: Int = 1,
        sessions: Int = 3,
        excludedVariationIds: Set<String> = emptySet(),
    ): Pair<MutableList<SessionEvidence>, MutableList<UserAction>> {
        val actions = mutableListOf<UserAction>(UserAction.SelfAssessment(0, vid, 6))
        val evs = mutableListOf<SessionEvidence>()
        var day = startDay
        repeat(sessions) { i ->
            val snap = engine.replay(evs, actions)
            val plan = planFor(routine, snap, profile, day, excludedVariationIds = excludedVariationIds)
            evs += doneWithoutLogs("$vid-seed-$i", day, plan)
            day += 2
        }
        return evs to actions
    }

    @Test fun plankLongLeverKeepsRisingWithoutLoggedNumbers() {
        val routine = singleRoutine("core", "plank-long-lever", Pattern.CORE_ANTI_EXTENSION, Area.CORE, "anti-extension")
        // Isolate the true dead-end case (no other harder CORE_ANTI_EXTENSION exercises usable) to verify the rising-target engine rule.
        val excluded = catalog.variations.filter { it.id != "plank-long-lever" && Pattern.CORE_ANTI_EXTENSION in it.patterns }.map { it.id }.toSet()
        val (evs, actions) = masterToTopTarget("plank-long-lever", routine, noSlidersProfile, sessions = 3, excludedVariationIds = excluded)
        val at50 = engine.replay(evs, actions).variations.getValue("plank-long-lever")
        assertEquals(50, at50.topTarget)

        val plan50 = planFor(routine, engine.replay(evs, actions), noSlidersProfile, day = 10, excludedVariationIds = excluded)
        val work50 = plan50.blocks.filter { it.type == BlockType.WORK && it.variationId == "plank-long-lever" }
        assertTrue(work50.isNotEmpty() && work50.all { it.levelFiveEligible && it.target?.value == 50 })

        var day = 10
        repeat(6) { i ->
            val snap = engine.replay(evs, actions)
            val plan = planFor(routine, snap, noSlidersProfile, day, excludedVariationIds = excluded)
            evs += doneWithoutLogs("plank-raise-$i", day, plan)
            day += 2
        }
        val after = engine.replay(evs, actions).variations.getValue("plank-long-lever")
        assertEquals(60, after.topTarget, "plank-long-lever should rise 50 -> 55 -> 60 with Done-only sessions")
    }

    @Test fun pallofPressKeepsRisingWithoutLoggedNumbers() {
        val routine = singleRoutine("core2", "pallof-press", Pattern.CORE_ANTI_ROTATION, Area.CORE, "pallof-press")
        val (evs, actions) = masterToTopTarget("pallof-press", routine, noSlidersProfile, sessions = 3)
        assertEquals(13, engine.replay(evs, actions).variations.getValue("pallof-press").topTarget)

        var day = 10
        repeat(6) { i ->
            val snap = engine.replay(evs, actions)
            val plan = planFor(routine, snap, noSlidersProfile, day)
            evs += doneWithoutLogs("pallof-raise-$i", day, plan)
            day += 2
        }
        assertEquals(15, engine.replay(evs, actions).variations.getValue("pallof-press").topTarget)
    }

    @Test fun pikePushupFallbackKeepsRisingWithoutLoggedNumbers() {
        val routine = singleRoutine("push2", "pike-pushup", Pattern.PUSH_VERTICAL, Area.UPPER_BODY, "hspu")
        val excluded = catalog.variations.filter { it.id != "pike-pushup" && Pattern.PUSH_VERTICAL in it.patterns }.map { it.id }.toSet()
        val (evs, actions) = masterToTopTarget("pike-pushup", routine, floorOnlyProfile, sessions = 3, excludedVariationIds = excluded)
        assertEquals(13, engine.replay(evs, actions).variations.getValue("pike-pushup").topTarget)

        var day = 10
        repeat(6) { i ->
            val snap = engine.replay(evs, actions)
            val plan = planFor(routine, snap, floorOnlyProfile, day, excludedVariationIds = excluded)
            evs += doneWithoutLogs("pike-raise-$i", day, plan)
            day += 2
        }
        assertEquals(15, engine.replay(evs, actions).variations.getValue("pike-pushup").topTarget)
    }

    @Test fun slowStepChinupAndDipKeepRisingWithoutLoggedNumbers() {
        val chinRoutine = singleRoutine("pull", "chinup-full", Pattern.PULL_VERTICAL, Area.UPPER_BODY, "pullup")
        val (chinEvs, chinActions) = masterToTopTarget("chinup-full", chinRoutine, noSlidersProfile, sessions = 2)
        assertEquals(9, engine.replay(chinEvs, chinActions).variations.getValue("chinup-full").topTarget)

        var day = 10
        repeat(4) { i ->
            val snap = engine.replay(chinEvs, chinActions)
            val plan = planFor(chinRoutine, snap, noSlidersProfile, day)
            chinEvs += doneWithoutLogs("chin-raise-$i", day, plan)
            day += 2
        }
        val chinAfter = engine.replay(chinEvs, chinActions).variations.getValue("chinup-full")
        assertEquals(11, chinAfter.topTarget)
        assertEquals(11, chinAfter.workingTarget)

        val dipRoutine = singleRoutine("push2", "dip-parallel", Pattern.PUSH_VERTICAL, Area.UPPER_BODY, "dip")
        val dipProfile = floorOnlyProfile.copy(items = listOf(EquipmentItem("dip-support")))
        val dipExcluded = catalog.variations.filter { it.id != "dip-parallel" && Pattern.PUSH_VERTICAL in it.patterns }.map { it.id }.toSet()
        val (dipEvs, dipActions) = masterToTopTarget("dip-parallel", dipRoutine, dipProfile, sessions = 2, excludedVariationIds = dipExcluded)
        assertEquals(11, engine.replay(dipEvs, dipActions).variations.getValue("dip-parallel").topTarget)

        day = 10
        repeat(4) { i ->
            val snap = engine.replay(dipEvs, dipActions)
            val plan = planFor(dipRoutine, snap, dipProfile, day, excludedVariationIds = dipExcluded)
            dipEvs += doneWithoutLogs("dip-raise-$i", day, plan)
            day += 2
        }
        val dipAfter = engine.replay(dipEvs, dipActions).variations.getValue("dip-parallel")
        assertEquals(13, dipAfter.topTarget)
        assertEquals(13, dipAfter.workingTarget)
    }

    @Test fun autoTopTargetStillStopsOnSkipDiscomfortOrBelowTarget() {
        val routine = singleRoutine("core2", "pallof-press", Pattern.CORE_ANTI_ROTATION, Area.CORE, "pallof-press")
        val (evs, actions) = masterToTopTarget("pallof-press", routine, noSlidersProfile, sessions = 3)
        val snap0 = engine.replay(evs, actions)
        assertEquals(13, snap0.variations.getValue("pallof-press").topTarget)

        val plan = planFor(routine, snap0, noSlidersProfile, day = 10)
        val firstWork = plan.blocks.first { it.type == BlockType.WORK }.id

        val skippedEv = doneWithoutLogs("skip", 10, plan, skipBlockId = firstWork).single()
        assertFalse(skippedEv.qualifying)

        val painEv = doneWithoutLogs("pain", 10, plan, blockFeedback = mapOf(firstWork to Feedback(discomfort = true))).single()
        assertFalse(painEv.qualifying)
        assertTrue(engine.replay(evs + painEv, actions).holds.containsKey("pallof"))

        val belowEv = doneWithoutLogs("below", 10, plan, blockFeedback = mapOf(firstWork to Feedback(actualReps = 11))).single()
        assertTrue(belowEv.anyBelow)
        val afterBelowSnap = engine.replay(evs + belowEv, actions)
        assertNull(afterBelowSnap.variations.getValue("pallof-press").topTarget)
        val nextPlan = planFor(routine, afterBelowSnap, noSlidersProfile, day = 12)
        assertEquals(12, nextPlan.blocks.first { it.type == BlockType.WORK }.target?.value)
    }

    @Test fun manualTargetAboveLevelFiveStillRequiresLoggedNumbersEvenWhenMatchingTopTarget() {
        val routine = singleRoutine("core2", "pallof-press", Pattern.CORE_ANTI_ROTATION, Area.CORE, "pallof-press")
        val (evs, actions) = masterToTopTarget("pallof-press", routine, noSlidersProfile, sessions = 3)
        val snap0 = engine.replay(evs, actions)
        assertEquals(13, snap0.variations.getValue("pallof-press").topTarget)

        val manualEdits = PlanEdits(tierOverrides = mapOf("core2" to 5), levelFiveTargets = mapOf("core2" to 13))
        val manualPlan = planFor(routine, snap0, noSlidersProfile, day = 10, edits = manualEdits)
        val unlogged = doneWithoutLogs("manual-unlogged", 10, manualPlan).single()
        assertNull(unlogged.prescribedTier)
        assertFalse(unlogged.qualifying)
        assertTrue(engine.replay(evs + unlogged, actions).variations.getValue("pallof-press").streakDays.isEmpty())

        val logged = doneWithoutLogs(
            "manual-logged", 10, manualPlan,
            blockFeedback = manualPlan.blocks.filter { it.type == BlockType.WORK }.associate { it.id to Feedback(actualReps = 13) },
        ).single()
        assertEquals(5, logged.prescribedTier)
        assertTrue(logged.qualifying)
        assertEquals(listOf(10), engine.replay(evs + logged, actions).variations.getValue("pallof-press").streakDays)
    }

    @Test fun manualSlowStepTargetAboveLevelFiveStillRequiresLoggedNumbers() {
        val chinRoutine = singleRoutine("pull", "chinup-full", Pattern.PULL_VERTICAL, Area.UPPER_BODY, "pullup")
        val actions = listOf(UserAction.SelfAssessment(0, "chinup-full", 6))
        val snap0 = engine.replay(emptyList(), actions)
        val manualPlan = planFor(
            chinRoutine, snap0, noSlidersProfile, day = 2,
            edits = PlanEdits(tierOverrides = mapOf("pull" to 5), levelFiveTargets = mapOf("pull" to 12)),
        )
        val unlogged = doneWithoutLogs("chin-manual-unlogged", 2, manualPlan).single()
        assertNull(unlogged.prescribedTier)
        val after = engine.replay(listOf(unlogged), actions).variations.getValue("chinup-full")
        assertEquals(8, after.workingTarget, "unlogged manual above-L5 target must not advance SLOW_STEP")
        assertTrue(after.streakDays.isEmpty())
    }

    @Test fun flowProgramWithAutoTopTargetStillRequiresLoggedNumbers() {
        val routine = singleRoutine("core2", "pallof-press", Pattern.CORE_ANTI_ROTATION, Area.CORE, "pallof-press")
        val (evs, actions) = masterToTopTarget("pallof-press", routine, noSlidersProfile, sessions = 3)
        val plan = planFor(routine, engine.replay(evs, actions), noSlidersProfile, day = 10)
            .copy(fixedProgramId = "prog", flow = true)
        assertTrue(doneWithoutLogs("flow-unlogged", 10, plan).isEmpty())
    }

    @Test fun oldPlanWithoutAutoTopTargetFieldCountsOnlyWhenMatchingTopTarget() {
        val json = Json { ignoreUnknownKeys = true }
        val legacyJson = """{"id":"w1","type":"WORK","durationSeconds":60,"roundIndex":1,"slotId":"core2","variationId":"pallof-press","target":{"type":"REPS","value":13},"prescriptionTier":5,"levelFiveEligible":true}"""
        val decoded = json.decodeFromString(TimelineBlock.serializer(), legacyJson)
        assertTrue(decoded.levelFiveEligible)

        val routine = singleRoutine("core2", "pallof-press", Pattern.CORE_ANTI_ROTATION, Area.CORE, "pallof-press")
        val (evs, actions) = masterToTopTarget("pallof-press", routine, noSlidersProfile, sessions = 3)
        assertEquals(13, engine.replay(evs, actions).variations.getValue("pallof-press").topTarget)

        val basePlan = planFor(routine, engine.replay(evs, actions), noSlidersProfile, day = 10)
        fun legacyPlan(value: Int): WorkoutPlan = basePlan.copy(
            blocks = basePlan.blocks.filter { it.type == BlockType.WORK }.mapIndexed { i, _ ->
                json.decodeFromString(
                    TimelineBlock.serializer(),
                    """{"id":"w${i + 1}","type":"WORK","durationSeconds":60,"roundIndex":${i + 1},"slotId":"core2","variationId":"pallof-press","target":{"type":"REPS","value":$value},"prescriptionTier":5,"levelFiveEligible":true}""",
                )
            },
        )

        // Matching topTarget (13 == 13) -> counts!
        val matchEvs = (0..2).flatMap { i -> doneWithoutLogs("legacy-match-$i", 10 + i * 2, legacyPlan(13)) }
        assertEquals(14, engine.replay(evs + matchEvs, actions).variations.getValue("pallof-press").topTarget)

        // Non-matching target (15 != 13) -> ignored!
        val mismatchEvs = (0..2).flatMap { i -> doneWithoutLogs("legacy-mismatch-$i", 10 + i * 2, legacyPlan(15)) }
        val afterMismatch = engine.replay(evs + mismatchEvs, actions).variations.getValue("pallof-press")
        assertEquals(13, afterMismatch.topTarget)
        assertTrue(afterMismatch.streakDays.isEmpty())
    }
}
