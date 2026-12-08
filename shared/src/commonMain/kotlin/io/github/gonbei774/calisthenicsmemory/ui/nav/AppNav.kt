// U01: navigation shell. One activity, four bottom tabs (Train, Progress, History, Settings) and a few full-screen routes.
// androidx.navigation is not available offline, so routes are a small sealed class kept in rememberSaveable.
package io.github.gonbei774.calisthenicsmemory.ui.nav

import io.github.gonbei774.calisthenicsmemory.platform.currentPlatformContext
import io.github.gonbei774.calisthenicsmemory.platform.PlatformBackHandler
import androidx.compose.animation.AnimatedContent
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.NavigationBarItemDefaults
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInHorizontally
import androidx.compose.animation.slideOutHorizontally
import androidx.compose.animation.togetherWith
import androidx.compose.foundation.layout.padding
import io.github.gonbei774.calisthenicsmemory.ui.icons.Icons
import io.github.gonbei774.calisthenicsmemory.ui.icons.filled.DateRange
import io.github.gonbei774.calisthenicsmemory.ui.icons.filled.PlayArrow
import io.github.gonbei774.calisthenicsmemory.ui.icons.filled.Settings
import io.github.gonbei774.calisthenicsmemory.ui.icons.filled.Star
import androidx.compose.material3.Icon
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import org.jetbrains.compose.resources.StringResource
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.platform.testTag
import org.jetbrains.compose.resources.stringResource
import io.github.gonbei774.calisthenicsmemory.shared.resources.*
import io.github.gonbei774.calisthenicsmemory.ui.screens.BackupScreen2
import io.github.gonbei774.calisthenicsmemory.ui.screens.ChatbotRoutinesScreen
import app.calisthenics.data.settings.AppTheme
import io.github.gonbei774.calisthenicsmemory.ui.history.HistoryScreen
import io.github.gonbei774.calisthenicsmemory.ui.history.SessionDetailScreen
import io.github.gonbei774.calisthenicsmemory.ui.screens.PrivacyScreen
import io.github.gonbei774.calisthenicsmemory.ui.progress.ProgressScreen
import io.github.gonbei774.calisthenicsmemory.ui.screens.LicensesScreen
import io.github.gonbei774.calisthenicsmemory.ui.onboarding.OnboardingScreen
import io.github.gonbei774.calisthenicsmemory.ui.screens.OnboardingStore
import io.github.gonbei774.calisthenicsmemory.ui.screens.ProfileEditScreen
import io.github.gonbei774.calisthenicsmemory.ui.screens.ProfilesScreen
import io.github.gonbei774.calisthenicsmemory.ui.session.SessionScreen
import io.github.gonbei774.calisthenicsmemory.ui.screens.SettingsScreen
import io.github.gonbei774.calisthenicsmemory.ui.train.PreviewScreen
import io.github.gonbei774.calisthenicsmemory.ui.train.TrainScreen

enum class Tab(val route: String, val labelRes: StringResource, val icon: ImageVector) {
    TRAIN("train", Res.string.tab_train, Icons.Filled.PlayArrow),
    PROGRESS("progress", Res.string.tab_progress, Icons.Filled.Star),
    HISTORY("history", Res.string.tab_history, Icons.Filled.DateRange),
    SETTINGS("settings", Res.string.tab_settings, Icons.Filled.Settings),
}

/** Full-screen routes. Tabs are routes too; [route] is the saved form. */
enum class Route(val route: String) {
    TRAIN("train"), PROGRESS("progress"), HISTORY("history"), SETTINGS("settings"),
    SESSION("session"), ONBOARDING("onboarding"), FIRST_RUN("first_run"), BACKUP("backup"), LICENSES("licenses"),
    PROFILES("profiles"), PROFILE_EDIT("profile_edit"), PREVIEW("preview"), HISTORY_DETAIL("history_detail"), PRIVACY("privacy"), CHATBOT("chatbot");

    val tab: Tab? get() = Tab.entries.firstOrNull { it.route == route }
    /** How deep in a flow the screen is: tabs 0, their sub-screens 1, the running workout 2 (drives the slide direction). */
    val depth: Int get() = when (this) { TRAIN, PROGRESS, HISTORY, SETTINGS, FIRST_RUN -> 0; SESSION -> 2; else -> 1 }

    companion object {
        fun of(route: String?) = entries.firstOrNull { it.route == route }
        fun of(tab: Tab) = entries.first { it.route == tab.route }
    }
}

@Composable
fun AppNav(theme: AppTheme = AppTheme.SYSTEM, onTheme: (AppTheme) -> Unit = {}) {
    val ctx = currentPlatformContext()
    var route by rememberSaveable {
        mutableStateOf((if (OnboardingStore.done(ctx)) Route.TRAIN else Route.FIRST_RUN).route)
    }
    // Where the profile editor returns to, and which profile it edits (null = new).
    var editId by rememberSaveable { mutableStateOf<String?>(null) }
    var detailId by rememberSaveable { mutableStateOf("") }
    var editFrom by rememberSaveable { mutableStateOf(Route.TRAIN.route) }
    var restoreFromFirstRun by rememberSaveable { mutableStateOf(false) }
    val current = Route.of(route) ?: Route.TRAIN
    fun go(r: Route) { route = r.route }
    val tab = current.tab

    Scaffold(
        bottomBar = {
            if (tab != null) {
                NavigationBar(Modifier.testTag("bottom_bar")) {
                    Tab.entries.forEach { t ->
                        NavigationBarItem(
                            selected = t == tab,
                            onClick = { go(Route.of(t)) },
                            icon = { Icon(t.icon, contentDescription = null) },
                            label = { Text(stringResource(t.labelRes)) },
                            colors = NavigationBarItemDefaults.colors(
                                selectedIconColor = io.github.gonbei774.calisthenicsmemory.ui.theme.AppAccentTheme.colors.text, selectedTextColor = io.github.gonbei774.calisthenicsmemory.ui.theme.AppAccentTheme.colors.text,
                                indicatorColor = MaterialTheme.colorScheme.surfaceVariant,
                                unselectedIconColor = MaterialTheme.colorScheme.outline, unselectedTextColor = MaterialTheme.colorScheme.outline,
                            ),
                            modifier = Modifier.testTag("tab_${t.route}"),
                        )
                    }
                }
            }
        },
    ) { pad ->
        val m = Modifier.padding(pad)
        // Shared-axis motion (plan §6): going deeper (Train → Preview → Session, Settings → a sub-screen) slides in from the right,
        // going back slides in from the left, switching tabs cross-fades.
        AnimatedContent(
            targetState = current,
            transitionSpec = {
                val deeper = targetState.depth > initialState.depth
                val shallower = targetState.depth < initialState.depth
                when {
                    deeper -> (slideInHorizontally(tween(260)) { it / 4 } + fadeIn(tween(260))) togetherWith (slideOutHorizontally(tween(260)) { -it / 4 } + fadeOut(tween(160)))
                    shallower -> (slideInHorizontally(tween(260)) { -it / 4 } + fadeIn(tween(260))) togetherWith (slideOutHorizontally(tween(260)) { it / 4 } + fadeOut(tween(160)))
                    else -> fadeIn(tween(180)) togetherWith fadeOut(tween(120))
                }
            },
            label = "route",
        ) { r ->
        when (r) {
            Route.TRAIN -> TrainScreen(m, onPreview = { go(Route.PREVIEW) }, onStarted = { go(Route.SESSION) },
                onEditProfile = { id -> editId = id; editFrom = Route.TRAIN.route; go(Route.PROFILE_EDIT) })
            Route.PREVIEW -> { PlatformBackHandler { go(Route.TRAIN) }; PreviewScreen(m, onBack = { go(Route.TRAIN) }, onStarted = { go(Route.SESSION) }) }
            Route.PROGRESS -> ProgressScreen(m)
            Route.HISTORY -> HistoryScreen(m, onOpenExercise = { OpenExercise.request(it); go(Route.PROGRESS) }, onOpen = { id -> detailId = id; go(Route.HISTORY_DETAIL) })
            Route.HISTORY_DETAIL -> { PlatformBackHandler { go(Route.HISTORY) }; SessionDetailScreen(detailId, m, onOpenExercise = { OpenExercise.request(it); go(Route.PROGRESS) }, onBack = { go(Route.HISTORY) }) }
            Route.PRIVACY -> { PlatformBackHandler { go(Route.SETTINGS) }; PrivacyScreen(m, onBack = { go(Route.SETTINGS) }) }
            Route.SETTINGS -> SettingsScreen(m, onLevels = { go(Route.ONBOARDING) }, onBackup = { go(Route.BACKUP) }, onLicenses = { go(Route.LICENSES) }, onProfiles = { go(Route.PROFILES) }, onPrivacy = { go(Route.PRIVACY) }, onChatbot = { go(Route.CHATBOT) }, theme = theme, onTheme = onTheme)
            Route.CHATBOT -> { PlatformBackHandler { go(Route.SETTINGS) }; ChatbotRoutinesScreen(m, onBack = { go(Route.SETTINGS) }) }
            Route.SESSION -> { PlatformBackHandler { go(Route.TRAIN) }; SessionScreen(m, onExit = { go(Route.TRAIN) }) }
            Route.FIRST_RUN -> OnboardingScreen(m, onBack = null, onDone = { OnboardingStore.setDone(ctx); go(Route.TRAIN) },
                onRestore = { restoreFromFirstRun = true; go(Route.BACKUP) })
            Route.ONBOARDING -> { PlatformBackHandler { go(Route.SETTINGS) }; OnboardingScreen(m, onBack = { go(Route.SETTINGS) }, onDone = { OnboardingStore.setDone(ctx); go(Route.SETTINGS) }) }
            Route.BACKUP -> {
                val backTo = if (restoreFromFirstRun) Route.FIRST_RUN else Route.SETTINGS
                PlatformBackHandler { restoreFromFirstRun = false; go(backTo) }
                BackupScreen2(m,
                    onBack = { restoreFromFirstRun = false; go(backTo) },
                    onRestored = if (restoreFromFirstRun) { { OnboardingStore.setDone(ctx); restoreFromFirstRun = false; go(Route.TRAIN) } } else null)
            }
            Route.PROFILES -> { PlatformBackHandler { go(Route.SETTINGS) }
                ProfilesScreen(m, onBack = { go(Route.SETTINGS) }, onEdit = { id -> editId = id; editFrom = Route.PROFILES.route; go(Route.PROFILE_EDIT) }) }
            Route.PROFILE_EDIT -> { val back = Route.of(editFrom) ?: Route.TRAIN; PlatformBackHandler { go(back) }
                ProfileEditScreen(m, profileId = editId, onDone = { go(back) }) }
            Route.LICENSES -> { PlatformBackHandler { go(Route.SETTINGS) }; LicensesScreen(onNavigateBack = { go(Route.SETTINGS) }) }
        }
        }
    }
}
