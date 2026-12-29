package app.calisthenics.domain

import app.calisthenics.domain.content.parseCatalog
import app.calisthenics.domain.content.validateCatalog
import app.calisthenics.domain.feedback.SessionEvidence
import app.calisthenics.domain.model.*
import app.calisthenics.domain.progression.ProgressionEngine
import app.calisthenics.domain.progression.UserAction
import kotlin.test.Test

class Release96T03PushupAndTargetsTest {
    private val catalog: Catalog by lazy { parseCatalog(fixtureText("content/starter/catalog.json")) }
    private fun tiers(id: String) = catalog.policyForVariation(id)!!.tiers.map { it.target.value }

    @Test fun pushupMainPathPutsInclineOneArmBeforeHalfOneArmWithFixedTargets() {
        val path = catalog.routeById("pushup")!!.mainPath
        val archerIdx = path.indexOf("pushup-archer")
        assertTrue(archerIdx >= 0)
        assertEquals(
            listOf("pushup-archer", "pushup-one-arm-elevated", "pushup-half-one-arm", "pushup-one-arm-negative", "pushup-one-arm", "pushup-one-arm-straight-body"),
            path.subList(archerIdx, path.size),
        )
        assertEquals(listOf(3, 4, 5, 6, 8), tiers("pushup-one-arm-elevated"))
        assertEquals(listOf(2, 3, 4, 5, 6), tiers("pushup-half-one-arm"))
    }

    @Test fun generatorTargetBugFixedAcrossRoutesAndCatalogExtras() {
        assertEquals(listOf(1, 2, 3, 4, 5), tiers("rollout-standing"))
        assertEquals(listOf(15, 20, 25, 30, 35), tiers("calf-raise-step"))
        assertEquals(listOf(10, 12, 15, 18, 20), tiers("calf-raise-step-single"))
        assertEquals(listOf(3, 4, 6, 8, 10), tiers("toes-to-bar"))
        assertEquals(listOf(1, 2, 3, 4, 5), tiers("hspu-wall-deficit"))
        assertEquals(listOf(1, 2, 3, 4, 5), tiers("hspu-free-head"))
        assertEquals(listOf(1, 2, 3, 4, 5), tiers("hspu-free"))
        assertEquals(listOf(2, 3, 4, 5, 6), tiers("handstand-wall-walk-up"))
        assertEquals(listOf(2, 3, 4, 5, 6), tiers("pullup-archer"))
        assertEquals(listOf(1, 2, 3, 4, 5), tiers("pullup-one-arm"))
        assertEquals(listOf(2, 3, 4, 5, 6), tiers("pullup-sternum"))
        assertEquals(listOf(3, 4, 5, 6, 8), tiers("row-one-arm-straddle"))
        assertEquals(listOf(2, 3, 4, 5, 6), tiers("row-one-arm"))
        assertEquals(listOf(1, 2, 3, 4, 5), tiers("dragon-flag"))
        assertEquals(listOf(2, 3, 4, 5, 6), tiers("skin-the-cat"))
        assertEquals(listOf(2, 3, 4, 6, 8), tiers("ring-dip"))
        assertEquals(listOf(2, 3, 4, 5, 6), tiers("ring-dip-rto"))
        assertEquals(listOf(1, 2, 3, 4, 5), tiers("ring-muscle-up"))
        assertEquals(listOf(2, 3, 4, 6, 8), tiers("ring-pushup-rto-archer"))
        assertEquals(listOf(1, 2, 3, 4, 5), tiers("handstand-press-elevated"))
        assertEquals(listOf(1, 2, 3, 4, 5), tiers("handstand-press-straddle"))
        // Catalog review fix #3 extras
        assertEquals(listOf(1, 2, 3, 4, 5), tiers("front-lever-row"))
        assertEquals(listOf(1, 2, 3, 4, 5), tiers("planche-tuck-pushup"))
        assertEquals(listOf(3, 4, 6, 8, 10), tiers("pushup-pseudo-planche"))
        assertEquals(listOf(2, 3, 4, 6, 8), tiers("pullup-l-sit"))
        assertEquals(listOf(2, 3, 4, 5, 6), tiers("pullup-pullover"))
        assertEquals(listOf(1, 2, 3, 4, 5), tiers("muscle-up-kipping"))
        assertEquals(listOf(2, 3, 4, 6, 8), tiers("dragon-flag-one-leg"))
        assertEquals(listOf(2, 3, 4, 6, 8), tiers("hanging-windshield-wiper"))
        assertEquals(listOf(1, 2, 3, 4, 5), tiers("pushup-one-arm-straight-body"))
        assertEquals(listOf(2, 3, 4, 6, 8), tiers("squat-pistol-elevated"))
        assertEquals(listOf(1, 2, 3, 4, 5), tiers("handstand-press-bent-arm"))
    }

    @Test fun catalogValidatorRejectsRepChainWhereSuccessorL1ExceedsPredecessorL5() {
        val base = catalog
        val badPolicy = base.policyForVariation("rollout-standing")!!.let { p ->
            p.copy(tiers = p.tiers.mapIndexed { idx, t -> t.copy(target = Target(TargetType.REPS, 8 + idx)) })
        }
        val broken = base.copy(policies = base.policies.map { if (it.id == badPolicy.id) badPolicy else it })
        val report = validateCatalog(broken)
        assertFalse(report.ok)
        assertTrue(report.errors.any { "rollout-standing" in it && "rollout-negative" in it })
    }

    @Test fun archerPushupMasteryHandsOverToInclineOneArmL1() {
        val engine = ProgressionEngine(catalog)
        fun ev(day: Int) = SessionEvidence(
            "s-$day", "pushup-archer", catalog.variation("pushup-archer")!!.familyId, day, 5, 3,
            false, false, false, null, false, 0, 3, 2,
        )
        val snap = engine.replay(listOf(ev(1), ev(4), ev(7)), listOf(UserAction.SelfAssessment(0, "pushup-archer", 5)))
        assertEquals("pushup-one-arm-elevated", snap.activeInFamily["pushup"])
        assertEquals(1, snap.tierFor("pushup-one-arm-elevated") ?: 1)
    }
}
