package app.calisthenics.domain

import app.calisthenics.domain.routine.StarterRoutine
import app.calisthenics.domain.content.parseCatalog
import app.calisthenics.domain.model.*
import app.calisthenics.domain.planner.buildGeneralRoutine
import app.calisthenics.domain.progression.ProgressionEngine
import app.calisthenics.domain.progression.UserAction
import kotlin.test.Test
import kotlin.test.assertEquals

/** Owner decision 2026-12-27: whenever there is no pull-up bar, the floor leg-raise line fills the leg-raise slot, dip bars or not. */
class Release98FloorLegRaiseTest {
    private val catalog = parseCatalog(fixtureText("content/starter/catalog.json"))
    private val engine = ProgressionEngine(catalog)
    private fun profile(vararg ids: String) = EquipmentProfile("p", "P", ids.map { EquipmentItem(it) }, setOf("floor-space", "wall"))

    /** The leg-raise side of the slot: front core is excluded so that side is always the one chosen. */
    private fun legRaiseSlot(profile: EquipmentProfile, vararg assessed: UserAction): RoutineSlot {
        val frontCore = listOf("anti-extension").flatMap { id -> catalog.progressionRoutes.first { it.id == id }.let { r -> r.mainPath + r.members.map { it.variationId } } }.toSet()
        return buildGeneralRoutine(catalog, StarterRoutine.routine, engine.replay(emptyList(), assessed.toList()), profile, frontCore).slots.first { it.id == "core" }
    }

    @Test fun dipBarsWithoutAPullUpBarUseTheFloorLine() {
        val slot = legRaiseSlot(profile("dip-support"))
        assertEquals("floor-legraise", slot.progressionRouteId)
        assertEquals("lying-knee-tuck", slot.preferredVariationId)
    }

    @Test fun aPullUpBarKeepsTheHangingLine() =
        assertEquals("hanging-legraise", legRaiseSlot(profile("pullup-bar", "dip-support")).progressionRouteId)

    @Test fun aStrongPlankStartsAtStraightLegRaises() =
        assertEquals("leg-raise-lying", legRaiseSlot(profile("dip-support"), UserAction.SelfAssessment(0, "plank", 5, achievedUpTo = 4)).preferredVariationId)

    @Test fun hangingKneeRaisesStartAtStraightLegRaises() =
        assertEquals("leg-raise-lying", legRaiseSlot(profile("dip-support"), UserAction.SelfAssessment(0, "hanging-knee-raise", 2, achievedUpTo = 1)).preferredVariationId)
}
