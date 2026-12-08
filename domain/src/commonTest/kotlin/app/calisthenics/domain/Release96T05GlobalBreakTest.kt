package app.calisthenics.domain

import app.calisthenics.domain.content.parseCatalog
import app.calisthenics.domain.equipment.SeedProfiles
import app.calisthenics.domain.feedback.SessionEvidence
import app.calisthenics.domain.model.*
import app.calisthenics.domain.planner.*
import app.calisthenics.domain.progression.ProgressionEngine
import app.calisthenics.domain.progression.UserAction
import app.calisthenics.domain.routine.SessionDraft
import kotlin.test.Test

class Release96T05GlobalBreakTest {
    private val catalog: Catalog by lazy { parseCatalog(fixtureText("content/starter/catalog.json")) }
    private val engine: ProgressionEngine by lazy { ProgressionEngine(catalog) }

    private fun ev(day: Int, vid: String, tier: Int = 3, completed: Int = 3, reentryFrom: Int? = null) =
        SessionEvidence(
            sessionId = "s-$day-$vid",
            variationId = vid,
            familyId = catalog.variation(vid)!!.familyId,
            day = day,
            prescribedTier = tier,
            completedWorkBlocks = completed,
            skippedOrPartial = false,
            anyBelow = false,
            discomfort = false,
            discomfortReportedDay = null,
            easierOverride = false,
            assumedBlocks = 0,
            confirmedBlocks = completed,
            minQualifyingBlocks = 2,
            reentryFromTier = reentryFrom,
        )

    private fun planSingle(vid: String, progress: app.calisthenics.domain.progression.ProgressSnapshot, nowDay: Int): WorkoutPlan {
        val v = catalog.variation(vid)!!
        val routine = Routine("r", 1, "Single", listOf(RoutineSlot("slot1", v.patterns.first(), v.areas.first(), vid)))
        val draft = SessionDraft(
            durationSeconds = 30 * 60,
            stretchOn = false,
            stretchAreas = emptySet(),
            warmupOn = false,
            cooldownOn = false,
            focus = setOf(StrengthFocus.FULL_BODY),
            profileId = SeedProfiles.home.id,
            rounds = 3,
        )
        return (generate(PlanInput("p", 0L, nowDay, catalog, routine, draft, SeedProfiles.home, progress = progress)) as PlanResult.Ready).plan
    }

    @Test fun rotatedExerciseUnused18DaysWhileTrainingOtherExercisesDoesNotDrop() {
        // Exercise B (walking-lunge) trained on day 1; Exercise A (pushup-standard) trained on days 4, 8, 12, 16.
        // Planning on day 19 (18 days since walking-lunge, 3 days since last workout) -> NO drop!
        val snap = engine.replay(
            listOf(
                ev(1, "walking-lunge", 4),
                ev(4, "pushup-standard", 3),
                ev(8, "pushup-standard", 3),
                ev(12, "pushup-standard", 3),
                ev(16, "pushup-standard", 3),
            ),
            listOf(
                UserAction.SelfAssessment(0, "walking-lunge", 4),
                UserAction.SelfAssessment(0, "pushup-standard", 3),
            ),
        )
        assertNull(snap.reentryNeeded("walking-lunge", 19, catalog))
        val plan = planSingle("walking-lunge", snap, 19)
        val block = plan.blocks.first { it.type == BlockType.WORK }
        assertEquals(4, block.prescriptionTier)
        assertNull(block.reentryFromTier)
        assertTrue(plan.notes.none { it.kind == NoteKind.RETURN })
        assertFalse(plan.needsAcceptance)
    }

    @Test fun multiRouteAlternateUnused18DaysWhileTrainingDoesNotDrop() {
        val snap = engine.replay(
            listOf(
                ev(1, "pallof-press", 3),
                ev(10, "pushup-standard", 3),
                ev(17, "pushup-standard", 3),
            ),
            listOf(UserAction.SelfAssessment(0, "pallof-press", 3), UserAction.SelfAssessment(0, "pushup-standard", 3)),
        )
        assertNull(snap.reentryNeeded("pallof-press", 19, catalog))
    }

    @Test fun fourteenDayTotalBreakDropsOneLevelOnFirstWorkoutOnly() {
        val acts = listOf(
            UserAction.SelfAssessment(0, "pushup-standard", 4),
            UserAction.SelfAssessment(0, "squat-air", 3),
        )
        val beforeBreak = engine.replay(
            listOf(ev(1, "pushup-standard", 4), ev(1, "squat-air", 3)),
            acts,
        )
        // 13 days: no break yet
        assertNull(beforeBreak.reentryNeeded("pushup-standard", 14, catalog))
        assertNull(beforeBreak.reentryNeeded("squat-air", 14, catalog))

        // 14 days (day 15): Workout 1 back plans every exercise > L1 one level easier
        assertEquals(3, beforeBreak.reentryNeeded("pushup-standard", 15, catalog))
        assertEquals(2, beforeBreak.reentryNeeded("squat-air", 15, catalog))
        val plan1 = planSingle("pushup-standard", beforeBreak, 15)
        val b1 = plan1.blocks.first { it.type == BlockType.WORK }
        assertEquals(3, b1.prescriptionTier)
        assertEquals(4, b1.reentryFromTier)
        assertTrue(plan1.notes.any { it.kind == NoteKind.RETURN })
        assertTrue(plan1.needsAcceptance)

        // Option A: once Workout 1 back is completed on day 15 (even if only pushup was done),
        // Workout 2 on day 17 has NO break drop on squat-air either!
        val afterWorkout1 = engine.replay(
            listOf(
                ev(1, "pushup-standard", 4),
                ev(1, "squat-air", 3),
                ev(15, "pushup-standard", 3, reentryFrom = 4),
            ),
            acts,
        )
        assertEquals(3, afterWorkout1.tierFor("pushup-standard"))
        assertEquals(15, afterWorkout1.variations.getValue("pushup-standard").backFromBreakDay)
        assertNull(afterWorkout1.reentryNeeded("pushup-standard", 17, catalog))
        assertNull(afterWorkout1.reentryNeeded("squat-air", 17, catalog))
        val plan2 = planSingle("squat-air", afterWorkout1, 17)
        assertEquals(3, plan2.blocks.first { it.type == BlockType.WORK }.prescriptionTier)
        assertFalse(plan2.needsAcceptance)
    }

    @Test fun levelOneAfterTotalBreakDoesNotDropOrSetNeedsAcceptance() {
        val snap = engine.replay(
            listOf(ev(1, "pushup-standard", 1)),
            listOf(UserAction.SelfAssessment(0, "pushup-standard", 1)),
        )
        assertNull(snap.reentryNeeded("pushup-standard", 20, catalog))
        val plan = planSingle("pushup-standard", snap, 20)
        val block = plan.blocks.first { it.type == BlockType.WORK }
        assertEquals(1, block.prescriptionTier)
        assertNull(block.reentryFromTier)
        assertFalse("tier 1 cannot drop so needsAcceptance must stay false", plan.needsAcceptance)
    }
}
