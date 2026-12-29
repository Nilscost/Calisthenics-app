# Actual project status

## Release 9.8 · 0.12.8-r9 (code 27) · 2026-12-26

Fixes for the owner's 2026-12-26 phone feedback ([plan](docs/53-feedback-2026-12-26-release-9.8.md)).

- **Preview cards with visible 4:3 picture & inline clip (T1):** `ExerciseRow`, cool-down stretch cards, and `ProgramPreview` cards now show the six-dot grip, slot tag, full exercise name (up to 2 lines, not cut to one word at 360 dp), swap, and remove in row 1; a 152 x 114 dp 4:3 picture on white with a play mark, muscle map, and level stepper in row 2 (stepper moves below at full width when `fontScale > 1.2`). Tapping the picture expands it to full card width at 4:3 looping muted inline; tapping again or playing another card closes it. Removed hold-to-preview, drag-from-anywhere, `PreviewVideoOverlay`, and `holdToPreviewOrDragModifier`; reordering works only from the six dots (with a hit-area guard so touches outside the grip box never hijack drags). TalkBack actions stay. Web clips use CSS `clip-path: inset(...)` so they track and clip cleanly while scrolling.
- **No "Finding your level" chip (T2):** Removed the `preview_finding_chip` badge from Preview cards. Level-finding behavior, the in-session finding hint, end-screen result line, and the `- / +` stepper stay unchanged.
- **Preview below the exercises (T3):** Moved `Equipment needed` and the general session summary (`Session A: ...`) into the always-shown collapsed `Notes (n)` row at the top (Equipment first). Removed the lone dashed `+` (`add_start`) under "All sets" when the list is non-empty; `+` beside each break and `add_empty` when empty stay.
- **Workout screen: one clear phase (T4):** Removed the header title in rest, stretch, and prepare (kept during work) and removed the small header `Next` line during rest and prepare. The phase word above the timer is now bold condensed accent blue (`30 sp`; smaller when a stretch name is long): `WORK` / `HOLD` / `PREPARE` / `REST` / `STRETCH · <name>`, with the timer staying `60 sp` (fits on `360 dp` at `fontScale 1.3`). During rest and prepare a 65 % white veil covers the clip with bold dark `Next: <exercise>` (including `— Left side` / `— Right side` when known) on top; on web the `<video>` fades via `opacity` over a white backing wrapper while Compose draws crisp unfaded text above it.
- **Body Saw unlocked & route dead-end rule (T5):** Added a no-equipment alternative to `body-saw` (socks or a small towel on a smooth floor) with instructions, regenerated via `bash scripts/gen_catalog.sh`. Updated `Planner.kt` so a mastered step handing over to an unusable step never repeats while a usable, not-yet-mastered strength exercise of the same pattern at or above the mastered rank exists (never mobility/stretch/Pilates/prehab, never already in the workout). Added `lsit` to Core 1 Option A tracking in `GeneralRotation.kt` (caught by the 36-workout simulation).
- **Front core without a wheel (T10):** `anti-extension` now runs body saw, kneeling plank walkout, kneeling rollout (wheel, rings or a towel), long plank walkout, then the ramp and standing rollouts, which still need a wheel or rings. New exercises: `plank-walkout-knees`, `plank-walkout` (535 in total).
- **Floor leg raises without a pull-up bar (T10):** the leg-raise slot uses `floor-legraise` whenever there is no bar, dip bars or not. A strong plank (level 4) or any hanging knee raises start it at straight leg raises.
- **Clips:** all 535 exercise videos use a realistic but neutral, featureless body (MakeHuman, CC0) at 960x720, including the two new walkouts. After a visual review of three stills per clip, 87 were rendered again: arm skin no longer pinches at the shoulder, hands hold bands, towel and kettlebell, arms stay outside the body, and feet and knees are supported.
- **Known small clip flaws, for the next version:** fingers overlap in the diamond push-up, one hand hovers in turn and lunge, the helping hand turns as it passes the face in the assisted one-arm pull-up, and dip bars are drawn without a stand.
- **T10 targets** for the two walkouts are drafts.

> [!NOTE]
> Release candidate. Checked in the sandbox: app, data and domain tests with the real videos (three `QuestionnaireResetTest` cases cannot run there and rely on GitHub CI) and the 46-step Chromium walkthrough with stand-in videos. Not checked: a real phone, the rest veil and the end-screen equipment message on screen.

Owner phone checklist for 9.8:
- [ ] **T1 (Preview card picture & inline clip):** Open Preview at phone width — confirm `"Romanian Deadlift (bodyweight)"` fits on up to 2 lines without cutting to one word, the picture is clearly visible (4:3 on white, ~152 x 114 dp) with a small play mark, tapping it plays the clip inline at full card width, tapping again or another card closes it, and only dragging the six dots reorders (holding or dragging picture/name/stepper scrolls or does nothing). Repeat on cool-down stretch cards and a fixed program preview. Result:
- [ ] **T2 (No "Finding your level" chip):** On a workout with a new exercise (e.g., `Body Saw` or `Single-Leg Hip Thrust`), confirm there is no `"Finding your level"` chip on the Preview card while the `- / +` stepper, the finding-set hint during the last set, and the end-screen summary line still appear. Result:
- [ ] **T3 (Notes row & lone `+` removed):** Confirm `Equipment needed` and `Session A: ...` are inside the collapsed `Notes (n)` row at the top (Equipment listed first when opened), and there is no lone dashed `+` under `"All sets"` (while `+` beside each break still works). Result:
- [ ] **T4 (One clear phase & veil):** Start a workout — confirm `PREPARE` / `WORK` / `HOLD` / `REST` / `STRETCH · <name>` is large bold blue above the `60 sp` timer; confirm `"Rest"` appears only once (no header title in rest/stretch/prepare); confirm rest and prepare show a ~65 % white veil over the clip with crisp bold dark `"Next: <exercise>"` (and side for per-side moves) on top and no small header `Next` line; confirm the veil vanishes immediately on `WORK`. Check at large text (`1.3`) that buttons stay on screen. Result:
- [ ] **T5 (`Body Saw` without sliders):** With the Geneva profile (no sliders), confirm Session A moves from mastered `Long-Lever (RKC) Plank` (`L5`, `3 x 45 s`) to `Body Saw` (`L1`, finding set) with no sliders warning and the socks/towel instruction visible. Result:
- [ ] **Web:** Open the web app, play an inline clip in Preview, scroll up/down and confirm it stays locked to its card and never covers the top bar or Start workout bar; confirm the rest/prepare veil fades the video onto white with crisp, unfaded `"Next: <exercise>"` text. Result:

## Release 9.7 · 0.12.7-r9 (code 26) · 2026-12-25

Fixes for the owner's 9.6 feedback ([plan](docs/47-feedback-2026-12-23-plan.md), [handoff](docs/48-feedback-2026-12-23-executor-handoff.md)).

- **Complete Pairs & `EXERCISE` header (D1):** Pure `assignPairs` runs after slot resolution in Pairs format (keeping complete explicit pairs/triplets intact, pairing leftovers avoiding shared primary muscles when another partner exists, at most one lone exercise placed last). Lone exercises use the `EXERCISE` header instead of `PAIR`. Applies to generated, swapped, added, removed, and reordered workouts; RR triplets, Circuit, and Straight are unchanged.
- **Core fallback & substitute floor (D2):** Without a band, `core2` option B alternates `Plank Shoulder Taps` and `Plank with Arm-Leg Reach` whenever plank level >= 4 or any later step on `anti-extension` / `side-plank` has progress (bird dog stays for beginners; Pallof press with a band is unchanged). Substitutes prefer same-intent exercises and skip exercises easier than the level already shown when a harder usable one exists.
- **Pain hold, confirmation & remove (D3):** A clean session at or above the easier accepted level ends the pain hold. End-screen Pain asks once before reporting (`Report` / `Cancel`). History list rows and workout detail show a visible `Pain reported` tag with `Remove`, and Preview pain notes show `Not right? Remove`. Removal appends a revision and survives backup/restore.
- **Extended hip-bridge route & route audit (D4):** `hip-bridge` continues `glute-bridge → bridge-single-leg → hip-thrust-single-leg → slide-negative → slide-hamstring → slide-negative-single → slide-single-leg`. Added `terminal` flag validator for general-strength routes, `Top of this path: reps keep rising.` end-screen text, and full audit in [9.7-route-audit.md](docs/evidence/9.7-route-audit.md).
- **Levels never overlap (D5):** A big miss lowers the level to the highest tier whose own target is at or below the new target while keeping all earned stars (`Level N · stars kept`). Stepper targets strictly rise in every reachable state. A hand-picked lower level done clean counts from there.
- **Leg rep ladders (D6):** Updated rep ladders and work windows across per-side leg work (`10/12/15/18/20`; walking lunge `20/24/30/36/40` total), air squat/glute bridge/bodyweight RDL (`15/20/25/30/35`), assisted squat (`12/15/20/25/30`), and box/half squat (`10/12/15/18/20`). Strength-limited moves and calves are unchanged; past sessions keep their earned stars and move-ons.
- **Preview gestures (D7):** Holding a card opens its exercise video large at the top while pressed; dragging after long-press closes the video and reorders the card. A small grip handle drags immediately (mouse and touch). A small minus button removes immediately with an Undo banner. TalkBack/semantics provide `Move up`, `Move down`, `Remove`, and `Show video`. Reordering applies to the started workout (with Pairs following the new order) and persists in saved routines.
- **Save / discard / delete / short-workout clean-up (D8):** Ending a workout early always asks `"Save this workout?"` with `Save`, `Discard`, and `Keep training`. Discard saves nothing and changes no level. Workout detail adds `Delete workout` (with confirmation) removing the session, blocks, feedback, and unreferenced plan snapshot; History shows a one-time `"Clean up short workouts"` offer for workouts strictly under 5 minutes with checkboxes (nothing deleted without tapping confirm).
- **Clips (D9):** All 533 exercise videos re-rendered in Blender at 960x720 with a smooth torso. Every movement was reviewed against its instructions and most were corrected. Library-wide checks cover floor and reach limits, hand and elbow direction in handstands, knee and elbow snaps, over-fast arm swings, and mats level with the floor (these flickered). Finished renders were checked as four still moments per clip; every file decodes fully at the right size and frame count. Not checked: playback on a real phone.
- **Pass 5 drag fix (plan 52):**
  - **Viewport-relative drag, continuous auto-scroll, neighbour strides & stable keys (P5-01):** Fixed `DragReorderController` in `PreviewGestures.kt` to compute finger position relative to the visible scroll viewport using `LayoutCoordinates` (instead of card-local `change.position.y`, which caused unintended upward scrolling on almost every drag). Viewport height is measured from the scroll viewport `Box` in both `PreviewScreen.kt` and `ProgramPreview.kt`. Added a single continuous edge auto-scroll coroutine (gated by drag direction so dragging down from the top or up from the bottom never fights the finger) that keeps going while the finger rests at the edge and keeps the card pinned under the finger via content-space offset math. Swap checks now use the real height and stride of the neighbour (including break rows and spacing) and survive synchronous multi-step swaps. Added `key(...)` around draggable cards in `PreviewScreen.kt` (round 1, cooldown, timeline) and unique token keys in `ProgramPreview.kt` (safe even on duplicate program items like `army-prt`) so running gestures survive multiple swaps.
  - **Real-touch drag tests (P5-02):** Added `PreviewDragTouchTest` (11 Robolectric Compose tests using real `performTouchInput`: hold overlay open/stay/close, drag down/up past two cards matching started plan, immediate grip drag, quick swipe page scroll, middle-screen no-scroll, continuous bottom/top edge auto-scroll, Pairs order after drag, and `ProgramPreview` hold + multi-swap drag/grip). Renamed `PreviewScreenTest.longPressRemovesAnExerciseAfterConfirmationAndUndoRestoresIt` to `holdShowsVideoAndMinusRemovesExerciseWithUndo` (and updated `config/app-test-baseline.txt`).
- **Pass 4 improvements (plan 51):**
  - **Next exercise clip during rest (P4-01):** `PASSIVE_RECOVERY` shows the next `WORK` exercise's clip (keeping the `Rest` title, `Next:` label, and finished-set hold logger); stretches keep their own clip; stretch-then-rest switches from stretch to next exercise; last rest stays empty; held demonstrations stay hidden.
  - **Find the level in the first session (P4-02):** For first-ever `APP_LEVELS` strength exercises (excluding fixed programs, personal targets, hand-picked overrides, pain holds, safety-capped/explosive/negative moves), the last set is a finding set with a wider work window (holds up to 60 s). Logger starts at the starting target without auto-carrying; plain Done makes no change. Logging computes level = highest tier `<= logged - (5 s for holds else 1 rep)` clamped to `1..4`, never below the app's starting level, using `starsFloor` with no invented sessions. Preview shows `"Finding your level"`; end screen shows `"You did X. We start you at level Y: Z reps/s next time."`
  - **Exercises first in the preview (P4-03):** Preview opens with title, one-line summary (time, exercises, rounds/sets, format), always-visible pain note with `"Not right? Remove"`, collapsed `"Settings"` and `"Notes (n)"` rows (open in place, state preserved across setting changes), then the exercise list immediately (at least 3 cards visible on `360 x 780 dp`).
  - **Room for sharper clips (P4-04):** Raised `ClipAssetsTest` cap from `120 KB` to `400 KB`; switched Android and web `DemoPlayer` containers from `16:10` to `4:3` (matching both `480x360` and `960x720` without stretching). Web service worker keeps clips lazy-loaded on first use in `cal-media-<MEDIA_ID>` (first load does not fetch clips).

> [!NOTE]
> Release-candidate code only (no signed APK build, deploy, or push performed by executor). Reviewer builds, signs, deploys both Android and web, and runs final checks.

Owner phone checklist for 9.7:
- [ ] **P4-01 (Next exercise clip during rest):** With stretch off, rest after a set — confirm the clip shows the next exercise while the title still says `Rest`, `Next:` names it, and a finished hold's logger still names that finished set. With stretch on, confirm the stretch clip stays. Result:
- [ ] **P4-02 (Finding set on first session):** On a brand-new exercise (e.g., `Single-Leg Hip Thrust` or `Arch Hold Y`), confirm Preview shows `"Finding your level"`, the last set shows the finding instruction and starts at the starting target, untouched Done keeps the starting level, and logging a higher number shows `"You did X. We start you at level Y: Z reps/s next time."` on the end screen. Result:
- [ ] **P4-03 (Exercises first in Preview):** Open Preview on a 9-exercise workout with notes — confirm the order is title, one-line summary, collapsed `Settings` and `Notes (n)` rows, and at least 3 exercise cards visible above `Start`; confirm a pain note stays visible with `Not right? Remove`, and expanding/collapsing `Settings` survives changing format/sets. Result:
- [ ] **P4-04 (Sharper 960x720 clips):** Once 960x720 clips are installed, verify crisp 4:3 playback without stretching or black flash when switching exercises on Android and web (and offline replay from cache). Result:
- [ ] **D1 (Pairs & `EXERCISE` header):** Open Preview with your no-pull-up-bar profile (`9` exercises, `3` sets, `Pairs`) — confirm `4` pairs plus `1` lone exercise placed last headed `EXERCISE` (never `PAIR`), and alternating `A, B, A, B, A, B` sets inside every pair. Result:
- [ ] **D2 (Core 2 fallback without a band):** On Session B without a band, confirm Core 2 plans `Plank Shoulder Taps` (or `Plank with Arm-Leg Reach`), never `Bird Dog`. Result:
- [ ] **D3 (Pain confirmation, remove & hold end):** Tap `Pain` on an end screen — confirm the confirmation dialog appears before reporting; verify `Pain reported` + `Remove` appears in History and workout detail, and `Not right? Remove` on the Preview pain note. Remove it and confirm the note disappears; verify a clean session at or above the easier level ends the hold. Result:
- [ ] **D4 (Extended bridge route & terminal copy):** Open Progress / Preview for `Single-Leg Glute Bridge` (mastered) — confirm it hands off to `Single-Leg Hip Thrust`, and any terminal general-strength exercise shows `"Top of this path: reps keep rising."` on the end screen when mastered. Result:
- [ ] **D5 (Levels never overlap):** Open Preview for `Inverted Row` — confirm the level is `2` (`6` reps) and the five stepper targets rise strictly without dipping; after a big miss, confirm the end chip reads `"Level N · stars kept"` and stars remain. Result:
- [ ] **D6 (Leg rep ladders):** Open Preview on leg exercises — confirm `Single-Leg Hip Thrust` / `Bulgarian Split Squat` / `Deep Step-Up` use `10/12/15/18/20` per side, `Bodyweight RDL` / `Air Squat` / `Glute Bridge` use `15/20/25/30/35`, and existing stars/mastered status (e.g. `Split Squat`) remain intact; verify timer caps fit the new reps. Result:
- [ ] **D7 (Preview gestures):** In Preview (and on a routine preview), hold a card to open the large video overlay while pressed; drag after long-press or drag the grip handle to reorder past two cards (verify dragging in the middle does NOT scroll, holding near top/bottom edge continuously auto-scrolls, dragging down from near the top does not scroll up, quick swipe scrolls the page normally, and Pairs partners follow the new order); tap the small minus button to remove and confirm `Undo` restores it; check TalkBack actions (`Move up`, `Move down`, `Remove`, `Show video`). Result:
- [ ] **D8 (Save / discard / delete / clean-up):** Start a workout, complete 1 set, tap Menu → End workout — confirm `"Save this workout?"` shows `Save`, `Discard`, and `Keep training`. In History, confirm the one-time `"Clean up short workouts"` offer lists only workouts strictly under `5:00` with checkboxes, and confirm `Delete workout` inside a workout detail removes it after confirmation and updates levels/backup. Result:
- [ ] **D9 (Clips):** Play about ten exercises you know well, including one handstand, one jump and one Pilates mat exercise. Confirm the movement is right, nothing flickers and the picture is sharp. Result:

## Release 9.6 · 0.12.6-r9 (code 25) · 2026-12-08

Fixes for the owner's 9.5 feedback ([plan](docs/45-feedback-2026-12-08-plan.md), [handoff](docs/46-feedback-2026-12-08-executor-handoff.md)).

- **Global break rule (D1):** "Back after 2 weeks, one level easier" fires only when no workout of any kind was completed for at least 14 days, and only on the first workout back (no per-exercise or per-rung break drops during active training).
- **Slow-step progression & missed-set average (D2, D3, D6):** Hard full-bodyweight exercises (pull-up family, dips, one-arm push-up steps, HSPU, pistol/shrimp squats, Nordic, archer/one-arm/front-lever rows, dragon flag) step +1 rep at a time after 2 clean sessions within 35 days, with no inside-level ramp skipping reps and no chin-up/pull-up pooling. For all exercises, ramped steps must be met to count, the standard level-up window is 3 good sessions within 28 days, a small miss holds once (2nd miss in a row −1), and a larger miss sets the next target to the rounded-down mean of the sets (unlogged "met" sets count as the target; per-side uses the weaker side) followed by 2 clean sessions before +1. End-screen cards read `"Next time: N reps · 2 good sessions, then N+1"`.
- **Push-up chain & catalog fixes (D4, R2, R11):** Order from archer push-up is now `Archer -> Hands-Elevated One-Arm Push-Up (3/4/5/6/8 per side) -> Half One-Arm Push-Up (2/3/4/5/6) -> Negative -> One-Arm`. Fixed generator target classes across 13+ routes, removed stale main-path prerequisites (`Side Plank` now hands over cleanly to `Short-Lever Copenhagen Side Plank`, `Inverted Row` no longer blocks on wide row), and fixed default-pool routes, holds, plyo ladders, and timed conditioning drills.
- **9-exercise General Strength A/B rotation & RR pairs (D5, D7):** Replaced the fixed 6+2 general skeleton and removed "Mix it up" (old drafts still decode). Default is 9 exercises: 4 fixed (`pull`, `squat`, `row`, `push`, with same-rung alternate rotation) + 5 rotating A/B slots (`dip | pike->HSPU`, `glute bridge | RDL->Nordic`, `plank | hanging/floor leg raise`, `side plank->Copenhagen | Pallof/bird dog`, `back extension | calves`, self-healing per slot). Pairs follow explicit RR groups (`pull+squat`, `push 2+hips`, `row+push-up`, `core 1+core 2`, `extra` alone). Preview shows a one-line `"Session A/B: ..."` summary at the top.
- **Today-only Preview edits expire (D8, D10):** All temporary Preview edits (swaps, removals, additions, stretches, rule, rest, warm-up/conditioning/cool-down, program edits) expire on a new day and clear when a workout starts; legacy drafts without a day stamp expire automatically. Only "Keep for next time" (now also honoured under "Other types" in SwapSheet) or a saved routine persists.
- **History-calibrated time estimate (D9):** Train, Preview, and automatic exercise counts use a pure pace-calibrated duration estimate (`3.5 s/rep + 8 s` cold start, calibrated from the last 10 completed workouts >= 10 min; 1.62 min MAE on the owner's last 10 workouts vs 19.76 min raw) while keeping live timer block caps unchanged.
- **App reliability & Settings cleanup (D10, D11):** First run offers "Restore from backup" on Welcome without stamping a level-reset time; restoring history into an empty store adopts the backup's reset timestamp and level edits; empty web checkpoint `{}` no longer blocks PWA updates; backup decode uses `ignoreUnknownKeys` and merges new feedback revisions on existing sessions; ending a workout with 0 completed work blocks offers "Discard workout" (nothing saved); same-day sessions replay by start time; duplicate "Workout defaults" removed from Settings (voice & volume kept), Reps/Timed moved next to rounds on Train, and Rep range/Custom collapsed into a "Workout settings" row in Preview.
- **Owner additions (T12):** General strength's description says that 9 exercises are recommended to train the whole body. On a phone browser (iPhone/Android, not the installed app), the web app first asks to add it to the Home Screen before the questionnaire, because the browser and the Home Screen app keep separate data (a tester had to redo the questionnaire); "Continue in the browser" hides it for good.

The release-candidate APK is `/Users/nils/Documents/hermes/Apps/calisthenics/builds/Calisthenics-9.6.apk` (signed with `/Users/nils/Documents/hermes/Apps/calisthenics/keys/calisthenics-debug.jks`, matching 9.5 SHA-256 `8638d15f7e5327d0a4f3197dad470e70b1425dfcb00a6bfc4bbcdc96a63bd940`). Web Kotlin/Wasm compiles cleanly (`:shared:compileKotlinWasmJs`, `:web:compileKotlinWasmJs`), while the production web bundle (`:web:wasmJsBrowserDistribution`) and PWA browser test are pending on Mac/CI (executor sandbox npm proxy returns 403 for `@js-joda/timezone`; not deployed yet — reviewer builds and publishes Android + web together).

Owner phone checklist for 9.6:
- [ ] **D1 (Global break rule):** Open Preview after updating over 9.5 (while training every 2–3 days) — confirm zero `"Back after 2 weeks"` notes appear. *(To trigger the conditional break screen: on a test profile or after 14+ days with no completed workout, open Preview and verify every exercise above L1 drops one level for that first workout only.)* Result:
- [ ] **D2 (Slow-step progression):** Open Progress -> Pull-Up and Dip — confirm Pull-Up is L3 (target 6 reps, not L4) and Dip is L4 (target 9 reps). Complete 1 clean Pull-Up session at 6 reps and check the end card shows `1 of 2 good sessions at 6+ reps → 7 reps`; confirm Chin-Up sessions do not advance Pull-Up. Result:
- [ ] **D3 & D6 (Missed-set average & 28d/35d window):** Log a missed session (e.g. `8, 6, 4` on a target-8 exercise or `6, 5, 4` on target 6) — confirm the end-screen card reads `"Next time: N reps · 2 good sessions, then N+1"` (never `"then back to 8"`), and a single 1-rep miss on one set holds the target once. Result:
- [ ] **D4 & R2 (Push-up chain & Side Plank handover):** Open Preview with your backup — confirm Push shows `Hands-Elevated One-Arm Push-Up · L1 (3 reps)` (not Half One-Arm), Row shows `Inverted Row`, and on Session A Core 2 shows `Short-Lever Copenhagen Side Plank · L1 (5 s)` with `"New: Short-Lever Copenhagen Side Plank..."`. Result:
- [ ] **D5 & D7 (9-exercise A/B rotation, RR pairs, no Mix it up):** Set exercises per round to 9 (or clear custom count) in Train/Preview — confirm the Preview top line reads `"Session B: Pike Push-Up, Romanian Deadlift..."`, Pairs order is `pull+squat`, `push 2+hips`, `row+push-up`, `core 1+core 2`, `extra`, and `"Mix it up"` is gone. Complete a workout and confirm the next Preview flips to `"Session A: Dip, Single-Leg Glute Bridge..."`. Result:
- [ ] **D8 (Today-only Preview edits expire):** Make a hand swap (without checking "Keep for next time") in Preview, start the workout (or wait until next day) — confirm the swap clears afterwards. Also test Swap -> "Other types" with "Keep for next time" checked and confirm it persists. Result:
- [ ] **D9 (Time estimate from history):** Check Train and Preview minutes on your 8–9 exercise Pairs session — confirm it shows ~40–47 min (instead of ~60–66 min) while live workout timers still give the full set cap. Result:
- [ ] **D10 (App bugs — first-run restore, Discard, PWA update):**
  - On a fresh browser / incognito web install, confirm the Welcome screen shows `"Restore from backup"`, restore your backup, and verify all restored levels/stars appear immediately (not wiped).
  - Start a workout and tap Menu -> End workout before finishing any work set — confirm it asks `"Discard this workout?"` / `"Discard workout"` and leaves History unchanged.
  - On web (iPhone Home Screen / Safari) after completing a workout and deploying a new build, reopen and confirm the new version `0.12.6-r9` activates cleanly. Result:
- [ ] **T12 (owner additions):** Train -> Objective -> General strength: the line under it reads "Balanced full-body work. 9 exercises are recommended to train the whole body." On an iPhone in Safari (or Android Chrome) open the web link in a new private tab: a sheet "Add the app to your Home Screen first" covers the questionnaire; "Continue in the browser" hides it and it does not come back after a reload; opened from the Home Screen icon it never shows. Result:
- [ ] **D11 (Settings cleanup & collapsed Preview rule):** Open Settings — confirm the duplicate "Workout defaults" card is gone while Voice cues and App volume remain. Open Train — confirm the `Reps / Timed` switch sits next to Rounds. Open Preview — confirm `App levels / Rep range / Custom` is collapsed behind `"Workout settings"` and expands when tapped. Result:

## Release 9.5 · 0.12.5-r9 (code 24) · 2026-11-24

- Knee Side Plank precedes Side Plank. Tuck V-Up, Step-Back Squat Thrust and Advanced Tuck Dragon Flag also have their own progression steps.
- Completing a same-step alternative counts toward the 14-day break check. Each exercise keeps its own training level.
- “Mix it up” uses the same outlined button style as “Save as routine.”

## Release 9.4 · 0.12.4-r9 (code 23) · 2026-11-20

Fixes for the owner's 9.3 feedback ([plan](docs/44-feedback-2026-11-20-review-and-plan.md), [details](docs/user-feedback.md)). Checked by replaying the owner's backup before and after: every level is unchanged except pike push-up, now at the level 3 actually trained (an abandoned plan had set level 1).

- **Stars:** an exercise you still train shows its own stars (archer 4, bent-knee row 3, reverse lunge 3); a harder exercise counts as moved past only when it was trained more recently, or when the easier one was never trained. Abandoned plans leave no record. Stars below a starting level count (split squat 4, pull-up 2).
- **Missed sets (owner rule):** one miss keeps the target, two in a row lower it by one rep (never below the previous level's target), far off (lowest set ≤ half) drops to the lowest set. Clean sessions in between reset "in a row".
- **End-screen cards:** "Next time: …" on every card; dots with numbers ("1 of 3 good sessions at 5+ reps → Level 4 (8 reps)"); "Starting at Level N", "Level N again" and "back after a break" instead of a gold unlock; "Next: X · Level N" with the real level.
- **Back after 2 weeks:** said only when the level drops ("one level easier today (3, was 4)"); doing that planned workout makes it the current level. Only plans built as re-entry from 9.4 on count; old history is not rewritten.
- **Preview:** at most three lines at the top; "New: X" once; one "Swapped in today" line; "Rotated" caption on rotated rows.
- **Mix it up** (Preview): swaps 2 exercises for a missing type (back extension, anti-rotation, calves, hip hinge, lateral), least progress to lose first; tap again for the next pair, Undo, for that workout only.
- **Backup:** now includes hand-set levels, accepted suggestions and the questionnaire reset moment (older files still import).

The APK to sideload is `/Users/nils/Documents/hermes/Apps/builds/app-debug-R9.4.apk` (same signature as 9.3: build with `-Pcalisthenics.debugKeystore=/Users/nils/Documents/hermes/Apps/keys/calisthenics-debug.jks`).

Extra phone checks for 9.4:
- [ ] Update over 9.3 keeps history and levels; archer shows 4 stars on Progress. Result:
- [ ] End screen: every card has "Next time"; after 5·5·4 on chin-ups it says "5 reps again". Result:
- [ ] Preview: at most three lines at the top; rotated rows say "Rotated". Result:
- [ ] Mix it up: swaps 2 rows (side plank first), tap again gives another pair, Undo restores; the next workout is the usual one. Result:
- [ ] After 14 days off an exercise: "Back after 2 weeks … one level easier", and the end card says "back after a break". Result:

## Release 9.3 · 0.12.3-r9 (code 22) · 2026-11-13

Fixes for the owner's 9.2 feedback ([plan](docs/43-feedback-2026-11-12-review-and-plan.md), [details](docs/user-feedback.md)).

- **Per side:** Walking Lunge and Russian Twist now read "16 reps (8 per side)": the number you did per side is the stored one. The same for dead bug, single-leg dead bug, bird dog (and its arm and leg raises), plank arm-leg reach and the floor and bent-knee windshield wipers. Plank Shoulder Taps are 5–10 per side, the same 10–20 taps in total. Past sessions replay to the same levels and stars. [Decisions per exercise](docs/evidence/9.3-l1-side-modes.md).
- **Prepare** shows what comes next: the exercise, then its target and side ("8 reps · Left side"). After a hold, one small row still lets you correct it. The side is no longer said twice in the title.
- **End screen, one card per exercise:** Too hard · Too easy · Pain are always on the card; "Edit what I logged" opens the numbers on the same card.
  - A level reached by three good sessions says "3 of 3 good sessions at Level 1"; a level reached by doing its reps says "You did the Level 2 reps today".
  - After Too hard: "Go down to Level N−1". After Too easy: the move up the app offers. Nothing changes until you tap it.
  - A mastered exercise shows what comes next ("Next: Half One-Arm Push-Up · Level 1").
- **Archer push-up "Mastered" but still planned:** not a bug. The workout that earns the fifth star was planned before it, so its end screen shows "Mastered" for an exercise in it; the next workout plans the half one-arm push-up. [Evidence](docs/evidence/9.3-l3-mastered-still-planned.md).
- **Gentler steps inside a level:** the target climbs with each good session toward the next level (pull-up level 3: 5, 6, 7, then level 4 at 8). A session still counts as good at the level's own target.
- **Routines from a chatbot** (Settings): export a guide with the routine format and the whole exercise library for a chatbot, and import the routine it writes from a file or pasted text into My routines.
- **Cleanup:** old pre-Blender clip generators removed; `scripts/gen_catalog.sh` regenerates the catalog and checks both copies. [Evidence](docs/evidence/9.3-l7-cleanup.md).
- **Clips (Batch A):** nine demonstrations rebuilt from filmed coaching references and accepted on a side-by-side review: Long-Lever (RKC) Plank (elbows ahead of the shoulders, fists together; no longer looks like the forearm plank), Single-Leg Glute Bridge (limbs fixed, free leg in line), Glute Bridge, Side Plank, Plank Shoulder Taps, Walking Lunge (alternating, in place), Split Squat, Dip and Inverted Row. Russian Twist did not pass after two rounds and keeps its clip. [Evidence](docs/evidence/clips-batch-a-2026-11-12.md); review gallery (local): `work/batch-a/gallery/index.html`.

The APK to sideload is `/Users/nils/Documents/hermes/Apps/builds/app-debug-R9.3.apk`. The web app (same unannounced URL) is redeployed with 9.3.

Extra phone checks for 9.3:
- [ ] Walking lunge shows "N reps (N/2 per side)" in the Preview, the workout and History. Result:
- [ ] Prepare after a side plank shows the next exercise and its target first; the hold can still be corrected. Result:
- [ ] End screen: Too hard / Too easy / Pain on each card; "Go down to Level N−1" after Too hard on the inverted row, and the next workout uses that level. Result:
- [ ] Pull-ups: the target goes up by one or two between level-ups. Result:
- [ ] Settings → Routines from a chatbot: export the guide, paste a routine from a chatbot, Save, find it under My routines. Result:
- [ ] Clips: the long-lever plank and single-leg glute bridge read correctly on the phone. Result:

## Release 9.2 · 0.12.2-r9 (code 21) · 2026-11-06

Fixes for the owner's 9.1 feedback ([plan](docs/42-feedback-2026-11-06.md), [details](docs/user-feedback.md)).

- **Half One-Arm Push-Up** is now the step after the Archer Push-Up, no longer an alternative that rotates in beside it. It is planned only after the archer push-up is mastered.
- **Other alternatives harder than their step** were moved too: Ring L-Sit is now an alternative at the V-sit; Flag Clutch horizontal split is a step between horizontal tuck and bent-leg; One-Arm Push-Up, straight body, is library-only (harder than the one-arm push-up goal).
- **"New exercise unlocked"** no longer announces the next step of an exercise you are still training (Bulgarian split squat while on split squat level 4). It appears when you actually move on. Unrelated exercises (shoulder taps after the plank) are still announced.
- **End screen:** one card per exercise. A level reached or mastery shows on that exercise's own card (gold border, stars pop in).
- **Stars:** the level you are working on is a dark star with a gold outline, on the end screen, Progress and the exercise page. "Level 4 of 5" shows 3 gold stars plus the outlined 4th.
- **Exercise page of an exercise you moved past:** it showed 5 stars but marked Level 1 as "NOW". Its levels now all read "DONE", matching the stars.
- **Training screen:** "Too easy" is removed; it stays on the end screen next to "Too hard".
- **Targets:** Calf Raise 20/25/30/35/40 (was 15–25); Plank Shoulder Taps 10/12/14/16/20 total taps (was 6–16). Single-leg calf raises keep 15–25.

The APK to sideload is `/Users/nils/Documents/hermes/Apps/builds/app-debug-R9.2.apk`. The web app (same unannounced URL) is redeployed with 9.2.

Extra phone checks for 9.2:
- [ ] The Workout preview never shows the half one-arm push-up while you are on the archer push-up. Result:
- [ ] No "Too easy" during training; it is on the end screen. Result:
- [ ] End screen: one card per exercise; the outlined star matches "Level N of 5". Result:
- [ ] Calf raise and shoulder taps feel right at the new targets. Result:

## Release 9.1 · 0.12.1-r9 (code 20) · 2026-11-05

Version 9.1 includes the KMP port (below) plus fixes for the owner's 8.2 reports ([details](docs/user-feedback.md)).

- **Train count vs Preview:** Train now shows the number of exercises the workout actually holds. Two causes were fixed:
  - Exercises added by hand in the Preview are kept in the saved draft.
  - The planner silently dropped an exercise it was asked for, and now fills that spot.
- **Preview:** a new "Exercises per round" stepper, sharing the setting with Train.
- **Level progress, cause 1 (the owner's case):** a level raised with the Preview + now counts. Completing every set at the planned reps and pressing Done makes that level current with "1 of 3". Before, it counted only with typed reps. Owner decision, 2026-11-05.
- **Level progress, cause 2:** a session done on the same day as a level set on the exercise detail page now counts. Past sessions are re-evaluated automatically for both causes.
- **Level picker:** a live line under the chips shows which levels count as done and which level is current. Chip N means levels 1–N are done.
- **Exercise history:** the exercise detail page in Progress lists that exercise's past sessions, newest first.

The APK to sideload is `/Users/nils/Documents/hermes/Apps/builds/app-debug-R9.1.apk`, replacing `app-debug-R9-kmp.apk`. The web app (same unannounced URL) is redeployed with 9.1.

Extra phone checks for 9.1, on top of the checklist below:
- [ ] Train count equals the number of exercises in the Preview, including after adding one by hand. Result:
- [ ] The Preview "Exercises per round" stepper changes the round and Train follows. Result:
- [ ] Raise the archer push-up level with the Preview +, do the planned reps, press Done, and check the end screen shows the new level with 1 of 3. Result:
- [ ] Progress → archer push-up shows its history. Result:

## KMP port ready for the owner phone test (2026-11-02)

The app is now one Kotlin Multiplatform codebase: the same domain, data and Compose UI code runs as the Android app and as a web app that iPhone friends install from Safari ("Add to Home Screen"). Android behaviour is unchanged (same screens, same data, signed install-over passes). The web app runs full workouts with demo clips, thumbnails, beeps and voice, backup export/import and browser Back, and works offline after one visit (service worker, clips cached on first use). No owner phone test has been done yet; results below are empty.

- **Android APK to sideload (debug-signed, installs over the current app):** `/Users/nils/Documents/hermes/Apps/builds/app-debug-R9-kmp.apk` (outside git).
- **Web app (not announced; do not share before the phone test):** https://nilscost.github.io/Calisthenics-app/ (GitHub Pages, deployed from `codex/kmp-port`).
- Evidence: [KMP execution log](docs/evidence/kmp-port.md) (Phase 5 section) · [plan](docs/41-multiplatform-port-plan.md).

### Final owner phone test (results empty)

**Android (Galaxy S21), installed over the current app, not a fresh install:**
- [ ] 1. All existing history, routines, levels and settings are still there. Result:
- [ ] 2. A full workout: clips play, rest timer + beeps + voice, screen off and on mid-rest, Done. Result:
- [ ] 3. End screen, Progress tree, exercise detail, backup export. Result:

**iPhone (Safari, iOS 18.2+), ideally on a friend's phone:**
- [ ] 1. Open the URL, Add to Home Screen, open from the icon. Result:
- [ ] 2. Onboarding, then a full workout as above, including locking the phone during rest. Result:
- [ ] 3. Close the app fully, reopen: history kept. Airplane mode: app and seen clips still work. Result:
- [ ] 4. Backup export, then import it on another browser/phone. Result:

Findings go to `docs/user-feedback.md`; fixes are a follow-up batch. After a pass, the owner shares the link with friends.

## iPhone and web port resumed (2026-10-30)

Work continues on `codex/kmp-port` under [the multiplatform plan](docs/41-multiplatform-port-plan.md), with Terra executors and coordinator review. Phases 0 and 1 are approved. All 616 original domain tests run on JVM and WebAssembly; 619 common tests, one additional JVM fixture test and all 290 app tests pass. Build/lint, connected database tests and signed install-over pass. Phase 1's final screenshot gate passed all 51 flows with one permitted retry; visual limitations are documented. Phase 2 storage interfaces and platform adapters are implemented; host and Chromium/WebKit storage contracts pass. Signed upgrade, device and full screenshot gates remain in progress; Phases 3–5 remain pending. The iPhone deliverable is an installable web app; native iOS remains optional Phase 6. No new release APK or web URL is ready for owner testing.

[Execution evidence](docs/evidence/kmp-port.md) · [Latest screenshot review](docs/evidence/ui/KMP-phase1-review.md).

## Clip fixes installed (2026-10-26 · no new APK)

Eleven demonstrations were fixed at source, rendered in one isolated batch and installed.

- **The seven doc-40 candidates:**
  - Flag kick press, installed as rendered.
  - Toes to bar, now with the legs together.
  - Heel hook, with a readable hook-up.
  - Dragon-flag negative, with a tucked recovery.
  - Wall walk, with alternating planted hand steps.
  - Pilates Saw, with level arms and no slide.
  - Russian dip, kept as installed.
- **Five installed clips:**
  - Archer push-up, reframed with the feet raised above the floor.
  - Straddle press, with a wider straddle and a front-oblique view.
  - Windshield wiper, with a readable sweep.
  - Pistol squat, with the free leg held up and full extension.
  - Ring muscle-up, with a camera view that keeps the straps off the torso.

All eleven passed native geometry and the install gates. 594 domain and 265 app tests pass. Owner real-speed form review and phone checks remain open.
[Evidence](docs/evidence/clip-fixes-2026-10-26.md).

## Burpee foot contact and fluidity review (2026-10-25 · no new APK)

The revised review candidate uses raised heels/toe support, a gradual feet-in
approach and grounded settling crouch, then a continuous rise into jump preload.
242 Python tests, native body/floor/framing and actual foot-skin contact checks
pass. The other 532 trajectories and all installed app build inputs are unchanged.
Owner naturalness/form and phone checks remain open.
[Evidence](docs/evidence/burpee-fluidity-2026-10-25.md).

## R8.5 session editing and video candidate (2026-10-25 · 0.11.5-r8, 19)

Changing the exercise count rebuilds the automatic selection without shared-route
alternatives; manual choices survive other navigation/settings until count changes.
Deleting the only exercise leaves Add/Undo available; final-row deletion preserves
remaining work. The exact six-to-eight transition agrees across both Start paths.
539 domain, 256 app and 238 Python tests pass, alongside lint, packaging and content
checks. Five eligible updated videos/thumbnails are installed; the rigid ring hand
experiment is isolated because full arm/wrist checks still fail. Phone audio/music,
manual-lock/timeout, upgrade/recovery, screenshots and form acceptance remain open.
[Release evidence](docs/evidence/r8.5-implementation-2026-10-25.md) ·
[Phone checks](docs/evidence/owner-check-r8.5.md) ·
[Video procedure](docs/39-video-generation-and-review-procedure.md).

## Depth Jump return and moving-ring review (2026-10-21 · no new APK)

The Depth Jump review candidate now has a higher gravity-shaped rebound, planted
turn steps and a direct sequential step back onto the box. The moving-ring
candidate couples wrists/hands and apparatus, with explicit false-grip identity
and native mesh checks. Its procedural proximal finger lengths and skin/wood
gap remain unresolved; **ring app promotion is blocked** despite collision
clearance. 205 Python tests and all-frame native geometry checks pass.
The other 531 trajectories and all 1,066 installed media files are unchanged.
Both renders and full desktop playback/control checks across the eight-clip
gallery completed on 2026-10-22. Owner, phone-size and expert form acceptance
remain open.
[Depth evidence](docs/evidence/depth-return-refinement-2026-10-21.md) ·
[Ring evidence](docs/evidence/ring-articulation-refinement-2026-10-21.md).

## Push-Up Burpee knee correction (2026-10-21 · review candidate, no new APK)

The burpee review candidate now uses sagittal knee bends, lower bilateral hop-back
feet, smooth planted push-up transitions, bilateral feet-in travel and a short
jump with extended takeoff. 179 Python tests, all-frame native geometry, full
decode and actual desktop playback/control checks pass. Three filmed references
were reviewed and extracted; numerical comparisons remain inconclusive because
of camera, variation and cycle differences. The updated eight-video gallery
preserves earlier candidates and feedback. All installed app media is unchanged;
phone readability and owner/form approval remain open.
[Evidence](docs/evidence/burpee-refinement-2026-10-21.md).

## Depth Jump realism and eight-candidate review (2026-10-21 · no new APK)

Depth Jump now has a 0.50-second gravity-shaped rebound, coordinated arm drive,
neutral wrists and proper leg extension at takeoff. Only this video and thumbnail
are replaced. The other 532 trajectories and videos are unchanged by this follow-up.
169 Python tests, actual mesh/floor/framing checks, full decode and complete desktop
playback/replay of all eight review clips pass. The eight-render batch is complete;
its other clips are review candidates. Three reference comparisons remain
inconclusive; actual phone and expert form approval remain open.
[Evidence and review priorities](docs/evidence/depth-jump-refinement-2026-10-21.md).


## Scripted video refinement and render batch (2026-10-21 · review candidates)

Six source motions are refined: ring wrist/hand contact, actual depth-jump flight
and rebound, controlled burpee phases, explicit pistol phases, progressive
roll-over curl and shin-relative full-wiper feet. The other 527 trajectories and
all 533 installed videos and thumbnails are unchanged from this batch's baseline.
162 Python tests and ten scoped contracts pass; 523 trajectories remain unscoped.
Scripts do not certify exercise form or phone behavior.

The first eight-item isolated native Blender batch was started, then stopped
after native mesh checks exposed burpee foot-floor penetration and a smaller
pre-existing roll-over chest-floor contact issue. The corrected batch passed native preflight and subsequently completed. All 21,335,472
body vertices fit the final app frame and pass the 2 mm floor tolerance. It includes those six candidates plus accepted
Pullover and Straddle Press regression controls. Its manifest is the authority
for current completion/failure, and nothing is automatically installed. Full
encoded review, phone-size readability and owner/form acceptance remain open.
All eight candidates have completed encode/decode and desktop playback mechanics
checks. The newer Depth Jump correction above supersedes the original batch draft.
[Lessons and batch workflow](docs/38-video-generation-lessons-and-batch.md).


## Straddle Press foot direction (2026-10-21 · source assets, no new APK)

Feet now turn continuously with the Straddle Press and finish pointed along the
legs. A full descent completes an eight-second loop. 105 Python tests, actual
Blender foot/floor/orientation and framing checks, full decoding, installation
and structural content validation pass. Desktop full playback/replay and review
controls also pass. The other 532 trajectories and installed
videos are unchanged, including the Pullover that the owner called “Much better.”
Five scoped motion contracts pass; 528 remain unscoped. Wrist/hand realism is now
an explicit review step with compact articulation reports; the ring wrist
concern remains open. No phone or expert form approval is claimed.
[Evidence](docs/evidence/straddle-foot-refinement-2026-10-21.md).

## Bar pullover smoothing (2026-10-20 · source assets, no new APK)

The owner-reported abrupt Bar Pullover is replaced with an eleven-second loop,
continuous rotation, a deliberate slower reverse and wrists rolling around the
bar. 94 Python tests pass, including frozen old-motion and mid-turn pause/pop
regressions. All 264 frames decode; actual Blender mesh/bar and framing checks
pass. The other 532 source trajectories and installed videos are unchanged.
Four movement contracts pass; 529 remain unscoped. Phone playback and expert
form acceptance remain open. [Evidence](docs/evidence/bar-pullover-refinement-2026-10-20.md).

## Ring muscle-up refinement (2026-10-20 · source assets, no new APK)

Owner feedback addressed with visible wooden rings, suspension straps, an isolated
grip close-up and a smaller, slower crossover with controlled return. Whole-arm
and finger/ring volume checks cover all 144 frames. 85 Python tests, installation,
content checks and desktop review playback controls pass. Only this clip and its
thumbnail are replaced; the other 532 installed videos are unchanged. Three
motion contracts pass; 530 remain unscoped. Expert form and phone acceptance
remain open. [Evidence](docs/evidence/ring-muscle-up-refinement-2026-10-20.md).

## Catalog screening and eight-video review set (2026-10-20)

A read-only pass builds all 533 trajectories and decodes 48,310 installed frames;
zero media-format/decode errors, 111 clips with heuristic speed/loop review flags.
Only two exercise-specific contracts exist; 531 remain unscoped. Three bounded
Luna lanes reviewed source and selected encoded frames for a diverse eight-clip
owner review set. 77 Python tests and desktop review-control QA pass. Optional
same-pose appearance concepts are previews only. All 533 MP4 hashes are unchanged;
no source media replacement, APK or phone/form approval. [Workflow/evidence](docs/37-catalog-motion-screening.md).

## Smooth mannequin heads (2026-10-20 · source assets, no new APK)

The renderer now uses featureless heads, removing nose/chin geometry while
retaining head articulation. Pull-up and chin-up clips are regenerated with
exactly the same motion data and approved pull-up pacing. Archer assets remain
unchanged. [Evidence](docs/evidence/smooth-heads-2026-10-20.md).

## Pull-up pacing correction (2026-10-20 · source assets, no new APK)

A further owner-reported mid-movement surge is corrected with steady central
vertical travel and smooth endpoint ramps, retaining the grip and authored pose
path. 72 Python tests pass; a frozen previous trajectory fails the new surge
gates. Central vertical speed ratio is 1.00036 in both directions. The approved
archer assets are unchanged. [Evidence](docs/evidence/pullup-steady-pace-2026-10-20.md).
Phone playback acceptance remains open; no generation credits spent.

## Pull-up follow-up (2026-10-20 · source assets, no new APK)

The pull-up now moves continuously through intermediate keys and wraps modeled
fingers/thumbs around the bar with conservative collision clearance. The approved
archer clip and thumbnail are unchanged. 69 Python tests pass; Blender mesh,
encoded-output and installation evidence are recorded in the
[follow-up report](docs/evidence/pullup-smooth-grip-2026-10-20.md).
Phone playback/readability acceptance remains open. No generation credits spent.

## Motion-quality pilot (2026-10-20 · source assets, no new APK)

The archer push-up and pull-up now have exercise-specific motion gates, corrected trajectories and a continuous torso mesh. Archer: alternating sides, assisting elbow about 170°, about 19 cm chest travel toward each hand and planted anchors. Pull-up: controlled mild arch, about 17° torso inclination at the top and shoulder initiation, preserving the grip inset. Exact old poses and disguised normal push-ups are rejected by regression tests. 64 Python tests, real hand/torso/framing checks and media validation pass. Six real reference analyses replay from cache; approximate camera comparisons remain screening evidence with material residual differences. Only two exercises have motion contracts; 531 are explicitly unscoped. Phone readability/form acceptance remains open. [Evidence](docs/evidence/motion-quality-pilot-2026-10-20.md) · [Workflow](docs/36-motion-quality-pilot.md). No generation credits spent.

## Blender grip and reference-comparison pilot (2026-10-20)

Implements readable hand direction for the chin-up/pull-up pilot: anatomical thumb rotation, distinct palm/back surfaces, corrected underhand bar contact and synchronized enlarged grip views. Local automated body/hand extraction and timing-aligned comparisons ran against five actual YouTube videos, three per exercise. Camera differences and variable hand visibility keep numerical results inconclusive; no automated form approval or phone-readability claim. Both 72-frame loops and thumbnails are installed in source assets after decoded-output review; 51 Python tests and content validation pass. Existing R8.4 APK is unchanged. No generation credits spent. [Implementation and reference evidence](docs/evidence/blender-grip-pilot-2026-10-20.md) · [Reproduction](tools/blender/FORM_REVIEW.md).

## R8.4 phone-feedback candidate (2026-10-20 · 0.11.4-r8, versionCode 18)

Implements document 35 with Sol integration and three bounded Luna lanes, preserving the substantial dirty/untracked R8.3 baseline. Flow/Rest/Stretch controls are synchronized on Train and both Preview forms; real compatible stretches, safe explained fallback, preparation, dormant rest overlays, saved edits and both Start paths agree. Ordinary contexts use App levels through scoped, versioned migration; saved/preset Rep range and Custom remain intact. Explicit full higher-level performance adopts N as current and success 1/3; two more qualifying distinct days within 14 days permit advancement. Compatible untried same-rung choices may start at demonstrated N−1 without transferred achievements. Historical replay retains its original semantics; new plans snapshot effective policies. Warning beeps use media-classified playback, per-sample/load/play diagnostics and saved app gain independently of voice, without audio-focus requests. An Activity lifecycle binding keeps visible unfinished RUNNING/PAUSED sessions awake and never wakes/unlocks the phone.

Fresh local checkout plus the final working-source overlay: **539 domain and 252 app tests pass**, data unit-test task has no sources; lint, debug APK and content validation pass. Preflight and migration SQL checks pass. All **1,444** recorded source/build/test/content/flow files match the shared workspace. No Room schema change. [Implementation report](docs/evidence/r8.4-implementation-2026-10-20.md) · [build/source/certificate record](docs/evidence/r8.4-build-2026-10-20.json) · [full verification log](docs/evidence/r8.4-fresh-verify-2026-10-20.log).

APK: `/Users/nils/Documents/hermes/Apps/builds/app-debug-R8.4.apk` (also `app/build/outputs/apk/debug/app-debug-R8.4.apk`); SHA-256 `b5c4dd20b1bb66648bb0b3527263b045da1e960651f9e51d90428980d7cfd851`. Certificate matches the actual R8.3 and R7.2 APKs; R8.3 is retained unchanged. No commit, push, publication or CI run occurred.

**Phone audibility/music/Bluetooth, manual-lock/timeout, actual upgrade/recovery acceptance, screenshots and owner acceptance remain open.** No connected device/emulator/Maestro was available; automated sink/window tests are not physical verification. [Owner checklist](docs/evidence/owner-check-r8.4.md) · [visual gate](docs/evidence/ui/R8.4-review.md). Training content remains DRAFT. Document 34’s old “implementation not started” wording does not describe this workspace.

## R8.3 implementation candidate (2026-10-20 · 0.11.3-r8, versionCode 17)

The approved feedback in `docs/34-user-feedback-executor-handoff.md` is implemented: app-only voice/beep volume (30% default) without audio-focus requests; Train's exclusive Flow / Rest / Stretch modes; persisted 1–30 s preparation with upcoming silent demonstrations; personal five-level targets and above-level-5 rep/hold extensions with level-5 evidence; static Pilates/Conditioning cards; ultramarine/blanc cassé Light default with yellow achievement stars and saved Dark support. Routines, drafts, backups and recovery carry the new fields; no Room schema change was needed. Historical achievements remain, while revised personal targets start compatible future streaks.

Fresh local checkout plus the recorded working-source overlay: **513 domain and 229 app tests pass**, data unit-test task has no sources, lint, debug APK and content validation pass (`docs/evidence/r8.3-fresh-verify-2026-10-20.log`). Preflight and migration SQL checks pass. Build/source/certificate details: `docs/evidence/r8.3-build-2026-10-20.json`; implementation and changed-file manifest: `docs/evidence/r8.3-implementation-2026-10-20.md`. Local APK: `/Users/nils/Documents/hermes/Apps/builds/app-debug-R8.3.apk`, SHA-256 `cec3959ff4256c6c3cc5d7e7ca945003369a71de164edf8ee1fac1eaca7b281a`; its signing certificate matches the actual R7.2 and R8.2 APKs.

**Screenshot execution/review, phone music/Bluetooth checks and owner acceptance remain open.** No emulator/Maestro or compatible native screenshot renderer is available locally; no earlier screenshots substitute for this candidate (`docs/evidence/ui/R8.3-review.md`). No CI, push, publication or deployment occurred. Content stays DRAFT. Walkthrough: [owner-check-r8.3.md](docs/evidence/owner-check-r8.3.md).

## R8.2 release (2026-10-18 · 0.11.2-r8, versionCode 16)

R8.2 (`docs/33-r8.2-plan.md`, entries `R8.2-T01` to `T05` in `docs/evidence/progress-notes.md`): the Power tab is gone and its exercises sit in Squat and Push with their routes (gates unchanged); Prehab and the warm-up items are one Warm-up category by body area, and the automatic warm-up adds 2 to 4 items matched to the session within its usual time; Train has one Include row (Warm-up, Conditioning, Cool-down) with a 5 to 10 minute conditioning finisher, shown as blocks in the Preview; the duplicate exercises-per-round tile is removed. **Nothing was tested on a phone; content stays DRAFT.** Fresh clone of `ce593e8` exit 0 (495 domain, 211 app tests, lint, assembleDebug, content); GitHub verify [39160885835](https://github.com/Nilscost/Calisthenics-app/actions/runs/39160885835) and ui-screens [39160885932](https://github.com/Nilscost/Calisthenics-app/actions/runs/39160885932) success (51 of 51, reviewed in `docs/evidence/ui/R8.2-review.md`). APK `Apps/builds/app-debug-R8.2.apk`, SHA-256 `8309858a1603faeca268ffcddf80b74124070ec8cf15bed9fd74f99de8ced886`, certificate identical to R7.2 (`docs/evidence/r8.2-build-2026-10-18.json`). Walk-through: [owner-check-r8.2.md](docs/evidence/owner-check-r8.2.md).

## R8.1 release (2026-10-17 · 0.11.1-r8, versionCode 15)

R8.1 answers the owner's phone feedback on R8 (`docs/31-r8.1-plan.md`, entries `R8.1-T01` to `T13` in `docs/evidence/progress-notes.md`). Engine: the planner no longer prescribes below the rung a person has shown (rotation, route position, missing equipment); one exercise per logical route per workout; logged reps stay the actual reps (carry-over to the next set, skip keeps a typed number); a level rises after 3 qualifying sessions within 14 days (same-rung alternates count together). Preview: Straight sets / Pairs / Circuit and sets restored, edits survive navigation, Flow as an option for every workout, each between-set stretch at most twice. Train: one dropdown with Programs and My routines; programs open in the Preview as a starting point and save as new routines; merged Army PRT (about 37 min) and Pilates mat (about 33 min) sessions; no draft bubbles; equipment in movement-area order with icons; "1 round". Progress: search above By type / By skill, no suggestions, same-rung alternates drawn beside their rung, and (owner bug R8.1-T10b) every by-type category shows its exercises. **Nothing was tested on a phone; content stays DRAFT.** Verification: Docker fresh clone of `187521f` exit 0 (483 domain, 208 app tests, lint, assembleDebug, content), GitHub verify [39072032905](https://github.com/Nilscost/Calisthenics-app/actions/runs/39072032905) and ui-screens [39072032888](https://github.com/Nilscost/Calisthenics-app/actions/runs/39072032888) success (51 of 51 flow results, reviewed in `docs/evidence/ui/R8.1-review.md`). APK `Apps/builds/app-debug-R8.1.apk`, SHA-256 `b59c6b6f48fdf248b21aecd60cabc529ea0b2ae7516825f4f1771e2d02d1e656`, signing certificate identical to R7.2 (`docs/evidence/r8.1-build-2026-10-17.json`). Walk-through: [owner-check-r8.1.md](docs/evidence/owner-check-r8.1.md).

## R8 final release (2026-10-17 · 0.11.0-r8, versionCode 14)

The owner's final scope is implemented: all 25 unclear videos were redone, fixed programs sit under Routine, and Extras with its four pool switches is removed. Specialist exercises remain manually addable in Preview and available in fixed routines; Flow stays. The APK in `Apps/builds/app-debug-R8.apk` is the final code-14 build.

R8 adds 379 library entries, eight fixed programs and 53 explicit progression routes while keeping the default workout pool small. Main-path mastery controls advancement; route alternatives rotate across completed workouts and keep independent results. Untried comparable bodyweight alternatives receive a conservative starting estimate using the associated main rung's history, across both rep targets and matching timed holds. Equipment, movement, side structure, existing history and manual-target safeguards remain in force.

The owner's workout feedback is incorporated: avoid duplicate progressions in generated workouts, slower voice, named sides, five seconds between sides of holds, editable Preview rests and the rest/stretch card beside +. Programs under Routine, aliases, manual specialist additions and compact Progress routes are included. All 533 catalog entries have bundled clip and thumbnail files and there are no demonstration holds: the 379-pose Blender batch was audited and encoded, six camera views were corrected, and the 25 previously unclear demonstrations were re-rendered, reviewed frame by frame on decoded MP4s and installed (`docs/evidence/clips-r8/repair-final-acceptance-2026-10-17.md`). The mannequin stays schematic; a few clips show subtle actions (scapular push-ups, chin nod, short foot, manual neck resistance).

Verification: 439 domain tests, 191 app tests, lint and assembleDebug pass; Python 41 tests; content and migration checks pass (`docs/evidence/r8-final-verify-2026-10-17.log`). GitHub verify run 38973320301 and ui-screens run 38973320244 on `95fa4fc` pass: 51 of 51 flow results (17 flows, light, dark, font 1.3) and the 9-test connected job; reviews in `docs/evidence/ui/R8-*-review.md`. A fresh Docker clone builds the APK: SHA-256 `cfa9f42c5305e6d3f195614f0d13001a80b52804d56714bc1aa32c1f153982ea`, signing certificate identical to R7.2 (`docs/evidence/r8-build-2026-10-17.json`). **R8 has not been tested on the owner's phone.** Walk-through: [owner-check-r8.md](docs/evidence/owner-check-r8.md). Content remains DRAFT and owner acceptance remains open.

## Current state (2026-10-13, Release R7.2 = 0.10.2-r7, versionCode 12)
R7.2 answers the owner's phone test of 0.10.1-r7 (`docs/21-r7.2-plan.md`, tasks `docs/22-r7.2-executor-handoff.md`, entries `R7.2-T01` to `T11` in `docs/evidence/progress-notes.md`): the Preview round view has one "All sets · N min each" header instead of set tabs (F1); the swap sheet's "Other types" scrolls into view and shows the exercise's own tab first in a "Same family" box (F2, F3); breaks are outlined cards with the swap icon and the + on its own line (F4); cool-down stretches can be removed (long press or x) and added (+), saved with routines and backups (F5); Resume is the gold filled button on one line (F6); **one "Too easy" now offers "Move on to ..." (two levels, or the next exercise from level 4; skipped levels count as done; changes D7/B9, owner decision O1)** (F7); units next to logged numbers ("30 s", "8 x") (F12); dates under the progression chart's dots (F8). F9 (planche lean note) is by design; only the check wording changed. The shoulder pass-through and Pallof clips (F10, F11) are re-posed, rendered on the owner's Mac and installed (R7.2-T09b): **rendered, owner to judge**; from the contact sheets the pass-through's behind-the-back phase reads poorly (`docs/evidence/clips-r7.2/review.md`). **Nothing was tested on a phone; owner gates stay open.** Verify: fresh-clone full verify exit 0 (`docs/evidence/r7.2-t11-verify-2026-10-13.log`); ui-screens run [38480367268](https://github.com/Nilscost/Calisthenics-app/actions/runs/38480367268) on `f1f7993`: 39 of 39 PASS (light, dark, font 1.3), review in `docs/evidence/ui/R7.2-review.md`. Owner walk-through: `docs/evidence/owner-check-r7.2.md`. APK: `Apps/builds/app-debug-R7.2.apk`.

## Previous state (2026-10-13, Release R7.1 = 0.10.1-r7, versionCode 11)
R7 answers the owner's phone feedback on 0.9.0-r6 (`docs/18-r7-plan.md`, tasks `docs/19-r7-executor-handoff.md`, tasks R7-T01 to T14): hold targets show and start at their top, DONE works in breaks, readable block captions and WARM-UP / COOL-DOWN headers, rep logging with "Too easy" on the exercise screen, a questionnaire answer above the top step completes the ladder, "Too easy" at the top level suggests the next exercise, a Progressions chart with the numbers actually done, a clip cache that follows the app version, an "Exercises per round" stepper (the default aims for at least 30 minutes when the equipment-limited exercise pool is large enough), skill sessions built from the exercises that make the skill possible, the full timeline as the Preview editor with a category add sheet and a level stepper that steps the chain under a rep range, Progress with an Edit mode, tappable Needs and Unlocks, History that opens the exercise and the weighted exercises inside their movement tabs, deep stretches between sets with their own time, Jefferson curl and German hang with light-red cautions, and a cool-down switch (stretching or timed). **Nothing was tested on a phone.** All exercise content stays an unreviewed DRAFT. The owner walks through `docs/evidence/owner-check-r7.md` (it maps every B and D item to a step); the screenshot review and current verification status are in `docs/evidence/ui/R7-review.md`; per-task details, **NOT done** items and choices not in the plan in `docs/evidence/progress-notes.md` (entries `R7-T01` to `R7-T14`). Content: 119 strength exercises, 25 stretches and 11 warm-up items; numbers in `docs/review/draft-numbers.md`. Jefferson curl and German hang have their own clips now (R7.1). The final owner report (`docs/evidence/r7-owner-report.md`) records implementation limits: Preview number/stretch edits are per set, while level/swap/removal affect all sets; equipment-limited plans can be shorter than 30 minutes. **R7.1 (0.10.1-r7, versionCode 11)** is the same R7 feature set plus the Blender clip library: all 154 clips were reviewed by eye on contact sheets (frames at 0, 25, 50 and 75 %) and all 154 are installed in `app/src/main/assets/demos` and `thumbs` (largest 27 KB, cap 120 KB, loop seams checked); the `ClipAlias` stand-ins and the T12 `SHARED_POSES` placeholders are gone. The version bump makes the clip cache refresh (clear the app cache if a clip still looks old). Known clip limits are listed in `docs/evidence/clips-bakeoff/blender-review.md` (weighted variants without a vest prop, sleeper pelvis 8 cm off the floor, thoracic rotates the whole trunk, wrist flexor and extensor look alike, German hang shows the shallow foot-supported version). Verify exit 0 (`docs/evidence/r71-verify-2026-10-13.log`); ui-screens run [38442012588](https://github.com/Nilscost/Calisthenics-app/actions/runs/38442012588) on `fc183ad`: all 10 flows PASS in light, dark and font 1.3 (30 of 30), connected job passed; review in `docs/evidence/ui/R7-review.md`. **Nothing was tested on a phone; owner gates stay open.** APK: `Apps/builds/app-debug-R7.1.apk`.

## Previous state (2026-10-10, version 2: Release R6 = 0.9.0-r6)
Version 2 (owner feedback R1-R29, plan `docs/12-v2-plan.md`, tasks `docs/14-executor-handoff.md`, library batch `docs/archive/15-library-expansion-tasks.md`) is done: R1 (V00-V04b), R2 (V06-V10, design direction B), R3 (V12-V14), V16-V23 (preview editor, formats, rules, saved routines, ready-made routines, warm-up; **R4 was folded into R5**), V21b/V25 (RR content, C-E gaps), V26 weight tracks, V27 suggestion card and extra equipment, V27b History, V08c fonts (Barlow Condensed, IBM Plex Sans), R5, and the library batch L01-L13 (tier profiles, push-up, pull-up, rows, single-leg squat, hinge, L-sit, core, back bridge, dips, 24 stretches, the Starting To Stretch session, RAMP warm-up, lower legs), then R6. **Nothing was tested on a phone.** All exercise content stays an unreviewed DRAFT. The owner walks through `docs/evidence/owner-check-final.md` (it merges R1-R6; per-release lists `owner-check-r1..r6.md`); screenshot reviews are in `docs/evidence/ui/` (`R5-review.md`, `R6-review.md`, `V12-V27-review.md`, `L*-review.md`); per-task details in `docs/evidence/progress-notes.md`. Content: 117 strength exercises, 24 stretches and 11 warm-up items; numbers in `docs/review/draft-numbers.md`; clips in `docs/evidence/archive/clips-v3-review.md`.

## Previous state (2026-10-10, R5 = 0.8.0-r5)
R5 held everything up to L10 and the fonts (its checklist: `owner-check-r5.md`).

## Previous state (2026-10-09, R3 = 0.6.0-r3)
Version 2 follows `docs/12-v2-plan.md` (owner feedback R1-R29) with the task list in `docs/14-executor-handoff.md`. Done so far (R1: V00-V04b; R2: V06-V10 visual system, design direction B of `docs/17-ui-direction-b.md`): V00 UI screenshot pipeline (GitHub Actions + Maestro, light/dark/font 1.3), V00b debug seed, V01 clip reloads per block, V02 "too easy" rule in the domain, V03 logger redesign, V04a Room 24 and per-round corrections, V04b per-round editors, V06 clip pipeline v3 and own poses, V07 18 stretches, V08 body figure, V08b design system B, V09 thumbnails, V10 workout screen; R3: V12 questionnaire and Train, V13 Progress tree and detail, V14 automatic-progression switch. Owner checklists: `docs/evidence/archive/owner-check-r3.md` (R2: `-r2.md`, R1: `-r1.md`). **Nothing was tested on a phone.** All exercise content stays an unreviewed DRAFT. Details: `docs/evidence/progress-notes.md`; owner checklist: `docs/evidence/archive/owner-check-r1.md`; screenshot reviews: `docs/evidence/ui/`.

## Previous state (2026-10-05, UX overhaul U01-U13)
The app is now one product with four tabs (Train · Progress · History · Settings): first-run questionnaire, equipment profiles, one-screen Train setup, draft Preview, redesigned live session with in-workout rep logging, skill tree with stars, history with corrections, settings, 3/4-view demo clips with muscle colouring, 10 new exercises. The old fork screens are deleted (data tables kept). Everything was verified with the offline Gradle gate (see `docs/evidence/uNN-verify-*.log`) and Robolectric UI tests; **nothing was tested on a phone**. The owner device test is the open gate; all exercise content stays an unreviewed DRAFT. Details per task: `docs/evidence/progress-notes.md`; plan: `docs/10-ux-overhaul-plan.md`; owner checklist: `docs/evidence/archive/owner-check-u13.md`.

Older history (first build T00-T24, gates, 2026-09-25 to 2026-10-01): `docs/archive/status-history-2026-09.md`.
