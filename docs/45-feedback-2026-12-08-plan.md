# 45 · Owner feedback 2026-12-08 (on 9.5): plan

Status: decisions answered by the owner (2026-12-08). Executor handoff: `docs/46-feedback-2026-12-08-executor-handoff.md`.
Sources: owner feedback 2026-12-08 with screenshots (23, 27 and 30 Nov), his backup of 7 Dec (replayed),
engine review (Gemini, `work/reviews/2026-12-08-progression.md`, copied from the agent work folder).

## Feedback (R#)

| # | Owner said | Cause found in code / data |
|---|---|---|
| R1 | "Back after 2 weeks, one level easier" fired although he trained every 2-3 days | Break check is per exercise / per rung (`ProgressionEngine.kt` `reentryTier`, `ReentryPractice`). Rotated-in alternates (walking lunge, knee side plank) pass 14 days without being trained. Replay of 7 Dec flags 14 exercises. Also `Planner.kt` sets `needsAcceptance` even when nothing drops. |
| R2 | Side plank "Mastered", no next exercise | Catalog: `copenhagen-side-plank-short` keeps a stale prerequisite (`side-plank-leg-raise` L4, a LIBRARY exercise, never planned). Generator `tools/gen_r8_catalog.py` `_apply_route_prerequisites` keeps legacy groups. Same flaw: `inverted-row-feet-elevated` and `front-lever-tuck` need `inverted-row-wide` L4. The event text blames equipment (wrong). |
| R3 | Archer push-up at the top, no next exercise | Engine DID hand over on 27 Nov. A "today only" swap in the Preview (`PlanEdits.swaps`) never expires (`PreviewDraftStore` expires level overrides and mix only) and counts as an explicit pick, so it blocks hand-over and rotation. His draft holds 3 stuck swaps (push, core2, ext-row). |
| R4 | Pull-ups move too fast | Pull-up levels 1/3/5/8/10 (L3->L4 +60%). Inside-level ramp skips reps (5 -> 7) but sessions are judged at the level's own target, so 7-6-5 counted as good. Chin-up sessions pool into pull-up. 3 good sessions took 4 days. Same on dips (9-9-8 unlocked L5). |
| R5 | After 8-6-4 "4 next time, then 8" makes no sense | Far-off rule sets the lowest set (4) and climbs +1 per clean session; the card text "Next time: 4 reps, then back to 8" reads like a jump. |
| R6 | Archer -> half one-arm too big; maybe an exercise in between | Half one-arm and one-arm elevated got `[8..12]` from a generator bug ("CORE" secondary area -> core targets; 13 routes affected). Incline one-arm push-up is easier than half one-arm but sits after it. |
| R7 | Remove "Mix it up"; rotate so every type comes back every 2nd session | 8 slots are fixed in practice: slots 7-8 always dip + row (`SessionLength.kt`). Pike push-up once (13 Oct), RDL 1, calves 1, back extension 1, hanging leg raise 0. |
| R8 | Pairing should follow a reason (as in the RR) | Pairs format pairs slots in order (1+2, 3+4, ...) by accident (`Planner.kt` `orderedEntries`). |
| R9 | Time estimate uses the timer total; use history | Real 8-exercise sessions ~45 min vs ~65 planned (actual/planned ~0.70 over the last 12 sessions). |
| R10 | Swaps should only stick in a saved routine; with a goal the engine decides | See R3. |

## Owner decisions (D#)

- D1 Break rule: only when there was NO training at all for 14 days. Then the first workout back is one level easier for each exercise (once). No per-exercise break checks anymore.
- D2 "Slow step" flag for hard full-bodyweight exercises: +1 rep at a time, after **2** clean sessions (every set at the target). Levels stay as milestones (a level is reached when its target is reached). No ramp skipping reps; sessions judged against the actual target; no pooling between pull-up and chin-up. Flagged list: pull-up family (pull-up, chin-up, chest-to-bar, sternum, commando, archer, typewriter, uneven, L-sit pull-up, one-arm steps, muscle-ups, weighted pull-up), dips (parallel, straight bar, ring, Russian, Korean, weighted), one-arm push-up steps (archer, incline one-arm, half one-arm, negative, one-arm), HSPU (wall, deficit, free), pistol and shrimp squats, Nordic, archer / one-arm / front-lever rows, dragon flag. Holds keep their steps. Owner may move to 3 sessions later (one constant).
- D3 Missed sets, ALL exercises: next target = average of the sets rounded down (unlogged "met" sets count as the target; per-side exercises use the weaker side). Then stay until 2 clean sessions, then +1 (+5 s for holds). Replaces lowest-set / two-misses rules. A small miss (one set one rep short) still keeps the target once. Card text says what really happens ("Next time: 6 reps, then +1 after 2 good sessions").
- D4 Push-up chain from archer: archer -> incline one-arm push-up (hand on table, lower over time; 3/4/5/6/8 per side) -> half one-arm (2/3/4/5/6) -> one-arm negative -> one-arm. Fix the generator target bug on all 13 routes. Both ship together with the swap fix, so he lands on incline one-arm L1, not half one-arm.
- D5 General strength = 9 exercises: 4 fixed + 5 rotating, each rotating type every 2nd session (A/B):

  | Slot | Session A | Session B |
  |---|---|---|
  | Fixed | Pull-up / chin-up (row if no bar) · Push-up chain · Row · Squat/lunge chain | same |
  | Push 2 | Dip | Pike push-up -> HSPU chain |
  | Hips | Single-leg glute bridge chain | Single-leg RDL -> Nordic |
  | Core 1 | Front plank chain (RKC) | Hanging knee / leg raise (floor leg raise without bar) |
  | Core 2 | Side plank -> Copenhagen | Pallof press (bird dog without band) |
  | Extra | Back extension | Calves |

  Pairs (RR logic: no two exercises on the same muscles back to back; upper with lower or push with pull; core last): pull-up + squat · push 2 + hips · row + push-up · core 1 + core 2 · extra on its own at the end. A/B is decided by the last completed session that had the rotating slot (self-healing if a workout was skipped or swapped). Preview shows one line: "Session B: pike push-up, single-leg RDL, hanging knee raise, Pallof press, calves."
- D6 Level-up window: "3 good sessions within 14 days" becomes "within 28 days" (slow-step: 2 clean sessions within 35 days).
- D7 Remove "Mix it up" (button, domain code); old drafts still decode.
- D8 Preview swaps: with a goal (engine plan), a hand swap is for that day only and expires the next day or when the workout starts. Only "Keep for next time" or a saved routine makes a swap stick. Stuck swaps in existing drafts are cleared on load. His row slot returns to the full inverted row.
- D9 Time estimate from history: keep block durations as the live timer cap; add a pure `estimateDurationSeconds(plan, pace)`: rep work at 3.5 s/rep + 8 s cold start, holds/rest/transitions as planned, calibrated by a rep factor and a rest factor from the last 10 completed workouts (>= 10 min). Backtest on his history: 1.6 min average error on the last 10 (today's estimate is ~19 min off). Used by Train, Preview and the default exercise count. (App review 3.3.)
- D10 App review bugs, all in this release (app review, checked in code where marked ✓):
  restore after a fresh install keeps progress (Restore button on the first screen; no reset stamp on a first install) ✓;
  ALL today-only Preview edits expire next day / on start, draft only saved when non-empty (extends D8) ;
  web update reload not blocked by the empty checkpoint `"{}"` ✓; same-day sessions replay by start time, not UUID ✓;
  backup restore keeps feedback revisions on existing sessions and decodes with `ignoreUnknownKeys` ; "Discard workout" when ending with no completed work;
  duplicate `blockResults` query in `ProgressLoader` ✓; web compile in `scripts/verify.sh`; SwapSheet "Other types" honours "Keep for next time".
- D11 Removals: the duplicate workout settings in Settings go (Settings keeps voice and volume). Full timeline editor, chatbot routines, fixed programs and Timed mode STAY. Reps / Timed only lives in Settings today, so it moves to the Train screen (next to rounds) before the Settings card goes.
  Rep range / Custom rule: not removed (the Recommended Routine preset depends on it); move the selector out of the top of the Preview into a collapsed "Workout settings" row (assistant's choice, owner may revise).

- R11 Catalog chain review (Gemini, `work/reviews/2026-12-08-catalog.md`): more generator target bugs (front-lever rows, pseudo-planche, L-sit pull-up, dragon flag steps, ...),
  equipment walls inside routes (calf step, ab wheel, hanging knee raise), wrong orders (grip starts with one-arm hang, front lever straddle before one-leg),
  flat 1-2-3-3-3 plyo ladders, rep counts on timed cardio drills, side/alternating flag and instruction errors, duplicates. Checked samples in the catalog
  (grip order, german-hang reusing the dead-hang pose). Not all claims hold (wall HSPU negative "belly to the wall" is a real technique). Clip fixes
  (german-hang, jefferson curl) need a Mac render and are out of scope for 9.6.

## Tasks
See the executor handoff: `docs/46-feedback-2026-12-08-executor-handoff.md`.

## Next release (9.7) · owner request 2026-12-08
- R12 Unfinished workouts clutter History (e.g. a few sets to show the app to a friend). 9.6 only offers "Discard workout" when no work set
  is finished. 9.7: ending a workout early (before the last round) always asks "Save this workout?" with Save / Discard; Discard saves
  nothing and leaves levels untouched. Plus: delete a single workout from History (with confirm), and a one-time clean-up offer for old
  workouts under 5 minutes with no finished set (the owner's backup holds 28 such starts).
