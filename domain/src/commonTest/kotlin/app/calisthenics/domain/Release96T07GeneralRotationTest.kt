package app.calisthenics.domain

import app.calisthenics.domain.content.parseCatalog
import app.calisthenics.domain.equipment.SeedProfiles
import app.calisthenics.domain.feedback.*
import app.calisthenics.domain.model.*
import app.calisthenics.domain.planner.*
import app.calisthenics.domain.progression.ProgressSnapshot
import app.calisthenics.domain.progression.ProgressionEngine
import app.calisthenics.domain.progression.UserAction
import app.calisthenics.domain.routine.StarterRoutine
import kotlinx.serialization.json.Json
import kotlin.test.Test

/**
 * Release 9.6 T07 (R7, R8, D5, D7):
 * - 9-exercise general-strength A/B rotation (4 fixed + 5 rotating slots)
 * - Explicit RR pairs order (pull+squat, push2+hips, row+push, core1+core2, extra alone)
 * - Same-rung alternate rotation only on fixed slots
 * - Equipment fallbacks (travel profile)
 * - Determinism, self-healing when a rotating type is swapped out, drop order (< 9), legacy draft decoding
 */
class Release96T07GeneralRotationTest {
    private val catalog = parseCatalog(fixtureText("content/starter/catalog.json"))
    private val engine = ProgressionEngine(catalog)

    private val homeWithDip = SeedProfiles.home.copy(
        items = SeedProfiles.home.items + EquipmentItem("dip-support", 1) + EquipmentItem("low-bar", 1),
    )

    private fun build(
        progress: ProgressSnapshot,
        profile: EquipmentProfile = homeWithDip,
        format: WorkoutFormat = WorkoutFormat.PAIRS,
        count: Int? = null,
        edits: PlanEdits = PlanEdits(),
        day: Int = 1,
    ): WorkoutPlan {
        val settings = TrainSettings(
            goalId = "general",
            profileId = profile.id,
            rounds = 3,
            format = format,
            exercisesPerRound = count,
        )
        return (buildTrainPlan(catalog, StarterRoutine.routine, progress, profile, settings, nowDay = day, edits = edits) as PlanResult.Ready).plan
    }

    private fun round1(plan: WorkoutPlan): List<TimelineBlock> {
        val firstRound = plan.blocks.filter { it.type == BlockType.WORK }.mapNotNull { it.roundIndex }.minOrNull() ?: 1
        return plan.blocks.filter { it.type == BlockType.WORK && it.roundIndex == firstRound }.distinctBy { it.slotId }
    }

    private fun completePlan(day: Int, plan: WorkoutPlan): List<SessionEvidence> {
        val work = plan.blocks.filter { it.type == BlockType.WORK }
        val exec = work.associate { it.id to Execution.COMPLETED }
        val outcomes = resolveFeedback(plan, exec)
        return deriveEvidence(
            sessionId = "s-$day",
            day = day,
            plan = plan,
            outcomes = outcomes,
            familyOf = { catalog.variation(it)!!.familyId },
            minQualifyingBlocksOf = { id, t -> catalog.policyForVariation(id)?.tiers?.firstOrNull { it.index == (t ?: 1) }?.minQualifyingBlocks ?: 2 },
            recordedAtEpochMs = day * 86_400_000L,
            effectivePolicyOf = { catalog.policyForVariation(it) },
        )
    }

    @Test
    fun twelveSimulatedWorkoutsAlternateEveryRotatingTypeEverySecondSession() {
        val evs = mutableListOf<SessionEvidence>()
        val actions = listOf(UserAction.SelfAssessment(0, "pullup-full", 1))
        val slotHistory = mutableMapOf<String, MutableList<String>>()

        for (i in 0 until 12) {
            val day = 1 + i * 2
            val snap = engine.replay(evs, actions)
            val plan = build(snap, day = day)
            val r1 = round1(plan)
            assertEquals("Workout $i should have 9 exercises", 9, r1.size)
            for (b in r1) {
                slotHistory.getOrPut(b.slotId!!) { mutableListOf() } += b.variationId!!
            }
            evs += completePlan(day, plan)
        }

        // Check all 5 rotating slots alternate strictly A, B, A, B, ...
        fun routeOf(vid: String) = catalog.mainRouteFor(vid)?.id ?: catalog.variation(vid)?.familyId ?: vid

        for (slotId in listOf("push2", "hinge", "core", "core2", "extra")) {
            val seen = slotHistory.getValue(slotId)
            assertEquals(12, seen.size)
            val routes = seen.map(::routeOf)
            val distinct = routes.distinct()
            assertEquals("$slotId should alternate between exactly 2 types, got $routes", 2, distinct.size)
            for (i in 0 until 11) {
                assertTrue("$slotId workout $i and ${i + 1} repeated ${routes[i]}", routes[i] != routes[i + 1])
            }
        }
    }

    @Test
    fun pairsOrderFollowsExplicitSlotGroupsAndOnlyFixedSlotsRotateAlternates() {
        val snap = engine.replay(
            emptyList(),
            listOf(
                UserAction.SelfAssessment(0, "pullup-full", 3),
                UserAction.SelfAssessment(0, "plank-long-lever", 4),
                UserAction.SelfAssessment(0, "split-squat", 3),
                UserAction.SelfAssessment(0, "inverted-row", 3),
                UserAction.SelfAssessment(0, "pushup-standard", 3),
            ),
        ).copy(routeWorkoutCounts = mapOf("pullup" to 1, "anti-extension" to 1, "squat" to 1))

        val plan = build(snap, format = WorkoutFormat.PAIRS)
        val r1 = round1(plan)
        assertEquals(9, r1.size)

        // Pair 1: pull + squat; Pair 2: push2 + hinge; Pair 3: row + push; Pair 4: core + core2; Pair 5: extra alone
        val byGroup = r1.groupBy { it.groupIndex }.mapValues { (_, bs) -> bs.map { it.slotId } }
        assertEquals(listOf("pull", "squat"), byGroup[1])
        assertEquals(listOf("push2", "hinge"), byGroup[2])
        assertEquals(listOf("row", "push"), byGroup[3])
        assertEquals(listOf("core", "core2"), byGroup[4])
        assertEquals(listOf("extra"), byGroup[5])

        // Fixed slot (pull) rotated to alternate chinup-full on odd routeWorkoutCounts;
        // Rotating slot (core) must NOT rotate to plank-shoulder-tap!
        assertEquals("chinup-full", r1.first { it.slotId == "pull" }.variationId)
        assertEquals("plank-long-lever", r1.first { it.slotId == "core" }.variationId)
    }

    @Test
    fun defaultExerciseCountIsNineAndDropOrderIsExtraThenCore2ThenPush2() {
        val snap = engine.replay(emptyList(), emptyList())
        val def = defaultExercisesPerRound(catalog, StarterRoutine.routine, snap, homeWithDip, TrainSettings(goalId = "general", profileId = homeWithDip.id, rounds = 3))
        assertEquals(9, def)

        val slots8 = round1(build(snap, count = 8)).map { it.slotId }.toSet()
        assertEquals(8, slots8.size)
        assertFalse("extra" in slots8)
        assertTrue("core2" in slots8 && "push2" in slots8)

        val slots7 = round1(build(snap, count = 7)).map { it.slotId }.toSet()
        assertEquals(7, slots7.size)
        assertFalse("extra" in slots7 || "core2" in slots7)
        assertTrue("push2" in slots7)

        val slots6 = round1(build(snap, count = 6)).map { it.slotId }.toSet()
        assertEquals(6, slots6.size)
        assertFalse("extra" in slots6 || "core2" in slots6 || "push2" in slots6)
    }

    @Test
    fun travelProfileUsesEquipmentFallbacksCleanlyAcrossSessionsAAndB() {
        val evs = mutableListOf<SessionEvidence>()
        // Session A on travel profile (chair + floor + wall, no bar, no dip-support, no band, no KB/DB):
        // pull uses towel-door-row (no duplicate row slot), push2 falls back to pike-pushup -> 8 distinct exercises.
        val planA = build(engine.replay(evs, emptyList()), profile = SeedProfiles.travel, day = 1)
        val r1A = round1(planA)
        assertEquals(8, r1A.size)
        assertEquals(8, r1A.map { it.variationId }.distinct().size)
        assertEquals("towel-door-row", r1A.first { it.slotId == "pull" }.variationId)
        assertEquals("pike-pushup", r1A.first { it.slotId == "push2" }.variationId)

        evs += completePlan(1, planA)
        // Session B on travel profile: core falls back to floor-legraise, core2 falls back to bird-dog, extra -> calf-raise!
        val planB = build(engine.replay(evs, emptyList()), profile = SeedProfiles.travel, day = 3)
        val r1B = round1(planB)
        assertEquals(8, r1B.size)
        val coreB = r1B.first { it.slotId == "core" }.variationId!!
        val core2B = r1B.first { it.slotId == "core2" }.variationId!!
        val extraB = r1B.first { it.slotId == "extra" }.variationId!!
        assertEquals("floor-legraise", catalog.mainRouteFor(coreB)?.id)
        assertEquals("bird-dog", core2B)
        assertEquals("calf", catalog.mainRouteFor(extraB)?.id)
    }

    @Test
    fun determinismAndSelfHealingWhenRotatingTypeSwappedOutAndPreviewLine() {
        val evs = mutableListOf<SessionEvidence>()
        val snap0 = engine.replay(evs, emptyList())
        // Determinism: two preview builds give identical exercises and summary line
        val p1 = build(snap0, day = 1)
        val p2 = build(snap0, day = 1)
        assertEquals(round1(p1).map { it.slotId to it.variationId }, round1(p2).map { it.slotId to it.variationId })
        val summaryA = generalSessionSummary(p1, catalog)!!
        assertEquals('A', summaryA.label)
        assertEquals(5, summaryA.variationIds.size)

        // Complete Session A -> next session is Session B (push2 = pike-pushup)
        evs += completePlan(1, p1)
        val snap1 = engine.replay(evs, emptyList())
        val planB = build(snap1, day = 3)
        assertEquals('B', generalSessionSummary(planB, catalog)!!.label)
        assertEquals("pike-pushup", round1(planB).first { it.slotId == "push2" }.variationId)

        // User swaps push2 out today (back to dip-support-hold) and completes the workout
        val swappedB = build(snap1, day = 3, edits = PlanEdits(swaps = mapOf("push2" to "dip-support-hold")))
        evs += completePlan(3, swappedB)
        // Next workout: pike-pushup was NOT done, so it stays next in line for push2!
        val nextPlan = build(engine.replay(evs, emptyList()), day = 5)
        assertEquals("pike-pushup", round1(nextPlan).first { it.slotId == "push2" }.variationId)
    }

    @Test
    fun legacyDraftsWithMixFieldsStillDecode() {
        val raw = """{"swaps":{"push":"pushup-diamond"},"mixSwaps":{"core2":"calf-raise"},"mixTaps":2,"mixEpochDay":20700}"""
        val decoded = Json { ignoreUnknownKeys = true }.decodeFromString(PlanEdits.serializer(), raw)
        assertEquals(mapOf("push" to "pushup-diamond"), decoded.swaps)
    }
}
