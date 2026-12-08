# 46 · Release 9.6 executor handoff (owner feedback 2026-12-08)

You are the executor. You build Release 9.6 from `docs/45-feedback-2026-12-08-plan.md` (decisions D1-D11 are final; do not reopen them).
Work in small verified slices. Do not ask the owner anything; if a decision is missing, choose the simplest option, write it under
"Choices not in the plan" in the progress note, and go on.

## Read first
1. `../README.md` (project folder rules; private folders never go into this repo), `AGENTS.md`, top of `STATUS.md`.
2. `docs/45-feedback-2026-12-08-plan.md` (what and why).
3. The three review reports (git-ignored, local only):
   - `work/reviews/2026-12-08-progression.md` (engine: causes with file:line, proposed rules, tests),
   - `work/reviews/2026-12-08-catalog.md` (every progression chain),
   - `work/reviews/2026-12-08-app-review.md` (app bugs, time estimate).
   They are leads, not verdicts: confirm each point in code before changing it. Where a report contradicts D1-D11, the plan wins.
4. Owner backup for replay checks: `/Users/nils/Documents/hermes/Apps/calisthenics/backups/owner-app-backup-2026-12-07.json`
   (personal data: never copy it into the repo, never quote personal data in docs; ids, exercise names and numbers are fine).

## Environment
- Work tree: `/workspace/calis-r96` (a clone of the Mac repo, whose working branch is `codex/kmp-port`, NOT `main`). Branch `r9.6` (from `codex/kmp-port`) is checked out there; commit each task on it.
  Never commit in, push from, or edit the Mac repo `/Users/nils/Documents/hermes/Apps/calisthenics/code`; the reviewer merges your branch.
- `source /root/toolchain/env.sh` before any Gradle call. `local.properties` in the clone = `sdk.dir=/root/toolchain/android-sdk` (never commit it).
- Gradle needs the network (not `--offline`). Foreground commands time out at 600 s: run long builds in the background and poll the log.
- Fast loop per task: `./gradlew :domain:jvmTest --console=plain` (+ `:data:testDebugUnitTest`, `:app:testDebugUnitTest` when touched).
  Full check before each commit that touches app/shared/data: `bash scripts/verify.sh > work/verify-Txx.log 2>&1`; check its exit code itself.
- Catalog: edit the generators (`tools/gen_starter_catalog.py`, `tools/gen_r8_catalog.py`, `tools/progression_routes.py`), run `scripts/gen_catalog.sh`
  (regenerates and checks both copies), then `python3 tools/gen_review_table.py` and `python3 tools/validate_content.py content/starter`.
  Never hand-edit `content/starter/catalog.json` or the asset copy.
- Replay check: write a small JVM test or script (under `work/`, not committed if it reads the backup) that loads the backup payload and replays it
  through the engine and planner, and print the owner's next plan. Use it after T01, T03, T06 and at the end.

## Per-task loop
1. Re-read the task and the matching review section; confirm the cause in code.
2. Write the failing test first (domain tests in `domain/src/commonTest`; the reports list test cases).
3. Implement; keep changes inside the task's files where possible.
4. Run the fast loop; run `scripts/verify.sh` when app/shared/data changed.
5. Commit on `r9.6` with message `9.6 Txx: <what>`; append a `### 9.6 Txx` entry to `docs/evidence/progress-notes.md`
   (what changed, tests, NOT done, choices not in the plan).

## Tasks (in this order)

**T01 · Stale catalog prerequisites (R2).** Fix `_apply_route_prerequisites` in `tools/gen_r8_catalog.py` so a main-path step never keeps a legacy
prerequisite on a LIBRARY/SUPPORT exercise or on an alternate without its main anchor (copenhagen-side-plank-short, inverted-row-feet-elevated,
front-lever-tuck; check all). Add the same rule to `tools/validate_content.py` and `CatalogValidator.kt`. Fix the event text in `ProgressionEngine`
that blames equipment when a prerequisite is missing. Tests: side plank L5 x3 hands over to Copenhagen short; inverted row hands over without wide-row history.

**T02 · Today-only Preview edits expire (R3, R10, D8, D10).** All `PlanEdits`/`PreviewDraft` fields that are "today only" (swaps, removed, added,
stretch picks, cool-down/warm-up/conditioning edits, rule, rest, program edits) expire on a new day and are cleared when a workout starts.
"Keep for next time" and saved routines are the only way to persist (saved routines untouched). Legacy drafts without a day stamp count as expired.
Save a draft only when it has edits. SwapSheet "Other types" honours "Keep for next time". Tests in data + domain (legacy draft JSON decodes; expiry; start clears).

**T03 · Push-up chain + generator target classes (R6, D4).** Order: archer -> pushup-one-arm-elevated [3,4,5,6,8]/side -> pushup-half-one-arm [2,3,4,5,6]
-> one-arm negative -> one-arm. Fix the policy classifier in `tools/gen_r8_catalog.py` (core [8..12] only for pure-core exercises; add hard-strength
[1,2,3,4,5] and unilateral-hard [2,3,4,5,6] classes) and apply it to the 13 routes in the progression report section 5 and the extra ones in catalog
review fix #3. Add a validator check: a successor's level 1 must not exceed the predecessor's level 5 on rep chains. Ship T02 and T03 in the same
release (the owner's push slot must land on incline one-arm L1, not half one-arm). Replay: owner's next plan shows pushup-one-arm-elevated L1.

**T04 · Catalog content fixes (catalog review).** Work through `work/reviews/2026-12-08-catalog.md` Part 6 top-15 and the per-route tables, in this
priority: default-pool routes first (row, calf incl. bent-knee calf targets and the step/no-step prerequisite wall, anti-extension, hanging-legraise
starts at hanging-knee-raise, floor-legraise and side-plank alternates cleanup, rdl-hinge continues into nordic, extension, dip: bench dips to LIBRARY),
then side/alternating flags and instruction typos, then order/hold fixes (grip, front-lever, planche, L-sit), then flat [1,2,3,3,3] plyo ladders and
timed conditioning drills. Skip anything that needs a new clip render (german-hang, jefferson-curl, pushup-one-arm-negative poses): list them under NOT done.
Check each claim in the catalog first (e.g. "belly to the wall" on the wall HSPU negative is a real chest-to-wall technique; don't "fix" it).
Regenerate the catalog and the review table; keep StarterCatalogTest counts honest (update hard-coded counts only with a reason).

**T05 · Global break rule (R1, D1).** Replace the per-exercise/per-rung re-entry (`REENTRY_DAYS`, `reentryTier`, `ReentryPractice`, rung maps) with:
no completed workout of any kind for >= 14 days -> the first workout back plans every exercise one level easier, once (Option A of the progression
report). Fix `needsAcceptance` being set when nothing drops. Keep old replays deterministic (sessions marked `reentryFromTier` still replay as before).
Tests: rotated exercise 18 days unused while training -> no drop; 14-day total break -> one level easier on the first workout only.

**T06 · Progression rules (R4, R5, D2, D3, D6).**
- Slow step: catalog flag on the policy (`pace = SLOW_STEP`) for the D2 list. Working target per exercise; +1 rep after 2 clean sessions (every set
  at the target) within 35 days; no inside-level ramp for these; sessions judged against the prescribed target; no pooling between pull-up and chin-up.
  Levels are milestones (level k reached when the working target reaches level k's target); mastery = 2 clean sessions at level 5's target.
  Strong logged sets (demonstrated reps) still let someone start higher. Sessions per +1 is one constant (owner may move it to 3).
- All other exercises: an inside-level ramp step must be met (judge against the prescribed target, not the level floor) to count.
- Missed sets, all exercises: small miss (one set short by one rep / 5 s) keeps the target once; second miss in a row -1 (not below the previous
  level). Otherwise next target = floor(mean of the sets), unlogged "met" sets count as the target, per-side exercises use the weaker side's mean,
  clamped to [1, target-1] (holds rounded down to 5 s). Then 2 clean sessions before +1. Replaces the lowest-set "far off" rule.
- Level-up window: 3 good sessions within 28 days (was 14; drop the 4-in-30 variant).
- End-screen card text says what will happen: "Next time: 6 reps · 2 good sessions, then 7" (never "then back to 8"). Update strings in
  both Android and shared resources (`tools/convert_strings.py --check`).
- Replay ordering: same-day sessions sorted by start time before session id (D10).
Tests from progression report sections 3 and 4 (8-6-4 with first set unlogged -> 6; 7-6-5 at a ramped 7 does not level up; chin-up does not count for
pull-up; 2 clean at 6 -> 7). Replay the owner's backup and write the before/after levels of every exercise into the progress note.

**T07 · General-strength rotation, 9 exercises (R7, R8, D5, D7).** Replace the fixed 6+2 skeleton for goal "general" (no saved routine) with
4 fixed slots (pull-up/chin-up when a pull-up bar is available, else a row variant; push-up chain; row; squat/lunge chain) + 5 rotating A/B slots
(push 2: dip | pike->HSPU; hips: single-leg glute bridge chain | single-leg RDL->Nordic; core 1: front plank chain | hanging knee/leg raise, floor leg
raise without a bar; core 2: side plank->Copenhagen | Pallof, bird dog without a band; extra: back extension | calves). A/B per slot = the type not
done in the last completed workout that had that slot (self-healing). Default exercise count for general = 9. Fewer exercises: drop extra, then core 2,
then push 2 (document it). Pairs order: pull-up+squat, push 2+hips, row+push-up, core 1+core 2, extra alone at the end (explicit slot groups, not
slot order). Same-rung alternate rotation only on fixed slots. Preview top line: "Session A/B: <rotating exercises>". Remove Mix it up (domain,
button, strings, tests) keeping old drafts decodable. Tests: 12 simulated workouts -> every rotating type every 2nd workout; equipment fallbacks
(travel profile); determinism (two Preview builds give the same plan); swapping a type out today keeps it next in line.

**T08 · Time estimate from history (R9, D9).** Pure `estimateDurationSeconds(plan, pace)` in domain: rep work 3.5 s/rep + 8 s (alternating counts both
sides), holds/rest/transitions as planned; personal factors from the last 10 completed workouts >= 10 min (shrunk toward 1.0; clamps as in the app
review 3.3). Block durations stay the live timer cap (don't shorten them). Use it on Train, Preview and in the default exercise count. Test with a
synthetic history; print the estimate for the owner's last 10 workouts in the progress note (expect ~1-2 min error).

**T09 · App bugs (D10).** (a) First run: "Restore from backup" on the welcome page; no level-reset stamp on a first install; restore into an empty
history adopts the backup's reset time and level edits. (b) `pwa-register.js`: an empty checkpoint `{}` is not a running workout (or delete the key
when empty); add a check to the web PWA test. (c) Backup: `ignoreUnknownKeys = true` for payload and IndexedDB decoding; restore keeps new feedback
revisions on sessions that already exist. (d) "Discard workout" when ending with no completed work block (nothing saved). (e) Remove the duplicate
`blockResults` query in `ProgressLoader`. (f) `scripts/verify.sh` compiles the web app too.

**T10 · Settings cleanup (D11).** Remove the duplicate "Workout defaults" card from Settings (keep voice and volume). Move the Reps/Timed switch to the
Train screen next to rounds. Move the Rep range/Custom rule selector from the top of the Preview into a collapsed "Workout settings" row. Full timeline,
chatbot routines, fixed programs and Timed mode stay.

**T11 · Release candidate (do not publish).** Bump `versionCode = 25`, `versionName = "0.12.6-r9"`. Run `scripts/verify.sh` in full (exit 0).
Build the APK with `-Pcalisthenics.debugKeystore=/Users/nils/Documents/hermes/Apps/calisthenics/keys/calisthenics-debug.jks` and copy it to
`/Users/nils/Documents/hermes/Apps/calisthenics/builds/Calisthenics-9.6.apk`; build the production web bundle (do not deploy, do not push).
Write the 9.6 section at the top of `STATUS.md` (newest first, same style as 9.5) with an owner phone checklist that maps every D# to a step,
including the setup that makes each conditional screen appear. Final replay of the owner's backup: list the next two plans (session A and B) in the
progress note. Stop there; the reviewer merges, publishes Android + web and tells the owner.

## Definition of done
All tasks committed on `r9.6`; `scripts/verify.sh` exit 0 on the last commit; validator passes; replay shows: side plank -> Copenhagen short,
push -> incline one-arm L1, row -> inverted row, pull-up target from the average rule, no "back after a break" anywhere, sessions A/B with 9 exercises.

## Don't touch
Clip renders and Blender files (`tools/blender/**`, `app/src/main/assets/demos/**`), signing keys, `release-keystore.properties`, GitHub Actions
secrets, the Mac repo, `git push`, the live web site.
