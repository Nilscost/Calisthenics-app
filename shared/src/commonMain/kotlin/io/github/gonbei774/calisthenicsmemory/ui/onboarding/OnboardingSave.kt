// U08: what the questionnaire writes. Kept apart from the UI so it can be tested; it overwrites levels on a redo.
package io.github.gonbei774.calisthenicsmemory.ui.onboarding

import io.github.gonbei774.calisthenicsmemory.platform.nowEpochMs
import io.github.gonbei774.calisthenicsmemory.platform.PlatformContext
import app.calisthenics.domain.intake.StartLevel
import app.calisthenics.domain.intake.routineFromLevels
import app.calisthenics.domain.model.Catalog
import app.calisthenics.domain.model.EquipmentProfile
import io.github.gonbei774.calisthenicsmemory.ui.screens.*
import io.github.gonbei774.calisthenicsmemory.ui.train.TrainSettingsStore

data class OnboardingResult(
    val goalId: String,
    /** Replaces the profile with the same id (the first-run profile is "home"). */
    val profile: EquipmentProfile,
    val levels: List<StartLevel>,
    val pull: StartLevel?,
    val timed: Boolean,
    val rounds: Int,
    val stretchOn: Boolean,
    /** V22: a ready-made routine chosen as the objective (the questionnaire's levels still say where each exercise starts). */
    val routineId: String? = null,
)

object OnboardingSave {
    fun save(ctx: PlatformContext, catalog: Catalog, r: OnboardingResult, nowMs: Long = nowEpochMs(), markReset: Boolean = OnboardingStore.done(ctx)) {
        LevelStore.save(ctx, r.levels.associate { it.variationId to it.storedTier }, restart = true) // overwrites: a redo replaces the old levels
        // W2 (owner) / 9.6 D10: only stamp resetAtMs on a redo, never on a first install (so restoring a backup afterward keeps all restored sessions).
        if (markReset) LevelStore.markReset(ctx, nowMs)
        SuggestionStore.clearAll(ctx)
        ProfileStore.upsert(ctx, r.profile)
        ProfileStore.select(ctx, r.profile.id)
        // every answered family: the usual plan prescribes exactly what was answered
        RoutineStore.save(ctx, routineFromLevels(catalog, RoutineStore.load(ctx), r.levels))
        val base = TrainSettingsStore.load(ctx).copy(goalId = r.goalId, profileId = r.profile.id, rounds = r.rounds, timed = r.timed, stretchOn = r.stretchOn, routineId = null)
        val preset = app.calisthenics.domain.routine.Presets.byId(r.routineId, catalog, r.profile)
        TrainSettingsStore.save(ctx, if (preset != null) app.calisthenics.domain.routine.settingsFor(preset, base) else base)
        OnboardingStore.setDone(ctx)
    }
}
