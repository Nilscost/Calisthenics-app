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
import io.github.gonbei774.calisthenicsmemory.ui.theme.CalisthenicsMemoryTheme
import io.github.gonbei774.calisthenicsmemory.ui.train.PreviewScreen
import io.github.gonbei774.calisthenicsmemory.ui.train.TrainSettingsStore
import org.junit.Assert.*
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34], qualifiers = "w411dp-h891dp-xxhdpi")
class PreviewDragTouchTest {
    @get:Rule val rule = createComposeRule()
    private val app: Application get() = ApplicationProvider.getApplicationContext()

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

    private fun scrollValue(): Float {
        val node = rule.onNode(
            SemanticsMatcher("vertical scroll container") {
                it.config.contains(SemanticsProperties.VerticalScrollAxisRange)
            },
        ).fetchSemanticsNode()
        return node.config[SemanticsProperties.VerticalScrollAxisRange].value()
    }

    private fun visibleExerciseOrder(): List<String> {
        val found = mutableListOf<Pair<Float, String>>()
        fun walk(n: SemanticsNode) {
            val tag = n.config.getOrNull(SemanticsProperties.TestTag)
            if (tag != null && tag.startsWith("exercise_") && !tag.startsWith("exercise_name_") && !tag.startsWith("exercise_target_") && !tag.contains("_s")) {
                found += n.boundsInRoot.top to tag.removePrefix("exercise_")
            }
            n.children.forEach(::walk)
        }
        walk(rule.onRoot().fetchSemanticsNode())
        return found.sortedBy { it.first }.map { it.second }
    }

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
        // Pick a card near the vertical middle of the viewport.
        val middleTag = orderBefore.minByOrNull { slot ->
            val b = rule.onNodeWithTag("exercise_$slot").fetchSemanticsNode().boundsInRoot
            kotlin.math.abs(b.center.y - centerY)
        }!!
        val longPressMs = rule.onNodeWithTag("exercise_$middleTag").fetchSemanticsNode()
            .let { 600L } // > default Android longPressTimeoutMillis (400 ms)

        rule.mainClock.autoAdvance = false
        rule.onNodeWithTag("exercise_$middleTag").performTouchInput {
            down(center)
            advanceEventTime(longPressMs)
        }
        rule.mainClock.advanceTimeBy(longPressMs)
        rule.onNodeWithTag("exercise_$middleTag").performTouchInput {
            moveBy(Offset(0f, 60f), delayMillis = 100L)
            moveBy(Offset(0f, 40f), delayMillis = 100L)
            up()
        }
        rule.mainClock.autoAdvance = true
        rule.waitForIdle()

        val scrollAfter = scrollValue()
        assertEquals(
            "Dragging a card in the middle of the screen must not change scroll position",
            scrollBefore,
            scrollAfter,
            1f,
        )
    }
}
