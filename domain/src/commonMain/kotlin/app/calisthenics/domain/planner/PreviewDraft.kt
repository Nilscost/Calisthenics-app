package app.calisthenics.domain.planner

import app.calisthenics.domain.model.BetweenSetMode
import kotlinx.serialization.Serializable

@Serializable
data class PreviewDraft(
    val key: String,
    /** Level, swap, add, remove, stretch picks, typed numbers, rule, cool-down changes. */
    val edits: PlanEdits = PlanEdits(),
    /** Rest per slot chosen with the rest steppers. */
    val rest: Map<String, Int> = emptyMap(),
    /** R8.1-T08 (F9): the items of a program being edited in the Preview (the catalog program itself never changes). */
    val program: ProgramContent? = null,
    val betweenSetMode: BetweenSetMode? = null,
    val preparationSeconds: Int = 5,
    /** Revisions explicit Flow/Rest/Stretch edits across Train and Preview. */
    val modeRevision: Long = 0L,
    /** 0 means a legacy draft whose rule provenance is unknown; current drafts are stamped 1. */
    val ruleDefaultVersion: Int = 0,
    /** 9.6 (D8, D10): epoch day when today-only edits were written; 0 means a legacy draft (counts as expired). */
    val draftEpochDay: Long = 0L,
) {
    fun hasTodayEdits(): Boolean = edits.hasAnyEdits() || rest.isNotEmpty() || program != null
    fun hasModeMetadata(): Boolean = betweenSetMode != null || modeRevision > 0L

    /** Clears all today-only Preview edits (on workout start or day rollover), keeping mode metadata intact. */
    fun clearTodayEdits(): PreviewDraft = copy(
        edits = PlanEdits(),
        rest = emptyMap(),
        program = null,
        draftEpochDay = 0L,
    )

    /** Today-only edits expire on any different day or when unstamped (legacy drafts with draftEpochDay == 0). */
    fun expireTodayEdits(todayEpochDay: Long): PreviewDraft {
        if (!hasTodayEdits()) return this
        if (draftEpochDay == 0L || draftEpochDay != todayEpochDay) return clearTodayEdits()
        return copy(edits = edits.expireLevelOverrides(todayEpochDay).expireMix(todayEpochDay))
    }
}

/** The objective a draft belongs to: a goal or body focus, a saved routine, or a program. */
fun draftKey(s: TrainSettings): String = listOf(s.goalId, s.routineId ?: "-", s.fixedProgramId ?: "-").joinToString("|")
