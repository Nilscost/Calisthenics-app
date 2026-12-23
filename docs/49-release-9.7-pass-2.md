# 49 · Release 9.7 pass 2: reviewer findings on T01-T09

Same rules as `docs/48-feedback-2026-12-23-executor-handoff.md` (this clone and branch only, never push, no clip or tools/blender changes, backup read-only and never in the repo).
Bug fixes only. Do NOT build new features. Failing test first, one commit per task ("9.7 P2-xx: ..."), progress-note entry each.

## Tasks
- **P2-01 Easier clean sessions must not take levels or stars away.** In the owner replay `glute-bridge` loses star 5 (achieved [5] -> []) and `pushup-uneven` drops L5 -> L4.
  Cause to confirm: the new "Clean session at level N. Continuing from here" branches in ProgressionEngine.kt (standard and slow-step) fire for every lower prescription.
  Rule: a clean lower session moves the level down only when the current level was never completed cleanly by this person (no star for it, no clean session at it) AND the last
  session at the current level was a miss. Otherwise it changes nothing. Stars earned under 9.6 are never lost.
  Tests: both cases above; the inverted-row case still ends at level 2, target 6; random-history property: a session without a miss or pain never lowers the level.
- **P2-02 Substitutes.** Body Saw without sliders becomes `pilates-open-leg-rocker` L1@3: a rolling mobility drill, not an anti-extension strength step.
  Order of fallback for every slot: (1) next usable step or same-rung alternate of the route, (2) the mastered exercise the person was on, with its level 5 target rising,
  (3) a same-pattern strength exercise (for core: hollow hold family), (4) anything else with the existing MISSING_MOVEMENT note. Never a mobility, stretch or Pilates-flow item in a strength slot
  while 1-3 has a usable option.
- **P2-03 No duplicate exercise.** Profile `geneva` plans `arch-rocks` in both hinge and extra. A generated workout never holds the same variation twice; only a hand-added one may repeat.
  Hinge without a band after single-leg deadlift: sliding leg curls if usable, else stay on the mastered hinge step with a rising target.
- **P2-04 Core stuck at home.** Profile `home-2` plans `hanging-knee-raise-twisting` in every workout and it stays at L5@12 for 24 workouts. Find out why the A/B core alternation is lost there,
  why the move-on to the next hanging step does not happen, and why the level 5 target does not rise. Fix the causes.
- **P2-05 Reorder in Pairs.** After dragging, partners must follow the new visible order (plan 47 D7), also when slots carry explicit groups. `assignPairs` keeps explicit groups first,
  so verify this end to end from PlanEdits.order to the timeline. Same check for the saved routine.
- **P2-06 Discard test.** Repository-level test that `SessionRunner.discard()` leaves no session, plan or feedback rows.
- **P2-07 Simulation test.** Permanent domain test: 36 clean workouts on synthetic snapshots (no owner data) for four equipment profiles (full, no bar, no band, floor only). Assert: no duplicate
  variation, no pattern mismatch while a same-pattern option is usable, A/B options alternate, no exercise stays at the same target for more than 8 of its own sessions unless it is a declared terminal at its cap.
- **P2-08 Finish.** Run domain, data and app tests, `scripts/verify.sh`, content validation and string check. Rerun `work/run-replay.sh` into `work/replay-pass2.txt` and explain every
  difference from `work/replay-before.txt`. Write `work/REPORT2.md`: commits, real test counts, not done, risks. State failures plainly.
