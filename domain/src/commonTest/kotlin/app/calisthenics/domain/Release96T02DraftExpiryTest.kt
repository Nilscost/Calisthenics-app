package app.calisthenics.domain

import app.calisthenics.domain.model.*
import app.calisthenics.domain.planner.*
import kotlinx.serialization.json.Json
import kotlin.test.Test

class Release96T02DraftExpiryTest {
    private val json = Json { ignoreUnknownKeys = true }

    private fun fullEdits() = PlanEdits(
        swaps = mapOf("push" to "pushup-archer", "core2" to "side-plank", "ext-row" to "inverted-row-bent-knees"),
        tierOverrides = mapOf("push" to 4),
        removed = setOf("hinge"),
        added = listOf(AddedSlot("push", RoutineSlot("add-dip", Pattern.PUSH_VERTICAL, Area.UPPER_BODY, "dip-parallel"))),
        stretchPicks = mapOf("push" to "stretch-chest"),
        extraStretches = mapOf("push" to listOf("stretch-hip")),
        roundStretchPicks = mapOf("1:push" to "stretch-chest"),
        freeTargets = mapOf("1:push" to 12),
        rule = ProgressionRule(RuleKind.REP_RANGE, sets = 3, from = 5, to = 8),
        cooldownMinutes = 7,
        cooldownStretches = listOf("stretch-chest"),
        cooldownRemoved = setOf("stretch-hip"),
        cooldownAdded = listOf("stretch-calf"),
        conditioningMinutes = 8,
        conditioningRemoved = setOf("burpee"),
        warmupRemoved = setOf("warmup-arm-circles"),
        levelFiveTargets = mapOf("push" to 14),
        overrideVariations = mapOf("push" to "pushup-archer"),
        overrideEpochDay = 20795L,
        mixSwaps = mapOf("core2" to "superman-hold"),
        mixTaps = 1,
        mixEpochDay = 20795L,
    )

    private fun sampleProgram() = ProgramContent(
        programId = "army-prt",
        name = "Army PRT",
        items = listOf(FixedProgramItem("pushup-standard", reps = 10)),
    )

    @Test fun legacyDraftJsonWithoutDraftEpochDayDecodesAndExpiresAllTodayEdits() {
        val legacyJson = """
            {
              "key": "general|-|-",
              "edits": {
                "swaps": {
                  "ext-row": "inverted-row-bent-knees",
                  "core2": "side-plank",
                  "push": "pushup-archer"
                },
                "removed": ["hinge"],
                "cooldownMinutes": 7
              },
              "rest": {"push": 90},
              "betweenSetMode": "REST",
              "preparationSeconds": 5,
              "modeRevision": 2,
              "ruleDefaultVersion": 1
            }
        """.trimIndent()
        val decoded = json.decodeFromString(PreviewDraft.serializer(), legacyJson)
        assertEquals(0L, decoded.draftEpochDay)
        assertTrue(decoded.hasTodayEdits())

        val expired = decoded.expireTodayEdits(20795L)
        assertFalse(expired.hasTodayEdits())
        assertEquals(PlanEdits(), expired.edits)
        assertEquals(emptyMap<String, Int>(), expired.rest)
        assertNull(expired.program)
        assertEquals(BetweenSetMode.REST, expired.betweenSetMode)
        assertEquals(2L, expired.modeRevision)
    }

    @Test fun sameDayDraftKeepsAllTodayEdits() {
        val draft = PreviewDraft(
            key = "general|-|-",
            edits = fullEdits(),
            rest = mapOf("push" to 75),
            program = sampleProgram(),
            betweenSetMode = BetweenSetMode.REST,
            preparationSeconds = 8,
            modeRevision = 3L,
            ruleDefaultVersion = 1,
            draftEpochDay = 20795L,
        )
        assertTrue(draft.hasTodayEdits())
        val kept = draft.expireTodayEdits(20795L)
        assertEquals(draft, kept)
    }

    @Test fun nextDayExpiresAllTodayEdits() {
        val draft = PreviewDraft(
            key = "general|-|-",
            edits = fullEdits(),
            rest = mapOf("push" to 75),
            program = sampleProgram(),
            betweenSetMode = BetweenSetMode.STRETCH,
            preparationSeconds = 8,
            modeRevision = 3L,
            ruleDefaultVersion = 1,
            draftEpochDay = 20795L,
        )
        val next = draft.expireTodayEdits(20796L)
        assertFalse(next.hasTodayEdits())
        assertEquals(PlanEdits(), next.edits)
        assertEquals(emptyMap<String, Int>(), next.rest)
        assertNull(next.program)
        assertEquals(0L, next.draftEpochDay)
        assertEquals(BetweenSetMode.STRETCH, next.betweenSetMode)
        assertEquals(3L, next.modeRevision)
    }

    @Test fun clearTodayEditsClearsAllTodayFields() {
        val draft = PreviewDraft(
            key = "general|-|-",
            edits = fullEdits(),
            rest = mapOf("push" to 75),
            program = sampleProgram(),
            betweenSetMode = BetweenSetMode.FLOW,
            modeRevision = 4L,
            draftEpochDay = 20795L,
        )
        val cleared = draft.clearTodayEdits()
        assertFalse(cleared.hasTodayEdits())
        assertEquals(PlanEdits(), cleared.edits)
        assertEquals(emptyMap<String, Int>(), cleared.rest)
        assertNull(cleared.program)
        assertEquals(BetweenSetMode.FLOW, cleared.betweenSetMode)
        assertEquals(4L, cleared.modeRevision)
    }

    @Test fun emptyDraftHasNoTodayEdits() {
        assertFalse(PreviewDraft("general|-|-").hasTodayEdits())
        assertFalse(PreviewDraft("general|-|-", betweenSetMode = BetweenSetMode.REST, modeRevision = 1L).hasTodayEdits())
    }
}
