package app.calisthenics.domain

import app.calisthenics.domain.content.parseCatalog
import app.calisthenics.domain.feedback.Execution
import app.calisthenics.domain.feedback.Feedback
import app.calisthenics.domain.feedback.SessionEvidence
import app.calisthenics.domain.feedback.deriveEvidence
import app.calisthenics.domain.feedback.resolveFeedback
import app.calisthenics.domain.model.BlockType
import app.calisthenics.domain.model.Side
import app.calisthenics.domain.model.StrengthFocus
import app.calisthenics.domain.model.TimelineBlock
import app.calisthenics.domain.model.WorkoutPlan
import app.calisthenics.domain.progression.*
import app.calisthenics.domain.session.*
import kotlin.test.Test

/** The end screen compares the progress before this session with the progress after it (replay without / with the session's evidence). */
class SessionProgressSummaryTest {
    private val c = parseCatalog(fixtureText("content/starter/catalog.json"))
    private val engine = ProgressionEngine(c)
    private val std = "pushup-standard"

    private fun ev(day: Int, vid: String, tier: Int, below: Boolean = false, pain: Boolean = false, shortfall: Int? = null) =
        SessionEvidence("s$day$vid", vid, c.variation(vid)!!.familyId, day, tier, 3, false, below, pain, if (pain) day else null, false, 3, 0, 2,
            progressionRouteId = "pushup", shortfallValue = shortfall)

    /** [days] are the earlier sessions; the last of [days] is "this session": before = without it, after = with it. */
    private fun summary(vid: String, tier: Int, days: List<Int>, mk: (Int) -> SessionEvidence = { ev(it, vid, tier) }): SessionProgressSummary {
        val act = listOf(UserAction.SelfAssessment(0, vid, tier))
        val all = days.map(mk)
        val before = engine.replay(all.dropLast(1), act)
        val after = engine.replay(all, act)
        return summarizeSessionProgress(c, before, after, listOf(vid))
    }

    @Test fun aLevelUpNamesTheNewLevelAndLightsTheNewStar() {
        val s = summary(std, 3, listOf(0, 5, 10))
        val e = s.exercises.single()
        assertEquals(4, e.leveledUpTo); assertEquals(4, e.tier)
        assertEquals(2, e.starsBefore); assertEquals(3, e.stars)
        assertFalse(e.mastered); assertEquals(listOf(e), s.levelUps); assertTrue(s.hasUnlocks)
        // 9.3: the card says why the level was reached (three good sessions at level 3, all filled), not progress towards level 5
        assertEquals(LevelProgress(3, 3, false, 4, finished = true), e.progress); assertEquals(LevelUpBy.STREAK, e.levelUpBy)
    }

    @Test fun aLevelReachedOnTheWeeklyPathShowsFourOfFour() {
        // 9.6 D6: 4-in-30 weekly path dropped; 3 sessions inside 28 days (0, 10, 20) already advance with 3 of 3.
        val e = summary(std, 3, listOf(0, 10, 20)).exercises.single()
        assertEquals(4, e.leveledUpTo); assertEquals(LevelUpBy.STREAK, e.levelUpBy)
        assertEquals(LevelProgress(3, 3, false, 4, finished = true), e.progress)
    }

    @Test fun twoLevelUpsByStreakLookTheSameWhateverTheEngineDoesWithTheStreak() {
        // the engine clears the streak after a level-up (0 of 3); the card must not depend on that
        val e = summary(std, 1, listOf(0, 4, 8)).exercises.single()
        assertEquals(2, e.leveledUpTo)
        assertEquals(LevelProgress(3, 3, false, 2, finished = true), e.progress)
    }

    /** Typed reps that already met level 3's targets: the level is adopted at once, with one good session towards level 4. */
    @Test fun aLevelReachedByDemonstratedRepsSaysSoAndKeepsTheNormalDots() {
        val policy = c.policyForVariation(std)!!
        val plan = WorkoutPlan("p3", "usual", 1, 1, 0, "home", 180, 180, setOf(StrengthFocus.FULL_BODY), false, null, 3, emptyList(), emptyList(), false,
            false, emptyList(), progressionEvidenceVersion = 1, progressionPolicies = mapOf(std to policy))
        val work = List(3) { i -> TimelineBlock("w${i + 1}", BlockType.WORK, 90, i + 1, "push", std, side = Side.NONE, target = policy.tier(3).target, prescriptionTier = 3, freeTarget = false) }
        val full = plan.copy(blocks = work)
        val logs = work.associate { it.id to Feedback(actualReps = policy.tier(3).target.value) }
        val outcomes = resolveFeedback(full, work.associate { it.id to Execution.COMPLETED }, logs)
        val ev = deriveEvidence("s5", 5, full, outcomes, { c.variation(it)?.familyId ?: it }, { v, t -> c.policyForVariation(v)?.tier(t ?: 1)?.minQualifyingBlocks ?: 2 },
            loggedBlockIds = work.map { it.id }.toSet(), effectivePolicyOf = { c.policyForVariation(it) })
        val act = listOf(UserAction.SelfAssessment(0, std, 1))
        val e = summarizeSessionProgress(c, engine.replay(emptyList(), act), engine.replay(ev, act), listOf(std)).exercises.single()
        // 9.4 F5: the first session of an exercise is its starting level, not an unlock (the dots are unchanged)
        assertNull(e.leveledUpTo); assertEquals(LevelNote.STARTING, e.levelNote); assertEquals(3, e.tier)
        assertEquals(LevelProgress(1, 3, false, 4), e.progress)
    }

    @Test fun anExerciseThatDidNotLevelUpHasNoLevelUpBy() {
        assertNull(summary(std, 3, listOf(0, 5)).exercises.single().levelUpBy)
    }

    @Test fun aMasteredExerciseNamesTheNextStepOfItsRouteWhenTheRouteMovedOn() {
        // 9.6 D2: pushup-archer is SLOW_STEP (2 clean sessions at L5 master it)
        val archer = "pushup-archer"
        val now = summary(archer, 5, listOf(0, 5)).exercises.single()
        assertTrue(now.mastered); assertEquals("pushup-one-arm-elevated", now.nextVariationId)
        // mastered before this session: still named
        val act = listOf(UserAction.SelfAssessment(0, archer, 5))
        val days = listOf(0, 5, 10)
        val all = days.map { ev(it, archer, 5) }
        val s = summarizeSessionProgress(c, engine.replay(all.dropLast(1), act), engine.replay(all, act), listOf(archer)).exercises.single()
        assertFalse(s.mastered); assertTrue(s.masteredAlready); assertEquals("pushup-one-arm-elevated", s.nextVariationId)
    }

    @Test fun noNextStepWhenTheRouteEndsOrTheExerciseIsNotMastered() {
        val last = c.progressionRoutes.first { it.id == "pushup" }.mainPath.last()
        assertNull(summary(last, 5, listOf(0, 5, 10)).exercises.single().nextVariationId)
        assertNull(summary(std, 3, listOf(0, 5, 10)).exercises.single().nextVariationId)
    }

    @Test fun masteringTheTopLevelOfARouteAlsoUnlocksTheNextExercise() {
        val s = summary(std, 5, listOf(0, 5, 10))
        val e = s.exercises.single()
        assertTrue(e.mastered); assertTrue(e.masteredAlready); assertNull(e.progress)
        assertEquals(listOf(e), s.mastered); assertTrue(s.levelUps.isEmpty())
        val next = s.newExercises.first()
        assertEquals("pushup-feet-elevated", next.variationId); assertEquals(std, next.unlockedBy)
        assertTrue(s.newExercises.size <= 3)
    }

    @Test fun anExerciseAlreadyMasteredIsNotMasteredAgain() {
        val act = listOf(UserAction.SelfAssessment(0, std, 5))
        val first = engine.replay(listOf(ev(0, std, 5), ev(5, std, 5), ev(10, std, 5)), act)
        val later = engine.replay(listOf(ev(0, std, 5), ev(5, std, 5), ev(10, std, 5), ev(12, std, 5)), act)
        val s = summarizeSessionProgress(c, first, later, listOf(std))
        assertFalse(s.exercises.single().mastered); assertTrue(s.exercises.single().masteredAlready); assertTrue(s.newExercises.isEmpty())
    }

    @Test fun progressCountsGoodSessionsOnTheFourteenDayPath() {
        val one = summary(std, 3, listOf(0)).exercises.single().progress!!
        assertEquals(LevelProgress(1, 3, false, 4), one)
        val two = summary(std, 3, listOf(0, 5)).exercises.single().progress!!
        assertEquals(LevelProgress(2, 3, false, 4), two)
        assertNull(summary(std, 3, listOf(0, 5)).exercises.single().leveledUpTo)
        assertFalse(summary(std, 3, listOf(0, 5)).hasUnlocks)
    }

    @Test fun aWeeklyRhythmShowsTheFourInThirtyDaysPath() {
        // 9.6 D6: single 3-in-28-days path (0, 7 = 2 of 3; 3rd session at day 14 advances)
        val p = summary(std, 3, listOf(0, 7)).exercises.single().progress!!
        assertEquals(LevelProgress(2, 3, false, 4), p)
    }

    @Test fun theCloserPathWinsAndATieStaysOnTheFastOne() {
        assertEquals(LevelProgress(2, 3, false, 4), levelProgress(listOf(0, 3), 3))
        assertEquals(LevelProgress(0, 3, false, 4), levelProgress(emptyList(), 3))
        assertEquals(LevelProgress(3, 3, false, 6), levelProgress(listOf(0, 10, 20), 5))
    }

    @Test fun discomfortSaysEasierNextTimeAndShowsNoDots() {
        val s = summary(std, 3, listOf(0, 4)) { if (it == 4) ev(it, std, 3, pain = true) else ev(it, std, 3) }
        val e = s.exercises.single()
        assertTrue(e.easierNextTime); assertNull(e.progress); assertFalse(e.levelKept)
    }

    @Test fun aShortfallGivesTheLowestSetAsNextTargetAndKeepsTheLevel() {
        // 9.7 D5: big miss (4 vs L3=8 on 4/6/8/10/12) moves to level 1 (target 4) with stars kept
        val s = summary(std, 3, listOf(0, 4)) { if (it == 4) ev(it, std, 3, below = true, shortfall = 4) else ev(it, std, 3) }
        val e = s.exercises.single()
        assertEquals(1, e.tier); assertTrue(e.movedToLowerLevel); assertFalse(e.levelKept); assertNull(e.leveledUpTo)
    }

    @Test fun belowTargetWithoutALoweredTargetStillSaysLevelKept() {
        val s = summary(std, 3, listOf(0, 4)) { if (it == 4) ev(it, std, 3, below = true) else ev(it, std, 3) }
        assertTrue(s.exercises.single().levelKept); assertNull(s.exercises.single().nextTarget)
    }

    @Test fun exercisesWithoutLevelsAreListedWithoutProgress() {
        val stretch = c.variations.first { c.policyForVariation(it.id) == null }.id
        val before = engine.replay(emptyList(), emptyList())
        val s = summarizeSessionProgress(c, before, before, listOf(stretch))
        assertFalse(s.exercises.single().hasProgression); assertNull(s.exercises.single().progress)
        assertFalse(s.hasUnlocks)
    }

    @Test fun anExerciseNeverTrainedBeforeIsNotALevelUp() {
        val before = engine.replay(emptyList(), emptyList())
        val after = engine.replay(listOf(ev(0, std, 1)), emptyList())
        val e = summarizeSessionProgress(c, before, after, listOf(std)).exercises.single()
        assertNull(e.leveledUpTo); assertFalse(e.mastered); assertTrue(e.hasProgression)
    }

    // 9.2: the next main step of the exercise the person still trains is not announced as "new"; the route moving on to it is
    private val split = "split-squat"
    private val bulgarian = "split-squat-bulgarian"
    private fun squatEv(day: Int, tier: Int) =
        SessionEvidence("s$day$split", split, c.variation(split)!!.familyId, day, tier, 3, false, false, false, null, false, 3, 0, 2, progressionRouteId = "squat")

    @Test fun reachingSplitSquatTierThreeDoesNotAnnounceTheBulgarianSplitSquat() {
        val s = summary(split, 3, listOf(0, 5, 10)) { squatEv(it, 3) }
        assertTrue(s.newExercises.none { it.variationId == bulgarian })
    }

    @Test fun movingOnAfterSplitSquatMasteryAnnouncesTheBulgarianSplitSquat() {
        val s = summary(split, 5, listOf(0, 5, 10)) { squatEv(it, 5) }
        assertTrue(s.exercises.single().mastered)
        val next = s.newExercises.firstOrNull { it.variationId == bulgarian }
        assertEquals(split, next?.unlockedBy)
    }

    @Test fun unrelatedPrerequisitesMetThisSessionAreStillAnnounced() {
        val s = summary(split, 5, listOf(0, 5, 10)) { squatEv(it, 5) }
        assertTrue(s.newExercises.isNotEmpty())
    }

    // ---- 9.4 L2: the card's two progress lines, starting level, back after a break, a level earned again ----
    private fun evOf(vid: String, route: String, day: Int, tier: Int, below: Boolean = false, shortfall: Int? = null, reentryFrom: Int? = null) =
        SessionEvidence("s$day$vid", vid, c.variation(vid)!!.familyId, day, tier, 3, false, below, false, null, false, 3, 0, 2, progressionRouteId = route, shortfallValue = shortfall, reentryFromTier = reentryFrom)

    /** [reentry]: day -> the level the planner lowered from on that day's plan (9.4 L1b: only planner-marked re-entry plans count). */
    private fun summaryOf(vid: String, route: String, start: Int, sessions: List<Pair<Int, Int>>, miss: Map<Int, Int> = emptyMap(), reentry: Map<Int, Int> = emptyMap()): ExerciseProgress {
        val act = listOf(UserAction.SelfAssessment(0, vid, start))
        val all = sessions.map { (day, tier) -> evOf(vid, route, day, tier, below = day in miss, shortfall = miss[day], reentryFrom = reentry[day]) }
        return summarizeSessionProgress(c, engine.replay(all.dropLast(1), act), engine.replay(all, act), listOf(vid)).exercises.single()
    }

    @Test fun aFirstMissAtTheLevelTargetSaysTheSameTargetAgain() {
        // 9.6 D2/D3: chinup-full is SLOW_STEP (L3 = 5); 1 good session keeps workingTarget=5, then a 1-rep miss (4) holds 5 again.
        val e = summaryOf("chinup-full", "pullup", 3, listOf(0 to 3, 5 to 3), miss = mapOf(5 to 4))
        assertEquals(NextTime(5, false, NextTimeKind.AGAIN), e.nextTime)
        assertTrue(e.levelKept); assertEquals(LevelNote.NONE, e.levelNote)
    }

    @Test fun aLoweredTargetSaysThenBackToTheLevelTarget() {
        // 9.7 D5: larger miss moves pullup-full from L3 (5) to L1 (2) with workingTarget = 2, no overlap
        val e = summaryOf("pullup-full", "pullup", 3, listOf(0 to 3, 5 to 3), miss = mapOf(5 to 2))
        assertEquals(1, e.tier)
        assertTrue(e.movedToLowerLevel)
        assertEquals(NextTime(2, false, NextTimeKind.NORMAL), e.nextTime)
    }

    @Test fun theNextTimeNumberIsTheRampTheDotsAreCountedAtTheLevelTarget() {
        // 9.6 D2: pullup-full is SLOW_STEP (no ramp; 2 clean sessions at 5 -> 6). Standard exercise (calf-raise) ramps inside a level.
        val e = summaryOf("pullup-full", "pullup", 3, listOf(0 to 3, 40 to 3))
        assertEquals(NextTime(5, false, NextTimeKind.NORMAL), e.nextTime)
        assertEquals(LevelProgress(1, 2, false, 4), e.progress)
        assertEquals(5, e.levelTarget); assertEquals(6, e.nextStepTarget); assertEquals(LevelNote.NONE, e.levelNote)
    }

    @Test fun zeroGoodSessionsAfterTwoMissesLowersTheTargetByOneAndShowsNoRamp() {
        // 9.7 D5: two small misses (4 at 5) move pullup-full from L3 (5) to L2 (4), workingTarget = 4, no overlap
        val e = summaryOf("pullup-full", "pullup", 3, listOf(0 to 3, 5 to 3), miss = mapOf(0 to 4, 5 to 4))
        assertEquals(2, e.tier)
        assertEquals(0, e.progress!!.have)
        assertEquals(NextTime(4, false, NextTimeKind.NORMAL), e.nextTime)
    }

    @Test fun anArcherLevelUpByStreakKeepsTheFinishedLineAndIsAnUnlock() {
        // 9.6 D2: pushup-archer is SLOW_STEP: L4 (8) -> 9 (2 sessions) -> L5 (10) (2 sessions) = 4 sessions
        val e = summaryOf("pushup-archer", "pushup", 4, listOf(0 to 4, 5 to 4, 10 to 4, 15 to 4))
        assertEquals(5, e.leveledUpTo); assertEquals(LevelNote.NONE, e.levelNote)
        assertEquals(LevelProgress(2, 2, false, 5, finished = true), e.progress)
        assertEquals(4, e.stars)
    }

    @Test fun theFirstSessionOfAnExerciseIsTheStartingLevelNotAnUnlock() {
        val e = summaryOf("pullup-full", "pullup", 3, listOf(0 to 3))
        assertEquals(LevelNote.STARTING, e.levelNote); assertEquals(3, e.tier)
        assertNull(e.leveledUpTo); assertNull(e.levelUpBy)
        assertEquals(LevelProgress(1, 2, false, 4), e.progress)
        assertNotNull(e.nextTime)
    }

    @Test fun aSessionDoneOneLevelDownAfterABreakIsBackAfterABreak() {
        // 9.6 D2: pullup-full is SLOW_STEP: L3 (5) -> 6 (2) -> 7 (2) -> L4 (8) (2) = 6 sessions; day 40 is break-day session at L3
        val e = summaryOf("pullup-full", "pullup", 3, listOf(0 to 3, 3 to 3, 6 to 3, 9 to 3, 12 to 3, 15 to 3, 40 to 3), reentry = mapOf(40 to 4))
        assertEquals(3, e.tier); assertEquals(LevelNote.BACK_AFTER_BREAK, e.levelNote); assertNull(e.leveledUpTo)
    }

    @Test fun aLevelHeldBeforeAndEarnedAgainIsNotAnUnlock() {
        val e = summaryOf("pullup-full", "pullup", 3,
            listOf(0 to 3, 3 to 3, 6 to 3, 9 to 3, 12 to 3, 15 to 3, 40 to 3, 43 to 3, 46 to 3, 49 to 3, 52 to 3, 55 to 3), reentry = mapOf(40 to 4))
        assertEquals(4, e.tier); assertEquals(LevelNote.AGAIN, e.levelNote)
        assertNull(e.leveledUpTo); assertNull(e.levelUpBy)
        assertEquals(LevelProgress(2, 2, false, 4, finished = true), e.progress)
    }

    @Test fun theNextExerciseShowsItsRealLevel() {
        val archer = "pushup-archer"; val next = "pushup-one-arm-elevated"
        val act = listOf(UserAction.SelfAssessment(0, archer, 5), UserAction.SelfAssessment(0, next, 3))
        val all = listOf(0, 5, 10, 14).map { evOf(archer, "pushup", it, 5) } + evOf(next, "pushup", 15, 3)
        val s = summarizeSessionProgress(c, engine.replay(all.dropLast(2), act), engine.replay(all.dropLast(1), act), listOf(archer)).exercises.single()
        assertEquals(next, s.nextVariationId); assertEquals(3, s.nextVariationTier)
    }

}
