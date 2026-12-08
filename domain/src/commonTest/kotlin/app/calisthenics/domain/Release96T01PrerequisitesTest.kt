package app.calisthenics.domain

import app.calisthenics.domain.content.parseCatalog
import app.calisthenics.domain.content.validateCatalog
import app.calisthenics.domain.feedback.SessionEvidence
import app.calisthenics.domain.model.*
import app.calisthenics.domain.planner.*
import app.calisthenics.domain.progression.ProgressionEngine
import app.calisthenics.domain.progression.UserAction
import app.calisthenics.domain.routine.SessionDraft
import app.calisthenics.domain.routine.StarterRoutine
import kotlin.test.Test

class Release96T01PrerequisitesTest {
    private val catalog: Catalog by lazy { parseCatalog(fixtureText("content/starter/catalog.json")) }
    private val engine: ProgressionEngine by lazy { ProgressionEngine(catalog) }

    private fun ev(day: Int, vid: String, tier: Int = 5, blocks: Int = 3) =
        SessionEvidence(
            sessionId = "s-$day-$vid",
            variationId = vid,
            familyId = catalog.variation(vid)!!.familyId,
            day = day,
            prescribedTier = tier,
            completedWorkBlocks = blocks,
            skippedOrPartial = false,
            anyBelow = false,
            discomfort = false,
            discomfortReportedDay = null,
            easierOverride = false,
            assumedBlocks = 0,
            confirmedBlocks = blocks,
            minQualifyingBlocks = 2,
        )

    @Test fun sidePlankL5x3HandsOverToCopenhagenSidePlankShort() {
        val acts = listOf(UserAction.SelfAssessment(0, "side-plank", 5))
        val snap = engine.replay(
            listOf(
                ev(1, "side-plank", 5),
                ev(4, "side-plank", 5),
                ev(7, "side-plank", 5),
            ),
            acts,
        )
        assertTrue(5 in snap.variations.getValue("side-plank").achievedTiers)
        assertEquals("copenhagen-side-plank-short", snap.activeInFamily["side-plank"])

        val profile = EquipmentProfile(
            id = "home",
            name = "Home",
            items = listOf(EquipmentItem("chair", suitability = setOf("stable"))),
            capabilities = emptySet(),
        )
        val res = generate(
            PlanInput(
                planId = "p-side-plank",
                createdAtEpochMs = 0L,
                nowDay = 10,
                catalog = catalog,
                routine = StarterRoutine.routine,
                draft = SessionDraft(
                    durationSeconds = 90 * 60,
                    stretchOn = false,
                    stretchAreas = setOf(StretchArea.FULL_BODY),
                    warmupOn = false,
                    cooldownOn = false,
                    focus = setOf(StrengthFocus.FULL_BODY),
                    profileId = profile.id,
                ),
                profile = profile,
                excludedVariationIds = emptySet(),
                progress = snap,
            ),
        )
        val plan = (res as PlanResult.Ready).plan
        val core2 = plan.blocks.firstOrNull { it.slotId == "core2" && it.type == BlockType.WORK }
        assertNotNull(core2)
        assertEquals("copenhagen-side-plank-short", core2!!.variationId)
        assertEquals(1, core2.prescriptionTier)
    }

    @Test fun invertedRowL5x3HandsOverToFeetElevatedWithoutWideRowHistory() {
        val acts = listOf(UserAction.SelfAssessment(0, "inverted-row", 5))
        val snap = engine.replay(
            listOf(
                ev(1, "inverted-row", 5),
                ev(4, "inverted-row", 5),
                ev(7, "inverted-row", 5),
            ),
            acts,
        )
        assertTrue(5 in snap.variations.getValue("inverted-row").achievedTiers)
        assertEquals("inverted-row-feet-elevated", snap.activeInFamily["row"])
    }

    @Test fun frontLeverTuckPrerequisiteCanBeSatisfiedViaMainPathInvertedRow() {
        val groups = catalog.policyForVariation("front-lever-tuck")!!.prerequisiteRule.allOf
        val rowGroup = groups.firstOrNull { g -> g.any { it.variationTierMet?.variationId == "inverted-row" } }
        assertNotNull(rowGroup)
    }

    @Test fun catalogValidatorRejectsMainPathStepRequiringLibraryOrSoleAlternate() {
        val base = catalog
        val badPolicy = base.policyForVariation("copenhagen-side-plank-short")!!.copy(
            prerequisiteRule = PrerequisiteRule(
                allOf = listOf(
                    listOf(Predicate(variationTierMet = VariationTier("side-plank-leg-raise", 4))),
                    listOf(Predicate(variationTierMet = VariationTier("side-plank", 3))),
                ),
            ),
        )
        val broken = base.copy(policies = base.policies.map { if (it.id == badPolicy.id) badPolicy else it })
        val report = validateCatalog(broken)
        assertFalse(report.ok)
        assertTrue(report.errors.any { "copenhagen-side-plank-short" in it && "side-plank-leg-raise" in it })

        val badAltPolicy = base.policyForVariation("inverted-row-feet-elevated")!!.copy(
            prerequisiteRule = PrerequisiteRule(
                allOf = listOf(
                    listOf(Predicate(variationTierMet = VariationTier("inverted-row-wide", 4))),
                    listOf(Predicate(variationTierMet = VariationTier("inverted-row", 3))),
                ),
            ),
        )
        val brokenAlt = base.copy(policies = base.policies.map { if (it.id == badAltPolicy.id) badAltPolicy else it })
        val reportAlt = validateCatalog(brokenAlt)
        assertFalse(reportAlt.ok)
        assertTrue(reportAlt.errors.any { "inverted-row-feet-elevated" in it && "inverted-row-wide" in it })
    }

    @Test fun missingPrerequisiteEventExplainsPrerequisiteInsteadOfBlamingEquipment() {
        // hspu-wall-deficit -> hspu-free-head requires handstand-free:L5; without it, handover is blocked by prereq
        val acts = listOf(UserAction.SelfAssessment(0, "hspu-wall-deficit", 5))
        val snap = engine.replay(
            listOf(
                ev(1, "hspu-wall-deficit", 5),
                ev(4, "hspu-wall-deficit", 5),
                ev(7, "hspu-wall-deficit", 5),
            ),
            acts,
        )
        val msg = snap.events.last { it.variationId == "hspu-wall-deficit" }.message
        assertFalse("expected message not to blame equipment: $msg", msg.contains("equipment", ignoreCase = true))
        assertTrue("expected message to mention prerequisite: $msg", msg.contains("prerequisite", ignoreCase = true))
    }
}
