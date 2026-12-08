package app.calisthenics.data.settings

import app.calisthenics.domain.planner.PreviewDraft
import kotlinx.serialization.json.Json

object PreviewDraftStore {
    private val json = Json { ignoreUnknownKeys = true }
    private fun p(ctx: SettingsProvider) = ctx.legacy("preview_draft")

    /** The draft saved for [key], or null when there is none, it belongs to another objective, or its today-only edits expired with no mode metadata. */
    fun get(ctx: SettingsProvider, key: String, todayEpochDay: Long): PreviewDraft? {
        val d = runCatching { p(ctx).getString("draft", null)?.let { json.decodeFromString(PreviewDraft.serializer(), it) } }.getOrNull()
        val matched = d?.takeIf { it.key == key } ?: return null
        val fresh = matched.expireTodayEdits(todayEpochDay)
        if (!fresh.hasTodayEdits() && !fresh.hasModeMetadata()) return null
        return fresh
    }

    fun put(ctx: SettingsProvider, d0: PreviewDraft, todayEpochDay: Long) {
        if (!d0.hasTodayEdits() && !d0.hasModeMetadata()) {
            clear(ctx)
            return
        }
        val stampedEdits = if (d0.edits.hasLevelOverrides() && d0.edits.overrideEpochDay == 0L)
            d0.edits.copy(overrideEpochDay = todayEpochDay) else d0.edits
        val d = if (d0.hasTodayEdits()) d0.copy(edits = stampedEdits, draftEpochDay = todayEpochDay)
            else d0.copy(edits = stampedEdits, draftEpochDay = 0L)
        runCatching { p(ctx).edit().putString("draft", json.encodeToString(PreviewDraft.serializer(), d)).apply() }
    }

    /** Clears all today-only edits (used when a workout starts), keeping mode metadata if present. */
    fun clearTodayEdits(ctx: SettingsProvider, key: String, todayEpochDay: Long) {
        val d = get(ctx, key, todayEpochDay) ?: return
        if (!d.hasTodayEdits()) return
        val cleared = d.clearTodayEdits()
        if (cleared.hasModeMetadata()) put(ctx, cleared, todayEpochDay) else clear(ctx)
    }

    fun clear(ctx: SettingsProvider) {
        runCatching { p(ctx).edit().remove("draft").apply() }
    }
}
