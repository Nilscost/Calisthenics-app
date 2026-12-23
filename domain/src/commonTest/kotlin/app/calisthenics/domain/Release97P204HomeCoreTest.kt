package app.calisthenics.domain

import app.calisthenics.domain.content.parseCatalog
import app.calisthenics.domain.feedback.SessionEvidence
import app.calisthenics.domain.model.*
import app.calisthenics.domain.planner.*
import app.calisthenics.domain.progression.ProgressionEngine
import app.calisthenics.domain.progression.UserAction
import app.calisthenics.domain.routine.StarterRoutine
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertNotEquals
import kotlin.test.assertTrue

class Release97P204HomeCoreTest {
    private val catalog = parseCatalog(fixtureText("content/starter/catalog.json"))
    private val engine = ProgressionEngine(catalog)

    private val home2Profile = EquipmentProfile(
        id = "home-2",
        name = "home",
        items = listOf(
            EquipmentItem("pullup-bar"),
            EquipmentItem("low-bar"),
            EquipmentItem("dip-support"),
            EquipmentItem("parallettes"),
            EquipmentItem("bench"),
            EquipmentItem("chair", suitability = setOf("stable")),
            EquipmentItem("foot-anchor"),
            EquipmentItem("weight", quantity = 2, massGrams = 2500),
            EquipmentItem("kettlebell", quantity = 1, massGrams = 12000),
            EquipmentItem("resistance-band", strengthLabel = "assorted", suitability = setOf("stable-anchor")),
            EquipmentItem("mat"),
        ),
        capabilities = setOf("floor-space", "wall"),
    )

    @Test fun masteredHangingKneeRaiseTwistingRaisesLevelFiveTargetInsteadOfStalling() {
        val actions = listOf(UserAction.SelfAssessment(0, "hanging-knee-raise-twisting", 5, achievedUpTo = 4))
        val evs = (1..6).map { i ->
            SessionEvidence(
                sessionId = "s$i",
                variationId = "hanging-knee-raise-twisting",
                familyId = catalog.variation("hanging-knee-raise-twisting")!!.familyId,
                day = i * 2,
                prescribedTier = 5,
                completedWorkBlocks = 3,
                skippedOrPartial = false,
                anyBelow = false,
                discomfort = false,
                discomfortReportedDay = null,
                easierOverride = false,
                assumedBlocks = 0,
                confirmedBlocks = 3,
                minQualifyingBlocks = 2,
                prescribedTargetValue = 12,
                progressionEvidenceVersion = 1,
                progressionRouteId = "hanging-legraise",
            )
        }
        val snap = engine.replay(evs, actions)
        val p = snap.variations.getValue("hanging-knee-raise-twisting")
        assertTrue(5 in p.achievedTiers)
        assertTrue((p.topTarget ?: 12) > 12, "expected level 5 target > 12 after 6 clean sessions, got ${p.topTarget}")
    }

    @Test fun home2CoreAlternatesWithoutGettingStuckOnTwistingKneeRaise() {
        val actions = listOf(
            UserAction.SelfAssessment(0, "plank", 4),
            UserAction.SelfAssessment(0, "plank-long-lever", 5, achievedUpTo = 4),
            UserAction.SelfAssessment(0, "side-plank", 5, achievedUpTo = 4),
        )
        val evs = mutableListOf<SessionEvidence>()
        val corePicks = mutableListOf<String>()
        var day = 1
        repeat(16) { i ->
            val snap = engine.replay(evs, actions)
            val plan = (buildTrainPlan(
                catalog, StarterRoutine.routine, snap, home2Profile,
                TrainSettings(goalId = "general", profileId = home2Profile.id, rounds = 3, format = WorkoutFormat.PAIRS, exercisesPerRound = 9),
                nowDay = day,
            ) as PlanResult.Ready).plan
            val firstRound = plan.blocks.filter { it.type == BlockType.WORK && (it.roundIndex == 1 || it.roundIndex == null) }
                .distinctBy { it.slotId }
            val coreBlock = firstRound.first { it.slotId == "core" }
            corePicks += coreBlock.variationId!!
            for (b in firstRound) {
                val vid = b.variationId ?: continue
                evs += SessionEvidence(
                    sessionId = "sim-$i",
                    variationId = vid,
                    familyId = catalog.variation(vid)!!.familyId,
                    day = day,
                    prescribedTier = b.prescriptionTier,
                    completedWorkBlocks = 3,
                    skippedOrPartial = false,
                    anyBelow = false,
                    discomfort = false,
                    discomfortReportedDay = null,
                    easierOverride = false,
                    assumedBlocks = 0,
                    confirmedBlocks = 3,
                    minQualifyingBlocks = 2,
                    prescribedTargetValue = b.target?.value,
                    progressionEvidenceVersion = 1,
                    progressionRouteId = b.progressionRouteId,
                )
            }
            day += 2
        }
        assertTrue(corePicks.count { it == "hanging-knee-raise-twisting" } < corePicks.size / 2,
            "core got stuck on hanging-knee-raise-twisting: $corePicks")
        assertTrue(corePicks.distinct().size >= 2, "core should alternate A/B options: $corePicks")
        // Adjacent workouts must alternate between Option A (anti-extension/hollow) and Option B (hanging-legraise)
        val sides = corePicks.map { vid ->
            if (catalog.logicalRoutesOf(vid).contains("hanging-legraise")) 'B' else 'A'
        }
        for (i in 1 until sides.size) {
            assertNotEquals(sides[i - 1], sides[i], "core A/B did not alternate at workout $i: $corePicks")
        }
    }

    @Test fun home2CoreAlternatesEvenWhenBodySawFallsBackToHollow() {
        val actions = listOf(UserAction.SelfAssessment(0, "plank", 4))
        // Directly simulate body-saw active without plank-long-lever mastered, so fallback is hollow-*
        val evs = mutableListOf<SessionEvidence>()
        val sides = mutableListOf<Char>()
        val corePicks = mutableListOf<String>()
        var day = 1
        // Seed hollow-tuck trained at ordinal 1 so Option A tracks hollow!
        evs += SessionEvidence(
            sessionId = "seed-hollow",
            variationId = "hollow-tuck",
            familyId = catalog.variation("hollow-tuck")!!.familyId,
            day = day,
            prescribedTier = 1,
            completedWorkBlocks = 3,
            skippedOrPartial = false,
            anyBelow = false,
            discomfort = false,
            discomfortReportedDay = null,
            easierOverride = false,
            assumedBlocks = 0,
            confirmedBlocks = 3,
            minQualifyingBlocks = 2,
            prescribedTargetValue = 10,
            progressionEvidenceVersion = 1,
            progressionRouteId = "hollow",
        )
        day += 2
        val snapAfterHollow = engine.replay(evs, actions)
        val plan = (buildTrainPlan(
            catalog, StarterRoutine.routine, snapAfterHollow, home2Profile,
            TrainSettings(goalId = "general", profileId = home2Profile.id, rounds = 3, format = WorkoutFormat.PAIRS, exercisesPerRound = 9),
            nowDay = day,
        ) as PlanResult.Ready).plan
        val coreVid = plan.blocks.first { it.type == BlockType.WORK && it.slotId == "core" }.variationId!!
        assertTrue(catalog.logicalRoutesOf(coreVid).contains("hanging-legraise"),
            "after training hollow fallback for core Option A, next workout should pick Option B (hanging-legraise), got $coreVid")
    }
}
