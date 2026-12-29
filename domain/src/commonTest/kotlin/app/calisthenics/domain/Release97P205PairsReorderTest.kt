package app.calisthenics.domain

import app.calisthenics.domain.content.parseCatalog
import app.calisthenics.domain.equipment.SeedProfiles
import app.calisthenics.domain.model.*
import app.calisthenics.domain.planner.*
import app.calisthenics.domain.progression.ProgressSnapshot
import app.calisthenics.domain.routine.StarterRoutine
import app.calisthenics.domain.routine.resolveSaved
import app.calisthenics.domain.routine.savedFrom
import app.calisthenics.domain.routine.settingsFor
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertTrue

class Release97P205PairsReorderTest {
    private val catalog = parseCatalog(fixtureText("content/starter/catalog.json"))
    private val none = ProgressSnapshot(emptyMap(), emptyMap(), emptyMap(), emptyList())

    private fun pairOrder(plan: WorkoutPlan): List<Pair<String, Int?>> =
        plan.blocks.filter { it.type == BlockType.WORK && it.roundIndex == 1 && it.side != Side.RIGHT }
            .map { it.slotId!! to it.groupIndex }

    @Test fun reorderExplicitGroupPairsFollowsNewOrderInTimeline() {
        val settings = TrainSettings(goalId = "general", profileId = SeedProfiles.home.id, rounds = 3, format = WorkoutFormat.PAIRS, exercisesPerRound = 9)
        val base = (buildTrainPlan(catalog, StarterRoutine.routine, none, SeedProfiles.home, settings) as PlanResult.Ready).plan
        val origIds = pairOrder(base).map { it.first }
        assertEquals(9, origIds.size)

        // Move the last slot (index 8) to index 0, and move index 4 to index 1.
        val moved = reorderIds(reorderIds(origIds, 8, 0), 5, 1)
        val plan = (buildTrainPlan(catalog, StarterRoutine.routine, none, SeedProfiles.home, settings, edits = PlanEdits(order = moved)) as PlanResult.Ready).plan
        val timelineRound1 = pairOrder(plan)
        assertEquals(moved, timelineRound1.map { it.first })
        assertEquals(listOf(1, 1, 2, 2, 3, 3, 4, 4, 5), timelineRound1.map { it.second })

        // Verify actual block timeline order across all 3 rounds inside pair 1 (first two slots alternate A,B,A,B,A,B).
        val pair1Blocks = plan.blocks.filter { it.type == BlockType.WORK && it.groupIndex == 1 && it.side != Side.RIGHT }
            .mapNotNull { it.slotId }
        assertEquals(listOf(moved[0], moved[1], moved[0], moved[1], moved[0], moved[1]), pair1Blocks)
    }

    @Test fun reorderExplicitTripletRoutineBreaksTripletIntoVisiblePairs() {
        val tripletRoutine = Routine(
            id = "rr-like",
            revision = 1,
            name = "RR-like",
            slots = listOf(
                RoutineSlot("pull", Pattern.PULL_VERTICAL, Area.UPPER_BODY, "pullup-full", group = 1),
                RoutineSlot("squat", Pattern.SQUAT, Area.LOWER_BODY, "squat-air", group = 1),
                RoutineSlot("core1", Pattern.CORE_ANTI_EXTENSION, Area.CORE, "plank", group = 2),
                RoutineSlot("core2", Pattern.CORE_ANTI_LATERAL, Area.CORE, "side-plank", group = 2),
                RoutineSlot("core3", Pattern.HINGE, Area.LOWER_BODY, "superman-hold", group = 2),
                RoutineSlot("push", Pattern.PUSH_HORIZONTAL, Area.UPPER_BODY, "pushup-standard", group = 3),
            ),
        )
        val settings = TrainSettings(goalId = "general", profileId = SeedProfiles.home.id, rounds = 2, format = WorkoutFormat.PAIRS)
        val newOrder = listOf("push", "core1", "pull", "core2", "squat", "core3")
        val plan = (buildTrainPlan(catalog, tripletRoutine, none, SeedProfiles.home, settings, edits = PlanEdits(order = newOrder)) as PlanResult.Ready).plan
        val round1 = pairOrder(plan)
        assertEquals(newOrder, round1.map { it.first })
        assertEquals(listOf(1, 1, 2, 2, 3, 3), round1.map { it.second })
    }

    @Test fun reorderThenAddAndSaveRoutineKeepInsertionPositionAndPairsOrder() {
        val settings = TrainSettings(goalId = "general", profileId = SeedProfiles.home.id, rounds = 2, format = WorkoutFormat.PAIRS, exercisesPerRound = 4)
        val baseRoutine = routineForPlan(catalog, StarterRoutine.routine, none, SeedProfiles.home, settings)
        val origIds = baseRoutine.slots.map { it.id }
        val newOrder = reorderIds(origIds, 3, 0)
        val addedSlot = slotFor(catalog.variation("calf-raise")!!)
        val edits = PlanEdits(order = newOrder, added = listOf(AddedSlot(afterSlotId = newOrder[0], slot = addedSlot)))

        val plan = (buildTrainPlan(catalog, baseRoutine, none, SeedProfiles.home, settings, edits = edits) as PlanResult.Ready).plan
        val expected = listOf(newOrder[0], addedSlot.id, newOrder[1], newOrder[2], newOrder[3])
        assertEquals(expected, pairOrder(plan).map { it.first })
        assertEquals(listOf(1, 1, 2, 2, 3), pairOrder(plan).map { it.second })

        // Saved routine bakes order into slots with group=null and clears overlay.order so future adds insert at afterSlotId.
        // PreviewScreen saves exercisesPerRound = exercisesPerRoundOf(plan) (5 here after adding calf-raise).
        val savedSettings = settings.copy(exercisesPerRound = 5)
        val saved = savedFrom("sr-p205", "Ordered", 1, baseRoutine, edits, savedSettings, baseRoutine.rule, 100L)
        assertTrue(saved.edits.order.isEmpty(), "saved routine overlay.order should be cleared after baking into slots")
        assertTrue(saved.routine.slots.all { it.group == null })

        val resolved = resolveSaved(saved, settingsFor(saved, TrainSettings()))
        val rebuilt = (buildTrainPlan(catalog, resolved.routine, none, SeedProfiles.home, resolved.settings, edits = resolved.edits) as PlanResult.Ready).plan
        assertEquals(expected, pairOrder(rebuilt).map { it.first })
        assertEquals(listOf(1, 1, 2, 2, 3), pairOrder(rebuilt).map { it.second })

        // Adding another exercise right at the start of the saved routine inserts at index 0.
        val extra = slotFor(catalog.variation("dip-support-hold")!!)
        val rebuiltWithAdd = (buildTrainPlan(
            catalog, resolved.routine, none, SeedProfiles.home, resolved.settings,
            edits = resolved.edits.copy(added = listOf(AddedSlot(afterSlotId = null, slot = extra))),
        ) as PlanResult.Ready).plan
        assertEquals(extra.id, pairOrder(rebuiltWithAdd).first().first)
    }

    @Test fun addThenReorderMovesAddedExerciseToItsDraggedPosition() {
        val settings = TrainSettings(goalId = "general", profileId = SeedProfiles.home.id, rounds = 2, format = WorkoutFormat.PAIRS, exercisesPerRound = 4)
        val baseRoutine = routineForPlan(catalog, StarterRoutine.routine, none, SeedProfiles.home, settings)
        val addedSlot = slotFor(catalog.variation("calf-raise")!!)
        val withAdd = baseRoutine.slots.map { it.id } + addedSlot.id
        val newOrder = reorderIds(withAdd, withAdd.lastIndex, 0)
        val edits = PlanEdits(
            added = listOf(AddedSlot(afterSlotId = baseRoutine.slots.last().id, slot = addedSlot)),
            order = newOrder,
        )
        val plan = (buildTrainPlan(catalog, baseRoutine, none, SeedProfiles.home, settings, edits = edits) as PlanResult.Ready).plan
        assertEquals(newOrder, pairOrder(plan).map { it.first })
        assertEquals(listOf(1, 1, 2, 2, 3), pairOrder(plan).map { it.second })
    }
}
