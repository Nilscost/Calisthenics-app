package app.calisthenics.domain

import app.calisthenics.domain.content.parseCatalog
import app.calisthenics.domain.feedback.SessionEvidence
import app.calisthenics.domain.model.ProgressionPace
import app.calisthenics.domain.model.ProgressionPolicy
import app.calisthenics.domain.model.TargetType
import app.calisthenics.domain.planner.cappedTarget
import app.calisthenics.domain.progression.ProgressionEngine
import app.calisthenics.domain.progression.UserAction
import app.calisthenics.domain.progression.VariationProgress
import kotlin.random.Random
import kotlin.test.Test

class Release97T04LevelsTest {
    private val catalog = parseCatalog(fixtureText("content/starter/catalog.json"))
    private val engine = ProgressionEngine(catalog)

    private fun stepperTargets(pol: ProgressionPolicy, p: VariationProgress?): List<Int> {
        val slowStep = pol.pace == ProgressionPace.SLOW_STEP && pol.tiers.first().target.type == TargetType.REPS
        return (1..5).map { t ->
            val own = cappedTarget(pol.tier(t).target, pol).value
            if (p == null) own
            else {
                val working = if (slowStep && p.tier == t) p.workingTarget else null
                val reduced = p.takeIf { it.reducedTargetTier == t }?.reducedTarget
                val top = if (t == 5) p.topTarget else null
                when {
                    top != null -> maxOf(top, own)
                    working != null -> working
                    reduced != null -> reduced
                    else -> own
                }
            }
        }
    }

    @Test fun bigMissLowersLevelKeepsStarsAndRisesStrictly() {
        val rowPol = catalog.policyForVariation("inverted-row")!!
        val actions = listOf(UserAction.SelfAssessment(0, "inverted-row", 4))
        val before = engine.replay(emptyList(), actions)
        val starsBefore = before.variations.getValue("inverted-row").earnedStars()
        kotlin.test.assertEquals(4, before.tierFor("inverted-row"))

        val bigMiss = SessionEvidence(
            sessionId = "s1",
            variationId = "inverted-row",
            familyId = catalog.variation("inverted-row")!!.familyId,
            day = 2,
            prescribedTier = 4,
            completedWorkBlocks = 3,
            skippedOrPartial = false,
            anyBelow = true,
            discomfort = false,
            discomfortReportedDay = null,
            easierOverride = false,
            assumedBlocks = 0,
            confirmedBlocks = 3,
            minQualifyingBlocks = 2,
            shortfallValue = 6,
            shortfallAvg = 6,
            shortfallSmallMiss = false,
            prescribedTargetValue = 10,
        )
        val after = engine.replay(listOf(bigMiss), actions)
        val p = after.variations.getValue("inverted-row")
        kotlin.test.assertEquals(2, p.tier)
        kotlin.test.assertNull(p.reducedTarget)
        kotlin.test.assertTrue(p.earnedStars() >= starsBefore)
        val targets = stepperTargets(rowPol, p)
        kotlin.test.assertEquals(listOf(4, 6, 8, 10, 12), targets)
        for (i in 0 until 4) kotlin.test.assertTrue(targets[i] < targets[i + 1], "targets not strictly rising: $targets")
    }

    @Test fun propertyTestRandomHistoriesHaveStrictlyRisingStepperTargetsAndNeverLoseStars() {
        val rng = Random(9704)
        val sampleIds = listOf("inverted-row", "pushup-standard", "pullup-full", "dip-parallel", "plank")
        for (vid in sampleIds) {
            val pol = catalog.policyForVariation(vid)!!
            val fam = catalog.variation(vid)!!.familyId
            val isHold = pol.tiers.first().target.type == TargetType.HOLD_SECONDS
            val step = if (isHold) 5 else 1
            repeat(40) { trial ->
                val startTier = rng.nextInt(1, 6)
                val actions = listOf(UserAction.SelfAssessment(0, vid, startTier))
                val evs = mutableListOf<SessionEvidence>()
                var prevStars = 0
                var day = 1
                repeat(15) { s ->
                    day += rng.nextInt(1, 5)
                    val snap = engine.replay(evs, actions)
                    val cur = snap.variations[vid]
                    val curTargets = stepperTargets(pol, cur)
                    for (i in 0 until 4) {
                        kotlin.test.assertTrue(
                            curTargets[i] < curTargets[i + 1],
                            "$vid trial=$trial step=$s state=$cur targets=$curTargets not strictly rising",
                        )
                    }
                    val curStars = cur?.earnedStars() ?: 0
                    kotlin.test.assertTrue(
                        curStars >= prevStars,
                        "$vid trial=$trial step=$s stars dropped from $prevStars to $curStars",
                    )
                    prevStars = curStars

                    val curTier = cur?.tier ?: startTier
                    val prescribedTier = when (rng.nextInt(5)) {
                        0 -> (curTier - 1).coerceAtLeast(1)
                        1 -> (curTier + 1).coerceAtMost(5)
                        else -> curTier
                    }
                    val prescribedTarget = curTargets[prescribedTier - 1]
                    val roll = rng.nextInt(10)
                    val shortfall = when {
                        roll < 3 -> (prescribedTarget - step).coerceAtLeast(step)
                        roll < 6 -> (prescribedTarget - step * rng.nextInt(2, 5)).coerceAtLeast(step)
                        else -> null
                    }
                    val smallMiss = shortfall != null && (prescribedTarget - shortfall) <= step
                    evs += SessionEvidence(
                        sessionId = "s-$trial-$s",
                        variationId = vid,
                        familyId = fam,
                        day = day,
                        prescribedTier = prescribedTier,
                        completedWorkBlocks = 3,
                        skippedOrPartial = false,
                        anyBelow = shortfall != null,
                        discomfort = false,
                        discomfortReportedDay = null,
                        easierOverride = false,
                        assumedBlocks = 0,
                        confirmedBlocks = 3,
                        minQualifyingBlocks = 2,
                        shortfallValue = shortfall,
                        shortfallAvg = shortfall,
                        shortfallSmallMiss = smallMiss,
                        prescribedTargetValue = prescribedTarget,
                        progressionEvidenceVersion = 1,
                    )
                }
            }
        }
    }
}
