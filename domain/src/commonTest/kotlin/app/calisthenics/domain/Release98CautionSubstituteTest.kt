package app.calisthenics.domain

import app.calisthenics.domain.content.parseCatalog
import app.calisthenics.domain.feedback.SessionEvidence
import app.calisthenics.domain.model.*
import app.calisthenics.domain.planner.*
import app.calisthenics.domain.progression.ProgressionEngine
import app.calisthenics.domain.progression.UserAction
import app.calisthenics.domain.routine.SessionDraft
import kotlin.test.Test
import kotlin.test.assertTrue

/** An exercise with a strong warning is never picked as a stand-in; it only comes up as a step of its own progression or by hand. */
class Release98CautionSubstituteTest {
    private val catalog = parseCatalog(fixtureText("content/starter/catalog.json"))
    private val engine = ProgressionEngine(catalog)
    private val profile = EquipmentProfile(
        id = "home", name = "Home",
        items = listOf("low-bar", "dip-support", "chair", "box", "bench", "mat").map { EquipmentItem(it) },
        capabilities = setOf("floor-space", "wall"),
    )

    /** Every stand-in in turn: whatever is chosen gets excluded, so the next choice shows up. */
    private fun standIns(mastered: String, routeId: String, slotId: String, intent: Pattern, area: Area, focus: StrengthFocus, target: Int, profile: EquipmentProfile = this.profile): List<String> {
        val evs = listOf(1, 3, 5).map { day ->
            SessionEvidence(
                sessionId = "s$day", variationId = mastered, familyId = catalog.variation(mastered)!!.familyId, day = day, prescribedTier = 5,
                completedWorkBlocks = 3, skippedOrPartial = false, anyBelow = false, discomfort = false, discomfortReportedDay = null,
                easierOverride = false, assumedBlocks = 0, confirmedBlocks = 3, minQualifyingBlocks = 2, prescribedTargetValue = target,
                progressionEvidenceVersion = 1, progressionRouteId = routeId,
            )
        }
        val snap = engine.replay(evs, listOf(UserAction.SelfAssessment(0, mastered, 5, achievedUpTo = 4)))
        val routine = Routine(
            id = "r", name = "R", revision = 1, goalId = "general", defaultFocus = setOf(focus),
            slots = listOf(RoutineSlot(slotId, intent, area, mastered, progressionRouteId = routeId, rotateAlternates = false)),
        )
        val seen = mutableListOf<String>()
        repeat(40) {
            val res = generate(
                PlanInput(
                    planId = "p", createdAtEpochMs = 0L, nowDay = 7, catalog = catalog, routine = routine,
                    draft = SessionDraft(durationSeconds = 30 * 60, rounds = 3, focus = setOf(focus), stretchAreas = emptySet(), profileId = profile.id, stretchOn = false, warmupOn = false, cooldownOn = false),
                    profile = profile, progress = snap, excludedVariationIds = seen.toSet(),
                ),
            )
            val next = (res as? PlanResult.Ready)?.plan?.blocks?.firstOrNull { it.type == BlockType.WORK && it.slotId == slotId }?.variationId ?: return seen
            if (next in seen) return seen
            seen += next
        }
        return seen
    }

    private fun check(chosen: List<String>, routeId: String) {
        val own = catalog.progressionRoutes.first { it.id == routeId }.let { r -> r.mainPath + r.members.map { it.variationId } }
        assertTrue(chosen.size >= 3, "expected several stand-ins, got $chosen")
        val bad = chosen.filter { catalog.variation(it)!!.cautionStrong && it !in own }
        assertTrue(bad.isEmpty(), "strong-warning exercises picked automatically: $bad (all: $chosen)")
    }

    @Test fun hingeStandInsNeverCarryAStrongWarning() =
        check(standIns("single-leg-deadlift", "rdl-hinge", "hinge", Pattern.HINGE, Area.LOWER_BODY, StrengthFocus.LOWER_BODY, 12), "rdl-hinge")

    @Test fun coreStandInsNeverCarryAStrongWarning() =
        check(standIns("body-saw", "anti-extension", "core", Pattern.CORE_ANTI_EXTENSION, Area.CORE, StrengthFocus.CORE, 15), "anti-extension")

    @Test fun withoutALowBarAFinishedDipLeadsToTheLSitDip() {
        val dipBarsOnly = EquipmentProfile("bars", "Bars", listOf(EquipmentItem("dip-support"), EquipmentItem("mat")), setOf("floor-space", "wall"))
        assertTrue(standIns("dip-parallel", "dip", "push2", Pattern.PUSH_VERTICAL, Area.UPPER_BODY, StrengthFocus.UPPER_BODY, 10, dipBarsOnly).first() == "dip-l-sit")
    }

    @Test fun withALowBarTheStraightBarDipComesFirst() =
        assertTrue(standIns("dip-parallel", "dip", "push2", Pattern.PUSH_VERTICAL, Area.UPPER_BODY, StrengthFocus.UPPER_BODY, 10).first() == "dip-straight-bar")

    @Test fun aFinishedVUpLeadsToTheTuckDragonFlag() =
        assertTrue(standIns("v-up", "floor-legraise", "core", Pattern.CORE_ANTI_EXTENSION, Area.CORE, StrengthFocus.CORE, 15).first() == "dragon-flag-tuck")

    @Test fun aFinishedPistolSquatLeadsToTheDeficitShrimpSquat() =
        assertTrue(standIns("squat-pistol", "squat", "legs", Pattern.SQUAT, Area.LOWER_BODY, StrengthFocus.LOWER_BODY, 6).first() == "squat-shrimp-deficit")

    @Test fun aFinishedLongCopenhagenPlankLeadsToTheAdductionRaise() {
        val stable = EquipmentProfile("s", "S", listOf(EquipmentItem("chair", suitability = setOf("stable")), EquipmentItem("mat")), setOf("floor-space", "wall"))
        assertTrue(standIns("copenhagen-side-plank", "side-plank", "core", Pattern.CORE_ANTI_LATERAL, Area.CORE, StrengthFocus.CORE, 20, stable).first() == "copenhagen-adduction")
    }

    @Test fun aFinishedOneArmPushUpLeadsToTheFeetTogetherVersion() =
        assertTrue(standIns("pushup-one-arm", "pushup", "push", Pattern.PUSH_HORIZONTAL, Area.UPPER_BODY, StrengthFocus.UPPER_BODY, 5).first() == "pushup-one-arm-straight-body")
}
