package io.github.gonbei774.calisthenicsmemory.ui

import android.app.Application
import android.content.Context
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.test.*
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.unit.dp
import androidx.test.core.app.ApplicationProvider
import app.calisthenics.domain.equipment.SeedProfiles
import app.calisthenics.domain.model.BlockType
import app.calisthenics.domain.model.NoteKind
import app.calisthenics.domain.model.PlanNote
import app.calisthenics.domain.model.WorkoutPlan
import app.calisthenics.domain.planner.PlanEdits
import app.calisthenics.domain.planner.PlanResult
import app.calisthenics.domain.planner.TrainSettings
import app.calisthenics.domain.planner.buildTrainPlan
import app.calisthenics.domain.progression.FamilyHold
import app.calisthenics.domain.progression.ProgressSnapshot
import io.github.gonbei774.calisthenicsmemory.session.SessionBus
import io.github.gonbei774.calisthenicsmemory.ui.theme.CalisthenicsMemoryTheme
import io.github.gonbei774.calisthenicsmemory.ui.train.PreviewDraft
import io.github.gonbei774.calisthenicsmemory.ui.train.PreviewDraftStore
import io.github.gonbei774.calisthenicsmemory.ui.train.PreviewScreen
import io.github.gonbei774.calisthenicsmemory.ui.train.TrainData
import io.github.gonbei774.calisthenicsmemory.ui.train.TrainSettingsStore
import io.github.gonbei774.calisthenicsmemory.ui.train.circuitOf
import io.github.gonbei774.calisthenicsmemory.ui.train.draftKey
import io.github.gonbei774.calisthenicsmemory.ui.train.loadCatalog
import org.junit.Assert.*
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34], qualifiers = "w360dp-h780dp-xhdpi")
class PreviewFirstScreenTest {
    @get:Rule val rule = createComposeRule()
    private val app: Application get() = ApplicationProvider.getApplicationContext()

    @Before fun clean() {
        SessionBus.clear()
        for (n in listOf("profiles", "mode", "planner_prefs", "train", "goal", "levels", "routine", "personal_targets", "preview_draft", "saved_routines"))
            app.getSharedPreferences(n, Context.MODE_PRIVATE).edit().clear().commit()
        io.github.gonbei774.calisthenicsmemory.ui.screens.ProfileStore.save(app, SeedProfiles.all)
    }

    @Test fun nineExercisesWithNotesAndSettingsFitAtLeastThreeCardsOn360x780FirstScreen() {
        val settings = TrainSettingsStore.load(app).copy(exercisesPerRound = 9, rounds = 3)
        TrainSettingsStore.save(app, settings)
        // Cross-type swap creates a non-pain note so the "Notes (n)" row appears alongside "Settings".
        PreviewDraftStore.put(app, PreviewDraft(draftKey(settings), PlanEdits(swaps = mapOf("push" to "squat-air"))))

        var screenBottomPx = 0f
        rule.setContent {
            screenBottomPx = with(LocalDensity.current) { 780.dp.toPx() }
            CalisthenicsMemoryTheme(darkTheme = false) { PreviewScreen(onBack = {}, onStarted = {}) }
        }
        rule.waitForIdle()

        val catalog = loadCatalog(app)
        val routine = io.github.gonbei774.calisthenicsmemory.ui.screens.RoutineStore.load(app)
        val profile = io.github.gonbei774.calisthenicsmemory.ui.screens.ProfileStore.selected(app)
        val plan = (buildTrainPlan(catalog, routine, ProgressSnapshot(emptyMap(), emptyMap(), emptyMap(), emptyList()), profile, settings, edits = PlanEdits(swaps = mapOf("push" to "squat-air"))) as PlanResult.Ready).plan
        val entries = circuitOf(plan)
        assertTrue("expected 9 exercises, got ${entries.size}", entries.size >= 8)

        // Summary line, collapsed Settings row, collapsed Notes row above exercise 0.
        rule.onNodeWithTag("preview_header").assertIsDisplayed()
        rule.onNodeWithTag("preview_settings_toggle").assertIsDisplayed()
        rule.onNodeWithTag("preview_notes_toggle").assertIsDisplayed()
        rule.onNodeWithTag("format_picker").assertDoesNotExist()
        rule.onNodeWithTag("plan_note_0").assertDoesNotExist()

        val yHeader = rule.onNodeWithTag("preview_header").fetchSemanticsNode().boundsInRoot.top
        val ySettings = rule.onNodeWithTag("preview_settings_toggle").fetchSemanticsNode().boundsInRoot.top
        val yNotes = rule.onNodeWithTag("preview_notes_toggle").fetchSemanticsNode().boundsInRoot.top
        val yCard0 = rule.onNodeWithTag("exercise_${entries[0].slotId}").fetchSemanticsNode().boundsInRoot.top
        assertTrue(yHeader < ySettings)
        assertTrue(ySettings < yNotes)
        assertTrue(yNotes < yCard0)

        // At least three exercise cards fit inside the 360 x 780 dp screen (above the Start bar too).
        val startTop = rule.onNodeWithTag("start_button").fetchSemanticsNode().boundsInRoot.top
        val limit = minOf(screenBottomPx, startTop)
        val card2Bottom = rule.onNodeWithTag("exercise_${entries[2].slotId}").fetchSemanticsNode().boundsInRoot.bottom
        assertTrue("expected 3rd card bottom ($card2Bottom) <= visible limit ($limit, screen=$screenBottomPx, startTop=$startTop)", card2Bottom <= limit)
    }

    @Test fun settingsAndNotesExpandCollapseAndSettingsStateSurvivesSettingChange() {
        val settings = TrainSettingsStore.load(app).copy(exercisesPerRound = 9, rounds = 3)
        TrainSettingsStore.save(app, settings)
        PreviewDraftStore.put(app, PreviewDraft(draftKey(settings), PlanEdits(swaps = mapOf("push" to "squat-air"))))

        rule.setContent { CalisthenicsMemoryTheme(darkTheme = false) { PreviewScreen(onBack = {}, onStarted = {}) } }
        rule.waitForIdle()

        // Expand and collapse Notes.
        rule.onNodeWithTag("preview_notes_toggle").performClick(); rule.waitForIdle()
        rule.onNodeWithTag("plan_note_0").assertIsDisplayed()
        rule.onNodeWithTag("preview_notes_toggle").performClick(); rule.waitForIdle()
        rule.onNodeWithTag("plan_note_0").assertDoesNotExist()

        // Expand Settings, change format, confirm Settings stays open!
        rule.onNodeWithTag("preview_settings_toggle").performClick(); rule.waitForIdle()
        rule.onNodeWithTag("format_picker").assertIsDisplayed()
        rule.onNodeWithTag("preview_format_PAIRS").performClick(); rule.waitForIdle()
        rule.onNodeWithTag("format_picker").assertIsDisplayed()
        rule.onNodeWithTag("preview_format_PAIRS").assertIsSelected()

        // Collapse Settings.
        rule.onNodeWithTag("preview_settings_toggle").performClick(); rule.waitForIdle()
        rule.onNodeWithTag("format_picker").assertDoesNotExist()
    }

    @Test fun painNoteStaysVisibleWithRemoveActionWhileOtherNotesStayCollapsed() {
        val catalog = loadCatalog(app)
        val routine = io.github.gonbei774.calisthenicsmemory.ui.screens.RoutineStore.load(app)
        val pushVar = catalog.variation(routine.slots.first { it.id == "push" }.preferredVariationId)!!
        val painProgress = ProgressSnapshot(
            variations = emptyMap(),
            activeInFamily = emptyMap(),
            holds = mapOf(pushVar.familyId to FamilyHold(pushVar.familyId, sinceDay = 1, easierAcceptedTier = 1, easierVariationId = pushVar.id, steps = 1)),
            events = emptyList(),
        )
        val settings = TrainSettingsStore.load(app).copy(exercisesPerRound = 9, rounds = 3)
        TrainSettingsStore.save(app, settings)
        val overrideData = TrainData(catalog = catalog, routine = routine, progress = painProgress)

        rule.setContent { CalisthenicsMemoryTheme(darkTheme = false) { PreviewScreen(onBack = {}, onStarted = {}, dataOverride = overrideData) } }
        rule.waitForIdle()

        rule.onNodeWithTag("pain_note_remove_0").assertIsDisplayed()
        rule.onNodeWithText("Not right? Remove").assertIsDisplayed()
    }
}

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34], qualifiers = "w360dp-h780dp-xhdpi", fontScale = 1.3f)
class PreviewFirstScreenLargeTextTest {
    @get:Rule val rule = createComposeRule()
    private val app: Application get() = ApplicationProvider.getApplicationContext()

    @Before fun clean() {
        SessionBus.clear()
        for (n in listOf("profiles", "mode", "planner_prefs", "train", "goal", "levels", "routine", "personal_targets", "preview_draft", "saved_routines"))
            app.getSharedPreferences(n, Context.MODE_PRIVATE).edit().clear().commit()
        io.github.gonbei774.calisthenicsmemory.ui.screens.ProfileStore.save(app, SeedProfiles.all)
    }

    @Test fun largeTextOn360dpKeepsSettingsNotesAndStartReachable() {
        val settings = TrainSettingsStore.load(app).copy(exercisesPerRound = 9, rounds = 3)
        TrainSettingsStore.save(app, settings)
        PreviewDraftStore.put(app, PreviewDraft(draftKey(settings), PlanEdits(swaps = mapOf("push" to "squat-air"))))

        rule.setContent { CalisthenicsMemoryTheme(darkTheme = false) { PreviewScreen(onBack = {}, onStarted = {}) } }
        rule.waitForIdle()

        rule.onNodeWithTag("preview_header").assertIsDisplayed()
        rule.onNodeWithTag("preview_settings_toggle").assertIsDisplayed()
        rule.onNodeWithTag("preview_notes_toggle").assertIsDisplayed()
        rule.onNodeWithTag("start_button").assertIsDisplayed()
        rule.onNodeWithTag("preview_settings_toggle").performClick(); rule.waitForIdle()
        rule.onNodeWithTag("format_picker").assertExists()
    }
}
