package io.github.gonbei774.calisthenicsmemory.ui

import android.app.Application
import android.content.Context
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.semantics.SemanticsNode
import androidx.compose.ui.semantics.SemanticsProperties
import androidx.compose.ui.semantics.getOrNull
import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.test.core.app.ApplicationProvider
import app.calisthenics.domain.equipment.SeedProfiles as SeedProfilesForTest
import app.calisthenics.domain.model.BlockType
import app.calisthenics.domain.model.WorkoutFormat
import app.calisthenics.domain.model.WorkoutPlan
import app.calisthenics.domain.routine.settingsForProgram
import io.github.gonbei774.calisthenicsmemory.session.WorkoutSessionService
import io.github.gonbei774.calisthenicsmemory.ui.theme.CalisthenicsMemoryTheme
import io.github.gonbei774.calisthenicsmemory.ui.train.PreviewScreen
import io.github.gonbei774.calisthenicsmemory.ui.train.TrainSettingsStore
import io.github.gonbei774.calisthenicsmemory.ui.train.circuitOf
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

    /** Perform a real hold past longPressTimeoutMillis, keeping the pointer pressed. */
    private fun holdDown(tag: String, holdMs: Long = 600L) {
        rule.mainClock.autoAdvance = false
        val b = rule.onNodeWithTag(tag).fetchSemanticsNode().boundsInRoot
        val start = Offset(b.center.x, b.top + 20f)
        rule.onRoot().performTouchInput {
            down(start)
            advanceEventTime(holdMs)
        }
        rule.mainClock.advanceTimeBy(holdMs)
    }

    /** Slowly move the active root pointer in small steps, advancing the main clock after each step. */
    private fun movePointerSlowly(totalDy: Float, steps: Int = 10, stepDelayMs: Long = 32L) {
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

    /** 1. Hold: overlay opens with the right exercise's name; stays open while finger stays down; closes on release; order unchanged. */
    @Test fun holdOpensVideoOverlayWithNameStaysOpenClosesOnReleaseAndKeepsOrder() {
        showPreview()
        val orderBefore = visibleExerciseOrder()
        val targetSlot = orderBefore.first()
        val expectedName = textOf("exercise_name_$targetSlot")

        holdDown("exercise_$targetSlot")
        rule.onNodeWithTag("preview_video_overlay").assertExists()
        rule.onNodeWithTag("preview_video_title", useUnmergedTree = true).assertTextEquals(expectedName)

        // Stay pressed longer: overlay must remain open.
        rule.mainClock.advanceTimeBy(500L)
        rule.onNodeWithTag("preview_video_overlay").assertExists()

        releasePointer()
        rule.onNodeWithTag("preview_video_overlay").assertDoesNotExist()
        assertEquals(orderBefore, visibleExerciseOrder())
    }

    /** 2. Hold, then drag down past two cards: overlay closes, order changes by two, the started plan has that order. */
    @Test fun holdThenDragDownPastTwoCardsReordersAndMatchesStartedPlan() {
        showPreview()
        val before = visibleExerciseOrder()
        assertTrue(before.size >= 4)
        val first = before[0]
        val third = before[2]
        val firstCenterY = rule.onNodeWithTag("exercise_$first").fetchSemanticsNode().boundsInRoot.center.y
        val thirdBottomY = rule.onNodeWithTag("exercise_$third").fetchSemanticsNode().boundsInRoot.bottom
        val distance = (thirdBottomY - firstCenterY) + 10f

        holdDown("exercise_$first")
        rule.onNodeWithTag("preview_video_overlay").assertExists()

        movePointerSlowly(distance, steps = 16, stepDelayMs = 24L)
        rule.onNodeWithTag("preview_video_overlay").assertDoesNotExist()
        releasePointer()

        val after = visibleExerciseOrder()
        val expected = before.toMutableList().apply { add(2, removeAt(0)) }
        assertEquals(expected, after)

        val plan = startedPlan()
        assertEquals(expected, circuitOf(plan).map { it.slotId })
    }

    /** 3. Hold, then drag up past two cards: overlay closes, order changes by two, the started plan has that order. */
    @Test fun holdThenDragUpPastTwoCardsReordersAndMatchesStartedPlan() {
        showPreview()
        val before = visibleExerciseOrder()
        assertTrue(before.size >= 4)
        val first = before[0]
        val third = before[2]
        val firstTopY = rule.onNodeWithTag("exercise_$first").fetchSemanticsNode().boundsInRoot.top
        val thirdCenterY = rule.onNodeWithTag("exercise_$third").fetchSemanticsNode().boundsInRoot.center.y
        val distance = (firstTopY - thirdCenterY) - 10f

        holdDown("exercise_$third")
        rule.onNodeWithTag("preview_video_overlay").assertExists()

        movePointerSlowly(distance, steps = 16, stepDelayMs = 24L)
        rule.onNodeWithTag("preview_video_overlay").assertDoesNotExist()
        releasePointer()

        val after = visibleExerciseOrder()
        val expected = before.toMutableList().apply { add(0, removeAt(2)) }
        assertEquals(expected, after)

        val plan = startedPlan()
        assertEquals(expected, circuitOf(plan).map { it.slotId })
    }

    /** 4. Grip handle: drags at once without the hold. */
    @Test fun gripHandleDragsImmediatelyWithoutHold() {
        showPreview()
        val before = visibleExerciseOrder()
        assertTrue(before.size >= 3)
        val first = before[0]
        val second = before[1]
        val gripBounds = rule.onNodeWithTag("grip_$first", useUnmergedTree = true).fetchSemanticsNode().boundsInRoot
        val firstBounds = rule.onNodeWithTag("exercise_$first").fetchSemanticsNode().boundsInRoot
        val secondBounds = rule.onNodeWithTag("exercise_$second").fetchSemanticsNode().boundsInRoot
        val gripCenter = gripBounds.center
        val secondBottom = secondBounds.bottom
        val distance = (secondBottom - gripCenter.y) + 10f

        rule.mainClock.autoAdvance = false
        rule.onRoot().performTouchInput {
            down(gripCenter)
        }
        // Move immediately (well below 400ms long-press timeout).
        movePointerSlowly(distance, steps = 8, stepDelayMs = 10L)
        rule.onNodeWithTag("preview_video_overlay").assertDoesNotExist()
        releasePointer()

        val expected = before.toMutableList().apply { add(1, removeAt(0)) }
        assertEquals(expected, visibleExerciseOrder())
    }

    /** 5. Quick swipe on a card: the page scrolls, nothing is reordered, no overlay. */
    @Test fun quickSwipeOnCardScrollsPageWithoutReorderOrOverlay() {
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
        rule.onNodeWithTag("preview_video_overlay").assertDoesNotExist()
    }

    /** 6. Drag in the middle of the screen: scroll position does NOT change (failing test for P5-01). */
    @Test fun draggingInMiddleOfScreenDoesNotScroll() {
        TrainSettingsStore.save(app, TrainSettingsStore.load(app).copy(exercisesPerRound = 8))
        showPreview()
        // Scroll down a bit first so scrolling UP would be detectable (before P5-01 fix, card-local Y triggers scrollBy(-18f)).
        rule.onNodeWithTag("exercise_core").performScrollTo()
        rule.waitForIdle()
        val scrollBefore = scrollValue()
        assertTrue("Expected list to be scrolled down before test, got $scrollBefore", scrollBefore > 100f)

        val orderBefore = visibleExerciseOrder()
        assertTrue(orderBefore.size >= 4)
        val rootBounds = rule.onRoot().fetchSemanticsNode().boundsInRoot
        val centerY = rootBounds.center.y
        val middleTag = orderBefore.minByOrNull { slot ->
            val b = rule.onNodeWithTag("exercise_$slot").fetchSemanticsNode().boundsInRoot
            kotlin.math.abs(b.center.y - centerY)
        }!!

        holdDown("exercise_$middleTag")
        movePointerSlowly(100f, steps = 4, stepDelayMs = 50L)
        releasePointer()

        val scrollAfter = scrollValue()
        assertEquals(
            "Dragging a card in the middle of the screen must not change scroll position",
            scrollBefore,
            scrollAfter,
            1f,
        )
    }

    /** 7a. Drag held at the bottom edge: the list scrolls down and continues without further pointer events. */
    @Test fun dragHeldAtBottomEdgeAutoScrollsDownContinuously() {
        TrainSettingsStore.save(app, TrainSettingsStore.load(app).copy(exercisesPerRound = 9))
        showPreview()
        val vp = scrollNode().boundsInRoot
        val first = visibleExerciseOrder().first()
        val bottomEdgeY = vp.bottom - (vp.height * 0.05f)
        val start = rule.onNodeWithTag("exercise_$first").fetchSemanticsNode().boundsInRoot.center

        rule.mainClock.autoAdvance = false
        rule.onRoot().performTouchInput {
            down(start)
            advanceEventTime(600L)
        }
        rule.mainClock.advanceTimeBy(600L)

        // Move straight to the bottom edge so auto-scroll engages.
        val steps = 10
        val dy = (bottomEdgeY - start.y) / steps
        repeat(steps) {
            rule.onRoot().performTouchInput { moveBy(Offset(0f, dy), delayMillis = 16L) }
            rule.mainClock.advanceTimeBy(16L)
        }
        val scrollAtEdgeStart = scrollValue()

        // Hold completely STILL at the bottom edge (no more pointer events).
        rule.mainClock.advanceTimeBy(160L)
        val scrollAfterFirstWait = scrollValue()
        rule.mainClock.advanceTimeBy(160L)
        val scrollAfterSecondWait = scrollValue()

        releasePointer()

        assertTrue(
            "Expected auto-scroll down at bottom edge (start=$scrollAtEdgeStart, after160ms=$scrollAfterFirstWait)",
            scrollAfterFirstWait > scrollAtEdgeStart,
        )
        assertTrue(
            "Expected auto-scroll to CONTINUE while finger rests at bottom edge (after160ms=$scrollAfterFirstWait, after320ms=$scrollAfterSecondWait)",
            scrollAfterSecondWait > scrollAfterFirstWait,
        )
    }

    /** 7b. Drag held at the top edge: the list scrolls up and continues without further pointer events. */
    @Test fun dragHeldAtTopEdgeAutoScrollsUpContinuously() {
        TrainSettingsStore.save(app, TrainSettingsStore.load(app).copy(exercisesPerRound = 9))
        showPreview()
        val vp = scrollNode().boundsInRoot
        rule.onNodeWithTag("all_sets_header").performScrollTo()
        rule.waitForIdle()
        val initialScroll = scrollValue()
        assertTrue("Expected list scrolled down before top-edge test, got $initialScroll", initialScroll > 500f)

        // Pick the bottom-most visible exercise card inside the viewport.
        val target = visibleExerciseOrder().last { slot ->
            val b = rule.onNodeWithTag("exercise_$slot").fetchSemanticsNode().boundsInRoot
            b.height > 40f && b.center.y < vp.bottom - 20f
        }
        val start = rule.onNodeWithTag("exercise_$target").fetchSemanticsNode().boundsInRoot.center
        val topEdgeY = vp.top + (vp.height * 0.05f)

        rule.mainClock.autoAdvance = false
        rule.onRoot().performTouchInput {
            down(start)
            advanceEventTime(600L)
        }
        rule.mainClock.advanceTimeBy(600L)

        // Move straight to the top edge so upward auto-scroll engages.
        val steps = 10
        val dy = (topEdgeY - start.y) / steps
        repeat(steps) {
            rule.onRoot().performTouchInput { moveBy(Offset(0f, dy), delayMillis = 16L) }
            rule.mainClock.advanceTimeBy(16L)
        }
        val scrollAtEdgeStart = scrollValue()

        // Hold completely STILL at the top edge (no more pointer events).
        rule.mainClock.advanceTimeBy(160L)
        val scrollAfterFirstWait = scrollValue()
        rule.mainClock.advanceTimeBy(160L)
        val scrollAfterSecondWait = scrollValue()

        releasePointer()

        assertTrue(
            "Expected auto-scroll up at top edge (start=$scrollAtEdgeStart, after160ms=$scrollAfterFirstWait)",
            scrollAfterFirstWait < scrollAtEdgeStart,
        )
        assertTrue(
            "Expected auto-scroll up to CONTINUE while finger rests at top edge (after160ms=$scrollAfterFirstWait, after320ms=$scrollAfterSecondWait)",
            scrollAfterSecondWait < scrollAfterFirstWait,
        )
    }

    /** 8. Pairs format: after a drag the partners follow the new visible order. */
    @Test fun pairsFormatPartnersFollowNewVisibleOrderAfterDrag() {
        TrainSettingsStore.save(app, TrainSettingsStore.load(app).copy(format = WorkoutFormat.PAIRS, rounds = 2))
        showPreview()
        val before = visibleExerciseOrder()
        assertTrue(before.size >= 4)
        val first = before[0]
        val third = before[2]
        val firstCenterY = rule.onNodeWithTag("exercise_$first").fetchSemanticsNode().boundsInRoot.center.y
        val thirdBottomY = rule.onNodeWithTag("exercise_$third").fetchSemanticsNode().boundsInRoot.bottom
        val distance = (thirdBottomY - firstCenterY) + 10f

        holdDown("exercise_$first")
        movePointerSlowly(distance, steps = 16, stepDelayMs = 24L)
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

    /** 9a. ProgramPreview hold opens video overlay with right name, stays open while pressed, closes on release, order unchanged. */
    @Test fun programPreviewHoldOpensOverlayAndClosesOnRelease() {
        val program = catalog.fixedPrograms.first { it.id == "army-ssd" }
        showProgramPreview(program.id)
        rule.onNodeWithTag("program_item_0").performScrollTo()
        rule.waitForIdle()
        val before = visibleProgramNames(program.items.size)

        holdDown("program_item_0")
        rule.onNodeWithTag("preview_video_overlay").assertExists()
        rule.onNodeWithTag("preview_video_title", useUnmergedTree = true).assertTextEquals(before[0])
        rule.mainClock.advanceTimeBy(400L)
        rule.onNodeWithTag("preview_video_overlay").assertExists()
        releasePointer()

        rule.onNodeWithTag("preview_video_overlay").assertDoesNotExist()
        assertEquals(before, visibleProgramNames(program.items.size))
    }

    /** 9b. ProgramPreview hold + drag down past two cards and grip drag back up work across multiple swaps. */
    @Test fun programPreviewHoldDragDownAndGripDragUpReorder() {
        val program = catalog.fixedPrograms.first { it.id == "army-ssd" }
        assertTrue(program.items.size >= 4)
        showProgramPreview(program.id)
        // Scroll so items 0, 1, and 2 are all visible on screen (program_item_0 alone stops at the bottom edge).
        rule.onNodeWithTag("program_item_3").performScrollTo()
        rule.waitForIdle()
        val before = visibleProgramNames(program.items.size)

        // Drag item 0 down past item 2 (two swaps in one gesture!).
        val n0 = rule.onNodeWithTag("program_item_0").fetchSemanticsNode()
        val n2 = rule.onNodeWithTag("program_item_2").fetchSemanticsNode()
        val item0CenterY = n0.positionInRoot.y + n0.size.height * 0.5f
        val item2BottomY = n2.positionInRoot.y + n2.size.height
        val downDistance = (item2BottomY - item0CenterY) + 10f

        holdDown("program_item_0")
        rule.onNodeWithTag("preview_video_overlay").assertExists()
        movePointerSlowly(downDistance, steps = 16, stepDelayMs = 24L)
        rule.onNodeWithTag("preview_video_overlay").assertDoesNotExist()
        releasePointer()

        val afterDown = before.toMutableList().apply { add(2, removeAt(0)) }
        assertEquals(afterDown, visibleProgramNames(program.items.size))

        // Drag item 2 back up to position 0 immediately via its grip handle (no hold).
        val grip2Center = rule.onNodeWithTag("program_grip_2", useUnmergedTree = true).fetchSemanticsNode().boundsInRoot.center
        val item0TopY = rule.onNodeWithTag("program_item_0").fetchSemanticsNode().positionInRoot.y
        val upDistance = (item0TopY - grip2Center.y) - 10f

        rule.mainClock.autoAdvance = false
        rule.onRoot().performTouchInput { down(grip2Center) }
        movePointerSlowly(upDistance, steps = 16, stepDelayMs = 10L)
        rule.onNodeWithTag("preview_video_overlay").assertDoesNotExist()
        releasePointer()

        assertEquals(before, visibleProgramNames(program.items.size))
    }
}
