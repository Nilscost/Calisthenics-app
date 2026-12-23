package io.github.gonbei774.calisthenicsmemory.data

import androidx.room.Dao
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.Query
import androidx.room.Transaction

@Dao
abstract class HistoryDao {
    /** Plans are immutable: a second insert of the same id is ignored, never overwritten. */
    @Insert(onConflict = OnConflictStrategy.IGNORE) abstract suspend fun insertPlan(p: PlanSnapshotEntity): Long
    @Insert(onConflict = OnConflictStrategy.ABORT) abstract suspend fun insertSession(s: WorkoutSessionEntity)
    @Insert(onConflict = OnConflictStrategy.ABORT) abstract suspend fun insertBlockResults(r: List<BlockResultEntity>)
    @Insert(onConflict = OnConflictStrategy.ABORT) abstract suspend fun insertFeedback(f: FeedbackRevisionEntity)
    @Insert(onConflict = OnConflictStrategy.IGNORE) abstract suspend fun insertEvent(e: ProgressionEventEntity): Long

    @Query("UPDATE workout_sessions SET status = :status, endedAtEpochMs = :endedAt WHERE sessionId = :id")
    abstract suspend fun finishSession(id: String, status: String, endedAt: Long)

    @Query("SELECT * FROM workout_sessions ORDER BY startedAtEpochMs DESC")
    abstract suspend fun sessions(): List<WorkoutSessionEntity>

    @Query("SELECT * FROM plan_snapshots WHERE planId = :id")
    abstract suspend fun plan(id: String): PlanSnapshotEntity?

    @Query("SELECT * FROM block_results WHERE sessionId = :id")
    abstract suspend fun blockResults(id: String): List<BlockResultEntity>

    @Query("SELECT * FROM feedback_revisions WHERE sessionId = :id AND variationId = :vid ORDER BY revision")
    abstract suspend fun feedbackHistory(id: String, vid: String): List<FeedbackRevisionEntity>

    @Query("SELECT * FROM feedback_revisions WHERE sessionId = :id ORDER BY variationId, revision")
    abstract suspend fun feedbackForSession(id: String): List<FeedbackRevisionEntity>

    @Query("SELECT COALESCE(MAX(revision), 0) FROM feedback_revisions WHERE sessionId = :id AND variationId = :vid")
    abstract suspend fun latestRevision(id: String, vid: String): Int

    @Query("SELECT * FROM progression_events WHERE variationId = :vid ORDER BY atEpochMs")
    abstract suspend fun events(vid: String): List<ProgressionEventEntity>

    @Insert(onConflict = OnConflictStrategy.IGNORE) abstract suspend fun insertSessionIfNew(s: WorkoutSessionEntity): Long
    @Insert(onConflict = OnConflictStrategy.IGNORE) abstract suspend fun insertBlockResultsIfNew(r: List<BlockResultEntity>)
    @Insert(onConflict = OnConflictStrategy.IGNORE) abstract suspend fun insertFeedbackIfNew(f: FeedbackRevisionEntity): Long
    @Query("SELECT * FROM feedback_revisions ORDER BY sessionId, variationId, revision") abstract suspend fun allFeedback(): List<FeedbackRevisionEntity>
    @Query("SELECT * FROM progression_events ORDER BY atEpochMs") abstract suspend fun allEvents(): List<ProgressionEventEntity>

    /** Merge restore: nothing existing is overwritten or deleted. Returns the number of sessions that were new. One transaction. */
    @Transaction
    open suspend fun restoreMerge(plans: List<PlanSnapshotEntity>, sessions: List<WorkoutSessionEntity>, blocks: List<BlockResultEntity>,
                                  feedback: List<FeedbackRevisionEntity>, events: List<ProgressionEventEntity>): Int {
        plans.forEach { insertPlan(it) }
        var added = 0
        val fresh = HashSet<String>()
        sessions.forEach { if (insertSessionIfNew(it) != -1L) { added++; fresh += it.sessionId } }
        insertBlockResultsIfNew(blocks.filter { it.sessionId in fresh })
        // 9.6 D10: insert new feedback revisions on existing sessions too (unique index on sessionId, variationId, revision ignores duplicates)
        val knownSessions = sessions().map { it.sessionId }.toSet()
        feedback.filter { it.sessionId in knownSessions }.forEach { insertFeedbackIfNew(it) }
        events.forEach { insertEvent(it) }
        return added
    }

    /** All-or-nothing: plan + session + block results (+ feedback logged during the workout) land together or not at all. */
    @Transaction
    open suspend fun saveFinishedSession(
        plan: PlanSnapshotEntity, session: WorkoutSessionEntity, blocks: List<BlockResultEntity>,
        feedback: List<FeedbackRevisionEntity> = emptyList(),
    ) {
        insertPlan(plan)
        insertSession(session)
        insertBlockResults(blocks)
        feedback.forEach { insertFeedback(it) }
    }

    /** Editing old feedback adds a NEW revision; the earlier one is kept. */
    @Transaction
    open suspend fun reviseFeedback(sessionId: String, variationId: String, rating: String, discomfort: Boolean, assumedMet: Boolean, now: Long, actualReps: Int? = null,
                                    blockId: String? = null, actualHoldSeconds: Int? = null): Int {
        val next = latestRevision(sessionId, variationId) + 1
        insertFeedback(FeedbackRevisionEntity(sessionId = sessionId, variationId = variationId, revision = next,
            rating = rating, discomfort = discomfort, assumedMet = assumedMet, createdAtEpochMs = now, actualReps = actualReps,
            blockId = blockId, actualHoldSeconds = actualHoldSeconds))
        return next
    }

    /** V04a: corrects several rounds of one exercise together (new revisions, one transaction). Returns the last revision number. */
    @Transaction
    open suspend fun reviseRounds(sessionId: String, variationId: String, rounds: List<RoundRevision>, now: Long): Int {
        var last = latestRevision(sessionId, variationId)
        for (r in rounds) last = reviseFeedback(sessionId, variationId, r.rating, r.discomfort, false, now,
            actualReps = r.reps.takeUnless { r.isHold }, blockId = r.blockId, actualHoldSeconds = r.reps.takeIf { r.isHold })
        return last
    }

    @Query("SELECT planId FROM workout_sessions WHERE sessionId = :id LIMIT 1")
    abstract suspend fun planIdForSession(id: String): String?

    @Query("SELECT COUNT(*) FROM workout_sessions WHERE planId = :planId")
    abstract suspend fun countSessionsForPlan(planId: String): Int

    @Query("DELETE FROM feedback_revisions WHERE sessionId = :id")
    abstract suspend fun deleteFeedbackForSession(id: String)

    @Query("DELETE FROM block_results WHERE sessionId = :id")
    abstract suspend fun deleteBlocksForSession(id: String)

    @Query("DELETE FROM workout_sessions WHERE sessionId = :id")
    abstract suspend fun deleteSessionRow(id: String)

    @Query("DELETE FROM plan_snapshots WHERE planId = :planId")
    abstract suspend fun deletePlanRow(planId: String)

    /** 9.7 D8: removes a session, its blocks, its feedback, and its plan snapshot if no other session uses it. */
    @Transaction
    open suspend fun deleteSession(sessionId: String) {
        val planId = planIdForSession(sessionId) ?: return
        deleteFeedbackForSession(sessionId)
        deleteBlocksForSession(sessionId)
        deleteSessionRow(sessionId)
        if (countSessionsForPlan(planId) == 0) {
            deletePlanRow(planId)
        }
    }
}

/** One corrected round: [reps] are reps, or seconds when [isHold]. */
data class RoundRevision(val blockId: String, val reps: Int?, val rating: String, val discomfort: Boolean, val isHold: Boolean = false)
