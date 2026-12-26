package app.calisthenics.domain

import app.calisthenics.domain.content.parseCatalog
import app.calisthenics.domain.feedback.SessionEvidence
import app.calisthenics.domain.model.*
import app.calisthenics.domain.planner.*
import app.calisthenics.domain.progression.ProgressionEngine
import app.calisthenics.domain.progression.UserAction
import app.calisthenics.domain.routine.SessionDraft
import app.calisthenics.domain.routine.StarterRoutine
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertTrue

class Release97P203NoDuplicatesTest {
    private val catalog = parseCatalog(fixtureText("content/starter/catalog.json"))
    private val engine = ProgressionEngine(catalog)

    private val genevaProfile = EquipmentProfile(
        id = "geneva",
        name = "Geneva",
        items = listOf(
            EquipmentItem("low-bar"),
            EquipmentItem("dip-support"),
            EquipmentItem("box"),
            EquipmentItem("bench"),
            EquipmentItem("chair", suitability = setOf("stable")),
            EquipmentItem("foot-anchor"),
            EquipmentItem("mat"),
        ),
        capabilities = setOf("floor-space", "wall"),
    )

    private fun evClean(id: String, vid: String, day: Int, tier: Int, target: Int, routeId: String) = SessionEvidence(
        sessionId = id,
        variationId = vid,
        familyId = catalog.variation(vid)!!.familyId,
        day = day,
        prescribedTier = tier,
        completedWorkBlocks = 3,
        skippedOrPartial = false,
        anyBelow = false,
        discomfort = false,
        discomfortReportedDay = null,
        easierOverride = false,
        assumedBlocks = 0,
        confirmedBlocks = 3,
        minQualifyingBlocks = 2,
        prescribedTargetValue = target,
        progressionEvidenceVersion = 1,
        progressionRouteId = routeId,
    )

    @Test fun generatedWorkoutNeverContainsDuplicateVariation() {
        val actions = listOf(
            UserAction.SelfAssessment(0, "single-leg-deadlift", 5, achievedUpTo = 4),
            UserAction.SelfAssessment(0, "arch-rocks", 2),
        )
        val evs = listOf(
            evClean("r1", "single-leg-deadlift", day = 1, tier = 5, target = 20, routeId = "rdl-hinge"),
            evClean("r2", "single-leg-deadlift", day = 3, tier = 5, target = 20, routeId = "rdl-hinge"),
            evClean("r3", "single-leg-deadlift", day = 5, tier = 5, target = 20, routeId = "rdl-hinge"),
            evClean("e1", "arch-rocks", day = 2, tier = 2, target = 8, routeId = "extension"),
        )
        val snap = engine.replay(evs, actions)
        val plan = (buildTrainPlan(
            catalog, StarterRoutine.routine, snap, genevaProfile,
            TrainSettings(goalId = "general", profileId = genevaProfile.id, rounds = 3, format = WorkoutFormat.PAIRS, exercisesPerRound = 9),
        ) as PlanResult.Ready).plan
        val firstRoundIds = plan.blocks.filter { it.type == BlockType.WORK && (it.roundIndex == 1 || it.roundIndex == null) }
            .distinctBy { it.slotId }
            .mapNotNull { it.variationId }
        assertEquals(firstRoundIds.size, firstRoundIds.distinct().size, "duplicate variation in generated plan: $firstRoundIds")
        assertFalse(firstRoundIds.count { it == "arch-rocks" } > 1)
    }

    @Test fun hingeWithoutBandUsesSlidingLegCurlWhenUsable() {
        val actions = listOf(
            UserAction.SelfAssessment(0, "single-leg-deadlift", 5, achievedUpTo = 4),
            UserAction.SelfAssessment(0, "hip-thrust-single-leg", 4, achievedUpTo = 3),
        )
        val evs = listOf(
            evClean("r1", "single-leg-deadlift", day = 1, tier = 5, target = 20, routeId = "rdl-hinge"),
            evClean("r2", "single-leg-deadlift", day = 3, tier = 5, target = 20, routeId = "rdl-hinge"),
            evClean("r3", "single-leg-deadlift", day = 5, tier = 5, target = 20, routeId = "rdl-hinge"),
        )
        val snap = engine.replay(evs, actions)
        val routine = Routine(
            id = "test-hinge",
            name = "Hinge",
            revision = 1,
            goalId = "general",
            defaultFocus = setOf(StrengthFocus.LOWER_BODY),
            slots = listOf(RoutineSlot("hinge", Pattern.HINGE, Area.LOWER_BODY, "rdl-bodyweight", progressionRouteId = "rdl-hinge", rotateAlternates = false)),
        )
        val plan = (generate(
            PlanInput(
                planId = "h1", createdAtEpochMs = 0L, nowDay = 7, catalog = catalog, routine = routine,
                draft = SessionDraft(durationSeconds = 30 * 60, rounds = 3, focus = setOf(StrengthFocus.LOWER_BODY), stretchAreas = emptySet(), profileId = genevaProfile.id, stretchOn = false, warmupOn = false, cooldownOn = false),
                profile = genevaProfile, progress = snap,
            ),
        ) as PlanResult.Ready).plan
        val vid = plan.blocks.first { it.type == BlockType.WORK && it.slotId == "hinge" }.variationId
        assertTrue(vid != null && vid.startsWith("slide-"), "expected sliding leg curl, got $vid")
    }

    @Test fun hingeWithoutBandMovesToNotMasteredSamePatternWhenSlidesUnmet() {
        val actions = listOf(
            UserAction.SelfAssessment(0, "single-leg-deadlift", 5, achievedUpTo = 4),
        )
        val evs = listOf(
            evClean("r1", "single-leg-deadlift", day = 1, tier = 5, target = 20, routeId = "rdl-hinge"),
            evClean("r2", "single-leg-deadlift", day = 3, tier = 5, target = 20, routeId = "rdl-hinge"),
            evClean("r3", "single-leg-deadlift", day = 5, tier = 5, target = 20, routeId = "rdl-hinge"),
        )
        val snap = engine.replay(evs, actions)
        val routine = Routine(
            id = "test-hinge-2",
            name = "Hinge",
            revision = 1,
            goalId = "general",
            defaultFocus = setOf(StrengthFocus.LOWER_BODY),
            slots = listOf(RoutineSlot("hinge", Pattern.HINGE, Area.LOWER_BODY, "rdl-bodyweight", progressionRouteId = "rdl-hinge", rotateAlternates = false)),
        )
        val plan = (generate(
            PlanInput(
                planId = "h2", createdAtEpochMs = 0L, nowDay = 7, catalog = catalog, routine = routine,
                draft = SessionDraft(durationSeconds = 30 * 60, rounds = 3, focus = setOf(StrengthFocus.LOWER_BODY), stretchAreas = emptySet(), profileId = genevaProfile.id, stretchOn = false, warmupOn = false, cooldownOn = false),
                profile = genevaProfile, progress = snap,
            ),
        ) as PlanResult.Ready).plan
        val block = plan.blocks.first { it.type == BlockType.WORK && it.slotId == "hinge" }
        val chosen = catalog.variation(block.variationId!!)!!
        val masteredRank = catalog.variation("single-leg-deadlift")!!.difficultyRank
        // 9.8 T5: must not repeat mastered single-leg-deadlift while a usable not-mastered HINGE exercise at >= rank exists.
        assertTrue(chosen.id != "single-leg-deadlift", "Must move off mastered single-leg-deadlift, got ${chosen.id}")
        assertTrue(Pattern.HINGE in chosen.patterns && chosen.difficultyRank >= masteredRank)
        assertFalse(chosen.kind == Kind.MOBILITY || chosen.kind == Kind.STRETCH || chosen.id.startsWith("pilates-"))
    }

    @Test fun explicitHandAddedSlotMayStillRepeatVariation() {
        val routine = Routine(
            id = "test-add",
            name = "Add",
            revision = 1,
            goalId = "general",
            defaultFocus = setOf(StrengthFocus.UPPER_BODY),
            slots = listOf(
                RoutineSlot("push", Pattern.PUSH_HORIZONTAL, Area.UPPER_BODY, "pushup-standard"),
                RoutineSlot("add-pushup-standard", Pattern.PUSH_HORIZONTAL, Area.UPPER_BODY, "pushup-standard"),
            ),
        )
        val plan = (generate(
            PlanInput(
                planId = "a1", createdAtEpochMs = 0L, nowDay = 0, catalog = catalog, routine = routine,
                draft = SessionDraft(durationSeconds = 30 * 60, rounds = 2, focus = setOf(StrengthFocus.UPPER_BODY), stretchAreas = emptySet(), profileId = genevaProfile.id, stretchOn = false, warmupOn = false, cooldownOn = false),
                profile = genevaProfile,
            ),
        ) as PlanResult.Ready).plan
        val slots = plan.blocks.filter { it.type == BlockType.WORK && (it.roundIndex == 1 || it.roundIndex == null) }
            .distinctBy { it.slotId }
        assertEquals(2, slots.count { it.variationId == "pushup-standard" })
    }

    @Test fun twoGeneratedSlotsPointingAtSameVariationNeverDuplicateIt() {
        val routine = Routine(
            id = "test-dup",
            name = "Dup",
            revision = 1,
            goalId = "general",
            defaultFocus = setOf(StrengthFocus.LOWER_BODY),
            slots = listOf(
                RoutineSlot("hinge", Pattern.HINGE, Area.LOWER_BODY, "arch-rocks", progressionRouteId = "extension"),
                RoutineSlot("extra", Pattern.HINGE, Area.LOWER_BODY, "arch-rocks", progressionRouteId = "extension"),
            ),
        )
        val plan = (generate(
            PlanInput(
                planId = "d1", createdAtEpochMs = 0L, nowDay = 0, catalog = catalog, routine = routine,
                draft = SessionDraft(durationSeconds = 30 * 60, rounds = 2, focus = setOf(StrengthFocus.LOWER_BODY), stretchAreas = emptySet(), profileId = genevaProfile.id, stretchOn = false, warmupOn = false, cooldownOn = false),
                profile = genevaProfile,
            ),
        ) as PlanResult.Ready).plan
        val ids = plan.blocks.filter { it.type == BlockType.WORK && (it.roundIndex == 1 || it.roundIndex == null) }
            .distinctBy { it.slotId }
            .mapNotNull { it.variationId }
        assertEquals(ids.size, ids.distinct().size, "duplicate variation in generated plan: $ids")
        assertEquals(1, ids.count { it == "arch-rocks" })
    }
}
