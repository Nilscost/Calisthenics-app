package io.github.gonbei774.calisthenicsmemory.ui

import android.app.Application
import android.content.Context
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.semantics.SemanticsActions
import androidx.compose.ui.semantics.SemanticsNode
import androidx.compose.ui.semantics.SemanticsProperties
import androidx.compose.ui.semantics.getOrNull
import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.text.TextLayoutResult
import androidx.test.core.app.ApplicationProvider
import app.calisthenics.domain.equipment.SeedProfiles as SeedProfilesForTest
import app.calisthenics.domain.model.BlockType
import app.calisthenics.domain.model.WorkoutFormat
import app.calisthenics.domain.model.WorkoutPlan
import app.calisthenics.domain.planner.PlanEdits
import app.calisthenics.domain.routine.settingsForProgram
import io.github.gonbei774.calisthenicsmemory.session.WorkoutSessionService
import io.github.gonbei774.calisthenicsmemory.ui.theme.CalisthenicsMemoryTheme
import io.github.gonbei774.calisthenicsmemory.ui.train.PreviewDraft
import io.github.gonbei774.calisthenicsmemory.ui.train.PreviewDraftStore
import io.github.gonbei774.calisthenicsmemory.ui.train.PreviewScreen
import io.github.gonbei774.calisthenicsmemory.ui.train.TrainSettingsStore
import io.github.gonbei774.calisthenicsmemory.ui.train.circuitOf
import io.github.gonbei774.calisthenicsmemory.ui.train.draftKey
import io.github.gonbei774.calisthenicsmemory.ui.train.loadCatalog
import kotlinx.serialization.json.Json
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
class PreviewDragTouchTest {
    @get:Rule val rule = createComposeRule()
    private val app: Application get() = ApplicationProvider.getApplicationContext()
    private val catalog by lazy { loadCatalog(app) }
    private val json = Json { ignoreUnknownKeys = true }

    @Before fun clean() {
        io.github.gonbei774.calisthenicsmemory.session.SessionBus.clear()
        for (n in listOf("profiles", "mode", "planner_prefs", "train", "goal", "levels", "routine", "personal_targets", "preview_draft", "saved_routines")) {
            app.getSharedPreferences(n, Context.MODE_PRIVATE).edit().clear().commit()
        }
        io.github.gonbei774.calisthenicsmemory.ui.screens.ProfileStore.save(app, SeedProfilesForTest.all)
    }

    private fun showPreview() {
        rule.setContent {
            CalisthenicsMemoryTheme(darkTheme = false) {
                PreviewScreen(onBack = {}, onStarted = {})
            }
        }
        rule.waitForIdle()
    }

    private fun showProgramPreview(programId: String = "army-ssd") {
        val program = catalog.fixedPrograms.first { it.id == programId }
        TrainSettingsStore.save(app, settingsForProgram(program, TrainSettingsStore.load(app)))
        rule.setContent {
            CalisthenicsMemoryTheme(darkTheme = false) {
                PreviewScreen(onBack = {}, onStarted = {})
            }
        }
        rule.waitForIdle()
    }

    private fun scrollNode(): SemanticsNode = rule.onNode(
        SemanticsMatcher("vertical scroll container") {
            it.config.contains(SemanticsProperties.VerticalScrollAxisRange)
        },
    ).fetchSemanticsNode()

    private fun scrollValue(): Float = scrollNode().config[SemanticsProperties.VerticalScrollAxisRange].value()

    private fun textOf(tag: String): String =
        rule.onNodeWithTag(tag, useUnmergedTree = true).fetchSemanticsNode()
            .config[SemanticsProperties.Text].joinToString("")

    private val timelineSuffix = Regex("_s\\d+$")

    private fun visibleExerciseOrder(): List<String> {
        val found = mutableListOf<Pair<Float, String>>()
        fun walk(n: SemanticsNode) {
            val tag = n.config.getOrNull(SemanticsProperties.TestTag)
            if (tag != null && tag.startsWith("exercise_") && !tag.startsWith("exercise_name_") && !tag.startsWith("exercise_target_") && !timelineSuffix.containsMatchIn(tag)) {
                found += n.positionInRoot.y to tag.removePrefix("exercise_")
            }
            n.children.forEach(::walk)
        }
        walk(rule.onRoot().fetchSemanticsNode())
        return found.sortedBy { it.first }.map { it.second }
    }

    private fun visibleProgramNames(count: Int): List<String> =
        (0 until count).map { textOf("program_item_name_$it") }

    private fun startedPlan(): WorkoutPlan {
        rule.onNodeWithTag("start_button").performClick()
        rule.waitForIdle()
        val intent = shadowOf(app).nextStartedService
        assertNotNull("Expected workout service to start", intent)
        return json.decodeFromString(WorkoutPlan.serializer(), intent!!.getStringExtra(WorkoutSessionService.EXTRA_PLAN)!!)
    }

    /** Slowly move the active root pointer in small steps, advancing the main clock after each step. */
    private fun movePointerSlowly(totalDy: Float, steps: Int = 10, stepDelayMs: Long = 24L) {
        val dy = totalDy / steps
        repeat(steps) {
            rule.onRoot().performTouchInput {
                moveBy(Offset(0f, dy), delayMillis = stepDelayMs)
            }
            rule.mainClock.advanceTimeBy(stepDelayMs)
        }
    }

    private fun releasePointer() {
        rule.onRoot().performTouchInput { up() }
        rule.mainClock.autoAdvance = true
        rule.waitForIdle()
    }

    private fun dragFromTagBy(tag: String, distanceY: Float, useUnmergedTree: Boolean = true) {
        val start = rule.onNodeWithTag(tag, useUnmergedTree = useUnmergedTree).fetchSemanticsNode().boundsInRoot.center
        rule.mainClock.autoAdvance = false
        rule.onRoot().performTouchInput { down(start) }
        movePointerSlowly(distanceY, steps = 16, stepDelayMs = 20L)
        releasePointer()
    }

    /** 1. Grip handle: drags immediately without hold and reorders down past two cards, matching started plan. */
    @Test fun gripHandleDragsDownPastTwoCardsAndMatchesStartedPlan() {
        showPreview()
        val before = visibleExerciseOrder()
        assertTrue(before.size >= 4)
        val first = before[0]
        val third = before[2]
        rule.onNodeWithTag("exercise_$third").performScrollTo()
        rule.waitForIdle()
        val gripCenter = rule.onNodeWithTag("grip_$first", useUnmergedTree = true).fetchSemanticsNode().boundsInRoot.center
        val thirdBottom = rule.onNodeWithTag("exercise_$third").fetchSemanticsNode().boundsInRoot.bottom
        val distance = (thirdBottom - gripCenter.y) + 10f

        rule.mainClock.autoAdvance = false
        rule.onRoot().performTouchInput { down(gripCenter) }
        movePointerSlowly(distance, steps = 16, stepDelayMs = 10L)
        releasePointer()

        val expected = before.toMutableList().apply { add(2, removeAt(0)) }
        assertEquals(expected, visibleExerciseOrder())
        val plan = startedPlan()
        assertEquals(expected, circuitOf(plan).map { it.slotId })
    }

    /** 2. Grip handle drags immediately up past two cards. */
    @Test fun gripHandleDragsUpPastTwoCards() {
        showPreview()
        val before = visibleExerciseOrder()
        assertTrue(before.size >= 4)
        val first = before[0]
        val third = before[2]
        rule.onNodeWithTag("exercise_$third").performScrollTo()
        rule.waitForIdle()
        val firstTop = rule.onNodeWithTag("exercise_$first").fetchSemanticsNode().boundsInRoot.top
        val gripCenter = rule.onNodeWithTag("grip_$third", useUnmergedTree = true).fetchSemanticsNode().boundsInRoot.center
        val distance = (firstTop - gripCenter.y) - 10f

        rule.mainClock.autoAdvance = false
        rule.onRoot().performTouchInput { down(gripCenter) }
        movePointerSlowly(distance, steps = 16, stepDelayMs = 10L)
        releasePointer()

        val expected = before.toMutableList().apply { add(0, removeAt(2)) }
        assertEquals(expected, visibleExerciseOrder())
    }

    /** 3. Drag starting on picture, name, or stepper area does NOT reorder. */
    @Test fun dragStartingOnPictureNameOrStepperDoesNotReorder() {
        showPreview()
        val before = visibleExerciseOrder()
        assertTrue(before.size >= 3)
        val first = before[0]
        val second = before[1]
        val secondBottom = rule.onNodeWithTag("exercise_$second").fetchSemanticsNode().boundsInRoot.bottom
        val firstTop = rule.onNodeWithTag("exercise_$first").fetchSemanticsNode().boundsInRoot.top
        val distance = (secondBottom - firstTop) + 20f

        // Hold+drag on picture
        val picStart = rule.onNodeWithTag("clip_toggle_$first", useUnmergedTree = true).fetchSemanticsNode().boundsInRoot.center
        rule.mainClock.autoAdvance = false
        rule.onRoot().performTouchInput { down(picStart); advanceEventTime(600L) }
        rule.mainClock.advanceTimeBy(600L)
        movePointerSlowly(distance)
        releasePointer()
        assertEquals("Drag on picture must not reorder", before, visibleExerciseOrder())

        // Hold+drag on name
        val gripBounds = rule.onNodeWithTag("grip_$first", useUnmergedTree = true).fetchSemanticsNode().boundsInRoot
        val nameBounds = rule.onNodeWithTag("exercise_name_$first", useUnmergedTree = true).fetchSemanticsNode().boundsInRoot
        val nameStart = nameBounds.center
        rule.mainClock.autoAdvance = false
        rule.onRoot().performTouchInput { down(nameStart); advanceEventTime(600L) }
        rule.mainClock.advanceTimeBy(600L)
        movePointerSlowly(distance)
        releasePointer()
        assertEquals("Drag on name must not reorder (grip=$gripBounds name=$nameBounds start=$nameStart)", before, visibleExerciseOrder())

        // Hold+drag on stepper area
        val stepStart = rule.onNodeWithTag("exercise_target_$first", useUnmergedTree = true).fetchSemanticsNode().boundsInRoot.center
        rule.mainClock.autoAdvance = false
        rule.onRoot().performTouchInput { down(stepStart); advanceEventTime(600L) }
        rule.mainClock.advanceTimeBy(600L)
        movePointerSlowly(distance)
        releasePointer()
        assertEquals("Drag on stepper must not reorder", before, visibleExerciseOrder())

        // No floating video overlay anywhere
        rule.onNodeWithTag("preview_video_overlay").assertDoesNotExist()
    }

    /** 4. Tapping picture plays inline in the card, second tap closes, tapping B closes A. */
    @Test fun tapPicturePlaysInlineSecondTapClosesAndPlayingBClosesA() {
        showPreview()
        val order = visibleExerciseOrder()
        assertTrue(order.size >= 2)
        val a = order[0]
        val b = order[1]

        val closedBounds = rule.onNodeWithTag("clip_toggle_$a", useUnmergedTree = true).fetchSemanticsNode().boundsInRoot
        val closedWidthDp = with(rule.density) { closedBounds.width.toDp().value }
        assertTrue("Picture must be at least 150 dp wide (was $closedWidthDp dp)", closedWidthDp >= 150f)
        rule.onNodeWithTag("inline_player_$a", useUnmergedTree = true).assertDoesNotExist()

        // Tap A -> plays inline in A and grows to full card width
        rule.onNodeWithTag("clip_toggle_$a", useUnmergedTree = true).performClick()
        rule.waitForIdle()
        rule.onNodeWithTag("inline_player_$a", useUnmergedTree = true).assertExists()
        rule.onNodeWithTag("preview_video_overlay").assertDoesNotExist()
        val openBounds = rule.onNodeWithTag("inline_player_$a", useUnmergedTree = true).fetchSemanticsNode().boundsInRoot
        assertTrue("Expanded inline clip should be wider than still picture (${openBounds.width} > ${closedBounds.width})", openBounds.width > closedBounds.width * 1.4f)

        // Tap B -> closes A and plays B
        rule.onNodeWithTag("clip_toggle_$b", useUnmergedTree = true).performScrollTo().performClick()
        rule.waitForIdle()
        rule.onNodeWithTag("inline_player_$a", useUnmergedTree = true).assertDoesNotExist()
        rule.onNodeWithTag("inline_player_$b", useUnmergedTree = true).assertExists()

        // Tap B again -> closes B
        rule.onNodeWithTag("clip_toggle_$b", useUnmergedTree = true).performScrollTo().performClick()
        rule.waitForIdle()
        rule.onNodeWithTag("inline_player_$b", useUnmergedTree = true).assertDoesNotExist()
    }

    /** 5. Holding a card does NOT open a floating overlay. */
    @Test fun holdingCardDoesNotOpenOverlay() {
        showPreview()
        val first = visibleExerciseOrder().first()
        val start = rule.onNodeWithTag("exercise_$first").fetchSemanticsNode().boundsInRoot.center
        rule.mainClock.autoAdvance = false
        rule.onRoot().performTouchInput { down(start); advanceEventTime(700L) }
        rule.mainClock.advanceTimeBy(700L)
        rule.onNodeWithTag("preview_video_overlay").assertDoesNotExist()
        releasePointer()
        rule.onNodeWithTag("preview_video_overlay").assertDoesNotExist()
    }

    /** 6. Quick swipe on a card scrolls the page without reordering. */
    @Test fun quickSwipeOnCardScrollsPageWithoutReorder() {
        TrainSettingsStore.save(app, TrainSettingsStore.load(app).copy(exercisesPerRound = 8))
        showPreview()
        val orderBefore = visibleExerciseOrder()
        val scrollBefore = scrollValue()
        val cardBounds = rule.onNodeWithTag("exercise_${orderBefore[1]}").fetchSemanticsNode().boundsInRoot

        rule.onRoot().performTouchInput {
            swipe(
                start = cardBounds.center,
                end = Offset(cardBounds.center.x, cardBounds.center.y - 600f),
                durationMillis = 150L,
            )
        }
        rule.waitForIdle()

        assertTrue("Expected page to scroll down on quick swipe (was $scrollBefore, now ${scrollValue()})", scrollValue() > scrollBefore + 100f)
        assertEquals(orderBefore, visibleExerciseOrder())
    }

    /** 7. Dragging grip in the middle of the screen does NOT scroll. */
    @Test fun draggingGripInMiddleOfScreenDoesNotScroll() {
        TrainSettingsStore.save(app, TrainSettingsStore.load(app).copy(exercisesPerRound = 8))
        showPreview()
        rule.onNodeWithTag("exercise_core").performScrollTo()
        rule.waitForIdle()
        val scrollBefore = scrollValue()
        assertTrue("Expected list to be scrolled down before test, got $scrollBefore", scrollBefore > 100f)

        val orderBefore = visibleExerciseOrder()
        val rootBounds = rule.onRoot().fetchSemanticsNode().boundsInRoot
        val centerY = rootBounds.center.y
        val middleSlot = orderBefore.minByOrNull { slot ->
            val b = rule.onNodeWithTag("grip_$slot", useUnmergedTree = true).fetchSemanticsNode().boundsInRoot
            kotlin.math.abs(b.center.y - centerY)
        }!!

        dragFromTagBy("grip_$middleSlot", 100f)
        val scrollAfter = scrollValue()
        assertEquals(
            "Dragging a grip in the middle of the screen must not change scroll position",
            scrollBefore,
            scrollAfter,
            1f,
        )
    }

    /** 8a. Grip drag held at bottom edge auto-scrolls down continuously. */
    @Test fun gripDragHeldAtBottomEdgeAutoScrollsDownContinuously() {
        TrainSettingsStore.save(app, TrainSettingsStore.load(app).copy(exercisesPerRound = 9))
        showPreview()
        val vp = scrollNode().boundsInRoot
        val first = visibleExerciseOrder().first()
        val bottomEdgeY = vp.bottom - (vp.height * 0.05f)
        val start = rule.onNodeWithTag("grip_$first", useUnmergedTree = true).fetchSemanticsNode().boundsInRoot.center

        rule.mainClock.autoAdvance = false
        rule.onRoot().performTouchInput { down(start) }
        val steps = 10
        val dy = (bottomEdgeY - start.y) / steps
        repeat(steps) {
            rule.onRoot().performTouchInput { moveBy(Offset(0f, dy), delayMillis = 16L) }
            rule.mainClock.advanceTimeBy(16L)
        }
        val scrollAtEdgeStart = scrollValue()
        rule.mainClock.advanceTimeBy(160L)
        val scrollAfterFirstWait = scrollValue()
        rule.mainClock.advanceTimeBy(160L)
        val scrollAfterSecondWait = scrollValue()
        releasePointer()

        assertTrue("Expected auto-scroll down at bottom edge ($scrollAtEdgeStart -> $scrollAfterFirstWait)", scrollAfterFirstWait > scrollAtEdgeStart)
        assertTrue("Expected auto-scroll down to continue ($scrollAfterFirstWait -> $scrollAfterSecondWait)", scrollAfterSecondWait > scrollAfterFirstWait)
    }

    /** 8b. Grip drag held at top edge auto-scrolls up continuously. */
    @Test fun gripDragHeldAtTopEdgeAutoScrollsUpContinuously() {
        TrainSettingsStore.save(app, TrainSettingsStore.load(app).copy(exercisesPerRound = 9))
        showPreview()
        val vp = scrollNode().boundsInRoot
        rule.onNodeWithTag("all_sets_header").performScrollTo()
        rule.waitForIdle()
        assertTrue(scrollValue() > 500f)

        val target = visibleExerciseOrder().last { slot ->
            val b = rule.onNodeWithTag("grip_$slot", useUnmergedTree = true).fetchSemanticsNode().boundsInRoot
            b.height > 20f && b.center.y < vp.bottom - 20f
        }
        val start = rule.onNodeWithTag("grip_$target", useUnmergedTree = true).fetchSemanticsNode().boundsInRoot.center
        val topEdgeY = vp.top + (vp.height * 0.05f)

        rule.mainClock.autoAdvance = false
        rule.onRoot().performTouchInput { down(start) }
        val steps = 10
        val dy = (topEdgeY - start.y) / steps
        repeat(steps) {
            rule.onRoot().performTouchInput { moveBy(Offset(0f, dy), delayMillis = 16L) }
            rule.mainClock.advanceTimeBy(16L)
        }
        val scrollAtEdgeStart = scrollValue()
        rule.mainClock.advanceTimeBy(160L)
        val scrollAfterFirstWait = scrollValue()
        rule.mainClock.advanceTimeBy(160L)
        val scrollAfterSecondWait = scrollValue()
        releasePointer()

        assertTrue("Expected auto-scroll up at top edge ($scrollAtEdgeStart -> $scrollAfterFirstWait)", scrollAfterFirstWait < scrollAtEdgeStart)
        assertTrue("Expected auto-scroll up to continue ($scrollAfterFirstWait -> $scrollAfterSecondWait)", scrollAfterSecondWait < scrollAfterFirstWait)
    }

    /** 9. Pairs format: after a grip drag the partners follow the new visible order. */
    @Test fun pairsFormatPartnersFollowNewVisibleOrderAfterGripDrag() {
        TrainSettingsStore.save(app, TrainSettingsStore.load(app).copy(format = WorkoutFormat.PAIRS, rounds = 2))
        showPreview()
        val before = visibleExerciseOrder()
        assertTrue(before.size >= 4)
        val first = before[0]
        val third = before[2]
        rule.onNodeWithTag("exercise_$third").performScrollTo()
        rule.waitForIdle()
        val gripCenter = rule.onNodeWithTag("grip_$first", useUnmergedTree = true).fetchSemanticsNode().boundsInRoot.center
        val thirdBottom = rule.onNodeWithTag("exercise_$third").fetchSemanticsNode().boundsInRoot.bottom
        val distance = (thirdBottom - gripCenter.y) + 10f

        rule.mainClock.autoAdvance = false
        rule.onRoot().performTouchInput { down(gripCenter) }
        movePointerSlowly(distance, steps = 16, stepDelayMs = 12L)
        releasePointer()

        val expectedOrder = before.toMutableList().apply { add(2, removeAt(0)) }
        assertEquals(expectedOrder, visibleExerciseOrder())
        val plan = startedPlan()
        assertEquals(WorkoutFormat.PAIRS, plan.format)
        assertEquals(expectedOrder, circuitOf(plan).map { it.slotId })
        val workByPair = plan.blocks
            .filter { it.type == BlockType.WORK && it.slotId != null && !it.slotId!!.startsWith("cond") }
            .groupBy { it.groupIndex }
            .toSortedMap(compareBy { it ?: Int.MAX_VALUE })
            .values
            .map { blocks -> blocks.mapNotNull { it.slotId }.distinct() }
        assertEquals(expectedOrder.chunked(2), workByPair)
    }

    /** 10. ProgramPreview: tap plays inline, grip drag reorders, name drag does not. */
    @Test fun programPreviewTapPlaysInlineAndOnlyGripDrags() {
        val program = catalog.fixedPrograms.first { it.id == "army-ssd" }
        assertTrue(program.items.size >= 4)
        showProgramPreview(program.id)
        // Scroll so items 0, 1, and 2 are all visible in the viewport before dragging item 0 down.
        rule.onNodeWithTag("program_item_0").performScrollTo()
        rule.waitForIdle()
        val before = visibleProgramNames(program.items.size)

        // Tap plays inline; second tap closes
        rule.onNodeWithTag("program_clip_toggle_0", useUnmergedTree = true).performClick()
        rule.waitForIdle()
        rule.onNodeWithTag("program_inline_player_0", useUnmergedTree = true).assertExists()
        rule.onNodeWithTag("program_clip_toggle_0", useUnmergedTree = true).performClick()
        rule.waitForIdle()
        rule.onNodeWithTag("program_inline_player_0", useUnmergedTree = true).assertDoesNotExist()

        // Drag on name does NOT reorder
        val n0 = rule.onNodeWithTag("program_item_0").fetchSemanticsNode()
        val n2 = rule.onNodeWithTag("program_item_2").fetchSemanticsNode()
        val downDistance = (n2.positionInRoot.y + n2.size.height - (n0.positionInRoot.y + n0.size.height * 0.5f)) + 10f
        dragFromTagBy("program_item_name_0", downDistance)
        assertEquals(before, visibleProgramNames(program.items.size))

        // Scroll so items 0, 1, and 2 are all visible in the viewport before dragging item 0 down.
        rule.onNodeWithTag("program_item_2").performScrollTo()
        rule.waitForIdle()
        val grip0Bounds = rule.onNodeWithTag("program_grip_0", useUnmergedTree = true).fetchSemanticsNode().boundsInRoot
        val grip0Center = grip0Bounds.center
        val item2Bounds = rule.onNodeWithTag("program_item_2").fetchSemanticsNode().boundsInRoot
        val item2Bottom = item2Bounds.bottom
        assertTrue("Expected grip0 visible on screen, got $grip0Bounds", grip0Bounds.height > 0f)
        assertTrue("Expected item2 visible on screen, got $item2Bounds", item2Bounds.height > 0f)
        rule.mainClock.autoAdvance = false
        rule.onRoot().performTouchInput { down(grip0Center) }
        movePointerSlowly((item2Bottom - grip0Center.y) + 10f, steps = 16, stepDelayMs = 10L)
        releasePointer()
        val expected = before.toMutableList().apply { add(2, removeAt(0)) }
        assertEquals("grip0=$grip0Bounds item2=$item2Bounds scroll=${scrollValue()}", expected, visibleProgramNames(program.items.size))
    }
}

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34], qualifiers = "w360dp-h780dp-xhdpi")
class PreviewCardNameWidthTest {
    @get:Rule val rule = createComposeRule()
    private val app: Application get() = ApplicationProvider.getApplicationContext()

    @Before fun clean() {
        io.github.gonbei774.calisthenicsmemory.session.SessionBus.clear()
        for (n in listOf("profiles", "mode", "planner_prefs", "train", "goal", "levels", "routine", "personal_targets", "preview_draft", "saved_routines")) {
            app.getSharedPreferences(n, Context.MODE_PRIVATE).edit().clear().commit()
        }
        io.github.gonbei774.calisthenicsmemory.ui.screens.ProfileStore.save(app, SeedProfilesForTest.all)
    }

    @Test fun romanianDeadliftBodyweightIsNotEllipsisedAt360dp() {
        val catalog = loadCatalog(app)
        val rdl = catalog.variations.first { it.name == "Romanian Deadlift (bodyweight)" }
        val settings = TrainSettingsStore.load(app)
        PreviewDraftStore.put(app, PreviewDraft(draftKey(settings), PlanEdits(swaps = mapOf("push" to rdl.id))))
        rule.setContent { CalisthenicsMemoryTheme(darkTheme = false) { PreviewScreen(onBack = {}, onStarted = {}) } }
        rule.waitForIdle()

        rule.onNodeWithTag("exercise_name_push", useUnmergedTree = true).performScrollTo()
        rule.waitForIdle()
        val layouts = mutableListOf<TextLayoutResult>()
        rule.onNodeWithTag("exercise_name_push", useUnmergedTree = true)
            .performSemanticsAction(SemanticsActions.GetTextLayoutResult) { it(layouts) }
        assertTrue("Expected text layout result for Romanian Deadlift (bodyweight)", layouts.isNotEmpty())
        val layout = layouts.first()
        val nameBounds = rule.onNodeWithTag("exercise_name_push", useUnmergedTree = true).fetchSemanticsNode().boundsInRoot
        val maxWidthDp = with(rule.density) { layout.layoutInput.constraints.maxWidth.toDp().value }
        assertTrue("Expected at least 180 dp width for exercise name at 360 dp (was $maxWidthDp dp)", maxWidthDp >= 180f)
        assertEquals("Expected maxLines == 2", 2, layout.layoutInput.maxLines)
        assertFalse(
            "Romanian Deadlift (bodyweight) must not be ellipsised at 360 dp (lineCount=${layout.lineCount}, ellipsized=${layout.isLineEllipsized(layout.lineCount - 1)}, overflowW=${layout.didOverflowWidth}, overflowH=${layout.didOverflowHeight}, size=${layout.size}, bounds=$nameBounds, constraints=${layout.layoutInput.constraints})",
            layout.isLineEllipsized(layout.lineCount - 1) || layout.didOverflowHeight,
        )
    }
}
