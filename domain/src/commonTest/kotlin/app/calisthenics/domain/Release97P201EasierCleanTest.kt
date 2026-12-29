package app.calisthenics.domain

import app.calisthenics.domain.content.parseCatalog
import app.calisthenics.domain.feedback.SessionEvidence
import app.calisthenics.domain.progression.ProgressionEngine
import app.calisthenics.domain.progression.UserAction
import kotlin.random.Random
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertTrue

class Release97P201EasierCleanTest {
    private val catalog = parseCatalog(fixtureText("content/starter/catalog.json"))
    private val engine = ProgressionEngine(catalog)

    private fun ev(
        id: String,
        vid: String,
        day: Int,
        tier: Int,
        target: Int,
        version: Int = 1,
        levelFiveEligible: Boolean = false,
        shortfall: Int? = null,
        shortfallAvg: Int? = shortfall,
        shortfallSmall: Boolean = false,
        discomfort: Boolean = false,
    ) = SessionEvidence(
        sessionId = id,
        variationId = vid,
        familyId = catalog.variation(vid)!!.familyId,
        day = day,
        prescribedTier = tier,
        completedWorkBlocks = 3,
        skippedOrPartial = false,
        anyBelow = shortfall != null,
        discomfort = discomfort,
        discomfortReportedDay = if (discomfort) day else null,
        easierOverride = false,
        assumedBlocks = 0,
        confirmedBlocks = 3,
        minQualifyingBlocks = 2,
        shortfallValue = shortfall,
        shortfallAvg = shortfallAvg,
        shortfallSmallMiss = shortfallSmall,
        prescribedTargetValue = target,
        progressionEvidenceVersion = version,
        levelFiveEligible = levelFiveEligible,
    )

    @Test fun gluteBridgeKeepsStarFiveAfterEasierCleanSession() {
        val actions = listOf(UserAction.SelfAssessment(0, "glute-bridge", 3))
        val evs = listOf(
            ev("s1", "glute-bridge", day = 1, tier = 3, target = 12, version = 0),
            ev("s2", "glute-bridge", day = 3, tier = 5, target = 18, version = 0, levelFiveEligible = true),
            ev("s3", "glute-bridge", day = 6, tier = 5, target = 18, version = 0, levelFiveEligible = true),
            ev("s4", "glute-bridge", day = 8, tier = 5, target = 18, version = 0, levelFiveEligible = true),
            ev("s5", "glute-bridge", day = 12, tier = 5, target = 18, version = 1),
            // Easier clean session at level 3 after level 5 is already achieved.
            ev("s6", "glute-bridge", day = 19, tier = 3, target = 12, version = 1),
            ev("s7", "glute-bridge", day = 21, tier = 5, target = 18, version = 1),
        )
        val snap = engine.replay(evs, actions)
        val p = snap.variations.getValue("glute-bridge")
        assertEquals(5, p.tier)
        assertTrue(5 in p.achievedTiers, "star 5 must not be lost: achieved=${p.achievedTiers}")
    }

    @Test fun pushupUnevenStaysAtLevelFiveAfterEasierCleanSession() {
        val actions = listOf(UserAction.SelfAssessment(0, "pushup-uneven", 4, achievedUpTo = 3))
        val evs = listOf(
            ev("s1", "pushup-uneven", day = 1, tier = 4, target = 11, version = 1),
            ev("s2", "pushup-uneven", day = 11, tier = 4, target = 11, version = 1),
            ev("s3", "pushup-uneven", day = 15, tier = 4, target = 11, version = 1),
            // Now at level 5 (achieved [1, 2, 3, 4]). No miss at level 5.
            // Clean session at level 4 must NOT drop back to level 4.
            ev("s4", "pushup-uneven", day = 19, tier = 4, target = 11, version = 1),
        )
        val snap = engine.replay(evs, actions)
        val p = snap.variations.getValue("pushup-uneven")
        assertEquals(5, p.tier)
        assertEquals(setOf(1, 2, 3, 4), p.achievedTiers)
    }

    @Test fun easierCleanSessionLowersOnlyWhenCurrentNeverCleanAndLastWasMiss() {
        val actions = listOf(UserAction.SelfAssessment(0, "pushup-standard", 4))
        // Case A: never clean at L4, last at L4 was a miss (small miss so tier stays 4) -> clean L2 lowers to L2.
        val afterMissThenLower = engine.replay(
            listOf(
                ev("s1", "pushup-standard", day = 1, tier = 4, target = 12, shortfall = 11, shortfallSmall = true),
                ev("s2", "pushup-standard", day = 3, tier = 2, target = 8),
            ),
            actions,
        ).variations.getValue("pushup-standard")
        assertEquals(2, afterMissThenLower.tier)

        // Case B: clean at L4 once, then miss L4, then clean L2 -> stays at L4.
        val afterCleanMissLower = engine.replay(
            listOf(
                ev("s1", "pushup-standard", day = 1, tier = 4, target = 12),
                ev("s2", "pushup-standard", day = 3, tier = 4, target = 12, shortfall = 11, shortfallSmall = true),
                ev("s3", "pushup-standard", day = 5, tier = 2, target = 8),
            ),
            actions,
        ).variations.getValue("pushup-standard")
        assertEquals(4, afterCleanMissLower.tier)
    }

    @Test fun slowStepEasierCleanSessionRespectsRule() {
        val actions = listOf(UserAction.SelfAssessment(0, "pullup-full", 4))
        // Clean at L3 while at L4 with no miss at L4 must NOT lower tier or workingTarget.
        val kept = engine.replay(
            listOf(ev("s1", "pullup-full", day = 1, tier = 3, target = 6)),
            actions,
        ).variations.getValue("pullup-full")
        assertEquals(4, kept.tier)

        // Never clean at L4, small miss at L4, then clean L3 -> lowers to L3.
        val lowered = engine.replay(
            listOf(
                ev("s1", "pullup-full", day = 1, tier = 4, target = 8, shortfall = 7, shortfallSmall = true),
                ev("s2", "pullup-full", day = 3, tier = 3, target = 6),
            ),
            actions,
        ).variations.getValue("pullup-full")
        assertEquals(3, lowered.tier)
        assertEquals(6, lowered.workingTarget)
    }

    @Test fun invertedRowStillEndsAtLevelTwoTargetSix() {
        val actions = listOf(UserAction.SelfAssessment(0, "inverted-row", 4))
        val evs = listOf(
            ev("b1b94eed", "inverted-row", day = 20743, tier = 4, target = 10, version = 0, shortfall = 6, shortfallAvg = 6),
            ev("98777149", "inverted-row", day = 20746, tier = 2, target = 6, version = 0, shortfall = 3, shortfallAvg = 3),
            ev("ec39851b", "inverted-row", day = 20769, tier = 3, target = 8, version = 1, shortfall = 3, shortfallAvg = 3),
            ev("a7e82a3c", "inverted-row", day = 20801, tier = 1, target = 4, version = 1),
            ev("c253e174", "inverted-row", day = 20803, tier = 1, target = 4, version = 1),
            ev("f1da19d2", "inverted-row", day = 20805, tier = 1, target = 4, version = 1),
            ev("6cbb1a9c", "inverted-row", day = 20808, tier = 3, target = 8, version = 1, shortfall = 7, shortfallAvg = 7, shortfallSmall = true),
            ev("b18c39bd", "inverted-row", day = 20810, tier = 4, target = 6, version = 1),
        )
        val snap = engine.replay(evs, actions)
        val p = snap.variations.getValue("inverted-row")
        assertEquals(2, p.tier)
        assertEquals(null, p.reducedTarget)
        assertEquals(6, engine.currentTarget(snap, "inverted-row")?.second?.value)
    }

    @Test fun randomCleanSessionWithoutMissOrPainNeverLowersLevel() {
        val rng = Random(97201)
        val ids = listOf("inverted-row", "pushup-standard", "pullup-full", "dip-parallel", "glute-bridge", "plank")
        for (vid in ids) {
            val pol = catalog.policyForVariation(vid)!!
            repeat(30) { trial ->
                val startTier = rng.nextInt(1, 6)
                val actions = listOf(UserAction.SelfAssessment(0, vid, startTier))
                val evs = mutableListOf<SessionEvidence>()
                var day = 1
                repeat(12) { s ->
                    day += rng.nextInt(1, 4)
                    val before = engine.replay(evs, actions).variations[vid]
                    val curTier = before?.tier ?: startTier
                    val tier = rng.nextInt(1, 6)
                    val target = pol.tier(tier).target.value
                    val nextEv = ev("r-$trial-$s", vid, day = day, tier = tier, target = target)
                    val after = engine.replay(evs + nextEv, actions).variations.getValue(vid)
                    assertTrue(
                        after.tier >= curTier,
                        "$vid trial=$trial step=$s clean session without prior miss lowered tier $curTier -> ${after.tier}",
                    )
                    evs += nextEv
                }
            }
        }
    }
}
