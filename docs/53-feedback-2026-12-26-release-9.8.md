# 53 · Release 9.8: phone feedback of 2026-12-26

Executor: Gemini Helium, in `/workspace/calis-r97` on branch `r9.8`. Reviewer: Claude.
Read first: `docs/README.md`, `docs/51-*`, `docs/52-*`, then this file. Where this file and an older doc disagree, this file wins.

Rules: commit each task separately in this clone. Never push. Never edit anything under `/Users/nils`. Do not touch
`tools/blender`, `app/src/main/assets/demos` or `app/src/main/assets/thumbs`. Nothing from the owner's backup may enter the repo.
Write a failing test first for every behaviour change. Tests of gestures move a finger (`performTouchInput`), they do not call semantics actions.
Write `work/REPORT98.md` as you go: per task what changed, files, tests, what is NOT done, choices not in this plan.

## Owner feedback -> tasks

### T1 Preview card: a picture you can actually see
Today: 44 dp thumbnail, the name is cut to "Roma...", and holding a card opens a small video on top of the screen.
Target for `ExerciseRow` (and the same pattern for the cool-down stretch cards):
- Row 1: grip (six dots), badge if any, slot tag + the FULL exercise name (up to 2 lines, never cut to one word), swap, minus.
- Row 2: a 4:3 picture on white, at least 150 dp wide (about 112 dp high), left; the muscle map and the level stepper
  (- / target / + with "Level n of 5") to its right. With font scale > 1.2 the stepper moves below the picture at full width.
- Tapping the picture plays the clip IN the card: the picture area grows to the full card width at 4:3 and loops, muted.
  Tapping it again, or playing another card, closes it. Only one clip plays at a time. A small play mark on the still picture shows it can be tapped.
- Remove hold-to-preview and drag-from-anywhere completely, with `PreviewVideoOverlay` and `holdToPreviewOrDragModifier`.
  Reordering works ONLY from the six dots (`gripDragModifier`). Holding or swiping anywhere else must scroll the page or do nothing.
- TalkBack actions stay (move up, move down, remove, show video = play in the card).
- Web: the clip is an HTML <video> above the canvas (`DemoClips.wasmJs.kt`). While the page scrolls it must follow its card and must not
  cover the top bar or the Start workout bar: clip it to the list area, or close it when the card leaves that area.
Tests: finger drag on the dots reorders; the same drag starting on the picture, the name or the stepper area does not; tap plays, second tap closes,
playing B closes A; name not ellipsised for "Romanian Deadlift (bodyweight)" at 360 dp width.

### T2 Remove the "Finding your level" chip
Remove the chip from the Preview (`preview_finding_chip`). The behaviour stays: the last set of a new exercise is as many clean reps as possible
and sets the level; the hint during that set and the line on the end screen stay.
The - / + level stepper on the card stays.

### T3 Preview, below the exercises
- Move the general session line ("Session A: ...") and "Equipment needed" into the collapsed Notes row at the top. The row is always shown when either
  exists. Equipment comes first inside it.
- Remove the lone dashed + under "All sets" (`add_start`). Only when the list is empty must a way to add an exercise remain there.
  The + beside each break stays.

### T4 Workout screen: one clear phase
- During rest, stretch and prepare, remove the title in the header ("Rest"). During work the header keeps the exercise name.
- The phase word above the timer becomes the prominent one: accent blue, bold, clearly larger (about 28-32 sp, the condensed headline face):
  WORK / HOLD / PREPARE / REST / STRETCH (a stretch keeps its name behind it, e.g. "STRETCH · Chest", smaller if long). The timer stays 60 sp.
  It must fit with font scale 1.3 on a 360 dp wide phone without pushing the buttons off the screen.
- During rest and prepare: a white veil (about 60-65 % white) over the clip, and on top of it "Next: <exercise>" in large bold dark text
  (about 24-28 sp, up to 2 lines, with the side for per-side exercises when known). Remove the small "Next: ..." header line in these phases.
  No veil during work or a stretch. At the start of work the veil disappears at once.
- During work the header may keep the small "Next" line.
- Web: Compose cannot draw above the <video>. Give the player a `veil` parameter: on web set the opacity of the video element on its white background, and make
  sure the "Next" text is really visible and not faded (a DOM label with the bundled font, or a band the video does not cover). Android and web must look alike.
Tests: phase word and colour/style per block type; "Rest" appears once; the veil exists only in rest and prepare; next label names the next work exercise.

### T5 The mastered RKC plank came back
Fact (owner history): Long-Lever (RKC) Plank level 5, 3 x 45 s, all met on 7, 16 and 21 December. On 26 December it was planned again. The next step,
`body-saw`, needs the equipment item `sliders`, which his Geneva profile does not have; the later steps need an ab wheel or rings. So the planner
repeats the mastered step.
- `body-saw`: add an equipment alternative that needs no item, because socks or a towel on a smooth floor do the job. Do it through the generator chain
  (`tools/gen_r8_catalog.py` / its sources, `bash scripts/gen_catalog.sh` leaves no diff), and add an instruction step such as
  "No sliders? Wear socks, or put a small towel under your feet on a smooth floor."
- General rule: a step whose level 5 is completed and that would hand over must not be repeated while a usable, not yet mastered exercise of the same
  movement pattern exists for this equipment profile. Order: next usable route step; another not-mastered exercise of the same pattern at a sensible level
  (never a mobility drill, never one already in the workout, never clearly easier than what he has mastered); only then the mastered step with a rising target.
  Say in the report what happens after body-saw is mastered without a wheel or rings.
- Check every other route of the general routine for the same dead end, with the Geneva profile and with a pull-up bar profile, and list the results.
- Run the owner replay before and after (`work/ReplayOwner.kt`, `work/run-replay.sh`; backup path as in those files) and the 36-workout simulation.
  Explain EVERY changed line in the report. No level, star or target of an exercise he already did may drop.
- A synthetic regression test: RKC plank level 5 met three times, no sliders -> the next core slot plans body-saw at level 1 (level finding applies).

### T6 Release bits
`versionCode` 27, `versionName` "0.12.8-r9", also in `Platform.wasmJs.kt`. New top section "Release 9.8" in `STATUS.md` with a phone checklist.
Update `tools/browser-tests/web-smoke-test.cjs` to the new screens (it taps fixed pixels at 390x844: the Preview, the session, the clip position).
You can run it in Chromium here; see T7.

### T7 Verify
`source /root/toolchain/env.sh`, then
`./gradlew :domain:jvmTest :data:testAndroidHostTest :app:testDebugUnitTest :app:lintDebug :app:assembleDebug --offline --continue`.
Known: three `QuestionnaireResetTest` tests cannot run here (native runtime, aarch64); compose timeouts under load must pass when run alone.
Web build (needs the proxy bypass): `env -u HTTPS_PROXY -u https_proxy -u HTTP_PROXY -u http_proxy ./gradlew :web:wasmJsBrowserDistribution`.
Web walkthrough: copy `web/build/dist/wasmJs/productionExecutable` to `/clip-tmp/dist98`, replace every file in `data/demos/` with `/clip-tmp/vp9.mp4`
(this Chromium has no H.264), then
`LANG=en_US.UTF-8 LC_ALL=en_US.UTF-8 TMPDIR=/clip-tmp WEB_DIST=/clip-tmp/dist98 WEB_SMOKE_ENGINES=chromium WEB_SMOKE_OUT=/workspace/smoke98 node tools/browser-tests/web-smoke-test.cjs`.
LOOK at the screenshots of the Preview (closed and with a clip playing), prepare, work and rest, and fix what looks wrong before you report.

## Added after review (2026-12-26)

- **T5b:** exercises with a strong warning are never picked as stand-ins, only as a step of their own progression or by hand.
- **T8, equipment message:** when a finished exercise leads to a step the equipment profile cannot do, and no alternative of that step
  works either, its card on the end screen names what is needed ("Needs an ab wheel or rings"). Owner decision: only there, nothing in
  the preview or Progress, no buttons.
- **T9, longer lines (owner approved 2026-12-26):** dip (L-sit dip, forward-lean dip), hamstrings (Harop curl), side core (Copenhagen
  adduction raise), squat (deficit shrimp squat), push-up (one-arm, feet together), floor leg raise (dragon flag steps after the V-up),
  hanging leg raise (half and full windshield wiper). Tuck and advanced tuck dragon flag re-rated 32 and 36, above the V-up (30).
  Left out: one-arm rollout (strong warning). Open: a harder step after arch rocks, which needs a new exercise and video.
- **T10, front core and leg raises without equipment (owner approved 2026-12-27):** two walkouts and a towel option for the kneeling rollout
  continue front core after body saw; without a pull-up bar the floor leg-raise line fills the leg-raise slot, starting at straight leg raises
  for someone with plank level 4 or hanging knee raises. The two new clips are rendered after the main library run.
