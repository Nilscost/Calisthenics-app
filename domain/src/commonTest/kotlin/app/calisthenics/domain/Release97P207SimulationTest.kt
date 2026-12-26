package app.calisthenics.domain

import app.calisthenics.domain.content.parseCatalog
import app.calisthenics.domain.equipment.isAvailable
import app.calisthenics.domain.feedback.Execution
import app.calisthenics.domain.feedback.SessionEvidence
import app.calisthenics.domain.feedback.deriveEvidence
import app.calisthenics.domain.feedback.resolveFeedback
import app.calisthenics.domain.load.isLoaded
import app.calisthenics.domain.model.*
import app.calisthenics.domain.model.Target
import app.calisthenics.domain.planner.*
import app.calisthenics.domain.progression.MAX_HOLD_TOP_SECONDS
import app.calisthenics.domain.progression.ProgressionEngine
import app.calisthenics.domain.progression.UserAction
import app.calisthenics.domain.routine.StarterRoutine
import kotlin.test.Test
import kotlin.test.assertTrue

class Release97P207SimulationTest {
    private val catalog = parseCatalog(fixtureText("content/starter/catalog.json"))
    private val engine = ProgressionEngine(catalog)

    private data class SimStart(
        val id: String,
        val profile: EquipmentProfile,
        val exercisesPerRound: Int,
        val initialActions: List<UserAction> = emptyList(),
    )

    private val fullProfile = EquipmentProfile(
        id = "sim-full",
        name = "Full",
        items = listOf(
            EquipmentItem("pullup-bar"),
            EquipmentItem("low-bar"),
            EquipmentItem("dip-support"),
            EquipmentItem("parallettes"),
            EquipmentItem("bench"),
            EquipmentItem("box"),
            EquipmentItem("chair", suitability = setOf("stable")),
            EquipmentItem("foot-anchor"),
            EquipmentItem("resistance-band", strengthLabel = "assorted", suitability = setOf("stable-anchor")),
            EquipmentItem("sliders"),
            EquipmentItem("ab-wheel"),
            EquipmentItem("mat"),
        ),
        capabilities = setOf("floor-space", "wall"),
    )

    private val noBarProfile = EquipmentProfile(
        id = "sim-no-bar",
        name = "No bar",
        items = listOf(
            EquipmentItem("low-bar"),
            EquipmentItem("dip-support"),
            EquipmentItem("bench"),
            EquipmentItem("box"),
            EquipmentItem("chair", suitability = setOf("stable")),
            EquipmentItem("foot-anchor"),
            EquipmentItem("resistance-band", strengthLabel = "assorted", suitability = setOf("stable-anchor")),
            EquipmentItem("mat"),
        ),
        capabilities = setOf("floor-space", "wall"),
    )

    private val noBandProfile = EquipmentProfile(
        id = "sim-no-band",
        name = "No band",
        items = listOf(
            EquipmentItem("pullup-bar"),
            EquipmentItem("low-bar"),
            EquipmentItem("dip-support"),
            EquipmentItem("bench"),
            EquipmentItem("box"),
            EquipmentItem("chair", suitability = setOf("stable")),
            EquipmentItem("foot-anchor"),
            EquipmentItem("mat"),
        ),
        capabilities = setOf("floor-space", "wall"),
    )

    private val floorProfile = EquipmentProfile(
        id = "sim-floor",
        name = "Floor only",
        items = emptyList(),
        capabilities = setOf("floor-space", "wall"),
    )

    // 9.7 P3-02: fifth start with level 5 already completed on several exercises (no sliders so plank-long-lever repeats as fallback).
    private val levelFiveStartProfile = EquipmentProfile(
        id = "sim-level5-start",
        name = "Level 5 start",
        items = listOf(
            EquipmentItem("pullup-bar"),
            EquipmentItem("low-bar"),
            EquipmentItem("dip-support"),
            EquipmentItem("bench"),
            EquipmentItem("box"),
            EquipmentItem("chair", suitability = setOf("stable")),
            EquipmentItem("foot-anchor"),
            EquipmentItem("resistance-band", strengthLabel = "assorted", suitability = setOf("stable-anchor")),
            EquipmentItem("mat"),
        ),
        capabilities = setOf("floor-space", "wall"),
    )

    private val starts = listOf(
        SimStart("sim-full", fullProfile, 9),
        SimStart("sim-no-bar", noBarProfile, 8),
        SimStart("sim-no-band", noBandProfile, 9),
        SimStart("sim-floor", floorProfile, 8),
        SimStart(
            id = "sim-level5-start",
            profile = levelFiveStartProfile,
            exercisesPerRound = 9,
            initialActions = listOf(
                UserAction.SelfAssessment(0, "plank-long-lever", 6),
                UserAction.SelfAssessment(0, "pallof-press", 6),
                UserAction.SelfAssessment(0, "side-plank", 6),
                UserAction.SelfAssessment(0, "chinup-full", 6),
                UserAction.SelfAssessment(0, "dip-parallel", 6),
                UserAction.SelfAssessment(0, "pike-pushup", 6),
                UserAction.SelfAssessment(0, "pushup-archer", 6),
            ),
        ),
    )

    private fun isAtCap(vid: String, target: Target?): Boolean {
        val v = catalog.variation(vid) ?: return false
        if (v.isLoaded()) return true
        val t = target ?: return false
        if (t.type == TargetType.HOLD_SECONDS) return t.value >= MAX_HOLD_TOP_SECONDS
        val cap = catalog.policyForVariation(vid)?.maxRepsPerSet ?: return false
        return t.value >= cap
    }

    private fun slotSide(slotId: String, vid: String, routeId: String?): Char? {
        val rid = routeId ?: catalog.mainRouteFor(vid)?.id
        return when (slotId) {
            "push2" -> when (rid) { "dip" -> 'A'; "hspu" -> 'B'; else -> null }
            "hinge" -> when {
                rid == "hip-bridge" -> 'A'
                rid == "rdl-hinge" || vid.startsWith("slide-") -> 'B'
                else -> null
            }
            "core" -> when {
                rid == "anti-extension" || rid == "hollow" -> 'A'
                rid == "hanging-legraise" || rid == "floor-legraise" -> 'B'
                else -> null
            }
            "core2" -> when {
                rid == "side-plank" -> 'A'
                vid in setOf("pallof-press", "pallof-hold", "plank-shoulder-tap", "plank-arm-leg-reach", "bird-dog") -> 'B'
                else -> null
            }
            "extra" -> when (rid) { "extension" -> 'A'; "calf" -> 'B'; else -> null }
            else -> null
        }
    }

    private fun bothOptionsUsable(slotId: String, profile: EquipmentProfile): Boolean {
        fun routeUsable(routeId: String): Boolean {
            val route = catalog.routeById(routeId) ?: return false
            return route.mainPath.any { id ->
                val v = catalog.variation(id) ?: return@any false
                !v.routineOnly && !v.demonstrationHold && (v.kind == Kind.REPS || v.kind == Kind.HOLD) &&
                    catalog.policyFor(v) != null && isAvailable(v, profile)
            }
        }
        fun varUsable(id: String): Boolean {
            val v = catalog.variation(id) ?: return false
            return !v.routineOnly && !v.demonstrationHold && (v.kind == Kind.REPS || v.kind == Kind.HOLD) &&
                catalog.policyFor(v) != null && isAvailable(v, profile)
        }
        return when (slotId) {
            "push2" -> routeUsable("dip") && routeUsable("hspu")
            "hinge" -> routeUsable("hip-bridge") && routeUsable("rdl-hinge")
            "core" -> routeUsable("anti-extension") && (routeUsable("hanging-legraise") || routeUsable("floor-legraise"))
            "core2" -> routeUsable("side-plank") && listOf("pallof-press", "pallof-hold", "plank-shoulder-tap", "plank-arm-leg-reach", "bird-dog").any(::varUsable)
            "extra" -> routeUsable("extension") && routeUsable("calf")
            else -> false
        }
    }

    @Test fun thirtySixCleanWorkoutsMaintainInvariantsAcrossFiveStarts() {
        val allViolations = mutableListOf<String>()
        for (start in starts) {
            val profile = start.profile
            val evs = mutableListOf<SessionEvidence>()
            val lastSideBySlot = mutableMapOf<String, Char>()
            val streakByVar = mutableMapOf<String, Pair<Int?, Int>>()
            var day = 1

            val violations = mutableListOf<String>()
            var prevFilledSides = emptySet<String>()
            val maxTargetByVar = mutableMapOf<String, Int>()
            repeat(36) { w ->
                val snap = engine.replay(evs, start.initialActions)
                val planResult = buildTrainPlan(
                    catalog,
                    StarterRoutine.routine,
                    snap,
                    profile,
                    TrainSettings(
                        goalId = "general",
                        profileId = profile.id,
                        rounds = 3,
                        format = WorkoutFormat.PAIRS,
                        exercisesPerRound = start.exercisesPerRound,
                    ),
                    nowDay = day,
                )
                assertTrue(planResult is PlanResult.Ready, "${start.id} workout $w failed to plan: $planResult")
                val plan = planResult.plan
                val firstRound = plan.blocks
                    .filter { it.type == BlockType.WORK && (it.roundIndex == 1 || it.roundIndex == null) }
                    .distinctBy { it.slotId }
                val ids = firstRound.mapNotNull { it.variationId }

                // 1. No duplicate variation in any generated workout.
                if (ids.size != ids.distinct().size) {
                    violations += "${start.id} w$w DUP: $ids"
                }

                // Track any ext-* fillers that collide with a rotating A/B pair on constrained profiles (e.g. floor-only).
                val filledSidesNow = firstRound.filter { it.slotId?.startsWith("ext-") == true }.mapNotNull { b ->
                    val rid = b.progressionRouteId ?: b.variationId?.let { catalog.mainRouteFor(it)?.id }
                    when (rid) {
                        "dip", "hspu" -> "push2"
                        "hip-bridge", "rdl-hinge" -> "hinge"
                        "anti-extension", "hollow", "hanging-legraise", "floor-legraise" -> "core"
                        "side-plank" -> "core2"
                        "extension", "calf" -> "extra"
                        else -> null
                    }
                }.toSet()

                // 2. No pattern mismatch (MISSING_MOVEMENT) while a same-pattern strength option is usable.
                val mismatchNotes = plan.notes.filter { it.kind == NoteKind.MISSING_MOVEMENT }
                if (mismatchNotes.isNotEmpty()) {
                    violations += "${start.id} w$w MISMATCH: $mismatchNotes ($ids)"
                }

                // 3. A/B options alternate whenever both options are usable on this profile.
                for (b in firstRound) {
                    val slotId = b.slotId ?: continue
                    val vid = b.variationId ?: continue
                    if (slotId in GENERAL_ROTATING_SLOT_IDS && bothOptionsUsable(slotId, profile)) {
                        val side = slotSide(slotId, vid, b.progressionRouteId)
                        if (side != null) {
                            val prev = lastSideBySlot[slotId]
                            if (prev != null && prev == side && slotId !in prevFilledSides) {
                                violations += "${start.id} w$w NO-ALT slot=$slotId prev=$prev now=$side vid=$vid"
                            }
                            lastSideBySlot[slotId] = side
                        }
                    }

                    // 4. Track consecutive sessions at the exact same target value.
                    val targetVal = b.target?.value
                    if (targetVal != null) maxTargetByVar[vid] = maxOf(maxTargetByVar[vid] ?: 0, targetVal)
                    val (prevVal, prevCount) = streakByVar[vid] ?: (null to 0)
                    val nextCount = if (prevVal == targetVal) prevCount + 1 else 1
                    streakByVar[vid] = targetVal to nextCount
                    if (nextCount > 8 && !isAtCap(vid, b.target)) {
                        violations += "${start.id} w$w STUCK: $vid L${b.prescriptionTier}@${b.target} x$nextCount"
                    }
                }

                // 9.7 P3-02: derive evidence from the REAL plan through resolveFeedback + deriveEvidence with NO logged numbers (Done only).
                val work = plan.blocks.filter { it.type == BlockType.WORK }
                val outcomes = resolveFeedback(plan, work.associate { it.id to Execution.COMPLETED })
                evs += deriveEvidence(
                    sessionId = "${start.id}-w$w",
                    day = day,
                    plan = plan,
                    outcomes = outcomes,
                    familyOf = { catalog.variation(it)?.familyId ?: it },
                    minQualifyingBlocksOf = { v, tier -> catalog.policyForVariation(v)?.tiers?.firstOrNull { it.index == tier }?.minQualifyingBlocks ?: 2 },
                    recordedAtEpochMs = day * 86_400_000L,
                    loggedBlockIds = emptySet(),
                    effectivePolicyOf = catalog::policyForVariation,
                )

                prevFilledSides = filledSidesNow
                day += 2
            }
            if (start.id == "sim-level5-start") {
                // 9.8 T5: plank-long-lever advances to body-saw (no longer repeats mastered RKC plank); pallof-press still rises past 13.
                assertTrue((maxTargetByVar["body-saw"] ?: 0) > 0, "sim-level5-start should advance to body-saw, seen=$maxTargetByVar")
                val pallofMax = maxTargetByVar["pallof-press"] ?: 0
                assertTrue(pallofMax >= 14, "sim-level5-start should raise pallof-press past 13, got max=$pallofMax (seen=$maxTargetByVar)")
            }
            if (violations.isNotEmpty()) {
                println("=== VIOLATIONS for ${start.id} (${violations.size}) ===")
                violations.take(15).forEach(::println)
                allViolations += violations
            }
        }
        assertTrue(allViolations.isEmpty(), "total violations=${allViolations.size}; first: ${allViolations.firstOrNull()}")
    }

    @Test fun levelFiveStartRaisesPlankPastFiftyAndCapsHoldsAtNinetySeconds() {
        val routine = Routine(
            "r-plank", 1, "Plank",
            listOf(RoutineSlot("core", Pattern.CORE_ANTI_EXTENSION, Area.CORE, "plank-long-lever", progressionRouteId = "anti-extension")),
        )
        val actions = listOf(UserAction.SelfAssessment(0, "plank-long-lever", 6))
        // Isolate the true dead-end case (no other harder CORE_ANTI_EXTENSION exercises usable) to verify the 90 s hold cap.
        val excluded = catalog.variations
            .filter { it.id != "plank-long-lever" && Pattern.CORE_ANTI_EXTENSION in it.patterns }
            .map { it.id }
            .toSet()
        val evs = mutableListOf<SessionEvidence>()
        var day = 1
        repeat(40) { i ->
            val snap = engine.replay(evs, actions)
            val res = generate(
                PlanInput(
                    planId = "cap-$i",
                    createdAtEpochMs = day * 86_400_000L,
                    nowDay = day,
                    catalog = catalog,
                    routine = routine,
                    draft = app.calisthenics.domain.routine.SessionDraft(durationSeconds = 30 * 60, rounds = 3, focus = setOf(StrengthFocus.CORE), stretchAreas = emptySet(), profileId = levelFiveStartProfile.id, stretchOn = false, warmupOn = false, cooldownOn = false),
                    profile = levelFiveStartProfile,
                    progress = snap,
                    excludedVariationIds = excluded,
                ),
            )
            assertTrue(res is PlanResult.Ready)
            val plan = res.plan
            val work = plan.blocks.filter { it.type == BlockType.WORK }
            val outcomes = resolveFeedback(plan, work.associate { it.id to Execution.COMPLETED })
            evs += deriveEvidence(
                "cap-$i", day, plan, outcomes,
                { catalog.variation(it)?.familyId ?: it },
                { v, tier -> catalog.policyForVariation(v)?.tiers?.firstOrNull { it.index == tier }?.minQualifyingBlocks ?: 2 },
                recordedAtEpochMs = day * 86_400_000L,
                loggedBlockIds = emptySet(),
                effectivePolicyOf = catalog::policyForVariation,
            )
            day += 2
        }
        val finalPlank = engine.replay(evs, actions).variations.getValue("plank-long-lever")
        assertTrue((finalPlank.topTarget ?: 0) == MAX_HOLD_TOP_SECONDS, "expected plank-long-lever topTarget=$MAX_HOLD_TOP_SECONDS, got ${finalPlank.topTarget}")
    }

    @Test fun findingSetLoggedSimulationStartsAboveLevelOneAndProgressesCleanly() {
        val evs = mutableListOf<SessionEvidence>()
        val actions = emptyList<UserAction>()
        var day = 1
        var findingSetsSeen = 0
        var raisedAboveOne = 0
        repeat(12) { w ->
            val snap = engine.replay(evs, actions)
            val res = buildTrainPlan(
                catalog, StarterRoutine.routine, snap, fullProfile,
                TrainSettings(goalId = "general", profileId = fullProfile.id, rounds = 3, format = WorkoutFormat.PAIRS, exercisesPerRound = 8),
                nowDay = day,
            )
            assertTrue(res is PlanResult.Ready)
            val plan = res.plan
            val work = plan.blocks.filter { it.type == BlockType.WORK && it.variationId != null }
            val findingBlocks = work.filter { it.findingSet }
            if (w == 0) assertTrue(findingBlocks.isNotEmpty(), "first workout should include finding sets")
            val logged = mutableMapOf<String, Int>()
            val fb = work.associate { b ->
                val isHold = b.target?.type == TargetType.HOLD_SECONDS
                if (b.findingSet) {
                    findingSetsSeen++
                    val pol = catalog.policyForVariation(b.variationId!!)!!
                    val l3Val = app.calisthenics.domain.planner.cappedTarget(pol.tier(3).target, pol).value
                    val loggedVal = l3Val + if (isHold) 5 else 1
                    logged[b.id] = loggedVal
                    b.id to app.calisthenics.domain.feedback.Feedback(
                        actualReps = if (!isHold) loggedVal else null,
                        actualHoldSeconds = if (isHold) loggedVal else null,
                    )
                } else {
                    b.id to app.calisthenics.domain.feedback.Feedback()
                }
            }
            val outcomes = resolveFeedback(plan, work.associate { it.id to Execution.COMPLETED }, fb)
            evs += deriveEvidence(
                sessionId = "find-sim-w$w",
                day = day,
                plan = plan,
                outcomes = outcomes,
                familyOf = { catalog.variation(it)?.familyId ?: it },
                minQualifyingBlocksOf = { v, tier -> catalog.policyForVariation(v)?.tiers?.firstOrNull { it.index == tier }?.minQualifyingBlocks ?: 2 },
                recordedAtEpochMs = day * 86_400_000L,
                loggedBlockIds = logged.keys,
                effectivePolicyOf = catalog::policyForVariation,
            )
            val after = engine.replay(evs, actions)
            if (w == 0) {
                raisedAboveOne = findingBlocks.mapNotNull { it.variationId }.distinct().count { (after.variations[it]?.tier ?: 1) >= 3 }
            }
            day += 2
        }
        assertTrue(findingSetsSeen > 0, "expected finding sets across simulation")
        assertTrue(raisedAboveOne >= 4, "expected logged finding sets to start exercises at level >= 3, got $raisedAboveOne")
    }
}
