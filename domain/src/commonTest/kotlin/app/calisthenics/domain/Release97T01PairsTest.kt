package app.calisthenics.domain

import app.calisthenics.domain.content.parseCatalog
import app.calisthenics.domain.equipment.SeedProfiles
import app.calisthenics.domain.model.*
import app.calisthenics.domain.planner.*
import app.calisthenics.domain.progression.ProgressSnapshot
import app.calisthenics.domain.routine.Presets
import app.calisthenics.domain.routine.StarterRoutine
import app.calisthenics.domain.routine.resolveSaved
import app.calisthenics.domain.routine.settingsFor
import app.calisthenics.domain.session.HeaderKind
import app.calisthenics.domain.session.headerFor
import kotlin.test.Test

class Release97T01PairsTest {
    private val catalog = parseCatalog(fixtureText("content/starter/catalog.json"))
    private val none = ProgressSnapshot(emptyMap(), emptyMap(), emptyMap(), emptyList())

    private val noBarProfile = EquipmentProfile(
        id = "no-bar",
        name = "No bar",
        items = listOf(
            EquipmentItem("low-bar"),
            EquipmentItem("dip-support"),
            EquipmentItem("chair"),
            EquipmentItem("box"),
            EquipmentItem("bench"),
        ),
        capabilities = setOf("floor-space", "wall"),
    )

    private fun build(
        profile: EquipmentProfile = noBarProfile,
        count: Int? = 9,
        rounds: Int = 3,
        format: WorkoutFormat = WorkoutFormat.PAIRS,
        edits: PlanEdits = PlanEdits(),
    ): WorkoutPlan = (buildTrainPlan(
        catalog, StarterRoutine.routine, none, profile,
        TrainSettings(goalId = "general", profileId = profile.id, rounds = rounds, format = format, exercisesPerRound = count),
        edits = edits,
    ) as PlanResult.Ready).plan

    private fun assertValidPairs(plan: WorkoutPlan, expectedSets: Int) {
        val work = plan.blocks.filter { it.type == BlockType.WORK && it.side != Side.RIGHT }
        val byGroup = work.groupBy { it.groupIndex }
        kotlin.test.assertTrue(byGroup.keys.none { it == null }, "every work block in PAIRS needs a groupIndex")
        val orderedGroups = work.mapNotNull { it.groupIndex }.distinct()
        val groupSlots = orderedGroups.map { g -> byGroup.getValue(g).mapNotNull { it.slotId }.distinct() }
        val totalSlots = groupSlots.sumOf { it.size }
        val singles = groupSlots.filter { it.size == 1 }
        val pairs = groupSlots.filter { it.size == 2 }
        if (totalSlots % 2 == 0) {
            kotlin.test.assertEquals(0, singles.size, "even count $totalSlots should have no single, got $groupSlots")
        } else {
            kotlin.test.assertEquals(1, singles.size, "odd count $totalSlots should have exactly 1 single, got $groupSlots")
            kotlin.test.assertEquals(1, groupSlots.last().size, "the lone exercise must come last, got $groupSlots")
        }
        kotlin.test.assertEquals(totalSlots / 2, pairs.size, "expected ${totalSlots / 2} pairs for $totalSlots exercises, got $groupSlots")
        for ((gi, slots) in orderedGroups.zip(groupSlots)) {
            val entries = byGroup.getValue(gi).map { it.slotId to it.roundIndex }
            if (slots.size == 2) {
                val (a, b) = slots
                val expected = (1..expectedSets).flatMap { r -> listOf(a to r, b to r) }
                kotlin.test.assertEquals(expected, entries, "group $gi must alternate A,B for $expectedSets sets")
            } else {
                val only = slots.single()
                val expected = (1..expectedSets).map { r -> only to r }
                kotlin.test.assertEquals(expected, entries, "single group $gi must run all $expectedSets sets")
            }
            for ((idx, block) in plan.blocks.withIndex()) {
                if (block.roundIndex != null && block.groupIndex == gi) {
                    val expectedKind = if (slots.size == 1) HeaderKind.EXERCISE else HeaderKind.PAIR
                    kotlin.test.assertEquals(expectedKind, headerFor(plan, block, idx).kind, "block ${block.id} in group $gi (size ${slots.size})")
                }
            }
        }
    }

    @Test fun noBarNineExercisesProducesFourPairsAndOneSingleLast() {
        val plan = build(noBarProfile, count = 9, rounds = 3)
        val total = exercisesPerRoundOf(plan)
        assertEquals(9, total)
        assertValidPairs(plan, 3)
    }

    @Test fun countsTwoThroughTwelveFollowPairInvariant() {
        for (profile in listOf(noBarProfile, SeedProfiles.home)) {
            for (count in 2..12) {
                val plan = build(profile, count = count, rounds = 3)
                assertValidPairs(plan, 3)
            }
        }
    }

    @Test fun swapAddAndRemoveKeepPairInvariant() {
        val base = build(noBarProfile, count = 9, rounds = 3)
        val r1Slots = base.blocks.filter { it.type == BlockType.WORK && it.roundIndex == 1 }.mapNotNull { it.slotId }.distinct()

        // Remove one partner from a complete pair (e.g. squat from pull+squat)
        val removed = build(noBarProfile, count = 9, rounds = 3, edits = PlanEdits(removed = setOf("squat")))
        assertValidPairs(removed, 3)

        // Remove two partners from two different pairs
        val removedTwo = build(noBarProfile, count = 9, rounds = 3, edits = PlanEdits(removed = setOf("squat", "hinge")))
        assertValidPairs(removedTwo, 3)

        // Add one exercise (turns 4 pairs + 1 single into 5 pairs)
        val calf = catalog.variation("calf-raise")!!
        val addedOne = build(noBarProfile, count = 9, rounds = 3, edits = PlanEdits(added = listOf(AddedSlot(r1Slots.first(), slotFor(calf)))))
        assertValidPairs(addedOne, 3)

        // Swap push2 for another push exercise
        val swapped = build(noBarProfile, count = 9, rounds = 3, edits = PlanEdits(swaps = mapOf("push2" to "pike-pushup")))
        assertValidPairs(swapped, 3)
    }

    @Test fun leftoverPairingAvoidsSamePrimaryMuscles() {
        val slots = listOf(
            PairSlot(explicitGroup = 1, primaryMuscles = setOf(Muscle.LATS)),
            PairSlot(explicitGroup = 1, primaryMuscles = setOf(Muscle.QUADS)),
            PairSlot(explicitGroup = 2, primaryMuscles = setOf(Muscle.CHEST, Muscle.TRICEPS)),
            PairSlot(explicitGroup = 3, primaryMuscles = setOf(Muscle.CHEST, Muscle.TRICEPS)),
            PairSlot(explicitGroup = 4, primaryMuscles = setOf(Muscle.CALVES)),
        )
        val groups = assignPairs(slots)
        assertEquals(listOf(listOf(0, 1), listOf(2, 4), listOf(3)), groups)
    }

    @Test fun recommendedRoutineTripletRemainsUnchanged() {
        val rr = Presets.recommended(catalog, SeedProfiles.home)
        val resolved = resolveSaved(rr, settingsFor(rr, TrainSettings()))
        val plan = (buildTrainPlan(catalog, resolved.routine, none, SeedProfiles.home, resolved.settings, edits = resolved.edits) as PlanResult.Ready).plan
        val work = plan.blocks.filter { it.type == BlockType.WORK && it.side != Side.RIGHT }
        val groupSizes = work.mapNotNull { it.groupIndex }.distinct().map { g ->
            work.filter { it.groupIndex == g }.mapNotNull { it.slotId }.distinct().size
        }
        assertEquals(listOf(2, 2, 2, 3), groupSizes)
    }

    @Test fun circuitAndStraightAreUnchanged() {
        val circuit = build(noBarProfile, count = 9, rounds = 3, format = WorkoutFormat.CIRCUIT)
        assertTrue(circuit.blocks.all { it.groupIndex == null })
        val cR1 = circuit.blocks.filter { it.type == BlockType.WORK && it.roundIndex == 1 && it.side != Side.RIGHT }.map { it.slotId }
        val cR2 = circuit.blocks.filter { it.type == BlockType.WORK && it.roundIndex == 2 && it.side != Side.RIGHT }.map { it.slotId }
        assertEquals(cR1, cR2)

        val straight = build(noBarProfile, count = 9, rounds = 3, format = WorkoutFormat.STRAIGHT)
        val sWork = straight.blocks.filter { it.type == BlockType.WORK && it.side != Side.RIGHT }
        val sGroups = sWork.mapNotNull { it.groupIndex }.distinct()
        assertEquals(cR1.size, sGroups.size)
        for (g in sGroups) {
            val entries = sWork.filter { it.groupIndex == g }.map { it.slotId }.distinct()
            assertEquals(1, entries.size)
            assertEquals(3, sWork.count { it.groupIndex == g })
        }
    }
}
