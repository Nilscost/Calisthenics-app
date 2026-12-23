package app.calisthenics.domain

import app.calisthenics.domain.backup.BackupPayload
import app.calisthenics.domain.backup.FeedbackRecord
import app.calisthenics.domain.backup.PlanRecord
import app.calisthenics.domain.feedback.*
import app.calisthenics.domain.history.BlockRecord
import app.calisthenics.domain.history.SessionRecord
import app.calisthenics.domain.model.*
import app.calisthenics.domain.progression.*
import kotlinx.serialization.json.Json
import kotlin.test.Test

class Release97T03PainTest {
    private val catalog = Fx.catalog()
    private val engine = ProgressionEngine(catalog)

    private fun ev(day: Int, vid: String, tier: Int?, discomfort: Boolean = false) =
        SessionEvidence(
            sessionId = "s$day$vid",
            variationId = vid,
            familyId = catalog.variation(vid)!!.familyId,
            day = day,
            prescribedTier = tier,
            completedWorkBlocks = 2,
            skippedOrPartial = false,
            anyBelow = false,
            discomfort = discomfort,
            discomfortReportedDay = if (discomfort) day else null,
            easierOverride = false,
            assumedBlocks = 0,
            confirmedBlocks = 2,
            minQualifyingBlocks = 2,
        )

    @Test fun cleanSessionAboveEasierLevelEndsTheHold() {
        val actions = listOf(UserAction.SelfAssessment(0, "pushup-std", 3))
        val reported = engine.replay(listOf(ev(1, "pushup-std", 3, discomfort = true)), actions)
        kotlin.test.assertNotNull(reported.holdFor("pushup"))
        kotlin.test.assertEquals(2, reported.holdFor("pushup")!!.easierAcceptedTier)

        // Owner scenario (R3b): next session done clean at level 3 (ABOVE easier level 2) ends the hold.
        val cleared = engine.replay(
            listOf(
                ev(1, "pushup-std", 3, discomfort = true),
                ev(3, "pushup-std", 3, discomfort = false),
            ),
            actions,
        )
        kotlin.test.assertNull(cleared.holdFor("pushup"))
    }

    @Test fun reportThenRemoveGivesSameSnapshotAsNeverReportedAndSurvivesBackup() {
        val plan = WorkoutPlan(
            id = "p1",
            routineId = "r",
            routineRevision = 1,
            catalogVersion = catalog.catalogVersion,
            createdAtEpochMs = 1L,
            profileId = "home",
            requestedDurationSeconds = 600,
            plannedDurationSeconds = 600,
            focus = setOf(StrengthFocus.FULL_BODY),
            stretchOn = false,
            goalId = "general",
            rounds = 2,
            changesExplained = emptyList(),
            warnings = emptyList(),
            needsAcceptance = false,
            usesDraftContent = false,
            blocks = listOf(
                TimelineBlock("b1", BlockType.WORK, 30, 1, "push", "pushup-std", target = Target(TargetType.REPS, 10), prescriptionTier = 3),
                TimelineBlock("b2", BlockType.WORK, 30, 2, "push", "pushup-std", target = Target(TargetType.REPS, 10), prescriptionTier = 3),
            ),
        )
        val exec = mapOf("b1" to Execution.COMPLETED, "b2" to Execution.COMPLETED)
        val achieved = mapOf<String, Int?>("b1" to 10, "b2" to 10)
        val cleanRows = listOf(FeedbackRow("pushup-std", null, 1, Rating.MET, discomfort = false, actualReps = null))
        val reportedRows = listOf(
            FeedbackRow("pushup-std", null, 1, Rating.MET, discomfort = false, actualReps = null),
            FeedbackRow("pushup-std", "b1", 2, Rating.MET, discomfort = true, actualReps = 10),
            FeedbackRow("pushup-std", "b2", 2, Rating.MET, discomfort = true, actualReps = 10),
        )
        val removedRows = reportedRows + listOf(
            FeedbackRow("pushup-std", "b1", 3, Rating.MET, discomfort = false, actualReps = 10),
            FeedbackRow("pushup-std", "b2", 3, Rating.MET, discomfort = false, actualReps = 10),
        )

        fun snapshotFor(rows: List<FeedbackRow>): ProgressSnapshot {
            val resolved = resolveFeedback(plan, exec, rowFeedback = effectiveFeedback(plan, achieved, rows))
            val evs = deriveEvidence("s1", 1, plan, resolved, { catalog.variation(it)?.familyId ?: it }, { _, _ -> 2 })
            return engine.replay(evs, listOf(UserAction.SelfAssessment(0, "pushup-std", 3)))
        }

        val neverReported = snapshotFor(cleanRows)
        val whileReported = snapshotFor(reportedRows)
        val afterRemoved = snapshotFor(removedRows)
        kotlin.test.assertNotNull(whileReported.holdFor("pushup"))
        kotlin.test.assertNull(afterRemoved.holdFor("pushup"))
        kotlin.test.assertEquals(neverReported.variations, afterRemoved.variations)
        kotlin.test.assertEquals(neverReported.holds, afterRemoved.holds)
        kotlin.test.assertEquals(neverReported.activeInFamily, afterRemoved.activeInFamily)

        // Survives BackupPayload JSON round-trip
        val json = Json { ignoreUnknownKeys = true }
        val payload = BackupPayload(
            preferences = Preferences(),
            routines = emptyList(),
            sessions = listOf(
                SessionRecord("s1", "p1", 1000L, 2000L, "COMPLETED", listOf(
                    BlockRecord("b1", "pushup-std", "WORK", "MET", 30, 10),
                    BlockRecord("b2", "pushup-std", "WORK", "MET", 30, 10),
                )),
            ),
            plans = listOf(PlanRecord("p1", json.encodeToString(WorkoutPlan.serializer(), plan))),
            feedback = removedRows.map {
                FeedbackRecord("s1", it.variationId, it.revision, it.rating?.name ?: "MET", it.discomfort, false, 1000L, it.actualReps, it.blockId, it.actualHoldSeconds)
            },
            events = emptyList(),
            profiles = emptyList(),
        )
        val decoded = json.decodeFromString(BackupPayload.serializer(), json.encodeToString(BackupPayload.serializer(), payload))
        val restoredRows = decoded.feedback.map {
            FeedbackRow(it.variationId, it.blockId, it.revision, Rating.valueOf(it.rating), it.discomfort, it.actualReps, it.actualHoldSeconds)
        }
        val restoredSnap = snapshotFor(restoredRows)
        kotlin.test.assertNull(restoredSnap.holdFor("pushup"))
        kotlin.test.assertEquals(neverReported.variations, restoredSnap.variations)
    }
}
