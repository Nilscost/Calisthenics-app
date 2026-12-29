package app.calisthenics.domain

import app.calisthenics.domain.content.parseCatalog
import app.calisthenics.domain.feedback.SessionEvidence
import app.calisthenics.domain.model.*
import app.calisthenics.domain.planner.estimateDurationSeconds
import app.calisthenics.domain.planner.buildTrainPlan
import app.calisthenics.domain.planner.PlanResult
import app.calisthenics.domain.planner.TrainSettings
import app.calisthenics.domain.equipment.SeedProfiles
import app.calisthenics.domain.progression.ProgressionEngine
import app.calisthenics.domain.progression.UserAction
import app.calisthenics.domain.routine.StarterRoutine
import kotlin.test.Test

class Release97T06LegRepsTest {
    private val catalog = parseCatalog(fixtureText("content/starter/catalog.json"))
    private val engine = ProgressionEngine(catalog)

    private val expected = mapOf(
        "split-squat" to listOf(10, 12, 15, 18, 20),
        "split-squat-bulgarian" to listOf(10, 12, 15, 18, 20),
        "step-up" to listOf(10, 12, 15, 18, 20),
        "step-up-deep" to listOf(10, 12, 15, 18, 20),
        "lunge-reverse" to listOf(10, 12, 15, 18, 20),
        "lunge-lateral" to listOf(10, 12, 15, 18, 20),
        "squat-cossack" to listOf(10, 12, 15, 18, 20),
        "single-leg-deadlift" to listOf(10, 12, 15, 18, 20),
        "bridge-single-leg" to listOf(10, 12, 15, 18, 20),
        "hip-thrust-single-leg" to listOf(10, 12, 15, 18, 20),
        "walking-lunge" to listOf(10, 12, 15, 18, 20),
        "squat-air" to listOf(15, 20, 25, 30, 35),
        "glute-bridge" to listOf(15, 20, 25, 30, 35),
        "rdl-bodyweight" to listOf(15, 20, 25, 30, 35),
        "squat-assisted" to listOf(12, 15, 20, 25, 30),
        "squat-box" to listOf(10, 12, 15, 18, 20),
        "squat-half" to listOf(10, 12, 15, 18, 20),
    )

    @Test fun legRepLaddersAndWorkWindowsMatchD6() {
        for ((vid, reps) in expected) {
            val pol = catalog.policyForVariation(vid)!!
            kotlin.test.assertEquals(reps, pol.tiers.map { it.target.value }, "targets mismatch for $vid")
            for (tier in pol.tiers) {
                kotlin.test.assertTrue(
                    tier.workWindowSeconds >= tier.target.value * 6,
                    "$vid L${tier.index}: window ${tier.workWindowSeconds}s too short for ${tier.target.value} reps",
                )
            }
        }
        // Strength-limited exercises must NOT have been doubled.
        kotlin.test.assertEquals(listOf(2, 3, 5, 6, 8), catalog.policyForVariation("squat-pistol-assisted")!!.tiers.map { it.target.value })
        kotlin.test.assertEquals(listOf(2, 3, 5, 6, 8), catalog.policyForVariation("squat-shrimp")!!.tiers.map { it.target.value })
        kotlin.test.assertEquals(listOf(2, 3, 4, 5, 6), catalog.policyForVariation("nordic-negative-banded")!!.tiers.map { it.target.value })
    }

    @Test fun oldSessionsKeepStarsAndMasteredSplitSquatStaysMastered() {
        // Old policy snapshot for split-squat (5/6/8/10/12) where the user mastered level 5 at 12 reps.
        val oldPolicy = catalog.policyForVariation("split-squat")!!.let { p ->
            val oldReps = listOf(5, 6, 8, 10, 12)
            p.copy(tiers = p.tiers.mapIndexed { i, t -> t.copy(target = t.target.copy(value = oldReps[i])) })
        }
        val evs = listOf(1, 3, 5).map { day ->
            SessionEvidence(
                sessionId = "s$day",
                variationId = "split-squat",
                familyId = catalog.variation("split-squat")!!.familyId,
                day = day,
                prescribedTier = 5,
                completedWorkBlocks = 6,
                skippedOrPartial = false,
                anyBelow = false,
                discomfort = false,
                discomfortReportedDay = null,
                easierOverride = false,
                assumedBlocks = 0,
                confirmedBlocks = 6,
                minQualifyingBlocks = 2,
                prescribedTargetValue = 12,
                progressionRouteId = "squat",
                progressionEvidenceVersion = 1,
                effectivePolicySnapshot = oldPolicy,
                demonstratedTier = 5,
            )
        }
        val snap = engine.replay(evs, listOf(UserAction.SelfAssessment(0, "split-squat", 5)))
        val vp = snap.variations.getValue("split-squat")
        kotlin.test.assertTrue(5 in vp.achievedTiers, "split-squat must stay mastered: $vp")
        kotlin.test.assertEquals("split-squat-bulgarian", snap.activeInFamily[vp.familyId])
    }

    @Test fun planTimerCapFitsEstimateWithNewLegReps() {
        val snap = engine.replay(emptyList(), listOf(UserAction.SelfAssessment(0, "split-squat", 5)))
        val plan = (buildTrainPlan(
            catalog, StarterRoutine.routine, snap, SeedProfiles.home,
            TrainSettings(goalId = "general", profileId = SeedProfiles.home.id, rounds = 3, format = WorkoutFormat.PAIRS, exercisesPerRound = 9),
        ) as PlanResult.Ready).plan
        val est = estimateDurationSeconds(plan, snap.sessionPace)
        kotlin.test.assertTrue(plan.plannedDurationSeconds >= est, "timer cap ${plan.plannedDurationSeconds}s < estimate ${est}s")
    }
}
