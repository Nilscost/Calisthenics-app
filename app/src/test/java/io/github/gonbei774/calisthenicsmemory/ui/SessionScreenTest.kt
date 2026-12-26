package io.github.gonbei774.calisthenicsmemory.ui

import android.app.Application
import android.content.Intent
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.SemanticsActions
import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.test.core.app.ApplicationProvider
import app.calisthenics.domain.equipment.SeedProfiles
import app.calisthenics.domain.model.BlockType
import app.calisthenics.domain.model.Catalog
import app.calisthenics.domain.model.EquipmentItem
import app.calisthenics.domain.model.EquipmentProfile
import app.calisthenics.domain.model.TargetType
import app.calisthenics.domain.model.TimelineBlock
import app.calisthenics.domain.model.WorkoutPlan
import app.calisthenics.domain.routine.Presets
import app.calisthenics.domain.routine.resolveSaved
import app.calisthenics.domain.routine.settingsFor
import app.calisthenics.domain.model.WorkoutFormat
import app.calisthenics.domain.planner.PlanResult
import app.calisthenics.domain.planner.TrainSettings
import app.calisthenics.domain.planner.buildTrainPlan
import app.calisthenics.domain.planner.buildFixedProgramPlan
import app.calisthenics.domain.planner.FixedProgramPlanResult
import app.calisthenics.domain.progression.ProgressSnapshot
import app.calisthenics.domain.routine.StarterRoutine
import app.calisthenics.domain.session.*
import io.github.gonbei774.calisthenicsmemory.session.SessionBus
import io.github.gonbei774.calisthenicsmemory.R
import io.github.gonbei774.calisthenicsmemory.session.WorkoutSessionService
import io.github.gonbei774.calisthenicsmemory.ui.session.SessionScreen
import io.github.gonbei774.calisthenicsmemory.ui.session.LiveScreen
import io.github.gonbei774.calisthenicsmemory.ui.session.loggerBlock
import io.github.gonbei774.calisthenicsmemory.ui.session.repLoggerBlock
import io.github.gonbei774.calisthenicsmemory.ui.session.sessionDisplayName
import io.github.gonbei774.calisthenicsmemory.ui.session.sessionDisplayNames
import app.calisthenics.domain.model.Side
import app.calisthenics.domain.model.Target
import io.github.gonbei774.calisthenicsmemory.ui.theme.CalisthenicsMemoryTheme
import io.github.gonbei774.calisthenicsmemory.ui.train.loadCatalog
import org.junit.After
import org.junit.Assert.*
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.Shadows.shadowOf
import org.robolectric.annotation.Config

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34], qualifiers = "w411dp-h891dp-xxhdpi")
class SessionScreenTest {
    @get:Rule val rule = createComposeRule()
    private val app: Application get() = ApplicationProvider.getApplicationContext()
    private val catalog by lazy { loadCatalog(app) }
    private val plan by lazy {
        val none = ProgressSnapshot(emptyMap(), emptyMap(), emptyMap(), emptyList())
        (buildTrainPlan(catalog, StarterRoutine.routine.copy(id = "test-plan"), none, SeedProfiles.home, TrainSettings(rounds = 2, stretchOn = true)) as PlanResult.Ready).plan.copy(id = "plan-1")
    }

    @Before fun setUp() { SessionBus.clear(); SessionBus.names = catalog.variations.associate { it.id to it.name } }
    @After fun tearDown() { SessionBus.clear() }

    /** The session at the start of block [index], every earlier block completed (real reducer, no shortcuts). */
    private fun stateAt(index: Int): SessionState {
        var s = reduce(newSession("S", plan), SessionEvent.Start(0)).state
        var now = 0L
        repeat(index) { now += plan.blocks[it].durationSeconds * 1000L; s = reduce(s, SessionEvent.Tick(now)).state }
        return s
    }

    /** The session at the start of block [index] of [p]. */
    private fun stateAt(p: WorkoutPlan, index: Int): SessionState {
        var s = reduce(newSession("S", p), SessionEvent.Start(0)).state
        var now = 0L
        repeat(index) { now += p.blocks[it].durationSeconds * 1000L; s = reduce(s, SessionEvent.Tick(now)).state }
        return s
    }

    private fun show(s: SessionState, onExit: () -> Unit = {}) {
        SessionBus.publish(s)
        rule.setContent { CalisthenicsMemoryTheme(darkTheme = false) { SessionScreen(onExit = onExit) } }
        rule.waitForIdle()
    }

    private fun showLive(s: SessionState, catalogOverride: Catalog) {
        rule.setContent { CalisthenicsMemoryTheme(darkTheme = false) { LiveScreen(s, 0L, Modifier, catalogOverride) } }
        rule.waitForIdle()
    }

    private fun firstRecovery() = plan.blocks.indexOfFirst { it.type == BlockType.STRETCH || it.type == BlockType.PASSIVE_RECOVERY }

    @Test fun savedWorkoutWithSyntheticHeldDemonstrationShowsWrittenInstructionsInsteadOfItsClip() {
        val v = catalog.variation("pushup-standard")!!.copy(
            demonstrationHold = true,
            instructions = listOf("Synthetic cue one", "Synthetic cue two"),
        )
        app.assets.open("demos/${v.id}.mp4").use { assertTrue("fixture needs the real bundled clip", it.read() >= 0) }
        val syntheticCatalog = catalog.copy(variations = catalog.variations.map { if (it.id == v.id) v else it })
        val savedPlan = plan.copy(
            blocks = listOf(TimelineBlock("held-work", BlockType.WORK, 30, variationId = v.id)),
            plannedDurationSeconds = 30,
            rounds = 1,
        )
        showLive(stateAt(savedPlan, 0), syntheticCatalog)
        rule.onNodeWithTag("session_demo_held").assertExists()
        rule.onNodeWithText("Synthetic cue one").assertExists()
        rule.onNodeWithText("Synthetic cue two").assertExists()
        rule.onNodeWithContentDescription(app.getString(R.string.demo_clip_description)).assertDoesNotExist()
    }
    private fun lastIntent(): Intent { val i = shadowOf(app).nextStartedService; assertNotNull("no service command was sent", i); return i }

    @Test fun workBlockShowsNameTargetRingDoneAndTheRepLogger() {
        show(stateAt(0))
        rule.onNodeWithTag("session_title").assertTextEquals("Incline Push-Up")
        rule.onNodeWithTag("session_target").assertTextContains("reps", substring = true)
        rule.onNodeWithTag("session_time").assertExists()
        rule.onNodeWithTag("session_done").assertIsDisplayed().assertIsEnabled()
        // R7-T03 (D3): a rep exercise is logged on its own work screen, prefilled with the target; no break DONE here
        rule.onNodeWithTag("logger").assertIsDisplayed()
        rule.onNodeWithTag("logger_value").assertTextEquals(plan.blocks[0].target!!.shownValue().toString())
        rule.onNodeWithTag("logger_unit").assertTextEquals("x")   // R7.2-T07 (F12): "8 x"
        rule.onNodeWithTag("session_next").assertExists()
    }

    @Test fun flowProgramHasTimerAndPauseButNoPerItemLoggerDoneOrSkip() {
        val program = catalog.fixedPrograms.first { it.id == "army-hsd" }
        val p = (buildFixedProgramPlan(catalog, program, SeedProfiles.home, flow = true) as FixedProgramPlanResult.Ready).plan
        val state = stateAt(p, 0)
        assertNull(repLoggerBlock(state))
        assertNull(loggerBlock(state))
        show(state)
        rule.onNodeWithTag("session_time").assertExists()
        rule.onNodeWithTag("session_pause").assertExists()
        rule.onNodeWithTag("logger").assertDoesNotExist()
        rule.onNodeWithTag("session_done").assertDoesNotExist()
        rule.onNodeWithTag("session_skip").assertDoesNotExist()
    }

    @Test fun nonFlowFourCoreLogsItsHoldOnTheCurrentExercise() {
        val program = catalog.fixedPrograms.first { it.id == "army-4c" }
        val p = (buildFixedProgramPlan(catalog, program, SeedProfiles.home, flow = false) as FixedProgramPlanResult.Ready).plan
        val firstHold = p.blocks.indexOfFirst { it.target?.type == TargetType.HOLD_SECONDS }
        assertTrue(firstHold >= 0)
        show(stateAt(p, firstHold))
        rule.onNodeWithTag("logger").assertIsDisplayed()
        rule.onNodeWithTag("logger_unit").assertTextEquals("s")
        rule.onNodeWithTag("session_done").assertIsDisplayed()
    }

    // R7-T03: holds keep logging on the break that follows (the rep exercises are logged on the work block)
    private val gym = EquipmentProfile("gym", "Gym", listOf(EquipmentItem("pullup-bar"), EquipmentItem("low-bar"), EquipmentItem("dip-support"),
        EquipmentItem("foot-anchor"), EquipmentItem("mat")), setOf("floor-space", "wall"))
    private val holdPlan by lazy {
        val none = ProgressSnapshot(emptyMap(), emptyMap(), emptyMap(), emptyList())
        val rr = Presets.recommended(catalog, gym)
        val r = resolveSaved(rr, settingsFor(rr, TrainSettings()))
        (buildTrainPlan(catalog, r.routine, none, gym, r.settings, edits = r.edits) as PlanResult.Ready).plan.copy(id = "plan-hold")
    }
    private val holdIdx get() = holdPlan.blocks.indexOfFirst { it.type == BlockType.WORK && it.target?.type == TargetType.HOLD_SECONDS }

    @Test fun afterAHoldTheBreakCarriesTheLoggerOnTop() {
        val i = holdIdx
        assertTrue(i >= 0)
        SessionBus.publish(stateAt(holdPlan, i + 1))
        rule.setContent { CalisthenicsMemoryTheme(darkTheme = false) { SessionScreen(onExit = {}) } }
        rule.waitForIdle()
        rule.onNodeWithTag("logger").assertIsDisplayed()
        rule.onNodeWithTag("logger_name").assertTextContains(SessionBus.names[holdPlan.blocks[i].variationId]!!, substring = true)
        rule.onNodeWithTag("logger_value").assertTextEquals(holdPlan.blocks[i].target!!.shownValue().toString())
        rule.onNodeWithTag("logger_unit").assertTextEquals("s")   // R7.2-T07 (F12): "30 s"
        rule.onNodeWithTag("session_done").assertDoesNotExist()
    }

    // The Prepare sheet shows what comes next; the hold just finished is one compact row (same tags) so it can still be corrected.
    private fun text(tag: String): String =
        (rule.onNodeWithTag(tag).fetchSemanticsNode().config.first { it.key.name == "Text" }.value as List<*>).first().toString()

    private fun variationNamed(name: String) = catalog.variations.first { it.name == name }

    /** A side plank hold (left), the 5 s Prepare block, then the split squat's left and right sides. */
    private val sidedPlan by lazy {
        val hold = holdPlan.blocks[holdIdx].copy(id = "h1", variationId = variationNamed("Side Plank (per side)").id, side = Side.LEFT, roundIndex = 1)
        val squat = variationNamed("Split Squat (per side)").id
        plan.copy(
            id = "plan-sided",
            blocks = listOf(
                hold,
                TimelineBlock("t1", BlockType.TRANSITION, 5),
                TimelineBlock("w1", BlockType.WORK, 30, variationId = squat, side = Side.LEFT, target = Target(TargetType.REPS, 8)),
                TimelineBlock("w2", BlockType.WORK, 30, variationId = squat, side = Side.RIGHT, target = Target(TargetType.REPS, 8)),
            ),
            plannedDurationSeconds = 95, rounds = 1,
        )
    }

    @Test fun prepareAfterAHoldShowsTheUpcomingExerciseFirstThenTheHoldAsACompactRow() {
        val st = stateAt(sidedPlan, 1)
        assertEquals("the hold before Prepare is the logger block", "h1", loggerBlock(st)?.id)
        show(st)
        assertEquals("Split Squat", text("session_name"))
        assertEquals("8 reps · Left side", text("session_target"))
        rule.onNodeWithTag("logger").assertIsDisplayed()
        assertEquals("Side Plank held", text("logger_name"))
        rule.onNodeWithTag("logger_unit").assertTextEquals("s")
        rule.onNodeWithTag("logger_value").assertTextEquals(sidedPlan.blocks[0].target!!.shownValue().toString())
        // the hold is not the headline any more: no big "Seconds you held" prompt
        rule.onAllNodesWithText("Seconds you held", substring = true).assertCountEquals(0)
        // the name comes before the target, and the target before the hold row
        val top = { tag: String -> rule.onNodeWithTag(tag).fetchSemanticsNode().positionInRoot.y }
        assertTrue(top("session_name") < top("session_target"))
        assertTrue(top("session_target") < top("logger"))
    }

    @Test fun theHoldCanStillBeCorrectedFromThePrepareSheet() {
        val shown = sidedPlan.blocks[0].target!!.shownValue()
        show(stateAt(sidedPlan, 1))
        rule.onNodeWithTag("logger_minus").performClick(); rule.waitForIdle()
        val intent = lastIntent()
        assertEquals(WorkoutSessionService.ACTION_LOG, intent.action)
        assertEquals("h1", intent.getStringExtra(WorkoutSessionService.EXTRA_BLOCK_ID))
        val step = if (shown >= 30) 5 else 1
        assertEquals(shown - step, intent.getIntExtra(WorkoutSessionService.EXTRA_REPS, -2))
        rule.onNodeWithTag("logger_value").assertTextEquals((shown - step).toString())
        rule.onNodeWithTag("logger_plus").performClick(); rule.waitForIdle()
        rule.onNodeWithTag("logger_value").assertTextEquals(shown.toString())
    }

    @Test fun prepareRemovesHeaderTitleAndShowsNextOverlayWithSideWithoutPerSide() {
        show(stateAt(sidedPlan, 1))
        rule.onNodeWithTag("session_title").assertDoesNotExist()
        rule.onNodeWithTag("session_next").assertDoesNotExist()
        rule.onNodeWithTag("session_caption").assertTextEquals("PREPARE")
        rule.onNodeWithTag("session_clip_veil").assertExists()
        assertEquals("Next: Split Squat — Left side", text("session_next_overlay"))
        rule.onAllNodesWithText("per side", substring = true, ignoreCase = true).assertCountEquals(0)
    }

    @Test fun prepareAfterRepsHasNoHoldRowAndStillNamesTheUpcomingExercise() {
        val i = plan.blocks.indices.first { plan.blocks[it].type == BlockType.TRANSITION && loggerBlock(stateAt(it)) == null }
        val st = stateAt(i)
        show(st)
        rule.onNodeWithTag("logger").assertDoesNotExist()
        val upcoming = plan.blocks[i].takeIf { it.variationId != null }
            ?: plan.blocks.drop(i + 1).first { it.type == BlockType.WORK && it.variationId != null }
        assertEquals(sessionDisplayNames(plan, SessionBus.names)[upcoming.variationId], text("session_name"))
        rule.onNodeWithTag("session_target").assertExists()
    }

    @Test fun restAndStretchAfterAHoldKeepTheBigHoldLoggerAsTheMainElement() {
        val st = stateAt(holdPlan, holdIdx + 1)
        assertTrue(st.currentBlock!!.type != BlockType.TRANSITION)
        show(st)
        rule.onNodeWithTag("logger").assertIsDisplayed()
        rule.onAllNodesWithText("Seconds you held", substring = true).assertCountEquals(1)
    }

    @Test fun thePerSideSuffixIsDroppedOnlyWhenASideIsShown() {
        assertEquals("Split Squat", sessionDisplayName("Split Squat (per side)", Side.LEFT))
        assertEquals("Split Squat", sessionDisplayName("Split Squat (per side)", Side.RIGHT))
        assertEquals("Split Squat (per side)", sessionDisplayName("Split Squat (per side)", Side.NONE))
        assertEquals("Split Squat (per side)", sessionDisplayName("Split Squat (per side)", Side.BOTH))
        assertEquals("Plank", sessionDisplayName("Plank", Side.LEFT))
        assertEquals("Per Side (per side) Lunge", sessionDisplayName("Per Side (per side) Lunge", Side.LEFT))
        val squat = variationNamed("Split Squat (per side)").id
        val plank = variationNamed("Side Plank (per side)").id
        val names = mapOf(squat to "Split Squat (per side)", plank to "Side Plank (per side)")
        val shown = sessionDisplayNames(sidedPlan, names)
        assertEquals("Split Squat", shown[squat])
        assertEquals("Side Plank", shown[plank])
        assertSame("a plan without sided blocks keeps the names untouched", names, sessionDisplayNames(sidedPlan.copy(blocks = sidedPlan.blocks.map { it.copy(side = Side.NONE) }), names))
    }

    @Test fun afterRepsTheBreakHasNoLoggerBecauseTheNumberWasLoggedOnTheWorkBlock() {
        show(stateAt(firstRecovery()))
        rule.onNodeWithTag("logger").assertDoesNotExist()
        rule.onNodeWithTag("break_done").assertIsDisplayed()
    }

    @Test fun typingRepsSendsALogCommandForTheWorkBlock() {
        show(stateAt(0))
        val target = plan.blocks[0].target!!.shownValue()
        rule.onNodeWithTag("logger_minus").performClick()
        rule.waitForIdle()
        val intent = lastIntent()
        assertEquals(WorkoutSessionService.ACTION_LOG, intent.action)
        assertEquals(plan.blocks[0].id, intent.getStringExtra(WorkoutSessionService.EXTRA_BLOCK_ID))
        assertEquals(target - 1, intent.getIntExtra(WorkoutSessionService.EXTRA_REPS, -2))
        rule.onNodeWithTag("logger_value").assertTextEquals((target - 1).toString())
    }

    // R7-T03 (D3): DONE on a rep block saves the number, then ends the set
    @Test fun doneOnARepBlockSavesTheNumberThenEndsTheSet() {
        show(stateAt(0))
        val target = plan.blocks[0].target!!.shownValue()
        rule.onNodeWithTag("logger_plus").performClick(); rule.waitForIdle()
        shadowOf(app).clearStartedServices()
        rule.onNodeWithTag("session_done").performClick(); rule.waitForIdle()
        val intents = generateSequence { shadowOf(app).nextStartedService }.toList()
        assertEquals(listOf(WorkoutSessionService.ACTION_LOG, WorkoutSessionService.ACTION_DONE), intents.map { it.action })
        assertEquals(target + 1, intents[0].getIntExtra(WorkoutSessionService.EXTRA_REPS, -2))
    }

    // Name kept from the baseline; 9.2 T3: there is no Too easy chip in the logger, so a logged set never sends tooEasy
    @Test fun tooEasyNextToTheStepperIsSentWithTheLog() {
        show(stateAt(0))
        rule.onNodeWithTag("logger_too_easy").assertDoesNotExist()
        rule.onNodeWithTag("logger_plus").performClick(); rule.waitForIdle()
        val intent = lastIntent()
        assertEquals(WorkoutSessionService.ACTION_LOG, intent.action)
        assertFalse(intent.getBooleanExtra(WorkoutSessionService.EXTRA_TOO_EASY, true))
        assertFalse(intent.getBooleanExtra(WorkoutSessionService.EXTRA_TOO_HARD, true))
    }

    @Test fun noHoldBreakLoggerForRepsAndHoldsKeepTheirLoggerOnTheBreak() {
        val i = holdIdx
        SessionBus.publish(stateAt(holdPlan, i))
        rule.setContent { CalisthenicsMemoryTheme(darkTheme = false) { SessionScreen(onExit = {}) } }
        rule.waitForIdle()
        rule.onNodeWithTag("logger").assertDoesNotExist() // a hold is not logged while it runs
    }

    // Name kept from the baseline (config/app-test-baseline.txt); 9.2 T3 removed Too easy from the logger too, so it is asserted absent.
    @Test fun noRatingChipsDuringTheWorkout() {
        // doc 17 §2.3: Too hard / Pain stay on the end screen; 9.2 T3: Too easy is no longer in the logger either
        show(stateAt(0))
        for (t in listOf("logger_too_hard", "logger_pain", "logger_too_easy")) rule.onNodeWithTag(t).assertDoesNotExist()
        rule.onNodeWithTag("logger_minus").assertExists(); rule.onNodeWithTag("logger_plus").assertExists(); rule.onNodeWithTag("session_done").assertExists()
    }

    @Test fun theBottomRowIsPauseDoneSkipWithDoneInTheMiddle() {
        show(stateAt(0))
        val x = { t: String -> rule.onNodeWithTag(t).fetchSemanticsNode().boundsInRoot.center.x }
        assertTrue(x("session_pause") < x("session_done") && x("session_done") < x("session_skip"))
        val w = { t: String -> rule.onNodeWithTag(t).fetchSemanticsNode().boundsInRoot.width }
        assertTrue("DONE is the widest", w("session_done") > w("session_pause") && w("session_done") > w("session_skip"))
        rule.onNodeWithTag("session_done").assertTextContains("DONE")
    }

    @Test fun theTimerHeaderAndSetMarkersAreShown() {
        show(stateAt(0))
        rule.onNodeWithTag("session_round").assertTextContains("ROUND 1 OF 2")
        rule.onNodeWithTag("session_markers").assertExists(); rule.onNodeWithTag("session_elapsed").assertExists(); rule.onNodeWithTag("session_time").assertExists()
    }

    @Test fun loggedValuesComeBackFromTheSessionState() {
        val s0 = stateAt(0)
        val s = reduce(s0, SessionEvent.LogBlock(plan.blocks[0].id, BlockLog(reps = 4, tooHard = true))).state
        show(s)
        rule.onNodeWithTag("logger_value").assertTextEquals("4")
    }

    // R8.1-T03 (F3): the next set of an exercise starts at the number just logged, and that number is recorded without touching the stepper
    @Test fun theNextSetStartsAtTheLastLoggedNumberAndRecordsIt() {
        // Non-finding plan: a finding set deliberately starts at the starting target without carrying (covered by findingSetShowsInstructionAndUntouchedDoneSendsNoNumber).
        val normalPlan = plan.copy(blocks = plan.blocks.map { it.copy(findingSet = false) })
        val firstWork = normalPlan.blocks.first { it.type == BlockType.WORK && it.target?.type == TargetType.REPS }
        val second = normalPlan.blocks.first { it.type == BlockType.WORK && it.variationId == firstWork.variationId && it.id != firstWork.id }
        val s0 = reduce(stateAt(normalPlan, normalPlan.blocks.indexOf(second)), SessionEvent.LogBlock(firstWork.id, BlockLog(reps = 3))).state
        show(s0)
        rule.onNodeWithTag("logger_value").assertTextEquals("3")
        rule.waitForIdle()
        val log = generateSequence { shadowOf(app).nextStartedService }.toList().last { it.action == WorkoutSessionService.ACTION_LOG }
        assertEquals(second.id, log.getStringExtra(WorkoutSessionService.EXTRA_BLOCK_ID))
        assertEquals(3, log.getIntExtra(WorkoutSessionService.EXTRA_REPS, -2))
    }

    @Test fun getReadyBlocksNameTheNextExerciseAndNothingIsEverCalledRestWithStretchOn() {
        val sawGetReady = mutableListOf<String>()
        for (i in plan.blocks.indices) {
            rule.runOnIdle { SessionBus.publish(stateAt(i)) }
            if (i == 0) rule.setContent { CalisthenicsMemoryTheme(darkTheme = false) { SessionScreen(onExit = {}) } }
            rule.waitForIdle()
            val blk = plan.blocks[i]
            val caption = text("session_caption")
            assertFalse("block $i caption shows '$caption'", caption.contains("rest", ignoreCase = true))
            if (blk.type == BlockType.TRANSITION) {
                rule.onNodeWithTag("session_title").assertDoesNotExist()
                assertEquals("PREPARE", caption)
                sawGetReady += text("session_next_overlay")
            } else if (blk.type == BlockType.STRETCH) {
                rule.onNodeWithTag("session_title").assertDoesNotExist()
            } else if (blk.type == BlockType.WORK) {
                val title = text("session_title")
                assertFalse("block $i shows '$title'", title.contains("rest", ignoreCase = true))
            }
            rule.onAllNodesWithText("Rest", substring = true, ignoreCase = true).assertCountEquals(0)
        }
        assertTrue("the routine has a position change", sawGetReady.isNotEmpty())
    }

    @Test fun pauseShowsResumeAndThePausedLabel() {
        val s = reduce(stateAt(0), SessionEvent.Pause(5_000)).state
        show(s)
        rule.onNodeWithTag("session_resume").assertIsDisplayed()
        rule.onNodeWithTag("session_pause").assertDoesNotExist()
        rule.onNodeWithTag("session_paused").assertIsDisplayed()
        rule.onNodeWithTag("session_done").assertIsNotEnabled()
    }

    @Test fun doneSkipAndPauseSendTheirCommands() {
        show(stateAt(0))
        rule.onNodeWithTag("session_done").performClick(); rule.waitForIdle()
        // R7-T03: DONE on a rep block first saves the number (ACTION_LOG), then ends the set
        assertEquals(WorkoutSessionService.ACTION_DONE, generateSequence { shadowOf(app).nextStartedService }.last().action)
        rule.onNodeWithTag("session_skip").performClick(); rule.waitForIdle()
        assertEquals(WorkoutSessionService.ACTION_SKIP, lastIntent().action)
        rule.onNodeWithTag("session_pause").performClick(); rule.waitForIdle()
        assertEquals(WorkoutSessionService.ACTION_PAUSE, lastIntent().action)
    }

    @Test fun endingTheWorkoutNeedsAConfirmation() {
        // 9.7 D8: ending early always asks "Save this workout?" with Save, Discard and Keep training.
        var exited = false
        SessionBus.publish(stateAt(0))
        rule.setContent { CalisthenicsMemoryTheme(darkTheme = false) { SessionScreen(onExit = { exited = true }) } }
        rule.waitForIdle()
        rule.onNodeWithTag("session_more").performClick(); rule.waitForIdle()
        rule.onNodeWithTag("session_end").performSemanticsAction(SemanticsActions.OnClick); rule.waitForIdle()
        assertNull("nothing is sent before the confirmation", shadowOf(app).peekNextStartedService())
        rule.onNodeWithText("Save this workout?").assertIsDisplayed()
        rule.onNodeWithTag("session_end_confirm").assertIsDisplayed()
        rule.onNodeWithTag("session_keep_training").assertIsDisplayed()
        rule.onNodeWithTag("session_discard_confirm").performSemanticsAction(SemanticsActions.OnClick); rule.waitForIdle()
        assertEquals(WorkoutSessionService.ACTION_DISCARD, lastIntent().action)
        assertTrue(exited)
    }

    @Test fun endingAfterCompletedWorkSavesWithFinishConfirmation() {
        // 9.7 D8: even after completing block 0 (work), ending offers Save, Discard and Keep training.
        show(stateAt(1))
        rule.onNodeWithTag("session_more").performClick(); rule.waitForIdle()
        rule.onNodeWithTag("session_end").performSemanticsAction(SemanticsActions.OnClick); rule.waitForIdle()
        assertNull("nothing is sent before the confirmation", shadowOf(app).peekNextStartedService())
        rule.onNodeWithText("Save this workout?").assertIsDisplayed()
        rule.onNodeWithTag("session_discard_confirm").assertIsDisplayed()
        rule.onNodeWithTag("session_keep_training").assertIsDisplayed()
        rule.onNodeWithTag("session_end_confirm").performSemanticsAction(SemanticsActions.OnClick); rule.waitForIdle()
        assertEquals(WorkoutSessionService.ACTION_FINISH, lastIntent().action)
    }

    private val firstWorkVid get() = plan.blocks.first { it.type == BlockType.WORK }.variationId!!

    @Test fun theEndScreenIsAShortSummaryWithAnEditLinkInsteadOfALongForm() {
        val s = reduce(stateAt(plan.blocks.size - 1), SessionEvent.Tick(10_000_000)).state
        assertEquals(Phase.COMPLETED, s.phase)
        SessionBus.saved = true
        var exited = false
        show(s) { exited = true }
        rule.onNodeWithTag("end_title").assertTextEquals("Workout complete")
        rule.onNodeWithTag("end_tile_rounds").assertTextContains("2", substring = true) // three tiles with History's numbers
        rule.onNodeWithTag("end_edit_$firstWorkVid").assertIsDisplayed()
        rule.onNodeWithText("How did it go?", substring = true).assertDoesNotExist() // the long form only opens on demand
        rule.onNodeWithTag("end_done").performScrollTo().performClick()
        assertTrue(exited)
    }

    @Test fun aRestoredSessionRouteWithNoLiveSessionGoesBackInsteadOfStartingForever() {
        var exited = false
        rule.setContent { CalisthenicsMemoryTheme(darkTheme = false) { SessionScreen(onExit = { exited = true }) } }
        rule.waitForIdle()
        assertTrue(exited)
    }

    @Test fun startingStaysOnTheStartingScreenUntilTheFirstPublish() {
        SessionBus.begin()
        var exited = false
        rule.setContent { CalisthenicsMemoryTheme(darkTheme = false) { SessionScreen(onExit = { exited = true }) } }
        rule.waitForIdle()
        assertFalse(exited)
        rule.onNodeWithText(app.getString(R.string.session_starting)).assertExists()
    }

    @Test fun beginDropsAFinishedSessionButNeverALiveOne() {
        val live = stateAt(1)
        SessionBus.publish(live); SessionBus.begin()
        assertSame(live, SessionBus.state.value)
        val done = reduce(stateAt(plan.blocks.size - 1), SessionEvent.Tick(10_000_000)).state
        SessionBus.publish(done); SessionBus.saved = true; SessionBus.begin()
        assertNull(SessionBus.state.value); assertFalse(SessionBus.saved)
        assertTrue(SessionBus.starting.value)
    }

    @Test fun theEndScreenSaysSavingThenSavedAndNeverSavedAfterAFailure() {
        val s = reduce(stateAt(plan.blocks.size - 1), SessionEvent.Tick(10_000_000)).state
        SessionBus.saving()
        show(s)
        rule.onNodeWithTag("end_save_status").assertTextEquals(app.getString(R.string.end_saving))
        SessionBus.saveFailed(); rule.waitForIdle()
        rule.onNodeWithTag("end_save_status").assertTextEquals(app.getString(R.string.end_save_failed))
        rule.onNodeWithTag("end_edit_$firstWorkVid").assertDoesNotExist() // no corrections for a session that is not in history
    }

    // R8.1-T06 (F7): a Flow workout still logs actual reps, so its end screen keeps the editor; only a flow program has no per-item results
    @Test fun aFlowWorkoutKeepsTheEndScreenEditorButAFlowProgramDoesNot() {
        val flowPlan = plan.copy(flow = true)
        val s = reduce(newSession("S", flowPlan), SessionEvent.Start(0)).state.let { reduce(it, SessionEvent.Tick(10_000_000)).state }
        assertEquals(Phase.COMPLETED, s.phase)
        SessionBus.saved = true
        show(s)
        rule.onNodeWithTag("end_edit_$firstWorkVid").assertIsDisplayed()
    }

    @Test fun aFlowProgramHasNoPerItemEditorOnTheEndScreen() {
        val program = plan.copy(flow = true, fixedProgramId = "army-pd", blocks = plan.blocks.map { it.copy(prescriptionTier = null) })
        val s = reduce(newSession("S", program), SessionEvent.Start(0)).state.let { reduce(it, SessionEvent.Tick(10_000_000)).state }
        SessionBus.saved = true
        show(s)
        rule.onNodeWithTag("end_edit_$firstWorkVid").assertDoesNotExist()
    }

    @Test fun anAppLevelFlowProgramKeepsTheActualResultsEditor() {
        val program = plan.copy(flow = true, fixedProgramId = "army-pd")
        val s = reduce(newSession("S", program), SessionEvent.Start(0)).state.let { reduce(it, SessionEvent.Tick(10_000_000)).state }
        SessionBus.saved = true
        show(s)
        rule.onNodeWithTag("end_edit_$firstWorkVid").assertIsDisplayed()
    }

    @Test fun theEndScreenEditorHasOneNumberPerRoundAndTooEasyNextToTooHard() {
        val s = reduce(stateAt(plan.blocks.size - 1), SessionEvent.Tick(10_000_000)).state
        SessionBus.saved = true
        show(s)
        val vid = firstWorkVid
        // the history comparison may still arrive (it depends on Room state left by earlier tests) and replace the edit-only card: let it settle first
        runCatching { rule.waitUntil(3000) { rule.onAllNodes(hasTestTag("end_card_$vid") or hasTestTag("end_plain_$vid")).fetchSemanticsNodes().isNotEmpty() } }
        rule.onNodeWithTag("end_edit_$vid").performScrollTo().performClick(); rule.waitForIdle()
        val rounds = plan.blocks.filter { it.type == BlockType.WORK && it.variationId == vid }.size
        // exactly one place for the exercise: its progress card or its row under "also done" once the history comparison has loaded
        // (whether it loads here depends on Room state left by earlier tests in this class), otherwise the edit-only card
        rule.onAllNodes(hasTestTag("end_fix_$vid") or hasTestTag("end_card_$vid") or hasTestTag("end_plain_$vid")).assertCountEquals(1)
        for (i in 1..rounds) rule.onNodeWithTag("end_${vid}_round${i}_value").performScrollTo().assertExists()
        rule.onNodeWithTag("end_${vid}_too_hard").performScrollTo().assertExists()
        rule.onNodeWithTag("end_${vid}_too_easy").performScrollTo().assertExists()
        rule.onNodeWithTag("end_${vid}_pain").performScrollTo().assertExists()
    }

    private fun headerFor(f: WorkoutFormat, text: String) {
        val none = ProgressSnapshot(emptyMap(), emptyMap(), emptyMap(), emptyList())
        val p = (buildTrainPlan(catalog, StarterRoutine.routine, none, SeedProfiles.home, TrainSettings(rounds = 2, stretchOn = true, format = f)) as PlanResult.Ready).plan.copy(id = "plan-$f")
        SessionBus.names = catalog.variations.associate { it.id to it.name }
        SessionBus.publish(reduce(newSession("S", p), SessionEvent.Start(0)).state)
        rule.setContent { CalisthenicsMemoryTheme(darkTheme = false) { SessionScreen(onExit = {}) } }
        rule.waitForIdle()
        rule.onNodeWithTag("session_round").assertTextContains(text)
        rule.onNodeWithTag("session_markers").assertExists()
    }

    @Test fun pairsNameThePairAndTheSet() = headerFor(WorkoutFormat.PAIRS, "PAIR 1 · SET 1 OF 2")

    // R7-T01 (B2): a hold under the Recommended Routine's 10-30 s range shows "30 s" and the logger starts at 30
    @Test fun aSupportHoldUnderTheRecommendedRoutineShowsThirtySecondsAndPrefillsThirty() {
        val gym = EquipmentProfile("gym", "Gym", listOf(
            EquipmentItem("pullup-bar"), EquipmentItem("low-bar"), EquipmentItem("dip-support"),
            EquipmentItem("foot-anchor"), EquipmentItem("mat")), setOf("floor-space", "wall"))
        val none = ProgressSnapshot(emptyMap(), emptyMap(), emptyMap(), emptyList())
        val rr = Presets.recommended(catalog, gym)
        val r = resolveSaved(rr, settingsFor(rr, TrainSettings()))
        val p = (buildTrainPlan(catalog, r.routine, none, gym, r.settings, edits = r.edits) as PlanResult.Ready).plan.copy(id = "plan-rr")
        val i = p.blocks.indexOfFirst { it.type == BlockType.WORK && it.variationId == "dip-support-hold" }
        assertTrue(i >= 0)
        assertEquals(10, p.blocks[i].target!!.value); assertEquals(30, p.blocks[i].target!!.max)
        SessionBus.names = catalog.variations.associate { it.id to it.name }
        SessionBus.publish(stateAt(p, i))
        rule.setContent { CalisthenicsMemoryTheme(darkTheme = false) { SessionScreen(onExit = {}) } }
        rule.waitForIdle()
        rule.onNodeWithTag("session_target").assertTextEquals("30 s")
        rule.runOnIdle { SessionBus.publish(stateAt(p, i + 1)) }
        rule.waitForIdle()
        rule.onNodeWithTag("logger_value").assertTextEquals("30")
    }

    // R7-T02 (B4): DONE in a break saves the pending log, then skips to the next block
    @Test fun doneInABreakWithTheLoggerSavesTheLogAndSkips() {
        SessionBus.publish(stateAt(holdPlan, holdIdx + 1))
        rule.setContent { CalisthenicsMemoryTheme(darkTheme = false) { SessionScreen(onExit = {}) } }
        rule.waitForIdle()
        rule.onNodeWithTag("logger_minus").performClick(); rule.waitForIdle()
        rule.onNodeWithTag("logger_done").performClick(); rule.waitForIdle()
        val actions = generateSequence { shadowOf(app).nextStartedService }.map { it.action }.toList()
        assertEquals(WorkoutSessionService.ACTION_SKIP, actions.last())
        assertTrue("the log is saved before the skip", actions.dropLast(1).contains(WorkoutSessionService.ACTION_LOG))
    }

    @Test fun aBreakWithoutALoggerStillOffersDoneAndSkips() {
        val none = ProgressSnapshot(emptyMap(), emptyMap(), emptyMap(), emptyList())
        val p = (buildTrainPlan(catalog, StarterRoutine.routine, none, SeedProfiles.home, TrainSettings(rounds = 2, stretchOn = true, warmupOn = true)) as PlanResult.Ready).plan.copy(id = "plan-w2")
        SessionBus.publish(stateAt(p, p.blocks.indexOfFirst { it.type == BlockType.WARMUP }))
        rule.setContent { CalisthenicsMemoryTheme(darkTheme = false) { SessionScreen(onExit = {}) } }
        rule.waitForIdle()
        rule.onNodeWithTag("logger").assertDoesNotExist()
        rule.onNodeWithTag("break_done").assertIsDisplayed().performClick(); rule.waitForIdle()
        assertEquals(WorkoutSessionService.ACTION_SKIP, lastIntent().action)
    }

    // R7-T02 (B5): the caption is readable and a stretch block names the stretch
    @Test fun aStretchBlockCaptionNamesTheStretch() {
        val i = firstRecovery()
        show(stateAt(i))
        val name = SessionBus.names[plan.blocks[i].variationId]!!
        rule.onNodeWithTag("session_caption").assertTextContains("STRETCH · $name")
    }

    // R7-T02 (B6): WARM-UP n OF N counts the warm-up blocks only
    @Test fun theWarmupHeaderCountsOnlyWarmupBlocks() {
        val none = ProgressSnapshot(emptyMap(), emptyMap(), emptyMap(), emptyList())
        val p = (buildTrainPlan(catalog, StarterRoutine.routine, none, SeedProfiles.home, TrainSettings(rounds = 2, stretchOn = true, warmupOn = true)) as PlanResult.Ready).plan.copy(id = "plan-w")
        val n = p.blocks.count { it.type == BlockType.WARMUP }
        assertTrue(n >= 2)
        SessionBus.publish(stateAt(p, p.blocks.withIndex().filter { it.value.type == BlockType.WARMUP }[1].index))
        rule.setContent { CalisthenicsMemoryTheme(darkTheme = false) { SessionScreen(onExit = {}) } }
        rule.waitForIdle()
        rule.onNodeWithTag("session_round").assertTextContains("WARM-UP 2 OF $n")
    }

    // P4-01: Next exercise's video during PASSIVE_RECOVERY (rest)
    @Test fun restShowsNextExerciseClipWhileKeepingRestTitleAndFinishedHoldLogger() {
        val holdVar = variationNamed("Side Plank (per side)")
        val nextVar = variationNamed("Split Squat (per side)")
        val restPlan = plan.copy(
            id = "plan-p401-rest",
            stretchOn = false,
            rounds = 2,
            blocks = listOf(
                TimelineBlock("h1", BlockType.WORK, 30, variationId = holdVar.id, roundIndex = 1, target = Target(TargetType.HOLD_SECONDS, 30)),
                TimelineBlock("r1", BlockType.PASSIVE_RECOVERY, 60, roundIndex = 1),
                TimelineBlock("w2", BlockType.WORK, 40, variationId = nextVar.id, roundIndex = 1, target = Target(TargetType.REPS, 10)),
            ),
            plannedDurationSeconds = 130,
        )
        showLive(stateAt(restPlan, 1), catalog)
        rule.onNodeWithTag("session_title").assertDoesNotExist()
        rule.onAllNodesWithText("Rest", ignoreCase = true).assertCountEquals(1)
        rule.onNodeWithTag("session_caption").assertTextEquals("REST")
        rule.onNodeWithTag("session_next").assertDoesNotExist()
        rule.onNodeWithTag("session_clip_veil").assertExists()
        rule.onNodeWithTag("session_next_overlay").assertTextContains(nextVar.name, substring = true)
        rule.onNodeWithTag("session_demo_${nextVar.id}").assertExists()
        rule.onNodeWithTag("logger").assertIsDisplayed()
        assertEquals("Side Plank (per side) · set 1", text("logger_name"))
    }

    @Test fun stretchKeepsStretchClipNotNextExercise() {
        val stretchId = plan.blocks[firstRecovery()].let { b ->
            assertEquals(BlockType.STRETCH, b.type)
            b.variationId!!
        }
        val nextId = plan.blocks.drop(firstRecovery() + 1).first { it.type == BlockType.WORK && it.variationId != null }.variationId!!
        assertNotEquals(stretchId, nextId)
        showLive(stateAt(firstRecovery()), catalog)
        rule.onNodeWithTag("session_demo_$stretchId").assertExists()
        rule.onNodeWithTag("session_demo_$nextId").assertDoesNotExist()
    }

    @Test fun stretchThenRestShowsStretchClipThenNextExerciseClip() {
        val firstVar = variationNamed("Incline Push-Up")
        val stretchVar = catalog.variations.first { it.id == plan.blocks[firstRecovery()].variationId!! }
        val nextVar = variationNamed("Split Squat (per side)")
        val comboPlan = plan.copy(
            id = "plan-p401-combo",
            stretchOn = true,
            rounds = 1,
            blocks = listOf(
                TimelineBlock("w1", BlockType.WORK, 40, variationId = firstVar.id, roundIndex = 1, target = Target(TargetType.REPS, 8)),
                TimelineBlock("s1", BlockType.STRETCH, 30, variationId = stretchVar.id, roundIndex = 1),
                TimelineBlock("r1", BlockType.PASSIVE_RECOVERY, 30, roundIndex = 1),
                TimelineBlock("w2", BlockType.WORK, 40, variationId = nextVar.id, roundIndex = 1, target = Target(TargetType.REPS, 10)),
            ),
            plannedDurationSeconds = 140,
        )
        var st = stateAt(comboPlan, 1)
        val liveState = androidx.compose.runtime.mutableStateOf(st)
        rule.setContent { CalisthenicsMemoryTheme(darkTheme = false) { LiveScreen(liveState.value, 0L, Modifier, catalog) } }
        rule.waitForIdle()
        rule.onNodeWithTag("session_demo_${stretchVar.id}").assertExists()
        rule.onNodeWithTag("session_demo_${nextVar.id}").assertDoesNotExist()

        rule.runOnIdle { liveState.value = stateAt(comboPlan, 2) }
        rule.waitForIdle()
        rule.onNodeWithTag("session_demo_${nextVar.id}").assertExists()
        rule.onNodeWithTag("session_demo_${stretchVar.id}").assertDoesNotExist()
    }

    @Test fun lastRestWithNoNextExerciseShowsNoClip() {
        val firstVar = variationNamed("Incline Push-Up")
        val lastRestPlan = plan.copy(
            id = "plan-p401-last",
            stretchOn = false,
            rounds = 1,
            blocks = listOf(
                TimelineBlock("w1", BlockType.WORK, 40, variationId = firstVar.id, roundIndex = 1, target = Target(TargetType.REPS, 8)),
                TimelineBlock("r1", BlockType.PASSIVE_RECOVERY, 30, roundIndex = 1),
            ),
            plannedDurationSeconds = 70,
        )
        showLive(stateAt(lastRestPlan, 1), catalog)
        rule.onNodeWithTag("session_title").assertDoesNotExist()
        rule.onAllNodesWithText("Rest", ignoreCase = true).assertCountEquals(1)
        rule.onNodeWithTag("session_caption").assertTextEquals("REST")
        rule.onNodeWithContentDescription(app.getString(R.string.demo_clip_description)).assertDoesNotExist()
    }

    @Test fun straightSetsRestShowsSameExerciseClipAndKeepsFinishedSetLabel() {
        val holdVar = variationNamed("Side Plank (per side)")
        val straightPlan = plan.copy(
            id = "plan-p401-straight",
            stretchOn = false,
            rounds = 2,
            blocks = listOf(
                TimelineBlock("h1", BlockType.WORK, 30, variationId = holdVar.id, roundIndex = 1, target = Target(TargetType.HOLD_SECONDS, 30)),
                TimelineBlock("r1", BlockType.PASSIVE_RECOVERY, 60, roundIndex = 1),
                TimelineBlock("h2", BlockType.WORK, 30, variationId = holdVar.id, roundIndex = 2, target = Target(TargetType.HOLD_SECONDS, 30)),
            ),
            plannedDurationSeconds = 120,
        )
        showLive(stateAt(straightPlan, 1), catalog)
        rule.onNodeWithTag("session_title").assertDoesNotExist()
        rule.onAllNodesWithText("Rest", ignoreCase = true).assertCountEquals(1)
        rule.onNodeWithTag("session_caption").assertTextEquals("REST")
        rule.onNodeWithTag("session_clip_veil").assertExists()
        rule.onNodeWithTag("session_next_overlay").assertTextContains(holdVar.name, substring = true)
        rule.onNodeWithTag("session_demo_${holdVar.id}").assertExists()
        assertEquals("Side Plank (per side) · set 1", text("logger_name"))
    }

    @Test fun restBeforeHeldDemonstrationKeepsClipHidden() {
        val firstVar = variationNamed("Incline Push-Up")
        val heldVar = variationNamed("Split Squat (per side)").copy(
            demonstrationHold = true,
            instructions = listOf("Held next cue"),
        )
        val syntheticCatalog = catalog.copy(variations = catalog.variations.map { if (it.id == heldVar.id) heldVar else it })
        val heldRestPlan = plan.copy(
            id = "plan-p401-held",
            stretchOn = false,
            rounds = 1,
            blocks = listOf(
                TimelineBlock("w1", BlockType.WORK, 40, variationId = firstVar.id, roundIndex = 1, target = Target(TargetType.REPS, 8)),
                TimelineBlock("r1", BlockType.PASSIVE_RECOVERY, 30, roundIndex = 1),
                TimelineBlock("w2", BlockType.WORK, 40, variationId = heldVar.id, roundIndex = 1, target = Target(TargetType.REPS, 10)),
            ),
            plannedDurationSeconds = 110,
        )
        showLive(stateAt(heldRestPlan, 1), syntheticCatalog)
        rule.onNodeWithTag("session_demo_held").assertExists()
        rule.onNodeWithContentDescription(app.getString(R.string.demo_clip_description)).assertDoesNotExist()
    }

    // P4-02: finding set starts at starting target, shows finding instruction, and plain Done sends no logged number
    @Test fun findingSetShowsInstructionAndUntouchedDoneSendsNoNumber() {
        val v = catalog.variation("pike-pushup-elevated")!!
        val findPlan = plan.copy(
            id = "plan-p402-find",
            rounds = 2,
            blocks = listOf(
                TimelineBlock("w1", BlockType.WORK, 35, variationId = v.id, roundIndex = 1, target = Target(TargetType.REPS, 3), prescriptionTier = 1),
                TimelineBlock("w2", BlockType.WORK, 100, variationId = v.id, roundIndex = 2, target = Target(TargetType.REPS, 3), prescriptionTier = 1, findingSet = true),
            ),
            plannedDurationSeconds = 135,
        )
        // Even if set 1 was logged as 5, the finding set must NOT carry 5 or auto-log it.
        val s = reduce(stateAt(findPlan, 1), SessionEvent.LogBlock("w1", BlockLog(reps = 5))).state
        show(s)
        rule.onNodeWithTag("session_finding_note").assertIsDisplayed()
        rule.onNodeWithTag("session_finding_note").assertTextContains("As many clean reps as you can", substring = true)
        rule.onNodeWithTag("logger_value").assertTextEquals("3")
        shadowOf(app).clearStartedServices()
        rule.onNodeWithTag("session_done").performClick(); rule.waitForIdle()
        val intents = generateSequence { shadowOf(app).nextStartedService }.toList()
        val log = intents.first { it.action == WorkoutSessionService.ACTION_LOG }
        assertEquals("w2", log.getStringExtra(WorkoutSessionService.EXTRA_BLOCK_ID))
        assertEquals(-1, log.getIntExtra(WorkoutSessionService.EXTRA_REPS, -2))
    }

    // 9.8 T4: phase word, accent style, Rest appears once, veil exists ONLY in rest and prepare, disappears immediately on work.
    @Test fun phaseWordStyleAndVeilPerBlockType() {
        val pushVar = variationNamed("Incline Push-Up")
        val holdVar = variationNamed("Side Plank (per side)")
        val stretchVar = catalog.variations.first { it.id == plan.blocks[firstRecovery()].variationId!! }
        val phasePlan = plan.copy(
            id = "plan-t4-phases",
            stretchOn = true,
            rounds = 1,
            blocks = listOf(
                TimelineBlock("p1", BlockType.TRANSITION, 10, variationId = pushVar.id, roundIndex = 1, target = Target(TargetType.REPS, 8)),
                TimelineBlock("w1", BlockType.WORK, 40, variationId = pushVar.id, roundIndex = 1, target = Target(TargetType.REPS, 8)),
                TimelineBlock("r1", BlockType.PASSIVE_RECOVERY, 30, roundIndex = 1),
                TimelineBlock("h1", BlockType.WORK, 30, variationId = holdVar.id, roundIndex = 1, target = Target(TargetType.HOLD_SECONDS, 30), side = Side.LEFT),
                TimelineBlock("s1", BlockType.STRETCH, 30, variationId = stretchVar.id, roundIndex = 1),
            ),
            plannedDurationSeconds = 140,
        )
        val liveState = androidx.compose.runtime.mutableStateOf(stateAt(phasePlan, 0))
        rule.setContent { CalisthenicsMemoryTheme(darkTheme = false) { LiveScreen(liveState.value, 0L, Modifier, catalog) } }
        rule.waitForIdle()

        fun captionLayout(): androidx.compose.ui.text.TextLayoutResult {
            val out = mutableListOf<androidx.compose.ui.text.TextLayoutResult>()
            rule.onNodeWithTag("session_caption").performSemanticsAction(SemanticsActions.GetTextLayoutResult) { it(out) }
            return out.single()
        }

        // PREPARE: veil on, no header title, no header session_next, overlay names next work exercise, accent bold >= 28 sp
        assertEquals("PREPARE", text("session_caption"))
        rule.onNodeWithTag("session_title").assertDoesNotExist()
        rule.onNodeWithTag("session_next").assertDoesNotExist()
        rule.onNodeWithTag("session_clip_veil").assertExists()
        assertEquals("Next: ${pushVar.name}", text("session_next_overlay"))
        var lay = captionLayout()
        assertEquals(io.github.gonbei774.calisthenicsmemory.ui.theme.LightAccent.accent, lay.layoutInput.style.color)
        assertEquals(androidx.compose.ui.text.font.FontWeight.Bold, lay.layoutInput.style.fontWeight)
        assertTrue("PREPARE font size should be >= 28 sp (was ${lay.layoutInput.style.fontSize})", lay.layoutInput.style.fontSize.value >= 28f)

        // WORK: veil disappears at once, header title & session_next shown
        rule.runOnIdle { liveState.value = stateAt(phasePlan, 1) }; rule.waitForIdle()
        assertEquals("WORK", text("session_caption"))
        rule.onNodeWithTag("session_title").assertTextEquals(pushVar.name)
        rule.onNodeWithTag("session_clip_veil").assertDoesNotExist()
        rule.onNodeWithTag("session_next_overlay").assertDoesNotExist()
        rule.onNodeWithTag("session_next").assertExists()

        // REST: "Rest" appears once, veil on, no header title, no header session_next, overlay names next work exercise with side
        rule.runOnIdle { liveState.value = stateAt(phasePlan, 2) }; rule.waitForIdle()
        assertEquals("REST", text("session_caption"))
        rule.onAllNodesWithText("Rest", ignoreCase = true).assertCountEquals(1)
        rule.onNodeWithTag("session_title").assertDoesNotExist()
        rule.onNodeWithTag("session_next").assertDoesNotExist()
        rule.onNodeWithTag("session_clip_veil").assertExists()
        assertTrue("Next overlay should name Side Plank and Left side, got '${text("session_next_overlay")}'",
            text("session_next_overlay").contains("Side Plank") && text("session_next_overlay").contains("Left"))

        // HOLD: veil off at once
        rule.runOnIdle { liveState.value = stateAt(phasePlan, 3) }; rule.waitForIdle()
        assertEquals("HOLD", text("session_caption"))
        rule.onNodeWithTag("session_clip_veil").assertDoesNotExist()
        rule.onNodeWithTag("session_next_overlay").assertDoesNotExist()
        rule.onNodeWithTag("session_title").assertExists()

        // STRETCH: no header title, no veil, caption has STRETCH · <name>
        rule.runOnIdle { liveState.value = stateAt(phasePlan, 4) }; rule.waitForIdle()
        rule.onNodeWithTag("session_title").assertDoesNotExist()
        rule.onNodeWithTag("session_clip_veil").assertDoesNotExist()
        rule.onNodeWithTag("session_next_overlay").assertDoesNotExist()
        assertTrue(text("session_caption").startsWith("STRETCH · "))
    }
}

/** 9.8 T4: at fontScale 1.3 on 360 dp wide phone, buttons stay on screen in every phase. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34], qualifiers = "w360dp-h780dp-xhdpi", fontScale = 1.3f)
class SessionPhaseLargeTextTest {
    @get:Rule val rule = createComposeRule()
    private val app: Application get() = ApplicationProvider.getApplicationContext()
    @After fun tearDown() { SessionBus.clear() }

    @Test fun buttonsStayOnScreenWithFontScale13At360dp() {
        val catalog = loadCatalog(app)
        SessionBus.clear(); SessionBus.names = catalog.variations.associate { it.id to it.name }
        val none = ProgressSnapshot(emptyMap(), emptyMap(), emptyMap(), emptyList())
        val plan = (buildTrainPlan(catalog, StarterRoutine.routine, none, SeedProfiles.home, TrainSettings(rounds = 2, stretchOn = true)) as PlanResult.Ready).plan.copy(id = "plan-t4-lt")
        val stretchIdx = plan.blocks.indexOfFirst { it.type == BlockType.STRETCH }
        val s = reduce(newSession("S", plan), SessionEvent.Start(0)).state.copy(blockIndex = stretchIdx)
        SessionBus.publish(s)
        var screenBottomPx = 0f
        rule.setContent {
            screenBottomPx = 780f * androidx.compose.ui.platform.LocalDensity.current.density
            CalisthenicsMemoryTheme(darkTheme = false) { SessionScreen(onExit = {}) }
        }
        rule.waitForIdle()
        val doneBottom = rule.onNodeWithTag("break_done").fetchSemanticsNode().boundsInRoot.bottom
        assertTrue("Expected break_done bottom ($doneBottom) <= screen bottom ($screenBottomPx)", doneBottom <= screenBottomPx)
    }
}


/** R7.2-T05 (F6): at text size 1.3 "Resume" stays on one line and is the filled gold button. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34], qualifiers = "w411dp-h891dp-xxhdpi", fontScale = 1.3f)
class SessionPausedFontScaleTest {
    @get:Rule val rule = createComposeRule()
    private val app: Application get() = ApplicationProvider.getApplicationContext()
    @After fun tearDown() { SessionBus.clear() }

    @Test fun resumeIsOneLineAndFilledGold() {
        val catalog = loadCatalog(app)
        SessionBus.clear(); SessionBus.names = catalog.variations.associate { it.id to it.name }
        val none = ProgressSnapshot(emptyMap(), emptyMap(), emptyMap(), emptyList())
        val plan = (buildTrainPlan(catalog, StarterRoutine.routine, none, SeedProfiles.home, TrainSettings(rounds = 2, stretchOn = true)) as PlanResult.Ready).plan.copy(id = "plan-1")
        val s = reduce(reduce(newSession("S", plan), SessionEvent.Start(0)).state, SessionEvent.Pause(5_000)).state
        SessionBus.publish(s)
        rule.setContent { CalisthenicsMemoryTheme(darkTheme = false) { SessionScreen(onExit = {}) } }
        rule.waitForIdle()
        val node = rule.onNodeWithTag("session_resume", useUnmergedTree = true).assertIsDisplayed()
        val results = mutableListOf<androidx.compose.ui.text.TextLayoutResult>()
        val textNode = rule.onNode(hasText("Resume", ignoreCase = true) and hasAnyAncestor(hasTestTag("session_resume")), useUnmergedTree = true)
        textNode.fetchSemanticsNode().config[SemanticsActions.GetTextLayoutResult].action?.invoke(results)
        assertEquals("Resume on one line", 1, results.single().lineCount)
        node.assertHasClickAction()
    }
}
