package app.calisthenics.data.settings

import app.calisthenics.domain.model.BetweenSetMode
import app.calisthenics.domain.model.FixedProgramItem
import app.calisthenics.domain.model.ProgressionRule
import app.calisthenics.domain.model.RuleKind
import app.calisthenics.domain.planner.PlanEdits
import app.calisthenics.domain.planner.PreviewDraft
import app.calisthenics.domain.planner.ProgramContent
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertNotNull
import kotlin.test.assertNull
import kotlin.test.assertTrue

class PreviewDraftExpiryTest {
    @Test fun putStampsDayAndGetExpiresAllTodayEditsOnNextDay() {
        val p = MemoryProvider()
        val draft = PreviewDraft(
            key = "general|-|-",
            edits = PlanEdits(
                swaps = mapOf("push" to "pushup-archer"),
                removed = setOf("core"),
                rule = ProgressionRule(RuleKind.REP_RANGE),
                cooldownMinutes = 8,
                conditioningMinutes = 7,
                warmupRemoved = setOf("warmup-1"),
            ),
            rest = mapOf("push" to 75),
            program = ProgramContent("p1", "Prog", listOf(FixedProgramItem("pushup-standard", reps = 10))),
            ruleDefaultVersion = 1,
        )
        PreviewDraftStore.put(p, draft, 20000L)
        val sameDay = PreviewDraftStore.get(p, draft.key, 20000L)
        assertNotNull(sameDay)
        assertEquals(20000L, sameDay.draftEpochDay)
        assertEquals(draft.edits, sameDay.edits)
        assertEquals(draft.rest, sameDay.rest)
        assertEquals(draft.program, sameDay.program)

        // Next day: all today-only edits expire (no mode metadata => null)
        assertNull(PreviewDraftStore.get(p, draft.key, 20001L))
    }

    @Test fun legacyDraftWithoutDayStampExpiresOnLoad() {
        val p = MemoryProvider()
        val legacyJson = """
            {"key":"general|-|-","edits":{"swaps":{"ext-row":"inverted-row-bent-knees","core2":"side-plank","push":"pushup-archer"}},"rest":{"push":90},"betweenSetMode":"REST","preparationSeconds":5,"modeRevision":1,"ruleDefaultVersion":1}
        """.trimIndent()
        p.open("preview_draft").edit { putString("draft", legacyJson) }

        val loaded = PreviewDraftStore.get(p, "general|-|-", 20795L)
        assertNotNull(loaded)
        assertTrue(loaded.edits.swaps.isEmpty())
        assertTrue(loaded.rest.isEmpty())
        assertEquals(BetweenSetMode.REST, loaded.betweenSetMode)
    }

    @Test fun putOnlySavesWhenDraftHasEditsOrModeMetadata() {
        val p = MemoryProvider()
        PreviewDraftStore.put(p, PreviewDraft("general|-|-"), 20000L)
        assertFalse(p.open("preview_draft").contains("draft"))
        assertNull(PreviewDraftStore.get(p, "general|-|-", 20000L))
    }

    @Test fun clearTodayEditsClearsSwapsRestAndProgramOnWorkoutStart() {
        val p = MemoryProvider()
        val draft = PreviewDraft(
            key = "general|-|-",
            edits = PlanEdits(swaps = mapOf("push" to "pushup-knee"), removed = setOf("core")),
            rest = mapOf("push" to 90),
            betweenSetMode = BetweenSetMode.STRETCH,
            modeRevision = 2L,
            ruleDefaultVersion = 1,
        )
        PreviewDraftStore.put(p, draft, 20000L)
        PreviewDraftStore.clearTodayEdits(p, draft.key, 20000L)

        val after = PreviewDraftStore.get(p, draft.key, 20000L)
        assertNotNull(after)
        assertTrue(after.edits.swaps.isEmpty())
        assertTrue(after.edits.removed.isEmpty())
        assertTrue(after.rest.isEmpty())
        assertEquals(BetweenSetMode.STRETCH, after.betweenSetMode)
        assertEquals(2L, after.modeRevision)

        // Without mode metadata, clearing today edits removes the draft completely
        val p2 = MemoryProvider()
        PreviewDraftStore.put(p2, PreviewDraft("general|-|-", edits = PlanEdits(swaps = mapOf("push" to "pushup-knee"))), 20000L)
        PreviewDraftStore.clearTodayEdits(p2, "general|-|-", 20000L)
        assertNull(PreviewDraftStore.get(p2, "general|-|-", 20000L))
        assertFalse(p2.open("preview_draft").contains("draft"))
    }
}
