package app.calisthenics.domain

/**
 * Progression domain seed (T03 scaffold; full engine lands in T12/T13).
 *
 * Pure values only — no Android, no wall clock: callers inject day numbers
 * (spec §2: deterministic tests with fixed values). Defaults implement ADR
 * 0002 §C (owner-approved 2026-09-28) and spec §5:
 *  - an "exposure" is one qualifying session for the variation (C2);
 *  - R8.1-T04 (owner 2026-10-17, supersedes C3): 3 qualifying exposures within any rolling 14-day window advance the
 *    prescription by ONE tier; the earlier "spanning >= 7 days / one per 7 days / 7 days at the tier" pacing is gone.
 */

/** One reviewed prescription tier. Targets are authored per variation; no
 *  universal formula (spec §3). */
data class Tier(
    val index: Int, // 1..5
    val target: Int, // target reps OR hold seconds
    val workWindowSeconds: Int,
    val minRecoverySeconds: Int,
)

/** A variation's reviewed progression policy: exactly five ordered tiers. */
data class ProgressionPolicy(
    val variationId: String,
    val version: Int,
    val tiers: List<Tier>,
) {
    init {
        require(tiers.size == 5) { "policy must have exactly five tiers" }
        require(tiers.map { it.index } == listOf(1, 2, 3, 4, 5)) { "tiers must be 1..5 in order" }
    }

    fun tier(index: Int): Tier =
        tiers.firstOrNull { it.index == index }
            ?: error("no tier $index for $variationId")

    /** Next tier index, or null at the top (tier 5). */
    fun nextTierIndex(current: Int): Int? = if (current in 1..4) current + 1 else null
}

/** One qualifying exposure for a variation on a local day (C2).
 *  [qualifying] already encodes the C2 conditions (min completed blocks,
 *  no skip/partial, no BELOW/discomfort, no easier override). */
data class QualifyingExposure(
    val variationId: String,
    val day: Int, // local day number, caller-injected (deterministic)
)

/** Result of evaluating advancement for one variation at one point in time. */
sealed interface AdvancementResult {
    data object NoChange : AdvancementResult
    data class Advance(
        val fromTier: Int,
        val toTier: Int,
        val evidenceDays: List<Int>,
    ) : AdvancementResult
}

data class AdvancementInput(
    val policy: ProgressionPolicy,
    val currentTier: Int,
    val enrolledAtDay: Int, // day the current tier was enrolled
    val nowDay: Int,
    val exposures: List<QualifyingExposure>,
    val lastAutoAdvancementDay: Int?, // null = never
) {
    init {
        require(policy.tiers.any { it.index == currentTier }) { "currentTier must be a policy tier" }
    }
}

/** R8.1-T04 / 9.6 D6: a level rises after this many qualifying sessions ... */
const val LEVEL_UP_SESSIONS = 3
/** ... that fall inside any rolling window of this many days (28 calendar days: first and last at most 27 days apart). */
const val LEVEL_UP_WINDOW_DAYS = 28
/** 9.6 D2: clean sessions at the working target before +1 rep on SLOW_STEP exercises (single constant; owner may move to 3). */
const val SLOW_STEP_SESSIONS = 2
/** 9.6 D6: rolling window (calendar days) for SLOW_STEP clean sessions. */
const val SLOW_STEP_WINDOW_DAYS = 35
/** 9.6 D3: clean sessions at a lowered target before stepping back up by +1 rep / +5 s. */
const val REBUILD_CONFIRM_SESSIONS = 2

/**
 * Evaluate advancement under Release 9.6 (D6):
 *  - a level rises after [LEVEL_UP_SESSIONS] qualifying sessions (distinct days) inside any rolling [LEVEL_UP_WINDOW_DAYS]-day window (3 in 28 days);
 *  - sessions before the day the tier was enrolled do not count; a longer gap between sessions never costs anything already earned;
 *  - ABOVE ratings, extra rounds and same-day sessions never accelerate this (each day counts once).
 */
fun evaluateAdvancement(input: AdvancementInput): AdvancementResult {
    val p = input.policy
    val next = p.nextTierIndex(input.currentTier) ?: return AdvancementResult.NoChange

    val days = input.exposures.filter { it.variationId == p.variationId && it.day >= input.enrolledAtDay }.map { it.day }.distinct().sorted()
    fun within(n: Int, window: Int) = (0..days.size - n).any { days[it + n - 1] - days[it] < window }
    val inWindow = within(LEVEL_UP_SESSIONS, LEVEL_UP_WINDOW_DAYS)
    if (!inWindow) return AdvancementResult.NoChange
    return AdvancementResult.Advance(input.currentTier, next, days)
}
