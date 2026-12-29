package app.calisthenics.domain

import app.calisthenics.domain.content.parseCatalog
import app.calisthenics.domain.equipment.SeedProfiles
import app.calisthenics.domain.feedback.Execution
import app.calisthenics.domain.feedback.Feedback
import app.calisthenics.domain.feedback.Rating
import app.calisthenics.domain.feedback.SessionEvidence
import app.calisthenics.domain.feedback.deriveEvidence
import app.calisthenics.domain.feedback.resolveFeedback
import app.calisthenics.domain.model.Area
import app.calisthenics.domain.model.BlockType
import app.calisthenics.domain.model.EquipmentItem
import app.calisthenics.domain.model.EquipmentProfile
import app.calisthenics.domain.model.Pattern
import app.calisthenics.domain.model.PersonalLevelTargets
import app.calisthenics.domain.model.ProgressionRule
import app.calisthenics.domain.model.Routine
import app.calisthenics.domain.model.RoutineSlot
import app.calisthenics.domain.model.RuleKind
import app.calisthenics.domain.model.Side
import app.calisthenics.domain.model.TargetType
import app.calisthenics.domain.model.WorkoutFormat
import app.calisthenics.domain.model.WorkoutPlan
import app.calisthenics.domain.planner.PlanEdits
import app.calisthenics.domain.planner.PlanResult
import app.calisthenics.domain.planner.TrainSettings
import app.calisthenics.domain.planner.buildFixedProgramPlan
import app.calisthenics.domain.planner.buildTrainPlan
import app.calisthenics.domain.planner.estimateDurationSeconds
import app.calisthenics.domain.progression.ProgressSnapshot
import app.calisthenics.domain.progression.ProgressionEngine
import app.calisthenics.domain.progression.UserAction
import app.calisthenics.domain.session.summarizeSessionProgress
import kotlinx.serialization.json.Json
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertNotNull
import kotlin.test.assertNull
import kotlin.test.assertTrue

class Release97P402FindingSetTest {
    private val catalog = parseCatalog(fixtureText("content/starter/catalog.json"))
    private val engine = ProgressionEngine(catalog)
    private val emptyProgress = ProgressSnapshot(emptyMap(), emptyMap(), emptyMap(), emptyList())
    private val fullGear = EquipmentProfile(
        id = "full-p402",
        name = "Full",
        items = listOf(
            EquipmentItem("pullup-bar"),
            EquipmentItem("low-bar"),
            EquipmentItem("dip-support"),
            EquipmentItem("box"),
            EquipmentItem("bench"),
            EquipmentItem("chair", suitability = setOf("stable")),
            EquipmentItem("mat"),
            EquipmentItem("kettlebell", massGrams = 12000),
            EquipmentItem("resistance-band", strengthLabel = "assorted", suitability = setOf("stable-anchor")),
        ),
        capabilities = setOf("floor-space", "wall"),
    )

    private fun singleSlotRoutine(slotId: String, pattern: Pattern, area: Area, varId: String, routeId: String? = null) =
        Routine(
            id = "r-$varId",
            revision = 1,
            name = varId,
            slots = listOf(RoutineSlot(slotId, pattern, area, varId, progressionRouteId = routeId)),
        )

    private fun planFor(
        varId: String,
        pattern: Pattern,
        area: Area,
        progress: ProgressSnapshot = emptyProgress,
        rounds: Int = 3,
        edits: PlanEdits = PlanEdits(),
        rule: ProgressionRule = ProgressionRule(),
        profile: EquipmentProfile = fullGear,
        routeId: String? = null,
        cat: app.calisthenics.domain.model.Catalog = catalog,
        timed: Boolean = false,
    ): WorkoutPlan {
        val routine = singleSlotRoutine("s1", pattern, area, varId, routeId).copy(rule = rule)
        val res = buildTrainPlan(
            cat, routine, progress, profile,
            TrainSettings(goalId = "general", profileId = profile.id, rounds = rounds, format = WorkoutFormat.STRAIGHT, exercisesPerRound = 1, timed = timed),
            nowDay = 10,
            edits = edits,
        )
        assertTrue(res is PlanResult.Ready, "Expected Ready plan for $varId, got $res")
        return res.plan
    }

    private fun evidenceOf(
        sessionId: String,
        day: Int,
        plan: WorkoutPlan,
        loggedByBlockId: Map<String, Int> = emptyMap(),
        discomfortBlockIds: Set<String> = emptySet(),
        skippedBlockIds: Set<String> = emptySet(),
        cat: app.calisthenics.domain.model.Catalog = catalog,
    ): List<SessionEvidence> {
        val work = plan.blocks.filter { it.type == BlockType.WORK && it.variationId != null }
        val exec = work.associate { b -> b.id to if (b.id in skippedBlockIds) Execution.SKIPPED else Execution.COMPLETED }
        val blockFb = work.associate { b ->
            val isHold = b.target?.type == TargetType.HOLD_SECONDS
            val v = loggedByBlockId[b.id]
            b.id to Feedback(
                rating = null,
                actualReps = if (!isHold) v else null,
                actualHoldSeconds = if (isHold) v else null,
                discomfort = b.id in discomfortBlockIds,
            )
        }
        val outcomes = resolveFeedback(plan, exec, blockFb)
        return deriveEvidence(
            sessionId = sessionId,
            day = day,
            plan = plan,
            outcomes = outcomes,
            familyOf = { cat.variation(it)?.familyId ?: it },
            minQualifyingBlocksOf = { v, tier -> cat.policyForVariation(v)?.tiers?.firstOrNull { it.index == tier }?.minQualifyingBlocks ?: 2 },
            recordedAtEpochMs = day * 86_400_000L,
            loggedBlockIds = loggedByBlockId.keys,
            effectivePolicyOf = cat::policyForVariation,
        )
    }

    @Test fun elevatedPikePushupLogsTenFindsLevelFourAndSixFindsLevelTwo() {
        val plan = planFor("pike-pushup-elevated", Pattern.PUSH_VERTICAL, Area.UPPER_BODY, rounds = 3)
        val work = plan.blocks.filter { it.type == BlockType.WORK && it.variationId == "pike-pushup-elevated" }
        assertEquals(3, work.size)
        assertFalse(work[0].findingSet)
        assertFalse(work[1].findingSet)
        assertTrue(work[2].findingSet)

        // 10 logged -> 10 - 1 = 9 -> level 4 on [3, 5, 7, 9, 12]
        val ev10 = evidenceOf("s10", 10, plan, mapOf(work[2].id to 10))
        val snap10 = engine.replay(ev10, emptyList())
        val vp10 = snap10.variations.getValue("pike-pushup-elevated")
        assertEquals(4, vp10.tier)
        assertEquals(3, vp10.earnedStars())
        assertTrue(vp10.achievedTiers.isEmpty(), "skipped lower levels must not be invented achieved sessions")
        assertEquals(10, vp10.findingResultValue)

        val summary10 = summarizeSessionProgress(catalog, emptyProgress, snap10, listOf("pike-pushup-elevated"))
        val card10 = summary10.exercises.single()
        assertEquals(10, card10.findingLoggedValue)
        assertEquals(4, card10.tier)
        assertEquals(9, card10.levelTarget)

        // 6 logged -> 6 - 1 = 5 -> level 2 on [3, 5, 7, 9, 12]
        val ev6 = evidenceOf("s6", 10, plan, mapOf(work[2].id to 6))
        val snap6 = engine.replay(ev6, emptyList())
        val vp6 = snap6.variations.getValue("pike-pushup-elevated")
        assertEquals(2, vp6.tier)
        assertEquals(1, vp6.earnedStars())
        assertTrue(vp6.achievedTiers.isEmpty())
        assertEquals(6, vp6.findingResultValue)

        // 15 logged -> capped at level 4 (level 5 always earned normally)
        val ev15 = evidenceOf("s15", 10, plan, mapOf(work[2].id to 15))
        val snap15 = engine.replay(ev15, emptyList())
        assertEquals(4, snap15.variations.getValue("pike-pushup-elevated").tier)
    }

    @Test fun singleSetWorkoutMarksThatSetAsFindingSet() {
        val plan = planFor("pike-pushup-elevated", Pattern.PUSH_VERTICAL, Area.UPPER_BODY, rounds = 1)
        val work = plan.blocks.filter { it.type == BlockType.WORK && it.variationId == "pike-pushup-elevated" }
        assertEquals(1, work.size)
        assertTrue(work[0].findingSet)
        val snap = engine.replay(evidenceOf("s1", 10, plan, mapOf(work[0].id to 10)), emptyList())
        assertEquals(4, snap.variations.getValue("pike-pushup-elevated").tier)
    }

    @Test fun doneUntouchedMakesNoLevelChange() {
        val plan = planFor("pike-pushup-elevated", Pattern.PUSH_VERTICAL, Area.UPPER_BODY, rounds = 3)
        val ev = evidenceOf("untouched", 10, plan, loggedByBlockId = emptyMap())
        val snap = engine.replay(ev, emptyList())
        val vp = snap.variations.getValue("pike-pushup-elevated")
        assertEquals(1, vp.tier)
        assertNull(vp.findingResultValue)
        assertEquals(0, vp.earnedStars())
    }

    @Test fun perSideExerciseUsesWeakerSide() {
        val plan = planFor("split-squat", Pattern.LUNGE, Area.LOWER_BODY, rounds = 3)
        val work = plan.blocks.filter { it.type == BlockType.WORK && it.variationId == "split-squat" }
        val lastRound = work.filter { it.roundIndex == 3 }
        assertEquals(setOf(Side.LEFT, Side.RIGHT), lastRound.map { it.side }.toSet())
        assertTrue(lastRound.all { it.findingSet })
        assertTrue(work.filter { it.roundIndex != 3 }.none { it.findingSet })

        // Split squat is [10, 12, 15, 18, 20]. Left=19 (L4), Right=13 (13-1=12 -> L2). Weaker side wins -> L2!
        val left = lastRound.first { it.side == Side.LEFT }
        val right = lastRound.first { it.side == Side.RIGHT }
        val ev = evidenceOf("side", 10, plan, mapOf(left.id to 19, right.id to 13))
        val snap = engine.replay(ev, emptyList())
        val vp = snap.variations.getValue("split-squat")
        assertEquals(2, vp.tier)
        assertEquals(13, vp.findingResultValue)
    }

    @Test fun painOnFindingSessionPreventsRaise() {
        val plan = planFor("pike-pushup-elevated", Pattern.PUSH_VERTICAL, Area.UPPER_BODY, rounds = 3)
        val work = plan.blocks.filter { it.type == BlockType.WORK && it.variationId == "pike-pushup-elevated" }
        val ev = evidenceOf("pain", 10, plan, mapOf(work[2].id to 10), discomfortBlockIds = setOf(work[2].id))
        val snap = engine.replay(ev, emptyList())
        val vp = snap.variations.getValue("pike-pushup-elevated")
        assertEquals(1, vp.tier)
        assertNull(vp.findingResultValue)
        assertNotNull(snap.holds[vp.familyId])
    }

    @Test fun belowStartingTargetUsesNormalMissedSetRulesAndNeverRaises() {
        val plan = planFor("pike-pushup-elevated", Pattern.PUSH_VERTICAL, Area.UPPER_BODY, rounds = 3)
        val work = plan.blocks.filter { it.type == BlockType.WORK && it.variationId == "pike-pushup-elevated" }
        // Starting target is 3 reps; logging 2 on finding set is below target.
        val ev = evidenceOf("miss", 10, plan, mapOf(work[2].id to 2))
        val snap = engine.replay(ev, emptyList())
        val vp = snap.variations.getValue("pike-pushup-elevated")
        assertEquals(1, vp.tier)
        assertNull(vp.findingResultValue)
        assertEquals(3, vp.missedTarget)
    }

    @Test fun backupRoundTripKeepsResultAndDeletingWorkoutRemovesIt() {
        val plan = planFor("pike-pushup-elevated", Pattern.PUSH_VERTICAL, Area.UPPER_BODY, rounds = 3)
        val work = plan.blocks.filter { it.type == BlockType.WORK && it.variationId == "pike-pushup-elevated" }
        val json = Json { ignoreUnknownKeys = true }
        val decodedPlan = json.decodeFromString(WorkoutPlan.serializer(), json.encodeToString(WorkoutPlan.serializer(), plan))
        assertTrue(decodedPlan.blocks.last { it.type == BlockType.WORK }.findingSet)

        val ev = evidenceOf("saved-1", 10, decodedPlan, mapOf(work[2].id to 10))
        val restoredSnap = engine.replay(ev, emptyList())
        assertEquals(4, restoredSnap.variations.getValue("pike-pushup-elevated").tier)

        // Removing the workout from history replays without its evidence -> completely gone
        val afterDelete = engine.replay(emptyList(), emptyList())
        assertNull(afterDelete.variations["pike-pushup-elevated"])
    }

    @Test fun holdFindingSetFitsUpToSixtySecondsIncludesTimeEstimateAndUsesFiveSecondMargin() {
        val plan = planFor("arch-hold-y", Pattern.CORE_ANTI_EXTENSION, Area.CORE, rounds = 3)
        val work = plan.blocks.filter { it.type == BlockType.WORK && it.variationId == "arch-hold-y" }
        assertTrue(work[2].findingSet)
        assertTrue(work[2].durationSeconds > work[0].durationSeconds, "finding set window must fit longer hold")
        assertTrue(work[2].durationSeconds <= 63, "hold finding set window should be capped around 60 s, was ${work[2].durationSeconds}")

        val noFinding = plan.copy(blocks = plan.blocks.map { it.copy(findingSet = false, durationSeconds = work[0].durationSeconds) })
        assertTrue(estimateDurationSeconds(plan) > estimateDurationSeconds(noFinding), "time estimate must include longer finding set")

        // Check arch-hold-y tiers and apply -5 s margin
        val pol = catalog.policyForVariation("arch-hold-y")!!
        val target3 = pol.tier(3).target.value
        val snap = engine.replay(evidenceOf("h1", 10, plan, mapOf(work[2].id to target3 + 5)), emptyList())
        assertEquals(3, snap.variations.getValue("arch-hold-y").tier)
    }

    @Test fun excludesCompletedRepRangeHandPickedPainHoldSafetyCapExplosiveNegativesAndFixedPrograms() {
        // 1. Already completed session
        val firstPlan = planFor("pike-pushup-elevated", Pattern.PUSH_VERTICAL, Area.UPPER_BODY, rounds = 2)
        val doneSnap = engine.replay(evidenceOf("done-1", 1, firstPlan), emptyList())
        val secondPlan = planFor("pike-pushup-elevated", Pattern.PUSH_VERTICAL, Area.UPPER_BODY, progress = doneSnap, rounds = 2)
        assertTrue(secondPlan.blocks.none { it.findingSet })

        // 2. REP_RANGE rule
        val rangePlan = planFor("pike-pushup-elevated", Pattern.PUSH_VERTICAL, Area.UPPER_BODY, rule = ProgressionRule(kind = RuleKind.REP_RANGE))
        assertTrue(rangePlan.blocks.none { it.findingSet })

        // 3. Hand-picked target (tierOverride / freeTarget)
        val overridePlan = planFor("pike-pushup-elevated", Pattern.PUSH_VERTICAL, Area.UPPER_BODY, edits = PlanEdits(tierOverrides = mapOf("s1" to 2)))
        assertTrue(overridePlan.blocks.none { it.findingSet })
        val freePlan = planFor("pike-pushup-elevated", Pattern.PUSH_VERTICAL, Area.UPPER_BODY, edits = PlanEdits(freeTargets = mapOf("s1" to 8)))
        assertTrue(freePlan.blocks.none { it.findingSet })

        // 4. Pain hold
        val painEv = evidenceOf("pain-prev", 1, firstPlan, discomfortBlockIds = setOf(firstPlan.blocks.first { it.type == BlockType.WORK }.id))
        val painSnap = engine.replay(painEv, emptyList())
        val holdPlan = planFor("pike-pushup-elevated", Pattern.PUSH_VERTICAL, Area.UPPER_BODY, progress = painSnap)
        assertTrue(holdPlan.blocks.none { it.findingSet })

        // 5. Safety cap (maxRepsPerSet)
        val clapPlan = planFor("pushup-clap", Pattern.PUSH_HORIZONTAL, Area.UPPER_BODY)
        assertTrue(clapPlan.blocks.none { it.findingSet })

        // 6. Explosive (PLYOMETRIC)
        val jumpPlan = planFor("jump-squat", Pattern.PLYOMETRIC, Area.LOWER_BODY)
        assertTrue(jumpPlan.blocks.none { it.findingSet })

        // 7. Negatives
        val negPlan = planFor("pullup-negative", Pattern.PULL_VERTICAL, Area.UPPER_BODY)
        assertTrue(negPlan.blocks.none { it.findingSet })

        // 8. Personal target rule
        val personalCatalog = catalog.copy(personalTargets = mapOf("pike-pushup-elevated" to PersonalLevelTargets(1, listOf(4, 6, 8, 10, 12))))
        val personalPlan = planFor("pike-pushup-elevated", Pattern.PUSH_VERTICAL, Area.UPPER_BODY, cat = personalCatalog)
        assertTrue(personalPlan.blocks.none { it.findingSet })

        // 9. Fixed program
        val fixed = buildFixedProgramPlan(catalog, catalog.fixedPrograms.first(), SeedProfiles.home, flow = false)
        assertTrue(fixed is app.calisthenics.domain.planner.FixedProgramPlanResult.Ready)
        assertTrue(fixed.plan.blocks.none { it.findingSet })
    }

    @Test fun loadedExerciseGetsFindingSetWithPlannedWeight() {
        val kbPlan = planFor("kettlebell-one-arm-row", Pattern.PULL_HORIZONTAL, Area.UPPER_BODY, rounds = 3)
        val work = kbPlan.blocks.filter { it.type == BlockType.WORK && it.variationId == "kettlebell-one-arm-row" }
        assertTrue(work.all { it.loadGrams == 12000 })
        assertTrue(work.filter { it.roundIndex == 3 }.all { it.findingSet })
        assertTrue(work.filter { it.roundIndex != 3 }.none { it.findingSet })
    }

    @Test fun oldPlanWithoutFindingSetDecodesWithDefaultFalse() {
        val plan = planFor("pike-pushup-elevated", Pattern.PUSH_VERTICAL, Area.UPPER_BODY, rounds = 1)
        val json = Json { ignoreUnknownKeys = true }
        val encoded = json.encodeToString(WorkoutPlan.serializer(), plan).replace(""""findingSet":true,""", "").replace(""","findingSet":true""", "")
        assertFalse(encoded.contains("findingSet"), "test precondition: findingSet key stripped from old JSON")
        val decoded = json.decodeFromString(WorkoutPlan.serializer(), encoded)
        assertFalse(decoded.blocks.single { it.type == BlockType.WORK }.findingSet)
    }

    @Test fun findingSetNeverLowersBelowAppStartingLevel() {
        val plan = planFor("pike-pushup-elevated", Pattern.PUSH_VERTICAL, Area.UPPER_BODY, rounds = 2)
        val work = plan.blocks.filter { it.type == BlockType.WORK && it.variationId == "pike-pushup-elevated" }
        // Simulate an inferred start tier of 3 (target 7). Log 8 -> 8-1=7 (L3) stays 3; log 7 -> 7-1=6 (L2) STILL stays 3!
        val inferredPlan = plan.copy(
            blocks = plan.blocks.map { b ->
                if (b.type == BlockType.WORK && b.variationId == "pike-pushup-elevated")
                    b.copy(prescriptionTier = 3, inferredStartTier = 3, target = app.calisthenics.domain.model.Target(TargetType.REPS, 7))
                else b
            },
        )
        val ev = evidenceOf("inferred-low", 10, inferredPlan, mapOf(work[1].id to 7))
        val snap = engine.replay(ev, emptyList())
        assertEquals(3, snap.variations.getValue("pike-pushup-elevated").tier)
    }
}
