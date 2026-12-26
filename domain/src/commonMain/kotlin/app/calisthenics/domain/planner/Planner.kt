// T10 + T11 — deterministic duration-budget planner with stretch allocation.
// Spec: docs/archive/02-coding-specification.md §4 (algorithm order 1–10), ADR 0002 §B.
// Pure and deterministic: same input -> same plan and explanations. No clock, no randomness.
package app.calisthenics.domain.planner

import app.calisthenics.domain.equipment.isAvailable
import app.calisthenics.domain.equipment.missingFor
import app.calisthenics.domain.equipment.missingForPlain
import app.calisthenics.domain.load.formatKg
import app.calisthenics.domain.load.isLoaded
import app.calisthenics.domain.load.loadEquipmentId
import app.calisthenics.domain.load.loadGramsFor
import app.calisthenics.domain.model.*
import app.calisthenics.domain.progression.ProgressSnapshot
import app.calisthenics.domain.progression.ProgressionEngine
import app.calisthenics.domain.progression.prescribedTarget
import app.calisthenics.domain.routine.SessionDraft
import app.calisthenics.domain.routine.normalizeStretchAreas
import app.calisthenics.domain.routine.slotsForFocus

// ---- G0 defaults (ADR 0002 §B). Tunables are marked; only B1–B4 are owner-approved. ----
const val MIN_DURATION_SECONDS = 10 * 60
const val MAX_DURATION_SECONDS = 90 * 60
const val UNDERFILL_TOLERANCE_SECONDS = 60
const val TRANSITION_SECONDS = 5
/** NOT in the ADR: cap so a 90-minute request does not produce a 12-round circuit. Needs owner review at G2. */
const val MAX_ROUNDS = 6
/** Owner decision 2026-10-05: no minimum rounds; an explicit rounds setting may go up to this. */
const val MAX_EXPLICIT_ROUNDS = 10
const val TIMED_WORK_SECONDS = 60
/** Rest block length; the 5 s transition that follows is inside the 60 s a user experiences. */
const val TIMED_REST_SECONDS = 55
/** NOT in the ADR: shortest stretch segment worth announcing. Needs owner review at G2. */
const val MIN_STRETCH_SEGMENT_SECONDS = 10
/** R8.1-T07 (F8): one stretch between sets may appear this many times in one workout. */
const val MAX_STRETCH_USES = 2
/** R7-T13 (D10): the stretching cool-down aims at 5 minutes and stays within 8. */
const val COOLDOWN_TARGET_SECONDS = 5 * 60
const val COOLDOWN_MAX_SECONDS = 8 * 60

data class PlanInput(
    val planId: String,
    val createdAtEpochMs: Long,
    val nowDay: Int,
    val catalog: Catalog,
    val routine: Routine,
    val draft: SessionDraft,
    /** Profile AFTER any session-only availability overlay. */
    val profile: EquipmentProfile,
    val excludedVariationIds: Set<String> = emptySet(),
    val progress: ProgressSnapshot = ProgressSnapshot(emptyMap(), emptyMap(), emptyMap(), emptyList()),
)

data class ConstraintFailure(val code: String, val message: String)
data class PlanOption(val id: String, val description: String)

sealed interface PlanResult {
    data class Ready(val plan: WorkoutPlan) : PlanResult
    data class Infeasible(val reasons: List<ConstraintFailure>, val alternatives: List<PlanOption>) : PlanResult
}

/** Floor back work for a pull slot with no pull equipment, best first (owner decision: towel row, prone raises, then back extensions). */
private val FLOOR_BACK_WORK = listOf("towel-door-row", "prone-y-raise", "prone-t-raise", "prone-w-raise", "prone-i-raise", "prone-l-raise", "superman-hold", "swimmer", "back-extension-floor")

/**
 * [swap]: today's exercise stands in for [PlanSwap.replacedId] (one entry of the "Swapped in today" line). [moveOn]: the person finished every level of
 * this name, so this exercise is new today. [reentry]: the level went down after a break, as (today, was). They are turned into notes once the final
 * plan is known (an exercise left out to fit the time says nothing).
 */
private data class Chosen(val slot: RoutineSlot, val variation: ExerciseVariation, val tier: Tier, val loadGrams: Int? = null, val inferredStartTier: Int? = null,
    val swap: PlanSwap? = null, val moveOn: String? = null, val reentry: Pair<Int, Int>? = null, val reentryFromTier: Int? = null)

fun generate(input: PlanInput): PlanResult = Planner(input).run()

private class Planner(input: PlanInput) {
    val input: PlanInput = input.copy(draft = input.draft.let { d ->
        val mode = effectiveBetweenSetMode(d.betweenSetMode, d.flow, d.stretchOn)
        d.copy(stretchOn = mode == BetweenSetMode.STRETCH, flow = mode == BetweenSetMode.FLOW)
    })
    val cat = this.input.catalog
    private val engine = ProgressionEngine(cat)
    val draft = this.input.draft
    /** Legacy free-text lists: the discomfort-hold branch still writes to [warn]; they become PAIN / INFO notes at the end. Everything else uses [note]. */
    val explain = mutableListOf<String>()
    val warn = mutableListOf<String>()
    /** Plain-language notes for the person (see [PlanNote]); the importance comes from the kind. */
    val notes = mutableListOf<PlanNote>()
    var needsAcceptance = false

    private fun note(kind: NoteKind, text: String) { if (notes.none { it.text == text }) notes += PlanNote(text, kind) }
    private fun allNotes(): List<PlanNote> = (notes + warn.map { PlanNote(it, NoteKind.PAIN) } + explain.map { PlanNote(it, NoteKind.INFO) })
        .distinctBy { it.text }.sortedBy { it.priority }

    private fun fail(code: String, msg: String, alts: List<PlanOption> = emptyList()) =
        PlanResult.Infeasible(listOf(ConstraintFailure(code, msg)), alts)

    fun run(): PlanResult {
        // 1. validate
        if (draft.durationSeconds !in MIN_DURATION_SECONDS..MAX_DURATION_SECONDS || draft.durationSeconds % 60 != 0) {
            return fail("duration-range", "Duration must be 10–90 minutes in whole minutes.",
                listOf(PlanOption("set-duration", "Choose a duration between 10 and 90 minutes.")))
        }
        if (input.routine.stretchSession.isNotEmpty()) return stretchSession()
        // 2. focus -> slots (order preserved)
        val slots = slotsForFocus(input.routine, draft.focus)
        if (slots.isEmpty()) return fail("no-slots", "The routine has no exercises for the chosen focus.",
            listOf(PlanOption("change-focus", "Choose Full body or another strength focus.")))

        // 3–5. choose variations
        val chosen = mutableListOf<Chosen>()
        for (slot in slots) {
            val chosenIds = chosen.filterNot { it.slot.id.startsWith("add-") }.map { it.variation.id }.toSet()
            chooseFor(slot, chosenIds)?.let { candidate ->
                val automaticSlot = slot.id.startsWith("ext-") || app.calisthenics.domain.goals.Goals.isSkillSlot(slot.id)
                val explicitPick = draft.swaps.containsKey(slot.id) || slot.id.startsWith("add-")
                if (automaticSlot && !explicitPick && !routeEligibleForAutomatic(candidate.variation, slot.id, draft)) return@let
                // R8.1-T02 (F2) / 9.7 P2-03: a generated workout never holds the same variation twice or two exercises of the same logical route.
                // Only an exercise the person picked or added by hand in the Preview may repeat.
                val core2NoBandFallback = slot.id == "core2" && slot.progressionRouteId == null &&
                    candidate.variation.id in setOf("plank-shoulder-tap", "plank-arm-leg-reach")
                val sameVar = if (cat.progressionRoutes.isNotEmpty()) chosen.firstOrNull { !it.slot.id.startsWith("add-") && it.variation.id == candidate.variation.id } else null
                val repeats = sameVar ?: if (core2NoBandFallback) null else chosen.firstOrNull {
                    !it.slot.id.startsWith("add-") && ((automaticSlot && sameProgressionForSlots(it, candidate)) ||
                        cat.sharesLogicalRoute(it.variation.id, candidate.variation.id))
                }
                if (!explicitPick && repeats != null) {
                    note(NoteKind.INFO, "${candidate.variation.name} is left out: ${repeats.variation.name} already works the same movement.")
                } else chosen += candidate
            }
        }
        if (chosen.isEmpty()) return fail("nothing-available",
            "No exercise in this routine can be done with the current equipment, exclusions and holds.",
            listOf(PlanOption("change-profile", "Switch equipment profile."), PlanOption("clear-exclusions", "Review excluded exercises.")))

        // 6–7. templates
        val warmIds = Ramp.order(cat, input.profile, input.progress, input.routine.warmup.ifEmpty { cat.warmupTemplate }, chosen.flatMap { it.variation.patterns }).filter { it !in draft.warmupRemoved }   // L12: RAMP order, gated items
        // R8.2-T02 (G2): matched prehab items join the template's warm-up; the whole warm-up stays within the template's own time (an authored routine warm-up is left as written)
        val matchedIds = if (draft.warmupOn && input.routine.warmup.isEmpty())
            Ramp.matched(cat, input.profile, input.progress, chosen.map { it.variation }, warmIds).filter { it !in draft.warmupRemoved } else emptyList()
        val baseWarm = if (draft.warmupOn) template(warmIds, BlockType.WARMUP, "warmup") else emptyList()
        val warm = if (matchedIds.isEmpty()) baseWarm else run {
            val budget = baseWarm.sumOf { it.durationSeconds }
            val matchedBlocks = template(matchedIds, BlockType.WARMUP, "warmup-m").map { it.copy(note = "Warm-up · matched to today's exercises: slow, controlled reps") }
            val keep = mutableListOf<TimelineBlock>(); var used = 0
            for (b in matchedBlocks) { if (used + b.durationSeconds > budget) break; keep += b; used += b.durationSeconds }
            val ids = keep.mapNotNull { it.variationId }.toSet()
            // the template items follow in their own RAMP order while the time allows (a unilateral item has both sides in its blocks)
            val rest = mutableListOf<TimelineBlock>()
            for (group in baseWarm.groupBy { it.variationId }.values) { val sec = group.sumOf { it.durationSeconds }; if (used + sec > budget) continue; rest += group; used += sec }
            val orderedRest = baseWarm.filter { it in rest }
            keep + orderedRest
        }
        val cool = if (!draft.cooldownOn) emptyList() else when (draft.cooldownMode) {
            null -> template(cat.cooldownTemplate, BlockType.COOLDOWN, "cooldown")
            CooldownMode.TIMED -> listOf(TimelineBlock("cooldown-relax", BlockType.COOLDOWN, draft.cooldownMinutes.coerceIn(1, 30) * 60, note = "Relax and breathe: in for 4, out for 6. Let the body settle."))
            CooldownMode.STRETCHING -> cooldownStretches(chosen)
        }
        if (draft.warmupOn && warmIds.isEmpty() && draft.warmupRemoved.isEmpty()) return fail("no-warmup-template", "Warm-up is on but no reviewed warm-up template exists.",
            listOf(PlanOption("warmup-off", "Turn warm-up off.")))
        if (draft.cooldownOn && draft.cooldownMode == null && cat.cooldownTemplate.isEmpty()) return fail("no-cooldown-template", "Cooldown is on but no reviewed cooldown template exists.",
            listOf(PlanOption("cooldown-off", "Turn cooldown off.")))
        val fixed = warm + cool
        val fixedSeconds = fixed.sumOf { it.durationSeconds }

        // stretch feasibility (never silent passive rest)
        if (draft.stretchOn) {
            for (c in chosen) {
                if (stretchesFor(c.variation).isEmpty()) {
                    return fail("no-stretch-pairing",
                        "No stretch fits ${c.variation.name} for the chosen stretch areas.",
                        listOf(PlanOption("change-stretch-focus", "Choose different stretch areas (or Full body)."),
                            PlanOption("swap-exercise", "Swap ${c.variation.name} for another exercise."),
                            PlanOption("stretch-off", "Turn stretching off (ordinary recovery stays).")))
                }
            }
        }

        // 8–9. fit: keep all slots if a round count lands within tolerance; else drop optional slots from the end.
        val fixedRounds = draft.rounds?.coerceIn(1, MAX_EXPLICIT_ROUNDS)
        val budget = if (fixedRounds != null)
            withTransitions(warm + rounds(chosen, fixedRounds) + cool).sumOf { it.durationSeconds }
        else draft.durationSeconds
        val optionalIdx = chosen.indices.filter { chosen[it].slot.optional }
        data class Cand(val slots: List<Chosen>, val rounds: Int, val blocks: List<TimelineBlock>, val total: Int)
        val cands = mutableListOf<Cand>()
        for (k in 0..(if (fixedRounds != null) 0 else optionalIdx.size)) {
            val dropped = optionalIdx.takeLast(k).toSet()
            val sl = chosen.filterIndexed { i, _ -> i !in dropped }
            var best: Cand? = null
            for (r in (if (fixedRounds != null) fixedRounds..fixedRounds else 1..MAX_ROUNDS)) {
                val b = withTransitions(warm + rounds(sl, r) + cool)
                val t = b.sumOf { it.durationSeconds }
                if (t <= budget) best = Cand(sl, r, b, t) else break
            }
            best?.let { cands += it }
        }
        if (cands.isEmpty()) {
            val mandatory = chosen.filter { !it.slot.optional }.ifEmpty { chosen }
            val minTotal = withTransitions(warm + rounds(mandatory, 1) + cool).sumOf { it.durationSeconds }
            return fail("budget-too-small",
                "Even one round takes ${fmt(minTotal)}, longer than the ${fmt(budget)} you asked for.",
                listOf(PlanOption("increase-duration", "Increase the duration to at least ${(minTotal + 59) / 60} minutes."),
                    PlanOption("narrow-focus", "Choose a narrower strength focus."),
                    PlanOption("warmup-cooldown-off", "Turn warm-up/cooldown off.")))
        }
        val pick = cands.firstOrNull { it.total >= budget - UNDERFILL_TOLERANCE_SECONDS } ?: cands.maxWith(compareBy({ it.total }, { it.slots.size }))
        val dropped = chosen.filter { c -> pick.slots.none { it.slot.id == c.slot.id } }
        if (dropped.isNotEmpty()) note(NoteKind.INFO, "Left out to fit the time: ${dropped.joinToString { it.variation.name }}.")
        val under = budget - pick.total
        if (under > UNDERFILL_TOLERANCE_SECONDS) {
            needsAcceptance = true
            note(NoteKind.LENGTH, "This workout takes ${fmt(pick.total)}, ${fmt(under)} less than the ${fmt(budget)} you asked for. Start anyway, or change the length.")
        }
        coverageWarning(pick.slots)
        val swaps = summaryNotes(pick.slots)

        // 10. invariants (defensive; failing here is a bug, not a user problem)
        val mode = effectiveBetweenSetMode(draft.betweenSetMode, draft.flow, draft.stretchOn)
        val blocks = pick.blocks
        check(blocks.sumOf { it.durationSeconds } <= budget) { "plan exceeds budget" }
        // R8.1-T07 (F8): with stretching on, plain rest appears only where every compatible stretch had already been used twice (no note: nothing for the person to do)
        check(blocks.all { it.type != BlockType.TRANSITION || it.durationSeconds in 1..30 })

        val usesDraft = blocks.mapNotNull { it.variationId }.distinct().any { cat.variation(it)?.reviewState == ReviewState.DRAFT }
        return PlanResult.Ready(WorkoutPlan(
            progressionEvidenceVersion = 1,
            progressionPolicies = blocks.mapNotNull { it.variationId }.distinct().mapNotNull { id -> cat.policyForVariation(id)?.let { id to it } }.toMap(),
            id = input.planId, routineId = input.routine.id, routineRevision = input.routine.revision,
            catalogVersion = cat.catalogVersion, createdAtEpochMs = input.createdAtEpochMs, profileId = input.profile.id,
            requestedDurationSeconds = budget, plannedDurationSeconds = pick.total, focus = draft.focus,
            stretchOn = mode == BetweenSetMode.STRETCH, goalId = draft.goalId, rounds = pick.rounds, timed = draft.timed, format = draft.format, rule = draft.rule, flow = mode == BetweenSetMode.FLOW,
            changesExplained = allNotes().filter { !it.kind.warning }.map { it.text }, warnings = allNotes().filter { it.kind.warning }.map { it.text }, needsAcceptance = needsAcceptance,
            usesDraftContent = usesDraft, blocks = blocks, betweenSetMode = mode, preparationSeconds = draft.preparationSeconds.coerceIn(1, 30), notes = allNotes(), swaps = swaps,
        ))
    }

    /**
     * F4 / F6: the summary lines for the exercises that are really in the plan: "New: Y, now that you finished X.", one re-entry line, and one
     * "Swapped in today" line per [SwapKind], built from the structured [PlanSwap] list. Returns that list (the Preview captions the rows from it).
     */
    private fun summaryNotes(slots: List<Chosen>): List<PlanSwap> {
        for (c in slots) c.moveOn?.let { note(NoteKind.INFO, "New: ${c.variation.name}, now that you finished $it.") }
        val back = slots.mapNotNull { c -> c.reentry?.let { (now, was) -> Triple(c.variation.name, now, was) } }
        val weeks = app.calisthenics.domain.progression.REENTRY_DAYS / 7
        if (back.size == 1) back.single().let { (name, now, was) -> note(NoteKind.RETURN, "Back after $weeks weeks: $name one level easier today ($now, was $was).") }
        else if (back.size > 1) note(NoteKind.RETURN, "Back after $weeks weeks, one level easier today: ${back.joinToString { (name, now, was) -> "$name ($now, was $was)" }}.")
        val swaps = slots.mapNotNull { it.swap }
        for (kind in SwapKind.entries) {
            val of = swaps.filter { it.kind == kind }
            if (of.isNotEmpty()) note(NoteKind.ROTATION, "${kind.lineLabel}: ${of.joinToString { "${cat.variation(it.variationId)?.name} (for ${cat.variation(it.replacedId)?.name})" }}.")
        }
        return swaps
    }

    /**
     * L11b ("Starting To Stretch", r/flexibility): for every stretch (each side of a one-sided one) three rounds of
     * 10 gentle bumps in and out, then a hold of 10, 20 and 30 s, going a little deeper each time. Stretches only, never before strength work.
     */
    private fun stretchSession(): PlanResult {
        val out = mutableListOf<TimelineBlock>()
        for ((i, id) in input.routine.stretchSession.withIndex()) {
            val v = cat.variation(id)?.takeIf { it.kind in setOf(Kind.STRETCH, Kind.MOBILITY) && !it.demonstrationHold && isAvailable(it, input.profile) } ?: continue
            val sides = if (v.unilateral) listOf(Side.LEFT, Side.RIGHT) else listOf(Side.BOTH)
            for (side in sides) for ((k, hold) in listOf(10, 20, 30).withIndex()) {
                val tag = "ss$i-${side.name.first()}-${k + 1}"
                out += TimelineBlock("$tag-bump", BlockType.STRETCH, 10, null, "ss$i", id, side, mediaId = v.mediaId, groupIndex = i + 1,
                    note = "Gently ease in and out of the stretch 10 times: small and never forced. Skip the bumping with an acute injury.")
                out += TimelineBlock("$tag-hold", BlockType.STRETCH, hold, null, "ss$i", id, side, mediaId = v.mediaId, groupIndex = i + 1,
                    note = "Hold for $hold seconds" + if (k > 0) ", a little deeper than before." else ".")
            }
        }
        if (out.isEmpty()) return fail("nothing-available", "None of the stretches in this session can be done with the current equipment.", listOf(PlanOption("change-profile", "Switch equipment profile.")))
        val blocks = withTransitions(out)
        val total = blocks.sumOf { it.durationSeconds }
        return PlanResult.Ready(WorkoutPlan(
            progressionEvidenceVersion = 1,
            progressionPolicies = blocks.mapNotNull { it.variationId }.distinct().mapNotNull { id -> cat.policyForVariation(id)?.let { id to it } }.toMap(),
            id = input.planId, routineId = input.routine.id, routineRevision = input.routine.revision, catalogVersion = cat.catalogVersion,
            createdAtEpochMs = input.createdAtEpochMs, profileId = input.profile.id, requestedDurationSeconds = total, plannedDurationSeconds = total,
            focus = draft.focus, stretchOn = true, goalId = null, rounds = 1, timed = false, format = WorkoutFormat.CIRCUIT, rule = ProgressionRule(),
            changesExplained = listOf("Stretch session: for each stretch, 10 gentle bumps, then holds of 10, 20 and 30 seconds. Not for before a workout."),
            notes = listOf(PlanNote("Stretch session: for each stretch, 10 gentle bumps, then holds of 10, 20 and 30 seconds. Not for before a workout.", NoteKind.INFO)),
            warnings = emptyList(), needsAcceptance = false, usesDraftContent = blocks.mapNotNull { it.variationId }.distinct().any { cat.variation(it)?.reviewState == ReviewState.DRAFT }, blocks = blocks,
        ))
    }

    // ---------- variation choice ----------

    private fun usable(v: ExerciseVariation) =
        v.id !in input.excludedVariationIds && isAvailable(v, input.profile) &&
            (v.kind == Kind.REPS || v.kind == Kind.HOLD)

    private fun sameProgressionForSlots(a: Chosen, b: Chosen): Boolean {
        val ag = cat.routeById(a.slot.progressionRouteId)?.progressionGroup ?: cat.progressionGroupOf(a.variation.id)
        val bg = cat.routeById(b.slot.progressionRouteId)?.progressionGroup ?: cat.progressionGroupOf(b.variation.id)
        return ag == bg
    }

    private fun chooseFor(slot: RoutineSlot, excludeIds: Set<String> = emptySet()): Chosen? {
        val prefId = draft.swaps[slot.id] ?: slot.preferredVariationId
        val prefOrNull = cat.variation(prefId)
        if (prefOrNull == null) { note(NoteKind.MISSING_MOVEMENT, "One exercise could not be found and was skipped."); needsAcceptance = true; return null }
        var pref: ExerciseVariation = prefOrNull
        // Use persisted family activity only when it belongs to this route/progression group.
        // A legacy family may now contain several independent routes (plank, hollow and L-sit).
        var route = cat.routeById(slot.progressionRouteId)?.takeIf { selected -> pref.id in selected.mainPath || selected.members.any { it.variationId == pref.id } }
            ?: cat.mainRouteFor(pref.id, draft.goalId)
        val group = cat.progressionGroupOf(pref.id)
        val savedActive = input.progress.activeInFamily[pref.familyId]
        val active = savedActive?.takeIf { candidate ->
            (route != null && candidate in route.mainPath) || (route == null && cat.progressionGroupOf(candidate) == group)
        } ?: route?.let { selected ->
            val started = selected.mainPath.filter { it in input.progress.variations }
            val latest = started.lastOrNull()
            if (latest == null) null else if (5 in input.progress.variations.getValue(latest).achievedTiers)
                selected.mainPath.getOrNull(selected.mainPath.indexOf(latest) + 1) ?: latest else latest
        }
        // An exercise the user picked (swap) or added is exactly that exercise: no route replacement, no alternative rotation.
        // The same holds for an alternate the person answered at the start (or trains on its own) while the rung's main step has no progress yet.
        val answeredAlternate = if (draft.swaps[slot.id] != null || slot.id.startsWith("add-")) null else answeredAlternateAtRung(pref, route, active)
        val routeFallbackPick = slot.progressionRouteId == null && !slot.rotateAlternates && route != null && pref.id !in route.mainPath
        val explicitPick = draft.swaps[slot.id] != null || slot.id.startsWith("add-") || answeredAlternate != null || routeFallbackPick
        var moveOnFrom: String? = null
        if (active != null && active != pref.id && !explicitPick) {
            // R8.1-T01 (F1): the route position is kept even when its exercise needs equipment that is missing today; the substitution below then stays at or above this rung
            cat.variation(active)?.takeIf { (route?.let { r -> it.id in r.mainPath } ?: (cat.progressionGroupOf(it.id) == group)) && (usable(it) || route != null) }?.let {
                // F6: said only in the first plan after the move-on (the new exercise has no session yet)
                if (usable(it) && 5 in input.progress.variations[pref.id]?.achievedTiers.orEmpty() && input.progress.variations[it.id]?.lastTrainedDay == null) moveOnFrom = pref.name
                pref = it
            }
        }
        val family = pref.familyId
        val hold = input.progress.holdFor(family)
        var holdTier: Int? = null
        if (hold != null) {
            val easier = hold.easierVariationId?.let { cat.variation(it) }
            val inRoute = easier?.let { candidate -> route?.let { r -> candidate.id in r.mainPath || r.members.any { m -> m.variationId == candidate.id && m.role == ProgressionRole.ALTERNATE } } ?: (cat.progressionGroupOf(candidate.id) == cat.progressionGroupOf(pref.id)) } == true
            if (easier != null && usable(easier) && inRoute) {
                pref = easier; holdTier = hold.easierAcceptedTier
            } else {
                // W2 (owner): discomfort never drops the slot; one step easier on this route, or the same exercise at its lowest level when nothing easier exists.
                val step = app.calisthenics.domain.progression.easierStep(cat, pref.id, input.progress.tierFor(pref.id) ?: 1, route?.id) { id -> cat.variation(id)?.let(::usable) == true }
                cat.variation(step.variationId)?.takeIf(::usable)?.let { pref = it }
                holdTier = if (pref.id == step.variationId) step.tier else 1
            }
            note(NoteKind.PAIN, "${pref.name}: an easier option after reported discomfort. Once you complete it without discomfort, normal progression resumes from there.")
        }
        var inferredTier: Int? = null
        var swapFrom: ExerciseVariation? = null
        if (hold == null && !explicitPick && slot.rotateAlternates) {
            val rotated = rotatedExercise(cat, pref, input.progress, input.profile, input.excludedVariationIds, route?.id)
            if (rotated.id != pref.id && !draft.rule.isRange && !draft.timed && draft.freeTargets.isEmpty()) {
                val anchor = route?.members?.firstOrNull { it.variationId == rotated.id && it.role == ProgressionRole.ALTERNATE }
                    ?.atVariationId?.let(cat::variation) ?: pref
                inferredTier = inferredAlternativeTier(cat, anchor, rotated, input.progress, route?.id)
            }
            if (rotated.id != pref.id) swapFrom = pref
            pref = rotated
        }
        var v: ExerciseVariation = pref
        val dupOfExisting = cat.progressionRoutes.isNotEmpty() && draft.swaps[slot.id] == null && !slot.id.startsWith("add-") && v.id in excludeIds
        if (!usable(v) || dupOfExisting) {
            val why = if (dupOfExisting) "${v.name} is already in this workout" else if (isAvailable(v, input.profile)) "${v.name} is on your excluded list" else "You don't have ${missingForPlain(v, input.profile)}"
            val sub = substitute(slot, v, route, excludeIds)
            if (sub == null) {
                note(NoteKind.EQUIPMENT, "$why, so ${v.name} is left out and nothing similar fits.")
                needsAcceptance = true
                return null
            }
            val (sv, equivalent, floorBack) = sub
            if ((!equivalent || floorBack) && cat.progressionRoutes.isNotEmpty()) {
                route = cat.mainRouteFor(sv.id, draft.goalId)?.takeIf { sv.id in it.mainPath || it.members.any { m -> m.variationId == sv.id } }?.takeIf { it.mainPath.isNotEmpty() }
            }
            if (floorBack) note(NoteKind.EQUIPMENT, "$why, so ${sv.name} replaces ${v.name}. It works your back and needs no equipment.")
            else if (equivalent) note(NoteKind.EQUIPMENT, "$why, so ${sv.name} replaces ${v.name}.")
            else {
                note(NoteKind.MISSING_MOVEMENT, "$why, and ${sv.name} is a different kind of exercise: this workout has no ${plainMovement(slot.intent)}. Check it before you start.")
                needsAcceptance = true
            }
            v = sv
        }
        if (draft.swaps[slot.id] != null && slot.intent !in v.patterns) {
            note(NoteKind.MISSING_MOVEMENT, "${v.name} is a different kind of exercise from the one it replaces (${plainMovement(slot.intent)}). Check it before you start.")
            needsAcceptance = true
        }
        // Explicitly demonstrated same-rung strength may suggest a conservative first target,
        // without transferring achievements or overriding this exercise's own results.
        if (hold == null && !draft.rule.isRange && !draft.timed && draft.freeTargets.isEmpty() &&
            slot.id !in draft.tierOverrides && v.id !in input.progress.variations) {
            inferredTier = demonstratedRungStartingTier(cat, v, input.progress, route?.id) ?: inferredTier
        }
        val pol = cat.policyFor(v) ?: run { note(NoteKind.MISSING_MOVEMENT, "${v.name} could not be planned and was skipped."); return null }
        var tierIdx = input.progress.tierFor(v.id)
        if (tierIdx == null) {
            tierIdx = inferredTier ?: 1
            if (inferredTier != null) note(NoteKind.INFO, "${v.name} starts a bit easier today, based on a similar exercise you do. Your results will adjust it.")
        }
        holdTier?.let { tierIdx = minOf(tierIdx ?: it, it) }
        val overrideTier = draft.tierOverrides[slot.id]?.takeIf { draft.overrideVariations[slot.id].let { on -> on == null || on == v.id } }
        var reentry: Pair<Int, Int>? = null
        if (holdTier == null && overrideTier == null) input.progress.reentryNeeded(v.id, input.nowDay, cat, route?.id)?.let { lower ->
            val was = tierIdx!!
            if (lower < was) {
                reentry = lower to was
                tierIdx = lower
                needsAcceptance = true
            }
        }
        // Kettlebell weight (owner 2026-10-08): a heavier bell than the one the level was earned with restarts at tier 1.
        val load = input.profile.loadGramsFor(v)
        val recorded = input.progress.variations[v.id]?.loadGrams
        val loadName = when (v.loadEquipmentId()) { app.calisthenics.domain.load.DUMBBELL_EQUIPMENT_ID -> "dumbbells"; app.calisthenics.domain.load.BARBELL_EQUIPMENT_ID -> "barbell"; app.calisthenics.domain.load.VEST_EQUIPMENT_ID -> "weighted vest"; else -> "kettlebell" }
        if (load != null && recorded != null && load > recorded) {
            tierIdx = 1
            reentry = null
            note(NoteKind.LOAD, "${v.name}: your $loadName is heavier now (${formatKg(load)} kg, was ${formatKg(recorded)} kg), so you start again at level 1. Your earlier progress is kept.")
        } else if (load != null && recorded != null && load < recorded) {
            note(NoteKind.LOAD, "${v.name}: your $loadName is lighter than usual (${formatKg(load)} kg, you train with ${formatKg(recorded)} kg), so this workout will not count toward your next level.")
        }
        overrideTier?.let { o ->
            val t = o.coerceIn(pol.tiers.minOf { it.index }, pol.tiers.maxOf { it.index })
            tierIdx = t
        }
        return Chosen(slot.copy(progressionRouteId = route?.id), v, pol.tier(tierIdx!!), load,
            inferredTier?.takeIf { it == tierIdx && overrideTier == null },
            swap = swapFrom?.takeIf { v.id == pref.id && v.id != it.id }?.let { PlanSwap(v.id, it.id, SwapKind.ROTATED) },
            moveOn = moveOnFrom?.takeIf { v.id == pref.id && swapFrom == null },   // a rotated-in alternate is not the exercise the person moved on to
            reentry = reentry,
            reentryFromTier = reentry?.second)
    }

    /**
     * R8.1-T01 (F1): the highest rung of [route] the person has shown, counting the route's active main step and any main step or
     * same-rung alternate with earned stars. -1 = nothing yet. Nothing below it is ever prescribed.
     */
    private fun routeFloor(route: ProgressionRoute): Int {
        var floor = input.progress.activeInFamily.values.maxOfOrNull { route.mainPath.indexOf(it) } ?: -1
        for ((id, vp) in input.progress.variations) {
            if (vp.earnedStars() < 1) continue
            val role = route.members.firstOrNull { it.variationId == id }?.role
            if (id !in route.mainPath && role != ProgressionRole.ALTERNATE) continue
            val anchor = cat.routeAnchorFor(id, route) ?: continue
            floor = maxOf(floor, route.mainPath.indexOf(anchor))
        }
        return floor
    }

    /**
     * [pref] is an alternate of the rung the person is on, it has its own progress and the rung's main step has none: it is what they answered at the start
     * (Easy push = knee push-up, flexed-arm hang, band-assisted pull-up, ...), and the usual plan points the slot at it. That exact exercise and level is
     * prescribed; progression then moves along the route. Returns [pref] then, else null (also when it cannot be done with today's equipment).
     */
    private fun answeredAlternateAtRung(pref: ExerciseVariation, route: ProgressionRoute?, active: String?): ExerciseVariation? {
        route ?: return null
        val rung = cat.routeAnchorFor(pref.id, route) ?: return null
        if (active != null && active != rung) return null   // the route has moved on
        return pref.takeIf { p -> ownAlternatesAtRung(cat, route, rung, input.progress).any { it.id == p.id } && usable(p) && !p.demonstrationHold && cat.policyFor(p) != null }
    }

    /** A replacement exercise: [equivalent] = trains the same movement; [floorBack] = floor back work standing in for a pull that needs equipment. */
    private data class Sub(val variation: ExerciseVariation, val equivalent: Boolean, val floorBack: Boolean = false)

    /**
     * No pull equipment (bar, band, low bar): a pull slot gets back work that needs none, never a push. A real pulling pattern first (the towel row),
     * then the prone raises, then the back extensions, in the owner's order. [pool] already holds only what is usable today.
     */
    private fun floorBackWork(pool: List<ExerciseVariation>): ExerciseVariation? =
        FLOOR_BACK_WORK.firstNotNullOfOrNull { id -> pool.firstOrNull { it.id == id && it.equipmentAlternatives.any { set -> set.needs.isEmpty() } } }

    private fun isMobilityStretchOrPilatesFlow(v: ExerciseVariation): Boolean =
        v.kind == Kind.MOBILITY || v.kind == Kind.STRETCH ||
            v.familyId == "pilates" || v.id.startsWith("pilates-") ||
            v.familyId.startsWith("prehab-") ||
            Pattern.STRETCH in v.patterns || Pattern.MOBILITY in v.patterns

    private fun substitute(slot: RoutineSlot, original: ExerciseVariation, route: ProgressionRoute?, excludeIds: Set<String> = emptySet()): Sub? {
        val floor = route?.let { routeFloor(it) } ?: -1
        fun belowFloor(c: ExerciseVariation): Boolean {
            if (route == null || floor < 0) return false
            val idx = cat.routeAnchorFor(c.id, route)?.let { route.mainPath.indexOf(it) } ?: return false
            return idx in 0 until floor
        }
        // 9.8: an exercise with a strong warning only comes up as a step of its own progression or when added by hand, never as a stand-in.
        val ownSteps = route?.let { r -> r.mainPath.toSet() + r.members.map { it.variationId } }.orEmpty()
        val allPool = cat.variations.filter {
            !it.demonstrationHold && !it.routineOnly && usable(it) && it.id != original.id && it.id !in excludeIds &&
                (!it.cautionStrong || it.id in ownSteps) &&
                cat.policyFor(it) != null && app.calisthenics.domain.goals.Goals.unmet(cat, it.id, input.progress).isEmpty()
        }
        val strengthPool = allPool.filterNot(::isMobilityStretchOrPilatesFlow)
        val pool = strengthPool.filter { !belowFloor(it) }
        val masteredBefore = if (route != null) {
            val origIdx = cat.routeAnchorFor(original.id, route)?.let { route.mainPath.indexOf(it) } ?: -1
            if (origIdx > 0) {
                route.mainPath.take(origIdx).asReversed()
                    .firstOrNull { id ->
                        val v = cat.variation(id)
                        val vp = input.progress.variations[id]
                        id !in excludeIds && v != null && vp != null && 5 in vp.achievedTiers &&
                            !v.demonstrationHold && !v.routineOnly && usable(v) && cat.policyFor(v) != null && !isMobilityStretchOrPilatesFlow(v)
                    }
                    ?.let { cat.variation(it) }
            } else null
        } else null
        fun notMastered(c: ExerciseVariation): Boolean =
            5 !in input.progress.variations[c.id]?.achievedTiers.orEmpty()
        val minShownRank = if (route != null && floor >= 0) {
            route.mainPath.take(floor + 1).mapNotNull { cat.variation(it)?.difficultyRank }.maxOrNull() ?: 0
        } else 0
        val masteredMinRank = maxOf(minShownRank, masteredBefore?.difficultyRank ?: 0)
        fun rank(list: List<ExerciseVariation>) = list.sortedWith(compareBy({ kotlin.math.abs(it.difficultyRank - original.difficultyRank) }, { it.id }))
        fun rankNotEasier(list: List<ExerciseVariation>): ExerciseVariation? {
            val hardEnough = list.filter { it.difficultyRank >= masteredMinRank }
            return rank(if (masteredBefore != null) hardEnough else hardEnough.ifEmpty { list }).firstOrNull()
        }
        // (1) Next usable, not-mastered step or same-rung alternate of the route (never mobility, stretch, or Pilates flow).
        val sameRungAlternatives = if (route == null || cat.progressionRoutes.isEmpty()) pool else pool.filter { candidate ->
            route.members.any { it.variationId == candidate.id && it.role == ProgressionRole.ALTERNATE && it.atVariationId == original.id } &&
                cat.exerciseGroups.any { it.mainVariationId == original.id && candidate.id in it.alternativeVariationIds }
        }
        rank(sameRungAlternatives.filter { notMastered(it) && slot.intent in it.patterns && slot.area in it.areas }).firstOrNull()?.let { return Sub(it, true) }
        // still the same route: a step or alternate of this progression at or above the rung already shown, never below it
        if (route != null && floor >= 0) {
            rank(pool.filter { c ->
                notMastered(c) && slot.intent in c.patterns && slot.area in c.areas &&
                    (c.id in route.mainPath || route.members.any { it.variationId == c.id && it.role == ProgressionRole.ALTERNATE }) && cat.routeAnchorFor(c.id, route) != null
            }).firstOrNull()?.let { return Sub(it, true) }
        }
        // a pull with no pull equipment: back work on the floor, labelled as back work and needing no acceptance
        if (slot.intent == Pattern.PULL_HORIZONTAL || slot.intent == Pattern.PULL_VERTICAL) floorBackWork(allPool.filter { !belowFloor(it) })?.let { return Sub(it, true, floorBack = true) }
        // 9.7 P2-03: hinge without a band after single-leg deadlift: sliding leg curls if usable.
        if (slot.intent == Pattern.HINGE && route?.id == "rdl-hinge" && original.id.startsWith("nordic-")) {
            val slideIds = listOf("slide-negative", "slide-hamstring", "slide-negative-single", "slide-single-leg")
            val byId = strengthPool.associateBy { it.id }
            slideIds.mapNotNull { byId[it] }.lastOrNull()?.let { return Sub(it, true) }
        }
        // (2) Another not-mastered strength exercise of the same pattern at a sensible level (>= mastered rank, never mobility/Pilates/prehab, never already in the workout).
        // 9.7 P2-04: when Core 1 Option A (anti-extension) needs a substitute, avoid stealing Option B (hanging-legraise / floor-legraise).
        val coreBOther = if (slot.id == "core" && route?.id == "anti-extension") {
            setOf("hanging-legraise", "floor-legraise")
        } else emptySet()
        fun avoidOtherCore(list: List<ExerciseVariation>) =
            if (coreBOther.isEmpty()) list
            else list.filter { v -> cat.logicalRoutesOf(v.id).intersect(coreBOther).isEmpty() }.ifEmpty { list }
        val samePatternUnmastered = strengthPool.filter { notMastered(it) && slot.intent in it.patterns && slot.area in it.areas }
        if (slot.area == Area.CORE && slot.intent == Pattern.CORE_ANTI_EXTENSION) {
            val hollowFamily = samePatternUnmastered.filter { it.id.startsWith("hollow-") }
            rankNotEasier(hollowFamily)?.let { return Sub(it, true) }
        }
        rankNotEasier(avoidOtherCore(samePatternUnmastered.filter { !belowFloor(it) }))?.let { return Sub(it, true) }
        rankNotEasier(avoidOtherCore(samePatternUnmastered))?.let { return Sub(it, true) }
        // (3) Only when no usable unmastered route step or same-pattern exercise at a sensible level exists: repeat the mastered step with a rising target.
        masteredBefore?.let { return Sub(it, true) }
        // (4) Anything else with MISSING_MOVEMENT note (prefer strength over mobility/stretch/Pilates flow).
        rankNotEasier(pool.filter { slot.area in it.areas })?.let { return Sub(it, false) }
        rankNotEasier(allPool.filter { slot.area in it.areas })?.let { return Sub(it, false) }
        return null
    }

    private fun routeEligibleForAutomatic(v: ExerciseVariation, slotId: String, draft: SessionDraft): Boolean {
        if (v.demonstrationHold) return false
        if (cat.progressionRoutes.isEmpty()) return true
        val slot = input.routine.slots.firstOrNull { it.id == slotId }
        val selected = cat.routeById(slot?.progressionRouteId)
            ?: cat.mainRouteFor(v.id, draft.goalId)
        val routes = cat.routesFor(v.id).filter { route ->
            val role = route.members.firstOrNull { it.variationId == v.id }?.role
            // A skill session's own exercises (the goal's prerequisites, e.g. the band-assisted pull-up) and a filler the person answered (the knee push-up) may be alternates of their rung: dropping them left the skill session without its pull.
            val roleOkay = v.id in route.mainPath || (role == ProgressionRole.ALTERNATE && (app.calisthenics.domain.goals.Goals.isSkillSlot(slotId) || (slotId.startsWith("ext-") && v.id in input.progress.variations) || cat.exerciseGroups.any { v.id in it.alternativeVariationIds }))
            roleOkay && (route.id == selected?.id || (slotId.startsWith("ext-") && route.defaultPool))
        }
        return routes.isNotEmpty()
    }

    /** The movement of a slot in everyday words, for notes. */
    private fun plainMovement(p: Pattern): String = when (p) {
        Pattern.PUSH_HORIZONTAL -> "push-up type exercise"; Pattern.PUSH_VERTICAL -> "overhead push"
        Pattern.PULL_HORIZONTAL -> "rowing exercise"; Pattern.PULL_VERTICAL -> "pull-up type exercise"
        Pattern.SQUAT -> "squat"; Pattern.LUNGE -> "lunge"; Pattern.HINGE -> "hip hinge"; Pattern.CALF_RAISE -> "calf raise"
        else -> "core exercise of that kind"
    }

    // ---------- blocks ----------

    private fun stretchesFor(v: ExerciseVariation): List<ExerciseVariation> {
        val areas = normalizeStretchAreas(draft.stretchAreas)
        return v.compatibleStretchIds.mapNotNull { cat.variation(it) }
            .filter { it.kind == Kind.STRETCH && !it.demonstrationHold && it.id !in input.excludedVariationIds && !it.optIn &&   // R7-T12 (D8): deep (cool-down) stretches may go between sets again; only opt-in ones are picked by hand
                (StretchArea.FULL_BODY in areas || it.stretchAreas.any { a -> a in areas || a == StretchArea.FULL_BODY }) }
            .sortedBy { it.id }
    }

    /** True when [v] / [pol] may use a first-session finding set (excludes safety-capped, explosive, and negative work). */
fun isFindingSetEligible(v: ExerciseVariation, pol: ProgressionPolicy): Boolean {
    if (v.kind != Kind.REPS && v.kind != Kind.HOLD) return false
    if (pol.maxRepsPerSet != null) return false
    if (Pattern.PLYOMETRIC in v.patterns || Pattern.CONDITIONING in v.patterns) return false
    if (pol.tierProfile == TierProfile.N || v.id.contains("-negative") || v.name.contains("negative", ignoreCase = true)) return false
    return true
}

/** One entry per (set, exercise, group) in the order of the chosen format (V19). */
    private fun sequenceOf(n: Int, sets: Int, groups: List<Int?> = emptyList(), pairSlots: List<PairSlot>? = null): List<Triple<Int, Int, Int?>> =
        orderedEntries(draft.format, n, sets, groups, pairSlots)

    private fun rounds(sl: List<Chosen>, rounds: Int): List<TimelineBlock> {
        val out = mutableListOf<TimelineBlock>()
        // R8.1-T07 (F8): a stretch between sets appears at most MAX_STRETCH_USES times in a workout; hand picks are the person's own and are only counted
        val stretchUses = mutableMapOf<String, Int>()
        val order = sequenceOf(
            sl.size,
            rounds,
            sl.map { it.slot.group },
            sl.map { PairSlot(it.slot.group, it.variation.primaryMuscles.toSet(), it.variation.patterns) },
        )
        for ((pos, item) in order.withIndex()) {
            val (r, si, group) = item
            val c = sl[si]
            val v = c.variation; val t = c.tier
            val sides = if (v.unilateral) listOf(Side.LEFT, Side.RIGHT) else listOf(Side.NONE)
            val workIds = mutableListOf<String>()
            // F13/Q4: a hold lasts its target plus a short get-ready (tier.workWindowSeconds), also in timed mode. Only rep work fills the 60 s.
            val isHold = t.target.type == TargetType.HOLD_SECONDS
            var workTotal = 0
            for (side in sides) {
                val id = "r$r-${c.slot.id}-work" + if (side == Side.NONE) "" else "-${side.name.first()}"
                workIds += id
                val secs = if (draft.timed && !isHold) (if (side == Side.NONE) TIMED_WORK_SECONDS else TIMED_WORK_SECONDS / 2) else t.workWindowSeconds * (if (v.alternating) 2 else 1)   // one block for both sides: twice the window
                workTotal += secs
                val overrideHere = draft.overrideVariations[c.slot.id].let { on -> on == null || on == v.id }
                val free = if (overrideHere) draft.freeTargets["$r:${c.slot.id}"] ?: draft.freeTargets[c.slot.id] else null
                val progressed = input.progress.variations[v.id]
                // W2: the automatically raised level-5 target at the top of a route (a hand-set one in the draft wins) and the lowered target after a session fell short.
                val manualLevelFive = if (overrideHere) draft.levelFiveTargets["$r:${c.slot.id}"] ?: draft.levelFiveTargets[c.slot.id] else null
                val levelFive = manualLevelFive ?: progressed?.topTarget
                val reduced = progressed?.takeIf { it.reducedTargetTier == t.index }?.reducedTarget
                val rng = draft.rule
                val ruleTarget = if (rng.isRange) (if (isHold) Target(t.target.type, rng.holdFrom, rng.holdTo) else Target(t.target.type, c.slot.repFrom ?: rng.from, maxOf(c.slot.repTo ?: rng.to, c.slot.repFrom ?: rng.from))) else null
                val policy = cat.policyFor(v)!!
                val slowStep = policy.pace == ProgressionPace.SLOW_STEP && !isHold
                val working = if (slowStep && progressed != null && progressed.tier == t.index && c.inferredStartTier == null) progressed.workingTarget else null
                val levelFiveEligible = free == null && ruleTarget == null && levelFive != null && t.index == 5
                val autoTopTarget = if (levelFiveEligible) manualLevelFive == null else null
                // L4 / 9.6 D2: SLOW_STEP exercises never use the inside-level ramp (they step +1 rep via workingTarget).
                val ramp = if (!slowStep && free == null && ruleTarget == null && !levelFiveEligible && reduced == null && c.inferredStartTier == null && progressed?.tier == t.index &&
                    !(progressed.missedTarget != null && progressed.missedTargetTier == t.index))   // 9.4 F2: after a first miss the target is the level's own again, no ramp
                    prescribedTarget(policy, t.index, engine.qualifyingDays(input.progress, v.id, c.slot.progressionRouteId))?.takeIf { it.ramped } else null
                val requested = when {
                    free != null -> Target(t.target.type, free.coerceIn(1, 999))
                    levelFiveEligible -> Target(t.target.type, maxOf(levelFive!!.coerceIn(1, 999), policy.tier(5).target.value))
                    else -> ruleTarget ?: working?.let { t.target.copy(value = it.coerceIn(1, 999)) } ?: reduced?.let { t.target.copy(value = it.coerceIn(1, 999)) } ?: ramp?.target ?: t.target
                }
                val target = cappedTarget(requested, policy)
                val hasPainHold = input.progress.holdFor(v.familyId) != null
                val hasCompletedSession = input.progress.variations[v.id]?.lastTrainedDay != null
                val hasPersonalRule = cat.personalTargets[v.id] != null
                val hasHandPickedTarget = free != null || manualLevelFive != null ||
                    (overrideHere && draft.tierOverrides[c.slot.id] != null)
                val findingSet = r == rounds &&
                    draft.rule.kind == RuleKind.APP_LEVELS &&
                    !draft.timed &&
                    !hasCompletedSession &&
                    !hasPainHold &&
                    !hasPersonalRule &&
                    !hasHandPickedTarget &&
                    !levelFiveEligible &&
                    isFindingSetEligible(v, policy)
                val baseDur = if ((free != null || ruleTarget != null || levelFiveEligible || ramp != null) && isHold) maxOf(secs, (target.max ?: target.value) + 3) else secs
                val dur = if (!findingSet) baseDur else {
                    val l5 = policy.tier(5)
                    val l5Val = cappedTarget(l5.target, policy).value
                    if (isHold) {
                        maxOf(baseDur, minOf(60, maxOf(l5Val + 15, target.max ?: target.value)))
                    } else {
                        val l5Win = (l5.workWindowSeconds + 15) * (if (v.alternating) 2 else 1)
                        maxOf(baseDur, l5Win)
                    }
                }
                out += TimelineBlock(id, BlockType.WORK, dur, r, c.slot.id, v.id, side, target, if (levelFiveEligible) 5 else t.index,
                    mediaId = v.mediaId, earlyCompletionStretchId = t.earlyCompletionStretchId, loadGrams = c.loadGrams, freeTarget = free != null, groupIndex = group,
                    progressionRouteId = c.slot.progressionRouteId, inferredStartTier = c.inferredStartTier.takeIf { free == null && ruleTarget == null && !levelFiveEligible },
                    levelFiveEligible = levelFiveEligible, targetRevision = cat.personalTargets[v.id]?.revision ?: 0, alternating = v.alternating, levelTarget = ramp?.levelTarget?.value, reentryFromTier = c.reentryFromTier,
                    autoTopTarget = autoTopTarget, findingSet = findingSet)
            }
            val isLast = pos == order.lastIndex
            fun extras() {
                draft.extraStretches[c.slot.id].orEmpty().forEachIndexed { i, id ->
                    val x = cat.variation(id)?.takeIf { it.kind in setOf(Kind.STRETCH, Kind.MOBILITY) && !it.demonstrationHold && isAvailable(it, input.profile) } ?: return@forEachIndexed
                    val secs = x.defaultSeconds ?: 30
                    if (x.unilateral) for (side in listOf(Side.LEFT, Side.RIGHT)) out += TimelineBlock("r$r-${c.slot.id}-x$i-${side.name.first()}", BlockType.STRETCH, secs, r, c.slot.id, x.id, side, recoveryForBlockIds = workIds, mediaId = x.mediaId, groupIndex = group)
                    else out += TimelineBlock("r$r-${c.slot.id}-x$i", BlockType.STRETCH, secs, r, c.slot.id, x.id, Side.BOTH, recoveryForBlockIds = workIds, mediaId = x.mediaId, groupIndex = group)
                }
            }
            val restSecs = c.slot.restSeconds ?: t.minRecoverySeconds   // V22: a routine can set its own rest (0 = none)
            // R8.1-T06 (F7): Flow drops the rest between exercises; the rest after a set (before the same exercise again, or at the end of a round) stays
            val next = order.getOrNull(pos + 1)
            val betweenExercises = next != null && isBetweenExercises(draft.format, r, si, group, next)
            val betweenMode = effectiveBetweenSetMode(draft.betweenSetMode, draft.flow, draft.stretchOn)
            if (isLast || restSecs <= 0 || betweenMode == BetweenSetMode.FLOW) {
                if (betweenMode != BetweenSetMode.FLOW) extras()
                continue
            }
            // Timed mode keeps one 60 s cycle per exercise: the time a short hold does not use goes to the recovery (the stretch when stretch is on).
            val window = if (draft.timed) TIMED_REST_SECONDS + (TIMED_WORK_SECONDS - workTotal).coerceAtLeast(0) else restSecs
            if (!draft.stretchOn) {
                out += TimelineBlock("r$r-${c.slot.id}-rec", BlockType.PASSIVE_RECOVERY, window, r, c.slot.id, recoveryForBlockIds = workIds, groupIndex = group)
            } else {
                val cands = stretchesFor(v)
                val hand = (draft.roundStretchPicks["$r:${c.slot.id}"] ?: draft.stretchPicks[c.slot.id])?.let { cat.variation(it) }?.takeIf { it.kind in setOf(Kind.STRETCH, Kind.MOBILITY) && !it.demonstrationHold && isAvailable(it, input.profile) }
                val start = (r - 1 + si) % cands.size
                val s = hand ?: cands.indices.map { cands[(start + it) % cands.size] }.firstOrNull { (stretchUses[it.id] ?: 0) < MAX_STRETCH_USES }
                if (s == null) {
                    // every compatible stretch was used twice already: plain rest instead of repeating one a third time
                    out += TimelineBlock("r$r-${c.slot.id}-rec", BlockType.PASSIVE_RECOVERY, window, r, c.slot.id, recoveryForBlockIds = workIds, groupIndex = group)
                    extras()
                    continue
                }
                stretchUses[s.id] = (stretchUses[s.id] ?: 0) + 1
                if (s.unilateral) {
                    val seg = maxOf((window + 1) / 2, s.defaultSeconds ?: 0) // never below the reviewed minimum recovery; a deep stretch keeps its own time per side (R7-T12)
                    for (side in listOf(Side.LEFT, Side.RIGHT)) out += TimelineBlock("r$r-${c.slot.id}-rec-${side.name.first()}", BlockType.STRETCH, seg, r, c.slot.id, s.id, side,
                        recoveryForBlockIds = workIds, mediaId = s.mediaId, groupIndex = group)
                } else out += TimelineBlock("r$r-${c.slot.id}-rec", BlockType.STRETCH, maxOf(window, s.defaultSeconds ?: 0), r, c.slot.id, s.id, Side.BOTH, recoveryForBlockIds = workIds, mediaId = s.mediaId, groupIndex = group)
            }
            extras()
        }
        return out
    }

    /**
     * R7-T13 (D10): the cool-down stretches matched to the session: the stretches the session's exercises list as compatible (deep ones allowed),
     * those that fit the most exercises first, until about 5 minutes are reached (never more than 8). The person's own list from the Preview wins.
     */
    private fun cooldownStretches(chosen: List<Chosen>): List<TimelineBlock> {
        fun secs(v: ExerciseVariation) = (v.defaultSeconds ?: 30) * (if (v.unilateral) 2 else 1)
        val base: List<ExerciseVariation> = draft.cooldownStretches?.mapNotNull { cat.variation(it)?.takeIf { v -> v.kind in setOf(Kind.STRETCH, Kind.MOBILITY) && !v.demonstrationHold && isAvailable(v, input.profile) } } ?: run {
            val score = chosen.flatMap { it.variation.compatibleStretchIds }.groupingBy { it }.eachCount()
            val out = mutableListOf<ExerciseVariation>(); var total = 0
            for (id in score.keys.sortedWith(compareBy({ -score.getValue(it) }, { it }))) {
                val v = cat.variation(id)?.takeIf { it.kind == Kind.STRETCH && !it.demonstrationHold && !it.optIn && it.id !in input.excludedVariationIds && isAvailable(it, input.profile) } ?: continue
                if (total + secs(v) > COOLDOWN_MAX_SECONDS) continue
                out += v; total += secs(v)
                if (total >= COOLDOWN_TARGET_SECONDS) break
            }
            out
        }
        // R7.2-T04 (F5): the hand removals and additions come last, so they also apply to a hand-picked list
        val kept = base.filter { it.id !in draft.cooldownRemoved }
        val picked = kept + draft.cooldownAdded.distinct().filter { id -> kept.none { it.id == id } }.mapNotNull { cat.variation(it)?.takeIf { v -> v.kind in setOf(Kind.STRETCH, Kind.MOBILITY) && !v.demonstrationHold && isAvailable(v, input.profile) } }
        return picked.flatMapIndexed { i, v ->
            val s = v.defaultSeconds ?: 30
            if (v.unilateral) listOf(Side.LEFT, Side.RIGHT).map { TimelineBlock("cooldown-$i-${it.name.first()}", BlockType.COOLDOWN, s, variationId = v.id, side = it, mediaId = v.mediaId, note = "Cool-down") }
            else listOf(TimelineBlock("cooldown-$i", BlockType.COOLDOWN, s, variationId = v.id, side = Side.BOTH, mediaId = v.mediaId, note = "Cool-down"))
        }
    }

    private fun template(ids: List<String>, type: BlockType, prefix: String): List<TimelineBlock> = ids.flatMapIndexed { i, id ->
        val v = cat.variation(id)?.takeUnless { it.demonstrationHold } ?: return@flatMapIndexed emptyList()
        val secs = v.defaultSeconds ?: 30
        val note = if (type == BlockType.WARMUP) "Warm-up · " + Ramp.phaseOf(id).label.lowercase() else null
        if (v.unilateral) listOf(Side.LEFT, Side.RIGHT).map { TimelineBlock("$prefix-$i-${it.name.first()}", type, secs, variationId = id, side = it, mediaId = v.mediaId, note = note) }
        else listOf(TimelineBlock("$prefix-$i", type, secs, variationId = id, side = Side.BOTH, mediaId = v.mediaId, note = note))
    }

    /** 5 s setup only when the body position / equipment actually changes; 0 s otherwise (B3). */
    private fun withTransitions(blocks: List<TimelineBlock>): List<TimelineBlock> {
        val out = mutableListOf<TimelineBlock>(); var n = 0
        var prevPos: String? = null
        var sawWork = false
        val mode = effectiveBetweenSetMode(draft.betweenSetMode, draft.flow, draft.stretchOn)
        val prep = draft.preparationSeconds.coerceIn(1, 30)
        for (b0 in blocks) {
            val b = b0
            val pos = b.variationId?.let { cat.variation(it)?.position }
            val flowPrep = mode == BetweenSetMode.FLOW && b.type == BlockType.WORK && sawWork && out.lastOrNull()?.type != BlockType.TRANSITION
            val ordinaryPrep = mode != BetweenSetMode.FLOW && ((b.type == BlockType.WORK && prevPos != null && pos != null && pos != prevPos) || needsSideChangePreparation(out.lastOrNull(), b))
            if (flowPrep || ordinaryPrep) {
                out += TimelineBlock("tr-${++n}", BlockType.TRANSITION, prep, b.roundIndex, b.slotId, b.variationId, b.side, b.target, prescriptionTier = b.prescriptionTier, groupIndex = b.groupIndex, mediaId = b.mediaId)
            }
            out += b
            if (pos != null) prevPos = pos
            if (b.type == BlockType.WORK) sawWork = true
        }
        return out
    }

    private fun coverageWarning(sl: List<Chosen>) {
        if (!draft.stretchOn) return
        val used = sl.flatMap { stretchesFor(it.variation) }.flatMap { it.stretchAreas }.filter { it != StretchArea.FULL_BODY }.toSet()
        val wanted = normalizeStretchAreas(draft.stretchAreas)
        // "Full body" is the default: only areas the person picked on purpose are reported
        if (StretchArea.FULL_BODY in wanted) return
        val missing = wanted.filter { it !in used }
        if (missing.isNotEmpty()) note(NoteKind.COVERAGE, "No stretch for ${missing.joinToString { it.name.lowercase().replace('_', ' ') }} in this workout.")
    }

    private fun fmt(s: Int) = if (s % 60 == 0) "${s / 60} min" else "${s / 60} min ${s % 60} s"
}

/** Resolved slot descriptor for [assignPairs] (D1). */
data class PairSlot(
    val explicitGroup: Int? = null,
    val primaryMuscles: Set<Muscle> = emptySet(),
    val patterns: Set<Pattern> = emptySet(),
)

private fun sharesMuscles(a: PairSlot, b: PairSlot): Boolean =
    if (a.primaryMuscles.isNotEmpty() && b.primaryMuscles.isNotEmpty())
        a.primaryMuscles.any { it in b.primaryMuscles }
    else
        a.patterns.isNotEmpty() && b.patterns.isNotEmpty() && a.patterns.any { it in b.patterns }

/**
 * Pure pair assignment after slot resolution (D1):
 * - Explicit groups with 2+ members (pairs or triplets like the RR core triplet) stay intact in order.
 * - Exercises left alone (explicit group of size 1 after resolution, or no explicit group) are paired
 *   with each other in order, avoiding the same primary muscles back to back when another partner exists.
 * - At most one exercise is alone, only when the leftover count is odd, and it comes last.
 * When no slot has an explicit group, slots pair sequentially in order (0,1), (2,3), ... (last).
 */
fun assignPairs(slots: List<PairSlot>): List<List<Int>> {
    if (slots.isEmpty()) return emptyList()
    if (slots.all { it.explicitGroup == null }) return slots.indices.chunked(2)
    val byExplicit = LinkedHashMap<Int, MutableList<Int>>()
    for ((idx, slot) in slots.withIndex()) {
        val g = slot.explicitGroup ?: continue
        byExplicit.getOrPut(g) { mutableListOf() }.add(idx)
    }
    val completeGroups = mutableListOf<List<Int>>()
    val completeIndices = mutableSetOf<Int>()
    for ((_, members) in byExplicit) {
        if (members.size >= 2) {
            completeGroups += members.toList()
            completeIndices += members
        }
    }
    val leftovers = slots.indices.filter { it !in completeIndices }.toMutableList()
    val pairedLeftovers = mutableListOf<List<Int>>()
    while (leftovers.size >= 2) {
        val first = leftovers.removeAt(0)
        val partnerPos = leftovers.indexOfFirst { !sharesMuscles(slots[first], slots[it]) }
            .takeIf { it >= 0 } ?: 0
        val second = leftovers.removeAt(partnerPos)
        pairedLeftovers += listOf(first, second)
    }
    return buildList {
        addAll(completeGroups)
        addAll(pairedLeftovers)
        if (leftovers.size == 1) add(listOf(leftovers.single()))
    }
}

/**
 * One entry per (set, exercise index, group) in the order of [format]: circuit = round by round; straight sets = all sets of one exercise;
 * pairs = complete explicit groups stay, remaining exercises pair up avoiding same muscles back to back, at most one odd exercise last. V19/V22/9.7 D1.
 */
fun orderedEntries(
    format: WorkoutFormat,
    n: Int,
    sets: Int,
    groups: List<Int?> = emptyList(),
    pairSlots: List<PairSlot>? = null,
): List<Triple<Int, Int, Int?>> = when (format) {
    WorkoutFormat.CIRCUIT -> (1..sets).flatMap { r -> (0 until n).map { Triple(r, it, null) } }
    WorkoutFormat.STRAIGHT -> (0 until n).flatMap { i -> (1..sets).map { r -> Triple(r, i, i + 1) } }
    WorkoutFormat.PAIRS -> {
        val slots = pairSlots ?: (0 until n).map { PairSlot(groups.getOrNull(it)) }
        assignPairs(slots).flatMapIndexed { gi, members ->
            (1..sets).flatMap { r -> members.map { Triple(r, it, gi + 1) } }
        }
    }
}

/** R8.1-T06 (F7): is the break after the entry (set [r], exercise [si], [group]) a break between exercises (dropped by Flow) rather than between sets? */
fun isBetweenExercises(format: WorkoutFormat, r: Int, si: Int, group: Int?, next: Triple<Int, Int, Int?>): Boolean = when (format) {
    WorkoutFormat.CIRCUIT -> next.first == r
    WorkoutFormat.PAIRS -> next.third != group || (next.first == r && next.second != si)
    WorkoutFormat.STRAIGHT -> next.second != si
}
