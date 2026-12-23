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
import kotlin.test.assertNotNull
import kotlin.test.assertTrue

class Release97P202SubstitutesTest {
    private val catalog = parseCatalog(fixtureText("content/starter/catalog.json"))
    private val engine = ProgressionEngine(catalog)

    private val noSlidersProfile = EquipmentProfile(
        id = "no-sliders",
        name = "No sliders",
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

    private fun coreSlotPlan(progress: app.calisthenics.domain.progression.ProgressSnapshot, profile: EquipmentProfile = noSlidersProfile): WorkoutPlan {
        val routine = Routine(
            id = "test-core",
            name = "Core",
            revision = 1,
            goalId = "general",
            defaultFocus = setOf(StrengthFocus.CORE),
            slots = listOf(RoutineSlot("core", Pattern.CORE_ANTI_EXTENSION, Area.CORE, "body-saw", progressionRouteId = "anti-extension", rotateAlternates = false)),
        )
        return (generate(
            PlanInput(
                planId = "p1",
                createdAtEpochMs = 0L,
                nowDay = 7,
                catalog = catalog,
                routine = routine,
                draft = SessionDraft(durationSeconds = 30 * 60, rounds = 3, focus = setOf(StrengthFocus.CORE), stretchAreas = emptySet(), profileId = profile.id, stretchOn = false, warmupOn = false, cooldownOn = false),
                profile = profile,
                progress = progress,
            ),
        ) as PlanResult.Ready).plan
    }

    private fun evClean(id: String, vid: String, day: Int, tier: Int, target: Int) = SessionEvidence(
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
        progressionRouteId = "anti-extension",
    )

    @Test fun bodySawWithoutSlidersStaysOnMasteredPlankLongLeverAndRaisesTarget() {
        val actions = listOf(
            UserAction.SelfAssessment(0, "plank-long-lever", 5, achievedUpTo = 4),
        )
        val initialEvs = listOf(
            evClean("m1", "plank-long-lever", day = 1, tier = 5, target = 45),
            evClean("m2", "plank-long-lever", day = 3, tier = 5, target = 45),
            evClean("m3", "plank-long-lever", day = 5, tier = 5, target = 45),
        )
        val snap = engine.replay(initialEvs, actions)
        assertEquals("body-saw", snap.activeInFamily["plank"])
        assertTrue(5 in snap.variations.getValue("plank-long-lever").achievedTiers)

        val plan = coreSlotPlan(snap)
        val block = plan.blocks.first { it.type == BlockType.WORK && it.slotId == "core" }
        assertEquals("plank-long-lever", block.variationId)
        assertEquals(5, block.prescriptionTier)
        assertFalse(plan.notes.any { it.kind == NoteKind.MISSING_MOVEMENT })

        // Training the mastered fallback cleanly raises its level 5 target (+5s for hold).
        val after = engine.replay(
            initialEvs + listOf(
                evClean("f1", "plank-long-lever", day = 8, tier = 5, target = 45),
                evClean("f2", "plank-long-lever", day = 10, tier = 5, target = 45),
                evClean("f3", "plank-long-lever", day = 12, tier = 5, target = 45),
            ),
            actions,
        )
        assertEquals(50, after.variations.getValue("plank-long-lever").topTarget)
    }

    @Test fun bodySawWithoutSlidersAndWithoutMasteredPlankUsesHollowFamilyNotPilates() {
        val snap = engine.replay(
            emptyList(),
            listOf(UserAction.SelfAssessment(0, "plank", 4)),
        )
        val plan = coreSlotPlan(snap)
        val block = plan.blocks.first { it.type == BlockType.WORK && it.slotId == "core" }
        val vid = block.variationId
        assertNotNull(vid)
        assertFalse(vid.startsWith("pilates-"), "must not pick pilates drill, got $vid")
        val v = catalog.variation(vid)!!
        assertTrue(vid.startsWith("hollow-") || v.familyId == "plank", "expected hollow family fallback for core, got $vid")
    }

    @Test fun generalWorkoutWithoutSlidersNeverReplacesBodySawWithPilates() {
        val actions = listOf(UserAction.SelfAssessment(0, "plank-long-lever", 5, achievedUpTo = 4))
        val evs = listOf(
            evClean("m1", "plank-long-lever", day = 1, tier = 5, target = 45),
            evClean("m2", "plank-long-lever", day = 3, tier = 5, target = 45),
            evClean("m3", "plank-long-lever", day = 5, tier = 5, target = 45),
        )
        val snap = engine.replay(evs, actions)
        val plan = (buildTrainPlan(
            catalog, StarterRoutine.routine, snap, noSlidersProfile,
            TrainSettings(goalId = "general", profileId = noSlidersProfile.id, rounds = 3, format = WorkoutFormat.PAIRS, exercisesPerRound = 9),
        ) as PlanResult.Ready).plan
        val workIds = plan.blocks.filter { it.type == BlockType.WORK }.mapNotNull { it.variationId }.distinct()
        assertFalse(workIds.any { it.startsWith("pilates-") }, "general workout picked pilates drill: $workIds")
    }
}
