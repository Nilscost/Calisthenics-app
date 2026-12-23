// T13 — stars and bounded automatic progression (PROG-01, PROG-03, PROG-04, PROG-06; ADR 0002 §C).
//
// Design: progress is NEVER stored as mutable counters. It is recomputed by replaying the
// full evidence history + explicit user actions in day order. That makes late feedback edits
// deterministic and idempotent by construction (no tier can be awarded twice from the same
// exposures) and keeps every change explainable.
//
// Advancement is evaluated only right after a qualifying session — never from calendar
// passage alone (PROG-04). The pacing gate itself is the approved seed function
// app.calisthenics.domain.evaluateAdvancement (ADR 0002 §C3).
package app.calisthenics.domain.progression

import app.calisthenics.domain.AdvancementInput
import app.calisthenics.domain.AdvancementResult
import app.calisthenics.domain.QualifyingExposure
import app.calisthenics.domain.REBUILD_CONFIRM_SESSIONS
import app.calisthenics.domain.SLOW_STEP_SESSIONS
import app.calisthenics.domain.SLOW_STEP_WINDOW_DAYS
import app.calisthenics.domain.evaluateAdvancement
import app.calisthenics.domain.feedback.SessionEvidence
import app.calisthenics.domain.load.formatKg
import app.calisthenics.domain.load.isLoaded
import app.calisthenics.domain.model.Catalog
import app.calisthenics.domain.model.ProgressionPace
import app.calisthenics.domain.model.ProgressionPolicy
import app.calisthenics.domain.model.ProgressionRole
import app.calisthenics.domain.model.ProgressionRoute
import app.calisthenics.domain.model.Target
import app.calisthenics.domain.model.TargetType
import app.calisthenics.domain.Tier as SeedTier
import app.calisthenics.domain.ProgressionPolicy as SeedPolicy

const val GLOBAL_BREAK_DAYS = 14 // 9.6 D1: global training-break threshold (no workout of any kind)
const val REENTRY_DAYS = GLOBAL_BREAK_DAYS // kept for display copy (weeks = REENTRY_DAYS / 7)
const val MAX_HOLD_TOP_SECONDS = 90 // 9.7 P3-02: cap automatically raised level-5 hold targets at 90 s
const val BELOW_SUGGEST_AFTER = 2 // ADR 0002 C6
/** V02 / D7, changed by R7.2-T06 (F7, owner decision O1, 2026-10-13): one session rated "too easy" already offers a move on (a card the person accepts, never applied without the user). */
const val ABOVE_SUGGEST_AFTER = 1

/** R7-T04 (B1): a self-assessed tier above the top step = the whole ladder of that exercise is achieved (five stars) and its successor starts at level 1. */
const val ALL_TIERS_DONE = 6

/** R7-T11 (D5): stored level of a hand edit "levels 1..n are done": 10 + n (n = 1..4); n = 5 is [ALL_TIERS_DONE]. Plain values are the usual self-assessed tier. */
fun storedForLevelsDone(n: Int): Int = if (n >= 5) ALL_TIERS_DONE else 10 + n.coerceAtLeast(1)

/** The self-assessment a stored level stands for. */
fun selfAssessmentFor(variationId: String, stored: Int, day: Int = 0): UserAction.SelfAssessment =
    if (stored in 11..14) UserAction.SelfAssessment(day, variationId, stored - 10 + 1, stored - 10) else UserAction.SelfAssessment(day, variationId, stored)

/** Explicit user actions that change progression (all optional; silence never clears a hold). */
sealed interface UserAction {
    val day: Int
    /** Initial self-assessment / manual pick of a familiar variation (ONB-01). */
    data class SelfAssessment(override val day: Int, val variationId: String, val tier: Int, /** R7-T11 (D5): levels 1..this are done (stars); 0 = the plain self-assessment (levels below [tier] count). */ val achievedUpTo: Int = 0) : UserAction
    /** Accept the app's lower-target suggestion or the easier adjustment after discomfort. */
    /** D7: the user confirms the "too easy" suggestion and moves up to [tier]. Never created by the app itself. */
    data class AcceptHarder(override val day: Int, val variationId: String, val tier: Int) : UserAction
    /** R7-T05 (B9): at the top level, two "too easy" in a row offered the next exercise and the person accepted: this one counts as done, [toVariationId] starts at level 1. */
    data class AcceptNextExercise(override val day: Int, val variationId: String, val toVariationId: String) : UserAction
    data class AcceptEasier(override val day: Int, val variationId: String, val tier: Int) : UserAction
    /** "I'm comfortable progressing again" for a family (C7). Does not advance immediately. */
    data class ComfortClearance(override val day: Int, val familyId: String) : UserAction
    /** Choice after a 14-day break (C8). */
    data class ReentryChoice(override val day: Int, val variationId: String, val tier: Int) : UserAction
    /** Manual easier/harder override from Today/Progress. Easier pauses auto-advancement. */
    data class ManualOverride(override val day: Int, val variationId: String, val tier: Int) : UserAction
    /** Return to the normal (non-overridden) prescription; resumes auto-advancement. */
    data class ResumeNormal(override val day: Int, val variationId: String) : UserAction
}

/** How the current level was reached: three good sessions at the one before ([STREAK]), or typed reps that already met this level's targets ([DEMONSTRATED]). */
enum class LevelUpBy { STREAK, DEMONSTRATED }

data class VariationProgress(
    val variationId: String,
    val familyId: String,
    val tier: Int,
    val enrolledAtDay: Int,
    val baselineTier: Int?, // starting level, self-reported or inferred; completed tiers remain separate (C5)
    val achievedTiers: Set<Int>,
    val lastAutoAdvanceDay: Int?,
    val streakDays: List<Int>,
    val streakAssumed: Int,
    val consecutiveBelow: Int,
    val lowerTargetSuggested: Boolean,
    val autoPaused: Boolean,
    val lastTrainedDay: Int?,
    val reentryResolvedDay: Int?,
    /** Kettlebell weight the current tier is earned with (null = bodyweight / not recorded yet). */
    val loadGrams: Int? = null,
    /** Stars kept from lighter kettlebells: grams -> stars earned at that weight. */
    val starsByLoad: Map<Int, Int> = emptyMap(),
    /** V02: sessions in a row rated "too easy" at this tier. */
    val consecutiveAbove: Int = 0,
    /** V02 / D7: a move on is suggested (R7.2-T06: after one "too easy"); it only changes when the user accepts. */
    val raiseSuggested: Boolean = false,
    /** R7.2-T06: the "too easy" session was under a Rep range / Custom rule (no levels): the move on is the next exercise. */
    val ruleAbove: Boolean = false,
    val targetRevision: Int = 0,
    /** Effective policy from the immutable v1 plan snapshot; absent for historical v0 evidence. */
    val effectivePolicySnapshot: ProgressionPolicy? = null,
    /** Highest higher tier established by complete actual results, separate from self-assessment estimates. */
    val demonstratedTier: Int? = null,
    /** Personal-target revision under which [demonstratedTier] was established. */
    val demonstratedTargetRevision: Int? = null,
    /** W2: after a session fell short, the per-set target for the next one is the lowest logged value; it builds back up to the level's own target. Applies to level [reducedTargetTier] only. */
    val reducedTarget: Int? = null,
    val reducedTargetTier: Int? = null,
    /** W2: at level 5 of a route with no next exercise, the automatically raised level-5 target (+1 rep / +5 s after each qualifying streak); null = the level's own target. */
    val topTarget: Int? = null,
    /** How a session last raised the level (read by the end screen); null until one has. */
    val levelUpBy: LevelUpBy? = null,
    /**
     * 9.4 F2: the target T of the last session that missed (some set below the level's own target, or below the lowered target in force) and was the
     * first miss in a row at T; null = no miss pending. A second miss at the same T steps the target down one rep (5 s); any other session clears it.
     * Applies to level [missedTargetTier] only. While set, the planner prescribes T itself, without the in-level ramp ("next time T again").
     */
    val missedTarget: Int? = null,
    val missedTargetTier: Int? = null,
    /**
     * 9.4 F8: stars credited to the levels below a level the engine raised the exercise to (three good sessions, or typed reps that met it): `tier - 1` at that moment.
     * It only ever grows (a re-entry or an easier level keeps the stars) and is cleared by a dated hand edit and by a heavier kettlebell, which restart the exercise.
     */
    val starsFloor: Int = 0,
    /** 9.4 F4: the highest level this exercise has ever been at (start level, hand edits and engine moves included). 0 = unknown (a snapshot built by hand). Lets the end screen say "Level N again". */
    val highestTierReached: Int = 0,
    /**
     * 9.4 F4: the day of the last re-entry: a session done one level below after a break of [REENTRY_DAYS] or more (applied by the engine like a [UserAction.ReentryChoice]),
     * or the choice itself. The end screen says "back after a break" for the session whose day equals this. Null = never.
     */
    val backFromBreakDay: Int? = null,
    /** 9.6 D2: active per-set rep target for SLOW_STEP exercises (null for STANDARD exercises or until initialized). */
    val workingTarget: Int? = null,
    /** 9.6 D3: clean sessions completed at the current [reducedTarget] before stepping +1 rep / +5 s (STANDARD exercises). */
    val rebuildCleanCount: Int = 0,
    /** 9.7 P4-02: explicit logged value from the first-session finding set (recomputed from history, never persisted). */
    val findingResultValue: Int? = null,
) {
    /** Highest consecutive achieved tier counted from the tier the variation was started at; levels below an engine-reached level count too ([starsFloor], 9.4 F8). */
    fun earnedStars(): Int {
        val start = baselineTier ?: 1
        var t = start
        while (t in achievedTiers) t++
        // D8 / R26: levels below the one you start at count as stars too (one kind of star, earned or assumed).
        return maxOf(t - 1, starsFloor)
    }
}

/** [easierVariationId] at [easierAcceptedTier] is the easier prescription (W2: chosen automatically after discomfort); [steps] counts how often discomfort stepped it down. */
data class FamilyHold(val familyId: String, val sinceDay: Int, val easierAcceptedTier: Int?, val easierVariationId: String?, val steps: Int = 0)

data class ProgressEvent(val day: Int, val variationId: String, val message: String)

data class ProgressSnapshot(
    val variations: Map<String, VariationProgress>,
    /** familyId -> variation the user currently trains in that family (moves on successor transitions). */
    val activeInFamily: Map<String, String>,
    val holds: Map<String, FamilyHold>,
    val events: List<ProgressEvent>,
    /** Distinct workouts with completed work in a family, rebuilt from evidence rather than stored counters. */
    val familyWorkoutCounts: Map<String, Int> = emptyMap(),
    /** Distinct workouts completed in a route, including explicitly approved cross-family alternatives. */
    val routeWorkoutCounts: Map<String, Int> = emptyMap(),
    /** 9.6 D1: latest epoch day with completed work on any exercise across all history (null if never trained). */
    val lastAnyWorkoutDay: Int? = null,
    /** 9.6 D5: chronological completed workout ordinal (1..K) when each variation was last trained. */
    val lastSessionOrdByVariation: Map<String, Int> = emptyMap(),
    /** 9.6 D9: personal pace factors calibrated from the last 10 completed workouts (>= 10 min). */
    val sessionPace: app.calisthenics.domain.planner.SessionPace = app.calisthenics.domain.planner.SessionPace.DEFAULT,
) {
    fun tierFor(variationId: String): Int? = variations[variationId]?.tier
    fun holdFor(familyId: String): FamilyHold? = holds[familyId]

    /**
     * 9.6 D1 (Option A): lower by one level only when there has been no completed workout of any kind
     * for >= [GLOBAL_BREAK_DAYS]. Only drops when the exercise is above level 1.
     */
    fun reentryNeeded(variationId: String, nowDay: Int, catalog: Catalog? = null, routeId: String? = null): Int? {
        val p = variations[variationId] ?: return null
        if (p.tier <= 1) return null
        val lastWorkout = lastAnyWorkoutDay ?: return null
        val lastDay = maxOf(lastWorkout, p.reentryResolvedDay ?: lastWorkout)
        return if (nowDay - lastDay >= GLOBAL_BREAK_DAYS) p.tier - 1 else null
    }
}

/** Tracks the latest completed workout day strictly before each (day, sessionId) workout in chronological order. */
private fun priorGlobalWorkoutDays(evidence: List<SessionEvidence>): Map<Pair<Int, String>, Int?> {
    val priorBySession = mutableMapOf<Pair<Int, String>, Int?>()
    var lastDay: Int? = null
    val workouts = evidence.sortedWith(compareBy({ it.day }, { it.recordedAtEpochMs }, { it.sessionId }))
        .groupBy { it.day to it.sessionId }
    for ((key, workout) in workouts) {
        priorBySession[key] = lastDay
        if (workout.any { it.completedWorkBlocks > 0 }) {
            lastDay = maxOf(lastDay ?: key.first, key.first)
        }
    }
    return priorBySession
}

class ProgressionEngine(private val catalog: Catalog) {

    private fun policy(vid: String): ProgressionPolicy? = catalog.policyForVariation(vid)
    private fun isSlowStep(vid: String, pol: ProgressionPolicy? = null): Boolean {
        val catPol = policy(vid)
        val effective = pol ?: catPol
        val pace = catPol?.pace ?: effective?.pace ?: ProgressionPace.STANDARD
        return pace == ProgressionPace.SLOW_STEP && effective?.tiers?.firstOrNull()?.target?.type == TargetType.REPS
    }
    private fun cappedTierTarget(pol: ProgressionPolicy, tier: Int): Int =
        app.calisthenics.domain.planner.cappedTarget(pol.tier(tier.coerceIn(1, 5)).target, pol).value
    private fun milestoneTierFor(pol: ProgressionPolicy, targetValue: Int): Int =
        (pol.tiers.filter { app.calisthenics.domain.planner.cappedTarget(it.target, pol).value <= targetValue }.maxOfOrNull { it.index } ?: 1).coerceIn(1, 5)
    private fun slowStepReady(days: List<Int>): Boolean {
        val d = days.distinct().sorted()
        return d.size >= SLOW_STEP_SESSIONS && (0..d.size - SLOW_STEP_SESSIONS).any { d[it + SLOW_STEP_SESSIONS - 1] - d[it] < SLOW_STEP_WINDOW_DAYS }
    }
    private fun family(vid: String): String = catalog.variation(vid)?.familyId ?: vid
    private fun selectedRoute(vid: String, routeId: String? = null) = catalog.routeById(routeId)?.takeIf { vid in it.mainPath || it.members.any { m -> m.variationId == vid } }
        ?: catalog.mainRouteFor(vid)
    private fun isRotationAlternative(vid: String, routeId: String? = null): Boolean {
        val route = selectedRoute(vid, routeId)
        val member = route?.members?.firstOrNull { it.variationId == vid }
        if (member != null) return member.role != app.calisthenics.domain.model.ProgressionRole.MAIN
        if (route != null && vid in route.mainPath) return false
        return catalog.exerciseGroups.any { vid in it.alternativeVariationIds }
    }
    private fun mainFor(vid: String, routeId: String? = null): String {
        val route = selectedRoute(vid, routeId)
        val member = route?.members?.firstOrNull { it.variationId == vid }
        if (member != null) return member.atVariationId ?: vid
        if (route != null && vid in route.mainPath) return vid
        return catalog.exerciseGroups.firstOrNull { vid in it.alternativeVariationIds }?.mainVariationId ?: vid
    }
    private fun mainSuccessor(vid: String, routeId: String? = null): String? {
        val route = selectedRoute(vid, routeId)
        if (route != null) {
            val member = route.members.firstOrNull { it.variationId == vid }
            if (member != null && member.role != app.calisthenics.domain.model.ProgressionRole.MAIN) return null
            val anchor = catalog.routeAnchorFor(vid, route) ?: return null
            return route.mainPath.getOrNull(route.mainPath.indexOf(anchor) + 1)
        }
        return policy(vid)?.progressionSuccessors()?.firstOrNull()
    }

    /**
     * R8.1-T01 (F1): the route position follows the highest rung the person has trained, whether on the main step or on an alternate of
     * that rung (split squat after air squat, feet-elevated or diamond after standard). It never moves down; successor transitions still move it up.
     */
    private fun raiseActive(active: MutableMap<String, String>, familyId: String, vid: String, routeId: String?, trained: Boolean) {
        val main = mainFor(vid, routeId)
        val current = active[familyId]
        if (current == null) { active[familyId] = main; return }
        if (!trained || current == main) return
        val route = selectedRoute(vid, routeId) ?: return
        val from = route.mainPath.indexOf(current)
        val to = route.mainPath.indexOf(main)
        if (from >= 0 && to > from) active[familyId] = main
    }

    /** R8.1-T04 (F4): the other exercises of the same rung of the route: the main step and its same-rung alternates. */
    private fun rungMates(vid: String, routeId: String?): List<String> {
        val route = selectedRoute(vid, routeId)
        if (route != null) {
            val anchor = catalog.routeAnchorFor(vid, route) ?: return emptyList()
            return (listOf(anchor) + route.members.filter { it.role == app.calisthenics.domain.model.ProgressionRole.ALTERNATE && it.atVariationId == anchor }.map { it.variationId })
                .filter { it != vid }
        }
        val group = catalog.exerciseGroups.firstOrNull { vid == it.mainVariationId || vid in it.alternativeVariationIds } ?: return emptyList()
        return (listOf(group.mainVariationId) + group.alternativeVariationIds).filter { it != vid }
    }

    /** The qualifying days that count for [p]: its own and (for STANDARD exercises) the ones of its same-rung exercises since the level was enrolled or last advanced. */
    private fun pooledDays(p: VariationProgress, vars: Map<String, VariationProgress>, routeId: String?, strictLevelMatch: Boolean = false): List<Int> {
        val ownPolicy = p.effectivePolicySnapshot ?: policy(p.variationId)
        // 9.6 D2: SLOW_STEP exercises never pool qualifying sessions across exercises (e.g. chin-up does not count for pull-up).
        if (isSlowStep(p.variationId, ownPolicy)) return p.streakDays.distinct().sorted()
        val floor = maxOf(p.enrolledAtDay, (p.lastAutoAdvanceDay ?: Int.MIN_VALUE).let { if (it == Int.MIN_VALUE) it else it + 1 })
        val others = rungMates(p.variationId, routeId).flatMap { id ->
            val other = vars[id]
            val otherPolicy = other?.effectivePolicySnapshot ?: policy(id)
            if (isSlowStep(id, otherPolicy)) return@flatMap emptyList()
            val mine = ownPolicy?.tiers?.firstOrNull { it.index == p.tier }
            val theirs = otherPolicy?.tiers?.firstOrNull { it.index == p.tier }
            val compatible = mine != null && theirs != null && mine.target == theirs.target &&
                mine.minQualifyingBlocks == theirs.minQualifyingBlocks && ownPolicy?.tierProfile == otherPolicy?.tierProfile
            other?.takeIf { it.targetRevision == p.targetRevision && (!strictLevelMatch || (it.tier == p.tier && compatible)) }?.streakDays.orEmpty()
        }.filter { it >= floor }
        return (p.streakDays + others).distinct().sorted()
    }

    private fun seed(p: ProgressionPolicy) = SeedPolicy(
        variationId = p.variationId,
        version = p.version,
        tiers = p.tiers.map { SeedTier(it.index, it.target.value, it.workWindowSeconds, it.minRecoverySeconds) },
    )

    /**
     * [autoProgression] is the global D4 switch: with it off a session still counts as trained (last trained day, streak) but never
     * moves a level or switches to the successor exercise; only the owner's own actions (self-assessment, manual override, accepting a suggestion) do.
     */
    fun replay(evidence: List<SessionEvidence>, actions: List<UserAction>, autoProgression: Boolean = true): ProgressSnapshot {
        val vars = mutableMapOf<String, VariationProgress>()
        val active = mutableMapOf<String, String>()
        val holds = mutableMapOf<String, FamilyHold>()
        val events = mutableListOf<ProgressEvent>()
        val cleanAtTier = mutableMapOf<String, MutableSet<Int>>()
        val lastOutcomeAtTier = mutableMapOf<Pair<String, Int>, Boolean>() // true = miss, false = clean
        val priorGlobalDay = priorGlobalWorkoutDays(evidence)

        fun ensure(vid: String, day: Int, tier: Int = 1, baseline: Int? = null): VariationProgress =
            vars.getOrPut(vid) {
                VariationProgress(vid, family(vid), tier, day, baseline, emptySet(), null, emptyList(), 0, 0,
                    false, false, null, null)
            }

        // Timeline items: sessions at their day; late discomfort reports at the report day;
        // actions at their day. Stable order: day, then sessions before actions, then start time (D10) before session id.
        data class Item(val day: Int, val order: Int, val key: String, val run: () -> Unit)
        val items = mutableListOf<Item>()

        fun tsKey(ms: Long): String = ms.coerceAtLeast(0L).toString().padStart(16, '0')

        for (ev in evidence) items += Item(ev.day, 0, tsKey(ev.recordedAtEpochMs) + ":" + ev.sessionId + ":" + ev.variationId) {
            val vid = ev.variationId
            // 9.4 F1: evidence with no completed work (fully skipped or abandoned) creates no progress record; for an existing one it leaves "last trained" alone.
            if (ev.completedWorkBlocks == 0 && vid !in vars) return@Item
            // This is a planned starting estimate, not evidence of completed tiers, including when skipped.
            val inferred = ev.inferredStartTier?.takeIf { it == ev.prescribedTier }
            // Version 1 plans can only establish a higher current tier from explicit demonstrated results.
            // Keep an inferred starting estimate in baselineTier, but never promote an untracked variation
            // merely because its first plan selected a higher prescription.
            val initialTier = if (ev.progressionEvidenceVersion >= 1 && inferred == null) 1 else (ev.prescribedTier ?: 1)
            val isNew = vid !in vars
            val hadPriorCompletedSession = !isNew && vars[vid]?.lastTrainedDay != null
            var p = ensure(vid, ev.day, tier = initialTier, baseline = inferred)
            // 9.4 D8: the first real session creates the record; a start level above 1 counts the levels below it as stars
            if (isNew && initialTier > 1) p = p.copy(starsFloor = initialTier - 1)
            if (p.targetRevision != ev.targetRevision) {
                cleanAtTier.remove(vid)
                lastOutcomeAtTier.keys.removeAll { it.first == vid }
                p = p.copy(targetRevision = ev.targetRevision, streakDays = emptyList(), streakAssumed = 0, consecutiveAbove = 0, raiseSuggested = false,
                    demonstratedTier = null, demonstratedTargetRevision = null,
                    reducedTarget = null, reducedTargetTier = null, rebuildCleanCount = 0, workingTarget = null, topTarget = null, missedTarget = null, missedTargetTier = null)
            }
            if (ev.progressionEvidenceVersion >= 1 && ev.effectivePolicySnapshot != null) {
                p = p.copy(effectivePolicySnapshot = ev.effectivePolicySnapshot)
            }
            val activePol = p.effectivePolicySnapshot ?: policy(vid)
            val slowStep = activePol != null && isSlowStep(vid, activePol)
            if (slowStep && p.workingTarget == null) {
                p = p.copy(workingTarget = cappedTierTarget(activePol!!, p.tier))
            }
            // 9.4 F4 / 9.6 D1: a session from a plan built as a re-entry (carrying [SessionEvidence.reentryFromTier] == current level)
            // applies after a real global break of >= GLOBAL_BREAK_DAYS (keeps historical marked sessions deterministic).
            val priorDay = priorGlobalDay[ev.day to ev.sessionId]
            val lastBreakRef = priorDay?.let { maxOf(it, p.reentryResolvedDay ?: it) }
            if (ev.completedWorkBlocks > 0 && !ev.discomfort && ev.ruleMet == null && ev.prescribedTier != null && p.tier > 1 &&
                ev.reentryFromTier == p.tier && ev.prescribedTier == p.tier - 1 &&
                lastBreakRef != null && ev.day - lastBreakRef >= GLOBAL_BREAK_DAYS && holds[p.familyId] == null) {
                val was = p.tier
                val reentryWorking = if (slowStep) cappedTierTarget(activePol!!, ev.prescribedTier) else null
                p = p.copy(tier = ev.prescribedTier, enrolledAtDay = ev.day, streakDays = emptyList(), streakAssumed = 0, reentryResolvedDay = ev.day, backFromBreakDay = ev.day,
                    consecutiveBelow = 0, lowerTargetSuggested = false, consecutiveAbove = 0, raiseSuggested = false,
                    reducedTarget = null, reducedTargetTier = null, rebuildCleanCount = 0, workingTarget = reentryWorking, topTarget = null, missedTarget = null, missedTargetTier = null)
                events += ProgressEvent(ev.day, vid, "Welcome back. You restart at level ${p.tier} (it was $was). Your stars are kept.")
            }
            if (ev.completedWorkBlocks > 0) p = p.copy(lastTrainedDay = maxOf(p.lastTrainedDay ?: ev.day, ev.day))
            val start = p
            raiseActive(active, p.familyId, vid, ev.progressionRouteId, ev.completedWorkBlocks > 0 && !ev.skippedOrPartial)
            var hold = holds[p.familyId]
            // W2 / 9.7 D3: a clean session at or above the easier prescription ends the hold; normal progression resumes from there, this session being the first one.
            if (hold != null && ev.variationId == hold.easierVariationId && ev.day > hold.sinceDay && ev.completedWorkBlocks > 0 && !ev.skippedOrPartial && !ev.discomfort &&
                (ev.prescribedTier == null || hold.easierAcceptedTier == null || ev.prescribedTier >= hold.easierAcceptedTier)) {
                holds.remove(p.familyId)
                val route = selectedRoute(vid, ev.progressionRouteId)
                if (!isRotationAlternative(vid, ev.progressionRouteId) && (route == null || vid in route.mainPath)) active[p.familyId] = vid
                p = p.copy(streakDays = emptyList(), streakAssumed = 0, consecutiveBelow = 0, lowerTargetSuggested = false)
                events += ProgressEvent(ev.day, vid, "Easier option done without discomfort. You now move up as usual from level ${p.tier} of ${catalog.variation(vid)?.name ?: vid}.")
                hold = null
            }
            val definition = catalog.personalTargets[vid]
            val staleDefinition = definition != null && ev.targetRevision != definition.revision &&
                definition.modifiedAtEpochMs > 0 && ev.recordedAtEpochMs >= definition.modifiedAtEpochMs
            // Kettlebell weight: levels are earned per weight (owner 2026-10-08).
            val load = ev.loadGrams
            val recorded = p.loadGrams
            var lighter = false
            var heavierTrackReset = false
            if (load != null) when {
                recorded == null -> p = p.copy(loadGrams = load)
                load > recorded -> {
                    heavierTrackReset = true
                    cleanAtTier.remove(vid)
                    lastOutcomeAtTier.keys.removeAll { it.first == vid }
                    val kept = p.earnedStars()
                    p = p.copy(tier = 1, baselineTier = null, achievedTiers = emptySet(), enrolledAtDay = ev.day,
                        lastAutoAdvanceDay = null, streakDays = emptyList(), streakAssumed = 0, consecutiveBelow = 0,
                        lowerTargetSuggested = false, loadGrams = load, starsFloor = 0, missedTarget = null, missedTargetTier = null,
                        reducedTarget = null, reducedTargetTier = null, rebuildCleanCount = 0,
                        workingTarget = if (slowStep) cappedTierTarget(activePol!!, 1) else null,
                        demonstratedTier = null, demonstratedTargetRevision = null,
                        starsByLoad = p.starsByLoad + (recorded to maxOf(kept, p.starsByLoad[recorded] ?: 0)))
                    events += ProgressEvent(ev.day, vid,
                        "Heavier kettlebell (${formatKg(load)} kg): ${catalog.variation(vid)?.name ?: vid} starts again at level 1. Your $kept stars at ${formatKg(recorded)} kg are kept.")
                }
                load < recorded -> lighter = true
            }
            val v1 = ev.progressionEvidenceVersion >= 1
            val legacyMatch = ev.legacyUnloggedLevelFive && ev.prescribedTier == null && p.tier == 5 && 5 in p.achievedTiers &&
                p.topTarget != null && ev.prescribedTargetValue != null && ev.prescribedTargetValue == p.topTarget
            val evEff = if (legacyMatch) {
                val minBlocks = activePol?.tiers?.firstOrNull { it.index == 5 }?.minQualifyingBlocks ?: ev.minQualifyingBlocks
                ev.copy(prescribedTier = 5, levelFiveEligible = true, minQualifyingBlocks = minBlocks)
            } else ev
            val unknownWeightOnTrack = v1 && recorded != null && load == null
            if (lighter) {
                events += ProgressEvent(ev.day, vid,
                    "Done with a lighter kettlebell (${formatKg(load!!)} kg instead of ${formatKg(recorded!!)} kg) — logged, but it does not count towards your next level.")
            } else {
                // A level the person chose by hand (the Preview level stepper) and then did as shown, without typing a number (the logger starts at the level's own target and DONE
                // sends nothing): it is a completed, not-below-target session at that level, so it counts like a typed result at the target. The planner never prescribes a level above the
                // current one by itself, except an inferred starting estimate, which stays no evidence (owner 2026-11-05, archer push-up).
                val chosenTier = ev.prescribedTier?.takeIf {
                    !ev.demonstratedQualifying && ev.demonstratedTier == null && ev.qualifying && ev.inferredStartTier == null && ev.ruleMet == null && it > p.tier && it <= 5
                }?.let { pt ->
                    val targetVal = ev.prescribedTargetValue
                    if (activePol != null && targetVal != null) minOf(pt, milestoneTierFor(activePol, targetVal)) else pt
                }?.takeIf { it > p.tier }
                val adoptedTier = if (ev.demonstratedQualifying && (ev.demonstratedTier ?: p.tier) > p.tier && (ev.demonstratedTier ?: 0) <= 5) ev.demonstratedTier else chosenTier
                val findingActive = !hadPriorCompletedSession && ev.findingLoggedValue != null &&
                    !ev.discomfort && !ev.skippedOrPartial && !ev.anyBelow && !ev.easierOverride &&
                    hold == null && !p.autoPaused && !heavierTrackReset && !unknownWeightOnTrack &&
                    !staleDefinition && activePol != null
                val foundLevel = if (findingActive) {
                    val margin = if (ev.findingIsHold) 5 else 1
                    val adjusted = ev.findingLoggedValue!! - margin
                    (activePol!!.tiers.filter { app.calisthenics.domain.planner.cappedTarget(it.target, activePol).value <= adjusted }
                        .maxOfOrNull { it.index } ?: 1).coerceIn(1, 4)
                } else null
                // If ALL sets explicitly demonstrated a higher level (not just the last finding set), let demonstratedTier win.
                val useFinding = findingActive && foundLevel != null &&
                    !(ev.demonstratedQualifying && (ev.demonstratedTier ?: 0) > foundLevel)
                val canAdopt = v1 && autoProgression && !unknownWeightOnTrack && !heavierTrackReset &&
                    !staleDefinition && hold == null && !p.autoPaused && adoptedTier != null && !useFinding
                if (useFinding && foundLevel!! > p.tier) {
                    val nextTarget = cappedTierTarget(activePol!!, foundLevel)
                    val unit = if (ev.findingIsHold) " s" else " reps"
                    p = p.copy(
                        tier = foundLevel,
                        baselineTier = maxOf(p.baselineTier ?: 1, foundLevel),
                        enrolledAtDay = ev.day,
                        streakDays = emptyList(),
                        streakAssumed = 0,
                        consecutiveBelow = 0,
                        lowerTargetSuggested = false,
                        consecutiveAbove = 0,
                        raiseSuggested = false,
                        ruleAbove = false,
                        reducedTarget = null, reducedTargetTier = null, rebuildCleanCount = 0,
                        workingTarget = if (slowStep) nextTarget else null,
                        topTarget = null, missedTarget = null, missedTargetTier = null,
                        starsFloor = maxOf(p.starsFloor, foundLevel - 1),
                        levelUpBy = null,
                        findingResultValue = ev.findingLoggedValue,
                    )
                    events += ProgressEvent(ev.day, vid,
                        "You did ${ev.findingLoggedValue}. We start you at level $foundLevel: $nextTarget$unit next time.")
                } else if (canAdopt) {
                    val adopted = adoptedTier!!
                    val adoptedWorking = if (slowStep) maxOf(cappedTierTarget(activePol!!, adopted), ev.prescribedTargetValue ?: 0) else null
                    p = p.copy(
                        tier = adopted,
                        baselineTier = maxOf(p.baselineTier ?: 1, adopted),
                        enrolledAtDay = ev.day,
                        streakDays = listOf(ev.day),
                        streakAssumed = 0,
                        consecutiveBelow = 0,
                        lowerTargetSuggested = false,
                        consecutiveAbove = 0,
                        raiseSuggested = false,
                        ruleAbove = false,
                        demonstratedTier = maxOf(p.demonstratedTier ?: 0, adopted),
                        demonstratedTargetRevision = ev.targetRevision,
                        reducedTarget = null, reducedTargetTier = null, rebuildCleanCount = 0,
                        workingTarget = adoptedWorking, topTarget = null, missedTarget = null, missedTargetTier = null,
                        starsFloor = maxOf(p.starsFloor, adopted - 1),
                        levelUpBy = LevelUpBy.DEMONSTRATED,
                    )
                    val need = if (slowStep) SLOW_STEP_SESSIONS else app.calisthenics.domain.LEVEL_UP_SESSIONS
                    events += ProgressEvent(ev.day, vid,
                        "You met the level $adopted targets, so level $adopted is now your level. 1 of $need good workouts toward the next step.")
                } else when {
                staleDefinition -> Unit
                unknownWeightOnTrack -> Unit
                // V21: Rep range / Custom rule: every set at the top of the range, in a row, moves you on to the next exercise (tier-free).
                ev.ruleMet != null -> {
                    if (ev.ruleMet && hold == null && !p.autoPaused) {
                        val days = (p.streakDays + ev.day).distinct().sorted()
                        p = p.copy(streakDays = days)
                        if (autoProgression && days.size >= ev.ruleSessions) p = moveOnByRule(p, ev.day, events, active, vars, ev.progressionRouteId)
                    } else if (!ev.ruleMet) p = p.copy(streakDays = emptyList(), streakAssumed = 0)
                }
                // 9.6 D2: SLOW_STEP exercises progress +1 rep after SLOW_STEP_SESSIONS clean sessions within SLOW_STEP_WINDOW_DAYS, with no ramp and no cross-exercise pooling.
                slowStep && hold == null && !p.autoPaused && !heavierTrackReset && !unknownWeightOnTrack &&
                    (evEff.prescribedTier != null || evEff.demonstratedQualifying) &&
                    evEff.completedWorkBlocks >= evEff.minQualifyingBlocks && !evEff.skippedOrPartial && !evEff.anyBelow && !evEff.discomfort && !evEff.easierOverride -> {
                    val pol = activePol!!
                    val curTarget = p.workingTarget ?: cappedTierTarget(pol, p.tier)
                    val ownTierVal = cappedTierTarget(pol, p.tier)
                    val demonstratedCurrent = evEff.demonstratedQualifying && (evEff.demonstratedTier ?: 0) >= p.tier && curTarget < ownTierVal
                    val sessionTarget = evEff.prescribedTargetValue ?: curTarget
                    when {
                        demonstratedCurrent -> {
                            p = p.copy(workingTarget = ownTierVal, streakDays = listOf(ev.day), streakAssumed = 0,
                                consecutiveBelow = 0, lowerTargetSuggested = false, missedTarget = null, missedTargetTier = null)
                        }
                        sessionTarget > curTarget && evEff.inferredStartTier == null -> {
                            // Clean session at a higher target than current workingTarget (e.g. stepped up in Preview or historical higher prescription).
                            val newTier = maxOf(p.tier, milestoneTierFor(pol, sessionTarget))
                            val earned = if (newTier > p.tier) (p.tier until newTier).toSet() else emptySet()
                            p = p.copy(
                                tier = newTier, workingTarget = sessionTarget,
                                enrolledAtDay = if (newTier > p.tier) ev.day else p.enrolledAtDay,
                                achievedTiers = p.achievedTiers + earned,
                                starsFloor = maxOf(p.starsFloor, newTier - 1),
                                streakDays = listOf(ev.day), streakAssumed = if (evEff.confirmedBlocks == 0) 1 else 0,
                                consecutiveBelow = 0, lowerTargetSuggested = false, missedTarget = null, missedTargetTier = null,
                            )
                        }
                        sessionTarget == curTarget -> {
                            val days = (p.streakDays + ev.day).distinct().sorted()
                            p = p.copy(workingTarget = curTarget, streakDays = days,
                                streakAssumed = p.streakAssumed + if (evEff.confirmedBlocks == 0) 1 else 0,
                                consecutiveBelow = 0, lowerTargetSuggested = false, missedTarget = null, missedTargetTier = null)
                            if (autoProgression && slowStepReady(days)) {
                                p = advanceSlowStep(p, pol, curTarget, ev.day, events, active, vars, ev.progressionRouteId,
                                    levelFiveCompletion = evEff.levelFiveEligible, demonstratedLevelFive = v1 && evEff.demonstratedTier == 5)
                            }
                        }
                        sessionTarget < curTarget && evEff.inferredStartTier == null && evEff.prescribedTier != null &&
                            p.tier !in p.achievedTiers && p.tier !in cleanAtTier[vid].orEmpty() && lastOutcomeAtTier[vid to p.tier] == true -> {
                            // 9.7 D5 / P2-01: a clean lower session moves the level down only when the current level was never completed cleanly AND its last session was a miss.
                            val newTier = milestoneTierFor(pol, sessionTarget)
                            p = p.copy(
                                tier = newTier, workingTarget = sessionTarget,
                                enrolledAtDay = if (newTier != p.tier) ev.day else p.enrolledAtDay,
                                streakDays = listOf(ev.day), streakAssumed = if (ev.confirmedBlocks == 0) 1 else 0,
                                consecutiveBelow = 0, lowerTargetSuggested = false, missedTarget = null, missedTargetTier = null,
                                reducedTarget = null, reducedTargetTier = null, rebuildCleanCount = 0,
                            )
                            events += ProgressEvent(ev.day, vid, "Clean session at level $newTier ($sessionTarget reps). Continuing from here; your stars are kept.")
                        }
                        else -> Unit // clean session without an explicit lower prescription does not change workingTarget
                    }
                }
                !slowStep && (if (v1) {
                    (evEff.qualifying && evEff.prescribedTier == p.tier) || (evEff.demonstratedQualifying && evEff.demonstratedTier != null && evEff.demonstratedTier >= p.tier)
                } else {
                    evEff.qualifying && (evEff.prescribedTier == p.tier || (evEff.levelFiveEligible && evEff.prescribedTier == 5))
                }) && hold == null && !p.autoPaused && (!v1 || (!heavierTrackReset && !unknownWeightOnTrack)) -> {
                    // Above-threshold evidence trains level 5, with the normal multi-session gate.
                    // It cannot reuse a lower-tier streak or create a sixth level.
                    if (!v1 && autoProgression && evEff.levelFiveEligible && evEff.prescribedTier == 5 && p.tier < 5) p = p.copy(tier = 5, enrolledAtDay = ev.day, streakDays = emptyList(), streakAssumed = 0)
                    val days = (p.streakDays + ev.day).distinct().sorted()
                    p = p.copy(streakDays = days, streakAssumed = p.streakAssumed + if (evEff.confirmedBlocks == 0) 1 else 0,
                        consecutiveBelow = 0, lowerTargetSuggested = false)
                    if (autoProgression) {
                        // R8.1-T04 (F4): the same session also counts for the exercises of the same rung (feet-elevated and diamond count together).
                        // Everything is evaluated on the same snapshot, so one exercise's advance does not take the days away from the other.
                        vars[vid] = p
                        val snapshot = vars.toMap()
                        val mates = rungMates(vid, ev.progressionRouteId).mapNotNull { mate ->
                            val m = snapshot[mate]?.takeIf { !isSlowStep(mate, it.effectivePolicySnapshot) && !it.autoPaused && holds[it.familyId] == null && it.targetRevision == p.targetRevision && (!v1 || it.tier == p.tier) && (!evEff.levelFiveEligible || it.tier == 5) } ?: return@mapNotNull null
                            mate to tryAdvance(m, ev.day, events, active, snapshot, ev.progressionRouteId, pooledDays(m, snapshot, ev.progressionRouteId, strictLevelMatch = v1))
                        }
                        p = tryAdvance(p, ev.day, events, active, snapshot, ev.progressionRouteId,
                            pooledDays(p, snapshot, ev.progressionRouteId, strictLevelMatch = v1),
                            levelFiveCompletion = evEff.levelFiveEligible,
                            demonstratedLevelFive = v1 && evEff.demonstratedTier == 5)
                        mates.forEach { (k, v) -> vars[k] = v }
                    }
                }
                !slowStep && v1 && ev.reentryFromTier == null && ev.qualifying && ev.prescribedTier != null && ev.prescribedTier < p.tier &&
                    p.tier !in p.achievedTiers && p.tier !in cleanAtTier[vid].orEmpty() && lastOutcomeAtTier[vid to p.tier] == true &&
                    ev.inferredStartTier == null && ev.ruleMet == null && hold == null && !p.autoPaused && (!heavierTrackReset && !unknownWeightOnTrack) -> {
                    // 9.7 D5 / P2-01: a clean lower session moves the level down only when the current level was never completed cleanly AND its last session was a miss.
                    val lowerTier = activePol?.let { pol ->
                        ev.prescribedTargetValue?.let { minOf(ev.prescribedTier, milestoneTierFor(pol, it)) } ?: ev.prescribedTier
                    } ?: ev.prescribedTier
                    val lower = lowerTier.coerceIn(1, p.tier)
                    if (lower < p.tier) {
                        p = p.copy(
                            tier = lower, enrolledAtDay = ev.day, streakDays = listOf(ev.day),
                            streakAssumed = if (ev.confirmedBlocks == 0) 1 else 0,
                            consecutiveBelow = 0, lowerTargetSuggested = false,
                            consecutiveAbove = 0, raiseSuggested = false,
                            reducedTarget = null, reducedTargetTier = null, rebuildCleanCount = 0,
                            topTarget = null, missedTarget = null, missedTargetTier = null,
                        )
                        events += ProgressEvent(ev.day, vid, "Clean session at level $lower. Continuing from here; your stars are kept.")
                    }
                }
                ev.anyBelow && !ev.discomfort -> {
                    // R8.1-T04 (F4): a session below target is simply not a qualifying one; it no longer wipes the qualifying sessions already inside the window
                    val below = p.consecutiveBelow + 1
                    p = p.copy(consecutiveBelow = below)
                    if (below >= BELOW_SUGGEST_AFTER && !p.lowerTargetSuggested && p.tier > 1) {
                        p = p.copy(lowerTargetSuggested = true)
                        events += ProgressEvent(ev.day, vid, "Below target twice in a row. An easier level (level ${p.tier - 1}) is suggested. Nothing changes unless you accept.")
                    } else {
                        events += ProgressEvent(ev.day, vid, "Below target today. You stay at level ${p.tier} and build up again.")
                    }
                }
                ev.skippedOrPartial || ev.easierOverride -> Unit   // R8.1-T04 (F4): not qualifying, not a reset
                else -> Unit
            }
                if (findingActive) p = p.copy(findingResultValue = ev.findingLoggedValue)
            }
            if (v1 && autoProgression && ev.demonstratedQualifying && !staleDefinition && !heavierTrackReset &&
                !unknownWeightOnTrack && !lighter && hold == null && !p.autoPaused) {
                val demonstrated = ev.demonstratedTier!!
                p = p.copy(
                    demonstratedTier = maxOf(p.demonstratedTier ?: 0, demonstrated),
                    demonstratedTargetRevision = ev.targetRevision,
                )
            }
            // 9.6 D3: missed-set rule for ALL exercises (both SLOW_STEP and STANDARD).
            // Small miss (one set short by 1 rep / 5 s): holds target once, 2nd consecutive steps down -1 (-5 s) floored at previous level.
            // Larger miss: next target = floor(mean of sets) clamped to [stepUp, target - stepUp] (holds rounded down to 5 s).
            // Rebuilding requires REBUILD_CONFIRM_SESSIONS (2) clean sessions before +1 rep / +5 s.
            if (ev.ruleMet == null && !ev.discomfort && !staleDefinition && !lighter && !unknownWeightOnTrack && !heavierTrackReset) {
                val pol = p.effectivePolicySnapshot ?: policy(vid)
                val levelTarget = pol?.tiers?.firstOrNull { it.index == p.tier }?.target
                val own = if (levelTarget != null) app.calisthenics.domain.planner.cappedTarget(levelTarget, pol).value else null
                val isHold = levelTarget?.type == TargetType.HOLD_SECONDS
                val stepUp = if (isHold) 5 else 1
                val unit = if (isHold) " s" else " reps"
                val topInForce = p.tier == 5 && (p.topTarget ?: 0) > 0
                fun clampAvg(raw: Int, cap: Int): Int {
                    val hi = (cap - stepUp).coerceAtLeast(stepUp)
                    val clamped = raw.coerceIn(stepUp, hi)
                    return if (isHold) (clamped / 5 * 5).coerceAtLeast(5) else clamped
                }
                fun lowerStandardToTarget(newTarget: Int, fromTarget: Int) {
                    val computedTier = if (pol != null) milestoneTierFor(pol, newTarget) else p.tier
                    // Never promote on a miss (e.g. tried a higher level in Preview and fell short).
                    if (computedTier > p.tier) {
                        p = p.copy(reducedTarget = null, reducedTargetTier = null, rebuildCleanCount = 0, missedTarget = own, missedTargetTier = p.tier)
                        if (own != null) events += ProgressEvent(ev.day, vid, "Below target today. You stay at level ${p.tier} ($own$unit).")
                        return
                    }
                    val newTier = computedTier
                    val newOwn = if (pol != null) cappedTierTarget(pol, newTier) else own
                    val nextRed = if (newOwn == null || newTarget == newOwn || newTier == 5) null else newTarget
                    val changedTier = newTier != p.tier
                    p = p.copy(
                        tier = newTier,
                        enrolledAtDay = if (changedTier) ev.day else p.enrolledAtDay,
                        streakDays = if (changedTier) emptyList() else p.streakDays,
                        streakAssumed = if (changedTier) 0 else p.streakAssumed,
                        reducedTarget = nextRed,
                        reducedTargetTier = if (nextRed != null) newTier else null,
                        rebuildCleanCount = 0,
                        topTarget = null,
                        missedTarget = null,
                        missedTargetTier = null,
                    )
                    if (changedTier) {
                        events += ProgressEvent(ev.day, vid, "Moved to level $newTier ($newTarget$unit) to match today. Your stars are kept.")
                    } else {
                        events += ProgressEvent(ev.day, vid, "Next time: $newTarget$unit · $REBUILD_CONFIRM_SESSIONS good sessions, then ${newTarget + stepUp}$unit.")
                    }
                }
                fun lowerSlowStepToTarget(newTarget: Int, msg: String) {
                    val computedTier = milestoneTierFor(pol!!, newTarget)
                    if (computedTier > p.tier) {
                        val stayTarget = cappedTierTarget(pol, p.tier)
                        p = p.copy(workingTarget = stayTarget, reducedTarget = null, reducedTargetTier = null, rebuildCleanCount = 0, missedTarget = null, missedTargetTier = null)
                        events += ProgressEvent(ev.day, vid, "Below target today. You stay at level ${p.tier} ($stayTarget reps).")
                        return
                    }
                    val newTier = computedTier
                    val changedTier = newTier != p.tier
                    p = p.copy(
                        tier = newTier,
                        workingTarget = newTarget,
                        enrolledAtDay = if (changedTier) ev.day else p.enrolledAtDay,
                        streakDays = emptyList(),
                        streakAssumed = 0,
                        reducedTarget = null,
                        reducedTargetTier = null,
                        rebuildCleanCount = 0,
                        topTarget = null,
                        missedTarget = null,
                        missedTargetTier = null,
                    )
                    events += ProgressEvent(ev.day, vid, if (changedTier) "Moved to level $newTier ($newTarget reps) to match today. Your stars are kept." else msg)
                }
                when {
                    p.tier != start.tier -> p = p.copy(reducedTarget = null, reducedTargetTier = null, rebuildCleanCount = 0, missedTarget = null, missedTargetTier = null)
                    slowStep && pol != null && ev.shortfallValue != null &&
                        (evEff.prescribedTier == null || evEff.prescribedTier >= p.tier || evEff.prescribedTargetValue == p.workingTarget) -> {
                        val curWorking = p.workingTarget ?: own ?: 1
                        val sessionTarget = ev.prescribedTargetValue ?: curWorking
                        val smallMiss = if (ev.shortfallAvg != null) ev.shortfallSmallMiss else (sessionTarget - ev.shortfallValue) <= 1
                        if (smallMiss) {
                            if (sessionTarget == curWorking) {
                                val again = p.missedTarget == curWorking && p.missedTargetTier == p.tier
                                if (again) {
                                    val next = (curWorking - 1).coerceAtLeast(1)
                                    if (next < curWorking) {
                                        lowerSlowStepToTarget(next, "Below $curWorking reps twice in a row. Next time: $next reps · $SLOW_STEP_SESSIONS good sessions, then ${next + 1}.")
                                    } else {
                                        p = p.copy(workingTarget = curWorking, missedTarget = curWorking, missedTargetTier = p.tier)
                                        events += ProgressEvent(ev.day, vid, "Below $curWorking reps again. That is as low as this level goes: your target next time stays $curWorking reps.")
                                    }
                                } else {
                                    p = p.copy(workingTarget = curWorking, missedTarget = curWorking, missedTargetTier = p.tier)
                                    events += ProgressEvent(ev.day, vid, "A set was below $curWorking reps. Your target next time is $curWorking reps again.")
                                }
                            } else {
                                p = p.copy(workingTarget = curWorking)
                            }
                        } else {
                            val avg = clampAvg(ev.shortfallAvg ?: ev.shortfallValue, sessionTarget)
                            lowerSlowStepToTarget(avg, "Next time: $avg reps · $SLOW_STEP_SESSIONS good sessions, then ${avg + 1}.")
                        }
                    }
                    !slowStep && ev.shortfallValue != null && own != null && evEff.prescribedTier == p.tier && topInForce -> {
                        val topT = p.topTarget!!
                        val smallMiss = if (ev.shortfallAvg != null) ev.shortfallSmallMiss else (topT - ev.shortfallValue) <= stepUp
                        if (smallMiss) {
                            val again = p.missedTarget == topT && p.missedTargetTier == p.tier
                            if (again) {
                                val next = maxOf(topT - stepUp, own)
                                p = p.copy(topTarget = next.takeIf { it > own }, missedTarget = null, missedTargetTier = null)
                                events += ProgressEvent(ev.day, vid, "Below $topT$unit twice in a row. Your level 5 target next time is $next$unit.")
                            } else {
                                p = p.copy(missedTarget = topT, missedTargetTier = p.tier)
                                events += ProgressEvent(ev.day, vid, "A set was below $topT$unit. Your target next time is $topT$unit again.")
                            }
                        } else {
                            val avg = clampAvg(ev.shortfallAvg ?: ev.shortfallValue, topT)
                            if (avg < own) {
                                lowerStandardToTarget(avg, topT)
                            } else {
                                p = p.copy(topTarget = avg.takeIf { it > own }, missedTarget = null, missedTargetTier = null)
                                events += ProgressEvent(ev.day, vid, "Your level 5 target next time is $avg$unit.")
                            }
                        }
                    }
                    !slowStep && ev.shortfallValue != null && own != null && evEff.prescribedTier == p.tier -> {
                        val inForce = if (p.reducedTarget != null && p.reducedTargetTier == p.tier) p.reducedTarget!! else own
                        val sessionTarget = ev.prescribedTargetValue ?: inForce
                        val smallMiss = if (ev.shortfallAvg != null) ev.shortfallSmallMiss else (sessionTarget - ev.shortfallValue) <= stepUp
                        if (smallMiss) {
                            val holdT = minOf(sessionTarget, inForce)
                            val again = p.missedTarget == holdT && p.missedTargetTier == p.tier
                            if (again) {
                                val next = (holdT - stepUp).coerceAtLeast(stepUp)
                                if (next < holdT) {
                                    lowerStandardToTarget(next, holdT)
                                } else {
                                    p = p.copy(missedTarget = holdT, missedTargetTier = p.tier)
                                    events += ProgressEvent(ev.day, vid, "Below $holdT$unit again. That is as low as this level goes: your target next time stays $holdT$unit.")
                                }
                            } else {
                                p = p.copy(missedTarget = holdT, missedTargetTier = p.tier)
                                events += ProgressEvent(ev.day, vid, "A set was below $holdT$unit. Your target next time is $holdT$unit again. Missing it a second time in a row lowers it by $stepUp${if (stepUp == 1) " rep" else " s"}.")
                            }
                        } else {
                            val avg = clampAvg(ev.shortfallAvg ?: ev.shortfallValue, sessionTarget)
                            if (avg < own) {
                                lowerStandardToTarget(avg, sessionTarget)
                            } else if (avg < inForce) {
                                lowerStandardToTarget(avg, inForce)
                            } else {
                                // Missed a ramped target above `own`, but average still >= own: keep level's own target without ramp.
                                p = p.copy(missedTarget = own, missedTargetTier = p.tier)
                                events += ProgressEvent(ev.day, vid, "A set was below $sessionTarget$unit. Your target next time is $own$unit.")
                            }
                        }
                    }
                    !slowStep && p.reducedTarget != null && p.reducedTargetTier == p.tier && evEff.shortfallValue == null && evEff.completedWorkBlocks > 0 && !evEff.skippedOrPartial && evEff.prescribedTier == p.tier -> {
                        val demonstrated = ev.demonstratedQualifying && (ev.demonstratedTier ?: 0) >= p.tier
                        if (demonstrated && own != null && p.reducedTarget!! < own) {
                            p = p.copy(reducedTarget = null, reducedTargetTier = null, rebuildCleanCount = 0, consecutiveBelow = 0, lowerTargetSuggested = false)
                        } else {
                            val cleans = p.rebuildCleanCount + 1
                            if (cleans >= REBUILD_CONFIRM_SESSIONS) {
                                val curR = p.reducedTarget!!
                                val next = curR + stepUp
                                val nextOwn = pol?.tiers?.firstOrNull { it.index == p.tier + 1 }?.target?.let { app.calisthenics.domain.planner.cappedTarget(it, pol).value }
                                p = when {
                                    own != null && curR < own && next >= own ->
                                        p.copy(reducedTarget = null, reducedTargetTier = null, rebuildCleanCount = 0, consecutiveBelow = 0, lowerTargetSuggested = false)
                                    own != null && curR > own && nextOwn != null && next >= nextOwn ->
                                        p.copy(tier = p.tier + 1, achievedTiers = p.achievedTiers + p.tier, enrolledAtDay = ev.day, streakDays = emptyList(), streakAssumed = 0,
                                            reducedTarget = null, reducedTargetTier = null, rebuildCleanCount = 0, consecutiveBelow = 0, lowerTargetSuggested = false)
                                    else ->
                                        p.copy(reducedTarget = next, rebuildCleanCount = 0, consecutiveBelow = 0, lowerTargetSuggested = false)
                                }
                            } else {
                                p = p.copy(rebuildCleanCount = cleans, consecutiveBelow = 0, lowerTargetSuggested = false)
                            }
                        }
                    }
                }
                // 9.4 F2: a session with work and no miss ends a pending first miss ("in a row")
                if (ev.shortfallValue == null && ev.completedWorkBlocks > 0 && p.missedTarget != null) p = p.copy(missedTarget = null, missedTargetTier = null)
                // 9.4 F2: "in a row": a session with completed work, no shortfall, no below-target rating and no discomfort ends the run of misses
                if (ev.shortfallValue == null && ev.completedWorkBlocks > 0 && !ev.anyBelow && p.consecutiveBelow > 0) p = p.copy(consecutiveBelow = 0)
            }
            // V02 / D7, R7.2-T06 (F7, O1): "too easy" (once is enough) suggests a move on; the tier itself never changes here. What the move is (two levels, or the next exercise) is decided in [suggest].
            val byRule = ev.ruleMet != null
            val tooEasy = !staleDefinition && evEff.anyAbove && (byRule || evEff.prescribedTier == start.tier) && !evEff.anyBelow && !evEff.discomfort && !evEff.skippedOrPartial && !lighter
            val above = if (tooEasy && p.tier == start.tier) p.consecutiveAbove + 1 else 0
            val suggest = above >= ABOVE_SUGGEST_AFTER && !p.raiseSuggested && p.tier == start.tier
            p = p.copy(consecutiveAbove = above, raiseSuggested = if (p.tier != start.tier) false else p.raiseSuggested || suggest, ruleAbove = if (above > 0) byRule else false)
            if (suggest) events += ProgressEvent(ev.day, vid, "You marked this too easy. A step up is suggested. Nothing changes unless you accept.")
            // 9.7 P2-01: track per-level clean completions and last outcome so easier clean sessions never take away achieved or previously-clean levels.
            if (evEff.completedWorkBlocks > 0 && !evEff.skippedOrPartial && !evEff.discomfort && !staleDefinition && !lighter && !unknownWeightOnTrack && !heavierTrackReset && evEff.ruleMet == null) {
                val isMiss = evEff.anyBelow || evEff.shortfallValue != null
                if (isMiss) {
                    val missTier = evEff.prescribedTier ?: start.tier
                    lastOutcomeAtTier[vid to missTier] = true
                } else if (!evEff.easierOverride && evEff.completedWorkBlocks >= evEff.minQualifyingBlocks) {
                    val startWorking = start.workingTarget ?: activePol?.let { cappedTierTarget(it, start.tier) }
                    val cleanTier = if (slowStep && evEff.prescribedTargetValue != null && startWorking != null && evEff.prescribedTargetValue < startWorking) {
                        evEff.prescribedTier
                    } else {
                        evEff.prescribedTier ?: start.tier
                    }
                    if (cleanTier != null) {
                        cleanAtTier.getOrPut(vid) { mutableSetOf() }.add(cleanTier)
                        lastOutcomeAtTier[vid to cleanTier] = false
                    }
                }
            }
            vars[vid] = p
        }
        for (ev in evidence.filter { it.discomfort }) {
            val reportDay = ev.discomfortReportedDay ?: ev.day
            items += Item(reportDay, 1, "d:" + tsKey(ev.recordedAtEpochMs) + ":" + ev.sessionId + ":" + ev.variationId) {
                val fam = family(ev.variationId)
                val cur = vars[ev.variationId]
                // W2 (owner): discomfort automatically steps the prescription one level easier (never harder), without anything to accept.
                // Repeated discomfort steps down again; a clean session on the easier prescription ends the hold (see the session items).
                val base = minOf(ev.prescribedTier ?: cur?.tier ?: 1, cur?.tier ?: Int.MAX_VALUE)
                val step = easierStep(catalog, ev.variationId, base, ev.progressionRouteId)
                val target = vars[step.variationId] ?: ensure(step.variationId, reportDay, step.tier)
                val tier = if (step.variationId == ev.variationId) step.tier else minOf(target.tier, step.tier)
                val stepPol = target.effectivePolicySnapshot ?: policy(step.variationId)
                val stepWorking = if (stepPol != null && isSlowStep(step.variationId, stepPol)) cappedTierTarget(stepPol, tier) else null
                vars[step.variationId] = target.copy(tier = tier, enrolledAtDay = reportDay, streakDays = emptyList(), streakAssumed = 0, consecutiveBelow = 0,
                    lowerTargetSuggested = false, consecutiveAbove = 0, raiseSuggested = false, reducedTarget = null, reducedTargetTier = null, rebuildCleanCount = 0,
                    workingTarget = stepWorking, topTarget = null, missedTarget = null, missedTargetTier = null)
                val before = holds[fam]
                holds[fam] = FamilyHold(fam, reportDay, tier, step.variationId, (before?.steps ?: 0) + 1)
                val name = catalog.variation(step.variationId)?.name ?: step.variationId
                events += ProgressEvent(reportDay, ev.variationId,
                    "You reported discomfort. The next workouts use an easier option ($name, level $tier). Once you finish it without discomfort, you move up as usual.")
                if (step.variationId != ev.variationId) vars[ev.variationId]?.let { vars[ev.variationId] = it.copy(streakDays = emptyList(), streakAssumed = 0) }
            }
        }
        // A dated hand edit of a level (SelfAssessment) is applied BEFORE the sessions of its own day: the person raises the level and then trains, so that day's
        // session is the first good session at the new level (it used to run first and the edit's restart wiped it). Every other action still follows the sessions of its day.
        for ((i, a) in actions.withIndex()) items += Item(a.day, if (a is UserAction.SelfAssessment && a.day > 0) -1 else 2, "a" + i.toString().padStart(6, '0')) {
            fun slowWorkingFor(vid: String, tier: Int): Int? {
                val pol = policy(vid) ?: return null
                return if (isSlowStep(vid, pol)) cappedTierTarget(pol, tier) else null
            }
            when (a) {
                is UserAction.SelfAssessment -> {
                    // W2: a dated (day > 0) hand edit / questionnaire answer restarts this exercise from its day: earlier evidence neither raises it above the answer nor leaves stale streaks or suggestions.
                    if (a.day > 0) {
                        cleanAtTier.remove(a.variationId)
                        lastOutcomeAtTier.keys.removeAll { it.first == a.variationId }
                        vars[a.variationId]?.let { old -> vars[a.variationId] = old.copy(achievedTiers = emptySet(), lastAutoAdvanceDay = null, streakDays = emptyList(), streakAssumed = 0,
                        consecutiveBelow = 0, lowerTargetSuggested = false, consecutiveAbove = 0, raiseSuggested = false, ruleAbove = false, demonstratedTier = null,
                        demonstratedTargetRevision = null, reducedTarget = null, reducedTargetTier = null, rebuildCleanCount = 0, workingTarget = null, topTarget = null, autoPaused = false, missedTarget = null, missedTargetTier = null, starsFloor = 0) }
                    }
                    val top = policy(a.variationId)?.tiers?.maxOfOrNull { it.index } ?: 5
                    if (a.tier > top) {
                        // R7-T04 (B1): above the top step: the top step is achieved too (five stars) and the successor is active at level 1
                        val p = ensure(a.variationId, a.day, top, top)
                        vars[a.variationId] = p.copy(tier = top, baselineTier = top, enrolledAtDay = a.day, achievedTiers = (1..top).toSet(), workingTarget = slowWorkingFor(a.variationId, top))
                        raiseActive(active, p.familyId, a.variationId, null, true)
                        val next = if (isRotationAlternative(a.variationId)) null else mainSuccessor(a.variationId)?.takeIf { catalog.variation(it) != null && prerequisitesMet(it, vars) }
                        if (next != null) {
                            if (!vars.containsKey(next)) vars[next] = VariationProgress(next, family(next), 1, a.day, null, emptySet(), null, emptyList(), 0, 0, false, false, null, null, workingTarget = slowWorkingFor(next, 1))
                            active[p.familyId] = next
                        }
                    } else if (a.achievedUpTo > 0) {
                        // R7-T11 (D5): set by hand: levels 1..achievedUpTo are done, [tier] is the one trained next
                        val p = ensure(a.variationId, a.day, a.tier, 1)
                        vars[a.variationId] = p.copy(tier = a.tier, baselineTier = 1, enrolledAtDay = a.day, achievedTiers = (1..a.achievedUpTo).toSet(), workingTarget = slowWorkingFor(a.variationId, a.tier))
                        raiseActive(active, p.familyId, a.variationId, null, true)
                    } else {
                        val p = ensure(a.variationId, a.day, a.tier, a.tier)
                        vars[a.variationId] = p.copy(tier = a.tier, baselineTier = a.tier, enrolledAtDay = a.day, workingTarget = slowWorkingFor(a.variationId, a.tier))
                        raiseActive(active, p.familyId, a.variationId, null, true)
                    }
                }
                is UserAction.AcceptHarder -> {
                    val p = ensure(a.variationId, a.day)
                    // R7.2-T06 (F7): the levels jumped over count as done (stars), the same way the hand edit (D5) does
                    val skipped = if (a.tier > p.tier) (p.tier until a.tier).toSet() else emptySet()
                    vars[a.variationId] = p.copy(tier = a.tier, enrolledAtDay = a.day, streakDays = emptyList(),
                        streakAssumed = 0, consecutiveAbove = 0, raiseSuggested = false, ruleAbove = false, achievedTiers = p.achievedTiers + skipped,
                        workingTarget = slowWorkingFor(a.variationId, a.tier), reducedTarget = null, reducedTargetTier = null, rebuildCleanCount = 0)
                    events += ProgressEvent(a.day, a.variationId, "You moved up to level ${a.tier}.")
                }
                is UserAction.AcceptNextExercise -> {
                    val p = ensure(a.variationId, a.day)
                    val top = policy(a.variationId)?.tiers?.maxOfOrNull { it.index } ?: 5
                    vars[a.variationId] = p.copy(achievedTiers = (1..top).toSet(), streakDays = emptyList(), streakAssumed = 0, consecutiveAbove = 0, raiseSuggested = false, ruleAbove = false)
                    if (!vars.containsKey(a.toVariationId)) vars[a.toVariationId] = VariationProgress(a.toVariationId, family(a.toVariationId), 1, a.day, null, emptySet(), null, emptyList(), 0, 0, false, false, null, null, workingTarget = slowWorkingFor(a.toVariationId, 1))
                    if (!isRotationAlternative(a.variationId)) active[p.familyId] = a.toVariationId
                    events += ProgressEvent(a.day, a.variationId, "You accepted the next exercise: ${catalog.variation(a.toVariationId)?.name ?: a.toVariationId} (level 1).")
                }
                is UserAction.AcceptEasier -> {
                    val p = ensure(a.variationId, a.day)
                    vars[a.variationId] = p.copy(tier = a.tier, enrolledAtDay = a.day, streakDays = emptyList(),
                        streakAssumed = 0, consecutiveBelow = 0, lowerTargetSuggested = false,
                        workingTarget = slowWorkingFor(a.variationId, a.tier), reducedTarget = null, reducedTargetTier = null, rebuildCleanCount = 0)
                    holds[p.familyId]?.let { holds[p.familyId] = it.copy(easierAcceptedTier = a.tier, easierVariationId = a.variationId) }
                    events += ProgressEvent(a.day, a.variationId, "You moved down to level ${a.tier}.")
                }
                is UserAction.ComfortClearance -> {
                    if (holds.remove(a.familyId) != null) {
                        for ((id, v) in vars.toMap()) if (v.familyId == a.familyId) vars[id] = v.copy(streakDays = emptyList(), streakAssumed = 0, enrolledAtDay = a.day)
                        events += ProgressEvent(a.day, active[a.familyId] ?: a.familyId,
                            "You said you're comfortable again. You move up as usual from your next workouts.")
                    }
                }
                is UserAction.ReentryChoice -> {
                    val p = ensure(a.variationId, a.day)
                    vars[a.variationId] = p.copy(tier = a.tier, enrolledAtDay = a.day, streakDays = emptyList(),
                        streakAssumed = 0, reentryResolvedDay = a.day, backFromBreakDay = a.day,
                        workingTarget = slowWorkingFor(a.variationId, a.tier), reducedTarget = null, reducedTargetTier = null, rebuildCleanCount = 0)
                    events += ProgressEvent(a.day, a.variationId, "Welcome back. You restart at level ${a.tier}. Your stars are kept.")
                }
                is UserAction.ManualOverride -> {
                    val p = ensure(a.variationId, a.day)
                    val easier = a.tier < p.tier
                    vars[a.variationId] = p.copy(tier = a.tier, enrolledAtDay = a.day, streakDays = emptyList(),
                        streakAssumed = 0, autoPaused = easier,
                        workingTarget = slowWorkingFor(a.variationId, a.tier), reducedTarget = null, reducedTargetTier = null, rebuildCleanCount = 0)
                    events += ProgressEvent(a.day, a.variationId,
                        if (easier) "You chose an easier level (level ${a.tier}). Moving up is paused until you go back to normal."
                        else "You chose a harder level (level ${a.tier}).")
                }
                is UserAction.ResumeNormal -> {
                    vars[a.variationId]?.let { vars[a.variationId] = it.copy(autoPaused = false) }
                }
            }
        }

        // 9.4 F4: the highest level each exercise has ever been at, read after every step of the replay
        val highest = mutableMapOf<String, Int>()
        items.sortedWith(compareBy({ it.day }, { it.order }, { it.key })).forEach {
            it.run()
            for ((id, v) in vars) if (v.tier > (highest[id] ?: 0)) highest[id] = v.tier
        }
        for ((id, v) in vars.toMap()) vars[id] = v.copy(highestTierReached = maxOf(v.highestTierReached, highest[id] ?: v.tier))
        val counts = evidence.filter { it.completedWorkBlocks > 0 }.groupBy { it.familyId }
            .mapValues { (_, sessions) -> sessions.map { it.sessionId }.distinct().size }
        val routeCounts = evidence.filter { it.completedWorkBlocks > 0 && it.progressionRouteId != null }
            .groupBy { it.progressionRouteId!! }.mapValues { (_, sessions) -> sessions.map { it.sessionId }.distinct().size }
        // Keep earned achievements while an edited definition starts a fresh prospective streak.
        for ((id, value) in vars.toMap()) if (value.targetRevision != (catalog.personalTargets[id]?.revision ?: 0)) vars[id] = value.copy(streakDays = emptyList(), streakAssumed = 0)
        val lastAnyWorkoutDay = evidence.filter { it.completedWorkBlocks > 0 }.maxOfOrNull { it.day }
        // 9.6 D5: chronological ordinal (1..K) of each completed workout for self-healing A/B rotation
        val completedSessions = evidence.filter { it.completedWorkBlocks > 0 }
            .groupBy { it.sessionId }
            .entries
            .sortedWith(compareBy({ it.value.minOf { ev -> ev.day } }, { it.value.minOf { ev -> ev.recordedAtEpochMs } }, { it.key }))
        val lastOrdByVar = mutableMapOf<String, Int>()
        completedSessions.forEachIndexed { idx, (_, evs) ->
            val ord = idx + 1
            for (ev in evs) lastOrdByVar[ev.variationId] = ord
        }
        return ProgressSnapshot(vars.entries.sortedBy { it.key }.associate { it.toPair() }, active.entries.sortedBy { it.key }.associate { it.toPair() }, holds.entries.sortedBy { it.key }.associate { it.toPair() }, events.toList(), counts, routeCounts, lastAnyWorkoutDay, lastOrdByVar.entries.sortedBy { it.key }.associate { it.toPair() })
    }

    /** The qualifying days that count towards the next level of [variationId] in [snapshot]: its own and the ones of its same-rung exercises since the level began. */
    fun qualifyingDays(snapshot: ProgressSnapshot, variationId: String, routeId: String? = null): List<Int> {
        val p = snapshot.variations[variationId] ?: return emptyList()
        return pooledDays(p, snapshot.variations, routeId, strictLevelMatch = true)
    }

    /** The rule was met: this exercise counts as passed (all five stars) and the routine continues with the next exercise at its bottom. */
    private fun moveOnByRule(p: VariationProgress, day: Int, events: MutableList<ProgressEvent>, active: MutableMap<String, String>, vars: MutableMap<String, VariationProgress>, routeId: String? = null): VariationProgress {
        val done = p.copy(achievedTiers = (1..5).toSet(), streakDays = emptyList(), streakAssumed = 0, lastAutoAdvanceDay = day)
        val name = catalog.variation(p.variationId)?.name ?: p.variationId
        val next = if (isRotationAlternative(p.variationId, routeId)) null else mainSuccessor(p.variationId, routeId)?.takeIf { catalog.variation(it) != null && prerequisitesMet(it, vars + (p.variationId to done)) }
        if (next == null) {
            events += ProgressEvent(day, p.variationId, if (isRotationAlternative(p.variationId, routeId))
                "Every set reached the top of the range. Your progress on this alternative is kept. The main exercise decides the next step."
                else "Every set reached the top of the range - no next exercise is available yet.")
            return done
        }
        active[done.familyId] = next
        if (!vars.containsKey(next)) vars[next] = VariationProgress(next, family(next), 1, day, null, emptySet(), null, emptyList(), 0, 0, false, false, null, null)
        events += ProgressEvent(day, p.variationId, "Every set of $name reached the top of the range. Moving on to ${catalog.variation(next)?.name ?: next}, starting again at the bottom of the range.")
        return done
    }

    private fun tryAdvance(
        p0: VariationProgress,
        day: Int,
        events: MutableList<ProgressEvent>,
        active: MutableMap<String, String>,
        vars: Map<String, VariationProgress>,
        routeId: String? = null,
        /** The qualifying days that count (own and same-rung); default: the exercise's own. */
        days: List<Int> = p0.streakDays,
        levelFiveCompletion: Boolean = false,
        demonstratedLevelFive: Boolean = false,
    ): VariationProgress {
        val pol = p0.effectivePolicySnapshot ?: policy(p0.variationId) ?: return p0
        val r = evaluateAdvancement(
            AdvancementInput(
                policy = seed(pol),
                currentTier = p0.tier,
                enrolledAtDay = p0.enrolledAtDay,
                nowDay = day,
                exposures = days.map { QualifyingExposure(pol.variationId, it) },
                lastAutoAdvancementDay = p0.lastAutoAdvanceDay,
            ),
        )
        val assumedNote = if (p0.streakAssumed > 0) " ${p0.streakAssumed} of ${p0.streakDays.size} results were assumed (no feedback given)." else ""
        if (r is AdvancementResult.Advance) {
            val newTarget = pol.tier(r.toTier).target
            events += ProgressEvent(day, p0.variationId,
                "Level ${r.fromTier} done after ${r.evidenceDays.size} good workouts in ${r.evidenceDays.last() - r.evidenceDays.first()} days. Next: level ${r.toTier}, target $newTarget.$assumedNote")
            return p0.copy(tier = r.toTier, enrolledAtDay = day, achievedTiers = p0.achievedTiers + r.fromTier,
                lastAutoAdvanceDay = day, streakDays = emptyList(), streakAssumed = 0, levelUpBy = LevelUpBy.STREAK, starsFloor = maxOf(p0.starsFloor, r.toTier - 1))
        }
        // Top tier: same pacing gate (evaluated as if a 6th tier existed) then successor move.
        // W2: back on a rung after an easier step (discomfort) with all five levels already earned: the same gate lets it move on again.
        val returning = p0.tier == 5 && 5 in p0.achievedTiers && active[p0.familyId] == p0.variationId && !isRotationAlternative(p0.variationId, routeId) &&
            mainSuccessor(p0.variationId, routeId)?.takeIf { prerequisitesMet(it, vars) } != null
        if (p0.tier == 5 && (5 !in p0.achievedTiers || returning) && gateWouldPass(pol, p0, day, days)) {
            val earnedAtTop = when {
                demonstratedLevelFive -> setOf(5) // lower stars come from baselineTier, not fabricated achievements
                levelFiveCompletion -> (1..5).toSet() // preserve historical level-five inference
                else -> setOf(5)
            }
            val achieved = p0.copy(achievedTiers = p0.achievedTiers + earnedAtTop, lastAutoAdvanceDay = day, streakDays = emptyList(), streakAssumed = 0)
            val successor = if (isRotationAlternative(p0.variationId, routeId)) null else mainSuccessor(p0.variationId, routeId)?.takeIf { prerequisitesMet(it, vars + (p0.variationId to achieved)) }
            val name = catalog.variation(p0.variationId)?.name ?: p0.variationId
            val loaded = catalog.variation(p0.variationId)?.isLoaded() == true
            val at = p0.loadGrams?.let { " at ${formatKg(it)} kg" }.orEmpty()
            val heavier = if (loaded) " Or keep $name with a heavier kettlebell: set the new weight in your equipment profile and it starts again at level 1." else ""
            if (successor != null) {
                active[achieved.familyId] = successor
                events += ProgressEvent(day, p0.variationId,
                    "All five levels done$at. Moving on to ${catalog.variation(successor)?.name ?: successor} (level 1)${if (loaded) " with the same kettlebell" else ""}; your five stars here are kept. You can switch back anytime.$heavier$assumedNote")
            } else {
                val blocked = mainSuccessor(p0.variationId, routeId)
                events += ProgressEvent(day, p0.variationId,
                    if (blocked != null) "All five tiers earned$at. The harder variation ${catalog.variation(blocked)?.name ?: blocked} still has unmet prerequisites, so you stay here.$heavier"
                    else if (loaded) "All five levels done$at. This is the top with this weight. To keep progressing, set a heavier kettlebell in your equipment profile; $name then starts again at level 1."
                    else "All five levels done. This is the top of this exercise.")
            }
            return achieved
        }
        // W2 (owner): the top of a route (level 5 earned, no next exercise), or a mastered exercise trained while the route moved past it (fallback):
        // keep raising the target after each qualifying streak (+1 rep, +5 s for holds).
        val raiseTop = !routeHasNext(p0.variationId, routeId) || isPastOnMainRoute(p0.variationId, active[p0.familyId], routeId)
        if (p0.tier == 5 && 5 in p0.achievedTiers && raiseTop && catalog.variation(p0.variationId)?.isLoaded() != true && gateWouldPass(pol, p0, day, days)) {
            val five = pol.tier(5).target
            val current = p0.topTarget ?: five.value
            val isHold = five.type == app.calisthenics.domain.model.TargetType.HOLD_SECONDS
            val raised = current + if (isHold) 5 else 1
            val cap = if (isHold) MAX_HOLD_TOP_SECONDS else pol.maxRepsPerSet
            if (raised <= 999 && (cap == null || raised <= cap)) {
                val unit = if (isHold) "s" else " reps"
                events += ProgressEvent(day, p0.variationId, "Top of the ladder: the level 5 target of ${catalog.variation(p0.variationId)?.name ?: p0.variationId} rises to $raised$unit.$assumedNote")
                return p0.copy(topTarget = raised, lastAutoAdvanceDay = day, streakDays = emptyList(), streakAssumed = 0)
            }
        }
        return p0
    }

    /** W2: does the route of [vid] continue after the rung of [vid]? (No route: does its policy name a successor?) */
    private fun routeHasNext(vid: String, routeId: String?): Boolean {
        val route = selectedRoute(vid, routeId)
        if (route != null) {
            if (isRotationAlternative(vid, routeId)) return false
            val anchor = catalog.routeAnchorFor(vid, route) ?: return false
            val at = route.mainPath.indexOf(anchor)
            return at >= 0 && at + 1 < route.mainPath.size
        }
        return policy(vid)?.progressionSuccessors()?.isNotEmpty() == true
    }

    /** 9.7 P2-02: true when [vid] is on [routeId]'s mainPath and [activeVid] has already moved past it (fallback to mastered step). */
    private fun isPastOnMainRoute(vid: String, activeVid: String?, routeId: String?): Boolean {
        if (activeVid == null || activeVid == vid) return false
        val route = selectedRoute(vid, routeId) ?: return false
        val myIdx = route.mainPath.indexOf(vid)
        val actIdx = route.mainPath.indexOf(activeVid)
        return myIdx >= 0 && actIdx > myIdx
    }

    private fun gateWouldPass(pol: ProgressionPolicy, p: VariationProgress, day: Int, days: List<Int> = p.streakDays): Boolean {
        // Same pacing gate as every other tier: evaluate it as a 4 -> 5 step (the gate only
        // depends on exposures, enrollment day and the 7-day cap, not on the tier numbers).
        val r = evaluateAdvancement(
            AdvancementInput(seed(pol), 4, p.enrolledAtDay, day, days.map { QualifyingExposure(pol.variationId, it) }, p.lastAutoAdvanceDay),
        )
        return r is AdvancementResult.Advance
    }

    /** Achievement-based prerequisites (AND of OR groups). Equipment predicates are left to the
     *  planner, which checks the current profile: equipment gates filter eligibility but never erase
     *  achievement (spec §3). */
    private fun prerequisitesMet(vid: String, vars: Map<String, VariationProgress>): Boolean {
        val rule = catalog.policyForVariation(vid)?.prerequisiteRule ?: return true
        return rule.allOf.all { group ->
            group.any { pred ->
                val vt = pred.variationTierMet
                if (vt == null) true
                else vars[vt.variationId]?.let { vt.tier in it.achievedTiers || it.tier > vt.tier } ?: false
            }
        }
    }

    /** 9.6 D2: advance a SLOW_STEP exercise by +1 rep (unlocking milestone levels or mastering at L5). */
    private fun advanceSlowStep(
        p0: VariationProgress,
        pol: ProgressionPolicy,
        curTarget: Int,
        day: Int,
        events: MutableList<ProgressEvent>,
        active: MutableMap<String, String>,
        vars: Map<String, VariationProgress>,
        routeId: String?,
        levelFiveCompletion: Boolean = false,
        demonstratedLevelFive: Boolean = false,
    ): VariationProgress {
        val topVal = cappedTierTarget(pol, 5)
        val assumedNote = if (p0.streakAssumed > 0) " ${p0.streakAssumed} of ${p0.streakDays.size} results were assumed (no feedback given)." else ""
        if (curTarget < topVal) {
            val nextTarget = curTarget + 1
            val newTier = maxOf(p0.tier, milestoneTierFor(pol, nextTarget))
            return if (newTier > p0.tier) {
                val earned = (p0.tier until newTier).toSet()
                events += ProgressEvent(day, p0.variationId,
                    "Level ${p0.tier} done after $SLOW_STEP_SESSIONS good workouts at $curTarget reps. Next: level $newTier, target $nextTarget reps.$assumedNote")
                p0.copy(
                    tier = newTier, workingTarget = nextTarget, enrolledAtDay = day,
                    achievedTiers = p0.achievedTiers + earned, lastAutoAdvanceDay = day,
                    streakDays = emptyList(), streakAssumed = 0, levelUpBy = LevelUpBy.STREAK,
                    starsFloor = maxOf(p0.starsFloor, newTier - 1),
                    reducedTarget = null, reducedTargetTier = null, rebuildCleanCount = 0,
                )
            } else {
                events += ProgressEvent(day, p0.variationId,
                    "Target rises to $nextTarget reps after $SLOW_STEP_SESSIONS good workouts at $curTarget reps.$assumedNote")
                p0.copy(
                    workingTarget = nextTarget, lastAutoAdvanceDay = day,
                    streakDays = emptyList(), streakAssumed = 0,
                    reducedTarget = null, reducedTargetTier = null, rebuildCleanCount = 0,
                )
            }
        }
        // At or above L5 target: mastery & successor handover
        val returning = p0.tier == 5 && 5 in p0.achievedTiers && active[p0.familyId] == p0.variationId && !isRotationAlternative(p0.variationId, routeId) &&
            mainSuccessor(p0.variationId, routeId)?.takeIf { prerequisitesMet(it, vars) } != null
        if (5 !in p0.achievedTiers || returning) {
            val earnedAtTop = when {
                demonstratedLevelFive -> setOf(5)
                levelFiveCompletion -> (1..5).toSet()
                else -> (p0.tier..5).toSet()
            }
            val achieved = p0.copy(tier = 5, workingTarget = curTarget, achievedTiers = p0.achievedTiers + earnedAtTop,
                starsFloor = maxOf(p0.starsFloor, 4), lastAutoAdvanceDay = day, streakDays = emptyList(), streakAssumed = 0)
            val successor = if (isRotationAlternative(p0.variationId, routeId)) null else mainSuccessor(p0.variationId, routeId)?.takeIf { prerequisitesMet(it, vars + (p0.variationId to achieved)) }
            val name = catalog.variation(p0.variationId)?.name ?: p0.variationId
            val loaded = catalog.variation(p0.variationId)?.isLoaded() == true
            val at = p0.loadGrams?.let { " at ${formatKg(it)} kg" }.orEmpty()
            val heavier = if (loaded) " Or keep $name with a heavier kettlebell: set the new weight in your equipment profile and it starts again at level 1." else ""
            if (successor != null) {
                active[achieved.familyId] = successor
                events += ProgressEvent(day, p0.variationId,
                    "All five levels done$at. Moving on to ${catalog.variation(successor)?.name ?: successor} (level 1)${if (loaded) " with the same kettlebell" else ""}; your five stars here are kept. You can switch back anytime.$heavier$assumedNote")
            } else {
                val blocked = mainSuccessor(p0.variationId, routeId)
                events += ProgressEvent(day, p0.variationId,
                    if (blocked != null) "All five tiers earned$at. The harder variation ${catalog.variation(blocked)?.name ?: blocked} still has unmet prerequisites, so you stay here.$heavier"
                    else if (loaded) "All five levels done$at. This is the top with this weight. To keep progressing, set a heavier kettlebell in your equipment profile; $name then starts again at level 1."
                    else "All five levels done. This is the top of this exercise.")
            }
            return achieved
        }
        // Top of route (L5 already achieved, no next exercise) or mastered main-path fallback: keep climbing +1 rep
        val raiseTop = !routeHasNext(p0.variationId, routeId) || isPastOnMainRoute(p0.variationId, active[p0.familyId], routeId)
        if (raiseTop && catalog.variation(p0.variationId)?.isLoaded() != true) {
            val raised = curTarget + 1
            val cap = pol.maxRepsPerSet
            if (raised <= 999 && (cap == null || raised <= cap)) {
                events += ProgressEvent(day, p0.variationId, "Top of the ladder: the level 5 target of ${catalog.variation(p0.variationId)?.name ?: p0.variationId} rises to $raised reps.$assumedNote")
                return p0.copy(workingTarget = raised, topTarget = raised, lastAutoAdvanceDay = day, streakDays = emptyList(), streakAssumed = 0)
            }
        }
        return p0
    }

    /** Current prescription for a variation given a snapshot (null if not a strength variation). */
    fun currentTarget(snapshot: ProgressSnapshot, variationId: String): Pair<Int, Target>? {
        val pol = policy(variationId) ?: return null
        val p = snapshot.variations[variationId]
        val tier = p?.tier ?: 1
        val base = pol.tier(tier).target
        val wt = if (isSlowStep(variationId, pol)) p?.workingTarget else null
        return tier to if (wt != null) app.calisthenics.domain.planner.cappedTarget(base.copy(value = wt), pol) else base
    }
}
