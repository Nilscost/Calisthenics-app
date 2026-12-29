package app.calisthenics.domain

import app.calisthenics.domain.content.parseCatalog
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertTrue

/** 9.8: harder exercises that sat unused in the library now continue the general strength lines. */
class Release98RouteEndsTest {
    private val catalog = parseCatalog(fixtureText("content/starter/catalog.json"))
    private fun tail(id: String, n: Int) = catalog.progressionRoutes.first { it.id == id }.mainPath.takeLast(n)

    @Test fun linesContinueIntoTheHarderExercises() {
        assertEquals(listOf("dip-straight-bar", "dip-l-sit", "dip-forward-lean"), tail("dip", 3))
        assertEquals(listOf("nordic-curl", "harop-curl"), tail("rdl-hinge", 2))
        assertEquals(listOf("copenhagen-side-plank", "copenhagen-adduction"), tail("side-plank", 2))
        assertEquals(listOf("squat-pistol", "squat-shrimp-deficit"), tail("squat", 2))
        assertEquals(listOf("pushup-one-arm", "pushup-one-arm-straight-body"), tail("pushup", 2))
        assertEquals(listOf("v-up", "dragon-flag-tuck", "dragon-flag-adv-tuck", "dragon-flag-one-leg", "dragon-flag-negative", "dragon-flag"), tail("floor-legraise", 6))
        assertEquals(listOf("toes-to-bar", "hanging-windshield-wiper-half", "hanging-windshield-wiper"), tail("hanging-legraise", 3))
    }

    /** Owner question 2026-12-27: front core must not stop at the RKC plank or body saw for lack of an ab wheel. */
    @Test fun frontCoreGoesOnWithoutEquipmentUntilTheStandingRollouts() {
        val path = catalog.progressionRoutes.first { it.id == "anti-extension" }.mainPath
        val free = path.filter { id -> catalog.variation(id)!!.equipmentAlternatives.any { it.needs.isEmpty() && it.capabilities.isEmpty() } }
        assertEquals(listOf("body-saw", "plank-walkout-knees", "rollout-knees", "plank-walkout"), free.takeLast(4))
        assertEquals(path.take(free.size), free, "no step in between may need equipment")
        assertEquals(listOf("rollout-ramp", "rollout-negative", "rollout-standing"), path.drop(free.size))
        val ranks = path.drop(3).map { catalog.variation(it)!!.difficultyRank }
        assertEquals(ranks.sorted(), ranks)
    }

    @Test fun noNewStepCarriesAStrongWarning() =
        listOf("dip", "rdl-hinge", "side-plank", "squat", "pushup", "floor-legraise", "hanging-legraise").forEach { id ->
            assertTrue(tail(id, 6).none { catalog.variation(it)!!.cautionStrong }, id)
        }

    @Test fun dragonFlagStepsStayWithTheDragonFlagInProgress() =
        listOf("dragon-flag-tuck", "dragon-flag").forEach { assertEquals("dragon-flag", catalog.variation(it)!!.progressionGroup) }
}
