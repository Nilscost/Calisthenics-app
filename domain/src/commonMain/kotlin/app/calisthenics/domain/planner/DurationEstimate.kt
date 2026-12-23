// 9.6 T08 (R9, D9): history-calibrated workout duration estimate.
// Keeps block.durationSeconds untouched as the live timer ceiling while estimating real session wall time.
package app.calisthenics.domain.planner

import app.calisthenics.domain.model.BlockType
import app.calisthenics.domain.model.TargetType
import app.calisthenics.domain.model.TimelineBlock
import app.calisthenics.domain.model.WorkoutPlan
import kotlin.math.max
import kotlin.math.roundToInt

/** Personal pace factors calibrated from recent completed workouts (shrunk toward 1.0). */
data class SessionPace(
    val repFactor: Double = 1.0,
    val otherFactor: Double = 1.0,
    val sampleCount: Int = 0,
) {
    companion object {
        val DEFAULT = SessionPace()
        const val MAX_SAMPLES = 10
        const val MIN_WALL_SECONDS = 600
        const val REP_PRIOR_SECONDS = 3600.0
        const val OTHER_PRIOR_SECONDS = 4500.0
        const val MIN_REP_FACTOR = 0.40
        const val MAX_REP_FACTOR = 1.80
        const val MIN_OTHER_FACTOR = 0.70
        const val MAX_OTHER_FACTOR = 1.25
        const val SECONDS_PER_REP = 3.5
        const val REP_BLOCK_OVERHEAD_SECONDS = 8.0
        const val MIN_REP_BLOCK_SECONDS = 15.0
    }
}

/** One completed workout's timing observation for pace calibration. */
data class SessionTimingSample(
    val plan: WorkoutPlan,
    val wallSeconds: Int,
    val actualSecondsByBlock: Map<String, Int>,
)

/** True when [b] is a rep-based work block (not timed mode, not a hold). */
private fun isRepWorkBlock(b: TimelineBlock, timed: Boolean): Boolean =
    b.type == BlockType.WORK && !timed && !b.findingSet && b.target != null && b.target.type == TargetType.REPS

/** Cold-start expected seconds for a single rep-based work block: max(15, reps * (2 if alternating else 1) * 3.5 + 8). */
fun baseRepBlockSeconds(b: TimelineBlock): Double {
    val reps = b.target?.value ?: return b.durationSeconds.toDouble()
    val totalReps = reps * (if (b.alternating) 2 else 1)
    return max(SessionPace.MIN_REP_BLOCK_SECONDS, totalReps * SessionPace.SECONDS_PER_REP + SessionPace.REP_BLOCK_OVERHEAD_SECONDS)
}

/**
 * Computes Bayesian-shrunk personal pace factors from the most recent completed sessions
 * (already sorted chronologically oldest -> newest; takes the last [SessionPace.MAX_SAMPLES] qualifying ones).
 */
fun computeSessionPace(samples: List<SessionTimingSample>): SessionPace {
    val qualifying = samples.filter { s ->
        s.wallSeconds >= SessionPace.MIN_WALL_SECONDS &&
            s.plan.plannedDurationSeconds > 0 &&
            s.wallSeconds <= 2 * s.plan.plannedDurationSeconds
    }.takeLast(SessionPace.MAX_SAMPLES)
    if (qualifying.isEmpty()) return SessionPace.DEFAULT

    var sumActualRepWork = 0.0
    var sumBaseRepWork = 0.0
    var sumActualOther = 0.0
    var sumPlannedOther = 0.0

    for (s in qualifying) {
        val timed = s.plan.timed
        var actualWorkTotal = 0.0
        for (b in s.plan.blocks) {
            if (b.type == BlockType.WORK) {
                val actual = (s.actualSecondsByBlock[b.id] ?: 0).coerceAtLeast(0).toDouble()
                actualWorkTotal += actual
                if (isRepWorkBlock(b, timed) && actual > 0.0) {
                    sumActualRepWork += actual
                    sumBaseRepWork += baseRepBlockSeconds(b)
                }
            } else {
                sumPlannedOther += b.durationSeconds.toDouble()
            }
        }
        val actualOther = (s.wallSeconds.toDouble() - actualWorkTotal).coerceAtLeast(0.0)
        sumActualOther += actualOther
    }

    val repFactor = ((sumActualRepWork + SessionPace.REP_PRIOR_SECONDS) / (sumBaseRepWork + SessionPace.REP_PRIOR_SECONDS))
        .coerceIn(SessionPace.MIN_REP_FACTOR, SessionPace.MAX_REP_FACTOR)
    val otherFactor = ((sumActualOther + SessionPace.OTHER_PRIOR_SECONDS) / (sumPlannedOther + SessionPace.OTHER_PRIOR_SECONDS))
        .coerceIn(SessionPace.MIN_OTHER_FACTOR, SessionPace.MAX_OTHER_FACTOR)
    return SessionPace(repFactor = repFactor, otherFactor = otherFactor, sampleCount = qualifying.size)
}

/** Estimates real duration in seconds for [blocks] using cold-start rep tempo + personal [pace]. */
fun estimateBlocksDurationSeconds(blocks: List<TimelineBlock>, timed: Boolean, pace: SessionPace = SessionPace.DEFAULT): Int {
    var repBase = 0.0
    var holdWork = 0.0
    var nonWork = 0.0
    for (b in blocks) {
        when {
            b.findingSet && b.type == BlockType.WORK -> holdWork += b.durationSeconds.toDouble()
            isRepWorkBlock(b, timed) -> repBase += baseRepBlockSeconds(b)
            b.type == BlockType.WORK -> holdWork += b.durationSeconds.toDouble()
            else -> nonWork += b.durationSeconds.toDouble()
        }
    }
    return (repBase * pace.repFactor + holdWork + nonWork * pace.otherFactor).roundToInt().coerceAtLeast(0)
}

/** Pure history-calibrated workout duration estimate in seconds; never mutates [plan]'s live timer block caps. */
fun estimateDurationSeconds(plan: WorkoutPlan, pace: SessionPace = SessionPace.DEFAULT): Int =
    estimateBlocksDurationSeconds(plan.blocks, plan.timed, pace)
