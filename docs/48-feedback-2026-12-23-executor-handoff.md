# 48 · Release 9.7 executor handoff (owner feedback 2026-12-23)

You are the executor. Build 9.7 from `docs/47-feedback-2026-12-23-plan.md`; D1-D8 are final. Do not ask the owner anything: if a decision is missing, take the simplest
option and record it under "Choices not in the plan" in `docs/evidence/progress-notes.md`.

## Rules
- Work ONLY in `/workspace/calis-r97`, branch `r9.7`. Never edit, commit in or push from `/Users/nils/Documents/hermes/Apps/calisthenics/code`. Never push anywhere.
- Do not touch `tools/blender/`, `app/src/main/assets/demos`, `app/src/main/assets/thumbs`: another agent works on clips in a different clone.
- Personal data: the backup `/Users/nils/Documents/hermes/Apps/calisthenics/backups/owner-app-backup-2026-12-23.json` is read-only and never enters the repo. `work/` is git-ignored.
- `source /root/toolchain/env.sh` before Gradle. Network is needed (not `--offline`). Run long builds in the background and poll the log.
- Catalog: edit the generators in `tools/`, run `scripts/gen_catalog.sh`, then `python3 tools/gen_review_table.py` and `python3 tools/validate_content.py content/starter`. Never hand-edit catalog.json.
- New strings go through the existing string source; `python3 tools/convert_strings.py --check` must pass.
- New fields in model data classes go LAST with a default. Old backups, drafts and saved routines must still decode.
- Android and web share the UI in `shared/`; every feature must work in both.
- Replay: `./gradlew :domain:jvmJar` then `bash work/run-replay.sh` (prints per-session engine state and next plans). The 9.6 output is `work/replay-before.txt`.

## Per task
Confirm the cause in code, write the failing test first, implement, run `:domain:jvmTest` plus the touched module tests, commit `9.7 Txx: <what>`, and append a
progress-note entry (changed, tests, NOT done, choices). Run `bash scripts/verify.sh > work/verify-Txx.log 2>&1` after every task that touches shared/app/data and check its own exit code.

## Tasks, in order
- **T01 Pairs (R1, D1).** Pair assignment as one pure function used after slot resolution, not inside `GeneralRotation`. Fix the header kind for a lone exercise.
  Tests: profile low-bar + dip-support + chair + box + bench, 9 exercises, 3 sets: exactly 4 pairs and one single, the single last, sets alternate A,B,A,B,A,B inside every pair;
  counts 2-12; after swap, add, remove; RR triplet unchanged; Circuit and Straight unchanged.
- **T02 Core fallback (R2, D2).** Tests: owner replay on that profile never plans bird-dog; a beginner still gets it; with a band Pallof press is unchanged.
- **T03 Pain (R3, R3b, D3).** Engine hold fix, confirmation, History tag + Remove, Preview note action. Tests: clean session above the easier level ends the hold;
  report then remove gives the same snapshot as never reported; removal survives backup and restore.
- **T04 Levels never overlap (R5, D5).** Replace "level kept with a reduced target" for standard AND slow-step exercises. Property test: over random session histories, the five stepper targets
  rise strictly in every reachable state and stars never decrease. Fix the end-screen text and the "Level kept" chip to match. Replay: inverted row is level 2, target 6.
- **T05 Bridge route + dead-end audit (R4, D4).** Check equipment needs of the sliding steps against their instructions. Add a validator rule: every exercise the general-strength planner can
  choose has a successor or an explicit terminal flag. Write the audit table to `docs/evidence/9.7-route-audit.md`, including any non-rising or overlapping ladders you find in ALL routes.
- **T06 Leg reps (R6, D6).** Tests: old sessions keep their stars and move-ons; a mastered split squat stays mastered. Replay: compare every variation before and after, list each change and explain it.
  Check work windows and the time estimate: the timer cap must fit the new reps.
- **T07 Preview gestures (R8, D7).** Replace hold-to-remove in `PreviewScreen.kt` (both call sites) and `ProgramPreview.kt`. Handle auto-scroll while dragging, large text, web mouse and touch, and
  the page scroll not being stolen by the card. Reuse the existing demo player component. Tests: reorder is reflected in the started plan and in a saved routine; minus + Undo; semantics actions.
- **T08 Save / discard / delete / clean-up (R9, D8).** Deleting must remove the session, its plan and its feedback, and levels must be recomputed. A backup made after deletion must not contain it.
  Tests: discard leaves no rows; deleting a workout equals never having done it; the clean-up list never includes a workout of 5 minutes or more.
- **T09 Release candidate.** Version 0.12.7-r9, code 26; STATUS.md section with an owner phone checklist mapping every D# to one step; full `scripts/verify.sh`; replay saved to `work/replay-after.txt`.
  Do NOT build the signed APK, deploy or push: the reviewer does that.

Finish with `work/REPORT.md`: per task commit, tests, what is not done, replay differences, open risks. Never claim a phone test.
