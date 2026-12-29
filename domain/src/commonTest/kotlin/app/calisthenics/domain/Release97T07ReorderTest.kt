package app.calisthenics.domain

import app.calisthenics.domain.content.parseCatalog
import app.calisthenics.domain.equipment.SeedProfiles
import app.calisthenics.domain.model.*
import app.calisthenics.domain.planner.*
import app.calisthenics.domain.progression.ProgressSnapshot
import app.calisthenics.domain.routine.StarterRoutine
import app.calisthenics.domain.routine.resolveSaved
import app.calisthenics.domain.routine.settingsFor
import kotlinx.serialization.json.Json
import kotlin.test.Test

class Release97T07ReorderTest {
    private val catalog = parseCatalog(fixtureText("content/starter/catalog.json"))
    private val none = ProgressSnapshot(emptyMap(), emptyMap(), emptyMap(), emptyList())

    @Test fun reorderIsReflectedInStartedPlanAndPairsFollowNewOrder() {
        val settings = TrainSettings(goalId = "general", profileId = SeedProfiles.home.id, rounds = 3, format = WorkoutFormat.PAIRS, exercisesPerRound = 6)
        val base = (buildTrainPlan(catalog, StarterRoutine.routine, none, SeedProfiles.home, settings) as PlanResult.Ready).plan
        val origSlots = base.blocks.filter { it.type == BlockType.WORK && it.roundIndex == 1 && it.side != Side.RIGHT }.mapNotNull { it.slotId }
        kotlin.test.assertEquals(6, origSlots.size)

        val reorderedIds = reorderIds(origSlots, from = origSlots.lastIndex, to = 0)
        val edits = PlanEdits(order = reorderedIds)
        val plan = (buildTrainPlan(catalog, StarterRoutine.routine, none, SeedProfiles.home, settings, edits = edits) as PlanResult.Ready).plan

        val newSlots = plan.blocks.filter { it.type == BlockType.WORK && it.roundIndex == 1 && it.side != Side.RIGHT }.mapNotNull { it.slotId }
        // In PAIRS format with explicit order, partners pair sequentially following the new order (0+1, 2+3, 4+5).
        kotlin.test.assertEquals(reorderedIds, newSlots)
        val groups = plan.blocks.filter { it.type == BlockType.WORK && it.roundIndex == 1 && it.side != Side.RIGHT }.map { it.groupIndex }
        kotlin.test.assertEquals(listOf(1, 1, 2, 2, 3, 3), groups)
    }

    @Test fun reorderSurvivesSavedRoutineAndOldPlanEditsDecode() {
        val settings = TrainSettings(goalId = "general", profileId = SeedProfiles.home.id, rounds = 3, format = WorkoutFormat.PAIRS, exercisesPerRound = 4)
        val baseRoutine = routineForPlan(catalog, StarterRoutine.routine, none, SeedProfiles.home, settings)
        val origSlots = baseRoutine.slots.map { it.id }
        val newOrder = reorderIds(origSlots, from = 2, to = 0)
        val edits = PlanEdits(order = newOrder)

        val saved = app.calisthenics.domain.routine.savedFrom("sr-1", "Reordered", 1, baseRoutine, edits, settings, baseRoutine.rule, 100L)
        val resolved = resolveSaved(saved, settingsFor(saved, TrainSettings()))
        val plan = (buildTrainPlan(catalog, resolved.routine, none, SeedProfiles.home, resolved.settings, edits = resolved.edits) as PlanResult.Ready).plan
        val builtSlots = plan.blocks.filter { it.type == BlockType.WORK && it.roundIndex == 1 && it.side != Side.RIGHT }.mapNotNull { it.slotId }
        kotlin.test.assertEquals(newOrder, builtSlots)

        // Old PlanEdits JSON without `order` field still decodes cleanly.
        val json = Json { ignoreUnknownKeys = true }
        val legacy = json.decodeFromString(PlanEdits.serializer(), """{"removed":["extra"]}""")
        kotlin.test.assertEquals(emptyList(), legacy.order)
        kotlin.test.assertEquals(setOf("extra"), legacy.removed)
    }
}
