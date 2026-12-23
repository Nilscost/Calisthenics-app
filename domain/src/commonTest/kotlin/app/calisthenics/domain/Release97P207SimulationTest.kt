package app.calisthenics.domain

import app.calisthenics.domain.content.parseCatalog
import app.calisthenics.domain.equipment.isAvailable
import app.calisthenics.domain.feedback.SessionEvidence
import app.calisthenics.domain.load.isLoaded
import app.calisthenics.domain.model.*
import app.calisthenics.domain.planner.*
import app.calisthenics.domain.progression.ProgressionEngine
import app.calisthenics.domain.routine.StarterRoutine
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertTrue

class Release97P207SimulationTest {
    private val catalog = parseCatalog(fixtureText("content/starter/catalog.json"))
    private val engine = ProgressionEngine(catalog)

    private val profiles = listOf(
        EquipmentProfile(
            id = "sim-full",
            name = "Full",
            items = listOf(
                EquipmentItem("pullup-bar"),
                EquipmentItem("low-bar"),
                EquipmentItem("dip-support"),
                EquipmentItem("parallettes"),
                EquipmentItem("bench"),
                EquipmentItem("box"),
                EquipmentItem("chair", suitability = setOf("stable")),
                EquipmentItem("foot-anchor"),
                EquipmentItem("resistance-band", strengthLabel = "assorted", suitability = setOf("stable-anchor")),
                EquipmentItem("sliders"),
                EquipmentItem("ab-wheel"),
                EquipmentItem("mat"),
            ),
            capabilities = setOf("floor-space", "wall"),
        ),
        EquipmentProfile(
            id = "sim-no-bar",
            name = "No bar",
            items = listOf(
                EquipmentItem("low-bar"),
                EquipmentItem("dip-support"),
                EquipmentItem("bench"),
                EquipmentItem("box"),
                EquipmentItem("chair", suitability = setOf("stable")),
                EquipmentItem("foot-anchor"),
                EquipmentItem("resistance-band", strengthLabel = "assorted", suitability = setOf("stable-anchor")),
                EquipmentItem("mat"),
            ),
            capabilities = setOf("floor-space", "wall"),
        ),
        EquipmentProfile(
            id = "sim-no-band",
            name = "No band",
            items = listOf(
                EquipmentItem("pullup-bar"),
                EquipmentItem("low-bar"),
                EquipmentItem("dip-support"),
                EquipmentItem("bench"),
                EquipmentItem("box"),
                EquipmentItem("chair", suitability = setOf("stable")),
                EquipmentItem("foot-anchor"),
                EquipmentItem("mat"),
            ),
            capabilities = setOf("floor-space", "wall"),
        ),
        EquipmentProfile(
            id = "sim-floor",
            name = "Floor only",
            items = emptyList(),
            capabilities = setOf("floor-space", "wall"),
        ),
    )

    private fun isDeclaredTerminalAtCap(vid: String, targetValue: Int?, tier: Int?): Boolean {
        if (tier != 5) return false
        val v = catalog.variation(vid) ?: return false
        if (v.isLoaded()) return true
        val pol = catalog.policyForVariation(vid) ?: return false
        val cap = pol.maxRepsPerSet ?: 999
        val atCap = targetValue != null && targetValue >= cap
        val route = catalog.mainRouteFor(vid)
        val isTerminalRoute = route != null && route.terminal && route.mainPath.lastOrNull() == vid
        val noNext = route == null || (route.mainPath.lastOrNull() == vid && route.terminal)
        return atCap && (isTerminalRoute || noNext)
    }

    private fun slotSide(slotId: String, vid: String, routeId: String?): Char? {
        val rid = routeId ?: catalog.mainRouteFor(vid)?.id
        return when (slotId) {
            "push2" -> when (rid) { "dip" -> 'A'; "hspu" -> 'B'; else -> null }
            "hinge" -> when {
                rid == "hip-bridge" -> 'A'
                rid == "rdl-hinge" || vid.startsWith("slide-") -> 'B'
                else -> null
            }
            "core" -> when {
                rid == "anti-extension" || rid == "hollow" -> 'A'
                rid == "hanging-legraise" || rid == "floor-legraise" -> 'B'
                else -> null
            }
            "core2" -> when {
                rid == "side-plank" -> 'A'
                vid in setOf("pallof-press", "pallof-hold", "plank-shoulder-tap", "plank-arm-leg-reach", "bird-dog") -> 'B'
                else -> null
            }
            "extra" -> when (rid) { "extension" -> 'A'; "calf" -> 'B'; else -> null }
            else -> null
        }
    }

    private fun bothOptionsUsable(slotId: String, profile: EquipmentProfile): Boolean {
        fun routeUsable(routeId: String): Boolean {
            val route = catalog.routeById(routeId) ?: return false
            return route.mainPath.any { id ->
                val v = catalog.variation(id) ?: return@any false
                !v.routineOnly && !v.demonstrationHold && (v.kind == Kind.REPS || v.kind == Kind.HOLD) &&
                    catalog.policyFor(v) != null && isAvailable(v, profile)
            }
        }
        fun varUsable(id: String): Boolean {
            val v = catalog.variation(id) ?: return false
            return !v.routineOnly && !v.demonstrationHold && (v.kind == Kind.REPS || v.kind == Kind.HOLD) &&
                catalog.policyFor(v) != null && isAvailable(v, profile)
        }
        return when (slotId) {
            "push2" -> routeUsable("dip") && routeUsable("hspu")
            "hinge" -> routeUsable("hip-bridge") && routeUsable("rdl-hinge")
            "core" -> routeUsable("anti-extension") && (routeUsable("hanging-legraise") || routeUsable("floor-legraise"))
            "core2" -> routeUsable("side-plank") && listOf("pallof-press", "pallof-hold", "plank-shoulder-tap", "plank-arm-leg-reach", "bird-dog").any(::varUsable)
            "extra" -> routeUsable("extension") && routeUsable("calf")
            else -> false
        }
    }

    @Test fun thirtySixCleanWorkoutsMaintainInvariantsAcrossFourEquipmentProfiles() {
        val allViolations = mutableListOf<String>()
        for (profile in profiles) {
            val evs = mutableListOf<SessionEvidence>()
            val lastSideBySlot = mutableMapOf<String, Char>()
            val streakByVar = mutableMapOf<String, Pair<Pair<Int?, Int?>, Int>>()
            var day = 1

            val exercisesPerRound = if (profile.items.any { it.equipmentId == "pullup-bar" }) 9 else 8
            val violations = mutableListOf<String>()
            var prevFilledSides = emptySet<String>()
            repeat(36) { w ->
                val snap = engine.replay(evs, emptyList())
                val planResult = buildTrainPlan(
                    catalog,
                    StarterRoutine.routine,
                    snap,
                    profile,
                    TrainSettings(
                        goalId = "general",
                        profileId = profile.id,
                        rounds = 3,
                        format = WorkoutFormat.PAIRS,
                        exercisesPerRound = exercisesPerRound,
                    ),
                    nowDay = day,
                )
                assertTrue(planResult is PlanResult.Ready, "${profile.id} workout $w failed to plan: $planResult")
                val plan = planResult.plan
                val firstRound = plan.blocks
                    .filter { it.type == BlockType.WORK && (it.roundIndex == 1 || it.roundIndex == null) }
                    .distinctBy { it.slotId }
                val ids = firstRound.mapNotNull { it.variationId }

                // 1. No duplicate variation in any generated workout.
                if (ids.size != ids.distinct().size) {
                    violations += "${profile.id} w$w DUP: $ids"
                }

                // Track any ext-* fillers that collide with a rotating A/B pair on constrained profiles (e.g. floor-only).
                val filledSidesNow = firstRound.filter { it.slotId?.startsWith("ext-") == true }.mapNotNull { b ->
                    val rid = b.progressionRouteId ?: b.variationId?.let { catalog.mainRouteFor(it)?.id }
                    when (rid) {
                        "dip", "hspu" -> "push2"
                        "hip-bridge", "rdl-hinge" -> "hinge"
                        "anti-extension", "hollow", "hanging-legraise", "floor-legraise" -> "core"
                        "side-plank" -> "core2"
                        "extension", "calf" -> "extra"
                        else -> null
                    }
                }.toSet()

                // 2. No pattern mismatch (MISSING_MOVEMENT) while a same-pattern strength option is usable.
                val mismatchNotes = plan.notes.filter { it.kind == NoteKind.MISSING_MOVEMENT }
                if (mismatchNotes.isNotEmpty()) {
                    violations += "${profile.id} w$w MISMATCH: $mismatchNotes ($ids)"
                }

                // 3. A/B options alternate whenever both options are usable on this profile.
                for (b in firstRound) {
                    val slotId = b.slotId ?: continue
                    val vid = b.variationId ?: continue
                    if (slotId in GENERAL_ROTATING_SLOT_IDS && bothOptionsUsable(slotId, profile)) {
                        val side = slotSide(slotId, vid, b.progressionRouteId)
                        if (side != null) {
                            val prev = lastSideBySlot[slotId]
                            if (prev != null && prev == side && slotId !in prevFilledSides) {
                                violations += "${profile.id} w$w NO-ALT slot=$slotId prev=$prev now=$side vid=$vid"
                            }
                            lastSideBySlot[slotId] = side
                        }
                    }

                    // 4. Track consecutive sessions at the exact same (tier, target.value).
                    val key = b.prescriptionTier to b.target?.value
                    val (prevKey, prevCount) = streakByVar[vid] ?: (null to 0)
                    val nextCount = if (prevKey == key) prevCount + 1 else 1
                    streakByVar[vid] = key to nextCount
                    if (nextCount > 8 && !isDeclaredTerminalAtCap(vid, b.target?.value, b.prescriptionTier)) {
                        violations += "${profile.id} w$w STUCK: $vid L${b.prescriptionTier}@${b.target?.value} x$nextCount"
                    }

                    // Record clean session evidence for the next workout.
                    evs += SessionEvidence(
                        sessionId = "${profile.id}-w$w",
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
                prevFilledSides = filledSidesNow
                day += 2
            }
            if (violations.isNotEmpty()) {
                println("=== VIOLATIONS for ${profile.id} (${violations.size}) ===")
                violations.take(15).forEach(::println)
                allViolations += violations
            }
        }
        assertTrue(allViolations.isEmpty(), "total violations=${allViolations.size}; first: ${allViolations.firstOrNull()}")
    }
}
