// 9.6 T07 (R7, R8, D5): 9-exercise general-strength A/B rotation.
//
// 4 fixed slots (same-rung alternate rotation enabled):
//   Pair 1 (group 1): pull (pull-up/chin-up when a bar is available, else a row variant) + squat (squat/lunge)
//   Pair 3 (group 3): row + push (push-up chain)
// 5 rotating A/B slots (same-rung alternate rotation disabled):
//   Pair 2 (group 2): push2 (dip | pike->HSPU) + hinge (hip-bridge | rdl-hinge->Nordic)
//   Pair 4 (group 4): core (anti-extension/plank | hanging-legraise or floor-legraise) + core2 (side-plank->Copenhagen | Pallof or bird-dog)
//   Pair 5 (group 5): extra (extension/back extension | calf)
//
// A/B per rotating slot is decided independently from the last completed workout that trained either option
// (self-healing if a workout was skipped or swapped, 100% deterministic across Preview reopenings).
// Default exercise count for general = 9. Fewer exercises drop: extra (8), core2 (7), push2 (6), hinge (5), core (4), then fixed slots.
package app.calisthenics.domain.planner

import app.calisthenics.domain.equipment.isAvailable
import app.calisthenics.domain.model.*
import app.calisthenics.domain.progression.ProgressSnapshot
import app.calisthenics.domain.routine.StarterRoutine

/** Default exercise count for the general-strength goal (4 fixed + 5 rotating A/B). */
const val DEFAULT_GENERAL_EXERCISES = 9

/** Rotating slot ids in workout order (Pairs 2, 4, 5). */
val GENERAL_ROTATING_SLOT_IDS: List<String> = listOf("push2", "hinge", "core", "core2", "extra")

/** Drop priority when the user lowers exercises per round below 9 (first dropped -> last dropped). */
val GENERAL_DROP_ORDER: List<String> = listOf("extra", "core2", "push2", "hinge", "core", "push", "row", "squat", "pull")

private val STARTER_SLOT_DEFAULTS: Map<String, String> =
    StarterRoutine.routine.slots.associate { it.id to it.preferredVariationId }

/** True when [s] uses the automatic 9-exercise general-strength A/B rotation (not a saved routine, fixed program, stretch session, synthetic single-slot routine, or body-part/skill goal). */
fun isGeneralRotation(catalog: Catalog, baseRoutine: Routine, s: TrainSettings): Boolean =
    s.routineId == null &&
        s.fixedProgramId == null &&
        s.goalId == "general" &&
        baseRoutine.id == StarterRoutine.routine.id &&
        baseRoutine.stretchSession.isEmpty() &&
        catalog.progressionRoutes.isNotEmpty() &&
        s.effectiveFocus() == setOf(StrengthFocus.FULL_BODY) &&
        baseRoutine.slots.map { it.id }.containsAll(listOf("push", "squat", "pull", "core"))

private data class RotatingOption(
    val routeId: String?,
    val preferredVariationId: String,
    val intent: Pattern,
    val area: Area,
    val trackedRoutes: List<String>,
    val trackedVariations: List<String> = emptyList(),
)

/** Summary of the rotating A/B exercises in a general-strength plan, for the Preview top line ("Session A/B: ..."). */
data class GeneralSessionSummary(val label: Char, val rotatingSlotIds: List<String>, val variationIds: List<String>)

private fun routeMembers(catalog: Catalog, routeId: String): Set<String> {
    val route = catalog.routeById(routeId) ?: return emptySet()
    return (route.mainPath + route.members.map { it.variationId }).toSet()
}

private fun optionMembers(catalog: Catalog, opt: RotatingOption): Set<String> =
    opt.trackedRoutes.flatMap { routeMembers(catalog, it) }.toSet() + opt.trackedVariations + opt.preferredVariationId

private fun usableVariation(catalog: Catalog, id: String, profile: EquipmentProfile, excluded: Set<String>): Boolean {
    val v = catalog.variation(id) ?: return false
    return v.id !in excluded && !v.routineOnly && !v.demonstrationHold &&
        (v.kind == Kind.REPS || v.kind == Kind.HOLD) &&
        catalog.policyFor(v) != null && isAvailable(v, profile)
}

private fun usableInRoute(catalog: Catalog, routeId: String, profile: EquipmentProfile, excluded: Set<String>): String? {
    val route = catalog.routeById(routeId) ?: return null
    val all = route.mainPath + route.members.filter { it.role == ProgressionRole.ALTERNATE }.map { it.variationId }
    return all.firstOrNull { usableVariation(catalog, it, profile, excluded) }
}

private fun optionUsable(catalog: Catalog, opt: RotatingOption, profile: EquipmentProfile, excluded: Set<String>): Boolean =
    if (opt.routeId != null) usableInRoute(catalog, opt.routeId, profile, excluded) != null
    else usableVariation(catalog, opt.preferredVariationId, profile, excluded)

private fun lastOrd(catalog: Catalog, progress: ProgressSnapshot, opt: RotatingOption): Int =
    optionMembers(catalog, opt).mapNotNull { progress.lastSessionOrdByVariation[it] }.maxOrNull() ?: 0

private fun pickAB(
    catalog: Catalog,
    progress: ProgressSnapshot,
    profile: EquipmentProfile,
    excluded: Set<String>,
    optA: RotatingOption,
    optB: RotatingOption,
    preferBWhenUntrained: Boolean = false,
): RotatingOption {
    val okA = optionUsable(catalog, optA, profile, excluded)
    val okB = optionUsable(catalog, optB, profile, excluded)
    if (!okA && okB) return optB
    if (okA && !okB) return optA
    val ordA = lastOrd(catalog, progress, optA)
    val ordB = lastOrd(catalog, progress, optB)
    if (ordA == 0 && ordB == 0 && preferBWhenUntrained) return optB
    return if (ordA <= ordB) optA else optB
}

private fun hasAdvancedCoreLevel(catalog: Catalog, progress: ProgressSnapshot): Boolean {
    val plank = progress.variations["plank"]
    if (plank != null && (plank.tier >= 4 || plank.achievedTiers.any { it >= 4 })) return true
    val antiExt = catalog.routeById("anti-extension")
    if (antiExt != null) {
        val plankIdx = antiExt.mainPath.indexOf("plank")
        if (plankIdx >= 0) {
            val later = antiExt.mainPath.drop(plankIdx + 1).toSet() +
                antiExt.members.filter { m -> m.atVariationId != null && antiExt.mainPath.indexOf(m.atVariationId!!) > plankIdx }.map { it.variationId }
            if (later.any { it in progress.variations }) return true
        }
    }
    val sidePlank = catalog.routeById("side-plank")
    if (sidePlank != null) {
        val spIdx = sidePlank.mainPath.indexOf("side-plank")
        if (spIdx >= 0) {
            val later = sidePlank.mainPath.drop(spIdx + 1).toSet() +
                sidePlank.members.filter { m -> m.atVariationId != null && sidePlank.mainPath.indexOf(m.atVariationId!!) > spIdx }.map { it.variationId }
            if (later.any { it in progress.variations }) return true
        }
    }
    return false
}

private fun customPref(baseRoutine: Routine, slotId: String): String? {
    val pref = baseRoutine.slots.firstOrNull { it.id == slotId }?.preferredVariationId ?: return null
    return pref.takeIf { it != STARTER_SLOT_DEFAULTS[slotId] }
}

/** Build the 9-slot general-strength A/B routine for the current progress and equipment profile. */
fun buildGeneralRoutine(
    catalog: Catalog,
    baseRoutine: Routine,
    progress: ProgressSnapshot,
    profile: EquipmentProfile,
    excluded: Set<String> = emptySet(),
): Routine {
    val customPull = customPref(baseRoutine, "pull")
    val customPullRoute = customPull?.let { catalog.mainRouteFor(it)?.id }
    val customRow = customPref(baseRoutine, "row")
    val customPush = customPref(baseRoutine, "push")
    val customSquat = customPref(baseRoutine, "squat")
    val customCore = customPref(baseRoutine, "core")
    val customCore2 = customPref(baseRoutine, "core2")
    val customHinge = customPref(baseRoutine, "hinge")
    val customPush2 = customPref(baseRoutine, "push2")
    val customShoulders = baseRoutine.slots.firstOrNull { it.id == "shoulders" }?.preferredVariationId
    val customExtra = customPref(baseRoutine, "extra")

    // Fixed 1 (Pair 1): pull-up/chin-up when a pull-up bar (or pullup route step) is usable; else a row variant.
    // Preserves onboarding / "Keep for next time" overrides on pull when usable.
    val hasPullup = usableInRoute(catalog, "pullup", profile, excluded) != null
    val pullSlot = when {
        customPull != null && customPullRoute == "pullup" && usableVariation(catalog, customPull, profile, excluded) ->
            RoutineSlot("pull", Pattern.PULL_VERTICAL, Area.UPPER_BODY, customPull, group = 1, progressionRouteId = "pullup", rotateAlternates = true)
        customPull != null && customPullRoute != "row" && customPullRoute != "pullup" && usableVariation(catalog, customPull, profile, excluded) -> {
            val v = catalog.variation(customPull)
            val intent = v?.patterns?.firstOrNull() ?: Pattern.PULL_HORIZONTAL
            RoutineSlot("pull", intent, Area.UPPER_BODY, customPull, group = 1, progressionRouteId = customPullRoute?.takeIf { it != "library" }, rotateAlternates = true)
        }
        hasPullup -> {
            val start = listOf("dead-hang", "scapular-pull", "pullup-band-assisted", "pullup-negative", "pullup-full")
                .firstOrNull { usableVariation(catalog, it, profile, excluded) }
                ?: usableInRoute(catalog, "pullup", profile, excluded)!!
            RoutineSlot("pull", Pattern.PULL_VERTICAL, Area.UPPER_BODY, start, group = 1, progressionRouteId = "pullup", rotateAlternates = true)
        }
        else -> {
            // No pull-up bar: if an independent loaded row (kettlebell/dumbbell) is usable, pair it with the row route slot;
            // otherwise use the row route (towel-door-row / row-band / inverted-row) directly so push2 (pike-pushup) is never displaced.
            val loadedRow = listOf("kettlebell-one-arm-row", "dumbbell-row")
                .firstOrNull { usableVariation(catalog, it, profile, excluded) }
            if (loadedRow != null && customPullRoute != "row") {
                RoutineSlot("pull", Pattern.PULL_HORIZONTAL, Area.UPPER_BODY, loadedRow, group = 1, progressionRouteId = null, rotateAlternates = true)
            } else {
                val rowFallback = customPull?.takeIf { customPullRoute == "row" && usableVariation(catalog, it, profile, excluded) }
                    ?: listOf("row-band", "towel-door-row", "inverted-row-bent-knees", "inverted-row")
                        .firstOrNull { usableVariation(catalog, it, profile, excluded) }
                    ?: usableInRoute(catalog, "row", profile, excluded)
                    ?: "towel-door-row"
                RoutineSlot("pull", Pattern.PULL_HORIZONTAL, Area.UPPER_BODY, rowFallback, group = 1, progressionRouteId = "row", rotateAlternates = true)
            }
        }
    }

    // Fixed 4 (Pair 1): squat / lunge chain
    val squatPref = customSquat ?: "squat-air"
    val squatRoute = customSquat?.let { catalog.mainRouteFor(it)?.id?.takeIf { r -> r != "library" } } ?: "squat"
    val squatSlot = RoutineSlot("squat", Pattern.SQUAT, Area.LOWER_BODY, squatPref, group = 1, progressionRouteId = squatRoute, rotateAlternates = true)

    // Rotating 1 (Pair 2): Push 2 -> dip (A) | pike->HSPU (B)
    val push2A = RotatingOption("dip", "dip-support-hold", Pattern.PUSH_VERTICAL, Area.UPPER_BODY, listOf("dip"))
    val push2BPref = customShoulders?.takeIf { catalog.mainRouteFor(it)?.id == "hspu" } ?: "pike-pushup"
    val push2B = RotatingOption("hspu", push2BPref, Pattern.PUSH_VERTICAL, Area.UPPER_BODY, listOf("hspu"))
    val push2Slot = if (customPush2 != null) {
        val v = catalog.variation(customPush2)
        val r = catalog.mainRouteFor(customPush2)?.id?.takeIf { it != "library" }
        RoutineSlot("push2", v?.patterns?.firstOrNull() ?: Pattern.PUSH_VERTICAL, Area.UPPER_BODY, customPush2, optional = true, group = 2, progressionRouteId = r, rotateAlternates = false)
    } else {
        val push2 = pickAB(catalog, progress, profile, excluded, push2A, push2B, preferBWhenUntrained = customShoulders != null)
        RoutineSlot("push2", push2.intent, push2.area, push2.preferredVariationId, optional = true, group = 2, progressionRouteId = push2.routeId, rotateAlternates = false)
    }

    // Rotating 2 (Pair 2): Hips -> single-leg glute bridge chain (A) | single-leg RDL -> Nordic (B)
    val customHingeRoute = customHinge?.let { catalog.mainRouteFor(it)?.id }
    val hingeSlot = if (customHinge != null && customHingeRoute != "hip-bridge" && customHingeRoute != "rdl-hinge") {
        val v = catalog.variation(customHinge)
        RoutineSlot("hinge", v?.patterns?.firstOrNull() ?: Pattern.HINGE, Area.LOWER_BODY, customHinge, optional = true, group = 2, progressionRouteId = customHingeRoute?.takeIf { it != "library" }, rotateAlternates = false)
    } else {
        val hipsA = RotatingOption("hip-bridge", customHinge?.takeIf { customHingeRoute == "hip-bridge" } ?: "glute-bridge", Pattern.HINGE, Area.LOWER_BODY, listOf("hip-bridge"))
        val hipsB = RotatingOption("rdl-hinge", customHinge?.takeIf { customHingeRoute == "rdl-hinge" } ?: "rdl-bodyweight", Pattern.HINGE, Area.LOWER_BODY, listOf("rdl-hinge"))
        val hips = pickAB(catalog, progress, profile, excluded, hipsA, hipsB, preferBWhenUntrained = customHingeRoute == "rdl-hinge")
        RoutineSlot("hinge", hips.intent, hips.area, hips.preferredVariationId, optional = true, group = 2, progressionRouteId = hips.routeId, rotateAlternates = false)
    }

    // Fixed 3 (Pair 3): Row (omitted only when pull already took the row route because no bar or loaded row is available)
    val rowSlot: RoutineSlot? = if (pullSlot.progressionRouteId == "row") null else {
        val rowPref = customRow
            ?: customPull?.takeIf { customPullRoute == "row" && usableVariation(catalog, it, profile, excluded) }
            ?: listOf("row-band", "towel-door-row", "inverted-row-bent-knees", "inverted-row")
                .firstOrNull { usableVariation(catalog, it, profile, excluded) }
            ?: usableInRoute(catalog, "row", profile, excluded)
            ?: "towel-door-row"
        val rowRoute = catalog.mainRouteFor(rowPref)?.id?.takeIf { it != "library" } ?: "row"
        RoutineSlot("row", Pattern.PULL_HORIZONTAL, Area.UPPER_BODY, rowPref, group = 3, progressionRouteId = rowRoute, rotateAlternates = true)
    }

    // Fixed 2 (Pair 3): Push-up chain
    val pushPref = customPush ?: "pushup-incline"
    val pushRoute = customPush?.let { catalog.mainRouteFor(it)?.id?.takeIf { r -> r != "library" } } ?: "pushup"
    val pushSlot = RoutineSlot("push", Pattern.PUSH_HORIZONTAL, Area.UPPER_BODY, pushPref, group = 3, progressionRouteId = pushRoute, rotateAlternates = true)

    // Rotating 3 (Pair 4): Core 1 -> front plank chain (A, incl. hollow fallback) | hanging knee/leg raise, fallback floor leg raise without bar (B)
    val customCoreRoute = customCore?.let { catalog.mainRouteFor(it)?.id }
    val core1A = RotatingOption("anti-extension", customCore?.takeIf { customCoreRoute == "anti-extension" } ?: "plank", Pattern.CORE_ANTI_EXTENSION, Area.CORE, listOf("anti-extension", "hollow", "lsit"))
    // 9.8 (owner): without a pull-up bar the floor line fills this slot, also when dip bars would allow supported knee raises (they lead nowhere without a bar).
    val hangingStart = catalog.routeById("hanging-legraise")?.mainPath?.firstOrNull { usableVariation(catalog, it, profile, excluded) }
    val core1B = if (hangingStart != null) {
        RotatingOption("hanging-legraise", hangingStart, Pattern.CORE_ANTI_EXTENSION, Area.CORE, listOf("hanging-legraise", "floor-legraise"))
    } else {
        // Someone with a strong plank or hanging knee raises starts at straight leg raises, not at knee tucks.
        val floorStart = if (hasAdvancedCoreLevel(catalog, progress) || "hanging-knee-raise" in progress.variations) "leg-raise-lying" else "lying-knee-tuck"
        RotatingOption("floor-legraise", floorStart, Pattern.CORE_ANTI_EXTENSION, Area.CORE, listOf("hanging-legraise", "floor-legraise"))
    }
    val core1Slot = if (customCore != null && customCoreRoute != "anti-extension" && customCoreRoute != "hanging-legraise" && customCoreRoute != "floor-legraise" &&
        lastOrd(catalog, progress, core1B) == 0
    ) {
        val v = catalog.variation(customCore)
        RoutineSlot("core", v?.patterns?.firstOrNull() ?: Pattern.CORE_ANTI_EXTENSION, Area.CORE, customCore, optional = true, group = 4, progressionRouteId = customCoreRoute?.takeIf { it != "library" }, rotateAlternates = false)
    } else {
        val core1 = pickAB(catalog, progress, profile, excluded, core1A, core1B)
        RoutineSlot("core", core1.intent, core1.area, core1.preferredVariationId, optional = true, group = 4, progressionRouteId = core1.routeId, rotateAlternates = false)
    }

    // Rotating 4 (Pair 4): Core 2 -> side plank -> Copenhagen (A) | Pallof press/hold, fallback Plank Shoulder Taps / Arm-Leg Reach when core is advanced, else bird dog (B)
    val core2BTracked = listOf("pallof-press", "pallof-hold", "plank-shoulder-tap", "plank-arm-leg-reach", "bird-dog")
    val customCore2Route = customCore2?.let { catalog.mainRouteFor(it)?.id }
    val core2A = RotatingOption("side-plank", customCore2?.takeIf { customCore2Route == "side-plank" } ?: "side-plank-knee", Pattern.CORE_ANTI_LATERAL, Area.CORE, listOf("side-plank"))
    val pallofId = listOf("pallof-press", "pallof-hold").firstOrNull { usableVariation(catalog, it, profile, excluded) }
    val core2B = if (pallofId != null) {
        RotatingOption(null, pallofId, Pattern.CORE_ANTI_ROTATION, Area.CORE, emptyList(), core2BTracked)
    } else {
        val tapReach = listOf("plank-shoulder-tap", "plank-arm-leg-reach")
            .filter { usableVariation(catalog, it, profile, excluded) }
        val fallbackId = if (hasAdvancedCoreLevel(catalog, progress) && tapReach.isNotEmpty()) {
            tapReach.minByOrNull { progress.lastSessionOrdByVariation[it] ?: 0 }!!
        } else {
            "bird-dog"
        }
        val intent = if (fallbackId == "plank-shoulder-tap") Pattern.CORE_ANTI_EXTENSION else Pattern.CORE_ANTI_ROTATION
        RotatingOption(null, fallbackId, intent, Area.CORE, emptyList(), core2BTracked)
    }
    val core2Slot = if (customCore2 != null && customCore2Route != "side-plank" && customCore2 !in core2BTracked) {
        val v = catalog.variation(customCore2)
        RoutineSlot("core2", v?.patterns?.firstOrNull() ?: Pattern.CORE_ANTI_LATERAL, Area.CORE, customCore2, optional = true, group = 4, progressionRouteId = customCore2Route?.takeIf { it != "library" }, rotateAlternates = false)
    } else {
        val core2 = pickAB(catalog, progress, profile, excluded, core2A, core2B)
        RoutineSlot("core2", core2.intent, core2.area, core2.preferredVariationId, optional = true, group = 4, progressionRouteId = core2.routeId, rotateAlternates = false)
    }

    // Rotating 5 (Pair 5): Extra -> back extension (A) | calves (B)
    val extraA = RotatingOption("extension", "superman-hold", Pattern.HINGE, Area.LOWER_BODY, listOf("extension"))
    val extraB = RotatingOption("calf", "calf-raise", Pattern.CALF_RAISE, Area.LOWER_BODY, listOf("calf"))
    val extraSlot = if (customExtra != null) {
        val v = catalog.variation(customExtra)
        val r = catalog.mainRouteFor(customExtra)?.id?.takeIf { it != "library" }
        RoutineSlot("extra", v?.patterns?.firstOrNull() ?: Pattern.HINGE, Area.LOWER_BODY, customExtra, optional = true, group = 5, progressionRouteId = r, rotateAlternates = false)
    } else {
        val extra = pickAB(catalog, progress, profile, excluded, extraA, extraB)
        RoutineSlot("extra", extra.intent, extra.area, extra.preferredVariationId, optional = true, group = 5, progressionRouteId = extra.routeId, rotateAlternates = false)
    }

    return baseRoutine.copy(
        goalId = "general",
        defaultFocus = setOf(StrengthFocus.FULL_BODY),
        slots = listOfNotNull(pullSlot, squatSlot, push2Slot, hingeSlot, rowSlot, pushSlot, core1Slot, core2Slot, extraSlot),
    )
}

/**
 * Inspects a built plan and returns its Session A / B label and rotating variation ids for the Preview top line,
 * or null if the plan is not a general-strength A/B plan.
 */
fun generalSessionSummary(plan: WorkoutPlan, catalog: Catalog): GeneralSessionSummary? {
    if (plan.goalId != "general") return null
    val firstRound = plan.blocks.filter { it.type == BlockType.WORK }.mapNotNull { it.roundIndex }.minOrNull() ?: 1
    val work = plan.blocks.filter { it.type == BlockType.WORK && (it.roundIndex == firstRound || it.roundIndex == null) }
        .distinctBy { it.slotId }
    val rotating = work.filter { it.slotId in GENERAL_ROTATING_SLOT_IDS }
    if (rotating.isEmpty()) return null

    val routesA = setOf("dip", "hip-bridge", "anti-extension", "hollow", "lsit", "side-plank", "extension")
    val routesB = setOf("hspu", "rdl-hinge", "hanging-legraise", "floor-legraise", "calf")
    val varsB = setOf("pallof-press", "pallof-hold", "plank-shoulder-tap", "plank-arm-leg-reach", "bird-dog")

    var countA = 0
    var countB = 0
    for (b in rotating) {
        val vid = b.variationId ?: continue
        val rid = b.progressionRouteId ?: catalog.mainRouteFor(vid)?.id
        when {
            vid in varsB || rid in routesB -> countB++
            rid in routesA -> countA++
        }
    }
    val label = if (countB > countA) 'B' else 'A'
    return GeneralSessionSummary(
        label = label,
        rotatingSlotIds = rotating.mapNotNull { it.slotId },
        variationIds = rotating.mapNotNull { it.variationId },
    )
}
