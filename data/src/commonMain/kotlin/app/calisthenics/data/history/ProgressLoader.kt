// Feeds real history (Room) + self-assessed levels into the progression engine. Progress is recomputed, never stored.
package app.calisthenics.data.history

import app.calisthenics.domain.feedback.*
import app.calisthenics.domain.feedback.FeedbackRow as DomainFeedbackRow
import app.calisthenics.domain.model.Catalog
import app.calisthenics.domain.model.WorkoutPlan
import app.calisthenics.domain.planner.SessionTimingSample
import app.calisthenics.domain.planner.computeSessionPace
import app.calisthenics.domain.progression.*
import kotlinx.serialization.json.Json
import kotlin.time.Instant
import kotlinx.datetime.TimeZone
import kotlinx.datetime.toLocalDateTime

object ProgressLoader {
    private val json = Json { ignoreUnknownKeys = true }

    /** [excludeSessionId]: replay as if that session had not happened (the end screen compares the progress before and after a session). */
    suspend fun load(dao: HistoryRepository, catalog: Catalog, zone: TimeZone, resetAtMs: Long, actions: List<UserAction>, autoProgression: Boolean, excludeSessionId: String? = null): ProgressSnapshot {
        val evidence = mutableListOf<SessionEvidence>()
        val timingSamples = mutableListOf<SessionTimingSample>()
        val lastNumbers = mutableMapOf<String, List<Int>>()   // V21: per exercise, the numbers of the last session (unlogged sets count as these)
        for (s in dao.sessions().sortedBy { it.startedAtEpochMs }) {
            if (s.sessionId == excludeSessionId) continue
            if (s.status != "COMPLETED" && s.status != "PARTIAL_FINISHED") continue
            val plan = dao.plan(s.planId)?.let { try { json.decodeFromString(WorkoutPlan.serializer(), it.planJson) } catch (_: Exception) { null } } ?: continue
            val blockRows = dao.blockResults(s.sessionId)
            // 9.6 D9: collect completed-workout timing samples across history (even before a level reset) for personal pace calibration
            if (s.status == "COMPLETED" && s.endedAtEpochMs != null && s.endedAtEpochMs > s.startedAtEpochMs) {
                val wallSec = ((s.endedAtEpochMs - s.startedAtEpochMs) / 1000L).toInt()
                timingSamples += SessionTimingSample(plan, wallSec, blockRows.associate { it.blockId to it.actualSeconds })
            }
            if (s.startedAtEpochMs < resetAtMs) continue
            val exec = blockRows.associate { r ->
                r.blockId to when (r.outcome) { "MET" -> Execution.COMPLETED; "PARTIAL" -> Execution.PARTIAL; "SKIPPED" -> Execution.SKIPPED; else -> Execution.NOT_STARTED }
            }
            // V04a: per-round corrections (feedback revisions with a blockId) are applied by the domain; the original per-round numbers are the block results.
            val achieved = blockRows.filter { it.outcome == "MET" || it.outcome == "PARTIAL" }.associate { it.blockId to it.achievedValue }
            val fbRows = dao.feedbackForSession(s.sessionId).map { f ->
                DomainFeedbackRow(f.variationId, f.blockId, f.revision, runCatching { Rating.valueOf(f.rating) }.getOrNull(), f.discomfort, f.actualReps, f.actualHoldSeconds)
            }
            val rows = effectiveFeedback(plan, achieved, fbRows)
            // Preserve per-set values after corrections. A row-level minimum is useful for display,
            // but broadcasting it to each block can make one strong set look like a full exercise.
            val blockFeedback = plan.blocks.filter { it.type == app.calisthenics.domain.model.BlockType.WORK && it.variationId != null }
                .groupBy { it.variationId!! }.values.flatMap { work ->
                    val vid = work.first().variationId!!
                    effectiveRounds(plan, vid, achieved, fbRows).map { round ->
                        val isHold = work.firstOrNull { it.id == round.blockId }?.target?.type == app.calisthenics.domain.model.TargetType.HOLD_SECONDS
                        round.blockId to Feedback(
                            rating = round.rating,
                            actualReps = if (isHold) null else round.value,
                            actualHoldSeconds = if (isHold) round.value else null,
                            discomfort = round.discomfort,
                            revision = fbRows.filter { it.variationId == vid }.maxOfOrNull { it.revision } ?: 1,
                        )
                    }
                }.toMap()
            // V21: under a Rep range / Custom rule every set has to reach the top of the range
            val ruleMetOf: (String) -> Boolean? = { vid ->
                if (!plan.rule.isRange) null else {
                    val hold = plan.blocks.any { it.variationId == vid && it.target?.type == app.calisthenics.domain.model.TargetType.HOLD_SECONDS }
                    val perSet = effectiveRounds(plan, vid, achieved, fbRows).groupBy { it.round }.entries.sortedBy { it.key }.map { it.value }
                        .map { sides -> if (sides.any { it.value == null }) null else sides.mapNotNull { it.value }.min() }
                    val (bottom, top) = plannedRange(plan, vid, hold)
                    val values = resolveSetValues(perSet, lastNumbers[vid], bottom)
                    if (values.isNotEmpty()) lastNumbers[vid] = values
                    ruleMet(plan.rule, hold, values, top)
                }
            }
            val day = Instant.fromEpochMilliseconds(s.startedAtEpochMs).toLocalDateTime(zone).date.toEpochDays().toInt()
            val outcomes = resolveFeedback(plan, exec,
                if (plan.progressionEvidenceVersion >= 1) blockFeedback else emptyMap(), rows)
            evidence += deriveEvidence(s.sessionId, day, plan, outcomes,
                { catalog.variation(it)?.familyId ?: it },
                { v, tier -> catalog.policyForVariation(v)?.tiers?.firstOrNull { it.index == tier }?.minQualifyingBlocks ?: 2 },
                ruleMetOf = ruleMetOf, recordedAtEpochMs = s.startedAtEpochMs,
                loggedBlockIds = achieved.filterValues { it != null }.keys + fbRows.filter { it.blockId != null && (it.actualReps != null || it.actualHoldSeconds != null) }.mapNotNull { it.blockId },
                effectivePolicyOf = { vid ->
                    val revisions = plan.blocks.filter { it.type == app.calisthenics.domain.model.BlockType.WORK && it.variationId == vid }.map { it.targetRevision }.distinct()
                    val currentRevision = catalog.personalTargets[vid]?.revision
                    if (revisions.size != 1 || (currentRevision != null && currentRevision != revisions.single())) null
                    else catalog.policyForVariation(vid)
                })
        }
        return ProgressionEngine(catalog).replay(evidence, actions, autoProgression)
            .copy(sessionPace = computeSessionPace(timingSamples))
    }
}
