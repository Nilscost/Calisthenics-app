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
import kotlin.test.assertNotEquals
import kotlin.test.assertTrue

class Release98T5DeadEndTest {
    private val catalog = parseCatalog(fixtureText("content/starter/catalog.json"))
    private val engine = ProgressionEngine(catalog)

    private val genevaNoSlidersProfile = EquipmentProfile(
        id = "geneva-no-sliders",
        name = "Geneva (no sliders)",
        items = listOf(
            EquipmentItem("low-bar"),
            EquipmentItem("dip-support"),
            EquipmentItem("chair"),
            EquipmentItem("box"),
            EquipmentItem("bench"),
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

    @Test fun rkcPlankLevel5MetThreeTimesWithoutSlidersPlansBodySawLevel1WithFindingSet() {
        val bodySaw = catalog.variation("body-saw")!!
        assertTrue(
            bodySaw.equipmentAlternatives.any { it.needs.isEmpty() && it.capabilities.isEmpty() },
            "body-saw must have a no-equipment alternative (socks/towel on smooth floor)",
        )
        assertTrue(
            bodySaw.instructions.any { it.contains("No sliders", ignoreCase = true) || it.contains("socks", ignoreCase = true) },
            "body-saw instructions must explain the socks/towel option",
        )

        val actions = listOf(UserAction.SelfAssessment(0, "plank-long-lever", 5, achievedUpTo = 4))
        val evs = listOf(
            evClean("m1", "plank-long-lever", day = 1, tier = 5, target = 45, routeId = "anti-extension"),
            evClean("m2", "plank-long-lever", day = 3, tier = 5, target = 45, routeId = "anti-extension"),
            evClean("m3", "plank-long-lever", day = 5, tier = 5, target = 45, routeId = "anti-extension"),
        )
        val snap = engine.replay(evs, actions)
        assertEquals("body-saw", snap.activeInFamily["plank"])

        val routine = Routine(
            id = "test-core",
            name = "Core",
            revision = 1,
            goalId = "general",
            defaultFocus = setOf(StrengthFocus.CORE),
            slots = listOf(RoutineSlot("core", Pattern.CORE_ANTI_EXTENSION, Area.CORE, "plank-long-lever", progressionRouteId = "anti-extension", rotateAlternates = false)),
        )
        val plan = (generate(
            PlanInput(
                planId = "p-rkc",
                createdAtEpochMs = 0L,
                nowDay = 7,
                catalog = catalog,
                routine = routine,
                draft = SessionDraft(durationSeconds = 30 * 60, rounds = 3, focus = setOf(StrengthFocus.CORE), stretchAreas = emptySet(), profileId = genevaNoSlidersProfile.id, stretchOn = false, warmupOn = false, cooldownOn = false),
                profile = genevaNoSlidersProfile,
                progress = snap,
            ),
        ) as PlanResult.Ready).plan

        val coreWork = plan.blocks.filter { it.type == BlockType.WORK && it.slotId == "core" }
        assertTrue(coreWork.isNotEmpty())
        assertEquals("body-saw", coreWork.first().variationId)
        assertEquals(1, coreWork.first().prescriptionTier)
        assertTrue(coreWork.any { it.findingSet }, "body-saw should start with a finding set")
    }

    @Test fun masteredBodySawWithoutWheelOrRingsMovesToSamePatternNotMasteredExerciseNotBodySawRepeat() {
        val actions = listOf(UserAction.SelfAssessment(0, "body-saw", 5, achievedUpTo = 4))
        val evs = listOf(
            evClean("b1", "body-saw", day = 1, tier = 5, target = 15, routeId = "anti-extension"),
            evClean("b2", "body-saw", day = 3, tier = 5, target = 15, routeId = "anti-extension"),
            evClean("b3", "body-saw", day = 5, tier = 5, target = 15, routeId = "anti-extension"),
        )
        val snap = engine.replay(evs, actions)
        assertTrue(5 in snap.variations.getValue("body-saw").achievedTiers)

        val routine = Routine(
            id = "test-core",
            name = "Core",
            revision = 1,
            goalId = "general",
            defaultFocus = setOf(StrengthFocus.CORE),
            slots = listOf(RoutineSlot("core", Pattern.CORE_ANTI_EXTENSION, Area.CORE, "body-saw", progressionRouteId = "anti-extension", rotateAlternates = false)),
        )
        val plan = (generate(
            PlanInput(
                planId = "p-bsaw",
                createdAtEpochMs = 0L,
                nowDay = 7,
                catalog = catalog,
                routine = routine,
                draft = SessionDraft(durationSeconds = 30 * 60, rounds = 3, focus = setOf(StrengthFocus.CORE), stretchAreas = emptySet(), profileId = genevaNoSlidersProfile.id, stretchOn = false, warmupOn = false, cooldownOn = false),
                profile = genevaNoSlidersProfile,
                progress = snap,
            ),
        ) as PlanResult.Ready).plan

        val chosen = plan.blocks.first { it.type == BlockType.WORK && it.slotId == "core" }.variationId!!
        val chosenVar = catalog.variation(chosen)!!
        val bodySawRank = catalog.variation("body-saw")!!.difficultyRank
        assertNotEquals("body-saw", chosen, "Must not repeat mastered body-saw when a usable not-mastered same-pattern exercise exists")
        assertTrue(Pattern.CORE_ANTI_EXTENSION in chosenVar.patterns, "Replacement must share CORE_ANTI_EXTENSION pattern, got $chosen")
        assertTrue(chosenVar.difficultyRank >= bodySawRank, "Replacement rank (${chosenVar.difficultyRank}) must be >= body-saw rank ($bodySawRank)")
        assertFalse(chosenVar.kind == Kind.MOBILITY || chosenVar.kind == Kind.STRETCH || chosen.startsWith("pilates-"))
    }

    @Test fun masteredCalfRaiseWithNoHarderUsableSamePatternExerciseRepeatsMasteredStep() {
        val actions = listOf(UserAction.SelfAssessment(0, "calf-raise-step-single", 5, achievedUpTo = 4))
        val evs = listOf(
            evClean("c1", "calf-raise-step-single", day = 1, tier = 5, target = 20, routeId = "calf"),
            evClean("c2", "calf-raise-step-single", day = 3, tier = 5, target = 20, routeId = "calf"),
            evClean("c3", "calf-raise-step-single", day = 5, tier = 5, target = 20, routeId = "calf"),
        )
        val snap = engine.replay(evs, actions)
        val routine = Routine(
            id = "test-calf",
            name = "Calf",
            revision = 1,
            goalId = "general",
            defaultFocus = setOf(StrengthFocus.LOWER_BODY),
            slots = listOf(RoutineSlot("extra", Pattern.CALF_RAISE, Area.LOWER_BODY, "calf-raise-step-single", progressionRouteId = "calf", rotateAlternates = false)),
        )
        val plan = (generate(
            PlanInput(
                planId = "p-calf",
                createdAtEpochMs = 0L,
                nowDay = 7,
                catalog = catalog,
                routine = routine,
                draft = SessionDraft(durationSeconds = 30 * 60, rounds = 3, focus = setOf(StrengthFocus.LOWER_BODY), stretchAreas = emptySet(), profileId = genevaNoSlidersProfile.id, stretchOn = false, warmupOn = false, cooldownOn = false),
                profile = genevaNoSlidersProfile,
                progress = snap,
            ),
        ) as PlanResult.Ready).plan

        val calfWork = plan.blocks.first { it.type == BlockType.WORK && it.slotId == "extra" }
        assertEquals("calf-raise-step-single", calfWork.variationId)
        assertEquals(5, calfWork.prescriptionTier)
    }
}
