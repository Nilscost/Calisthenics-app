package app.calisthenics.domain

import app.calisthenics.domain.content.parseCatalog
import app.calisthenics.domain.equipment.SeedProfiles
import app.calisthenics.domain.model.*
import app.calisthenics.domain.planner.*
import app.calisthenics.domain.progression.ProgressSnapshot
import app.calisthenics.domain.progression.ProgressionEngine
import app.calisthenics.domain.progression.UserAction
import app.calisthenics.domain.routine.StarterRoutine
import kotlin.test.Test

class Release97T02CoreFallbackTest {
    private val catalog = parseCatalog(fixtureText("content/starter/catalog.json"))
    private val engine = ProgressionEngine(catalog)

    private val noBandProfile = EquipmentProfile(
        id = "no-band",
        name = "No band",
        items = listOf(
            EquipmentItem("low-bar"),
            EquipmentItem("dip-support"),
            EquipmentItem("chair"),
            EquipmentItem("box"),
            EquipmentItem("bench"),
        ),
        capabilities = setOf("floor-space", "wall"),
    )

    private fun core2Var(progress: ProgressSnapshot, profile: EquipmentProfile = noBandProfile): String {
        val plan = (buildTrainPlan(
            catalog, StarterRoutine.routine, progress, profile,
            TrainSettings(goalId = "general", profileId = profile.id, rounds = 3, format = WorkoutFormat.PAIRS, exercisesPerRound = 9),
        ) as PlanResult.Ready).plan
        return plan.blocks.first { it.type == BlockType.WORK && it.slotId == "core2" }.variationId!!
    }

    @Test fun advancedCoreWithoutBandNeverPlansBirdDogAndAlternatesTapAndReach() {
        val snap = engine.replay(
            emptyList(),
            listOf(
                UserAction.SelfAssessment(0, "plank-long-lever", 5, 3),
                UserAction.SelfAssessment(0, "side-plank", 5, 5),
            ),
        ).copy(lastSessionOrdByVariation = mapOf("side-plank" to 2, "copenhagen-side-plank-short" to 2))
        val first = core2Var(snap)
        kotlin.test.assertEquals("plank-shoulder-tap", first)
        val afterTap = snap.copy(lastSessionOrdByVariation = snap.lastSessionOrdByVariation + ("plank-shoulder-tap" to 3))
        // Force option B by putting side-plank higher than tap/reach
        val secondSnap = afterTap.copy(lastSessionOrdByVariation = mapOf("side-plank" to 5, "plank-shoulder-tap" to 3))
        val second = core2Var(secondSnap)
        kotlin.test.assertEquals("plank-arm-leg-reach", second)
        val thirdSnap = secondSnap.copy(lastSessionOrdByVariation = mapOf("side-plank" to 6, "plank-shoulder-tap" to 3, "plank-arm-leg-reach" to 4))
        val third = core2Var(thirdSnap)
        kotlin.test.assertEquals("plank-shoulder-tap", third)
    }

    @Test fun plankLevelFourWithoutBandSkipsBirdDog() {
        val snap = engine.replay(
            emptyList(),
            listOf(UserAction.SelfAssessment(0, "plank", 4)),
        ).copy(lastSessionOrdByVariation = mapOf("side-plank-knee" to 2))
        val picked = core2Var(snap)
        kotlin.test.assertTrue(picked in setOf("plank-shoulder-tap", "plank-arm-leg-reach"), "expected tap/reach, got $picked")
    }

    @Test fun beginnerWithoutBandStillGetsBirdDog() {
        val snap = ProgressSnapshot(
            variations = emptyMap(),
            activeInFamily = emptyMap(),
            holds = emptyMap(),
            events = emptyList(),
            lastSessionOrdByVariation = mapOf("side-plank-knee" to 1),
        )
        kotlin.test.assertEquals("bird-dog", core2Var(snap))
    }

    @Test fun withBandPallofPressIsUnchanged() {
        val snap = engine.replay(
            emptyList(),
            listOf(
                UserAction.SelfAssessment(0, "plank-long-lever", 5, 3),
                UserAction.SelfAssessment(0, "side-plank", 5, 5),
            ),
        ).copy(lastSessionOrdByVariation = mapOf("side-plank" to 2))
        val withBand = SeedProfiles.home.copy(
            items = SeedProfiles.home.items + EquipmentItem("resistance-band", suitability = setOf("stable-anchor")),
        )
        kotlin.test.assertEquals("pallof-press", core2Var(snap, withBand))
    }
}
