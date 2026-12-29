package app.calisthenics.domain

import app.calisthenics.domain.content.parseCatalog
import app.calisthenics.domain.content.validateCatalog
import app.calisthenics.domain.model.*
import kotlin.test.Test

class Release96T04CatalogFixesTest {
    private val catalog: Catalog by lazy { parseCatalog(fixtureText("content/starter/catalog.json")) }
    private fun tiers(id: String) = catalog.policyForVariation(id)!!.tiers.map { it.target.value }
    private fun eqIds(id: String) = catalog.variation(id)!!.equipmentAlternatives.flatMap { it.needs }.map { it.equipmentId }.toSet()
    private fun caps(id: String) = catalog.variation(id)!!.equipmentAlternatives.flatMap { it.capabilities }.toSet()

    @Test fun defaultPoolRowCalfAntiExtensionHangingLegraiseFixes() {
        // Row: rings support + SPLIT archer-row copy
        for (id in listOf("inverted-row-bent-knees", "inverted-row", "inverted-row-wide", "inverted-row-feet-elevated", "archer-row")) {
            assertTrue("$id should allow rings", "rings" in eqIds(id))
        }
        val archerRow = catalog.variation("archer-row")!!
        assertTrue(archerRow.unilateral)
        assertFalse(archerRow.instructions.joinToString(" ").contains("alternate sides", ignoreCase = true))

        // Calf: bent-knee alternates endurance tiers + no step prerequisite wall
        assertEquals(listOf(20, 25, 30, 35, 40), tiers("calf-raise-bent-knee"))
        assertEquals(listOf(15, 20, 25, 30, 35), tiers("calf-raise-step-bent-knee"))
        assertEquals(listOf(15, 18, 20, 22, 25), tiers("calf-raise-single-bent-knee"))
        assertEquals(listOf(10, 12, 15, 18, 20), tiers("calf-raise-step-single-bent-knee"))
        val singleCalfGroups = catalog.policyForVariation("calf-raise-single")!!.prerequisiteRule.allOf
        assertTrue("calf-raise-single should not require calf-raise-step as a separate AND wall: $singleCalfGroups",
            singleCalfGroups.all { g -> g.any { it.variationTierMet?.variationId == "calf-raise" } })
        val loadedCalfGroups = catalog.policyForVariation("calf-raise-single-loaded")!!.prerequisiteRule.allOf
        assertTrue("calf-raise-single-loaded should not require calf-raise-step-single as a separate AND wall: $loadedCalfGroups",
            loadedCalfGroups.all { g -> g.any { it.variationTierMet?.variationId == "calf-raise-single" } })

        // Anti-extension: rollout-knees unlocked without sliders; rollout-ramp from standing; contralateral <= 30s
        val rolloutKneesGroups = catalog.policyForVariation("rollout-knees")!!.prerequisiteRule.allOf
        assertTrue("rollout-knees should allow plank-long-lever without sliders",
            rolloutKneesGroups.any { g -> g.any { it.variationTierMet?.variationId == "plank-long-lever" } })
        assertTrue(catalog.variation("rollout-ramp")!!.instructions.joinToString(" ").contains("standing", ignoreCase = true))
        assertEquals(listOf(10, 15, 20, 25, 30), tiers("plank-contralateral"))
        assertFalse(catalog.variation("plank-shoulder-tap")!!.instructions.joinToString(" ").contains("Each tap counts as one rep", ignoreCase = true))

        // Hanging leg raise starts at hanging-knee-raise; knee-raise-supported is dip-support alternate
        val hlr = catalog.routeById("hanging-legraise")!!
        assertEquals("hanging-knee-raise", hlr.mainPath.first())
        assertTrue(catalog.policyForVariation("hanging-knee-raise")!!.prerequisiteRule.allOf.isEmpty())
        assertEquals(setOf("dip-support"), eqIds("knee-raise-supported"))
        val wiper = hlr.members.single { it.variationId == "hanging-windshield-wiper" }
        assertEquals(app.calisthenics.domain.model.ProgressionRole.MAIN, wiper.role)   // 9.8: a main step after toes-to-bar
        assertTrue("high-bar" in eqIds("hanging-windshield-wiper"))
    }

    @Test fun defaultPoolAlternatesRdlDipPushupExtensionFixes() {
        // Floor leg raise & side plank alternates cleaned up
        val flr = catalog.routeById("floor-legraise")!!
        val flrMemberIds = flr.members.map { it.variationId }.toSet()
        for (bad in listOf("crunch", "sit-up", "rower-situp", "curl-up-mcgill")) {
            assertFalse("$bad should not be in floor-legraise", bad in flrMemberIds)
        }
        assertEquals(listOf(3, 4, 5, 6, 8), tiers("curl-up-mcgill"))

        val sp = catalog.routeById("side-plank")!!
        val spMemberIds = sp.members.map { it.variationId }.toSet()
        for (bad in listOf("bird-dog", "bicycle-crunch", "russian-twist", "pallof-hold", "pallof-press")) {
            assertFalse("$bad should not be in side-plank", bad in spMemberIds)
        }
        assertTrue("bench" in eqIds("copenhagen-side-plank-short"))
        assertTrue("box" in eqIds("copenhagen-side-plank-short"))

        // RDL hinge continues into nordic
        val rdl = catalog.routeById("rdl-hinge")!!
        assertEquals(listOf("rdl-bodyweight", "single-leg-deadlift", "nordic-negative-banded", "nordic-banded", "nordic-curl", "harop-curl"), rdl.mainPath)
        assertEquals(listOf(10, 12, 15, 18, 20), tiers("single-leg-deadlift")) // 9.7 D6

        // Dip: bench dips moved to LIBRARY, dip-feet-supported promoted to ALTERNATE
        val dip = catalog.routeById("dip")!!
        assertEquals(ProgressionRole.LIBRARY, dip.members.single { it.variationId == "dip-bench-bent-knee" }.role)
        assertEquals(ProgressionRole.LIBRARY, dip.members.single { it.variationId == "dip-bench-feet-elevated" }.role)
        assertEquals(ProgressionRole.ALTERNATE, dip.members.single { it.variationId == "dip-feet-supported" }.role)
        assertEquals(listOf(2, 3, 5, 6, 8), tiers("dip-straight-bar"))

        // Pushup-incline no wall; squat-assisted [12..30] (9.7 D6)
        assertFalse("wall" in caps("pushup-incline"))
        assertEquals(listOf(12, 15, 20, 25, 30), tiers("squat-assisted"))

        // Extension: superman-hold arms by sides (distinct from arch-hold-y)
        assertTrue(catalog.variation("superman-hold")!!.instructions.joinToString(" ").contains("sides", ignoreCase = true))
    }

    @Test fun typosSideFlagsAndCuesFixedWithoutBreakingChestToWallHspu() {
        for (id in listOf("prone-i-raise", "prone-t-raise", "prone-y-raise", "prone-l-raise", "prone-w-raise")) {
            val txt = catalog.variation(id)!!.instructions.joinToString(" ")
            assertFalse("$id typo: $txt", "arms arms" in txt || "arms upper arms" in txt)
        }
        assertEquals(SideMode.ALTERNATING, catalog.variation("skater-bound")!!.sideMode)
        assertEquals(SideMode.ALTERNATING, catalog.variation("jump-lateral")!!.sideMode)
        assertFalse(catalog.variation("ring-support-rto")!!.instructions.joinToString(" ").contains("wider", ignoreCase = true))
        assertFalse("mat" in eqIds("hspu-wall-deficit"))
        // Verified real technique: keep belly-to-the-wall on hspu-wall-negative
        assertTrue(catalog.variation("hspu-wall-negative")!!.instructions.joinToString(" ").contains("belly to the wall", ignoreCase = true))
    }

    @Test fun orderAndHoldFixesOnGripFrontLeverPlancheLsitBackBridge() {
        assertEquals(
            listOf("grip-towel-hang", "grip-twin-towel-hang", "grip-uneven-hang", "grip-one-arm-hang", "grip-uneven-towel-hang", "grip-one-arm-towel-hang"),
            catalog.routeById("grip")!!.mainPath,
        )
        assertEquals(listOf(5, 8, 12, 20, 30), tiers("grip-one-arm-hang"))

        assertEquals(
            listOf("front-lever-tuck", "front-lever-adv-tuck", "front-lever-one-leg", "front-lever-straddle", "front-lever"),
            catalog.routeById("front-lever")!!.mainPath,
        )
        assertEquals(listOf(2, 3, 5, 8, 10), tiers("front-lever"))
        assertTrue("rings" in eqIds("front-lever-tuck"))

        assertEquals(listOf(2, 3, 5, 6, 8), tiers("planche-full"))
        assertEquals(listOf(2, 3, 5, 8, 10), tiers("planche-straddle"))

        assertEquals(listOf(5, 10, 15, 20, 30), tiers("l-sit-floor"))
        assertEquals("l-sit-floor", catalog.routeById("lsit")!!.members.single { it.variationId == "ring-l-sit" }.atVariationId)

        assertEquals(
            listOf("bridge-table", "bridge-incline", "bridge-head", "bridge-half", "bridge-back", "bridge-wall-walkdown", "bridge-wall-walkup", "bridge-closing", "bridge-stand-to-stand"),
            catalog.routeById("back-bridge")!!.mainPath,
        )
        assertEquals(listOf(1, 2, 3, 4, 5), tiers("bridge-stand-to-stand"))
    }

    @Test fun noFlatPlyoLaddersAndTimedConditioningDrills() {
        val flat = catalog.policies.filter { it.tiers.map { t -> t.target.value } == listOf(1, 2, 3, 3, 3) }.map { it.variationId }
        assertEquals("no flat [1,2,3,3,3] ladders", emptyList<String>(), flat)

        for (id in listOf("four-square-hops", "high-knees", "butt-kicks", "bear-crawl", "crab-walk", "lateral-shuffle", "carioca")) {
            assertEquals("$id should be HOLD", Kind.HOLD, catalog.variation(id)!!.kind)
            assertEquals("$id tiers", listOf(15, 20, 30, 45, 60), tiers(id))
        }
        assertEquals(listOf(20, 30, 50, 75, 100), tiers("jump-rope"))
        assertEquals(listOf(2, 3, 4, 5, 6), tiers("shuttle-sprint"))
        assertEquals(listOf(2, 3, 4, 5, 6), tiers("crouch-run"))
        assertTrue(validateCatalog(catalog).ok)
    }
}
