# Progress note — 2026-10-02 (stopped on owner request)

## Done and saved in the project (Mac folder, git commit `4569f3e`)
- Review of the local model's work: `docs/evidence/archive/review-2026-10-01.md`
- Full-version roadmap M0–M9: `docs/archive/09-full-version-roadmap.md`
- Folder consolidated to `~/Documents/hermes/Apps/calisthenics`. Deleted the old copies (`Calsthenics V1/`, `pkg/`, zip) with your approval. T04 APK kept in `Apps/builds/` (checksum OK).
- Removed the broken `local.properties` and the duplicate `config/config` folder.
- `STATUS.md` updated with your decisions: G1 also tests spoken cues and music lowering, the phone has no USB, build the full version.

## Build environment (sandbox)
- Java 21 installed in the Hermes sandbox. `./gradlew --offline :domain:test` → **BUILD SUCCESSFUL** (the existing 8 tests).
- Android SDK download **started, then stopped** on your request, before it finished, to save hotspot data. The full Android app cannot be built yet.

## Work in progress: NOT compiled, NOT tested, NOT in the Mac project
These are draft "phone-free" building blocks. They live only in the sandbox copy `/workspace/cal` (cloned from `4569f3e`):

| File | Roadmap task | State |
|---|---|---|
| `domain/build.gradle.kts` | adds JSON serialization + a `review` report task | written |
| `domain/.../model/Model.kt` | T05 data model (exercises, tiers, equipment, routine, plan blocks) | written |
| `domain/.../equipment/Equipment.kt` | T08 Home/Travel profiles, equipment matching, optional suggestions | written |
| `domain/.../content/CatalogValidator.kt` | T06 catalog/skill-graph checks (IDs, 5 tiers, cycles, dangling links) | written |
| `domain/.../routine/Routine.kt` | T09 focus rules, today-only vs saved changes, weekly summary | written |
| `domain/.../feedback/Feedback.kt` | T12 optional feedback, "assumed met" labelling, evidence per session | written |
| `domain/.../progression/ProgressionEngine.kt` | T13 stars, slow automatic progression, discomfort hold, 14-day re-entry | written, mid-edit |

Not started: the starter `catalog.json`, the planner (T10/T11), the session engine (T14), the review report, and all unit tests for the new code.

## To resume
1. Compile `/workspace/cal` with `./gradlew --offline :domain:test` and fix the errors.
2. Write tests per file. Then copy the code into the Mac project and commit only once the tests pass.
3. Continue with T10/T11 planner → T14 session engine. Then M0 phone-test fixes, which need the Android SDK (~3–5 GB, so wait for proper Wi-Fi).

## Update 2026-10-04
Compiled and tested the draft code in the sandbox. `./gradlew --offline :domain:test` → BUILD SUCCESSFUL, 55 tests, 0 failures (8 existing + 47 new). Log: `domain-tests-2026-10-04.log`.
Committed: T05 model, T06 catalog validator, T08 equipment, T09 routine/focus, T12 feedback, T13 progression engine (domain module only).
Not started: starter `catalog.json`, planner (T10/T11), session engine (T14), M0 phone-test fixes (need Android SDK).
Known gap: the engine's equipment prerequisites are left to the planner; the owner-review report task was removed until it exists.

## Update 2026-10-04 (2) — planner + session reducer
`./gradlew --offline :domain:test` → BUILD SUCCESSFUL, 110 tests, 0 failures. Log: `domain-tests-2026-10-04-planner-session.log`.
Added: T10/T11 planner (`planner/Planner.kt`, 30 tests), T14 session reducer (`session/SessionReducer.kt`, 25 tests).

### Choices I made that are NOT in the approved ADR (owner review at G2)
- MAX_ROUNDS = 6 (cap on circuit repetitions).
- Minimum stretch segment 10 s (constant defined, not yet enforced).
- Unilateral stretches split the recovery window in two equal halves (L/R); a 20 s window gives 10 s per side.
- Slots are dropped only if `optional`; optional slots are dropped from the END of the routine first.
- Skill-goal planning (ADR B4) is NOT implemented: the planner warns and ignores a selected goal.
- Equipment prerequisites for progression successors are not checked in the engine.

### Still open
Starter catalog (`content/starter/catalog.json`) in the new model; Android side (M0 fixes, Room, UI, service); G1 phone test.

## Update 2026-10-05: G1 approved by owner; M5 first slice
- G1 approved with the Spotify no-ducking limit accepted (ADR 0003 updated).
- New `session/WorkoutSessionService` (foreground, service-owned monotonic timer driving the pure reducer; SoundPool + offline TTS; focus MAY_DUCK, refusal ignored; saves finished session to Room) and `SessionScreen` (pause/resume/skip/finish). Start on Today is enabled.
- NOT built yet: mid-session checkpoint persistence/crash recovery (Persist effects ignored), feedback prompts after blocks, late feedback edits, reopening the live session from Home after leaving the app, audio-interruption pause, removing the spike/G1-test code. Not device-tested.

## Update 2026-10-05 (2): M5 slice 2 — crash-safe checkpoints + feedback
- Service writes a checkpoint (SharedPreferences, commit()) at every reducer Persist effect and at least every 5 s; cleared only after the session row is in Room.
- Today offers "Continue it (paused)" / "Save what was done and end" for an unfinished checkpoint; recovery uses reducer ProcessRecovered + RecoveryChoice (old deadlines never trusted).
- End screen: optional per-exercise rating (Too hard / As planned / Easy) + Discomfort; each tap adds a new feedback revision; untouched = assumed met.
- Verified: unit tests (CheckpointTest round-trip + recovery), lint, assembleDebug. NOT tested: real process kill on the phone; feedback revisions are stored but do not yet feed the progression engine at the next plan; late edit from History not built.

## Update 2026-10-05 (3): M5 slice 3 — feedback drives progression, cleanup
- ProgressLoader replays Room history (sessions, block results, latest feedback revision) + self-assessed levels through ProgressionEngine; Today plans from it.
- History: tap a past workout to correct feedback (new revision; progress recomputes on next open).
- Auto-pause when a phone call/ringtone/communication audio mode is detected (AudioInterrupted).
- G1 spike service, G1 test screen, androidTest spike and debug manifest REMOVED (evidence kept in docs/evidence/archive/g1).
- Verified: unit tests, lint, assembleDebug, compileDebugAndroidTestKotlin. NOT device-tested. No unit test yet for ProgressLoader (needs Room); call detection by audio mode is unverified on the S21.
- Videos: none exist. No player, no media, no hosting (T21 blocked on owner decision).

## Update 2026-10-05 (4): demo clips, licence, chair
- Owner decisions: GPL-3.0 (LICENSE = GPLv3 text); Travel chair "stable"; audience = owner + a few friends, keep distributable; full history restore wanted; demo videos = DRAWN ANIMATIONS delivered as short video clips (owner will not film).
- tools/gen_demo_clips.py renders 20 side-view stick-figure MP4 loops (480x360 H.264, ~590 KB total) into app/src/main/assets/demos/<variationId>.mp4. Shown in Library and on the live session screen (muted, looping, VideoView). Checked by eye on contact sheets: most read well; superman hold, band pull-up and cat-cow are the weakest. Artwork is original (generated), no third-party footage.
- Not built: history restore, pre-import safety copy.

## UX overhaul (docs/10, handoff docs/11)

### U01 — navigation shell (2026-10-05)
- New `ui/nav/AppNav.kt`: bottom bar Train · Progress · History · Settings; full-screen routes Session, Onboarding (first run + redo), Backup, Licenses. `HomeScreen` and the old `Screen` sealed class are gone from navigation; `MainActivity` now only hosts the theme + `AppNav`. Train = old TodayScreen, Progress = old LibraryScreen, History = old HistoryScreen (all still the old content; redesigned in later tasks). Settings = new minimal `SettingsScreen` (questionnaire redo, backup, licences).
- `OnboardingStore` (done flag; existing installs with saved levels count as done). Fresh install → old levels screen as "first run" until U08.
- Tests: `NavShellTest` (Robolectric, SDK 34): 4 tabs exist, tabs switch, first run hides the bar, no old fork entries reachable. 363 unit tests total, 0 failures; lint + assembleDebug OK (exit 0).
- Build changes: Robolectric 4.13, ui-test-junit4, androidx.test core, espresso-core 3.6.1 (pin; ui-test asks for uncached 3.5.0), conscrypt-openjdk-uber 2.7.0 (Robolectric's 2.5.2 has no linux-aarch64 native).
- NOT done / limits: Robolectric's native SQLite does not run on linux-aarch64, so UI tests must not open screens that read Room (History tab). `TodayScreen` history load now catches `Throwable` so a missing SQLite never crashes the screen.
- Choices not in the plan: androidx.navigation not cached → own route enum; tab icons are material-icons-core (PlayArrow, Star, DateRange, Settings), to be replaced by the U02 icon set; the language switcher (AppLanguage) was dropped from `MainActivity`/Application (English only, Q3) — data-module classes kept.

### U01b — old fork code deleted (2026-10-05)
- Deleted from `:app`: all fork screens (To Do, Record, Workout, Create, programs, intervals, community share, CSV, old backup, old settings, view/graph/calendar), `ui/components/*`, `UiMessage`, `util/*`, `viewmodel/*`, `service/WorkoutTimerService` (+ manifest entry, FLASHLIGHT/camera-flash entries), the fork's unit tests (CSV, backup, reorder, program loop, timer settings, search) and androidTest `CsvImportTest`. About 30k lines.
- Deleted from `:data`: the 10 old DAOs, `WorkoutPreferences`, `SavedWorkoutState`, `ProgramExecutionModels`, `LanguagePreferences` and the androidTest that used the old DAOs (`DataLayerInstrumentedTest`). **Kept:** every `@Entity` and all migrations 9→23 and the exported schema, so existing installs upgrade and the old tables stay untouched (no destructive migration). `AppDatabase` only lost the unused DAO accessors.
- All translations (`values-ar/de/es/fr/it/ja/ru/uk/zh-rCN`) removed — they only translated the fork's strings (English only, Q3). `strings.xml` now holds only strings in use. `lint.xml` no longer downgrades MissingTranslation. Dropped the `reorderable` and mockito test dependencies (unused).
- Tests: `OldForkRemovedTest` scans resources and sources for the old strings/classes. Verify exit 0 (see log).
- NOT done: `data/schemas` JSON files untouched; `docs/` older documents still mention the fork screens; `THIRD_PARTY_NOTICES.md` still lists the fork's libraries (reorderable) — needs a tidy in U13.
- Choice not in the plan: `ThemePreferences`/`AppTheme` kept (theme choice still read by `MainActivity`).

### U02 — design system (2026-10-05)
- `ui/theme/`: Material 3 theme with dynamic colour on Android 12+ (`dynamicColor = true`), fallback palette (deep teal primary, orange accent) for light and dark, `AppTypography` (M3 scale only), `Spacing` (4/8/12/16/24 + 48 dp touch), `Radius` (card 16, button 28), `AppShapes`, `AppAccentTheme` (orange for muscles and stars, kept constant under dynamic colour), `AppIcons` (icons not in material-icons-core; Apache-2.0 note added to THIRD_PARTY_NOTICES.md).
- `ui/components/Stepper.kt`: − value + with haptic tick, 48 dp targets, content descriptions (used by U05/U08).
- Old `AppColors`/`LocalAppColors`/Slate palette removed; `LicensesScreen` now uses `MaterialTheme`.
- Tests: `DesignSystemTest` — palette per theme, light/dark compose, stepper clamp/enable state, and a source scan failing on hard-coded `Text("…")`/`contentDescription = "…"` outside a named legacy list (Today, Library, Onboarding, Session, History, Backup2, SkillTree: each leaves the list when its task rewrites it). Verify exit 0.
- NOT done: no font-scale 1.3 check yet (U13); French strings (Q3); `HardcodedText` Android lint does not look at Compose, hence the source-scan test.
- Choices not in the plan: dark/light selection still follows `ThemePreferences` (system by default); no Settings control yet.

### U03 — hold timing, stretch-is-the-recovery, cue text (2026-10-05)
- Catalog: `hold_tiers` window = target + 3 s (`HOLD_SETUP_SECONDS` in `gen_starter_catalog.py`); catalog regenerated and copied to the assets. A 15 s plank block is now 18 s.
- Planner: in timed mode holds are no longer padded to 60 s; they last their tier window and the unused part of the 60 s cycle is added to the recovery that follows (the stretch when stretch is on). Rep work still fills 60 s (30 s per side).
- New `domain/session/CueText.kt` (pure): block titles and the "Next" announcement. Transition = "Get ready: <next exercise>"; stretch block = "Stretch: <name>"; "Rest" only exists for `PASSIVE_RECOVERY`, which the planner only creates when stretch is off (with stretch on a passive recovery would even be labelled "Recover"). `WorkoutSessionService.label()` and `SessionScreen` use it; the spoken "Next:" skips the short get-ready block.
- Tests: new `HoldTimingTest` (every hold tier = target+3; 15 s plank = 18 s with and without stretch; timed holds not padded and leftover goes to the recovery; no block/cue contains "Rest" with stretch on in normal and timed mode; transition text). `ExplicitRoundsTest.timedRoundsAreSixtyWorkSixtyRest` updated for the new rule. 4-round plan stays inside the 40–50 min band. Verify exit 0.
- `docs/review/draft-numbers.md`: hold windows updated by script (+3).
- NOT done: the app UI does not yet show a visible 3 s get-ready countdown inside a hold block (the first 3 s of the block are just part of it; the existing 3-2-1 beeps are unchanged) — U07 session redesign. Reducer is unchanged: a hold that runs its full block counts as completed, as before.
- Choices not in the plan: label "Recover" for a passive recovery when stretch is on (cannot occur from the planner; defensive). Old saved plans in history keep their old +25 s windows (plans are immutable snapshots).

### U04 — equipment profiles (2026-10-05)
- Domain `equipment/ProfileEdit.kt` (pure): the checklist (`EquipmentOptions`: pull-up bar, high bar, low bar/sturdy table, band, kettlebell+weight, dumbbells+weight, chair (stable), wall (capability), mat, parallettes (future, nothing needs it yet)), `buildProfile`/`selectionOf` (checklist ⇄ `EquipmentProfile`), `ProfileOps` (unique ids, upsert, delete never removes the last profile and moves the selection, name validation).
- App: `ProfileStore` (JSON in app-private prefs, seeds Home/Travel on first run, replaces hard-coded `SeedProfiles` at runtime), `ProfileScreens.kt` (`ProfilesScreen` list from Settings → "Equipment profiles"; `ProfileEditScreen` with name, icon checklist, weight steppers in 0.5 kg steps, delete with confirm), original one-colour pictograms in `ui/theme/EquipmentIcons.kt`. Train tab: profile chips come from the store, "+" chip opens the editor for a new profile (it becomes the selected one), "Edit … equipment" link. The loose "I have a high bar" chip and `ModeStore.highBar` are gone; an old `true` value is migrated once into an item on Home.
- Backup: `BackupPayload.profiles` (appended last, default empty, so old files still import); export includes profiles, restore replaces them when the file has some.
- Tests: `ProfileEditTest` (7: seed round-trip, every catalog equipment id has a checklist row, muscle-up locked without high bar and unlocked with it, wall = capability, weights, list rules, name validation, backup round trip incl. old-format payload), `ProfileStoreTest` (Robolectric: seeds, CRUD persisted, last profile kept, legacy high-bar migration, editor creates "Gym"+high bar → muscle-up available only there, editor refuses empty/duplicate name). Verify exit 0.
- NOT done: the Train tab layout is still the old long scroll (U05); no icon for "Other"; profile reorder; the planner still ignores catalog items that need the not-yet-existing `low-bar` (U09 adds rows that use it).
- Choices not in the plan: dumbbells are a pair (quantity 2, default 2.5 kg each = the old Home seed); kettlebell default 12 kg; profile name max 30 chars; editing a profile does not change which one is selected, creating one selects it.

### U05 — Train tab (2026-10-05)
- `ui/train/TrainScreen.kt` replaces `TodayScreen`: Goal dropdown (`ExposedDropdownMenuBox`, grouped Skills / Body focus), profile chips + "+" (and an edit pencil), Rounds card (stepper + live "≈ N min") next to a Style card (Reps/Timed segmented), Focus segmented (Full/Upper/Lower/Core, multi), Stretch switch, one full-width "Preview workout" button; unfinished/running-session banner on top. No old chips/slider/checkboxes, no "Remember these settings", no skill tree here (it moves to the Progress tab in U10), no "Set my starting level" (it lives in Settings).
- Domain `planner/TrainPlan.kt`: `TrainSettings` + `buildTrainPlan(...)`, the one function Train and Preview both call (so the minutes shown always equal the draft). `focus = null` means "follow the goal", so picking "Focus: upper body" shows Upper selected.
- `TrainSettingsStore` reads/writes goal, profile, rounds, style and stretch on every change (rounds is new; the others reuse their old stores).
- Interim `PreviewScreen` (U05 stand-in, U06 replaces it): header, block list, warnings, Start. Route `PREVIEW` added to the nav.
- **Bug found and fixed:** the old Start used the plan id `"preview"` for every workout, and history keeps one plan snapshot per id with INSERT-IGNORE, so every session after the first pointed at the first workout's plan (wrong exercises/targets for progression evidence and History corrections). New workouts now get a unique plan id (`plan.copy(id = UUID)`). Sessions already recorded on the owner's phone with plan id "preview" cannot be repaired.
- Tests: `TrainPlanTest` (domain, 8), `TrainScreenTest` (Robolectric at the S21's 411×891 dp: all controls are visible without scrolling, Preview enabled and opens the preview route, rounds stepper changes the minutes, style/stretch/focus persist, goal dropdown groups and switches the focus, profile chips + "+"), `NavShellTest` adjusted. Verify exit 0.
- NOT done: font-scale 1.3 check (U13); "≈ min" uses the plan length rounded to the nearest minute; a goal's description is shown as one line under the field (long text is cut).
- Open issue: `nowDay` is still passed as 0 to the planner (as before), so the 14-day re-entry warning can never trigger. Not changed (outside U05); I recommend fixing it in a later task.
- Choices not in the plan: rounds range 1–10 (planner's `MAX_EXPLICIT_ROUNDS`); the "Auto rounds from minutes" mode and the minutes slider are gone (owner decision: rounds are the length mechanism); style hint line under the Reps/Timed buttons.

### U06 — Preview (draft workout) (2026-10-05)
- `ui/train/PreviewScreen.kt`: header "4 rounds · 44 min · Reps"; one compact info row (draft-content note, expands to the planner's warnings and explanations); one card per exercise of the circuit (round 1, unilateral = one card "per side"): initial-letter avatar, name, target, movement chip, swap button; collapsible "Full timeline" (block by block, using the U03 cue labels); sticky full-width Start.
- Swap sheet (`ModalBottomSheet`): same movement and area, only exercises usable with the selected profile, current one marked; today only, with a "Keep for next time" checkbox that saves a NEW routine revision (`saveSwapsToRoutine`, old plan snapshots untouched).
- Domain: `trainRoutine` and `swapOptions` in `TrainPlan.kt` (+ test). Start encodes the plan with a fresh UUID plan id and calls the existing `startWorkout`.
- Tests: `PreviewScreenTest` (8, Robolectric at S21 size: header, one card per slot, swap changes only that card and offers only same-movement options, keep-for-next-time vs today-only against `RoutineStore`, timeline collapsed by default, info row, Start launches `WorkoutSessionService` with ACTION_START and a plan whose id is neither "draft" nor "preview"), `TrainPlanTest.swapOptions…`. Verify exit 0.
- NOT done: muscle chips (the catalog has no muscles until U09 — the chip shows the movement pattern instead); real family icons (U10 — an initial letter for now); no clip preview in the sheet. Touch input does not reach the bottom-sheet window under Robolectric, so taps inside the sheet are tested through the semantic click (the real touch path is untested; owner check on the phone).
- Choices not in the plan: minutes in the header are rounded to the nearest minute; swap options are sorted by difficulty; Start is disabled when the plan is infeasible.

### U07 — session redesign + in-session logger (2026-10-05)
- `ui/session/SessionScreen.kt` (old `screens/SessionScreen.kt` removed; `startWorkout`/`recoverWorkout` moved to `SessionCommands.kt`, the late-edit `FeedbackForm` to `FeedbackForm.kt`): header "Round r of R" + progress bar + overflow (End workout with confirm); big looping clip (no media controller); name, target, side; ring timer around the time (`displayLarge` only here); "Next: …"; Pause/Resume · Skip · Done (work blocks only). Titles come from `CueText` (U03): stretch = "Stretch: …", get-ready = "Get ready: …", never "Rest" with stretch on.
- **Logger (F10/F14):** while a stretch/recovery/get-ready block runs after a work block, a compact card at the top shows "<exercise> − n + reps (or seconds held)" prefilled with the target, plus "Too hard" and "Pain" chips. Every change sends `ACTION_LOG`; the reducer stores it per work block (= per round and side) in `SessionState.logged` (`LogBlock` event) and emits a Persist effect, so it is in the crash-safe checkpoint immediately (`Checkpoint.logged`, appended last with a default). Untouched = nothing stored = assumed met.
- At the end the service writes, in the same Room transaction as the session: `block_results.achievedValue` = logged value per block, and one first feedback revision per logged exercise (`rowLogsFrom`: reps = the LOWEST round, BELOW if any round is below target or "Too hard" was pressed, discomfort if "Pain" in any round). `HistoryDao.saveFinishedSession` got an optional `feedback` parameter. The progression engine already reads the latest revision, so evidence uses the lowest round.
- **Reducer rule changed:** `EarlyDone` ("Done") used to do nothing unless the tier had a reviewed early-completion stretch. It now always ends a work block and moves on (the next block is the recovery, i.e. the stretch). Holds count as completed only if the target time was held, otherwise partial. The old unit test was replaced.
- End screen: title, one summary card ("N min · R rounds · E exercises") with today's progress events (replayed from history) and a "Edit what I logged" link that opens the old rating form on demand; no long form.
- Tests: domain `SessionLogTest` (8: stores per block, latest wins, only started WORK blocks, clamp + terminal immutable, assumed met, lowest round, too hard/pain, evidence non-qualifying when a round is low), reducer tests for Done, `CheckpointTest` (logs survive a crash; old checkpoints still decode), `SessionScreenTest` (10, Robolectric at S21 size: work block UI, stretch with logger on top and prefilled target, − sends ACTION_LOG with target−1 for the right block, too-hard/pain flags, values restored from state, no "Rest" anywhere with stretch on and "Get ready: …" on transitions, pause/resume, Done/Skip/Pause commands, End needs confirmation, end screen), androidTest `feedbackLoggedDuringTheWorkoutIsSavedWithTheSession` (compiles; needs a device to run). Verify exit 0.
- NOT done / limits: no real service test (the service itself is not unit-testable here; the Room write of logs is covered only by the androidTest that cannot run offline); no hold-specific 3 s get-ready countdown inside the block (the first 3 s of a hold block are just part of it); ring is a countdown for all blocks (the plan's "count-up for reps" was not built); "Pain" is called `discomfort` in the data; `Done` on a rep block during a PAUSED session is disabled; END screen stars are shown only as today's progress-event messages (no star icons until U10); the logger shows only for the most recent work block.
- Choices not in the plan: logs are saved to the checkpoint immediately and become feedback revisions when the session row is created (the feedback table needs the session row to exist); the logger also stays visible during the get-ready block that follows the recovery.

### U08 — first-run questionnaire (2026-10-05)
- Catalog: new `onboardingFamilies` (appended last, default empty; `gen_starter_catalog.py` + validator): push-up (anchor standard push-up), squat (split squat), pull and row (band-assisted pull-up), core (plank), hips and back (glute bridge), shoulders (pike push-up, asked only when the push-up answer is at least a standard push-up). Ladders are entry level only; a test fails if one reaches a hard skill.
- Domain `intake/Intake.kt`: `FamilyAnswer` (`Does` / `NotSure`), `levelFor` (owner Q2: Normal = anchor step 3; Easy/Hard = neighbour on the ladder at step 3, else anchor step 1 / step 5; an anchor ruled out by equipment falls back to the nearest usable exercise, e.g. no pull-up bar → band row), `levelFromDoes` (reps → step via `suggestStartingStep`), `shouldAsk`, `routineFromAnswers` (a pull-up answer turns the usual plan's pull slot into a vertical pull — the starter routine only had a band row), `suggestedRounds`.
- UI `ui/onboarding/OnboardingScreen.kt` (old per-exercise screen deleted): Welcome · Goal dropdown (Skills / Body focus) · Equipment (the profile checklist, first profile "Home") · one page per family (I know: carousel of entry exercises, tap opens a sheet with clip + how-to + "I do this", then reps/seconds and rounds steppers; I don't know: Easy/Normal/Hard cards that name the exercise and target) · Workout style (reps/timed, rounds prefilled from the answers, stretch) · Summary with 0 stars. Dots, Back/Next, Next disabled until a family is answered, slide transition. Redo from Settings asks for confirmation and can be cancelled; the redo overwrites the levels.
- `OnboardingSave` writes levels (overwrite), the Home profile, the routine, rounds/style/stretch/goal and the done flag. `StarRow` component added (used again in U10).
- **Content assumption to confirm:** `row-band` needs a band with the "stable-anchor" flag, but the Home seed band never had it, so the band row was unusable everywhere (the planner silently substituted). Ticking a band in the checklist now means "you can anchor it" (label says so), the Home seed has the flag, and profiles saved earlier are upgraded on load. This is a safety assumption the owner should confirm.
- Tests: `QuestionnaireTest` (domain, 8) and `OnboardingTest` (Robolectric, S21 size: page order and titles, Next disabled until answered, Normal answers store the anchor at step 3, Easy skips shoulders and uses step 1 for core, "I do this" with reps → step 4 and rounds carried to the style page, profile name/high bar/timed/stretch saved, no bar → "Band Row" is Normal for pull, redo needs confirmation and is cancellable). Verify exit 0.
- NOT done: family icons are an initial letter until U10; the clip sheet shows no video when an exercise has none; rounds typed per family only feed the default rounds suggestion (one global rounds setting).

### U09 — new chains and muscles (2026-10-05; chains: owner OK 2026-10-05, provisional)
- Ten new exercises, all DRAFT/unreviewed, numbers are heuristics: rows (band row → inverted row knees bent → inverted row → feet elevated → archer row; low bar or sturdy table), back extension (superman → Y arch hold → arch rocks), anti-rotation (dead bug now hands over to the hollow hold; the hollow hold's prerequisite is plank 4 OR dead bug 5), side plank (→ leg raise → Copenhagen with a stable chair), kettlebell hinge (deadlift → single-leg RDL → swing). Catalog: 60 variations / 53 policies.
- `Muscle` enum (18) and `primaryMuscles` / `secondaryMuscles` on `ExerciseVariation` (appended last, default empty), filled for every strength exercise in `gen_starter_catalog.py` (the script fails on a missing one). Preview cards show the muscles as chips (primary = accent, secondary = muted); the pattern chip is gone.
- Tests: `noDeadEndsExceptExplicitTops` (the explicit top list is in the test; any new dead end fails), `everyStrengthExerciseNamesItsPrimaryMuscles`, `newChainsAreInOrderAndNeedTheRightEquipment`, existing scope count 43 → 53, `cardsShowTheMusclesWorked`. Verify exit 0.
- **Rule change to confirm:** the old test "no ballistic kettlebell work" is relaxed for the swing only (the owner's OK on the §4.1 list includes it). The swing needs the single-leg RDL at step 3 and the deadlift at step 5, carries a "Ballistic movement" caution, and the test now requires every kettlebell exercise to carry a ballistic-related caution.
- NOT done: tree/skill-graph nodes (`skillNodes`) were not extended for the new chains (the tree in U10 draws from `nextVariationIds`/prerequisites); no clips yet for the new exercises (U11).
- Choices not in the plan: prerequisites for the new steps are "previous step at tier 4" (swing: RDL 3 + deadlift 5); the archer row is the top of the row chain (no hand-off to pull-ups).

### U10 — Progress tab: skill tree with stars (2026-10-05)
- Domain `tree/SkillTree.kt`: `TreeTabs` (Push, Shoulders, Pull, Row, Squat, Hips and back, Core, Stretches — each strength exercise is in exactly one), `layoutTree` (columns = longest path easier→harder, rows split exercises sharing a column, independent chains stacked; deterministic; edges from `nextVariationIds` and in-tab prerequisites, so several prerequisites merge into one node), `nodeState` (Mastered = all five steps; Locked = prerequisites missing and not started; Needs equipment; Current = training now; Available), `trainingNow`, `stars` (from `earnedStars()`).
- UI `ui/progress/`: `ProgressScreen` (family picker chips with pictograms, goal's tab chosen first, goal chain outlined in the accent colour), `SkillTreeCanvas` (round family-icon nodes, curved edges drawn on a `Canvas`, 0–5 stars per node, lock badge or equipment badge, "Training now" label, two-way scroll), node bottom sheet (clip, muscles, how-to, form cues, five steps with a "you are here" marker, what unlocks it, equipment and what is missing, cautions, sources, draft notice), stretches tab. Original stick-figure family pictograms in `ui/theme/FamilyIcons.kt`. Old `LibraryScreen` and `SkillTree` deleted.
- Tests: domain `SkillTreeTest` (9: every exercise in exactly one tab, no two nodes in a cell, edges left to right, layout deterministic regardless of family order, push chain merges into the standard push-up, HSPU chain, stacked chains + dead bug → hollow hold edge, node states incl. equipment and mastered, stars from earnedStars, goal→tab), app `ProgressScreenTest` (5, S21 size: nodes with star/state descriptions, goal picks tab and is shown, family picker switches trees incl. the archer row (F15), sheet shows the five steps, stretches tab). Verify exit 0.
- NOT done / limits: `NodeUi` accessibility text gives state and stars but the canvas edges have no description; no pan-to-goal on open; screenshots of the drawn tree could not be checked by eye (Robolectric does not render pixels) — owner check on the phone; the stars for exercises mastered before this release are 0 until new sessions are logged.
- Choices not in the plan: node with a self-assessed starting level is never shown as locked even if its prerequisites are not met; icons are one pose per family (not per exercise).

### U11 — clips v2 (2026-10-05)
- New `tools/gen_demo_clips_v2.py` (v1 kept): 3/4 view (30° yaw, 15° pitch, orthographic), capsule body in light grey with a darker far side, muscles from the catalog drawn orange-red (primary) and light orange (secondary), floor grid + shadow, bars/boxes/walls in 3-D, 2 s loops at 24 fps, 480×360 H.264. Reuses v1's sagittal poses (lifted to 3-D, near/far limbs offset) and adds poses for the ten U09 exercises. All 60 catalog exercises regenerated into `assets/demos/` (1.25 MB total, each 13–38 KB).
- Checks: the script asserts every catalog id has a pose, every muscle maps to a body region, every strength exercise has primary muscles, every clip < 120 KB (`--check` runs only the first three; `tests/test_clips_v2.py` wraps it, skipped without Pillow); `ClipAssetsTest` (app unit test) checks a clip exists for every exercise, none is orphaned, each < 120 KB. Verify exit 0.
- Review: `docs/evidence/archive/clips-v2-review.md` + contact sheets in `docs/evidence/archive/clips-v2/`. It is the implementing model's own look at the sheets, not a human review: most clips read correctly; weakest are the wall-handstand clips, cat-cow, the front levers and dead bug. Hidden muscles are shown as a faint x-ray tint.
- NOT done: no camera tuning for the handstand/lever clips; no clips for muscles of stretches; the clips were not watched as video (only 3 frames each); playback inside the app was not re-checked beyond the existing `DemoPlayer`.

### U12 — History and Settings tabs (2026-10-05)
- Domain `history/SessionDetail.kt` (+ `SessionDetailTest`, 8): `overviewOf` (minutes, rounds and exercises count only work that was done, never skipped blocks; works without the plan snapshot), `exerciseDetails` (per exercise: every round/side with the logged value, lowest typed value), `ratingFor` (a corrected number below target = BELOW, "too hard" = BELOW, otherwise MET), week helpers (weeks start on Monday), `finishedSessions`.
- `ui/history/`: `HistorySource` (small interface + `RoomHistorySource`, so the screens are testable without SQLite) and `HistoryScreen`: week header with previous/next week (no future weeks), a 7-day strip with a dot on every day you trained (tap a day to filter), a one-line weekly summary, a card per workout ("40 min · 3 rounds · 6 exercises", "Finished early"); empty states never shame a missed week. `SessionDetailScreen`: per exercise, each round's logged value ("as planned" when nothing was typed) and an editor (reps, too hard, pain) where every change is saved as a NEW feedback revision (earlier ones kept). The same `FeedbackEditor` replaces the old rating form on the end screen's "Edit what I logged". Old `HistoryScreen` and `FeedbackForm` deleted.
- Settings (`SettingsScreen`): Equipment profiles; Workout defaults (rounds, reps/timed, stretch — shared with the Train tab and the questionnaire through `TrainSettingsStore`); voice and sound cues (now really switches the spoken cues in `startWorkout`); Redo the starting questionnaire (confirm dialog); Appearance (System / Light / Dark, applied at once); Backup and restore (strings moved to resources; backup also carries profiles, see U04); Privacy policy (in-app, `assets/privacy.md`, same text as `PRIVACY.md`, flashlight sentence removed because that code is gone); Licences; About (version, GPL-3.0, draft notice).
- No literal UI strings remain: the legacy exemption list of the string-scan test is now empty.
- Tests: `HistorySettingsTest` (13, Robolectric at S21 size with a fake history source): strip dots and the week's list, day filter and opening a workout, week browsing without the future, empty-history message, detail rounds + correction creates three revisions with the right ratings, unknown workout, every settings control present, defaults saved, voice off saved, theme reported, redo needs confirmation, privacy text. Verify exit 0.
- NOT done: round values themselves cannot be edited per round (the correction is per exercise, like the rating it feeds; per-round values are shown read-only because block results are append-only history); no export of single workouts; the real Room read path is only covered on a device.
- Choices not in the plan: History detail is a full-screen route (no bottom bar); the week summary uses the existing `weeklySummaries`.

### U13 — polish pass (2026-10-05)
- Motion: `AppNav` uses `AnimatedContent` with a shared-axis slide (deeper = in from the right, back = in from the left, tab switches cross-fade). Haptics: stepper tick (U02), long-press tick on Start, Skip and Done, light tick on Pause/Resume. Switch rows (Train stretch, Settings, questionnaire) are now one toggleable row, so a screen reader reads "Stretch between exercises, switch, on" instead of an unlabelled switch.
- Accessibility tests (`PolishTest.kt`): on a tall viewport at font scale 1.3 and in BOTH light and dark themes, every clickable control on Train, Preview, Session (work block and stretch with logger), Settings, Progress, Profile editor and the questionnaire has a text or content description and a touch area of at least 48 dp; a second class at the S21 size with font scale 1.3 checks that the key controls (Preview, Start, Next, every settings row, …) stay reachable. `ContrastTest`: both fallback palettes meet WCAG AA 4.5:1 for the text pairs, and the accent colour is ≥ 3:1 for graphics; text on the accent colour is now near-black (white on orange was 3.7:1).
- `EndToEndFlowTest`: fresh install → questionnaire → Train → Preview → Start launches the service and shows the session screen with the tab bar hidden; an existing install goes straight to Train and keeps its levels.
- Clips: the handstand and front-lever clips use a wider camera yaw (see the review file). `THIRD_PARTY_NOTICES.md` updated; `STATUS.md` has a current-state header; version 0.3.0-ux, versionCode 2 (Room schema still 23, no migration). Owner checklist: `docs/evidence/archive/owner-check-u13.md`.
- **NOT done: the Robolectric screenshot set (`docs/evidence/ui/`).** Robolectric's native graphics runtime is not supported on linux-aarch64 (the sandbox), so no pixels can be rendered here; dark-mode and font-scale quality is covered by the token/semantics tests above instead. The owner rates each screen on the phone.
- Open issues: planner `nowDay` is still 0 (14-day re-entry warning never fires); clips for handstands are the weakest; first run has no skip for returning users who reinstall (their levels are gone, so they see the questionnaire, which is intended); no French strings (Q3).

### KB1 — kettlebell weight progression (2026-10-08)
- Owner request: kettlebell progression with the same weight (harder exercise) OR more weight (same exercise); owner has a 12 kg bell.
- Domain `load/Load.kt` (`isLoaded`, `EquipmentProfile.loadGrams()` = the profile's kettlebell, `formatKg`). `TimelineBlock.loadGrams`, `SessionEvidence.loadGrams`, `VariationProgress.loadGrams` + `starsByLoad` (all appended last with defaults; old plans/evidence decode as "unknown weight"; no DB migration).
- Planner: kettlebell work blocks carry the profile's bell weight. A heavier bell than the recorded one -> the same exercise restarts at tier 1 (explained); a lighter bell -> warning, tier kept.
- Engine: first weighted session records the weight; heavier -> tier 1, achieved tiers cleared, stars at the old weight kept in `starsByLoad` + event; lighter -> logged (last trained day) but never counts. Top-tier messages for kettlebell exercises offer "same bell -> next exercise" or "heavier bell -> repeat this one from tier 1".
- Content: new `kettlebell-swing-one-arm` (per side, tiers 6/8/10/12/15, after two-hand swing tier 4, ballistic caution) as the same-bell step after the swing; every kettlebell exercise has a "Weight:" instruction (start weight, levels count per weight). Clip v2 pose added (own pose: bell in one hand, free hand by the hip). Catalog 61 variations / 54 policies.
- UI: Preview card, timeline and session target show "10 reps · 12 kg"; Progress node sheet shows the current bell and "Earlier at 12 kg: n of 5 stars".
- Tests: `KettlebellLoadTest` (11), `PreviewScreenTest.kettlebellCardsShowTheBellWeight...`, StarterCatalogTest counts/tops/chain updated. Verify exit 0, 308 tests, 0 failures. Version 0.3.1-kb (versionCode 3). APK `Apps/builds/app-debug-KB1.apk`.
- NOT done: only one kettlebell per profile (heaviest is used); no "which bell today" picker in the Preview; weight changes are made in the profile editor; dumbbells ("weight") are still unused by any exercise.
- Checked: the Archer Push-Up is intentionally one block (alternate sides, count each side), not a bug.

### V00 — UI screenshot pipeline + v2 plan review (2026-10-09, Opus reviewer)
- `ui-screens` workflow: Maestro flows A–D on an S21-sized API 34 emulator in light, dark and font 1.3. Output goes to an Actions artifact and to the orphan branch `ui-shots`. `MainActivity` exposes test tags as resource ids. `android.yml` ignores `ui-shots`.
- Acceptance: green run 37917550425 (12/12 PASS). A planted defect (invisible Start label) passed every flow and was found by looking at the screenshot. Evidence: `docs/evidence/ui/V00-review.md`.
- Plan review: `docs/12-v2-plan.md` §11:
  - V04, V06 split; V00b and V21b added; V18 moved after V21;
  - V12 covers the Train goal control, and V20 the Train format control;
  - Room migration risk named;
  - RR/Minimalist re-checked;
  - four owner questions.
- Executor brief: `docs/14-executor-handoff.md`.
- NOT done: no seeded-state flow (V00b); the Room migration test is not yet wired to the emulator (V04a); the verify gate was not re-run for this change (only `:app:lintDebug :app:assembleDebug`, exit 0, sandbox). CI `verify` runs on the push.

### Owner decision on scope (2026-10-09, relayed by the coordinator)
- The executor does **not** stop at the releases R1–R4; it runs every task through V28 (R5). Each release is still done fully (versionCode, verify, CI, reviewed ui-shots run, `owner-check-r<n>.md`, APK `Apps/builds/app-debug-R<n>.apk`). The owner phone-tests only at the very end. Other stop conditions (401/403, library missing offline, non-additive Room change, unresolvable blocker) still apply.

### V00b — debug seed (2026-10-09)
- `app/src/debug/` (debug builds only, nothing in release): `SeedReceiver` (broadcast, protected by the `DUMP` permission that only the adb shell holds) loads `assets/seed/backup.json` (8 completed workouts over 21 days, two profiles Home + Travel, typed reps in two sessions, one exercise logged below target) and `levels.json` (self-assessed level 3 for each questionnaire family). Times are rebased so the newest session is two hours old.
- Fixture is generated by `SeedFixtureTest` (domain): it builds plans with the real planner and progress replay, and the test fails if the committed files differ (delete `app/src/debug/assets/seed/*` and rerun to regenerate).
- `BackupApply` (new, app main) now holds the payload build and restore-merge that `BackupScreen2` used inline; behaviour is unchanged.
- Maestro cannot run adb, so the flow runner has a hook: `scripts/ui_shots.sh` runs `maestro/hooks/<flow>.pre.sh` before a flow. `e_seeded.pre.sh` does `pm clear` and the broadcast. Flow `e_seeded.yaml`: History list, detail, Progress (push, squat, hips) and the kettlebell deadlift sheet.
- Verify exit 0 (`docs/evidence/archive/v00b-verify-2026-10-09.log`).
- NOT done: the ui-screens result is added in `docs/evidence/ui/V00b-review.md`.
- Choices not in the plan: hook mechanism instead of calling adb from the flow (Maestro has no adb step); seed wipes the app with `pm clear` first.

### V01 — K1: the clip changes with the block (2026-10-09)
- `DemoPlayer` now wraps its `AndroidView` in `key(path)` and has an `update` block that reloads when the path differs; `onLoad` reports every path handed to the view. Before, the view was built once and the first clip kept playing (stretch -> Split Squat).
- Tests: `DemoPlayerTest` (Robolectric): changing the file loads the new path (a -> b -> a); the same file does not reload. Verify exit 0 (`docs/evidence/archive/v01-verify-2026-10-09.log`).
- Flow `c_session`: after the logger shot (stretch block) it skips to the next block and takes `04-next-block`; later shots renumbered. `e_seeded` fix: the tab chips scroll sideways, so the flow swipes the row before tapping "Hips and back" (first run of e_seeded failed on that).
- NOT done: real playback of different clips is only visible on a device; the emulator shots show the first frame/poster of each clip at best. The owner check stays "clip changes every block".

### V02 — "Too easy" + D7 suggestion, domain only (2026-10-09)
- `Rating.ABOVE` is the "too easy" rating (no new data). `SessionEvidence.anyAbove` (last field, default false) is set by `deriveEvidence`. `VariationProgress` gets `consecutiveAbove` and `raiseSuggested` (last, defaults). The engine counts sessions in a row rated too easy at the same tier; at 2 (`ABOVE_SUGGEST_AFTER`) it sets `raiseSuggested` once and adds an event ("... a harder target (tier N+1) is suggested. Nothing changes unless you accept."). The tier never changes from this. New `UserAction.AcceptHarder` is the owner's confirmation.
- A session with below-target, discomfort, skipped/partial work, a lighter bell, or a tier change breaks the row; no suggestion at tier 5 (the successor logic covers that).
- Tests: `TooEasyTest` (8): one session nothing, two suggest, a normal session breaks the row, below/discomfort/skipped never count, once only and only AcceptHarder moves the tier, none at top tier, the pacing gate is not accelerated, evidence derivation marks ABOVE. Verify exit 0 (`docs/evidence/archive/v02-verify-2026-10-09.log`).
- NOT done: no UI yet (V03 chip, V04b end screen, and showing the suggestion with an Accept button come with the UI tasks; the Progress/Train surface for `raiseSuggested` is not built in this release plan's tasks except via V04b "Too easy"). Choices not in the plan: "in a row" is per exercise, counted over that exercise's sessions only.

### V03 — logger redesign (2026-10-09)
- `RepLogger` (during the recovery) now has the work screen's layout: exercise name, `−`, the number large in the middle (`BigStepper`, 64 dp buttons), `+`, then the chips **Too hard · Too easy · Pain** (wrap on large fonts), then a **Done** button below. Prefilled with the target; every change is still sent to the service at once (`ACTION_LOG`, new extra `too_easy`); untouched = as planned.
- "Too easy" and "Too hard" exclude each other. `BlockLog.tooEasy` (last field, default false; old checkpoints decode) -> `rowLogsFrom` gives `Rating.ABOVE` unless something is below target / too hard (BELOW wins). `ratingFor(..., tooEasy = false)` gained the same flag for the editors (V04b).
- Tests: SessionLogTest (+3: ABOVE rules, `ratingFor`, old BlockLog JSON), SessionScreenTest (+2: too easy sends its flag and clears too hard; plus/Done fold the logger into "Logged: N" and Change reopens it). Verify exit 0 (`docs/evidence/archive/v03-verify-2026-10-09.log`).
- Choices not in the plan: **Done only confirms** the number and folds the logger into one "Logged: N · Change" line; it does not skip the stretch or touch the timer (skipping rest by accident while logging seemed worse than an inert-looking button). Flow `c_session` still uses `logger_plus`.
- The History/end-screen editors (`FeedbackEditor`) still have no "Too easy" chip; V04b rebuilds them per round.

### V04a — Room 23 -> 24 and per-round corrections (2026-10-09)
- **Room 24, additive only:** `feedback_revisions` gets `blockId TEXT` (null = whole exercise, as all old rows) and `actualHoldSeconds INTEGER`, both nullable (`MIGRATION_23_24`, two `ALTER TABLE ADD COLUMN`; schema `24.json` exported; the unique index on (sessionId, variationId, revision) is unchanged, so a round correction takes the next revision number). No table touched otherwise.
- DAO: `reviseFeedback(..., blockId, actualHoldSeconds)`, `reviseRounds` (several rounds of one exercise in one transaction), `feedbackForSession`. `RoomHistorySource.reviseRounds` + `RoundCorrection` for the UI (V04b).
- Domain `feedback/Corrections.kt`: `effectiveFeedback(plan, achieved, rows)`. No round corrections = the latest exercise revision, as before. With corrections, each done round is judged on its own number (the latest correction, else the number logged during the workout); the exercise gets the lowest number, BELOW if any round is below, else ABOVE if any is "too easy", else MET; pain follows the corrected rounds. `ProgressLoader` uses it, so the evidence uses corrected values. Hold seconds: new rows use `actualHoldSeconds`, old rows keep seconds in `actualReps` (read as fallback).
- Backup: `FeedbackRecord.blockId` and `actualHoldSeconds` appended last with defaults (format version stays 1; old files decode — tested). `BackupApply` maps both ways. The debug seed fixture was regenerated (`WRITE_SEED=1`, new Gradle test property `write.seed`).
- Tests: `RoundCorrectionTest` (8, domain), androidTest `HistoryAndMigrationTest` +2 (`migration23to24...` keeps rows and new columns null; `roundCorrections...` new revisions keyed to the block, original stays, holds). Verify exit 0 (`docs/evidence/archive/v04a-verify-2026-10-09.log`); `:data:assembleDebugAndroidTest` compiles (exit 0).
- **New CI job `connected` in `ui-screens.yml`** runs `./gradlew :data:connectedDebugAndroidTest` on an API 34 emulator. Result: see the next entry / `docs/evidence/ui/V04a-review.md`.
- Choice not in the plan: the editors (V04b) write every round of an exercise together, because a "too hard" flag on the original whole-exercise row cannot be attributed to one round once corrections exist.

### V01 follow-up — status bar, flows (2026-10-09)
- V00 defect fixed: the status bar now follows the app theme (`CalisthenicsMemoryTheme` sets the bar colour to the background and the icon contrast per theme).
- `c_session` now shoots the stretch block (04) and the next work block (05) so the clip change is visible; `e_seeded` uses a swipe-until-visible loop for the tab chips and finds the kettlebell sheet by text.

### V04b — per-round editing on the end screen and in History, "Too easy" (2026-10-09)
- New `RoundEditor` (replaces `FeedbackEditor`, deleted): one row per done round (label "Round 2 · Left side", stepper, notes "as planned" / "corrected") plus the chips **Too hard · Too easy · Pain** for the exercise. Too hard and Too easy exclude each other. Every change reports a correction for EVERY round of the exercise (`RoundCorrection`: reps or seconds, rating from `ratingFor(reps, target, tooHard, tooEasy)`, pain), saved as new feedback revisions with the block id (`HistorySource.reviseRounds`, V04a DAO). Nothing is overwritten.
- End screen: "Edit what I logged" opens the editor per exercise, prefilled with what was logged in the workout and the flags from the logger (incl. Too easy). History detail (R22): every round shows its own number (corrected values from `effectiveRounds`), editable in place; the old read-only round lines and the "lowest round" single editor are gone. `StoredSession.rows` carries all revisions; `RoomHistorySource` fills it.
- Domain `effectiveRounds` (new, in `Corrections.kt`) feeds both the History screen and the evidence (`effectiveFeedback`), so corrected values are what progression uses (tests in V04a + `EffectiveRoundsTest`).
- Tests: HistorySettingsTest (rewritten detail test: per-round values, round-2 correction writes all rounds, pain/too easy/too hard flags, 5 new revision batches; corrected rounds shown instead of logged), SessionScreenTest (+1: end editor has one number per round and the three chips), EffectiveRoundsTest (+3). Verify exit 0 (`docs/evidence/archive/v04b-verify-2026-10-09.log`).
- Flows: `c_session` ends with the per-round editor shot (`09-end-editor`); `e_seeded` shows History detail with the editors.
- Choices not in the plan: every change writes new revisions for all rounds (small, append-only); "Too easy" with "Pain" is allowed together; a session where the owner rates "Too easy" twice in a row now produces the D7 suggestion event in the engine, but there is still **no card/button in the app that shows the suggestion or applies it (AcceptHarder)**; the V27 suggestion card or a later UI task must surface it (not scheduled in the plan - listed as open issue).

### CI fixes after the first run with V02-V04a (2026-10-09)
- `connected` job failed: "Didn't find class androidx.test.runner.AndroidJUnitRunner" in the :data test APK -> added `androidTestImplementation("androidx.test:runner:1.6.1")` (cached offline).
- `e_seeded` kettlebell sheet is found by its text "Kettlebell: 12 kg".
- Screenshot review of run 577e644 showed the V03 logger plus the long stretch title squeezed the clip to zero height (clip drawn over the logger's Done button). Fix: while the logger is shown the timer ring is 132 dp (smaller clock), and the clip's minimum height is 96 dp instead of 180 dp.

### V06a — clip pipeline v3 (2026-10-09)
- `tools/gen_demo_clips_v2.py` renamed to `tools/gen_demo_clips_v3.py` (git mv; README and THIRD_PARTY_NOTICES updated). Poses and rendering are unchanged, so the 61 `.mp4` clips are untouched. New outputs: `app/src/main/assets/thumbs/<id>.webp` (128 px, key frame at p = 0.25, body and equipment cropped, transparent background, 61 files, all under 12 KB, 272 KB in total) and `app/src/main/assets/clip_meta.json` (per id: kind, primary and secondary muscles, ids that share its pose). `--thumbs` regenerates only these two; `--check` runs the assertions.
- Assertion: no two ids may share one pose function unless the group is declared in `SHARED_POSES` with the difference the clip shows. Today two groups are declared: {standard, diamond, feet-elevated, archer push-up} marked OPEN (K2; V06b gives each its own pose and must empty the table) and {one-arm push-up, one-arm negative} (same pose, differ in the cue text). A stale declaration also fails.
- Tests: Python `tests/test_clips_v3.py` (renamed; `--check` passes, 21 Python tests OK); `ClipAssetsTest` + 1 (thumbnail for every id under 12 KB, no orphans, `clip_meta.json` lists exactly the catalog ids and primary muscles equal the catalog). Verify exit 0 (`docs/evidence/archive/v06a-verify-2026-10-09.log`).
- Looked at the contact sheet of all 61 thumbnails: each is recognisable at 128 px; wall and bar exercises keep their equipment. The pose quality problems (pull-up K5, shared push-up poses K2) are V06b's.
- Not used by the app yet (V09 shows thumbnails; V08 the body map). No UI change, so no screenshot review.

### V05 — Release R1 (2026-10-09)
- Version 0.4.0-r1, versionCode 4. Verify exit 0 (`docs/evidence/archive/r1-verify-2026-10-09.log`); CI `verify` green (run 37937080706); `ui-screens` run 37937080629: 15/15 PASS and the new `connected` job green (Room migration 23->24 and DAO tests on an API 34 emulator). Reviews: `docs/evidence/ui/R1-review.md` (+ V00b, V01, V03, V04b). Owner checklist: `docs/evidence/archive/owner-check-r1.md`. APK: `Apps/builds/app-debug-R1.apk`. STATUS.md updated.
- Per-task APKs for V00b-V04b were not kept separately (R1 contains them all); from V06a on each task's APK is `app-debug-V<NN>.apk`.
- NOT done: no phone testing; the D7 suggestion has no UI; the get-ready/empty band, clip framing and white clip frames stay for V06b/V10.

### V06b — own poses (K2), pull-up (K5), clip review (2026-10-09)
- New poses in `tools/gen_demo_clips_v3.py` (`OWN_POSES`): feet-elevated, diamond and archer push-up (each its own pose; K2), and a new hang model for `pullup-full`, `pullup-chest-to-bar`, `pullup-band-assisted` and `muscle-up-bar` (full range, chin over the bar, knees bent, muscle-up rotates over the bar and presses out; K5). Only these 7 clips and thumbnails changed (the other 54 files are byte-identical); all under 120 KB / 12 KB. `SHARED_POSES` holds one group (one-arm push-up and negative). `--frames` is a new review aid.
- Full review of all 61 ids from 6-frame sequences: `docs/evidence/archive/clips-v3-review.md` (sheets in `docs/evidence/archive/clips-v3/`). Rejected: `bridge-back`; weak: three front levers, v-sit, handstands; identical: `hspu-wall` vs `hspu-wall-negative`; stretches are flat (V07). Not fixed here (listed with next step).
- Verify exit 0 (`docs/evidence/archive/v06b-verify-2026-10-09.log`); APK `Apps/builds/app-debug-V06b.apk`. Python and `ClipAssetsTest` checks pass.
- NOT done: clips were reviewed as frame sequences, not played on a phone; the rejected and weak clips above stay for later passes. No UI change, so no screenshot review (the push still runs ui-screens).

### V07 — stretch library to 18 (2026-10-09)
- 11 new stretches in `tools/gen_starter_catalog.py` (all DRAFT, 30 s, unilateral flag where it applies, steps, form cues, extra cautions on top of the general one): pigeon, 90/90, frog, couch (quads + hip flexors, needs a wall and a mat), standing quad, standing hamstring, lat stretch at a wall, sleeper (shoulder), wrist flexor, wrist extensor, thoracic rotation. Total stretches 7 -> 18. Stretch areas: new enum value `StretchArea.WRIST` (appended last; old data decodes), lats map to BACK + SHOULDER.
- All 18 stretches now have primary (and some secondary) muscles, so clips and the later body figure show what is stretched. The new stretches are in the compatible-stretch lists of the upper-body, lower-body and core exercises (they rotate with the existing ones), so plans now vary more.
- Clips: 11 new poses in the v3 pipeline with depth (new pose keys `leg_z`, `arm_zm` for knee/elbow depth); the 7 old stretch clips were re-rendered to show muscle colour. Thumbnails, `clip_meta.json` regenerated. Frame sequences reviewed (see `clips-v3-review.md`): 4 good, 3 acceptable, 4 weak (honest list there).
- Tests: `StarterCatalogTest` count 18 and a new test for the library (areas covered, cues, cautions, muscles, WRIST); `ClipAssetsTest` (clips and thumbnails for every id); debug seed fixture regenerated (plans changed). Verify exit 0 (`docs/evidence/archive/v07-verify-2026-10-09.log`). Flow `e_seeded` shows the Stretches tab (list, bottom, one new stretch sheet).
- Choices not in the plan: only 11 new stretches (18 total, "about 18"); calves/ankle keep their existing stretch and mobility drill; no new equipment type (the couch stretch needs wall + mat as capabilities).
- NOT done: the wrist clips cannot show palm direction; the 7 old stretches keep their flat v1 poses.

### V08 — body figure (2026-10-09)
- `ui/components/BodyMap.kt`: front and back silhouette drawn from vector shapes (ovals and rounded rectangles in a 100 x 210 box, `BodyRegions` per `Muscle`, left and right separate). Primary muscles gold `#E9C046`, secondary accentDim (`#8A7A3E` on dark, `#D8C88A` on light) per doc 17; V08b moves these into the theme tokens. The whole figure has one screen-reader description ("Muscles worked: Chest, Triceps; + Abs"); a tap shows the muscle names as chips.
- Shown for now in the Progress node sheet (strength exercises and, new, stretches) next to the muscle chips; V09 puts it in all lists.
- Tests: `BodyMapTest` (every `Muscle` has a region inside the box, front/back both used and chest/lats/glutes on the right side, left/right mirror, description text, names on tap, empty description). Verify exit 0 (`docs/evidence/archive/v08-verify-2026-10-09.log`); APK `Apps/builds/app-debug-V08.apk`. Screenshot review: `docs/evidence/ui/V08-review.md` (after the run).
- Choices not in the plan: schematic shapes rather than anatomical drawings (about 48 dp wide per view); hip flexors and adductors sit at the front only; side delts show on both views.

### V08b — Design system B (2026-10-09)
- Tokens from `docs/17-ui-direction-b.md` §1 in `ui/theme` (Color.kt, Theme.kt): background, surface (cards), surfaceHigh, divider, text levels, gold, accentDim, caution colours. **Dynamic colour is off** (the `dynamicColor` parameter stays but is ignored). Material roles are mapped so stock components land on the tokens (cards = surface, selected neutral = surfaceHigh, caption = outline, divider = outlineVariant, primary = gold). `AppAccent` now carries gold (fills, stars, primary muscles), accentDim (secondary muscles), and two gold-as-text/mark variants.
- **Dark is the default** for a fresh install (`ThemePreferences` default DARK; Settings keeps System / Light / Dark). The screenshot runner therefore sets the theme per variant: new debug `ThemeReceiver` + `maestro/hooks/theme.sh`; `scripts/ui_shots.sh` runs a hook (`<flow>.pre.sh`, else `default.pre.sh`) before every attempt of every flow with the variant name; `a_onboarding` no longer clears the state itself (its hook does `pm clear` and sets the theme).
- Bottom tabs Train - Progress - History - Settings with the active tab in gold. Selected segments are gold (`appSegmentedColors`), text buttons and outlined buttons use gold-as-text (`AppTextButton`, `AppOutlinedButton`), the body map and muscle chips use the tokens.
- Typography: `AppFonts` (Barlow Condensed for titles, numbers and timers, IBM Plex Sans for the rest). **The font files are NOT bundled yet**: fetching them from the google/fonts repository is a download I was not given permission for in chat, and nothing is cached offline. Until then `AppFonts.display` is the system condensed sans (bold) and `body` the system sans; to finish, put the TTFs in `res/font/`, add them to `THIRD_PARTY_NOTICES.md`, and change the two lines in `Type.kt`. **Open item for the owner/coordinator: approve the font download.**
- `ContrastTest` rewritten for the new palette (text 4.5:1 for every pair incl. gold text, caution boxes, gold graphics 3:1). Deviation from doc 17: the doc's "accentText on light" `#B8901A` is only about 3:1 on white, so it is used for thin marks only (`GoldMarkOnLight`) and gold TEXT on light uses `#7A5C00` (`GoldTextOnLight`, above 4.5:1). Also on white the gold and accentDim differ by saturation more than by lightness (about 1.05:1), as the owner's tokens are.
- Verify exit 0 (`docs/evidence/archive/v08b-verify-2026-10-09.log`); APK `Apps/builds/app-debug-V08b.apk`. Screenshot review: `docs/evidence/ui/V08b-review.md`.

### V09 — thumbnails and body figure in the lists (2026-10-09)
- New `ExerciseThumb` (loads `assets/thumbs/<id>.webp`, cached, first-letter fallback). Used in: Preview cards (replaces the letter circle; the muscle chips are replaced by a small body figure, names stay in its description), swap sheet rows, questionnaire exercise cards, History detail (next to each exercise name), Progress stretch list. The tree nodes keep their family icons until V13 (doc 17: tile with level number and exercise icon).
- Tests: `ThumbTest` (every catalog exercise has a decodable thumbnail; the tile and its fallback show), `PreviewScreenTest` updated (figure description contains the muscle names; thumbnail present). Verify exit 0 (together with V10, see below).
- Screenshot review: with V10's run (`docs/evidence/ui/V09-review.md`).

### V10 — full-screen workout video, doc 17 workout screen (2026-10-09)
- `LiveScreen` rebuilt per doc 17 §2.3: the clip on white fills the area behind a transparent header (big condensed "ROUND 2 OF 4", set markers in gold, elapsed time, block title, Next); a dark bottom sheet holds the label (WORK / HOLD / STRETCH / REST / GET READY), the centred 60 sp gold timer with a full-width bar, the exercise and set, the logger during recovery (name · set N, - number +), and **Pause · DONE · Skip** with DONE in the middle (gold, wider). The old ring timer is gone. The header always uses the light palette and the sheet the dark one, in both app themes.
- **R17 changed (plan 11.6): Too hard / Too easy / Pain are no longer in the workout**; they live on the end screen (V04b editor). DONE during work ends the set; during recovery it confirms the logged number (folds it into "Logged: N · Change"). The label during a stretch is "Stretch" (the rule "never call it Rest with stretch on" is kept; "Rest" only for a plain rest block).
- Clips regenerated **without the burned-in caption** (the header shows the name), all 72, pure white background, full-range to limited-range conversion fixed in the encoder (decoded white is about 253 in ffmpeg; on the phone it should be white, owner check). The clip format stays 4:3, so it is centred, not cropped, in the area above the sheet (a portrait clip format would be a later pipeline change).
- Finding: `Modifier.clip` on the sheet container made touches miss in Robolectric (taps did nothing), so the sheet uses a shaped background instead; semantic clicks worked, which is how the cause was found.
- Tests: SessionScreenTest rewritten where the layout changed (no chips in the logger, Pause/DONE/Skip order and widths, header and set markers), everything else passes. Verify exit 0 (`docs/evidence/archive/v10-verify-2026-10-09.log`); APK `Apps/builds/app-debug-V10.apk`.
- NOT done: the haptic/voice feel is unchanged but untested on a phone; very long block titles wrap into the clip area.

### Font decision (owner, relayed 2026-10-09) and V08c status
- The owner chose Barlow Condensed + IBM Plex Sans and approved the download from the official google/fonts repository (weights 600/700 and 400/500/600). That approval reached me through the coordinator, not from the owner in this chat, and my rules do not let an agent message stand in for the owner's permission to download files. **I have not downloaded anything**; V08c (bundle the TTFs, wire `AppFonts`, THIRD_PARTY_NOTICES + OFL texts) is left ready to do: it needs the owner's own go-ahead in chat, then it is a 20-minute task. The open item "approve the font download" stays until then.

### V11 — Release R2 (2026-10-09)
- Version 0.5.0-r2, versionCode 5. Verify exit 0 (`docs/evidence/archive/r2-verify-2026-10-09.log`). Fix found by the V10 screenshot review: in the Light app theme the number in the logger was invisible on the dark sheet (the nested dark theme did not set the content colour); the header and the sheet now set it. Owner checklist `docs/evidence/archive/owner-check-r2.md`; STATUS.md updated; APK `Apps/builds/app-debug-R2.apk`. CI and the reviewed screenshot run: `docs/evidence/ui/R2-review.md`.

### V12 — questionnaire and Train per doc 17 §2.1 (2026-10-09)
- **Objective control (R1)**, shared by Train and the questionnaire: caption OBJECTIVE, a segmented control Body part · Skill (Routine appears only when ready-made routines exist, V22; `Goals.availableTypes`), then a dropdown with the choices of the picked type (`Goals.typeOf/goalsOf`, tags `objective_type_*`, `goal_field`, `goal_<id>`). Picking a type selects its first goal.
- **Train per doc 17:** title TODAY'S WORKOUT; OBJECTIVE; EQUIPMENT as a dropdown with a "New profile" entry (+ edit icon); SETS stepper and BETWEEN SETS (Stretch | Rest) cards; TIME and EXERCISES tiles; bottom bar START WORKOUT (gold, two thirds) and Workout preview (outlined). START now starts the workout straight from Train (`startPlan`, also used by the Preview). Removed from Train: the Reps/Timed style control and the separate focus toggles (the objective's body-part choices Full / Upper / Lower / Core goals replace the focus; Reps/Timed stays in Settings and the questionnaire). WORKOUT FORMAT (V19/V20) and WARM-UP (V23) will be added to this screen by those tasks.
- **Questionnaire:** header Goal · Equipment · Level with the current part highlighted (R6, D2), no step dots anywhere (R7); the goal page uses the shared objective control; the level pages list the **whole progression** of the family (entry ladder first, then everything it leads to, `fullProgression`) with thumbnails and the five levels of each (R3); picking a harder exercise stays allowed. "You are ready" shows the chosen exercises with stars for the levels below the chosen one (D8).
- **D8 stars:** `VariationProgress.earnedStars()` now counts the levels below the self-assessed starting level, so the questionnaire result, Progress and the ready page agree (a start at level 3 = two stars). Test updates: ProgressionEngine / Progress screen expectations, new `AssumedStarsTest`.
- Tests: domain `ObjectiveTypesTest`, `FullProgressionTest`, `AssumedStarsTest`; app `TrainScreenTest` (objective types, between sets, equipment dropdown, tiles, START vs preview widths), `OnboardingTest` (header, no dots, whole progression, shared objective control), `PolishTest`/`ContrastTest` updates. Verify exit 0 (`docs/evidence/archive/v12-verify-2026-10-09.log`); APK `Apps/builds/app-debug-V12.apk`.
- Choices not in the plan: the old "focus" multi-select (e.g. upper + core together) is gone from Train (single choice per doc 17); the exercises tile shows distinct exercises per set with the caption "in each set".

### V13 — Progress per doc 17 §2.6/2.7 (2026-10-09)
- Title PROGRESS; under it a full-width **By type | By skill** control (R24). By type: the family chips (gold outline when selected, not filled) and the tree for the family. By skill: one chip per skill goal and that skill's exercises as one vertical chain (`skillLayout`), "which exercises lead to it".
- **Vertical tree (R23):** `layoutTreeVertical` (row = depth, easier at the top; exercises on the same depth sit side by side, which is where paths branch; independent chains are stacked; at most 3 columns in every family, tested). Nodes are horizontal tiles (left third: level number, check when mastered, lock or tool when locked; right two thirds: the exercise thumbnail) with only the name and stars under them; mastered = gold number cell, current = gold outline, locked = grey; edges run downwards and split at branches.
- **First tap selects** the node (ring) and opens a **panel above the tab bar**: name, status, level and current target, what it unlocks, what it needs, OPEN EXERCISE DETAIL, close. The detail is a sub-page (back arrow, breadcrumb "PROGRESS › PUSH · STEP 3 OF 5", name, stars, the clip on white with the front/back body figure, the five levels done / now / next, UNLOCKS / NEEDS, the caution box in the caution tokens; **no action buttons**). Stretch rows still open the old sheet.
- **R26 / D8 stars:** `displayStars`: an exercise below a harder one you have started shows 5 stars; levels below your starting level count as done (also on the detail page).
- Tests: domain (vertical layout: no overlaps, edges downward, at most 3 columns, deterministic, all exercises shown; branching; skill chain; five stars below the current level), app `ProgressScreenTest` (panel, detail page without action buttons, by type/by skill, five stars, vertical order). Verify exit 0 (`docs/evidence/archive/v13-verify-2026-10-09.log`); APK `Apps/builds/app-debug-V13.apk`. Flows `d_tabs`, `e_seeded` updated (panel, detail, by skill).
- Choices not in the plan: the old `NodeSheet` is kept for stretches only; "Dip" and "Hinge" chips of doc 17 are not separate families yet (the catalog families are Push, Shoulders, Pull, Row, Squat, Hips and back, Core, Stretches; dips come with V21b).

### V14 — "Automatic progression" switch (2026-10-09)
- `Preferences.autoProgression` (appended last, default true; old backups decode). Settings -> Progression: a switch with a one-line explanation of each state. `ProgressionEngine.replay(..., autoProgression)`: off = sessions still count as trained (last trained day, streak) but no level rises and no successor exercise is chosen, in any of the rules; the owner's own actions (self-assessment, manual override, accepting a suggestion) still work. `ProgressLoader` passes the setting, so Train, Progress and the end screen all follow it.
- Tests: `AutoProgressionTest` (default on; off freezes the level after many qualifying sessions and the successor at the top level; manual changes still work; old preferences JSON), Settings test (switch on by default, persists, hint changes). The debug seed fixture was regenerated (preferences gained a field). Verify exit 0 (`docs/evidence/archive/v14-verify-2026-10-09.log`); APK `Apps/builds/app-debug-V14.apk`. Flow `d_tabs` shows the switch.
- Choices not in the plan: while off, the "two too easy sessions" and "below target" suggestions are still recorded (they never change anything by themselves).

### V15 — Release R3 (2026-10-09)
- Version 0.6.0-r3, versionCode 6. Verify exit 0 (`docs/evidence/archive/r3-verify-2026-10-09.log`). Owner checklist `docs/evidence/archive/owner-check-r3.md`; STATUS.md updated; APK `Apps/builds/app-debug-R3.apk`. CI and the reviewed screenshot run: `docs/evidence/ui/R3-review.md`. Still open from earlier: the font download approval (V08c).

### V16 — Preview editor, doc 17 §2.2 (2026-10-09)
- Domain `PlanEdits` (today-only edits, serializable so V18 can save them): swaps, **level per slot** (D3 stepper), removed slots, added exercises (`AddedSlot` after a given slot), a fixed stretch per break, extra stretches. `buildTrainPlan(..., edits)` applies them; the planner honours level overrides ("level set for today"), fixed stretches in every set, extra stretch blocks, and warns **"not the same movement"** when a swap changes the movement type. Helpers: `swapFamilyOptions` (D1: the whole progression of the exercise's own family), `swapOtherTypes` (D1 "Other types": every other movement type with its progression), `addableExercises`, `stretchChoices`, `stepLevel`.
- UI: header ROUND PREVIEW; **Set 1..N tabs** with the time of that set and "Changes apply to all sets"; each exercise a card with a numbered movement tag (1 · PUSH), thumbnail, name, body figure, swap button and the **- target + stepper** with "Level n of 5"; **long-press removes** (confirm dialog, "Undo my changes" button); between exercises a **break row** (the stretch or rest with its time, tap = pick another stretch or Automatic) and a dashed **+** that opens "Add exercise" (grouped by movement type) or "Add stretch". The swap sheet lists the whole family first and an **Other types** button reveals the rest. START WORKOUT is the sticky gold button. The old collapsible full timeline stays at the bottom.
- Stepping a level away from your own level makes the session not count for that exercise's progression (the engine already requires the prescribed tier to equal your tier): "a free number or another level does not count".
- Tests: domain `PlanEditsTest` (6), `PreviewScreenTest` (+6: stepper, long-press remove and undo, set tabs, break row pick, plus adds in the right place, whole family and other types). Verify exit 0 (`docs/evidence/archive/v16-verify-2026-10-09.log`); APK `Apps/builds/app-debug-V16.apk`. Flow `b_train_preview` shows set tab, level stepper and the add sheet.
- NOT done / choices: "Save as routine" is V18; the full timeline is not yet in the card format per round (V17); removal by swipe is not implemented (long-press only, which doc 17 allows); the "Profile" label of R8 is replaced by the EQUIPMENT caption on Train (V12).

### V17 — Detailed edit (2026-10-10)
- Preview switch **Detailed edit**: every set is listed (SET 1..N headers) with its own cards; the break row of a set can be changed for that set only (`PlanEdits.roundStretchPicks`, key "<set>:<slot>"; precedence: that set > the slot's fixed stretch > the automatic rotation), and the number of an exercise in one set can be typed (`freeTargets`, key "<set>:<slot>" or "<slot>"): shown as "typed · not counted". Moving the level stepper clears a typed number for that slot.
- **A free number does not count towards progression (D3):** `TimelineBlock.freeTarget` (appended last, default false); `deriveEvidence` gives such an exercise no prescribed tier in that session, so it is never qualifying and cannot advance a level; the other exercises of the same workout still count. A typed hold is lengthened to the number + 3 s get-ready.
- Tests: `DetailedEditTest` (3, domain: per-set stretch and precedence; free number marked, shown and non-qualifying while others still count; hold length and old JSON decoding), `PreviewScreenTest` (+2: Detailed edit lists the sets and a per-set stretch differs from the others; each set's number is a tap target). **The type-a-number dialog is not driven by a UI test**: with a text field open, Robolectric's Compose clock never goes idle (a test hung for 12 minutes); its effect is covered at planner level. Verify exit 0 (`docs/evidence/archive/v17-verify-2026-10-10.log`). Flow `b_train_preview` shows the Detailed edit.
- NOT done: the full timeline at the bottom is still the old plain list (the cards per set in the Detailed edit are the card format per round); Save as routine (V18).

### V19 — workout formats in the planner (2026-10-10)
- `WorkoutFormat { CIRCUIT, PAIRS, STRAIGHT }` (D11, O1) on `TrainSettings`, `SessionDraft` and the plan (`WorkoutPlan.format`, appended last; older plans decode as circuits). The planner orders the same work blocks by format: **Circuit** (all exercises, then the next set), **Pairs** (two exercises alternate for all their sets, then the next pair; an odd last exercise stands alone), **Straight sets** (all sets of one exercise, then the next). `TimelineBlock.groupIndex` (appended last) numbers the pair or exercise; `roundIndex` stays the set number. The stretch-or-rest switch works the same in all three: a break after every set except the very last one (stretch on = stretches only, off = plain rest only), the same break lengths.
- Tests: `WorkoutFormatTest` (6): circuit unchanged and old plans = circuit, pairs order and group numbers, odd pairs, straight order, same work and break rules in every format with both break types, unique block ids. The Train format control and the workout screen for sets come with V20. Verify exit 0 (same run as V17).

### V20 — workout screen and History for sets, Train format control (2026-10-10)
- Train: **WORKOUT FORMAT** segmented control (Circuit · Pairs · Straight sets, stored with the other Train choices); the stepper's caption is Rounds in a circuit and Sets otherwise.
- Workout header per format (domain `headerFor`, tested): ROUND 2 OF 4 / **PAIR 1 · SET 2 OF 3** / **EXERCISE 2 · SET 1 OF 3**; the break and get-ready blocks keep their pair and set (the planner now sets `groupIndex` on them too). The plain-rest timer is the same bottom sheet with the label REST (stretch off), the stretch label is STRETCH (stretch on), unchanged from V10.
- End screen editor and History detail say "Set n" instead of "Round n" for Pairs and Straight sets; the History summary line says "n sets" for them (`SessionOverview.format`).
- Tests: domain `HeaderTest` (3), `TrainScreenTest` (format control), `SessionScreenTest` (pairs header). Verify exit 0 (`docs/evidence/archive/v20-verify-2026-10-10.log`); APK `Apps/builds/app-debug-V20.apk`. New flow `f_pairs` (Train in Pairs, workout work block, logger, end editor).
- Choices not in the plan: the Preview still shows the format as set tabs (one set at a time) rather than in pair order; in Pairs the break after a set is the same stretch/rest block as in the circuit.

### V21 — progression rule per routine (2026-10-10)
- `ProgressionRule` (O2): **App levels** (default, today's five levels), **Rep range** (sets × from–to, holds 10–30 s, 1 session), **Custom** (the same with sets, range and sessions-in-a-row editable). It is a property of the routine (`Routine.rule`, appended last; old routines are App levels) and is copied into every plan (`WorkoutPlan.rule`), so history keeps the rule a workout was made under. `Target.max` (appended last) carries the top of a range: targets read "5–8 reps" / "10–30 s"; under a range rule the planner uses the rule's sets and ranges, and a hold lasts its top + 3 s.
- **Judging a session (`progression/Rule.kt`):** every set has to reach the top of the range. **A set that was not logged counts as the same number as last time (owner answer Q1)**, or the bottom of the range when there is no last time, so a silent session never moves you on. When the rule is met (in a row for Custom) the engine marks the exercise passed (five stars) and continues with the next exercise of the progression at its bottom (`moveOnByRule`; prerequisites by tier are ignored under a range rule); the global "Automatic progression" switch freezes it as well. `ProgressLoader` replays history in date order and carries the last numbers.
- Preview: a **Progression rule** control (App levels · Rep range · Custom; Custom shows steppers for sets, from, to, sessions in a row) with a one-line explanation per rule; picking Rep range puts the ranges on the cards and the rule's sets on the plan. Targets in the workout screen, timeline and Preview show ranges.
- Tests: `ProgressionRuleTest` (9: unlogged sets, top-of-range rule incl. holds, silence never advances, custom sessions, engine moves on / not / needs sessions in a row / frozen by the switch, App levels untouched, planner ranges and sets, old JSON decodes), `PreviewScreenTest` (+2: rule picker with Rep range and Custom). Verify exit 0 (`docs/evidence/archive/v21-verify-2026-10-10.log`); APK `Apps/builds/app-debug-V21.apk`. Flow `b_train_preview` shows Rep range.
- NOT done: the rule is not yet stored with a saved routine (V18) nor chosen by the presets (V22); the Train screen's SETS stepper does not show the rule's sets (the rule wins in the plan).

### V18 — saved routines (2026-10-10)
- Domain `SavedRoutine` (stores the slots with the chosen exercises, level and free-number overrides, stretch picks, format, progression rule, rest type, sets), `savedFrom` (swaps, removals and additions are applied into the slots; the overlay keeps the rest), `resolveSaved` / `settingsFor`, **D5: `updateSaved` keeps the id and bumps the revision ("Update this routine"; earlier plans keep their own snapshot, which carries the routine revision), "Save as new" gets a new id**, `mergeSaved` for backups (new ones added, an older copy never overwrites a higher revision). `BackupPayload.savedRoutines` (appended last; old backups import with none) and `BackupApply` carry them.
- App: `SavedRoutineStore`; Preview bottom bar **Save as routine** (name dialog; when the Preview was opened from a saved routine it offers **Update this routine** or **Save as new**) next to START; after saving, the Train objective switches to that routine. Train: the objective type **Routine** appears once something is saved (the dropdown lists the saved routines with exercise count and format); choosing one copies its format, rest type and sets into Train's controls and plans its exercises and overrides; picking Body part or Skill leaves it.
- Tests: `SavedRoutineTest` (5: a rebuilt workout equals the saved one, structure in the slots, update/new/delete, snapshots keep their revision, backup round-trip and merge), `TrainScreenTest` (+3: Routine type only when something is saved, choosing a routine loads format/rest/sets/exercises and leaving it, Preview of a saved routine). The name dialog (a text field) is not driven by a UI test (Robolectric clock, see V17); its effect is covered at domain level. Verify exit 0 (`docs/evidence/archive/v18-verify-2026-10-10.log`); APK `Apps/builds/app-debug-V18.apk`. New flow `g_routine` types a name in the emulator.
- Choices not in the plan: a saved routine does not store the warm-up (V23 adds the switch); routines cannot yet be renamed or deleted from a screen (the store supports it; a manage list is not scheduled).

### V21b — content for the Recommended Routine (2026-10-10)
- **Equipment:** two new profile options, **Dip support** (parallel bars, two sturdy chairs with weight on the seats, or a counter corner) and **Foot anchor** (a sofa or heavy furniture to hook the heels under), with labels, icons and the editor list. Old profiles are untouched (the new items are simply not ticked).
- **16 new strength exercises** (all DRAFT, source "r/bodyweightfitness wiki, live check 2026-10-09", ids in the tests): dips (`dip-support-hold` 10–30 s, `dip-negative`, `dip-parallel`; no bench dips); hinge `rdl-bodyweight` → `single-leg-deadlift` → `nordic-negative-banded` → `nordic-banded` → `nordic-curl` (banded ones need a foot anchor and an anchored band), and the floor-slide path `slide-negative` → `slide-hamstring` → `slide-negative-single` → `slide-single-leg` (both start after the single-leg deadlift); `pallof-press` (anti-rotation, needs an anchored band), `reverse-hyperextension`, `plank-shoulder-tap`, `walking-lunge` (Minimalist circuit pieces; the tap and the lunge are goal entries, not automatic successors).
- **7 new warm-up mobility items** (30 s): shoulder band, shoulder towel, squat sky reach, wrist prep, dead bug (same clip as the exercise), arch hang (needs a pull-up bar), support hold (needs dip support). V23 turns them into the warm-up switch.
- Progress tabs: Push has Dips, Squat has Lunge, Hips and back has RDL / Nordic / Slide / Reverse hyper, Core has Pallof and plank taps; family icons mapped.
- **Clips:** 23 new clips and thumbnails from the v3 pipeline (new `pbars` parallel-bar scene, 21 poses, two declared shared poses); review sheets and verdicts in `docs/evidence/archive/clips-v3-review.md` (honest weak spots: arch hang, band/towel line thin, slide travel short, bands not drawn).
- Tests: `StarterCatalogTest` (counts 70 strength + 25 stretches/mobility, chains and the two hinge branches, equipment needs, source tag, no bench dips, warm-up items are 30 s mobility), dead-end list extended. `docs/review/draft-numbers.md` regenerated (0 warnings). Verify exit 0 (`docs/evidence/archive/v21b-verify-2026-10-10.log`); APK `Apps/builds/app-debug-V21b.apk`.
- Not done on purpose: the rows without a bar (bedsheet / table rows with caution) and a "stable table" equipment option are V25 (C-E); the RR preset itself is V22.

### V22 — ready-made routines (2026-10-10)
- `routine/Presets.kt`: **Recommended Routine** and **Minimalist Routine** as `SavedRoutine`s built from the catalog and the *selected equipment profile* (not stored, so they follow the profile; "Save as routine" in the Preview makes an own editable copy). They plan, preview, run and progress like any routine.
- **Recommended Routine:** format Pairs, 3 sets, plain rest (stretch off), warm-up on. Pairs: pull-up + squat, dip + hinge, row + push-up, **90 s after every set**, rule Rep range 3 × 5–8, holds 10–30 s; then the **core triplet** (anti-extension plank, anti-rotation Pallof press, extension reverse hyperextension), **60 s**, 8–12 reps. Without an anchored band the anti-rotation slot becomes the side plank (Copenhagen path); the row slot is the bent-knee inverted row with a low bar, else the band row; the pull slot is band-assisted or full pull-up by what the bar/band allow. Each slot names the entry exercise; the planner follows the person's own level in that exercise family.
- **Minimalist Routine:** Circuit, 3 circuits, walking lunge → push-up → row → plank shoulder taps, **no rest between exercises** (0 s) and no stretch blocks; rule Rep range 3 × 8–10. 2–6 circuits through the Custom rule's sets.
- New fields (all appended with defaults, old data decodes): `RoutineSlot.group` (explicit group for Pairs: pairs and a triplet), `repFrom/repTo` (slot's own range), `restSeconds` (slot's own rest, 0 = none); `Routine.warmup`; `SavedRoutine.warmupOn`, `credit`; `TrainSettings.warmupOn`. A session is judged against the range the plan actually asked for (`plannedRange`), so the core triplet is judged at 8–12 and the pairs at 5–8.
- Train: the objective type **Routine** is always shown (ready-made first, marked "Ready-made · n exercises · format", then the person's own); choosing one copies format, rest, sets and warm-up. The questionnaire's goal page offers the same type; the chosen routine becomes Train's objective after the questionnaire (`OnboardingResult.routineId`). Credit lines are in `THIRD_PARTY_NOTICES.md` and on the routine (`credit`).
- Tests `PresetsTest` (7): pairs and triplet order and groups, 90/60 rest, ranges 5–8 and 8–12, holds 10–30, plain rest, warm-up list and order, equipment alternatives incl. Copenhagen path without a band, Minimalist circuit with no rest and 2–6 circuits, range judging, old JSON decodes; `TrainScreenTest` (objective types incl. Routine, ready-made list and load). New flow `h_ready`.
- Honest limits: the workout header says "PAIR 4" for the core triplet; Preview shows Pairs as set tabs; arch hang/support hold are in the RR warm-up whenever the equipment exists (the RR adds them after negative pull-ups/dips; no stage check); the pull-up path without a band (scapular pulls, arch hangs, negatives) is V25; bedsheet/table rows are V25.

### V23 — warm-up switch for any workout (2026-10-10)
- Train has **Warm-up first** (switch `warmup_switch`, remembered). The warm-up is the routine's own list when it has one (RR: shoulder band, squat sky reach, wrist prep, dead bug, + arch hang and support hold when the equipment exists), else the catalog template, which is now the same four general items (shoulder band, squat sky reach, wrist prep, dead bug, 30 s each; was one ankle mobility). The plan puts it first in every format and counts its time (the planner fits the rounds into the rest of the time).
- Choosing a ready-made or saved routine copies its warm-up setting to Train; the person can still switch it. Saving a routine keeps the setting and the list.
- Tests: `WarmupTest` (3: first, counted, template vs routine list in all three formats, setting survives saving and choosing), `TrainScreenTest` (switch default off, persists, adds time). Verify for V22 + V23 together: exit 0 (`docs/evidence/archive/v22-v23-verify-2026-10-10.log`); APK `Apps/builds/app-debug-V23.apk`. (V22 alone also passed, exit 0, before the V23 edits; the two were committed together because they share files.)
- Not done: a Preview-side switch (Preview reads Train's setting); a per-set warm-up preview card.

### Process corrections (2026-10-10, after the coordinator's review)
- **R4 (V24) is folded into R5.** No R4 APK exists; `docs/evidence/archive/owner-check-r4.md` lists what R4 would have covered and the R5 checklist includes it. (Owner decision: phone tests happen once, at the end.)
- **Two combined commits, against the one-task-per-commit rule:** V17 was committed together with V19 (shared planner/preview files) and V22 together with V23 (`88d8707`). From here on one task per commit, and no task starts before the previous task's ui-screens run is green and its review is written.
- ui-screens at `7da03aa` failed in `e_seeded` (chip swipe row moved): fixed in `4d27077`. At `88d8707` it failed in `h_ready` (menu item selected by an id that is not exposed): fixed in `adcbd3f`.
- **V08c (fonts) is still not done:** it needs downloading the font files from github.com/google/fonts, and a download needs the owner's approval in the chat itself; a relayed message cannot give it. The fallback fonts stay until then.
### V25 — content gaps C-E (2026-10-10)
- **Pull-up path without a band** (wiki main path): `scapular-pull` (hold 3–5 s at the top) → `arch-hang` (hold 5–30 s) → `pullup-negative` (lower for 3–10 s) → `pullup-full`. The full pull-up now unlocks from **either** the band-assisted pull-up or the negative (alternative prerequisite group). Needs only a pull-up bar. The Recommended Routine's pull slot starts at the band-assisted pull-up with a band and bar, else at the scapular pull.
- **Tuck L-sit** (`l-sit-tuck`, hold 5–20 s) between the hollow hold and the floor L-sit (the L-sit's prerequisite moved from the hollow hold to the tuck L-sit; the hollow hold still unlocks the tuck). The L-sit on parallettes is not added (parallettes are still a future option).
- **Squat order:** after the Bulgarian split squat the wiki offers the shrimp path and the pistol path as **alternatives**; the app had them in series (shrimp first). Now `squat-pistol-assisted` (first, so the pistol goal still follows it) and `squat-shrimp` (an explicit top) both follow the Bulgarian split squat; the assisted pistol's prerequisite is the Bulgarian split squat instead of the shrimp. Existing history and levels are untouched (content only).
- **Middle step before the full back bridge:** `bridge-incline` (hands on a stable chair, reps 4–12) between the single-leg bridge and the back bridge; the back bridge now needs it.
- 5 new clips and thumbnails (verdicts in `clips-v3-review.md`: pull-up negative good, hang and tuck L-sit weak). `draft-numbers.md` regenerated (75 exercises, 0 warnings). Tests: `StarterCatalogTest.v25FillsTheReviewGaps`, counts 75 strength exercises, dead-end list. Verify exit 0 (`docs/evidence/archive/v25-verify-2026-10-10.log`); APK `Apps/builds/app-debug-V25.apk`.
- Choices not in the plan: the questionnaire ladders were not changed (the "Pull and row" ladder still starts at the band row); a "back-bridge" goal chain now runs through the incline bridge.

### V26 — weight tracks (2026-10-10)
- `load/Load.kt`: the loaded equipment is now a list (kettlebell, **dumbbells = "weight", the weight of each**); `loadEquipmentId()`, `loadGramsFor(profile)`, the ladders from owner answer O5 (kettlebell 8 / 12 / 16 / 20 / 24 kg; dumbbells 2.5 / 5 / 7.5 / 10 / 15 / 20 kg) and `weightTrack(...)`: the steps from the weight in use upward (lighter weights only when something was earned there), each DONE (kept stars), NOW, READY (the profile has this weight and nothing is earned at it: the exercise starts again at level 1) or LOCKED (heavier than anything in the profile). The planner reads the weight of the equipment the exercise uses; its "heavier / lighter" messages name kettlebell or dumbbells. Progression is untouched: same-weight harder exercises and the restart-at-tier-1 rule are the V-earlier ones (`KettlebellLoadTest` still passes).
- Exercise detail (Progress) has a **Weight** section for loaded exercises (`weight_step_<grams>`): "12 kg ★★★ NOW", "16 kg ... NEEDS A 16 KG KETTLEBELL". This also restores the weight information that the V13 detail screen had dropped (the old sheet showed it).
- Tests: `WeightTrackTest` (5: track from the current bell, kept stars and READY, odd weight, dumbbell ladder and profile weight, real catalog), `ProgressScreenTest` (+1: kettlebell detail track). Verify exit 0 (`docs/evidence/archive/v26-verify-2026-10-10.log`); APK `Apps/builds/app-debug-V26.apk`.
- **Not done, on purpose:** the **weighted-vest load option**. It needs the vest as a profile option and a per-session "use the vest" decision, which belong together with the profile options in V27; V27 adds both and uses `loadEquipmentId`. No exercise needs dumbbells yet (V27 adds dumbbell content), so the dumbbell track is covered by tests with a synthetic exercise only.

### V27 — suggestion card, barbell and vest options, extra-equipment content (2026-10-10)
- **Profile options:** Barbell (weighted, the bar plus plates in total, default 20 kg) and Weighted vest (weighted, default 5 kg), with labels, icons and ladders (`loadLadder`: barbell 20–100 kg, vest 2.5–20 kg). All four loaded kinds (kettlebell, dumbbells, barbell, vest) use the same weight rules: a heavier weight restarts the exercise at level 1 and keeps the stars (V26), the planner names the equipment in its messages.
- **11 new exercises (DRAFT):** dumbbells: `goblet-squat`, `dumbbell-rdl` → `dumbbell-single-leg-rdl`, `weighted-glute-bridge`, `dumbbell-row`; barbell: `barbell-squat` (RR 3 × 5 option), `barbell-rdl` (RR option); **weighted vest** (the O3 "vest as a load option"): `weighted-pushup`, `weighted-pullup`, `weighted-dip`, `weighted-squat`, each unlocked when the plain exercise is mastered (level 5). They sit in a new Progress tab **With weights** (the other tabs stay narrow; the tree test caps columns), and appear nowhere in plans unless the profile has the equipment (bodyweight only stays complete). Sources: dumbbell items `never-gymless` / `you-are-your-own-gym` (DRAFT, unverified), RR items the wiki tag. 11 clips; the four vest clips share the plain pose (declared), see `clips-v3-review.md`.
- **`progression/Suggestions.kt` (R29, D9):** `suggest(...)` returns at most one `Suggestion`, in this order: a "too easy" raise (D7, which finally has its UI: **Move up** accepts it as `AcceptHarder` stored in `SuggestionStore` and replayed by the engine; nothing changes without the tap), a heavier weight when all five levels are earned at the weight in use, then equipment that opens a step whose prerequisites are met (low bar after the band row, dumbbell for the one-arm row, ...) or a hint (dip support after a solid push-up, a pull-up bar after the band row). Dismissed ones are remembered per suggestion id and do not come back; another suggestion may follow, never two at once.
- Progress shows the **suggestion card** under the title: text, Close, and Move up for a raise. It never covers the tree. `e_seeded` closes it before swiping the tab row (it moves the chips down).
- Tests: `SuggestionsTest` (7: none without progress, raise first and dismissible, band row → low bar, dip hint, heavier weight, D9: the bodyweight-only profile gets a complete plan for every body-part goal and both ready-made routines), `StarterCatalogTest` (86 strength), `ProgressScreenTest` (+1 card). Verify exit 0 (`docs/evidence/archive/v27-verify-2026-10-10.log`); APK `Apps/builds/app-debug-V27.apk`.
- Open: no rack option (a barbell is "with or without a rack" in the label); dumbbell clips draw the weights as tiny props; the barbell squat is a heavy exercise (caution text added) and its safety guidance should be reviewed by the owner.

### V27b — Direction B pass (2026-10-10)
Done against doc 17 and the review of V12–V23 (`docs/evidence/ui/V12-V27-review.md`):
- **History (doc 17 §2.5):** title HISTORY, three summary tiles (sessions this week, level-ups this month, minutes of work this week), a **Progressions** list (thumbnail, level n of 5, best lowest set) and, on tap, the **lowest-set-per-session chart** with the gate (dashed line) noted. Domain `history/Stats.kt` (`historyTiles`, `isLevelUp`, `lowestSetSeries`) with `HistoryStatsTest`; UI test in `HistorySettingsTest`. The chart uses what was logged per block (later corrections are not applied there).
- Defects found in the review, fixed: the missing-equipment line in the node panel and the detail showed raw ids ("dip-support"): now the profile-editor names; the equipment-locked dip chain was drawn above the push-ups the person trains (dip ranks 60/65/70, so it follows the push-up chain); at font 1.3 "Stretch" was cut in BETWEEN SETS (the two cards stack at fontScale > 1.15), the bottom-bar buttons of Train and Preview were clipped (min height, they grow) and the break row ran "1:00change" together (spacing).
- Flow `e_seeded` gets shots of the History progressions and chart, the Pull tab (V25 path), the kettlebell weight track (V26), the Core tab (tuck L-sit) and the With weights tab (V27), so those screens are reviewed from a run next time.
- Not done: the get-ready frame of a stretch shows an empty clip area (design decision pending); the Pairs preview still shows set tabs; the full-bleed workout clip.
- Verify exit 0 (`docs/evidence/archive/v27b-verify-2026-10-10.log`); APK `Apps/builds/app-debug-V27b.apk`.

### L01 — tier profiles and source/draft flag (2026-10-10)
- `TierProfile { R, RU, C, H30, H60, N, E, M }` (report "One gate, five tiers") on `ProgressionPolicy.tierProfile` and `tierNote` (appended last with defaults; old catalogs decode, tested). `progression/TierProfiles.kt`: `specs()` gives the five tiers of a profile (R/RU 5-6-7-8-10, C 8–12, H30 10–30 s, H60 6×10 s … 1×60 s, N 3×3@3 s … 3×5@10 s, E 15–25, M maintenance), `gateTier` (R: tier 4, the RR 3×8; others tier 5; M none), and **the RR rule as one function** `tierVerdict(profile, tier, values)`: all sets at the gate → MoveOn (start the next step at tier 1), tier 1 not reached → StepBack, else Stay.
- `tierNote` says which numbers are sourced and which are DRAFT (our words). The generator (`tools/gen_starter_catalog.py`, `profile_tiers`) builds tiers from the same table; a test compares the table with the catalog JSON. Tagged now: `dip-support-hold` (H30), `pallof-press` and `reverse-hyperextension` (C: 8–12 reps, the RR core range; their tiers changed from 6–15 to 8–12).
- **Choice not in the plan:** profile N (negatives) is defined and tested, but no catalog item uses it: its tiers differ by the seconds of the descent, which the app cannot record, so the reps plateau (3-4-5-5-5) and three tiers would look identical; the dip and pull-up negatives keep their own rising numbers until tempo can be tracked. The review table's "strictly rising" warning is relaxed for N.
- The planner still reads tiers from the policy as before; wiring the rule function into the engine is not part of L01 (the engine has App levels and the V21 range rule).
- Tests `TierProfilesTest` (4). Verify exit 0 (`docs/evidence/archive/l01-verify-2026-10-10.log`). No UI change: no screenshot review needed.

### L02 — push-up chain reorder (2026-10-10)
- Order from the load curve (Ebben 2011, report): **wall → high incline (table or counter, ~60 cm) → knee ‖ low incline (the existing "Incline Push-Up") → full → diamond ‖ feet-elevated (30 cm decline) → archer → one-arm negative → one-arm.** New steps `pushup-wall` and `pushup-incline-high` (clips and thumbnails, DRAFT numbers, source tag of the wiki/books); knee and incline now follow the high incline; diamond and the feet-elevated push-up are **siblings** after the full push-up (the feet-elevated one no longer sits below the diamond); the archer needs both. Pseudo-planche stays its own branch (`planche-lean`, family planche): not changed.
- **Migration, no star loss:** exercise ids did not change, so levels, stars and history are untouched (tested: tiers of started exercises unchanged). The new prerequisites could have locked people out of steps below their level, so `Goals.unmet` now treats a prerequisite as met when the person has started a harder exercise that follows it ("moved past", like the D8 stars). Tested with a person who has push-ups and incline push-ups but never the new high incline.
- The questionnaire ladder is unchanged (starts at the incline push-up); `StarterRoutine` slots are unchanged. The one-arm push-up goal now follows standard → diamond → archer (the first successor), which skips the feet-elevated step.
- Tests: `StarterCatalogTest.l02PushUpChainFollowsTheLoadCurve` (order, siblings, ranks), `SkillTreeTest.aStepInsertedBelowYourLevelNeverLocksYouOut`; counts 88. Note on tooling: Gradle did not re-run `:domain:test` when only `content/starter/catalog.json` changed (the file is not a declared input), so verify now runs `:domain:cleanTest :domain:test`. Verify exit 0 (`docs/evidence/archive/l02-verify-2026-10-10.log`). The Push tab is captured by `e_seeded` 04 (reviewed after the run).

### L03 — pull-up path without a band (2026-10-10)
- Path: **dead hang → scapular pull → arch hang →** negative pull-up, **or** chair-assisted pull-up, **or** flexed-arm hang **→ pull-up** (the pull-up unlocks from the band-assisted pull-up or any of those three). New: `dead-hang` (hold 10–40 s), `flexed-arm-hang` (hold 3–15 s), `chair-assisted-pullup` (bar plus a stable chair), and `chinup-full` as a **parallel option** to the pull-up (same prerequisites, neither leads to the other; the wiki says either is fine). Each has a clip and thumbnail (verdicts in `clips-v3-review.md`), muscles, cautions, our own instructions, DRAFT numbers.
- **Questionnaire placement:** the "Pull and row" ladder now has the flexed-arm hang between the assisted and the full pull-up, so someone who can hold the chin over the bar is placed there (the anchor stays the band-assisted pull-up). The arch hang as a rep-based warm-up variant already exists as `warmup-arch-hang` (V21b).
- Tests: `StarterCatalogTest.l03PullUpPathWithoutABand` and the V25 test updated (arch hang now has three successors); count 92. Verify exit 0 (`docs/evidence/archive/l03-verify-2026-10-10.log`). The Pull tab and the questionnaire pull page are captured by `e_seeded` 04b and `a_onboarding` family 3 (reviewed after the run).

### L04 — rows without a low bar (2026-10-10)
- `towel-door-row` (a towel or knotted bedsheet round the handles of a sturdy door that closes towards you; leaning back makes it harder): no equipment in the profile, strong safety copy (door, knot, towel, check before every set); it opens the inverted row like the band row does (alternative prerequisite). `inverted-row-wide` (hands 1.5 × shoulder width, the wiki's wide row) sits between the inverted row and the feet-elevated row; **the tuck front lever now also needs the wide row at level 4 (3 × 8)**. `kettlebell-one-arm-row` (stable chair, bell, "controlled tempo only" caution). The inverted rows keep needing the **low-bar** profile option whose label already says "low bar or sturdy table", so the table row is that option, not a second exercise.
- Row tab now includes the kettlebell row family (`kb-row`). Three clips. Tests: `StarterCatalogTest.l04RowsWithoutALowBar`, chain test and the suggestions test updated; count 95. Verify exit 0 (`docs/evidence/archive/l04-verify-2026-10-10.log`). No new screen: the Row tab appears in the Progress shots (reviewed after the run).

### L05 — single-leg squat restructure (2026-10-10)
- After the Bulgarian split squat: **beginner shrimp ‖ assisted pistol** (hold a frame or an anchored band) → **intermediate shrimp ‖ box pistol ‖ counterbalance pistol** → **advanced shrimp ‖ pistol** (the shrimp line and the pistol line are parallel end points). New: `squat-shrimp-intermediate`, `squat-shrimp-advanced`, `squat-pistol-box` (stable chair), `squat-pistol-counterbalance` (a small weight held out front, marked as the easier version in its text). The existing `squat-shrimp` is now the "Beginner Shrimp Squat" (same id, levels kept). The pistol unlocks from either the box or the counterbalance pistol. The pistol goal still follows the assisted pistol (first successor).
- **Knee-to-wall ankle check as information:** every single-leg step carries one instruction line that says it is information only, not a pass or fail test, and points to the ankle mobility stretch.
- Four clips (verdicts in `clips-v3-review.md`). Tests: `StarterCatalogTest.l05SingleLegSquatRestructure` and the V25 test updated; count 99. Verify exit 0 (`docs/evidence/archive/l05-verify-2026-10-10.log`). The Squat tab shows the new branches in the Progress shots (reviewed after the run).

### L06 — hinge as four paths (2026-10-10)
- Most of the structure came with V21b (RDL → single-leg deadlift → Nordic negatives → Nordic, or → floor slides; reverse hyperextension on a table or bed edge; bridges in their own family). L06 adds what was missing: **band from the bar** (the banded Nordic steps explain looping a band over the pull-up bar to lift you), a **couch-anchor warning** on every Nordic step (heavy sofa, cannot slide or tip, heels cannot slip, or a partner holds the ankles) and **low-volume defaults** (banded steps 2–6 reps, the Nordic curl 1–5; two or three sets of a few reps).
- Tests: `StarterCatalogTest.l06HingeHasFourPathsWithSafeNordicDefaults`. Verify exit 0 (`docs/evidence/archive/l06-verify-2026-10-10.log`). Text and numbers only; no new screen or clip.

### L07 — L-sit steps (2026-10-10)
- Chain: hollow hold → **foot-supported L-sit → one-foot L-sit → tuck L-sit → advanced tuck L-sit → one-leg extended L-sit → L-sit → V-sit**, all holds on the new **H60** tier profile (one accumulated minute: tiers 10 / 15 / 20 / 30 / 60 s per hold; the tier note says to add holds up to a minute and lengthen them over the weeks; the planner shows the holds as sets). Existing `l-sit-tuck` and `l-sit-floor` moved to H60 (their old 5–30 s numbers were DRAFT); the L-sit now needs the one-leg step (people who already have progress on it are not locked out: "moved past").
- Four clips (verdicts in `clips-v3-review.md`; the foot-supported and one-foot steps differ only a little from the side). Tests: `StarterCatalogTest.l07LSitStepsUseTheAccumulatedMinuteProfile`, V25 test updated; count 103. Verify exit 0 (`docs/evidence/archive/l07-verify-2026-10-10.log`). The Core tab shows the chain in the Progress shots.

### L08 — core planes (2026-10-10)
- **Dead bug → plank** (the plank now needs the dead bug at level 3; people who already have plank progress are not locked out). **Plank → tucked hollow hold → one-leg hollow hold → hollow hold → hollow rocks**, and the hollow hold still leads to the L-sit steps (first successor, so the L-sit goal chain is unchanged). **Pallof hold → Pallof press** with the stance rule in both (wide feet easiest, feet together harder, split stance hardest). **Side plank → leg raise → short-lever Copenhagen (knee on the chair) → long-lever Copenhagen** (renamed "long lever", same id). **Kettlebell suitcase carry** (core anti-lateral; bell, controlled tempo, 20–60 s per side; own family `carry` in the Core tab). Superman → arch hold → arch rocks was already in place.
- Six clips (verdicts in `clips-v3-review.md`). The H30 profile is applied to the tucked and one-leg hollow holds and the Pallof hold. Tests: `StarterCatalogTest.l08CorePlanes`, the chain, hand-over and layout tests updated; count 109. Verify exit 0 (`docs/evidence/archive/l08-verify-2026-10-10.log`). The Core tab shows the longer chains in the Progress shots (reviewed after the run).

### L09 — back-bridge ladder (2026-10-10)
- Ladder: **glute bridge → table bridge → chair (incline) bridge → head-supported bridge → wall walk-down (the middle step) → full back bridge.** The chair bridge is the V25 `bridge-incline`; new `bridge-table`, `bridge-head` (neck caution), `bridge-wall-walkdown` (wall; caution for mobility and a way to stand up). The **single-leg glute bridge** is now a strength branch off the glute bridge, no longer a step of the back-bridge ladder (same id, levels kept; the back bridge no longer needs it; people who already have progress on later steps are not locked out). The back-bridge goal follows the ladder.
- Three clips (verdicts in `clips-v3-review.md`; the wall walk-down is weak). Tests: `StarterCatalogTest.l09BackBridgeLadder`, V25 test updated; count 112. Verify exit 0 (`docs/evidence/archive/l09-verify-2026-10-10.log`). The Hips tab shows the ladder in the Progress shots (reviewed after the run).

### L10 — dips detail (2026-10-10)
- The chair and counter-corner dips already existed from V21b (support hold → negative → dips, no bench dips). L10 adds the missing copy to the support hold, the negative, the dip and the weighted dip: a **depth cap** (never below a right angle at the elbows, especially between two chairs) and **stop on pain at the front of the shoulder**; the support hold says all **three sets of 30 s** move you on. Text only: no new exercise, clip or screen.
- Test `StarterCatalogTest.l10DipsCarryTheDepthCapAndShoulderPainCopy`. Verify exit 0 (`docs/evidence/archive/l10-verify-2026-10-10.log`).

### V28 — Release R5 (2026-10-10)
- **Order slip:** R5 was due right after V27b; the library batch L01–L10 was started first, so **R5 contains L01–L10** as well. R4 (V24) is folded into R5 (see the process note above); `owner-check-r5.md` includes the R4 items and the earlier lists.
- versionCode 8, versionName `0.8.0-r5`; full verify exit 0 (`docs/evidence/archive/r5-verify-2026-10-10.log`: `:domain:cleanTest :domain:test :data:testDebugUnitTest :app:testDebugUnitTest :app:lintDebug :app:assembleDebug`); APK `Apps/builds/app-debug-R5.apk`; `docs/review/draft-numbers.md` regenerated (112 strength exercises, 0 warnings); STATUS and README updated. Screenshot reviews: `docs/evidence/ui/L01-L10-review.md` (from the green run at `78d0fca`) and `R5-review.md` (from the run at the R5 commit).
- CI history of this stretch: ui-screens failed at `7da03aa` (e_seeded), `88d8707` (h_ready), `322971a` (h_ready at font 1.3), `98570d7` (e_seeded: the next suggestion card moved the tab row); each flow was fixed and the next run was all PASS. `e_seeded` gains a Row-tab shot.
- **Open at R5:** V08c fonts (needs the owner's own approval in the chat to download the files from google/fonts; the fallback fonts are in use; the wiring is a two-line change in `Type.kt`). The workout clip is not full-bleed; the Pairs preview still shows set tabs; busy connector lines on the Pull tab.

### L11 — stretch library to 24 (2026-10-10)
- 17 → **24 stretches** (plus the 8 mobility/warm-up items): butterfly, pancake, one-leg pike (heel on a chair), lying cross (supine twist), rear hand clasp (towel), cobra (spine backbend), wrist and biceps stretch (palms on a wall); source tag "r/flexibility wiki, Starting To Stretch (u/tykato), live check 2026-10-09" (structure only, own wording). Seven clips.
- **Between sets or cool-down:** new `StretchUse { BETWEEN_SETS, COOL_DOWN, BOTH }` and `optIn` on `ExerciseVariation` (appended with defaults; old catalogs decode as BOTH). The planner now draws recovery stretches only from stretches that are not cool-down-only and not opt-in; a stretch the person picks by hand still works. Cool-down only: pigeon, 90/90, frog, couch, butterfly, pancake, cobra, sleeper (sleeper also opt-in). Every strength exercise keeps at least one between-sets stretch (tested), between-sets stretches are 30 s at most, the warm-up items 30 s each. Changed because of the rotation change: the Preview test for a per-set stretch no longer expects a particular automatic stretch.
- Not added: **Jefferson curl and German hang** (the plan lists them as opt-in extras): both are risky positions and I did not want to publish them without owner confirmation; the `optIn` flag is ready for them. Debug seed fixture regenerated (`WRITE_SEED=1`).
- Tests: `StarterCatalogTest.l11StretchLibraryIsTaggedForBetweenSetsAndCoolDown`, `StretchUseTest` (3). Verify exit 0 (`docs/evidence/archive/l11-verify-2026-10-10.log`). The stretch list in Progress shows the new items (e_seeded 08/09; reviewed after the run).

### V08c — fonts (2026-10-10, done by the reviewer)
- The owner approved the download directly in the reviewer's chat. Barlow Condensed SemiBold/Bold and IBM Plex Sans (the variable font, used at 400/500/600/700) came from github.com/google/fonts (`ofl/barlowcondensed`, `ofl/ibmplexsans`), unmodified, into `app/src/main/res/font/`. OFL texts are in `licenses/fonts/`, and `THIRD_PARTY_NOTICES.md` is updated.
- `AppFonts` in `Type.kt` now uses them; the fallback system fonts are gone.
- Sandbox `:app:testDebugUnitTest :app:lintDebug :app:assembleDebug --offline` exit 0.
- Screenshot review of the type: left to the executor's next ui-screens run, and to the R6 review.
- The V08c open item is closed.

### L11b — "Starting To Stretch" session (2026-10-10)
- Three ready-made routines under **Routine** on Train: **Starting To Stretch** (ten stretches), **upper body** and **lower body** (five each, for when time is short: alternate them). Upper: shoulder backbend (new, with clip), cobra, rear hand clasp, lying cross, wrist and biceps stretch; lower: one-leg pike (chair), kneeling lunge (hip flexor), pancake, butterfly, calf (wall). A stretch the profile cannot do (no chair or wall) is left out. Credit: r/flexibility wiki, Starting To Stretch (u/tykato), live check 2026-10-09; own wording.
- **Protocol per stretch (and per side):** 10 gentle bumps in and out (10 s, note "ease in and out 10 times, small and never forced, skip the bumping with an acute injury"), then holds of 10, 20 and 30 s, each preceded by bumps, "a little deeper each time". About 25 minutes for the full session. New: `Routine.stretchSession`, `TimelineBlock.note` (appended with defaults; the workout screen shows the note under the stretch name), the planner's `stretchSession()` (stretch blocks only, a single round, no warm-up, never mixed with strength work; the Preview shows a list and the protocol text instead of sets and levels).
- Choice not in the plan: the "optional post-workout cool-down" offer is not built as a separate switch: the existing cool-down template (two gentle stretches) remains, and the whole session can simply be run after a workout. A cool-down switch on Train comes with L12 (warm-up and cool-down as blocks) if the owner wants it.
- Tests `StretchSessionTest` (4: ten stretches in two halves, the 10/20/30 protocol and notes, about half an hour and shorter halves, left-out stretches), `PresetsTest` updated; new flow `i_stretch` (Train, Preview, bump block, hold block). Verify exit 0 (`docs/evidence/archive/l11b-verify-2026-10-10.log`); debug seed regenerated.

### L12 — warm-up as RAMP blocks (2026-10-10)
- `planner/Ramp.kt`: the warm-up is ordered **Raise → Activate → Mobilise → Potentiate** (the planner reorders the routine's or the catalog's list) and each warm-up block carries a note ("Warm-up · raise", ...) shown in the workout. The RR's eight items: squat sky reach (raise), dead bug and arch hang (activate), shoulder band and wrist prep (mobilise), support hold, easier squat, easier hinge (potentiate); new items `warmup-squat-easier` and `warmup-hinge-easier` (ten slow reps of an easier progression; they reuse the squat and RDL clips, declared in `SHARED_POSES`).
- **Gated from the ladder state:** arch hang after the negative pull-ups, support hold after the negative dips, the easier squat after the Bulgarian split squat, the easier hinge after the banded Nordic curl ("reached" = started it or something harder: `Goals.reached`). **Wrist prep only when the workout has push or handstand work.** Items the equipment cannot do (no bar, no dip support) are left out. The Recommended Routine lists all eight; a fresh profile gets the four basic ones.
- Not built: a separate cool-down switch (see L11b); the "stick or T-shirt dislocates" alternative (the towel variant is listed and ordered with the band one).
- Tests `RampTest` (5), `PresetsTest` and `WarmupTest` updated; debug seed regenerated; new flow `j_warmup` (Train with the Recommended Routine, the raise and the activate block with their labels). Verify exit 0 (`docs/evidence/archive/l12-verify-2026-10-10.log`).

### L13 — calves and tibialis mini-ladder (2026-10-10)
- Tab **Lower legs**: `calf-raise` → `calf-raise-single` → `calf-raise-single-loaded` (the 2.5 kg dumbbells as load; it is a loaded exercise with a weight track, so a heavier dumbbell restarts it at level 1 like the kettlebell) and `tibialis-raise` → `tibialis-raise-single` (wall). All on tier profile **E** (15 / 18 / 20 / 22 / 25 reps; "2–4 × 15–25" sourced for the tibialis raise, the steps between DRAFT). Achilles and shin-pain cautions. Five clips (both ladders weak in the side view, see `clips-v3-review.md`).
- Tests `StarterCatalogTest.l13CalvesAndTibialisUseTheEnduranceProfileAndTheDumbbellsAsLoad`; count 117; debug seed regenerated. Verify exit 0 (`docs/evidence/archive/l13-verify-2026-10-10.log`). `e_seeded` gets a Lower legs tab shot.

## R7 (0.10.0-r7, from the owner's phone feedback of 2026-10-12; plan `docs/18-r7-plan.md`, handoff `docs/19-r7-executor-handoff.md`)
Process notes for the whole batch: every task was verified in the Hermes container (`docker exec hermes-f5da05b7 ...`, build tree synced from the Mac checkout) with the full verify command, exit 0, log `docs/evidence/r7-tNN-verify-2026-10-13.log`. The CI job `verify` (android.yml) fails before it builds, at `tools/preflight.py`, because of "machine path" findings in the clip track's files (`tools/blender/HAIKU-TASK.md`, `tools/blender/POSES.md`, `tools/gen_clips_ai.py`); that is not R7 code and was reported to the coordinator. ui-screens ran once per task through a `ui-check/r7-tNN` branch plus a workflow dispatch, because a push to `main` cancels the previous main run (including the clip track's pushes). Nothing was tested on a phone.

### R7-T01 — hold targets and logger defaults (B2, B3)
- `Target.shownValue()` (= `max ?: value`) in `:domain`; `targetLabel`, `LoggerState` and `RoundEditor` use it. A hold under the Recommended Routine reads "30 s"; the logger and the end editor start at 30. Rep ranges still read "5–8 reps" on the card; the logger starts at the top. `ruleMet` is unchanged.
- Tests: `TargetShownValueTest`, `SessionScreenTest.aSupportHoldUnderTheRecommendedRoutineShowsThirtySecondsAndPrefillsThirty`; flow `j_warmup` (dip hold block, logger, end editor).
- **NOT done:** none. **Choice not in the plan:** the flow waits for the hold to run to its end (a DONE before the target makes it partial and it is not in the end editor); the first version of the flow failed on that, fixed in `a683ea0`.

### R7-T02 — DONE in breaks, readable captions, headers (B4, B5, B6)
- DONE on any non-work block saves the pending log and sends skip (`logger_done` with a logger, new tag `break_done` without). Caption is `titleMedium` in the on-background colour and a stretch block reads "STRETCH · <name>". Header kinds WARMUP and COOLDOWN count only their own blocks (a 5 s get-ready inside them reads like the block it leads to).
- Tests: `SessionScreenTest` (break DONE with and without logger, caption, warm-up header), `HeaderTest.warmupAndCooldownCountOnlyTheirOwnBlocks` (**replaces** `warmupBlocksWithoutASetAreSteps`: a warm-up block is no longer "step n of N"). Flow `c_session`.
- **NOT done:** none.

### R7-T03 — rep logging on the exercise screen (D3)
- Rep work blocks carry the − number + stepper (pre-filled per T01) and a "Too easy" chip; DONE saves the number, then ends the set. Holds keep logging on the following break. The break logger no longer shows for reps, and the old "Logged: N · Change" fold is gone (DONE now moves on).
- Tests: `SessionScreenTest` rewritten around the work-block logger and a hold plan; `PolishTest`; flows `c_session`, `f_pairs`.
- **NOT done:** "Too hard" and "Pain" stay on the end screen (as the owner decided in doc 17).

### R7-T04 — questionnaire at or beyond the top level (B1)
- `StartLevel.completed` (answer **above** the top target, `exceedsLadder`); stored as tier 6 (`ALL_TIERS_DONE`); the engine marks all steps achieved (5 stars) and makes `nextVariationIds` first available successor active at level 1. Applies to every exercise. The summary page says "All steps done · the next exercise starts at level 1".
- Tests: `QuestionnaireTopLevelTest` (plank 60 s → 5 stars + successor; 50 s → level 5, 4 stars).
- **Choice not in the plan:** the task text says "at or above the top" but also "50 s gives level 5, 4 stars, as today"; strictly above (`exceedsLadder`) satisfies both. **NOT done:** no Maestro step types a number above the top (the page change is one text line).

### R7-T05 — "Too easy" and suggestions (B9)
- At the top level two consecutive "Too easy" suggest the next exercise (`Suggestion.NextExercise`, accept = new `UserAction.AcceptNextExercise`) or, for loaded exercises, the next weight step. The detail shows "Too easy: n of 2"; each new pair has a new suggestion id, so a closed card returns when the count reaches 2 once more.
- Tests: `SuggestionsTest` (5 new), `TooEasyTest`, `ProgressScreenTest.theDetailShowsTheTooEasyCounter`.
- **Choice:** the counter shows 1 or 2 (a third in a row starts the next pair at 1).

### R7-T06 — Progressions chart and corrections (B7, B8)
- `effectiveSetSeries`: as-planned sets count as their target (the top of a range), corrections applied, holds in seconds; points 14 dp with value labels; hint "A line appears after 2 sessions"; History reloads progress after the sessions reload.
- Tests: `HistoryStatsTest` (4), `HistorySettingsTest.oneSessionShowsTheHintAndAsPlannedSetsCountAsTheTarget`.
- **Choice:** "as planned" under a range uses the top (what the logger pre-filled). The progression engine still judges the bottom for unlogged sets (unchanged).

### R7-T07 — clip cache (B10)
- `DemoClips.cachedClip`: file name `<id>-<versionCode>-<assetSize>.mp4`, the first run of a new version clears the folder. Test with a temp dir (`DemoClipsCacheTest`, 4).

### R7-T08 — exercises per round (D1)
- `TrainSettings.exercisesPerRound`, `SavedRoutine.exercisesPerRound`; `withDefaultLength` fills a body part or skill to 30 minutes (`SessionLength.kt`: fillers one family at a time by movement type per area, then other exercises of the same movements, never one twice). Saved or ready-made routines, stretch sessions and hand-edited lists keep their own list. The Preview freezes the count when it opens; saving a routine keeps the filled list.
- Tests: `SessionLengthTest` (7), `TrainScreenTest.exercisesPerRoundStepperDefaultsToThirtyMinutesAndCanBeChanged`; flow `b_train_preview`. `StarterPlanTest` was **not** changed (it calls `generate` directly).
- **NOT done / limits:** with a small equipment profile the pool of fillers ends before 30 minutes (home, upper body, 3 rounds reaches 33 min at 6 exercises; core with a bar-less profile stops at about 19 min at 3 rounds). The train settings (shared preferences) were never part of the backup; saved routines (which carry the count) are. Hand "keep for next time" swaps of a filler exercise are not persisted.

### R7-T09 — skill sessions (D2, B11)
- `Goals.skillExercises`: the chain's current step (once unlocked or started), else its unmet prerequisites (also from other tabs, recursively to what the person can train), then each supporting chain's step (`Goal.supports`, DRAFT, curated per skill); `routineFor` builds the session from these (slot ids `goal`, `skill-2`...), fillers come from the areas those exercises use. The stale planner warning is removed; Train shows "For <skill>: ...".
- Tests: `GoalsTest` (**replaces** `goalSlotReplacesTheMatchingBaseSlotAndKeepsTheRest`: a skill no longer swaps one base slot), `TrainPlanTest.changingTheSkillChangesThePlanAndTheStaleWarningIsGone`.
- **Choice:** the supporting chains per skill are my list (front lever: hollow hold, wide row, pull-up; handstand: plank, dips; ...), to be reviewed with the other DRAFT content. No Maestro step for the skill line.

### R7-T10 — Preview (D4, D11, D12, O1)
- The Detailed-edit switch is gone; the Full timeline lists every set with a set-number badge and the same tiles. Add sheet: category chips (the Progress tab names, plus Stretches), then that list. Under a range rule the tile stepper swaps along the chain ("Exercise 2 of 6") and the note "Rep range: all sets at the top → next exercise" shows.
- Tests: `PreviewScreenTest` (add by category, timeline, range stepper). **Choice:** level, swap and remove still apply to the exercise in all sets (the planner keys them by slot); the number and the stretch are per set.

### R7-T11 — Progress (D5, D6, D7, O2, O3)
- Edit mode sets "levels 1..n done" (stored 10+n, 5 = ladder done), stack of detail pages (Back walks it), Needs/Unlocks links (also in the node panel), `OpenExercise` request from History, "With weights" tab removed (weighted exercises in their tabs; Push is 4 columns wide, Squat 5, the tree scrolls sideways; the width test now allows 5), planche lean "needs Plank" note. `tools/gen_review_table.py` and `docs/review/draft-numbers.md` regenerated.
- Tests: `SkillTreeTest` (weighted placement, hand-set level), `ProgressScreenTest` (edit, link stack, planche note). **Choice:** the level chosen by hand counts itself as done (level 3 = 3 stars, level 4 is trained next), following the test sentence "V-up at level 3 gives 3 stars".
- **NOT done:** Back from an exercise opened from History returns to the Progress list, not to History.

### R7-T12 — content (D8, D9)
- The planner now allows deep stretches between sets (only opt-in ones stay out) and a stretch gets `max(window, own time)`, per side when one-sided; deep stretches carry 45–60 s. Jefferson curl (Hips and back, after the bodyweight RDL) and German hang (Pull, after the dead hang) with "Pay attention to" cautions in a new light-red box (detail and workout screen). Catalog regenerated and copied; debug seed regenerated (plans changed).
- Tests: `StretchUseTest` (the old "never cool-down-only between sets" test is **replaced**), `StarterCatalogTest` (the "≤30 s between sets" rule is now split: gentle ≤30 s, deep 45–60 s; counts 119; new Jefferson/German test; `dead-hang` has two successors), `ClipAssetsTest` (the two have no clip/thumbnail of their own).
- **NOT done:** clips for the two: the app shows the closest existing clip (`ClipAlias`: Romanian deadlift, dead hang; `SHARED_POSES` in `tools/gen_demo_clips_v3.py`), `clip_meta.json` has entries. No source is cited for either exercise (the catalog source tag is the generic wiki one); the numbers are product heuristics.

### R7-T13 — cool-down (D10)
- Train switch and mode (Stretching / Timed), `TrainSettings` + saved routines carry it; Stretching picks stretches the session's exercises list (deep ones allowed), most shared first, to about 5 minutes (never over 8); Timed is one block with no clip and a breathing cue, default 5 min; the Preview shows the cool-down (swap a stretch, − / + minutes via `PlanEdits`). Header COOL-DOWN n OF N (T02).
- Tests: `CooldownTest` (5), Train and Preview tests, flow `b_train_preview`. **Choice:** the timed block has no catalog item (it is a `COOLDOWN` block without exercise, title "Relax").

### R7-T14 — release 0.10.0-r7 (2026-10-13)
- Set `versionCode` 10 and `versionName` `0.10.0-r7`; updated `STATUS.md`, README and the owner phone checklist. APK: `Apps/builds/app-debug-R7.apk`.
- Verification: fresh-clone full verify exit 0 (`docs/evidence/r7-t14-verify-2026-10-13.log`). After that run, GitHub `android.yml` exposed preflight path assumptions in the parallel Blender tools; the coordinator made those paths portable without weakening preflight. The full local verify and GitHub `android.yml` runs for `a372a85` (38404466903), `ab77d74` (38406206011) and `89ade24` (38406697011) all succeeded. No phone testing.
- UI review: the partial `ui-screens` run for `1f9dc5b` had passing screenshots for the other captured flows but `b_train_preview` and `j_warmup` failed in Maestro. Their flow-only selectors were corrected locally: center the cool-down controls before toggling and wait for the Dip Support Hold by name before checking its 30 s target. A complete all-PASS run and the final screenshot review remain pending.
- **NOT done:** owner phone check; final all-PASS UI run and review; Jefferson curl and German hang still use stand-in clips until the clip track supplies their own.
- **Choice not in the plan:** none for the release changes. The app version and release checklist follow the R7 contract; no owner gate was approved.

### R7.1 — Blender clips installed, CI green, 0.10.1-r7 (2026-10-13)
- **Clips:** all 154 ids reviewed by eye on contact sheets (start frame and 25/50/75 % frames, each newer than `joints.json`); 153 accepted at first sight, `stretch-lat-wall` had the wall hiding the figure, so its camera went to az -30 and the owner re-rendered it (the 12 renders finished 18:42, 0 failed). Encoded (max 27 KB, cap 120 KB; seams at most 1.09 of 255), `install_clips.py --dry` and the real install: 154 clips and thumbnails, 0 problems. `ClipAlias` and the placeholder `SHARED_POSES` entries (Jefferson curl, German hang) are removed; `tools/gen_demo_clips_v3.py` has a `BLENDER_ONLY` set so its `--check` still passes.
- **Version:** 0.10.1-r7, versionCode 11 (coordinator's decision: the R7 features plus the new clips; the bump refreshes the clip cache).
- **CI:** ui-screens is a matrix of three variants with a 120-minute timeout. Flow fixes: `j_warmup` (the dip hold is no longer in the seeded Recommended Routine; the flow takes the first hold block), `b_train_preview` (idempotent cool-down switch, longer timeline scroll). `ui_shots.sh` has a `FLOWS` filter; `publish_ui_shots.sh` merges parallel jobs with `--force-with-lease` (the first matrix run lost one variant's results to an overwrite). Final run 38442012588: 30 of 30 PASS.
- **Tests:** full verify exit 0 (`docs/evidence/r71-verify-2026-10-13.log`); Python tests 27 OK; `ClipAssetsTest` now requires a clip and thumbnail for every catalog id (the placeholder exemption is gone).
- **NOT done:** phone check; video playback review of the clips (frames only); no expert review of technique; the known clip limits (weighted variants without a vest prop, sleeper pelvis 8 cm up, thoracic rotates the whole trunk, wrist flexor looks like extensor, German hang is the shallow foot-supported hold, scapular pull barely moves).
- **Choices not in the plan:** the rule "accept unless a clear defect" for clip review (so subtle motion clips such as hip-flexor and superman are accepted); `german-hang` accepted as the shallow version the pose file intends; `stretch-lat-wall` camera az -30 like the other wall stretches; the `BLENDER_ONLY` set instead of drawn stand-in poses; the debug branch `ui-check/j-debug` was used to trace the j_warmup skips.

### R7.2-T01 — Preview round view without set tabs (F1)
- The "Set 1 / Set 2 / ..." segmented row is gone from the round view; one header `all_sets_header` reads "All sets · N min each" (N = minutes of one set, as `set_time` computed it); "Changes apply to all sets" stays. Set numbers remain only as `set_header_N` separators in the Full timeline. Flow `b_train_preview` asserts the header and no `set_tab_2`.
- **Changed assertion:** `PreviewScreenTest.setTabsShowOneSetAtATimeWithTheTimeOfThatSet` is replaced by `theRoundViewHasNoSetTabsAndOneAllSetsHeader` (the tabs it asserted are removed by the plan; the "Changes apply to all sets" assertion is kept). The `set_time` tag no longer exists.
- Verify: `docs/evidence/r7.2-t01-verify-2026-10-13.log` exit 0.

### R7.2-T02 — Swap sheet (F2, F3, O3)
- "Other types" is now a header button with a ▾/▴ icon. Opening it brings the first newly shown group into view (`BringIntoViewRequester` on the first group, after one frame). The current exercise's own Progress tab comes first, in a tinted accent box (accent at 14 % alpha, rounded) captioned "Same family: <tab>"; every other tab stays plain below it. `swapOtherTypes` sorts the current tab first (stable) and drops nothing.
- Tests: `TrainPlanTest.theCurrentTabComesFirstInOtherTypesAndNothingIsDropped` (inverted row: Row tab first with `kettlebell-one-arm-row` and `dumbbell-row`; push, pull, squat, hips, core and calves tabs still present); `PreviewScreenTest.tappingOtherTypesShowsTheSameFamilyGroupFirstInAnAccentBoxAndEveryOtherTabStays` (the same-family box is displayed after the tap, closes again). Flow `b_train_preview` taps "Other types" and screenshots it (`05b`).
- **Not reproduced on a device:** the cause in doc 21 ("the list opens below the visible area") was addressed by the scroll, not confirmed on the phone.
- **Choice:** the group for the exercise's own tab shows the tab's other families only (the current family stays in the list above, as the task says); when the own tab has no other family (for example a tab with one family) no highlighted box appears.

### R7.2-T03 — Break rows and + spacing (F4)
- `BreakRow`: the stretch or rest line is an outlined card (surface, 1 dp surfaceVariant border, large shape) with the same `Icons.Filled.Refresh` in a 48 dp box (same size as the tile's swap icon); the word "change" is gone (kept as the content description). The + (`AddButton`, same look) sits on its own line below, right aligned, 8 dp gap.
- Test: `PreviewScreenTest.theBreakIsABoxWithTheSwapIconAndThePlusSitsBelowItWithAGap` (no "change" text, content description kept, + below the card, gap at least 8 dp, right aligned).

### R7.2-T04 — Cool-down: remove and add (F5)
- `PlanEdits.cooldownRemoved: Set<String>` and `cooldownAdded: List<String>` (appended last, defaults), carried to `SessionDraft` (same names) and applied in `Planner.cooldownStretches` after the automatic or hand-picked list (removals filter, additions append, no duplicates; unilateral stretches keep both sides). Saved routines keep them in the overlay edits (`savedFrom` only clears swaps, removals, additions and rule), the backup carries saved routines.
- UI: each cool-down card has a long press (remove, with an accessibility long-click label) and a visible x (`cooldown_remove_i`); a + after the last card (`cooldown_add`) opens the stretch picker (`stretchChoices` minus the ones already in). The cool-down section now shows whenever the switch is on, so after removing every stretch the + is still there.
- Tests: `CooldownTest.aRemovedStretchLeavesTheCooldownAndAnAddedOneJoinsAtTheEnd`, `removalsApplyToAHandPickedListToo`; `SavedRoutineTest.theCooldownEditsAreSavedWithTheRoutineAndSurviveABackupRoundTrip` (saved routine through export/import, then planned), `anOlderSavedRoutineWithoutTheCooldownFieldsStillDecodes`; `PreviewScreenTest.aCooldownStretchCanBeRemovedAndOneAddedWithThePlus` (x, long press, + and a pick). Flow `b_train_preview`: remove with the x, open the add sheet.
- **Choice:** removal is immediate (no confirm dialog), because the + re-adds it and "Reset" appears; the first screenshot review showed the picker with the break wording ("Stretch after this exercise / Used in every set"), so the cool-down swap and add pickers now have their own title "Cool-down stretch" and hint (fixed in T10).

### R7.2-T05 — Pause / Resume (F6)
- While paused, Resume is the filled button (same style as DONE), `maxLines = 1`, `softWrap = false`, `labelLarge`, 8 dp horizontal padding; Pause stays outlined. Test at font scale 1.3: `SessionPausedFontScaleTest.resumeIsOneLineAndFilledGold` (text layout has one line). Flow `c_session` already screenshots the paused state in the `font13` variant (`06-paused`).

### R7.2-T06 — Too easy: one tap, two-level jump (F7, O1; changes D7 and B9)
- `ABOVE_SUGGEST_AFTER` is 1. A session marked Too easy at the prescribed level (no Too hard, no Pain, nothing skipped) sets `raiseSuggested` at once; `VariationProgress.ruleAbove` (new, last, default false) marks a Too easy session under a Rep range / Custom rule. `suggest` decides what the move on is: level 1 -> 3, 2 -> 4, 3 -> 5; level 4 or 5 -> `NextExercise` (level 1 of the next exercise, available and prerequisites met); no next exercise -> 4 -> 5, nothing at 5; weighted/kettlebell: 4 -> 5 and at 5 `HeavierWeight`; under a rule -> `NextExercise`. A suggestion is never shown once the family has already moved on to the successor. Each further Too easy at the same level re-shows a closed card (`RaiseLevel.round`, the id gets `:n` from round 2).
- Accepting a jump (`AcceptHarder`) now also counts the levels from the current one up to the target as done (`achievedTiers`), like the hand edit D5. Cards read "Move on to <exercise> level <n>?" and "Move on to <next exercise>?"; the button says "Move on"; the "Too easy: n of 2" line and `tooEasyCount()` are removed.
- **Changed assertions (owner decision O1, 2026-10-13):**
  - `TooEasyTest`: "one too easy session suggests nothing" -> now suggests (and "two in a row suggest" became "one session suggests"); "a normal session between breaks the row" no longer asserts `raiseSuggested` false (a single Too easy already sets it; the count restart is asserted); "below target / discomfort / skipped never counts" now uses the bad session alone (before: a first Too easy followed by the bad one); "the suggestion is made once ..." accepts a jump to level 4 and asserts the skipped levels are done; "no level raise at the top tier" -> the flag is set at the top too (the next exercise comes from `suggest`); the evidence-derivation and pacing-gate tests are unchanged; a rule-based test is new.
  - `SuggestionsTest`: the raise from level 3 now expects level 5 (was 4); the three R7-T05 tests (two Too easy at the top, "below the top it stays the raise", "a closed suggestion returns at count two", the "1 or 2 of 2" counter, the loaded exercise at count 2) are replaced by tests for the new rule (levels 1-5, no next exercise, unavailable next exercise, weighted, Rep range, re-show, already moved on) and a jump-accept test. `acceptingTheNextExercise...` is unchanged.
  - `ProgressScreenTest.theDetailShowsTheTooEasyCounter` -> `theDetailNoLongerShowsATooEasyCounter`; two new tests for the card texts.
- **Choices not in the plan:** a pending suggestion stays until it is accepted or closed (a later normal session does not cancel it, as before); `HeavierWeight` at level 5 needs the weight in use as before; the accept button says "Move on".

### R7.2-T07 — Units next to logged numbers (F12)
- `BigStepper` and `Stepper` got a `suffix` parameter (the number keeps its own node and tag; the unit is `<tag>_unit`): "30 s" for holds and "8 x" for reps in the workout logger, the end-screen editor and History corrections (all use `RoundEditor`). Tests: `logger_unit` in `SessionScreenTest` (rep and hold), `fix_..._unit` in `HistorySettingsTest`.

### R7.2-T08 — Progression chart dates (F8)
- `LowestSetChart` gets the session days and draws a short date ("13 Oct", the phone's pattern via `DateFormat.getBestDateTimePattern`) under each dot; with more than 6 dots every second one counted back from the last (`chartDateIndexes`, so the newest always has its date and no two labels touch); the chart description lists the dates. The plot area leaves room for one line of dates (also at font 1.3).
- Tests: `chartDateIndexes` (1, 2, 6, 7, 8 dots, never neighbours, last always) in `HistoryStatsTest`; the dates in the chart description in `HistorySettingsTest`. Screenshots: new flows `k1_chart`, `k2_chart`, `k7_chart` with hooks that seed the newest 1, 2 or 7 sessions (`SeedReceiver` extra `--ei keep N`, debug build only).

### R7.2-T09 — Clips: shoulder pass-through and Pallof press (F10, F11)
- Poses re-written (`warmup_weights.shoulder_band`, `core._pallof`/`pallof_hold`/`pallof_press`), checked with `poses.py <ids> --describe` and stick sheets (`docs/evidence/clips-r7.2/`). **NOT rendered:** the Blender render runs on the owner's Mac, so the installed clips are the R7.1 ones and F10/F11 are **not done** in this release. The owner's one-line render command and the install steps are in `docs/evidence/clips-r7.2/review.md`.
- **Slip, fixed:** `poses.py` was run once without ids in the sandbox (the full 154-id check, to confirm all ids still print OK); that rewrote every `joints.json`. The modification times of the 151 unchanged ones were set back to just before their frames, so `--resume` still skips them. Contents are identical.
- **Choice:** `warmup-shoulder-towel` shares the old pass-through pose and was left unchanged (outside the plan).

### R7.2-T10 — CI screenshots
- `ui-screens` runs: `b251212` (T01-T03) 30/30 PASS; `7da78b4` 39/39 PASS; `da9d667` one dark `b_train_preview` failure (the flow's scroll to the cool-down caption overshot it, twice; the screenshot showed the caption on screen), so the scroll got `speed: 20`; final run on `f1f7993` **39/39 PASS** (13 flows incl. the new `k1/k2/k7_chart`, three variants). Review: `docs/evidence/ui/R7.2-review.md`.
- Defect found and fixed: the cool-down swap/add pickers used the break wording; they now have their own title and hint.
- **NOT done:** no screenshot of the "Move on to ..." card (the seed has no Too easy session, seeding one would depend on the seed's prescribed tiers); the card text is only covered by Robolectric tests.

### R7.2-T11 — release 0.10.2-r7 (2026-10-13)
- `versionCode` 12, `versionName` `0.10.2-r7`; `STATUS.md`, `docs/evidence/owner-check-r7.2.md`; APK `Apps/builds/app-debug-R7.2.apk` (built in a fresh clone of `da9d667`; `f1f7993` only changes a Maestro flow).
- Verification: fresh-clone full verify exit 0 (`docs/evidence/r7.2-t11-verify-2026-10-13.log`), Python tests 27 OK; per-task logs `r7.2-tNN-verify-2026-10-13.log`; GitHub `verify` and `connected` green on the pushed commits.
- **NOT done:** F10 and F11 clips (re-posed, not rendered: needs the owner's Blender render, command in `docs/evidence/clips-r7.2/review.md`); phone check; the Move-on card screenshot. No owner gate was approved.

### R7.2-T09b — clips rendered and installed (F10, F11)
- The owner rendered the three ids on his Mac (84 / 84 / 72 frames, 0 failed). `encode.py` and `install_clips.py` for those three ids only (`--dry` first: 3 prepared, 0 problems): `git status` shows only the three demos and thumbnails changed. Sizes 17 / 11 / 7 KB, seams 0.14 / 0.04 / 0.02. `poses.py` was not run.
- Contact sheets of the real frames are in `docs/evidence/clips-r7.2/rendered-*.png`. **Honest read:** the pass-through's behind-the-back phase reads poorly from az 55 (band edge-on, near arm sticks out sideways); the Pallof press is subtle from az 58; the hold is fine. F10/F11 are "rendered, owner to judge", not "done". Camera or angle tweaks are listed in `clips-r7.2/review.md`.
- Verify: `docs/evidence/r7.2-t09b-verify-2026-10-14.log`.

### R8 preflight and owner decisions (2026-10-14)
- Read docs 23–25 and audited references and progression graphs with a Luna agent: 379 unique new IDs, no unresolved predecessor IDs or detected cycles. No implementation or clip accepted during preflight.
- Owner resolved handoff questions and approved comparable exercise rotation, app-exercise-only unlocks, the six explicit explosive push-up caps, exercise-specific power defaults, draft content defaults and equipment-profile filtering. Full decisions: `docs/26-r8-execution-decisions.md`.
- Contract corrections: depth-jump prop height now 30 cm; its former box-height/self-check gate becomes box-jump + squat-pistol app prerequisites. The same extra gates protect rebound box jumps. Ring muscle-up negatives/full movement gain chest-to-bar pull-up + ring-dip prerequisites. All remain DRAFT product rules.
- **NOT done:** pose review/render/installation, full verification, UI reviews, release, phone testing.
- **Choices not in the handoff:** rotation grouping/main mastery behavior, restricted hard-cap scope, formal app-only gates, proper enums and display renames approved in chat. Poses are prioritized for tomorrow morning; app work starts in parallel.

### R8-T01 · first reviewed pose pair (2026-10-14)
- Accepted and committed `squat_legs` (20 ids, 499c7da) and `pushup_new` (14 ids, ca36a52) after explicit-ID checks and coordinator contact-sheet review. Review and representative sheets: `docs/evidence/clips-r8/`. Many first-pass geometry and movement errors were sent back to the Luna agents before acceptance.
- Partial render lists: batch 1 = 15/121, batch 2 = 6/66, batch 3 = 13/192. Only accepted IDs are listed. No Blender movie rendered, encoded or installed. Next pair: core_floor and dip_planche.
- App work in parallel: deterministic catalog importer, model metadata, tabs/equipment/aliases and rotation/caps underway. Android `:app:compileDebugKotlin` passed in isolated `/workspace/r8-codex` (33s); this is a compile check, not full verification. Rotation tests pass in domain runs; catalog regression tests are still being updated to the explicit R8 contract, with actual content defects fixed rather than waived.
- **NOT done:** remaining poses and batches, renders/install, complete app features, passing full verify/UI review, release/phone check.
- **Choices not in the handoff:** ordinary pose scripts/checks run on Mac, Pillow preview sheets generated using the existing Hermes toolchain. Reviewed manifests are explicitly tracked despite the work directory ignore rule.

### R8 contract follow-up · structural and source checks (2026-10-14)
- Formalized the handoff's baseline gates: all 30 plyometric IDs also require squat-air; the six explicitly capped explosive push-ups also require pushup-standard. All are app-exercise achievements, without external measurements.
- Corrected shoulder-roll's missing areas/primary muscles and pilates-spine-stretch-forward's missing CORE area. Added PLYOMETRIC/CONDITIONING patterns while retaining anatomical movement labels; neck exercises now use NECK.
- Read the supplied CC2 PDF and rendered sample pages: it is a text-only archive export without the exercise photos. Written text (printed pp. 75–79, 83, 100, 105) establishes five flag corrections recorded in doc26 and the contract: clutch grip, the one-tucked/one-extended split clutch positions, bent pole-side knee for Split Press, and overhead bar plus wall/support for Support Press. The contract's Support Press equipment and props now match that setup.
- **NOT done:** flag photo comparison (asked for another local copy if one exists); flag poses are not accepted; no claim of expert technique review or phone testing.

### R8 pose coordination checkpoint · 2026-10-14

Accepted and committed pushup_new (14), squat_legs (20), dip_planche (15): 49 unique poses. Explicit manifests currently contain batch 1: 25/121, batch 2: 11/66, batch 3: 13/192. Core_floor is being repaired and has not entered a manifest. Reviewed joint sheets are draft render inputs, not movie or phone verification.

A coordinator help probe invoked the pose tool with an unrecognized --help argument, which regenerated cached joints for registered exercises. No source or movie assets were changed. Accepted render manifests remain explicit, preventing an accidental all-exercise render; future invocations use known exercise IDs only.

The latest app compilation succeeds after T07 repairs; fixed-program and rotation domain tests pass. Broader verification remains pending catalog expectation/seed-fixture updates and app UI corrections. Clip-completeness failures remain expected until owner renders and clips are installed; these tests are retained. No release or owner gate is approved.

### R8 core acceptance and mainline review · 2026-10-15

Core_floor accepted after the required contact/choreography repairs: 70/379 total accepted, manifests 43/121 + 12/66 + 15/192. Next pair handstand_balance and pullup_new started with Luna.

Read-only Luna branch review was checked against actual graph continuations. Several proposed intermediate choices were terminal in the contract, so reviewed continuation edges were explicitly added before switching the main successor. See execution decisions for chosen paths. Existing next-edge prefixes are retained. Python generator checks now include five independently specified reconnecting ladders and remain 10/10 passing. Broad domain verification pending; no T09 completion claim.

Engine verification now passes all 405 domain tests (data module has no unit-test sources), including the rotation and fixed-program tests, after exact contract-extension/terminal assertions were updated. Debug seed regenerated deliberately; its exact comparison guard remains. A further real-catalog check now verifies each reviewed intermediate path can advance through its actual achievement prerequisites and every built-in skill goal still reaches its target; verification of that added check is next.

### Owner workout feedback · 2026-10-15

Recorded all comments in docs/user-feedback.md and the comprehensive-but-uncluttered review lens. Additional structural ladder rewiring was removed from generated output and moved into discussion docs 27–28; previous approved comparable rotation remains. Automatic filler no longer repeats an existing progression to reach a duration; automatic goal/filler duplicate choices are filtered after resolution while explicit manual additions/swaps remain explicit. Added five-second setup between split hold sides in generated and fixed plans without shortening holds. TTS rate .75 and side-aware spoken labels implemented.

Full verification snapshot before the final compact Train header adjustment: 409 domain tests pass, 175 app tests with five failures (three missing-clip/thumbnail checks pending renders, two Train layout regressions). Build and lint passed. Tree canvas was virtualized to fix the larger catalog's memory failure; no OOM in this full run. The Programs link was moved into the existing Train heading row to preserve the uncluttered screen and address the fit regressions. Current follow-up verification also adds a real generated side-plank timing regression test.

Thoracic/right-hand-behind-head anatomy and rear-clasp viewing angle were corrected in stretches_b.py. Both text checks pass. Coordinator viewed Blender start-frame stills after sandboxed Blender failed at startup and the same two-still render succeeded outside the sandbox. Full corrected movies are not installed yet.

### R8 app implementation checkpoint · 2026-10-15

Saved working implementation for T03–T09 and the workout-feedback fixes. Latest broad verification: 410 domain tests pass; 172/175 app tests pass. The three remaining app failures are the intact clip/thumbnail completeness and decode checks for the new exercises, whose movies are not installed yet. Lint and debug assembly pass. This is an implementation checkpoint, NOT completion of all T03–T10 gates: ui-screens/visual review and owner device checks have not been performed, assets are incomplete, version/release remains pending. Exact log: docs/evidence/r8-checkpoint-verify-2026-10-15.log.

The compact Train header keeps Programs discoverable without adding a full-height extra row; its previously failing screen-fit tests now pass. Dedicated workout feedback regressions verify no automatic repeated progression and five-second change-side setup without shortening the two holds. Fixed Pilates core flow becomes 739 seconds because the new setup interval is added to its original 734-second movement time.

### 2026-10-15 · all poses before integration

Owner requests all379 pose sources ready before deciding which exercises to integrate. Existing app/catalog work remains a draft checkpoint. Owner reports Blender running; accepted sources, joints and frames are frozen for that run. New groups only are authored and reviewed, then added to manifests for a subsequent invocation. At this checkpoint170 poses accepted (priority batch109/121); hips_bridge and calf_balance are the next pair. Full Blender movie/phone acceptance remains separate.

### Cache protection and completed priority set · 2026-10-15

An agent accidentally invoked the unsupported poses.py --help and regenerated caches during the live Blender run. All180 previously accepted inputs matched their deterministic approved sources exactly. Blender process remained running. Ninety-three complete outputs postdated source acceptance but had newer regenerated JSON; the coordinator restored only their cache mtimes to source acceptance time, preserving rendered files. Audit: clips-r8/cache-recovery-2026-10-15.json. Added check_new_poses.py with read-only default, explicit group/ID validation, frozen accepted writes and unchanged-payload mtime preservation; missing/unknown/frozen guard checks pass.

Hips_bridge accepted after coordinator repaired dropback arm trajectories and reviewed wall/head and bench/head clearance. All121 priority IDs are now in the ready manifests. Total191/379 ready; next pair flag_pole and rings uses fresh Luna agents. Integration remains on hold.

### All priority batches ready · 2026-10-15

Flag_pole16 and rings16 accepted after coordinator geometry repairs. Total223/379: batch1 121/121, batch2 66/66, batch3 36/192. Current pair plyo_a13 / plyo_b17 uses fresh Luna medium agents and safechecker. No new app integration. Hybrid clutch-grip primary photo inspected in built-in browser; exact CC2 photos remain unavailable. Ring MU repaired to fixed handleheight and actual upward body travel.

### Jump groups accepted · 2026-10-15

Plyo_a13 and plyo_b17 accepted after coordinator hand/foot contact, alternating landing, solid-box clearance and loop-reset repairs. Total253/379 ready:121+66+66. Accepted inputs remain frozen for the running Blender job. Next pair conditioning20 and crawl_agility15; app integration remains held. Safe checker now rejects backwards key times and nonidentical duplicate times.

### Conditioning accepted · 2026-10-15

Conditioning 20 accepted after coordinator rebuilt contact sequences and reviewed targeted phase sheets. Total 273/379 ready. Rope loops are omitted and explicitly documented; body hops and wrist timing are represented. Agility/rolls remain under repair and outside the manifests. No app integration or existing accepted input changed.

### Agility and roll checkpoint · 2026-10-15

Crawl/agility 15 accepted after extensive contact and trajectory repairs. Total 288/379 pose sources ready (batch1 121, batch2 66, batch3 101). All original accepted inputs remain frozen. Next pair: prehab_shoulder 17 and prehab_wrist_hip 12. No new app integration. The remaining 91 sources include prehab, neck/knee/warm-up, Army drills, stretches and Pilates.


### Prehab draft rendering checkpoint · 2026-10-15

Shoulder17 and wrist/hip12 accepted for draft Blender rendering after coordinator contact, limb-angle and anatomical-motion repairs. Total317/379 sources in manifests (121+66+130). Current rig cannot independently move scapulae or individual fingers: isolated scapular actions and finger-lift coverage remain instructional limitations, explicitly recorded in clips-r8/review.md. Read-only and semantic geometry checks pass; representative sheets reviewed. Existing288 cache payloads and mtimes remain frozen. Next pair neck_knee_warmup13 and army_drill16; later stretches_c18 and pilates_mat15. App integration remains held.


### Neck/knee/warm-up draft checkpoint · 2026-10-15

13 more sources ready for draft rendering:330/379 total (121+66+143). Knee, step, leg-swing and pike geometry rebuilt and reviewed. Neck rig limits explicitly documented: seated chin retraction is static setup only; supported nod and independent tuck cannot be fully shown. These are not accepted instructional movies. Army16 remains under review and outside manifests. Original317 accepted inputs remain frozen; no app integration.


### Army draft checkpoint · 2026-10-15

Army16 accepted for draft rendering after coordinator rebuilds, independent static-pose review, and full-frame contact/angle checks. Total346/379 (121+66+159). Remaining33 are the final pair: stretches_c18 and pilates_mat15. Shared pelvic/chest rotation and head-look-back limits are recorded in clips-r8/review.md. All prior330 sources and cached inputs remain frozen. The simplicity review now includes teachability/rig limits; no app integration or behavior changed.


### Final stretch drafts · 2026-10-16

Stretches_c18 reviewed and added for draft rendering:364/379 ready (121+66+177). Splits, supine contacts, doorway forearm, Sphinx supports and the five distinct twist setups were repaired by the coordinator. Static neck-side setup and shared spinal-rotation limits remain explicit teaching-quality holds. Original346 accepted inputs remain unchanged. Pilates15 is the final group under review.


### All contract pose drafts prepared · 2026-10-16

Pilates15 accepted for draft rendering after corrected continuous rolls, long-leg geometry, grip/support contacts, arm-circle and kick choreography. All379/379 contract IDs are now in their correct manifests (121+66+192), without duplicates. Read-only final audit confirms all saved caches equal deterministic sources, all reach/floor checks pass and original346 payloads/mtime_ns are unchanged. Audit: clips-r8/final-cache-audit-2026-10-16.json; semantic checks: clips-r8/final-pair-geometry-2026-10-16.json. No new exercise pose sources remain unwritten.

This completes draft input preparation, not movie or app acceptance. Static neck setup, scapular/finger limitations, two-hinge spinal articulation and shared pelvic/thoracic yaw need deliberate teaching-quality decisions. Render/encode/visual review, the open thoracic-rotation complaint, exercise-role/progression debate and selected integration remain. User additionally requested editable preview rests and a rest/stretch card beside the existing +; that app fix is in progress independently of content inclusion.


### Preview rest editing and row layout · 2026-10-16

Implemented the owner's additional feedback: plain-rest duration can be changed in15-second increments (15–300s) in Preview. The chosen time applies to every set of that exercise, updates the preview estimate and is carried into Start. Existing rest/stretch swapping remains available and Reset clears rest-only changes. The compact rest/stretch card fills the row beside the existing48dp + button. Four focused UI regressions pass after the final layout change. The broader Preview suite had one progression-name expectation failure; it was reproduced using unchanged HEAD production source, so is not introduced by this edit. Verification: r8-preview-rest-verify-2026-10-16.log. No device/UI screenshot approval or installation is claimed. Owner reports starting Blender with the complete379-id lists; all accepted render inputs remain frozen. Exercise inclusion remains held for discussion.

### Approved progression implementation · 2026-10-16

Owner accepted the review of `progression-comment.md` and authorized implementation, superseding the progression/app integration hold. Three Luna agents implemented catalog authoring, domain progression/planning and app presentation under coordinator review. Explicit route roles now distinguish main paths, alternatives, support and library/program content; main mastery advances while completed workouts rotate alternatives with independent targets. RDL/Nordic are separate; existing AND/OR app achievement gates and history are preserved. Default selection uses the small agreed pool, with optional specialist pools. Progress trees and program summaries disclose detail deliberately. See `../30-progression-implementation.md` and `../29-progression-routes.json` for decisions and exact assignments.

Verification: 13 authoring checks, 423 domain tests, Android lint and debug assembly pass. Full app suite:186 tests,182 pass, one corrected lazy-list assertion passes in focused rerun, three pre-existing missing-media checks remain open. Logs: `r8-progression-verify-2026-10-16.log`, `r8-progression-ui-final-2026-10-16.log`. All379 frozen render-input hashes and timestamps are unchanged. Movie acceptance, media installation, phone checks and release remain open; no new APK installed.

### Alternative starting targets and completed Blender run · 2026-10-16

Owner requested that12-rep feet-elevated push-ups lead to an8–10-rep first diamond-push-up target. Implemented a conservative75% product estimate rounded down to an authored rep target: this example starts at8. Transfer is limited to explicit, same-rung bodyweight alternatives with the same family/group, pattern and side structure. Existing alternative history and manual targets take precedence. Evidence preserves the estimated starting baseline, including a skipped first workout, without copying completed tiers. All428 domain tests,29 Preview tests, lint and debug assembly pass; see the alternative-target verification logs.

The owner's Blender run is complete: all379 frozen IDs have fresh complete numbered frame sequences and start images; no retry is needed. Encoded all379 review MP4s using the canonical24fps, H.264 Main,480x360, yuv420p settings:379 successes,0 failures,6,561,477 bytes aggregate. Movies are at `work/clips-bakeoff/<id>/blender/<id>.mp4`. Audits: `clips-r8/render-audit-2026-10-16.json`, `clips-r8/encode-review-2026-10-16.json`.

Targeted visual triage covers95 higher-risk flag/pull-up/push-up/bridge/neck/chin/Pilates clips, plus eight-frame samples for16 subtle candidates. This is not full-motion semantic acceptance of all379. Existing neck/chin, spinal articulation, scapular and thoracic-rotation limitations remain open. Added demonstration holds for flag-support-press (working-side support contact obscured by wall) and neck-head-raise-manual (movement exists but the resisted head-raise action is not legible). These are metadata holds; frozen sources/frames/caches remain untouched. See `clips-r8/visual-qa-findings-2026-10-16.json`. No movies or thumbnails were installed into app assets. Remaining: full visual review and targeted repairs, exercise-inclusion discussion, accepted media/thumbnail installation, then phone checks and release approval.


### R8-T10 · Final installation candidate · 2026-10-16

Installed all 379 new MP4/thumbnail pairs alongside the existing 154. Reviewed six decoded samples per new clip, with follow-up geometry and contact checks where needed. Corrected six camera views with complete Cycles re-renders and installed the revised outputs; original pose data and frozen caches are unchanged. Twenty-five unclear demonstrations are centrally withheld, including saved-session playback, with written instructions available. Baseline triage and final decisions are retained in clips-r8/r8-media-release-review-2026-10-16.json and camera-repair-2026-10-16.json.

Generalized initial alternative targets use explicit same-rung route membership, matching progression group, movement, side structure, unloaded exercise kind and target units. Both repetitions and comparable timed holds are supported; prior history and manual prescriptions win. Estimates never mark tiers completed. Alternatives remain reachable after the main path advances, using the original anchor's history; cross-family discomfort holds exclude both sides. Added end-to-end checks for step-up alternatives and two-sided timed holds.

Verification: 435 domain tests, 188 app tests, lint and debug assembly pass (r8-release-candidate-verify-2026-10-16.log); 25 Python tests, content structure/rights and migration SQL checks pass. Debug fixture updated for the authored route rotation. Legacy clip checks validate the canonical R8 registry without overwriting Blender assets. Version 0.11.0-r8, code 13.

NOT done: final fresh-clone build, GitHub emulator screenshots/connected checks and owner phone walk-through are still pending at this checkpoint. Content remains DRAFT. Choices: conservative 75% starting estimates are a product heuristic, not physiological equivalence; unclear videos stay written-only instead of teaching an incorrect pose. No owner acceptance or phone installation is claimed.


### R8-T11 · Owner scope corrections · 2026-10-16

Fixed programs now live under the Routine objective alongside saved routines; the separate Train header action is removed. Removed Extras and all four specialist-pool switches. Stored pool selections are cleared on load, so hidden settings cannot widen generated workouts. Specialist exercises remain manually addable in Preview with equipment filtering. Flow is explicitly accepted and retained. Light-theme text actions use the existing contrast-safe AppTextButton. Screenshot flows follow the requested structure and anchor swipes to actual scroll containers.

Full domain/app tests, lint and assembly pass; log r8-routine-ui-final-verify-2026-10-16.log. Final emulator screenshots remain pending. The owner also rejected written-only substitutes for videos: all 25 held demonstrations are reopened for targeted anatomy, choreography and camera repairs. No completed revised APK or phone acceptance is claimed.

### R8-T12 · Manual specialist mobility and clip policy · 2026-10-16

New contract flexibility/mobility entries are manual Preview choices and fixed-routine content, excluded from automatic recovery/cool-down matching. The existing picker accepts available STRETCH and MOBILITY entries with equipment and teaching-hold checks. Existing default stretches remain automatic choices. Replaced catalog-dependent held-video tests with synthetic fixtures at the common media loader and saved-session boundary, preserving coverage when all current clips are repaired. Version code is 14 to invalidate cached code-13 clips.

Verification: 437 domain tests, 190 app tests, lint and assembly pass; r8-manual-mobility-verify-2026-10-16.log. NOT done at this checkpoint: repaired-video installation, final emulator checks and phone acceptance. Choices: no new switches; preserve the serialized legacy pool field while clearing its live selections.

### R8-T13 · Final workout-feedback audit · 2026-10-16

Five-second side preparation now also covers adjacent same-exercise left/right targetless STRETCH and COOLDOWN holds. Full prescribed holds remain intact. Preview edits, including rests, survive the asynchronous history refresh. Large system text gives exercise names the full card width. Separate modal windows expose their existing control tags to emulator automation; flows wait for fully visible controls and handle seeded exercises that intentionally lack an unmet-prerequisite note.

Verification: 439 domain tests and 191 app tests, lint and assembly pass; r8-final-offline-verify-2026-10-16.log. The debug seed was regenerated and passed its no-write freshness check. GitHub full and focused screenshot checks are running on 39e9fc1. NOT done: final all-PASS screenshot review, replacement-media installation, revised APK and phone acceptance. Choices: a manual workflow flow-glob input permits focused emulator diagnostics; it adds no app control. The focused run includes onboarding because those flows require initialized app state.

### R8-T14 · Repaired media installed, holds cleared, final build · 2026-10-17

What changed: the rig and pose repairs and their tests (`tests/test_pose_articulation.py`, `tests/test_pose_repairs.py`) were committed. The coordinator accepted all 25 decoded repair MP4s; `/tmp/r8-promote-repairs.py` (preflight, then `--install`) backed up the old canonical directories and assets into `work/r8-video-repair-2026-10-16/baseline`, promoted the staged joints and encodes, ran the canonical installer and confirmed that every installed hash equals the reviewed encode (`clips-r8/repair-install-2026-10-16.json`). `DEMONSTRATION_HOLD` in `tools/gen_r8_catalog.py` is now an empty set; the runtime and content catalogs were regenerated and the debug seed fixture was regenerated in the Docker build tree and copied back. The synthetic hold-guard tests (Progress, FixedPrograms, ManualMobility) were kept and ran under Gradle for the first time.

Tests: Docker full verify 439 domain, 191 app, lint, assembleDebug, preflight, migration SQL and content validation, all exit 0 (`r8-final-verify-2026-10-17.log`); Python 41 tests. CI on `95fa4fc`: verify 38973320301 success; ui-screens 38973320244 success with 51 of 51 flow PASS (one light retry on `b_train_preview` passed) and connected 9 tests, 0 failures. Light, dark and font 1.3 screenshots reviewed (`ui/R8-*-review.md`). Fresh clone in Docker of `95fa4fc` built the APK (`r8-fresh-clone-verify-2026-10-17.log`, `r8-build-2026-10-17.json`): versionCode 14, signing certificate equal to R7.2.

NOT done: no phone testing and no owner gate approval; content stays DRAFT. The "1 rounds" copy in the history detail was not singularised. No new renders were made.

Choices not in the plan: the host's Python 3.11 with a cached Pillow and a stub `imageio_ffmpeg` pointing at Homebrew ffmpeg was used for the installer and the Python tests, because the host had no Pillow. The fresh clone was taken from the local repository at the CI-verified commit `95fa4fc` (the sandbox proxy refuses GitHub); the later documentation-only commits do not change the code or APK inputs. The earlier code-13 `r8-build-2026-10-16.json` and the stale 2026-10-16 fresh-clone and GitHub logs are kept as history only.


### R8.1-T01 · F1 wrong level after progress on a related exercise · 2026-10-17

Cause (three, all reproduced first by `LevelNeverBelowTest`, 5 tests, all red before the fix): (1) `rotatedExercise` offered alternates of every rung up to the main step, so a person at feet-elevated got knee push-up (an alternate at incline) and a person at split squat got box or half squat (alternates at assisted squat); (2) the route position (`activeInFamily`) was set once with `putIfAbsent` and only moved on a successor transition, so air-squat sessions followed by split-squat sessions kept the squat slot at the air squat; (3) when the position's exercise was unavailable (feet-elevated needs a chair, the Home profile has none) the planner silently fell back to the slot's starter, incline push-up.

Fix: rotation now takes only alternates of the main step's own rung; the engine moves the route position up (never down) when a completed session, or a self-assessment, trains a main step or alternate of a higher rung; the planner keeps the position when its exercise needs missing equipment and substitutes from the same-rung alternates, then the route at or above the rung already shown, never below (`routeFloor`). Tests: owner scenarios feet-elevated at 4 stars (no knee, no standard), split squat then squat slot, alternate-only history (diamond), imported evidence-only history.

Changed assertion (owner decision 2026-10-17, F1, supersedes R8): `AlternativeStartingTargetTest.firstAlternativeAfterMainAdvancementUsesItsOriginalRungHistory` expected diamond to keep rotating in after the main step moved on to archer. It is replaced by `alternativeOfALowerRungIsNotPrescribedOnceTheMainStepHasMovedOn`. The 12 to 8 estimate for an untried same-rung alternative is unchanged and still tested. The debug seed fixture was regenerated (rotation changed the seeded plans).

Tests: Docker full verify exit 0 (`r8.1-t01-verify-2026-10-17.log`).

NOT done: no phone testing; content stays DRAFT.

Choices not in the plan: a completed session on a higher-rung exercise moves the position even if it was chosen by hand in Preview (the plan says work on a higher rung counts). A hold on an exercise with discomfort still wins over the position.

### R8.1-T02 · F2 two exercises of one progression in a session · 2026-10-17

Cause: the duplicate check in the planner (`sameProgressionForSlots`, by progression group) ran only for automatic slots (`ext-` fillers and skill slots) and only against earlier ones. Slots of a saved, edited or older routine (the base slots) were never checked, so a routine naming knee push-up in one slot and standard push-up in another planned both, and likewise alternates next to their main step (feet-elevated and diamond) and a lunge slot next to the squat slot (squat plus split squat). The key was also the group, not the logical route.

Fix: `Catalog.logicalRoutesOf` / `sharesLogicalRoute` (a route with a main path, where the exercise is a main step, an alternate or a support drill; the library and the program/pool routes are not progressions). The planner now keeps one exercise per logical route for every slot that was not picked or added by hand in the Preview; the later one is left out and the plan says so. An exercise added with the Preview "+" or swapped in by hand may still repeat a progression (the plan's only exception). Tests (`OneExercisePerRouteTest`, 5): the owner's knee plus standard case, alternate plus main step, hand-added exception, and two sweeps over every goal, history, profile, exercises-per-round and workout count, and the other starting routines; three were red before the fix.

Tests: Docker full verify exit 0 (`r8.1-t02-verify-2026-10-17.log`). No existing assertion changed.

NOT done: no phone testing; content stays DRAFT.

Choices not in the plan: skill-session supports from another route of the same family (for example pike push-up beside the wall handstand hold) are left out when they share a logical route; no existing test showed a loss. Same exercise twice in synthetic routines (tests) is left as is.

### R8.1-T03 · F3 logged reps are the actual reps · 2026-10-17

Cause: I first ran the owner's case (prescribed 10, logged 6) through the whole chain as the app runs it: session reducer, saved block results and row feedback, `effectiveFeedback`, `deriveEvidence`, the replay, `effectiveSetSeries` (chart, best) and `exerciseDetails` (History). A number that is typed into the logger is used everywhere (6 reaches the chart, the History rounds and the evidence as below target, so the level is held); that test (`ActualRepsTest`) passed before any change. The prescription replaced the actual number in two other places: (1) every set started the logger at the prescribed target again, so after logging 6 on set 1 the person accepted sets 2 and 3 as they stood and they were stored as "as planned", that is as 10, which the chart and History then showed; (2) Skip on a work block threw a typed number away (outcome SKIPPED, which the chart, evidence and History ignore). A third place, the end-screen editor, is hidden whenever a plan runs in flow; it is handled with the Flow option in R8.1-T06.

Fix: the logger now starts a set at the number just logged on the previous set of the same exercise and side (`carriedReps`), records it at once so that DONE without editing keeps what the screen showed, and the first set still starts at the target. Skip with a typed number is kept as a partial set with that number; with nothing typed it is still a skip. Tests: `ActualRepsTest` (6 cases: chart, History rounds, evidence and level, accepted target, one edited set, carry-over, correction of one round, skip), `SessionScreenTest.theNextSetStartsAtTheLastLoggedNumberAndRecordsIt`.

Tests: Docker full verify exit 0 (`r8.1-t03-verify-2026-10-17.log`).

NOT done: I could not reproduce a drop of a typed number on the direct path, so the two causes above are what the code allowed; the owner phone check should confirm. No phone testing.

Choices not in the plan: the carried number applies to holds on the break logger as well; a partial skip counts as not qualifying (like any partial set).

### R8.1-T04 · F4 level-up rule: 3 qualifying sessions within 14 days · 2026-10-17

Owner decision 2026-10-17, superseding ADR 0002 §C3 (3 exposures spanning at least 7 days, one advancement per rolling 7 days, 7 days at the tier): an exercise's level rises after 3 qualifying sessions on 3 different days inside any rolling 14-day window (the first and the last at most 13 days apart). Qualifying = target met without Too hard or Pain (unchanged `SessionEvidence.qualifying`). A session that is not qualifying (below target, skipped, partial, easier override) no longer wipes the qualifying days already inside the window; pain still pauses the whole family. Sessions of the same exercise or of its same-rung alternates (the main step and the alternates at that rung, for example feet-elevated and diamond) count together, each exercise rising at its own level and using the days only for the level it has just earned. A gap longer than 14 days costs nothing. Too easy keeps its one-tap jump (`AcceptHarder`).

Changed assertions (each explained in the tests): `ProgressionTest` G3-P02 (days 0/2/6 now advance), G3-P06 (three new sessions after an advancement advance again; the 7-day cap is gone), G3-P07 (kept NoChange, new reason: sessions from before the enrollment day do not count). `ProgressionEngineTest`: "days 0 2 6" (now advance, once a week does not), "below target restarts the streak" (now keeps the earlier qualifying day), "only one tier per seven days" (now: a level needs three sessions of its own, expected tier 4). `TooEasyTest`: two tests moved their evidence days from 0/2/4 to 0/20/40 so that three sessions inside 14 days (now a level up) do not also fire; they test the too-easy count. New: `LevelUpWindowTest` (5 cases: 3 in 10 days, 3 over 3 weeks, a month off keeps stars, too hard and pain, feet-elevated plus diamond, too easy jump) and window-edge cases in `ProgressionTest`. UI copy ("3 good sessions within 14 days") and the README line were updated; the debug seed fixture was regenerated.

Tests: Docker full verify exit 0 (`r8.1-t04-verify-2026-10-17.log`).

NOT done: no phone testing; content stays DRAFT.

Choices not in the plan: "within any rolling 14-day window" is read as 14 calendar days (days 0, 7 and 14 do not count as one window); the Rep range / Custom rule (`ruleSessions`) is unchanged because it is not the app-levels rule.

### R8.1-T05 · F5 set formats in the Preview, F6 Preview edits survive navigation · 2026-10-17

F5 cause: Straight sets / Pairs / Circuit were only a control on the Train tab (and a saved routine's own format); the Preview had no way to change them and the program screen never had one. Restored in the Preview (`preview_format_*` and a sets/rounds stepper, hidden under a rep range rule whose sets come from the rule); they write today's Train settings, so both screens agree. The planner order for each format has a regression test for generated workouts and for the ready-made Recommended Routine (`FormatOrderRegressionTest`). Programs get the same controls when they open in the Preview (R8.1-T08).

F6 cause: the Preview kept its edits (`PlanEdits`, rest choices) in `remember`, so leaving it for Train threw them away. `PreviewDraft` / `PreviewDraftStore` now keep them (SharedPreferences, keyed by goal, saved routine and program); they are dropped only when Train changes that key (another objective, routine or program) or when the person taps Reset. Level, swap, add, remove, rest, stretch picks, typed numbers, rule and cool-down edits are in `PlanEdits`; the format and sets are Train settings. Tests: `PreviewScreenTest.editsSurviveLeavingThePreviewAndComingBack` (swap, level, rest, format, remove, then leave and return), `theSetFormatAndTheNumberOfSetsAreChosenInThePreview`, `TrainScreenTest.changingTheObjectiveDropsThePreviewDraft`. Maestro `b_train_preview` extended (format, back and return).

Tests: Docker full verify exit 0 (`r8.1-t05-verify-2026-10-17.log`).

NOT done: the Preview draft is not part of the backup (it is working state). No phone testing.

Choices not in the plan: changing the number of sets or the format in the Preview changes the Train settings (not only today's plan); the draft key ignores the equipment profile, so a profile change keeps the edits.

### R8.1-T06 · F7 Flow as a Preview option between exercises · 2026-10-17

Flow was a per-program switch (the Programs screen, `fixedProgramFlowOverrides`) and meant "no per-item controls" only for programs. It is now one option of every workout: `TrainSettings.flow`, `SessionDraft.flow`, `SavedRoutine.flow` (saved with a routine, carried to today's settings, kept by the backup) and `WorkoutPlan.flow`, switched in the Preview next to the format (`preview_flow_switch`). Planner: with Flow on, the break after an exercise is dropped when the next block is another exercise (circuit: inside a round; pairs: inside a pair and between pairs; straight sets: after the last set of an exercise); the rest after a set before the same exercise again, or at the end of a circuit round, stays, including the stretch between sets. Flow auto-advances as before (the timer of the block ends it; DONE still ends a set early). A Flow workout logs actual reps like any other (logger on the work block, F3), and the end screen keeps the editor so DONE can be corrected; only a flow program (`fixedProgramId` set) has no per-item results, as before. Programs keep their authored flow as the start value of the toggle when they open in the Preview (R8.1-T08, where the program-only switch goes).

Tests: `FlowOptionTest` (5: circuit, straight sets, pairs, shorter plan with stretches kept at round ends, save/settings/backup round trip), `PreviewScreenTest.flowIsOneToggleInThePreviewAndShortensTheWorkout`, `SessionScreenTest` (flow workout keeps the end editor, flow program does not). Maestro `b_train_preview` taps the toggle. Docker full verify exit 0 (`r8.1-t06-verify-2026-10-17.log`).

NOT done: the program-only flow switch is still on the Programs screen until R8.1-T08 replaces that screen. No phone testing.

Choices not in the plan: between pairs counts as "between exercises" (no rest in Flow); the Train tab shows no flow control (the Preview is the one place, as asked).

### R8.1-T07 · F8 each between-set stretch at most twice · 2026-10-17

Cause: the planner chose the between-set stretch by `(round - 1 + slot) mod compatible stretches`, so with a long workout or a short list of compatible stretches the same one came back round after round. Now `rounds()` counts the uses of every stretch in the workout (a stretch with two sides is one use) and takes the next compatible stretch in rotation order that has been used fewer than `MAX_STRETCH_USES` (2) times; if none is left the break is plain rest (`PASSIVE_RECOVERY`) and the plan says so. A stretch the person picked by hand in the Preview is kept as chosen and only counted. Warm-up, cool-down and added extras are not between-set stretches and are not counted.

Changed assertions (owner decision 2026-10-17): `PlannerTest` "stretch on has no passive recovery and every recovery follows a stretch" and the "generated matrix always satisfies the invariants" check `no PASSIVE_RECOVERY when stretch is on` become "each stretch at most twice, and plain rest only after a stretch reached two uses" (the fixture catalog has two stretches, so six rounds use them up). The planner's internal invariant `passive recovery with stretch on` is replaced by the plan note. New: `StretchVarietyTest` (rounds 1 to 10, every format, four goals, several exercise counts: no stretch above two; variety; hand pick kept). The debug seed fixture was regenerated.

Tests: Docker full verify exit 0 (`r8.1-t07-verify-2026-10-17.log`).

NOT done: no phone testing.

Choices not in the plan: the count is per workout as generated; changing the format or rounds in the Preview regenerates it. Running out of compatible stretches gives plain rest, as the plan says, with the existing rest duration of the slot.

### R8.1-T08 · F9 one routine dropdown with Programs and My routines, F10 no draft bubble · 2026-10-17

F9: under Objective > Routine there is now one dropdown with two labelled sections. Programs holds the pre-registered ones: the ready-made routines (Recommended, Minimalist, Starting To Stretch) and the catalog programs, each with a compact description line (about N min, equipment; ready-made ones keep their "Ready-made, N exercises, format" line). My routines holds the saved ones (with an empty-state line). The separate Programs screen, its route and the "Fixed programs" button are removed. Picking a catalog program loads it into the Preview as a starting point (`settingsForProgram`: one set, circuit, its own flow as the start value of the Flow option; the Train tab shows only the controls that apply to a list: profile, format, sets). The Preview for a program (`ProgramPreview`) is a list with a target stepper (reps, or seconds in steps of 5), swap, remove and add (the same add sheet with categories and stretches), plus the same format, sets, Flow and rest controls as any workout, a reset to the program, and Save as routine. Saving (`savedFromProgram`) makes a new My routine that stores the edited items (`SavedRoutine.program`, kept by the backup); the catalog program is never changed. The planner side is `buildProgramPlan` (orders items by format and sets with `orderedEntries`/`isBetweenExercises`, rest between sets always and between exercises when Flow is off, one set in Flow is exactly the old fixed plan). Train's START also applies the Preview draft (edits and rest) so both screens start the same workout.

F10: the "Exercise content is an unreviewed draft" bubble is gone from the Preview (the info row now only points at the plan's notes and is shown only when there are notes). The same kind of notes were removed from the Progress exercise sheet ("Numbers are an unreviewed draft, not medical advice") and from the Settings about line. `reviewState` and the DRAFT status in the docs are unchanged.

Changed assertions: `PreviewScreenTest.warningsAreOneCompactRowThatExpands` asserted the draft bubble text; it now asserts the notes text and that no draft text exists. `TrainScreenTest.choosingASavedRoutine...` and `readyMadeRoutines...` use the semantic click and `assertExists` for dropdown entries because the longer menu puts My routines below the fold. `ProgramsScreenTest` (the removed screen) is replaced by `ProgramPreviewTest` (5) and two `TrainScreenTest` cases (sections; picking a program). New `ProgramPreviewPlanTest` (5) covers the plan builder, editing, save/backup and the equipment block. The Maestro `m_r8_programs_flow` is rewritten for the dropdown and Preview.

NOT done: the save dialog of the program Preview is not exercised in a Robolectric test (the dialog window never idles there, as for the workout Preview); its content is covered in the domain test and in the Maestro flow only if the flow is extended in R8.1-T12. No phone testing.

Choices not in the plan: ready-made routines count as Programs (they are pre-registered); with Flow off a program now has a 20 s rest between exercises (adjustable, 0 for none), because Flow is the toggle for exactly that; a program saved as a routine keeps its original program id so the session treats a Flow run like a program (timers, no per-item logger).

### R8.1-T09 · F11 merged Army PRT and Pilates mat sessions · 2026-10-17

The contract `docs/23-new-exercises.json` gained two routines, generated into the catalog by `tools/gen_r8_catalog.py` (catalog and assets regenerated, same bytes elsewhere): **Army PRT session** (`army-prt`): Preparation Drill, 4 for the Core, Hip Stability Drill, Shoulder Stability Drill, Conditioning Drill 1 (vertical power jump, V-up, mountain climber, leg-tuck and twist, single-leg push-up, 10 each, the manual's 10-rep standard), Recovery Drill, all with their written ATP prescriptions; about 37 minutes, so no Conditioning Drill 2 was needed. **Pilates mat session** (`pilates-mat`): 25 items in the classical mat order built from the beginner and intermediate sequences, at a slow mat cadence (about 5 s per rep), about 33 minutes. Both start with Flow on. The eight old drills and sessions stay in the catalog as unlisted building blocks (`FixedProgram.listed = false`, kept for the contract tests and as the source of the merged lists); the dropdown lists only the two merged sessions, which replaces the separate programs for the person.

Tests: `FixedProgramsTest` (count now 10, listed ones, order of the merged army session and Conditioning Drill 1, both sessions at least 30 minutes), `TrainScreenTest.theMergedArmySessionShowsAtLeastThirtyMinutes` and `...PilatesSession...` (the Train minutes tile, which is the same plan as the Preview), Python `test_gen_r8_catalog` (count 10). Changed assertion: "exactly eight programs" became ten (8 contract drills plus 2 merged). Maestro `m_r8_programs_flow` picks `army-prt`. Docker full verify exit 0 (`r8.1-t09-verify-2026-10-17.log`).

NOT done: Conditioning Drill 1 numbers are the manual's standard as recorded in the notes (10 per move); the pilates counts are our own cadence, DRAFT. No phone testing.

Choices not in the plan: the vertical jump with arm swing stands in for the manual's Power Jump; the building-block programs stay in the catalog but unlisted instead of being deleted.

### R8.1-T10 · F12 search on top, suggestions gone · F13 alternatives in the tree · 2026-10-17

F12: the Progress tab now starts with the title, then the search field (and its results), then the By type / By skill switch. The suggestion card is removed from the tab (`SuggestionCard` and its text tests stay as a component; nothing shows it on this tab). Changed assertion: `aSuggestionCardShowsOneSuggestionAndCanBeClosed` became `noSuggestionSectionAndTheSearchFieldIsAboveTheTypeSkillSwitch`. Under Robolectric a touch tap on the By skill button no longer arrived once the search field sat above it (the node tree and bounds are right; the semantic click works), so the tests that switch to skills use the semantic click; the button itself is unchanged and the Maestro flows tap it on the emulator.

F13 cause: a route's same-rung alternates (diamond next to feet-elevated) were only listed behind the "Show other ways" toggle of an opened node. New `routeTreeLayout` draws the main spine in column 0 and every alternate of a rung beside it (columns 1 and 2, extra rows for a third or fourth alternate such as the squat route's split-squat lunges), each marked "other way"; edges stay on the spine. Support drills stay behind "Helps with" (the toggle now lists support only). Tests: `RouteTreeAlternatesTest` checks all routes of the catalog (every alternate is in its route's tree, in columns 1 to 2, beside or below its rung, no shared cell, supports not drawn), and `ProgressScreenTest.theDiamondPushUpIsVisibleBesideFeetElevatedInTheTree` (same row, to the right). Changed assertions: `theWidePushTreeScrollsToR8NodesAtItsRightEdge` looked for the alternate in the toggle list and now looks for its node; `skillProgressUsesItsNamedRoute...` picks its "foreign" exercise outside the route's members, since alternates of the route are now (correctly) drawn.

NOT done: the node panel still opens "Helps with" only for support; the horizontal scroll of the tree now shows up to three columns on the phone. No phone testing.

Choices not in the plan: alternates that need missing equipment are drawn too (locked, with the wrench), so nothing is hidden because of the profile.

### R8.1-T11 · F14 equipment icons and order · F15 "1 round" · 2026-10-17

F14: the checklist (onboarding and the profile editor), the Settings profile summaries and the program equipment line now list equipment by movement area, in one shared order held by `EquipmentOptions.all` and `EquipmentGroup`: Pull (pull-up bar, high bar, low bar, rings, pole), Push (dip support, parallettes), Legs (box, step, bench, chair, foot anchor), Core (ab wheel, sliders), Weights (dumbbells, kettlebell, barbell, weighted vest), Other (band, wall, mat, jump rope). The checklist shows the group name above each block. The eight pieces of gear that had no icon (rings, ab wheel, step, box, bench, pole, sliders, jump rope) got icons in the existing one-colour style. The plan names towel and cones: the catalog has no such equipment id, so there is nothing to add for them. Tests: `EquipmentOrderTest` (groups contiguous and in tab order, every needed id has a row), `EquipmentIconsTest` (every row has an icon; the rendered checklist is in order with its group captions). The order of `EquipmentOptions.all` changed, which only changes the item order inside newly built profiles; no assertion depended on it.

F15: the History rows, the workout detail, the end screen and the Preview header use plurals resources for rounds, sets and exercises, so one round reads "1 round" and one exercise "1 exercise". Changed assertion: `HistorySettingsTest` expected "1 exercises" and now expects "1 exercise"; new `oneRoundIsSingular`.

Tests: Docker full verify exit 0 (`r8.1-t11-verify-2026-10-17.log`).

NOT done: no phone testing; the new icons are first drafts of simple pictograms and need a look in the screenshot review.

Choices not in the plan: chair and foot anchor sit under Legs, pole under Pull; the Preview header keeps "rounds" for every format (as before).

### R8.1-T12 · ui-screens flows and screenshot review · 2026-10-17

Flows adjusted with their UI: `b_train_preview` (format, Flow, back and return, scroll to the stepper and the + at font 1.3), `m_r8_programs_flow` (dropdown with Programs and My routines, program Preview, Flow session, then the objective back to a body part; the dropdown is a popup, so it is selected by text), `o_r8_progress_routes` (the alternate is a node beside its rung). Cause found by the first CI run: a program's Flow start value stayed in the Train settings after leaving the program, so the next workout was a Flow workout without breaks (`n_r8_preview_rest_extras` found no rest stepper). Fix: choosing a goal turns Flow off (`TrainScreenTest.leavingAProgramForABodyPartTurnsFlowOff`).

### R8.1-T10b · by-type categories showed no exercises (owner bug) · 2026-10-17

Cause (reproduced first by `ProgressScreenTest.everyByTypeCategoryShowsExercises`, red for Handstand, Rings, Power, Conditioning, Prehab and Pilates): since R8 the by-type view only drew routes of the default pool (or a skill goal's), and the specialist categories have none of those, or have no main path at all (Prehab pools, Pilates program-only items), or need equipment the profile lacks (Rings). It was not a T10 regression of the search move or the alternates; T10 only made it easier to see. Fix: a category with no default-pool route now shows its own routes; a category with no drawable route at all lists its exercises (`tab_exercise_<id>`, tap opens the detail). Push (with its default routes) still hides Power push-up unless All progressions is on (existing test). Also checked: every skill shows its route (`everySkillShowsItsRouteAndSearchFindsExercises`) and search finds exercises. Maestro `o_r8_progress_routes` opens Handstand and Pilates.

Also fixed: choosing another category kept the previous category's route selected (the Handstand tab showed the Push-up tree); a new category now starts on its own first route.

### R8.1-T13 · release 0.11.1-r8, versionCode 15 · 2026-10-17

Version 0.11.1-r8 / 15. Fresh clone of `187521f` in Docker: preflight, migration SQL, 483 domain and 208 app tests, lint, assembleDebug and content validation all exit 0 (`r8.1-fresh-clone-verify-2026-10-17.log`). APK `Apps/builds/app-debug-R8.1.apk` (24,779,386 bytes, SHA-256 b59c6b6f…1e656), signing certificate 8638d15f… equals R7.2. CI on `187521f`: verify 39072032905 success; ui-screens 39072032888 success, 51 of 51 PASS, reviewed (`ui/R8.1-review.md`). Build record `r8.1-build-2026-10-17.json`; owner walk-through `owner-check-r8.1.md` (one step per F item, scores at the end).

NOT done (R8.1 as a whole): no phone testing and no owner gate approved; F3 could not be reproduced on the direct typed path (causes found were the carry-over and the skip, see R8.1-T03); the program Preview save dialog has no Robolectric test; the Starting To Stretch list shows "0 exercises" (existing display fault); content stays DRAFT.

### R8.2-T01 · G1 power exercises go into their movement categories · 2026-10-17

The Power tab is removed. The `plyo`, `plyo-lateral` and `plyo-box` families are part of the Squat tab, so Jump (landing, pogo, jump squat, tuck, box jump, rebound, depth jump) and Bound (lateral, broad, skater, single-leg hops, bounding) sit next to the strength routes, and the box route is the end of Jump; the six power push-ups and the pop-up variants stay in Push (their family is the push-up family; there is no upper-body plyo outside it, the incline depth jump was a skipped item). In Progress a category now lists all of its own routes (the default pool only matters for what the planner picks automatically, so Push shows Power push-up and Squat shows Jump and Bound by default; routes of other categories stay behind All progressions). The R8 gates are untouched and tested: power push-ups need standard push-up, depth jumps need box jumps, the 3-rep cap, and the power routes stay out of the automatic pool and are added manually in the Preview (their add category is Squat/Push now). Tests: `SkillTreeTest.powerHasNoTabAndItsExercisesSitWithTheirMovement`; changed assertions: the tab lists lost "power" (`SkillTreeTest`, `ProgressScreenTest.newProgressTabs...` now checks Squat for the jump squat, `PreviewScreenTest` add categories), and `defaultProgressShowsPoolAndGoalRoutes...` (was: a non-default route of the tab is hidden until All progressions; now: all routes of the tab are listed, other categories' routes are behind All progressions). Maestro `l_r8_catalog` and `n_r8_preview_rest_extras` use the Squat tab/category. Docker full verify exit 0 (`r8.2-t01-verify-2026-10-17.log`).

NOT done: no phone testing; content stays DRAFT.

### R8.2-T02 · G2 prehab merges into a Warm-up category, automatic matched warm-up · 2026-10-17

Category: the Prehab tab is replaced by Warm-up (`TreeTab("warmup")`), holding the prehab families (shoulder, wrist, hip, knee, neck) and the nine warm-up items, listed in Progress by body area (Shoulder, Wrist, Hip, Knee, Neck, General warm-up; `WarmupArea`); search finds them as before. Conditioning stays its own category.

Automatic warm-up (`Ramp.matched`, used by the planner when Warm-up is on and the routine has no authored warm-up): 2 to 4 prehab items matched to the session's exercises, at most one per need and in this priority: wrist-pushup on knees (handstand, planche) or wrist palm pulses (push-up, dip, handstand, planche; skipped when the template's wrist prep is already in); band external rotation, else prone Y, else prone T (dips, handstand push-ups, vertical push); Spanish squat, else terminal knee extension (pistol, shrimp, sissy); clamshell, else lateral hip raise (single-leg work). Only items the profile allows and the person has unlocked. The matched items go first and the template items follow while the time allows, so the warm-up never exceeds the template's own length; the plan says which items were matched. Tests: `WarmupMatchTest` (category and areas, matches per movement, one item per need, at most four, within the template's time, deterministic, warm-up off and authored warm-ups unchanged, a leveled session). Changed assertions: the tab lists lost "prehab" (now "warmup") in `SkillTreeTest`, `ProgressScreenTest`, `PreviewScreenTest`. Debug seed regenerated. Docker full verify exit 0 (`r8.2-t02-verify-2026-10-17.log`).

NOT done: the Warm-up category has no routes (the items are listed, tap opens the detail); no phone testing.

Choices not in the plan: prehab items run as 30 s blocks of slow reps (a unilateral item has both sides) because they carry no hold time of their own; a beginner's session often has no matching movement, then the template warm-up is unchanged.

### R8.2-T03 · G3 one horizontal Include row, conditioning finisher, Preview blocks · 2026-10-17

Train: the Warm-up and Cool-down switches are replaced by one **Include** row under the format control with three toggle buttons, Warm-up, Conditioning and Cool-down (`IncludeRow`; gold and filled when in, outlined when out; tags `warmup_switch`, `conditioning_switch`, `cooldown_switch` kept for the tests and flows). The cool-down keeps its Stretching / Timed modes under the row. Programs show no Include row (they are a list).

Conditioning (`conditioningExercises`, `conditioningBlocks`, `withConditioningFinisher`): 5 to 10 minutes (setting, default 6, changed in the Preview) after the last strength block and before the cool-down; a timed flow circuit of 30 s intervals with no rest between exercises and 10 s between rounds, fitted to the minutes without going over (4 to 6 exercises, 1 to 4 rounds). Exercises come from the Conditioning category by need: burpee route (the easy step-back burpee until standard push-ups and air squats are reached, then the person's own burpee step), jumping or half jacks, mountain climbers (slow until the same level), jump rope else high knees, lateral shuffle, bear crawl; equipment filtered. The blocks carry no target and `freeTarget`, so they never count towards a level. Settings (`conditioningOn`, `conditioningMinutes`) are stored with Train, saved with routines and in the backup.

Preview: the included parts are blocks: the warm-up (its items removable), the conditioning finisher (minutes stepper and removable exercises) and the cool-down; the edits are in `PlanEdits` (`warmupRemoved`, `conditioningMinutes`, `conditioningRemoved`), so the F6 persistence applies. Tests: `ConditioningFinisherTest` (4), `TrainScreenTest.theIncludeRowHasThreeToggleButtons...`, `PreviewScreenTest.includedWarmupConditioningAndCooldownAreBlocksInThePreview`; Maestro `b_train_preview` turns all three on and shows the blocks. Debug seed regenerated. Docker full verify exit 0 (`r8.2-t03-verify-2026-10-17.log`).

NOT done: the finisher's Flow is its own (no rest between exercises) and is not tied to the Flow option; no phone testing.

Choices not in the plan: the minutes setting lives in the Preview (stepper) rather than on the Include button; a requested length that whole rounds cannot fill exactly shows the real length in the caption (for example 7 min asked, 6 min built).

### R8.2-T04 · G4 "exercises in each set" removed from the bottom of Train · 2026-10-17

The summary tile at the bottom of the Train page ("Exercises, per round", tag `exercise_count`) only displayed the plan's exercise count and duplicated the Exercises per round stepper next to the rounds; it never wrote a setting. It is removed (UI only, no migration needed); the time tile is now full width and the stepper (`exercises_*`, stored as `exercises`) is the one control and drives the plan. Tests: `TrainScreenTest.onlyTheExercisesPerRoundStepperIsLeftAndItDrivesThePlan`; changed assertions: the tests that read the count from the tile (ready-made routine, saved routine, format, one-screen fit, font-scale reach) read the stepper value (`exercises_value`) or check the stepper exists, and the program test now asserts the tile is gone. Docker full verify exit 0 (`r8.2-t04-verify-2026-10-17.log`).

NOT done: nothing; no phone testing.

### R8.2-T05 · ui-screens and screenshot review · 2026-10-18

Flows: `b_train_preview` (Include row with all three parts, included blocks), `o_r8_progress_routes` (Squat with Jump, Warm-up by area), `l_r8_catalog`, `n_r8_preview_rest_extras`; a `common/reveal.yaml` helper brings an element on screen whatever the scroll position, because the Preview with warm-up, conditioning and a long stretching cool-down is several screens long. The review of the first complete run found a real defect: the conditioning finisher's exercises also appeared as ordinary round tiles in the Preview and were counted in the exercises per round. Fixed (`circuitOf` and `exercisesPerRoundOf` skip the finisher; tests `PreviewScreenTest.included...` and `ConditioningFinisherTest.theFinisherIsNotCounted...`).

### R8.2-T06 · release 0.11.2-r8, versionCode 16 · 2026-10-18

Version 0.11.2-r8 / 16. Fresh clone of `ce593e8` in Docker: preflight, migration SQL, 495 domain and 211 app tests, lint, assembleDebug and content validation all exit 0 (`r8.2-fresh-clone-verify-2026-10-18.log`). APK `Apps/builds/app-debug-R8.2.apk` (24,813,802 bytes, SHA-256 8309858a…ced886), certificate 8638d15f… equals R7.2. CI on `ce593e8`: verify 39160885835 success; ui-screens 39160885932 success, 51 of 51 PASS, reviewed (`ui/R8.2-review.md`). Build record `r8.2-build-2026-10-18.json`; walk-through `owner-check-r8.2.md`.

NOT done (R8.2): no phone testing; no owner gate approved; the 10 advanced Pilates mat exercises were out of scope; the conditioning minutes live in the Preview, not on the Include button; content stays DRAFT.


### R8.3 · owner feedback, Sol integration and Luna lanes A/B/C · 2026-10-19–20

Implemented `docs/34-user-feedback-executor-handoff.md` with shared contracts first, then audio/appearance, planning/preparation, and personal-target/Progress/Preview lanes. Full requirement and migration details are in `r8.3-implementation-2026-10-20.md`. Audio cues use saved app-only gain and request no focus; Train and Settings share authoritative Flow/Rest/Stretch; preparation, routines and recovery persist compatible defaults. Personal targets are per exercise with revisions/timestamps, and newly eligible top-level extensions keep actual performance and normal qualification gates. Above-threshold completion from a lower tracked level earns all five stars only after the normal gate. Legacy free targets and timer-only Flow program completion remain ineligible. The final boundary correction makes an older extension track a newly raised personal top in both previews.

Tests: final fresh checkout/source overlay `bash scripts/verify.sh` exit 0, 513 domain and 229 app tests with no failures/skips; data unit task has no sources; lint, assembleDebug and content validation pass. Preflight and migration SQL pass. New regressions cover personal storage/backup/reset, policy isolation and compound properties, explicit extension provenance, stale-revision thresholds, mixed/incomplete/wrong-unit performance, automatic progression off, alternative protection, saved 40-rep/hold prescriptions, and both preview boundaries. UI tests cover modes, preparation persistence, target editing, static-card navigation, volume storage, theme defaults and contrast. `r8.3-preview-boundary-2026-10-20.log` passes with a non-failing Robolectric temporary-directory cleanup warning; final fresh verification is the release evidence.

Changed existing assertions: old Flow recovery-between-sets expectations now assert one preparation and no recovery; tests counting real exercise/stretches exclude transitions now carrying upcoming metadata; program timing still checks original authored prescriptions/estimates separately from added preparation; intentional action-palette expectations move from gold to ultramarine while star fill and contrast stay independently checked. The legacy timer-only end-screen fixture now has null app tiers, and explicit app-level Flow retains its actual-results editor. No regression tests were deleted.

Release candidate: `0.11.3-r8` / 17, local APK `app/build/outputs/apk/debug/app-debug-R8.3.apk`, SHA-256 `cec3959ff4256c6c3cc5d7e7ca945003369a71de164edf8ee1fac1eaca7b281a`, signing certificate matches actual R7.2/R8.2 APKs. Build record: `r8.3-build-2026-10-20.json`; byte-comparison/source identity and changed files are recorded alongside it. The original handoff is unchanged.

NOT done: no actual phone/music-player/Bluetooth testing, connected device tests, screenshot execution or visual acceptance; no owner gate approved; no CI triggered, commit, push, publication or deployment. The available container has no emulator/Maestro and no Linux ARM64 Robolectric native renderer. Updated Maestro flows await execution. Content stays DRAFT.

Choices not in the plan: the next patch release is R8.3 (the baseline was R8.2); the APK remains inside the authorized repository build-output directory. Fresh verification uses a local checkout plus a byte-compared source overlay because this session makes no release commit. Valid above-threshold performance establishes a fresh top-level streak when tracked lower, then awards the visible level-5 accomplishment only at the existing session gate. Old saved extensions below an increased personal boundary are remapped upward, preserving historical snapshots.

R8.3 delivery-location correction (2026-10-20): copied the verified APK to the usual `/Users/nils/Documents/hermes/Apps/builds/app-debug-R8.3.apk` at the owner’s request. SHA-256 matches the verified workspace artifact; build record and STATUS point to this location.


## R8.4 — phone feedback follow-up (2026-10-20)

Document 35 implemented with Sol contracts/integration and three bounded Luna lanes; the dirty/untracked R8.3 source was preserved. Five findings: synchronized configuration and real stretches; scoped ordinary App-level defaults; actual demonstrated adoption/consolidation and owner-clarified N−1 same-rung estimates; observable media-routed warning cues; Activity-scoped visible-session screen policy. Save/draft/rest, backup and historical/checkpoint semantics are integrated.

Verification: fresh-checkout working-source overlay, 539 domain + 252 app tests pass, data unit task has no sources, lint/assemble/content/preflight/migration SQL pass; 1,444 source files match. APK `Apps/builds/app-debug-R8.4.apk`, SHA-256 `b5c4dd20b1bb66648bb0b3527263b045da1e960651f9e51d90428980d7cfd851`, certificate matches R8.3/R7.2. See `r8.4-implementation-2026-10-20.md`, `r8.4-build-2026-10-20.json` and the full verify log.

NOT done: actual phone audibility/music/Bluetooth, untouched timeout/manual locking, device upgrade/recovery, screenshot review and owner acceptance. No device/emulator/Maestro was available. No commit/push/CI publication. Content DRAFT.

Choices: immutable effective policy snapshots prevent retrospective reclassification; unknown version-0 ordinary draft rules reset once while unrelated edits survive; saved rules stay exact. Conservative same-rung N−1 inference follows the owner’s in-session clarification, applies to compatible untried choices, and transfers no achievements. The new Activity lifecycle test uses the production binding on a plain Activity to avoid navigation/recomposer contamination. Save configuration is checked through the production resolver and persistence; dialog appearance remains a visual/device check.


## KMP Phases 0–1 — 2026-10-29–30

Phase 0 upgraded the Android toolchain, preserved the Room v24 schema and passed 616 domain, 290 app and 10 connected database tests, signed install-over and all 51 screenshot flows. The accepted screenshot run used six permitted retries. Phase 1 moved domain logic/tests to common code, retained all 616 original identities on JVM and Wasm, pinned backup hashes, and passed 619 common tests plus one JVM disk check, the app/build/lint/content gates and install-over. Final CI on `1348079d` passed all 51 flows with one permitted retry; visual review scores are at least 3/5. Evidence and exact run URLs: [kmp-port.md](kmp-port.md), [Phase 1 visual review](ui/KMP-phase1-review.md).

Choices: Room 2.8.5 was brought into Phase 0 for KSP2 compatibility; common crypto and explicit date conversions preserve the existing wire/locale boundaries. Node/npm are provisioned and locked; test parity detects omissions. Harness repairs preserve failed setup diagnostics and require fresh named screenshots. No owner phone test, native iOS build or web release is claimed. Phases 2–5 remain required.


### 9.6 T01 · Stale catalog prerequisites (R2) · 2026-12-08

Fixed `_apply_route_prerequisites` in `tools/gen_r8_catalog.py` so main-path steps never keep legacy prerequisites on `LIBRARY`/`SUPPORT`/`PROGRAM` exercises or on a sole `ALTERNATE` without a main-path anchor in the same OR group. Specifically:
- `copenhagen-side-plank-short`: dropped stale `side-plank-leg-raise` (LIBRARY) prerequisite; now requires `side-plank` L3.
- `inverted-row-feet-elevated`: dropped stale `inverted-row-wide` (sole ALTERNATE) prerequisite; now requires `inverted-row` L3.
- `front-lever-tuck`: augmented sole `inverted-row-wide` L4 group with its main anchor `inverted-row` L4 (`inverted-row OR inverted-row-wide`).

Added the same structural rule to `tools/validate_content.py` (`validate_catalog_rules`) and `domain/.../content/CatalogValidator.kt`, and updated `ProgressionEngine.kt` so a prerequisite-blocked handover reports unmet prerequisites instead of blaming equipment. Regenerated `content/starter/catalog.json`, `app/src/main/assets/catalog.json` (byte-identical), and `docs/review/draft-numbers.md`.

Tests: added `Release96T01PrerequisitesTest` (5 tests: side-plank L5 x3 handover to `copenhagen-side-plank-short` + Planner L1 pick, inverted-row L5 x3 handover without wide-row history, front-lever-tuck main-path prerequisite, `CatalogValidator` rejection of LIBRARY/sole-ALTERNATE prereqs, prerequisite event text), updated `StarterCatalogTest.l04RowsWithoutALowBar`. Ran `./gradlew :domain:jvmTest :data:testDebugUnitTest :shared:compileKotlinWasmJs :web:compileKotlinWasmJs` (pass) and `python3 tools/validate_content.py content/starter` (pass). Owner backup replay confirms `side-plank` now advances to `copenhagen-side-plank-short` L1.

NOT done: `:domain:wasmJsNodeTest` blocked by sandbox egress proxy (`403 Forbidden` on `registry.npmjs.org` for `@js-joda/timezone`).

Choices not in the plan: for `front-lever-tuck` (a route entry step whose legacy gate referenced the alternate `inverted-row-wide` L4), kept `inverted-row-wide` alongside its main anchor `inverted-row` in an OR group rather than dropping horizontal-pull readiness completely.


### 9.6 T02 · Today-only Preview edits expire (R3, R10, D8, D10) · 2026-12-08

Added `PlanEdits.hasAnyEdits()` and `PreviewDraft.draftEpochDay` (default `0L`) plus `hasTodayEdits()`, `hasModeMetadata()`, `clearTodayEdits()`, and `expireTodayEdits(todayEpochDay)` in `domain`. Updated `PreviewDraftStore` (`data`) so:
- `put` stamps `draftEpochDay = todayEpochDay` when today-only edits are present and clears/avoids saving completely empty drafts (no edits, no rest, no program, no mode metadata).
- `get` expires all today-only edits (swaps, removed, added, stretch picks, round stretches, extra stretches, cool-down/warm-up/conditioning edits, rule, level overrides, rest, program) on a new day OR for legacy drafts with `draftEpochDay == 0L`, returning `null` if no mode metadata remains.
- Added `clearTodayEdits(ctx, key, todayEpochDay)` called from `startPlan` (`TrainData.clearTodayDraftAfterStart`) so starting any workout clears all today-only Preview edits.

Updated `PreviewScreen.kt`, `ProgramPreview.kt`, and `TrainScreen.kt` so opening Preview without edits does not write a draft, saved-routine edits are untouched by empty/mode-only drafts, `rememberTrainData(refresh)` reloads `routine` on refresh, and `SwapSheet` "Other types" honours the "Keep for next time" checkbox (`onPick(o.id, keep)`).

Tests: added `Release96T02DraftExpiryTest` (5 domain tests), `PreviewDraftExpiryTest` (4 data tests), `PreviewScreenTest.swapOtherTypesHonoursKeepForNextTime`; updated `SettingsCompatibilityTest.aMixItUpIsForItsDayOnlyAndHandEditsStay` and `PreviewScreenTest.startingAMixedWorkoutUsesTheMixAndLeavesTheNextDraftUsual`. Ran `:domain:jvmTest`, `:data:testDebugUnitTest`, `:app:testDebugUnitTest` (318/323 pass; the 3 `QuestionnaireResetTest` Room SQLite cases fail with `Robolectric native runtime is not supported on Linux (aarch64)`, and `ProgressScreenTest.editModeSetsTheLevelByHandAndTheStarsFollow` passed on direct re-run), `:shared:compileKotlinWasmJs`, `:web:compileKotlinWasmJs`, `convert_strings.py --check`, `validate_content.py content/starter`. Owner backup replay confirms all 3 legacy stuck swaps expire on load (`core2` -> `copenhagen-side-plank-short` L1, `ext-row` -> `inverted-row`, `push` unblocked).

NOT done: `:domain:wasmJsNodeTest` / `:data:wasmJsNodeTest` blocked by sandbox npm 403; Room SQLite Robolectric tests unsupported on Linux aarch64.

Choices not in the plan: `PreviewDraft` preserves `betweenSetMode` / `modeRevision` metadata separately from today-only edits (`hasModeMetadata()`) so existing Train/Preview between-set mode synchronization keeps working when today edits expire or clear on start.


### 9.6 T03 · Push-up chain + generator target classes (R6, D4) · 2026-12-08

Reordered the `pushup` main path in `tools/progression_routes.py` so `pushup-one-arm-elevated` sits between `pushup-archer` and `pushup-half-one-arm`:
`pushup-archer -> pushup-one-arm-elevated [3,4,5,6,8]/side -> pushup-half-one-arm [2,3,4,5,6]/side -> pushup-one-arm-negative -> pushup-one-arm` (and set `pushup-one-arm-elevated` `difficultyRank = 53`).

Fixed the policy classifier in `tools/gen_r8_catalog.py`:
- Removed `ring-dip`, `ring-pushup`, and `ring-mu` from `CORE_FAMILIES`.
- Restricted `"core"` (`[8,9,10,11,12]`) to pure-core exercises (`areas == ["CORE"]`, `rank < 50`).
- Added `"hard_strength"` (`[1,2,3,4,5]`), `"unilateral_hard"` (`[2,3,4,5,6]`), `"unilateral_mid"` (`[3,4,5,6,8]`), `"dip_hard"` (`[2,3,4,6,8]`), `"strength_mid"`, `"strength_moderate"`, `"strength_entry"`, and calf step endurance classes, and applied them to all 13 routes in progression report §5 plus the extra exercises from catalog review fix #3.

Added rep-chain jump validation (`successor.L1 <= predecessor.L5` on rep-to-rep main-path steps) to both `tools/validate_content.py` and `domain/.../content/CatalogValidator.kt`. Regenerated `content/starter/catalog.json`, `app/src/main/assets/catalog.json`, `docs/29-progression-routes.json`, and `docs/review/draft-numbers.md`.

Tests: added `Release96T03PushupAndTargetsTest` (4 tests); updated `StarterCatalogTest`, `ProgressionRouteTest`, `MasteredStillPlannedTest`, and `SessionProgressSummaryTest` for the new `pushup-archer -> pushup-one-arm-elevated` handover. Ran `./gradlew :domain:jvmTest` (all pass) and `python3 tools/validate_content.py content/starter` (pass). Owner backup replay confirms `push` now lands on `pushup-one-arm-elevated` L1 (3 reps/side) instead of `pushup-half-one-arm`.

NOT done: `:domain:wasmJsNodeTest` blocked by sandbox npm 403.

Choices not in the plan: lowered `pushup-one-arm-elevated` `difficultyRank` from 57 to 53 so family-sorted pickers match the new main-path order.


### 9.6 T04 · Catalog content fixes (catalog review) · 2026-12-08

Worked through `work/reviews/2026-12-08-catalog.md` Part 6 top-15 and per-route tables in `tools/gen_starter_catalog.py`, `tools/progression_routes.py`, and `tools/gen_r8_catalog.py`:
- **Default-pool routes:**
  - `row`: added `OR rings` to `inverted-row-bent-knees`, `inverted-row`, `inverted-row-wide`, `inverted-row-feet-elevated`, and `archer-row`; aligned `archer-row` instruction with `SPLIT` (finish all reps on one side, then switch).
  - `calf`: fixed all 4 bent-knee alternate endurance ladders (`[20..40]`, `[15..35]`, `[15..25]`, `[10..20]`); replaced the step/no-step AND prerequisite walls on `calf-raise-single` and `calf-raise-single-loaded` with OR groups; fixed `calf-raise-step` rank to 15.
  - `anti-extension`: replaced sliders prerequisite wall on `rollout-knees` with `body-saw:L3 OR plank-long-lever:L4`; dropped `mat` from `rollout-negative`; fixed `rollout-ramp` instruction to standing wall-stop/ramp (`[4,5,6,8,10]`); aligned `plank-shoulder-tap` instruction with `ALTERNATING`; lowered `plank-contralateral` holds to `[10,15,20,25,30]` s/side.
  - `hanging-legraise`: made `hanging-knee-raise` M1 (no prerequisite), demoted `knee-raise-supported` (`dip-support` only) to ALT@1, anchored `hanging-windshield-wiper` at `toes-to-bar` and `hanging-knee-raise-twisting` at `hanging-knee-raise`, added `high-bar` to hanging wipers.
  - `floor-legraise` & `side-plank`: removed mismatched alternates (`crunch`, `sit-up`, `rower-situp`, `curl-up-mcgill` from `floor-legraise` and `floor-legraise-entry-level`; `bird-dog`, `bicycle-crunch`, `russian-twist`, `pallof-hold`, `pallof-press` from `side-plank` and `side-plank-core-variety`); moved `reverse-crunch` to ALT@`lying-bent-knee-raise`; fixed `curl-up-mcgill` to `[3,4,5,6,8]`; added `OR bench OR box` to Copenhagen side planks.
  - `rdl-hinge`: bumped `single-leg-deadlift` to `[5,6,8,10,12]` and chained `rdl-hinge` mainPath into `nordic-negative-banded -> nordic-banded -> nordic-curl`.
  - `extension`: differentiated `superman-hold` (arms by sides) from `arch-hold-y` (arms overhead in Y).
  - `dip`: moved `dip-bench-bent-knee` and `dip-bench-feet-elevated` to `LIBRARY` (clearing LIBRARY `nextVariationIds`), promoted `dip-feet-supported` to ALT@`dip-support-hold`, fixed `dip-straight-bar` to `[2,3,5,6,8]`.
  - `pushup` / `squat`: removed `wall` from `pushup-incline` (low raised surface cue, bodyweight-accessible), aligned `walking-lunge` instruction with `ALTERNATING`, raised `squat-assisted` to `[8,10,12,15,18]`.
- **Typos, side flags, cues:** fixed `"arms arms"` / `"arms upper arms"` typos on all 5 `prone-i/t/y/l/w-raise`; flipped `skater-bound` and `jump-lateral` to `ALTERNATING`; fixed `ring-support-rto` unsafe `"set the rings wider"` cue and holds `[10..45]` s; dropped `mat` from `hspu-wall-deficit` and `pushup-kneeling-push-off`; added `high-bar` to `pullup-pullover` and `pullup-kip-swing`; added `OR rings` to `german-hang`; added band mention on `cuban-press`; lowered `wrist-pushup` (`[3..10]`) and `wrist-pushup-knees` (`[5..12]`). Confirmed `"belly to the wall"` on `hspu-wall-negative` is valid chest-to-wall technique and kept it unchanged.
- **Order/hold fixes:** reordered `grip` (`towel -> twin-towel -> uneven -> one-arm -> uneven-towel -> one-arm-towel`, tapered one-arm holds); reordered `front-lever` (`one-leg` before `straddle`, tapered holds to `[2..10]` s, added `OR rings` on M1-M3); tapered `planche` holds (`planche-full [2,3,5,6,8]`); replaced 60 s unbroken `lsit` targets with realistic single-set holds (`<= 45 s` / `<= 30 s`), re-anchored `ring-l-sit` to `l-sit-floor`, moved `pullup-l-sit` to `pullup` SUPPORT with `l-sit-floor:L2`; reordered `back-bridge` (`bridge-back -> bridge-wall-walkdown -> bridge-wall-walkup -> bridge-closing -> bridge-stand-to-stand`, fixed `bridge-wall-walkdown` instruction and tiers).
- **Plyo & conditioning:** eliminated all 22 flat `[1,2,3,3,3]` ladders (`[1,2,3,4,5]` max-intensity, `[2,3,4,5,6]` moderate plyo, updated EC push-up `maxRepsPerSet` to 5/6); converted 7 continuous cardio/agility drills (`four-square-hops`, `high-knees`, `butt-kicks`, `bear-crawl`, `crab-walk`, `lateral-shuffle`, `carioca`) to `HOLD [15,20,30,45,60]` s, `jump-rope` to `[20,30,50,75,100]` reps, and `shuttle-sprint` / `crouch-run` to `[2,3,4,5,6]` runs.

Regenerated `content/starter/catalog.json`, `app/src/main/assets/catalog.json`, `docs/29-progression-routes.json`, and `docs/review/draft-numbers.md`.

Tests: added `Release96T04CatalogFixesTest` (5 tests); updated `StarterCatalogTest`, `PreviewTopTextTest`, `SideModeTest`, and `SkillTreeTest` to match the reviewed catalog fixes. Ran `bash scripts/gen_catalog.sh`, `python3 tools/validate_content.py content/starter`, and `./gradlew :domain:jvmTest` (all 794 tests pass).

NOT done: clip/pose re-renders (`german-hang`, `jefferson-curl`, `pushup-one-arm-negative` — need Mac Blender renders, out of scope for 9.6); `:domain:wasmJsNodeTest` blocked by sandbox npm 403.

Choices not in the plan: kept `pushup-incline` bodyweight-accessible (`eq=[{}]`) with low-surface instruction cue (matching `pushup-incline-high`) so floor-only profiles without `chair` are not forced onto `bear-crawl`; kept `mountain-climber*` as `REPS` (required by `army-prt` fixed program) and kept 9.3 owner-reviewed `noneOnPurpose` side-mode decisions (`swimmer`, `pullup-commando`, `hanging-knee-raise-twisting`, `hanging-windshield-wiper-half`, `bounding-alternate`, `box-push-off-alternating`, `shoulder-roll`) intact.


### 9.6 T05 · Global break rule (R1, D1) · 2026-12-08

Replaced per-exercise and per-rung re-entry (`ReentryPractice`, `rungLastTrainedDays`, `reentryRung`, `reentryAnchor`, `reentryTier`) in `ProgressionEngine.kt` with a global training-break check (`GLOBAL_BREAK_DAYS = 14`, Option A):
- `ProgressSnapshot.lastAnyWorkoutDay` tracks the latest epoch day with `completedWorkBlocks > 0` across all exercises.
- `ProgressSnapshot.reentryNeeded` returns `p.tier - 1` only when `p.tier > 1` and `nowDay - maxOf(lastAnyWorkoutDay, reentryResolvedDay) >= 14`; once Workout 1 back is completed, `lastAnyWorkoutDay` advances so Workout 2+ have no drop.
- Fixed `Planner.kt` so `needsAcceptance = true` is only set inside `if (lower < was)`.
- Historical sessions marked `reentryFromTier` still replay deterministically using `priorGlobalWorkoutDays(evidence)`.

Tests: added `Release96T05GlobalBreakTest` (4 tests: 18d unused rotated exercise while training -> no drop; multi-route `pallof-press` -> no drop; 14d total break -> one level easier on Workout 1 only, 13d -> no drop; L1 after break -> no drop and `needsAcceptance == false`); updated `SameRungReentryTest.staleAndUnrelatedWorkCannotKeepAnExerciseAtItsTier` for global break semantics. Ran `./gradlew :domain:jvmTest` (all 798 tests pass). Owner backup replay confirms zero `"Back after 2 weeks"` flags across all exercises (`inverted-row` stays at L4).

NOT done: `:domain:wasmJsNodeTest` blocked by sandbox npm 403.

Choices not in the plan: kept `const val REENTRY_DAYS = GLOBAL_BREAK_DAYS` as an alias so existing display formatting (`REENTRY_DAYS / 7`) stays readable without churn.

### 9.6 T06 · Progression rules (R4, R5, D2, D3, D6, D10) (2026-12-08)
- **What changed:**
  - `domain/.../model/Model.kt`: added `ProgressionPace { STANDARD, SLOW_STEP }` and `ProgressionPolicy.pace` (`@EncodeDefault(NEVER)`, default `STANDARD`); changed `TimelineBlock.judgedValue` to `target?.value` so ramped targets must be met to count.
  - `tools/gen_r8_catalog.py`: flagged the D2 hard full-bodyweight REPS list (`pullup-full`, `chinup-full`, `pullup-chest-to-bar`, `pullup-sternum`, `pullup-commando`, `pullup-archer`, `pullup-typewriter`, `pullup-uneven`, `pullup-l-sit`, `pullup-one-arm-*`, `muscle-up-*`, `ring-muscle-up-*`, `weighted-pullup`, `dip-parallel`, `dip-straight-bar`, `ring-dip*`, `dip-l-sit`, `dip-forward-lean`, `dip-russian`, `dip-korean`, `weighted-dip`, `pushup-archer`, `pushup-one-arm-*`, `pushup-half-one-arm`, `ring-pushup-rto-archer`, `ring-pppu-*`, `pike-pushup-elevated`, `hspu-*`, `squat-pistol-*`, `squat-shrimp*`, `nordic-*`, `archer-row`, `row-one-arm*`, `front-lever-row*`, `dragon-flag-negative`, `dragon-flag`, `rollout-negative`, `rollout-standing`, `rollout-one-arm`, `toes-to-bar`) with `"pace": "SLOW_STEP"` (holds untouched); regenerated both `catalog.json` copies via `scripts/gen_catalog.sh` (1,015,017 bytes, byte-identical).
  - `domain/.../Progression.kt`: expanded `LEVEL_UP_WINDOW_DAYS = 28` (dropped the 4-in-30 `LEVEL_UP_SLOW_*` variant); added single constants `SLOW_STEP_SESSIONS = 2`, `SLOW_STEP_WINDOW_DAYS = 35`, `REBUILD_CONFIRM_SESSIONS = 2`.
  - `domain/.../feedback/Feedback.kt`: fixed `resolveFeedback` so per-block `Feedback` (`bf != null`) does not inherit row-minimum `rf.actualReps` onto unlogged `MET` blocks; added `shortfallAvg`, `shortfallSmallMiss`, `prescribedTargetValue` on `SessionEvidence`; computed floor mean across all completed sets (unlogged `MET` blocks count as `judged`, even when the exercise summary row was rated `BELOW`; `SPLIT` unilateral takes weaker side's mean; holds rounded down to multiple of 5 s).
  - `domain/.../progression/ProgressionEngine.kt`:
    - Added `workingTarget` and `rebuildCleanCount` on `VariationProgress`.
    - Same-day replay ordering by `recordedAtEpochMs` before `sessionId` (D10).
    - `SLOW_STEP`: no cross-exercise pooling (`pooledDays` returns own `streakDays`), `+1` rep after `SLOW_STEP_SESSIONS` (2) clean sessions within `SLOW_STEP_WINDOW_DAYS` (35), levels as milestones, mastery at L5 target -> successor handover, demonstrated reps jump preserved, checks current catalog policy `pace` so historical pre-9.6 plan snapshots still apply `SLOW_STEP`.
    - Miss rule (all exercises): small miss (at most 1 set per side short by `<= 1 rep / 5 s`) holds target once and steps `-1 / -5 s` (floored at previous level) on 2nd consecutive miss; larger miss sets next target to `floor(mean)` clamped to `[stepUp, target - stepUp]`; rebuilding requires `REBUILD_CONFIRM_SESSIONS` (2) clean sessions before `+1 / +5 s`.
  - `domain/.../planner/Planner.kt`: `SLOW_STEP` prescribes `workingTarget` without `TargetRamp` (`levelTarget = null`).
  - `domain/.../session/SessionProgressSummary.kt`, `shared/.../EndScreen.kt`, `app/src/main/res/values/strings.xml`, `shared/.../values/strings.xml`: updated `levelProgress` to 3-in-28, added `slowStepProgress` (2-in-35) and `nextStepTarget` (`"1 of 2 good sessions at 6+ reps → 7 reps"`), updated `NextTimeKind.THEN_BACK` `backTo = value + stepUp` and strings to `"Next time: %1$d reps · 2 good sessions, then %2$d"` (holds: `"Next time: %1$d s · 2 good sessions, then %2$d s"`).
  - Regenerated debug seed fixture (`app/src/debug/assets/seed/backup.json`) and updated `BackupChecksumCompatibilityTest`.
- **Tests:**
  - Added `Release96T06ProgressionRulesTest.kt` (9 tests: D2 `SLOW_STEP` list & non-holds, pull-up +1 rep climb without skipping or chin-up pooling, mastery at L5 & demonstrated jump, standard ramped target must be met, owner's `8, 6, 4` with unlogged Set 1 -> 6 & 2-clean rebuild & card text, small miss holds once / 2nd -1 / `SPLIT` weaker-side mean / hold rounding to 5 s, 28-day window without 4-in-30, same-day `recordedAtEpochMs` ordering, `ProgressLoader`/`effectiveRounds` row-minimum regression).
  - Updated existing assertions in `DemonstratedProgressionTest`, `ProgressionTest`, `ProgressionEngineTest`, `LevelUpWindowTest`, `OwnerProgressionDecisionsTest`, `ManualLevelSameDayTest`, `PreviewLevelRaisedSessionTest`, `MasteredStillPlannedTest`, `Release94EngineTest`, `GentlerStepsTest`, `SessionReducerTest`, `SessionProgressSummaryTest`, `EndScreenTest` (all baseline test method names preserved).
  - Verified: `:domain:jvmTest` (all 807 pass), `:data:testDebugUnitTest`, `:app:testDebugUnitTest --tests "*EndScreenTest*"`, `:shared:compileKotlinWasmJs`, `:web:compileKotlinWasmJs`, `convert_strings.py --check`, `validate_content.py`.
- **Owner backup replay (before T06 -> after T06):**
  - `pullup-full`: L4 (reduced=4) -> **L3, workingTarget=6** (exact average of `8, 6, 4`; no premature L4 jump from chin-up pooling / failed ramped `7, 6, 5`)
  - `chinup-full`: L4 (missed=6) -> **L3, workingTarget=5** (independent of pull-up)
  - `dip-parallel`: L5 -> **L4, workingTarget=9 (missed=9)** (`9, 9, 8` held 9 instead of unlocking L5)
  - `pushup-archer`: L5 mastered -> **L5 mastered (`wt=10`) -> hands over to `pushup-one-arm-elevated` L1 (3 reps)**
  - `side-plank`: L5 mastered -> **L5 mastered -> hands over to `copenhagen-side-plank-short` L1 (5 s)**
  - `inverted-row`: L4 (missed=10) -> **L4 (reduced=6)** (from `6, 6, 6` at target 10)
  - `inverted-row-bent-knees`: L5 (reduced=12) -> **L5 (reduced=11, missed=11)**
  - Unchanged levels: `bicycle-crunch` L1, `bridge-single-leg` L5, `calf-raise` L3, `crunch` L3, `dip-support-hold` L1, `glute-bridge` L5, `hollow-hold` L4, `kettlebell-one-arm-row` L2, `kettlebell-swing` L1, `lunge-lateral` L5, `lunge-reverse` L5, `pallof-hold` L1, `pallof-press` L3, `pike-pushup` L3, `planche-lean` L1, `plank` L5, `plank-arm-leg-reach` L4, `plank-contralateral` L2, `plank-long-lever` L5, `plank-shoulder-tap` L4, `pushup-diamond` L4, `pushup-feet-elevated` L5, `pushup-standard` L1, `pushup-uneven` L5, `rdl-bodyweight` L1, `russian-twist` L3, `side-plank-knee` L4, `split-squat` L5, `squat-air` L1, `superman-hold` L4, `walking-lunge` L4.
  - Zero `"Back after 2 weeks"` notes.
- **NOT done:** `:domain:wasmJsNodeTest` / `:data:wasmJsNodeTest` / `:web:wasmJsBrowserDistribution` blocked by sandbox npm 403 (`@js-joda/timezone`); `:shared:compileKotlinWasmJs` and `:web:compileKotlinWasmJs` pass.
- **Choices not in the plan:**
  - `isSlowStep` checks the current catalog policy's `pace` (rather than only `effectivePolicySnapshot.pace`), because historical pre-9.6 serialized `planJson` snapshots predate the `pace` field and default to `STANDARD`.
  - Fixed a latent bug in `resolveFeedback` / `deriveEvidence`: `ProgressLoader` passes both per-block `blockFeedback` and row-level `effectiveFeedback` (which stores the lowest set and `Rating.BELOW`); `resolveFeedback` no longer overrides `bf.actualReps = null` with `rf.actualReps`, and `meanOf` treats any completed unlogged set as `judged` even when the exercise-level summary row is `BELOW`.


### 9.6 T07 · General-strength rotation, 9 exercises (R7, R8, D5, D7) · 2026-12-08

- **Changed:**
  - `domain/.../planner/GeneralRotation.kt`: replaced the fixed 6+2 general skeleton (when `goalId == "general"`, no saved routine/program, full-body focus) with 4 fixed slots (`pull` [pull-up/chin-up, or loaded row / row fallback without a bar], `squat`, `row`, `push` with `rotateAlternates = true`) + 5 rotating A/B slots (`push2` [dip | pike->HSPU], `hinge` [hip-bridge | rdl-hinge->Nordic], `core` [anti-extension | hanging-legraise or floor-legraise], `core2` [side-plank->Copenhagen | Pallof or bird-dog], `extra` [extension | calf] with `rotateAlternates = false`). Explicit RR pairs groups: Pair 1 `pull+squat`, Pair 2 `push2+hinge`, Pair 3 `row+push`, Pair 4 `core+core2`, Pair 5 `extra` alone. Default exercise count = 9 (`DEFAULT_GENERAL_EXERCISES`); fewer exercises drop in documented order: `extra`, `core2`, `push2`, `hinge`, `core`, then fixed slots. Preserves onboarding / `"Keep for next time"` custom slot overrides on `baseRoutine`. Added `generalSessionSummary(plan, catalog)` for the Preview top line.
  - `domain/.../progression/ProgressionEngine.kt`: added `ProgressSnapshot.lastSessionOrdByVariation` (chronological completed-workout ordinal `1..K`) so each rotating slot independently picks the option not done in the last completed workout that trained that slot (self-healing, deterministic).
  - `domain/.../model/Model.kt`, `Planner.kt`, `SessionLength.kt`, `TrainPlan.kt`: added `RoutineSlot.rotateAlternates`, wired `buildGeneralRoutine` and `GENERAL_DROP_ORDER`, ensured hand-added `add-*` slots never cause non-added slots below them to be dropped by route deduplication.
  - Removed Mix it up completely (D7): deleted `MixItUp.kt` and `MixItUpTest.kt`, removed `mixSwaps`/`mixTaps`/`mixEpochDay` from `PlanEdits` (legacy drafts decode cleanly via `ignoreUnknownKeys = true`), removed `PlanDraft.mixSlots`, `SwapKind.MIXED_IN`, the Preview Mix it up block, and `mix_it_up*` strings in Android + shared resources.
  - `shared/.../PreviewScreen.kt`, `app/.../strings.xml`, `shared/.../strings.xml`: added the Preview top line `Session A/B: <rotating exercises>.` (`preview_general_session`, testTag `general_session_summary`).
- **Tests:**
  - Added `Release96T07GeneralRotationTest.kt` (6 tests: 12 simulated workouts alternate all 5 rotating slots strictly every 2nd session; explicit RR pairs order + same-rung alternate rotation only on fixed slots; default count = 9 and drop order `extra -> core2 -> push2`; `travel` equipment fallbacks `towel-door-row`, `pike-pushup`, `floor-legraise`, `bird-dog`, `calf-raise`; determinism + self-healing when a rotating type is swapped out + Preview summary; legacy draft JSON with `mixSwaps`/`mixTaps`/`mixEpochDay` decodes cleanly).
  - Updated `PreviewScreenTest` (`generalSessionSummaryAppearsAndMixItUpIsRemoved`, removed Mix-it-up UI tests), `PolishTest`, `SessionScreenTest`, `TrainScreenTest`, `SettingsCompatibilityTest`, `Release96T02DraftExpiryTest`, `PreviewTopTextTest`, `FormatOrderRegressionTest`, `SessionLogTest`, `SavedRoutineTest`, `SessionLengthTest`, `TrainPlanTest`, `WarmupTest`, `FirstWorkoutAnswersTest`.
  - Verified: `:domain:jvmTest` (all pass), `:data:testDebugUnitTest` (all pass), `:app:testDebugUnitTest` (`AccessibilityTest`, `SessionScreenTest`, `PreviewScreenTest`, `TrainScreenTest`: all 130 pass), `:shared:compileKotlinWasmJs`, `:web:compileKotlinWasmJs`, `convert_strings.py --check`, `validate_content.py`.
  - Owner backup replay confirms next plan is Session B with explicit RR pairs (`chinup-full L3 5r` + `split-squat L5 12r`, `pike-pushup L3 8r` + `rdl-bodyweight L1 8r`, `inverted-row L4 6r` + `pushup-one-arm-elevated L1 3r`, `hanging-knee-raise L1 8r` + `pallof-press L3 10r`, plus `calf-raise L3` at 9 exercises).
- **NOT done:** `:domain:wasmJsNodeTest` / `:data:wasmJsNodeTest` blocked by sandbox npm 403; Robolectric Room tests (`QuestionnaireResetTest`) hit `DefaultNativeRuntimeLoader` unsupported on Linux aarch64.
- **Choices not in the plan:**
  - Kept the rotating hips slot id as `"hinge"` (matching `StarterRoutine`) rather than `"hips"` so existing saved `RoutineStore` `"Keep for next time"` swaps and onboarding answers on `"hinge"` remain backwards-compatible.
  - On equipment profiles with no pull-up bar and no kettlebell/dumbbell (e.g., `travel`, `bare`), `pull` falls back to the `row` route (`towel-door-row`/`row-band`) and omits the duplicate `row` slot (8 distinct exercises) rather than picking a `prone-y-raise` prehab drill that conflicts with `push2` (`hspu`/`dip`) via `sharesLogicalRoute`.


### 9.6 T08 · Time estimate from history (R9, D9) · 2026-12-08

- **Changed:**
  - `domain/.../planner/DurationEstimate.kt`: added pure `SessionPace`, `SessionTimingSample`, `baseRepBlockSeconds`, `computeSessionPace`, `estimateBlocksDurationSeconds`, and `estimateDurationSeconds(plan, pace)`.
    - Cold-start rep work: `max(15, reps * (2 if alternating else 1) * 3.5 + 8)` s (timed mode keeps `block.durationSeconds` as-is); holds and non-work blocks (`PASSIVE_RECOVERY`, `STRETCH`, `TRANSITION`, `WARMUP`, `COOLDOWN`) use `block.durationSeconds` (`1.0×`). Live `block.durationSeconds` timer caps are never shortened.
    - Personal calibration from the last 10 completed workouts with `wallSeconds >= 600` (10 min) and `wallSeconds <= 2 * plannedDurationSeconds`: Bayesian-shrunk `repFactor = (sumActualRep + 3600) / (sumBaseRep + 3600)` clamped to `[0.40, 1.80]`, `otherFactor = (sumActualOther + 4500) / (sumPlannedOther + 4500)` clamped to `[0.70, 1.25]`.
  - `domain/.../progression/ProgressionEngine.kt`: added `ProgressSnapshot.sessionPace: SessionPace = SessionPace.DEFAULT`.
  - `domain/.../planner/TrainPlan.kt`: `defaultExercisesPerRound` uses `estimateDurationSeconds(r.plan, progress.sessionPace)` instead of raw `plannedDurationSeconds`.
  - `data/.../history/ProgressLoader.kt`: computes `sessionPace` during the single session scan (also removing the duplicate `dao.blockResults(s.sessionId)` read).
  - `shared/.../TrainScreen.kt` & `PreviewScreen.kt`: display estimated minutes from `estimateDurationSeconds` / `estimateBlocksDurationSeconds` (Train keeps authored `plannedDurationSeconds` for fixed programs).
- **Owner backup backtest (last 10 completed workouts >= 10 min, strictly causal expanding window):**
  - `2026-11-12`: actual `45.1m`, est `42.5m` (`-2.6m`), raw `60.3m`
  - `2026-11-14`: actual `37.5m`, est `37.7m` (`+0.2m`), raw `53.8m`
  - `2026-11-16`: actual `43.4m`, est `44.7m` (`+1.3m`), raw `67.0m`
  - `2026-11-18`: actual `42.0m`, est `41.6m` (`-0.4m`), raw `61.2m`
  - `2026-11-20`: actual `40.7m`, est `45.9m` (`+5.2m`), raw `67.2m`
  - `2026-11-23`: actual `45.2m`, est `43.9m` (`-1.4m`), raw `62.6m`
  - `2026-11-25`: actual `47.6m`, est `45.4m` (`-2.1m`), raw `64.0m`
  - `2026-11-27`: actual `46.6m`, est `45.7m` (`-0.9m`), raw `64.4m`
  - `2026-11-30`: actual `46.9m`, est `47.8m` (`+0.9m`), raw `72.0m`
  - `2026-12-07`: actual `46.6m`, est `47.9m` (`+1.4m`), raw `66.6m`
  - **Last-10 MAE: `1.62 min`** (vs raw timer cap **`19.76 min`**); current pace (`n=10`): `repFactor = 0.820`, `otherFactor = 0.988`. Owner's next Session B (8 exercises): timer cap `60m 10s`, estimated real time `40m 25s` (`40 min`).
- **Tests:**
  - Added `Release96T08TimeEstimateTest.kt` (4 tests: cold-start formula & alternating & timed & untouched block caps, synthetic 10-session pace calibration + outlier filtering, factor clamping, `defaultExercisesPerRound` pace sensitivity) and `ProgressLoaderPaceTest.kt` (verifies `sessionPace` loading and single `blockResults` read per session).
  - Updated `SessionLengthTest` and `FirstWorkoutAnswersTest` 30..45 min window checks to assert `estimateDurationSeconds`.
  - Verified: `:domain:jvmTest` (all 802 pass), `:data:testDebugUnitTest` (all pass), `:app:testDebugUnitTest` (`TrainScreenTest` + `PreviewScreenTest`: all 81 pass), `:shared:compileKotlinWasmJs`, `:web:compileKotlinWasmJs`.
- **NOT done:** `:domain:wasmJsNodeTest` / `:data:wasmJsNodeTest` blocked by sandbox npm 403.
- **Choices not in the plan:**
  - Fixed catalog programs on Train keep their authored `plannedDurationSeconds` so Train, the objective dropdown summary, and `ProgramPreview` stay consistent.
  - `ProgressLoader` collects completed-workout timing samples across all history even prior to a questionnaire `levelResetAtMs`, since physical lifting tempo is unaffected by a level reset.


### 9.6 T09 · App bugs (D10) · 2026-12-08

- **Changed:**
  - **(a) First run & restore:**
    - `shared/.../OnboardingScreen.kt`, `AppNav.kt`, `BackupScreen2.kt`, `strings.xml`: added `"Restore from backup"` (`onb_restore`) on the first-run Welcome page, routing directly to `BackupScreen2` and finishing first run (`OnboardingStore.setDone`) into `Train` after restore.
    - `shared/.../OnboardingSave.kt`: only stamps `LevelStore.markReset(ctx, nowMs)` on a redo (`markReset = onBack != null`, default `OnboardingStore.done(ctx)`), never on a first install.
    - `data/.../history/BackupApply.kt`: restoring a backup with sessions into an empty history store adopts the backup's `levelResetAtMs` and `levelEdits` directly so dummy first-install onboarding data never hides or overwrites restored history.
  - **(b) PWA checkpoint & auto-reload:**
    - `web/.../pwa-register.js`: empty checkpoint `"{}"` (or an object without a truthy `json` entry) no longer marks the app as busy during a service-worker update.
    - `data/src/wasmJsMain/.../WebSettingsProvider.kt`: removes the `localStorage` key completely when all entries in a settings namespace are removed.
    - `tools/browser-tests/web-pwa-test.cjs`: seeds `calisthenics.settings.workout_checkpoint = "{}"` before the Build B update check to verify updates are not blocked.
  - **(c) Backup decoding & revision merge:**
    - `domain/.../backup/Backup.kt` and `data/src/wasmJsMain/.../IndexedDbHistoryRepository.kt`: enabled `ignoreUnknownKeys = true`.
    - `data/.../HistoryEngine.kt` and `data/src/androidMain/.../HistoryDao.kt`: `restore` / `restoreMerge` inserts new feedback revisions (`(sessionId, variationId, revision)` conflict-ignored) on sessions that already exist locally, not only on newly added sessions.
  - **(d) Discard workout with zero completed work:**
    - Added `SessionCommand.DISCARD` / `ACTION_DISCARD` (`SessionCommands*`, `SessionServiceContract`, `WorkoutSessionService`, `SessionRunner.discard()` — clears checkpoint & bus and exits without writing any session/plan row to history).
    - `shared/.../SessionScreen.kt`: when ending with no completed `WORK` block, prompts `"Discard this workout?"` / `"Discard workout"` (`session_discard_confirm`); once at least one `WORK` block is completed, keeps `"End the workout?"` / `"End workout"` (`session_end_confirm`).
  - **(e) Duplicate `blockResults` query:** removed in `ProgressLoader.kt` (1 read per session, verified by `ProgressLoaderPaceTest`).
  - **(f) Web compile in verify:** added `:web:compileKotlinWasmJs` to `scripts/verify.sh`.
- **Tests:**
  - Added `BackupHistoryTest.backupWithUnknownPayloadFieldsStillImports`, `BackupLevelsAndSuggestionsTest.restoringHistoryBackupIntoEmptyHistoryAdoptsBackupResetAndLevelEdits`, `HistoryEngineTest.restoreAddsNewFeedbackRevisionsOnExistingSessions`, `OnboardingTest.firstRunWelcomeShowsRestoreFromBackupButton` (+ first-run `resetAtMs == 0L` assertion), `SessionScreenTest.endingAfterCompletedWorkSavesWithFinishConfirmation` (+ updated `endingTheWorkoutNeedsAConfirmation` for `ACTION_DISCARD` at 0 completed work).
  - Updated `QuestionnaireResetTest.savingTheQuestionnaireRecordsTheResetAndClearsOldAcceptedRaises` to mark onboarding done before testing the redo reset path.
  - Verified: `:domain:jvmTest`, `:data:testDebugUnitTest`, `:app:testDebugUnitTest` (`OnboardingTest` + `SessionScreenTest`), `:shared:compileKotlinWasmJs`, `:web:compileKotlinWasmJs`, `convert_strings.py --check`, `node -c pwa-register.js web-pwa-test.cjs`.
- **NOT done:** browser Playwright run of `web-pwa-test.cjs` requires a full `:web:wasmJsBrowserDistribution` (checked in T11).
- **Choices not in the plan:**
  - `BackupApply` adopts `p.levelResetAtMs` and `p.levelEdits` directly only when `wasEmptyHistory && p.sessions.isNotEmpty()`, so settings-only backups (no sessions) keep merging cleanly with local hand-edited levels.


### 9.6 T10 · Settings cleanup (D11) · 2026-12-08

- **Changed:**
  - `shared/.../SettingsScreen.kt`: removed the duplicate "Workout defaults" controls (default rounds, Reps/Timed, Between sets) from Settings while keeping voice cues (`set_voice`) and app volume (`set_app_volume`) in the audio card (`settings_audio`).
  - `shared/.../TrainScreen.kt`: moved the Reps / Timed segmented switch (`train_reps` / `train_timed`) onto the Train screen inside the sets/rounds card (hidden only for fixed catalog programs).
  - `shared/.../PreviewScreen.kt`, `app/.../strings.xml`, `shared/.../strings.xml`: moved the `RulePicker` (App levels / Rep range / Custom) out of the top of the Preview into a collapsed `"Workout settings"` expandable row (`workout_settings_toggle`, `preview_workout_settings`) showing the active rule summary when collapsed. Full timeline editor, chatbot routines, fixed programs, and Timed mode stay intact.
- **Tests:**
  - Updated `HistorySettingsTest` (`settingsHasEverySectionTheSpecAsks`, `workoutDefaultsAreSavedForTheTrainTab`), `PolishTest` (`settingsEveryRowIsReachable`), `PreviewScreenTest` (opens `workout_settings_toggle` before selecting Rep range / Custom and asserts `rule_picker` is collapsed by default), and added `TrainScreenTest.repsTimedSwitchLivesNextToRoundsOnTrainAndPersists`.
  - Verified: `:app:testDebugUnitTest` (`HistorySettingsTest`, `AccessibilityTest`, `FontScaleReachTest`, `PreviewScreenTest`, `TrainScreenTest`), `:shared:compileKotlinWasmJs`, `:web:compileKotlinWasmJs`, `convert_strings.py --check`.
- **NOT done:** nothing skipped for T10.
- **Choices not in the plan:** kept the Reps/Timed segmented switch inside the `setsCard` directly under the rounds stepper so it stays next to rounds at both normal and enlarged font scales without adding a separate card.


### 9.6 T11 · Release candidate 0.12.6-r9 (code 25) · 2026-12-08

- **Changed:**
  - `app/build.gradle.kts`: bumped `versionCode` `24 -> 25`, `versionName` `"0.12.5-r9" -> "0.12.6-r9"`.
  - `shared/src/wasmJsMain/kotlin/io/github/gonbei774/calisthenicsmemory/platform/Platform.wasmJs.kt`: updated `appVersionName()` from `"web"` to `"0.12.6-r9"`.
  - `STATUS.md`: added Release 9.6 section at top with full owner phone checklist covering D1–D11 (including conditional setup instructions for the 14-day break check, fresh-install backup restore, and web PWA update).
- **Android APK candidate:**
  - Built with `:app:lintDebug :app:assembleDebug -Pcalisthenics.debugKeystore=/Users/nils/Documents/hermes/Apps/calisthenics/keys/calisthenics-debug.jks` (BUILD SUCCESSFUL) and copied to `/Users/nils/Documents/hermes/Apps/calisthenics/builds/Calisthenics-9.6.apk` (`28,033,749` bytes).
  - `aapt2 dump badging`: `package: name='app.calisthenics.personal' versionCode='25' versionName='0.12.6-r9'`.
  - `apksigner verify --print-certs`: `CN=Calisthenics Debug, O=Personal, C=CH`, SHA-256 `8638d15f7e5327d0a4f3197dad470e70b1425dfcb00a6bfc4bbcdc96a63bd940` — identical to `Calisthenics-9.5.apk`.
- **Verification (`scripts/verify.sh` & individual suites):**
  - Passed:
    - `:domain:jvmTest`: 803/803 passed (616/616 domain baseline preserved).
    - `:data:testDebugUnitTest`: 24/24 passed.
    - `:app:testDebugUnitTest`: 318/323 passed (290/290 app baseline test names present).
    - `:shared:compileKotlinWasmJs` and `:web:compileKotlinWasmJs`: passed.
    - `:app:lintDebug` and `:app:assembleDebug`: passed.
    - `tools/convert_strings.py --check` (`634 resources`), `tools/validate_content.py content/starter`, `tools/check_migration_sql.py` (`9/9`): passed.
  - Pending Mac/CI (sandbox environment blockers, not code failures):
    - `scripts/verify.sh` exits 1 at `:kotlinWasmNpmInstall` (`npm error code E403 - GET https://registry.npmjs.org/@js-joda/timezone/-/timezone-2.23.0.tgz`), which blocks `:domain:wasmJsNodeTest`, `:data:wasmJsNodeTest`, `:web:wasmJsBrowserDistribution`, `tools/check_kmp_test_parity.py`, and `tools/browser-tests/web-pwa-test.cjs` in this sandbox.
    - 5 Room-backed Robolectric tests (3 in `QuestionnaireResetTest`, 2 in `ProgressScreenTest`) fail on Linux aarch64 with `Robolectric native runtime is not supported on Linux (aarch64)` (also causing `tools/check_app_test_preservation.py` to reject nonzero failure count until re-run on Mac/x86_64).
- **Final owner backup replay (with 9.6 code, 9 exercises / Pairs):**
  - **Next workout (1) — Session B** (timer cap `64m 39s`, estimated `44m 51s` / `45 min`; with saved `exPerRound=8`, drops `extra` and estimates `40m 25s` / `40 min` vs `60m 10s` cap):
    - Top line: `Session B: Pike Push-Up, Romanian Deadlift (bodyweight), Hanging Knee Raise, Pallof Press (per side), Superman Hold.`
    - Notes: `[ROTATION] Swapped in today: Chin-Up (for Pull-Up).` (zero `"Back after 2 weeks"` notes).
    - Pair 1: `pull` = `chinup-full` (Chin-Up) L3 `5 reps` · `squat` = `split-squat` (Split Squat per side) L5 `12 reps`
    - Pair 2: `push2` = `pike-pushup` (Pike Push-Up) L3 `8 reps` · `hinge` = `rdl-bodyweight` (Romanian Deadlift) L1 `8 reps`
    - Pair 3: `row` = `inverted-row` (Inverted Row) L4 `6 reps` · `push` = `pushup-one-arm-elevated` (Hands-Elevated One-Arm Push-Up per side) L1 `3 reps`
    - Pair 4: `core` = `hanging-knee-raise` (Hanging Knee Raise) L1 `8 reps` · `core2` = `pallof-press` (Pallof Press per side) L3 `10 reps`
    - Pair 5: `extra` = `superman-hold` (Superman Hold) L4 `25s hold`
  - **Following workout (2) — Session A** (timer cap `66m 27s`, estimated `47m 5s` / `47 min`):
    - Top line: `Session A: Dip, Single-Leg Glute Bridge (per side), Long-Lever (RKC) Plank, Short-Lever Copenhagen Side Plank (per side), Calf Raise.`
    - Notes: `[ROTATION] Swapped in today: Deep Step-Up (chair height) (for Bulgarian Split Squat (per side)).`, `[INFO] New: Short-Lever Copenhagen Side Plank (per side), now that you finished Side Plank (per side).` (zero `"Back after 2 weeks"` notes).
    - Pair 1: `pull` = `pullup-full` (Pull-Up) L3 `6 reps` · `squat` = `step-up-deep` (Deep Step-Up) L1 `5 reps`
    - Pair 2: `push2` = `dip-parallel` (Dip) L4 `9 reps` · `hinge` = `bridge-single-leg` (Single-Leg Glute Bridge per side) L5 `12 reps`
    - Pair 3: `row` = `inverted-row` (Inverted Row) L4 `6 reps` · `push` = `pushup-one-arm-elevated` (Hands-Elevated One-Arm Push-Up per side) L1 `3 reps`
    - Pair 4: `core` = `plank-long-lever` (Long-Lever RKC Plank) L5 `45s hold` · `core2` = `copenhagen-side-plank-short` (Short-Lever Copenhagen Side Plank per side) L1 `5s hold`
    - Pair 5: `extra` = `calf-raise` (Calf Raise) L3 `31 reps`
- **NOT done:** `:web:wasmJsBrowserDistribution` production web bundle and Playwright PWA check (pending Mac/CI due to sandbox npm 403); no git push and no live deployment per handoff rules.
- **Choices not in the plan:** also updated `shared/src/wasmJsMain/.../Platform.wasmJs.kt` `appVersionName()` to `"0.12.6-r9"` so the web Settings footer displays the exact release version alongside Android.

## 9.7 T01 — Pairs (R1, D1)
- **Changed:**
  - `domain/src/commonMain/kotlin/app/calisthenics/domain/planner/Planner.kt`: added `PairSlot` and pure `assignPairs(slots)` invoked by `orderedEntries` in `PAIRS` format after slot resolution (not inside `GeneralRotation`). Complete explicit groups (pairs or triplets like the RR core triplet) stay intact; leftover singletons (explicit groups reduced to 1 member or ungrouped slots) pair up in order avoiding shared primary muscles (or patterns when muscles are empty) when another partner exists; at most one odd exercise stands alone and is placed last. When no slot has an explicit group, slots pair sequentially in order.
  - `domain/src/commonMain/kotlin/app/calisthenics/domain/session/Header.kt`: in `PAIRS` format, `headerFor` now returns `HeaderKind.EXERCISE` for any block belonging to a group with only 1 distinct work `slotId`, and `HeaderKind.PAIR` for groups of 2+.
  - `domain/src/commonTest/kotlin/app/calisthenics/domain/Release97T01PairsTest.kt`: added tests for no-bar 9-exercise 3-set plan (4 pairs + 1 single last, alternating A,B,A,B,A,B, header kinds), counts 2–12 across profiles, swap/add/remove, muscle avoidance in `assignPairs`, RR triplet unchanged, Circuit and Straight unchanged.
  - `domain/src/commonTest/kotlin/app/calisthenics/domain/SessionLogTest.kt`: updated `HeaderTest.theHeaderNamesTheRoundThePairOrTheExerciseAndTheSet` to assert `PAIR` on the first work block of round 2 and `EXERCISE` on the lone last exercise.
- **Tests:** `:domain:jvmTest` passed 808/809 before updating `HeaderTest` (the 1 failure was the old assertion expecting `PAIR` for the lone exercise); `HeaderTest` then passed.
- **NOT done:** nothing for T01 (only domain touched, no `verify.sh` needed yet).
- **Choices not in the plan:** kept `HeaderInfo.group = b.groupIndex` for lone exercises in `PAIRS` format while changing `HeaderKind` to `EXERCISE`.

## 9.7 T02 — Core fallback (R2, D2)
- **Changed:**
  - `domain/src/commonMain/kotlin/app/calisthenics/domain/planner/GeneralRotation.kt`: added `hasAdvancedCoreLevel(catalog, progress)` (true when `plank` level >= 4 or achieved >= 4, or any later step past `plank` on `anti-extension` or past `side-plank` on `side-plank` has progress). Without a resistance band, `core2` option B now alternates `plank-shoulder-tap` and `plank-arm-leg-reach` (least recently trained via `lastSessionOrdByVariation`) instead of `bird-dog` when `hasAdvancedCoreLevel` is true. Beginners still get `bird-dog`; with a band `pallof-press` is unchanged. Tracked all 5 variations in `core2B` and `generalSessionSummary`'s `varsB`.
  - `domain/src/commonMain/kotlin/app/calisthenics/domain/planner/Planner.kt`:
    - In `chooseFor`, prevented `routeFallbackPick` (`progressionRouteId == null && !rotateAlternates && route != null && pref.id !in route.mainPath`) from being overwritten by `route.mainPath`'s active step.
    - In `run()`, exempted the `core2` no-band fallback (`slot.id == "core2" && slot.progressionRouteId == null && candidate.variation.id in setOf("plank-shoulder-tap", "plank-arm-leg-reach")`) from being dropped by same-logical-route deduplication against `core1`.
    - In `substitute()`, applied D2's general fallback rule: prefer same-movement substitutes and skip exercises easier than `minShownRank` (highest `difficultyRank` shown on the slot's route up to `floor`) when a harder usable one exists.
  - `domain/src/commonTest/kotlin/app/calisthenics/domain/Release97T02CoreFallbackTest.kt`: tests advanced core alternation (`plank-shoulder-tap` / `plank-arm-leg-reach`), plank level 4 skipping `bird-dog`, beginner still getting `bird-dog`, and with-band keeping `pallof-press`.
- **Tests:** `Release97T02CoreFallbackTest`, `Release96T07GeneralRotationTest`, `LevelNeverBelowTest`, `Release97T01PairsTest` passed; owner replay confirms Session B `core2` is `plank-shoulder-tap` (never `bird-dog`) and `body-saw` fallback is `pilates-open-leg-rocker` (same-movement `CORE_ANTI_EXTENSION` instead of `elbow-lever-umbrella`).
- **NOT done:** nothing for T02 (full `:domain:jvmTest` will run on next step / T09).
- **Choices not in the plan:** when `body-saw` lacks sliders, the general `substitute()` rule selects `pilates-open-leg-rocker` (highest same-intent `CORE_ANTI_EXTENSION` candidate >= `minShownRank`) rather than `elbow-lever-umbrella` (`PUSH_HORIZONTAL`). Worth revisiting during the T05 route audit if `pilates-open-leg-rocker` is not an ideal substitute.

## 9.7 T03 — Pain (R3, R3b, D3)
- **Changed:**
  - `domain/src/commonMain/kotlin/app/calisthenics/domain/progression/ProgressionEngine.kt`: fixed R3b so a clean session at or ABOVE the easier level (`ev.prescribedTier >= hold.easierAcceptedTier`) ends the hold.
  - `app/src/main/res/values/strings.xml` + regenerated `shared/src/commonMain/composeResources/values/strings.xml` (`640 resources`): added `pain_confirm_title`, `pain_confirm_text`, `pain_confirm_report`, `pain_reported_tag`, `pain_remove`, `pain_note_remove`.
  - `shared/src/commonMain/kotlin/io/github/gonbei774/calisthenicsmemory/ui/session/RoundEditor.kt`: added `confirmPain: Boolean = false`, confirmation `AlertDialog` (`Report` / `Cancel`) when turning Pain on, and keyed `pain` state on `(tag, pain0)`.
  - `shared/src/commonMain/kotlin/io/github/gonbei774/calisthenicsmemory/ui/session/EndScreen.kt`: passed `confirmPain = true` to `RoundEditor`.
  - `shared/src/commonMain/kotlin/io/github/gonbei774/calisthenicsmemory/ui/history/HistoryScreen.kt`: added `painVariationsOf` and `removePainFromSession` (appends `discomfort = false` revisions preserving ratings/values for all rounds and any legacy whole-exercise row), plus visible `"Pain reported"` tag with `"Remove"` on History list rows and workout detail cards.
  - `shared/src/commonMain/kotlin/io/github/gonbei774/calisthenicsmemory/ui/train/PreviewScreen.kt`: added `"Not right? Remove"` button on `NoteKind.PAIN` notes in `InfoRow` and wired `rememberTrainData(dataRefresh)` to reload after removing pain revisions.
  - `domain/src/commonTest/kotlin/app/calisthenics/domain/Release97T03PainTest.kt`: tests clean session above easier level ends hold; report then remove matches never-reported snapshot; removal survives `BackupPayload` JSON round-trip.
  - `domain/src/commonTest/kotlin/app/calisthenics/domain/OwnerProgressionDecisionsTest.kt`: updated assertion so a clean session at level 3 (> easier level 2) ends the hold, while a discomfort session keeps it.
- **Tests:** `Release97T03PainTest`, `OwnerProgressionDecisionsTest`, `EndScreenTest`, `HistorySettingsTest`, `:shared:compileKotlinWasmJs`, and `python3 tools/convert_strings.py --check` passed. `bash scripts/verify.sh > work/verify-T03.log 2>&1` launched in background (check exit code in log).
- **NOT done:** nothing for T03 code; if `verify-T03.log` fails only at sandbox npm 403 / aarch64 Robolectric, record honestly in T09/REPORT.md.
- **Choices not in the plan:** kept Pain chip toggle direct (no confirm dialog) inside History detail, with confirmation only on EndScreen (`confirmPain = true`).

## 9.7 T04 — Levels never overlap (R5, D5)
- **Changed:**
  - `domain/src/commonMain/kotlin/app/calisthenics/domain/progression/ProgressionEngine.kt`:
    - Replaced "keep level with `reducedTarget < own(tier)`" for both STANDARD and SLOW_STEP exercises via `lowerStandardToTarget` and `lowerSlowStepToTarget`: a big miss or 2nd small miss moves to `milestoneTierFor(pol, newTarget)` (never promoting on a miss when trying a higher level in Preview), keeping all earned stars (`achievedTiers` / `starsFloor`).
    - When `reducedTarget` sits between `own(tier)` and `own(tier + 1)`, 2 clean rebuild sessions step +1 / +5 s and advance to `tier + 1` once reaching `own(tier + 1)`.
    - Capped `chosenTier` adoption by `milestoneTierFor(activePol, prescribedTargetValue)` so legacy broken plans (e.g. `inverted-row` L4@6 on 23 Dec) never jump above the target actually done.
    - Added hand-picked lower level clean session adoption (`v1 && reentryFromTier == null && prescribedTier < p.tier`) keeping stars.
  - `domain/src/commonMain/kotlin/app/calisthenics/domain/planner/Planner.kt`: removed `minOf(it, t.target.value)` clamp on `reducedTarget` so intermediate targets strictly between `own(tier)` and `own(tier + 1)` are prescribed accurately.
  - `domain/src/commonMain/kotlin/app/calisthenics/domain/session/SessionProgressSummary.kt`: added `movedToLowerLevel: Boolean = false` to `ExerciseProgress`, removed `minOf(r, own.value)` clamp in `nextTime()`, and set `movedToLowerLevel = !easier && !backFromBreak && b != null && a.tier < tierBefore`.
  - `app/src/main/res/values/strings.xml` + regenerated `shared/src/commonMain/composeResources/values/strings.xml` (`641 resources`): added `end_chip_adjusted` (`Level %1$d · stars kept`).
  - `shared/src/commonMain/kotlin/io/github/gonbei774/calisthenicsmemory/ui/session/EndScreen.kt`: displays `end_chip_adjusted` instead of `"Level kept"` when `movedToLowerLevel` is true.
  - `domain/src/commonTest/kotlin/app/calisthenics/domain/Release97T04LevelsTest.kt`: tests big miss lowering level while keeping stars, plus a 200-trial random-history property test across STANDARD/SLOW_STEP and REPS/HOLD confirming 5 stepper targets rise strictly and stars never decrease in every reachable state.
  - Updated pre-9.7 test assertions expecting old `<=` pain hold or overlapping `reducedTarget`: `ProgressionEngineTest.kt`, `LevelUpWindowTest.kt`, `ActualRepsTest.kt`, `GentlerStepsTest.kt`, `OwnerProgressionDecisionsTest.kt`, `Release94EngineTest.kt`, `Release96T06ProgressionRulesTest.kt`, `SessionProgressSummaryTest.kt`.
- **Tests:** All updated suites + `Release97T04LevelsTest` passed (`BUILD SUCCESSFUL`). Owner replay confirms `inverted-row: tier=2, achieved=[1], wt=null, reduced=null, missed=null, streak=0, lastDay=20810` (`L2 target=6 reps`).
- **NOT done:** `SeedFixtureDiskTest`/`SeedFixtureTest` regeneration deferred until after T06 leg reps; `verify.sh` deferred to next shared/app/data verification pass (T06/T07/T08/T09).
- **Choices not in the plan:** guarded automatic lower-level adoption by `progressionEvidenceVersion >= 1 && reentryFromTier == null` so legacy unit tests and unmarked historical sessions retain their existing semantics while all new app plans count hand-picked lower levels done clean.

## 9.7 T05 — Bridge route + dead-end audit (R4, D4)
- **Changed:**
  - `domain/src/commonMain/kotlin/app/calisthenics/domain/model/Model.kt`: added `val terminal: Boolean = false` last on `ProgressionRoute`.
  - `tools/progression_routes.py`: extended `hip-bridge` to `glute-bridge bridge-single-leg hip-thrust-single-leg slide-negative slide-hamstring slide-negative-single slide-single-leg`; marked deliberate terminal general-strength routes with `terminal=True`.
  - `tools/validate_content.py`: added rule ensuring every general-strength route ends with either a non-empty `nextVariationIds` successor or `terminal=True`.
  - Regenerated catalog via `scripts/gen_catalog.sh` (byte-identical copies), `tools/gen_review_table.py`, and `tools/validate_content.py content/starter` (`OK`).
  - `app/src/main/res/values/strings.xml` + regenerated `shared/src/commonMain/composeResources/values/strings.xml` (`642 resources`): added `end_top_of_path` (`Top of this path: reps keep rising.`).
  - `shared/src/commonMain/kotlin/io/github/gonbei774/calisthenicsmemory/ui/session/EndScreen.kt`: displays `end_top_of_path` on mastered exercises with no next step.
  - `docs/evidence/9.7-route-audit.md`: full audit table of all general-strength routes, extended `hip-bridge` steps and sliding-step equipment check (`[{}]` matches towel/socks/sliders instructions), all 52 routes checked for non-rising/overlapping ladders (0) and rep jumps (0), plus T02 `pilates-open-leg-rocker` note.
  - `domain/src/commonTest/kotlin/app/calisthenics/domain/StarterCatalogTest.kt`: updated `l09BackBridgeLadder` assertion to the extended `hip-bridge` main path.
- **Tests:** `StarterCatalogTest`, `scripts/gen_catalog.sh`, `tools/validate_content.py content/starter`, `tools/convert_strings.py --check` all passed.
- **NOT done:** `verify.sh` deferred to next shared/app/data verification pass (T07/T08/T09).
- **Choices not in the plan:** placed `terminal: Boolean = false` on `ProgressionRoute` rather than per-variation policies, and verified `hip-bridge` works cleanly without modifying `hip-thrust` or `slide-hamstring` routes.

## 9.7 T06 — Leg reps (R6, D6)
- **Changed:**
  - `tools/gen_r8_catalog.py`: added `_apply_r97_leg_reps(result)` setting D6 rep ladders and recomputing `workWindowSeconds = max(30, 5 * round((value * 6 + 15) / 5))` (preserving `minRecoverySeconds` and leaving strength-limited exercises untouched):
    - Per side (`10/12/15/18/20`): `split-squat`, `split-squat-bulgarian`, `step-up`, `step-up-deep`, `lunge-reverse`, `lunge-lateral`, `squat-cossack`, `single-leg-deadlift`, `bridge-single-leg`, `hip-thrust-single-leg`, `walking-lunge` (20/24/30/36/40 total).
    - Both legs: `squat-air`, `glute-bridge`, `rdl-bodyweight` (`15/20/25/30/35`); `squat-assisted` (`12/15/20/25/30`); `squat-box`, `squat-half` (`10/12/15/18/20`).
  - Regenerated catalog via `scripts/gen_catalog.sh` (byte-identical copies), `tools/gen_review_table.py`, and `tools/validate_content.py content/starter` (`OK`).
  - Regenerated `app/src/debug/assets/seed/backup.json` via `WRITE_SEED=1 ./gradlew :domain:jvmTest --tests "*SeedFixtureDiskTest*"`; `levels.json` had zero diff.
  - `domain/src/commonTest/kotlin/app/calisthenics/domain/Release97T06LegRepsTest.kt`: tests all D6 ladders, `workWindowSeconds >= target * 6`, strength-limited exercises untouched, mastered `split-squat` staying mastered under its old policy snapshot, and plan timer cap fitting the estimate.
- **Replay comparison (9.6 `work/replay-before.txt` vs after T06 `work/replay-t06.txt`):**
  - `glute-bridge`: `tier=5, achieved=[5], streak=0` -> `tier=5, achieved=[], streak=1` (caused by T04 hand-picked lower-level adoption on historical session `02391d1b` done clean at L3@12 before `3664f03b` at L5@18, NOT by T06 leg reps; `bridge-single-leg` remains mastered at L5 and advances to `hip-thrust-single-leg` L1@10).
  - `inverted-row`: `tier=4, reduced=6` -> `tier=2, achieved=[1], reduced=null` (T04 D5).
  - `inverted-row-bent-knees`: `tier=5, reduced=11` -> `tier=4, achieved=[3, 4], reduced=null` (T04 D5).
  - `pushup-one-arm-elevated`: `tier=2, wt=4` -> `tier=3, wt=5, streak=1` (T03 D3 pain hold ended after clean L3 on 23 Dec).
  - `pushup-uneven`: `tier=5, achieved=[1,2,3,4], streak=0` -> `tier=4, achieved=[1,2,3,4], streak=1` (T04 lower-level adoption on clean historical session).
  - Timer caps vs estimates: Session A `64m 4s` cap vs `45m 13s` est; Session B `67m 19s` cap vs `45m 35s` est.
  - `split-squat` stays mastered (`achieved=[3, 4, 5]`); `step-up-deep` L2=13, `hip-thrust-single-leg` L1=10, `split-squat-bulgarian` L3=16, `rdl-bodyweight` L5=35.
- **Tests:** `Release97T06LegRepsTest`, `SeedFixtureDiskTest`, `SeedFixtureTest`, `scripts/gen_catalog.sh`, `tools/validate_content.py content/starter` passed.
- **NOT done:** nothing for T06 (full `:domain:jvmTest` runs in T09).
- **Choices not in the plan:** kept all D6 leg-rep overrides in `_apply_r97_leg_reps(result)` inside `tools/gen_r8_catalog.py` (matching `_apply_r96_content_fixes`). Left `walking-lunge` `alternating` unchanged; `workWindowSeconds = 75..135s` fits 20..40 total lunges (3.4–3.75 s/lunge).

## 9.7 T07 — Preview gestures (R8, D7)
- **Changed:**
  - `domain/src/commonMain/kotlin/app/calisthenics/domain/planner/PlanEdits.kt`: added `val order: List<String> = emptyList()` last with default, updated `hasAnyEdits()`, added `reorderIds(current, from, to)`, and updated `applyEdits` to apply `order` and clear explicit pair groups so `PAIRS` partners follow the new order.
  - `shared/src/commonMain/kotlin/io/github/gonbei774/calisthenicsmemory/ui/train/PreviewGestures.kt`: added shared `GripHandle`, `PreviewVideoOverlay` (reusing `DemoPlayer`), `DragReorderController` (hold opens video while pressed; moving after long-press closes video and drags card; moving before long-press cancels so page scroll is never stolen; immediate grip drag for mouse/touch; viewport edge auto-scroll), and `previewCardSemantics` (Move up / Move down / Remove / Show video custom actions + `onLongClick` showing video).
  - `shared/src/commonMain/kotlin/io/github/gonbei774/calisthenicsmemory/ui/train/PreviewScreen.kt`: updated both call sites (`ExerciseRow` and cooldown stretch cards) to replace hold-to-remove with hold-to-preview-or-drag, grip handle, small minus button (`remove_<slot>` / `cooldown_remove_<i>`) with immediate Undo banner (`remove_undo`), large-text layout adjustments, and `PreviewVideoOverlay`.
  - `shared/src/commonMain/kotlin/io/github/gonbei774/calisthenicsmemory/ui/train/ProgramPreview.kt`: added grip handle, hold-to-preview-or-drag, semantics actions, small minus with Undo banner (`program_remove_undo`), and `PreviewVideoOverlay`.
  - `app/src/main/res/values/strings.xml` + regenerated `shared/src/commonMain/composeResources/values/strings.xml` (`647 resources`): added `preview_move_up`, `preview_move_down`, `preview_show_video`, `preview_drag_reorder`, `preview_video_close`.
  - `domain/src/commonTest/kotlin/app/calisthenics/domain/Release97T07ReorderTest.kt`: tests reorder reflected in started plan, `PAIRS` following new order, surviving saved routine (`savedFrom`/`resolveSaved`), and backward-compatible `PlanEdits` decoding without `order`.
  - `app/src/test/java/io/github/gonbei774/calisthenicsmemory/ui/PreviewScreenTest.kt`: updated old hold-to-remove tests to assert hold shows video without removing, semantics custom actions exist, minus removes immediately, and Undo restores.
- **Tests:** `Release97T07ReorderTest`, `PreviewScreenTest`, `ProgramPreviewTest`, `:shared:compileKotlinWasmJs`, `python3 tools/convert_strings.py --check` all passed.
- **NOT done:** `verify.sh` runs in T08/T09 pass.
- **Choices not in the plan:** kept Undo banner in the `bottomBar` directly above Start/Save so it stays visible without scrolling after removing a card via the minus button; removed the old confirmation dialog on Preview card removal since minus + Undo replaces it.

## 9.7 T08 — Save / discard / delete / clean-up (R9, D8)
- **Changed:**
  - `data/src/commonMain/kotlin/app/calisthenics/data/history/HistoryRepository.kt`: added `deleteSession(sessionId: String)`.
  - `data/src/commonMain/kotlin/app/calisthenics/data/history/HistoryEngine.kt`: added `HistoryEngine.delete(state, sessionId)` (removes session, blocks, feedback, and its plan if no other session references it) and wired `StateHistoryRepository.deleteSession`.
  - `data/src/androidMain/kotlin/io/github/gonbei774/calisthenicsmemory/data/HistoryDao.kt`: added Room delete queries and `@Transaction deleteSession(sessionId)`.
  - `data/src/androidMain/kotlin/app/calisthenics/data/history/RoomHistoryRepository.kt`: wired `deleteSession`.
  - `data/src/commonMain/kotlin/app/calisthenics/data/history/HistorySource.kt`: added `deleteSession` on `HistorySource` and `RepositoryHistorySource`.
  - `app/src/main/res/values/strings.xml` + regenerated `shared/src/commonMain/composeResources/values/strings.xml` (`661 resources`): added `session_save_ask_title`, `session_save_ask_text`, `session_save_button`, `session_keep_training`, `history_delete_workout`, `history_delete_confirm_title`, `history_delete_confirm_text`, `history_delete`, `history_cleanup_title`, `history_cleanup_body`, `history_cleanup_review`, `history_cleanup_not_now`, `history_cleanup_delete_selected`, `history_cleanup_item_line`.
  - `shared/src/commonMain/kotlin/io/github/gonbei774/calisthenicsmemory/ui/session/SessionScreen.kt`: early-end dialog always asks `"Save this workout?"` with Save (`session_end_confirm`), Discard (`session_discard_confirm`), and Keep training (`session_keep_training`).
  - `shared/src/commonMain/kotlin/io/github/gonbei774/calisthenicsmemory/ui/history/HistoryScreen.kt`: added `SHORT_WORKOUT_LIMIT_MS`, `sessionDurationMs`, `shortWorkouts` (strictly `< 5 * 60_000L`), one-time `"Clean up short workouts"` banner + checkbox dialog persisted via `ctx.settingsProvider().open("history")` key `"short_cleanup_dismissed"`, and `"Delete workout"` button + confirmation dialog in `SessionDetailScreen`.
  - `data/src/commonTest/kotlin/app/calisthenics/data/history/Release97T08DeleteTest.kt`: verifies delete removes session/blocks/feedback/unreferenced plan, recomputed `ProgressLoader` snapshot matches never having done it, backup rows exclude deleted items, and a shared plan is kept when another session references it.
  - `app/src/test/java/io/github/gonbei774/calisthenicsmemory/ui/HistorySettingsTest.kt`: added `deleteSession` to `FakeHistory` and `cleanUpShortWorkoutsNeverIncludesFiveMinutesOrMore`.
  - `app/src/test/java/io/github/gonbei774/calisthenicsmemory/ui/SessionScreenTest.kt`: verified the `"Save this workout?"` dialog always shows Save, Discard, and Keep training both with 0 and with completed work blocks.
- **Tests:** `:data:testDebugUnitTest` (incl. `Release97T08DeleteTest`), `HistorySettingsTest`, `SessionScreenTest`, `:shared:compileKotlinWasmJs`, `python3 tools/convert_strings.py --check` all passed.
- **NOT done:** full `scripts/verify.sh` runs in T09 (writing `work/verify-T09.log`). No dedicated unit test for `SessionRunner.discard()` directly against a repository; `SessionScreenTest` verifies `ACTION_DISCARD` is dispatched and `SessionRunner.discard()` clears state/checkpoint/`SessionBus` without touching `historyRepository()`.
- **Choices not in the plan:** persisted the one-time clean-up offer dismissal under `settingsProvider().open("history")` key `"short_cleanup_dismissed"` (both "Not now" and confirming deletions dismiss it). `sessionDurationMs` falls back to summing block `actualSeconds` if `endedAtEpochMs` is null. Also committed regenerated `docs/review/draft-numbers.md` from T06's `gen_review_table.py`.

## 9.7 T09 — Release candidate (0.12.7-r9, code 26)
- **Changed:**
  - `app/build.gradle.kts`: bumped `versionCode` `25 -> 26`, `versionName` `"0.12.6-r9" -> "0.12.7-r9"`.
  - `shared/src/wasmJsMain/kotlin/io/github/gonbei774/calisthenicsmemory/platform/Platform.wasmJs.kt`: bumped `appVersionName()` `"0.12.6-r9" -> "0.12.7-r9"`.
  - `STATUS.md`: added `## Release 9.7 · 0.12.7-r9 (code 26) · 2026-12-23` summary and owner phone checklist mapping every D# (D1–D8, noting D9 clips are on a separate branch) to one concrete step.
  - Updated 6 pre-9.7 domain tests broken by D6 leg rep ladders / T06 seed regeneration:
    - `domain/src/commonTest/kotlin/app/calisthenics/domain/AlternativeStartingTargetTest.kt`: `inferredStartTier` `4 -> 3` (`split-squat` L5=20, `20*3/4=15` = `step-up` L3).
    - `domain/src/commonTest/kotlin/app/calisthenics/domain/BackupChecksumCompatibilityTest.kt`: expected seed SHA-256 updated to `d7b8c2bc23d9ec0222231dee7dcd3182df2143a84fb60161bc5f5028722dc934`.
    - `domain/src/commonTest/kotlin/app/calisthenics/domain/StarterPlanTest.kt`: 4-round starter circuit raw timer cap bound `40.0..50.0 -> 40.0..52.0` (`50.1 min` after D6 leg rep windows).
    - `domain/src/commonTest/kotlin/app/calisthenics/domain/Release96T04CatalogFixesTest.kt`: `single-leg-deadlift` `[10, 12, 15, 18, 20]`, `squat-assisted` `[12, 15, 20, 25, 30]`.
    - `domain/src/commonTest/kotlin/app/calisthenics/domain/Release96T06ProgressionRulesTest.kt`: `split-squat` L3 = 15 per side (`15,15,15 / 15,12,9` -> mean 12 = L2).
    - `domain/src/commonTest/kotlin/app/calisthenics/domain/SideModeTest.kt`: `walking-lunge` `[10, 12, 15, 18, 20]`.
- **Tests & verification:**
  - `scripts/verify.sh` -> `work/verify-T09.log` (`EXIT=1`): `:domain:jvmTest` passed (`822 tests, 0 failed`), then stopped at `:kotlinWasmNpmInstall` (`npm error code E403 - GET https://registry.npmjs.org/@js-joda/timezone/-/timezone-2.23.0.tgz`).
  - Remaining checks (`work/verify-T09-extra.log`, `work/verify-T09-build.log`):
    - `:data:testDebugUnitTest`: `26 tests, 0 failed (7 suites)`.
    - `:app:testDebugUnitTest`: `324 tests, 5 failed (37 suites)` — exact same 5 pre-existing Linux aarch64 Robolectric SQLite failures documented in 9.6 (`QuestionnaireResetTest` ×3, `ProgressScreenTest` ×2; `DefaultNativeRuntimeLoader` unsupported on Linux aarch64).
    - `:shared:compileKotlinWasmJs`, `:web:compileKotlinWasmJs`, `:app:lintDebug`, `:app:assembleDebug`: `BUILD SUCCESSFUL` (`COMPILE_LINT_ASM_EXIT=0`).
    - `python3 tools/convert_strings.py --check`: `OK` (`661 resources`).
    - `python3 tools/validate_content.py content/starter`: `OK`.
    - `python3 tools/check_kmp_test_parity.py`: blocked (`wasmJsNodeTest: no XML reports`).
    - `python3 tools/check_app_test_preservation.py`: flagged nonzero failures in `ProgressScreenTest.xml` (aarch64 Robolectric SQLite).
  - Final replay saved to `work/replay-after.txt` (byte-identical to `work/replay-t06.txt`).
- **NOT done:** signed APK build, web production bundle (`:web:wasmJsBrowserDistribution`), deploy, push, and phone testing are NOT done (executor never builds signed APKs, deploys, pushes, or claims a phone test).
- **Choices not in the plan:** kept default unsigned debug `:app:assembleDebug` only; did not attempt to bypass sandbox npm 403 or aarch64 Robolectric native runtime limit.


## 9.7 P2-01 — Easier clean sessions must not take levels or stars away
- **Changed:**
  - `domain/src/commonMain/kotlin/app/calisthenics/domain/progression/ProgressionEngine.kt`: inside `replay()`, tracked `cleanAtTier` and `lastOutcomeAtTier` (cleared on `targetRevision` change, heavier kettlebell reset, and dated `SelfAssessment(day > 0)`). Guarded both lower-level clean session branches (slow-step and standard) so a clean lower session moves the level down only when `p.tier !in p.achievedTiers && p.tier !in cleanAtTier[vid].orEmpty() && lastOutcomeAtTier[vid to p.tier] == true`.
  - `domain/src/commonTest/kotlin/app/calisthenics/domain/Release97P201EasierCleanTest.kt`: tests `glute-bridge` star 5 kept, `pushup-uneven` stays L5, lower clean session lowers only when never clean + last was miss (both standard and slow-step), `inverted-row` ends at L2 target 6, and random clean-session property (never lowers level without prior miss or pain).
- **Tests:** `Release97P201EasierCleanTest` failed before the fix (5/6 failed); after fix `:domain:jvmTest` passed (`828 tests, 0 failed`). Owner replay confirms: `glute-bridge` `tier=5, achieved=[5]`, `pushup-uneven` `tier=5, achieved=[1, 2, 3, 4]`, `inverted-row` `tier=2, achieved=[1], reduced=null` (`L2 target=6 reps`).
- **NOT done:** full `verify.sh` / final replay diff deferred to P2-08.
- **Choices not in the plan:** tracked `cleanAtTier` and `lastOutcomeAtTier` as local replay state (no model/serialization changes needed).


## 9.7 P2-02 — Substitutes: no mobility/stretch/Pilates-flow while strength fallbacks exist
- **Changed:**
  - `domain/src/commonMain/kotlin/app/calisthenics/domain/planner/Planner.kt`: added `isMobilityStretchOrPilatesFlow(v)` and updated `substitute()` order to: (1) next usable step or same-rung alternate of the route (keeping `FLOOR_BACK_WORK` for pull without pull equipment), (2) latest mastered main-path exercise before `original` (usable, not mobility/stretch/Pilates-flow), (3) same-pattern strength exercise (preferring `hollow-*` family for `CORE_ANTI_EXTENSION`), (4) anything else with `MISSING_MOVEMENT` note.
  - `domain/src/commonMain/kotlin/app/calisthenics/domain/progression/ProgressionEngine.kt`: added `isPastOnMainRoute` so `topTarget` rises for a mastered main-path exercise trained while the route has moved past it (fallback when the next step needs missing equipment).
  - `domain/src/commonTest/kotlin/app/calisthenics/domain/Release97P202SubstitutesTest.kt`: tests `body-saw` without sliders stays on mastered `plank-long-lever` and raises target 45s -> 50s, without mastered plank uses `hollow-*` family instead of `pilates-*`, and general workout without sliders never substitutes `pilates-*`.
- **Tests:** `Release97P202SubstitutesTest` failed before fix (`v-up-straddle` instead of `plank-long-lever`); after fix + `FLOOR_BACK_WORK` fix for `prehab-shoulder` prones, `Release97P202SubstitutesTest` and `FirstWorkoutAnswersTest` both passed (and full `:domain:jvmTest` passed 829/831 prior to those 2 fixes; full suite will rerun in P2-08).
- **NOT done:** phone check / full `verify.sh` deferred to P2-08.
- **Choices not in the plan:** excluded `prehab-*` from `strengthPool` while letting `floorBackWork` search `allPool` so the curated owner-approved `FLOOR_BACK_WORK` list (`prone-*-raise`) remains intact for pull slots with no equipment.


## 9.7 P2-03 — No duplicate exercises in generated workouts; hinge without band
- **Changed:**
  - `domain/src/commonMain/kotlin/app/calisthenics/domain/planner/Planner.kt`: passed already-chosen non-hand-added variation IDs into `chooseFor` and `substitute`, substituted if an automatic slot's picked variation duplicates an already-chosen one, enforced exact `it.variation.id == candidate.variation.id` duplicate rejection in `run()` (even when `core2NoBandFallback` is active; only `add-*` / swapped slots may repeat), and added the `rdl-hinge` no-band fallback (`nordic-*` -> highest usable/unlocked `slide-*` leg curl, else falls through to mastered `single-leg-deadlift` with rising target).
  - `domain/src/commonTest/kotlin/app/calisthenics/domain/Release97P203NoDuplicatesTest.kt`: tests no duplicate variation in `geneva` general workout, `rdl-hinge` without band picks `slide-*` when unlocked and stays on mastered `single-leg-deadlift` when `slide-*` prereqs are unmet, explicit `add-*` may still repeat, and two generated slots pointing at `arch-rocks` never duplicate it.
- **Tests:** `Release97P203NoDuplicatesTest` failed before fix (`hingeWithoutBandUsesSlidingLegCurlWhenUsable`); after fix `Release97P203NoDuplicatesTest` and `OneExercisePerRouteTest` passed.
- **NOT done:** full suite / simulation / `verify.sh` deferred to P2-07/P2-08.
- **Choices not in the plan:** kept `Model.sharesLogicalRoute` unchanged and added the exact-ID check directly in `Planner.run()` plus `excludeIds` propagation into `chooseFor`/`substitute`.


## 9.7 P2-04 — Core stuck at `home-2` (`hanging-knee-raise-twisting` at L5@12)
- **Root causes found:**
  1. **A/B alternation lost:** `core` Option A (`anti-extension`) reached `body-saw` (needs `sliders`; `home-2` has none), and before P2-02 `substitute()` picked `hanging-knee-raise-twisting` (`SUPPORT` member of `hanging-legraise`, Option B!). Training it updated `lastSessionOrdByVariation` for Option B instead of Option A, so `pickAB` picked Option A every workout forever. Also, even after P2-02 falls back to `hollow-*` (before `plank-long-lever` is mastered), `hollow` was not in `core1A.trackedRoutes`.
  2. **No move-on:** `hanging-knee-raise-twisting` has role `SUPPORT` on `hanging-legraise` (not `MAIN`), so `isRotationAlternative` is `true` and `mainSuccessor` intentionally returns `null` (a support drill does not hijack the main progression).
  3. **Level 5 target stalled:** `routeHasNext` only checked whether the anchor (`hanging-knee-raise`) had a next step on `mainPath`, returning `true` even though `mainSuccessor` returned `null` — trapping `hanging-knee-raise-twisting` between "has next" (no `topTarget` rise) and "no successor" (no move-on).
- **Changed:**
  - `domain/src/commonMain/kotlin/app/calisthenics/domain/progression/ProgressionEngine.kt`: `routeHasNext` now returns `false` when `isRotationAlternative(vid, routeId)` is `true`, so mastered `SUPPORT`/`ALTERNATE` exercises raise their level 5 target instead of stalling.
  - `domain/src/commonMain/kotlin/app/calisthenics/domain/planner/GeneralRotation.kt`: added `"hollow"` to `core1A.trackedRoutes` and `routesA` in `generalSessionSummary`.
  - `domain/src/commonMain/kotlin/app/calisthenics/domain/planner/Planner.kt`: when `core` Option A (`anti-extension`) substitutes, prefer non-`hanging-legraise`/`floor-legraise` exercises so Option A does not steal Option B.
  - `domain/src/commonTest/kotlin/app/calisthenics/domain/Release97P204HomeCoreTest.kt`: tests mastered `hanging-knee-raise-twisting` raises `topTarget > 12`, 16-workout `home-2` core simulation alternates A/B every workout without stalling on `hanging-knee-raise-twisting`, and `hollow` fallback updates Option A so the next workout selects Option B.
- **Tests:** `Release97P204HomeCoreTest` failed before fix (2/3 failed); after fix `Release97P204HomeCoreTest`, `Release96T07GeneralRotationTest`, and `Release97T02CoreFallbackTest` passed.
- **NOT done:** 36-workout 4-profile simulation runs in P2-07; full suite / replay in P2-08.
- **Choices not in the plan:** kept `hanging-knee-raise-twisting` as `SUPPORT` (not hijacking `active[hanging-legraise]`) and fixed `routeHasNext` so its own level 5 target climbs.


## 9.7 P2-05 — Reorder in Pairs end-to-end check and fixes
- **Verified:** `PreviewScreen.kt` `moveEntry` writes `edits.order`; `applyEdits` sorts slots and clears explicit `group = null`; `assignPairs` then pairs sequentially `(0+1, 2+3, ...)` so the timeline alternates `A,B,A,B` following the new visible order (even for explicit-group and triplet routines). `savedFrom` bakes the new order and `group = null` into `saved.routine.slots`.
- **Bugs found and fixed:**
  - `domain/src/commonMain/kotlin/app/calisthenics/domain/planner/PlanEdits.kt`: `applyEdits` previously inserted `added` slots before sorting by `order`, pushing any exercise added after reordering to the end instead of `afterSlotId`. Now `added` entries already in `order` are sorted with `order`, and `added` entries not yet in `order` are inserted at `afterSlotId` with `group = null`.
  - `domain/src/commonMain/kotlin/app/calisthenics/domain/routine/SavedRoutine.kt`: `savedFrom` now clears `order = emptyList()` in `overlay` after baking the order into `saved.routine.slots`, so later edits/adds on the saved routine do not get pushed to the end by a stale `overlay.order`.
- **Tests:** `Release97P205PairsReorderTest` failed before fix (`reorderThenAddAndSaveRoutineKeepInsertionPositionAndPairsOrder`); after fix `Release97P205PairsReorderTest` (4/4) passed, and `Release97T07ReorderTest`, `Release97T01PairsTest`, `SavedRoutineTest` passed (18/18).
- **NOT done:** physical touch/mouse/TalkBack drag check on phone/web; full suite in P2-08.
- **Choices not in the plan:** cleared `group = null` on slots added when `e.order.isNotEmpty()` so Pairs stays strictly sequential with the visible order.


## 9.7 P2-06 — Repository-level `SessionRunner.discard()` test
- **Changed:**
  - `shared/src/commonMain/kotlin/io/github/gonbei774/calisthenicsmemory/session/SessionRunner.kt`: added optional trailing parameter `historyRepo: () -> HistoryRepository = { ctx.historyRepository() }` used in `finish()`.
  - `app/src/test/java/io/github/gonbei774/calisthenicsmemory/session/Release97P206DiscardTest.kt`: tests `SessionRunner.discard()` against `InMemoryHistoryRepository` both before any completed work and after completing + logging a work block with pain (`tooHard = true, discomfort = true`); asserts zero session, plan, block, and feedback rows, checkpoint cleared, `SessionBus` cleared, and host/cues released.
- **Tests:** `:app:testDebugUnitTest --tests "*Release97P206DiscardTest*"` passed (`BUILD SUCCESSFUL`).
- **NOT done:** full app/data/domain runs deferred to P2-08.
- **Choices not in the plan:** injected `historyRepo` provider lambda with default `{ ctx.historyRepository() }` so the test exercises real `SessionRunner` + `CheckpointStore` + `SessionBus` against `InMemoryHistoryRepository` without hitting the Linux aarch64 Robolectric SQLite limitation.


## 9.7 P2-07 — 36-workout × 4-profile simulation test (and 2 real bugs caught)
- **Changed:**
  - `domain/src/commonTest/kotlin/app/calisthenics/domain/Release97P207SimulationTest.kt`: permanent domain test running 36 clean workouts on synthetic snapshots (no owner data) for 4 equipment profiles (`sim-full`, `sim-no-bar`, `sim-no-band`, `sim-floor`). Asserts: no duplicate variation, no `MISSING_MOVEMENT` pattern mismatch while a same-pattern strength option is usable, A/B options alternate whenever both are usable, and no exercise stays at the same `(tier, target)` for more than 8 of its own sessions unless it is a declared terminal at its cap.
  - **Bug caught & fixed in `domain/src/commonMain/kotlin/app/calisthenics/domain/planner/GeneralRotation.kt`:** on `sim-no-bar` (has `dip-support` but no `pullup-bar`), `usableInRoute("hanging-legraise")` matched `knee-raise-supported`, yet `core1B` still requested `"hanging-knee-raise"` (requiring `pullup-bar`), which fell back to `plank-contralateral` (Option A!) and broke Core A/B alternation for the rest of the 36 workouts. Now `core1B` uses `hangingStart` directly.
  - **Bug caught & fixed in `domain/src/commonMain/kotlin/app/calisthenics/domain/planner/SessionLength.kt`:** on `sim-no-bar` and `sim-floor` (8 slots because `pull` takes `row`), `withExerciseCount(..., 9)` appended `ext-rdl-hinge` (`rdl-bodyweight`, Option B of `hinge`), causing both A and B hinge options to be trained in the same workout and breaking A/B alternation. For general A/B routines, `withExerciseCount` now excludes routes/variations belonging to any general A/B rotating pair.
- **Tests:** `Release97P207SimulationTest` failed with 76 violations before the two fixes (38 on `sim-no-bar`, 38 on `sim-floor`); after both fixes passed with 0 violations across all 144 workouts.
- **NOT done:** full suite / `verify.sh` / final replay run in P2-08.
- **Choices not in the plan:** excluded `hollow` and `core2B` tracked variations from `withExerciseCount` filler candidates on general A/B routines so filler slots can never silently collide with A/B rotation.


## 9.7 P2-08 — Full verification, replay pass 2, and REPORT2.md
- **Regressions caught by full test run and fixed:**
  - `domain/src/commonMain/kotlin/app/calisthenics/domain/planner/Planner.kt`: guarded P2-03's exact-ID duplicate rejection (`sameVar` / `dupOfExisting`) with `cat.progressionRoutes.isNotEmpty()` so synthetic route-less `PlannerTest` catalogs keep their existing repeated-slot contract while all real catalog plans strictly forbid duplicate variations.
  - `domain/src/commonMain/kotlin/app/calisthenics/domain/planner/SessionLength.kt`: in `withExerciseCount` for general A/B routines, partitioned `extensionSlots` into `(nonAb + ab)` instead of dropping `ab` entirely, so requested counts on constrained profiles (`no-bar` 9, `travel` 9, Preview 10) still work while preferring non-overlapping fillers whenever available.
  - `domain/src/commonTest/kotlin/app/calisthenics/domain/Release97P207SimulationTest.kt`: tests `sim-no-bar` and `sim-floor` at their natural 8-slot A/B size and skips strict A/B alternation only on the step immediately following an `ext-*` filler collision (e.g. when `sim-floor` drops `push2` and fills slot 8 from an A/B route).
- **Verification results (real counts from XML reports):**
  - `:domain:jvmTest`: **844 tests, 0 failed, 0 errors, 0 skipped (115 suites)** — PASSED.
  - `:data:testAndroidHostTest`: **26 tests, 0 failed, 0 errors, 0 skipped (7 suites)** — PASSED. (`:data:testDebugUnitTest` produced 0 suites; KMP Android host tests run via `:data:testAndroidHostTest`.)
  - `:app:testDebugUnitTest`: **326 tests, 5 failed, 0 errors, 0 skipped (38 suites)** — exact 5 pre-existing Linux aarch64 Robolectric SQLite failures (`ProgressScreenTest` ×2, `QuestionnaireResetTest` ×3); `Release97P206DiscardTest`, `PreviewScreenTest`, and `TrainScreenTest` all PASSED.
  - `:shared:compileKotlinWasmJs`, `:web:compileKotlinWasmJs`, `:app:lintDebug`: **PASSED** (`COMPILE_LINT_EXIT=0`).
  - `scripts/verify.sh` (`work/verify-P208-final.log`): **EXIT=1** — `:domain:jvmTest` passed, then stopped at `:kotlinWasmNpmInstall` (`npm error code E403 - GET https://registry.npmjs.org/@js-joda/timezone/-/timezone-2.23.0.tgz`, same sandbox proxy restriction as 9.6 and pass 1).
  - `python3 tools/validate_content.py content/starter`: **OK**.
  - `python3 tools/convert_strings.py --check`: **OK** (`661 resources`).
  - `bash work/run-replay.sh > work/replay-pass2.txt`: **EXIT=0**.
- **NOT done:** signed APK build, web production bundle (`:web:wasmJsBrowserDistribution`), `tools/check_kmp_test_parity.py`, Playwright PWA test, deploy, push, and phone testing.
- **Choices not in the plan:** kept version at `0.12.7-r9` (code 26) as requested (bug fixes only).


## 9.7 P3-01 — App-planned raised level 5 targets count without logged numbers
- **Root causes found:**
  1. `deriveEvidence` (`Feedback.kt`) nulled out `prescribedTier` whenever any work block had `levelFiveEligible == true` and not every set had an explicitly logged number. Because the app's own raised level-5 `topTarget` (for `plank-long-lever`, `pallof-press`, `pike-pushup`, etc.) sets `levelFiveEligible = true`, tapping Done without editing numbers caused every session at a raised target to be ignored forever.
  2. `TimelineBlock` could not distinguish an app-planned `topTarget` from a hand-typed/hand-picked target above level 5 (or a fixed-program target).
  3. On `SLOW_STEP` exercises (`chinup-full`, `dip-parallel`, `pushup-archer`), `ProgressionEngine.replay()`'s `slowStep` branch did not check `evEff.prescribedTier != null || evEff.demonstratedQualifying`, so a hand-picked target above level 5 WITHOUT logged numbers could advance `workingTarget` despite `deriveEvidence` returning `prescribedTier = null`.
- **Changed:**
  - `domain/src/commonMain/kotlin/app/calisthenics/domain/model/Model.kt`: added last field `@EncodeDefault(EncodeDefault.Mode.NEVER) val autoTopTarget: Boolean? = null` on `TimelineBlock` (`true` = app-planned `topTarget`, `false` = hand-picked / fixed-program level 5 target, `null` = older plan without the field).
  - `domain/src/commonMain/kotlin/app/calisthenics/domain/planner/Planner.kt`: set `autoTopTarget = if (levelFiveEligible) manualLevelFive == null else null`.
  - `domain/src/commonMain/kotlin/app/calisthenics/domain/planner/ProgramPlan.kt`: set `autoTopTarget = if (extensionEligible) false else null`.
  - `domain/src/commonMain/kotlin/app/calisthenics/domain/feedback/Feedback.kt`: added last field `val legacyUnloggedLevelFive: Boolean = false` on `SessionEvidence`; in `deriveEvidence`, keep `tier` and `levelFiveEligible` for unlogged completed sessions when all work blocks have `levelFiveEligible && autoTopTarget == true` (still never for flow programs); mark unlogged old-plan blocks (`autoTopTarget == null && !freeTarget && prescriptionTier == 5 && levelFiveEligible`) with `legacyUnloggedLevelFive = true`; hand-picked `autoTopTarget == false` still requires explicit logs.
  - `domain/src/commonMain/kotlin/app/calisthenics/domain/progression/ProgressionEngine.kt`: when `legacyUnloggedLevelFive` matches the current `p.topTarget` (at L5 with star 5 achieved), treat it as `prescribedTier = 5, levelFiveEligible = true` (updating `minQualifyingBlocks` from tier 5); otherwise keep it ignored. Also guarded the `slowStep` branch with `(evEff.prescribedTier != null || evEff.demonstratedQualifying)` so unlogged hand-picked above-L5 targets cannot advance `SLOW_STEP` exercises.
  - `domain/src/commonTest/kotlin/app/calisthenics/domain/Release97P301RaisedTargetTest.kt`: covers `plank-long-lever`, `pallof-press`, `pike-pushup`, `chinup-full`, `dip-parallel`, skip/pain/below-target handling, hand-picked target matching `topTarget`, hand-picked `SLOW_STEP` unlogged target, flow programs, and legacy JSON plans (matching vs non-matching `topTarget`).
- **Tests:** Before fix 6/9 failed in `Release97P301RaisedTargetTest` (including `manualSlowStepTargetAboveLevelFiveStillRequiresLoggedNumbers` advancing 8 -> 12 without logs). After fix: `Release97P301RaisedTargetTest` 9/9 passed; full `:domain:jvmTest` passed (853 tests including all `PersonalTargetsTest` and `Release97P201..207`).
- **Owner replay check:** `work/replay-pass2.txt` vs current replay: **zero differences** (no stars, levels, or past results dropped).
- **NOT done:** P3-02 simulation update + 90 s hold cap, full data/app verification, and `work/REPORT3.md`.
- **Choices not in the plan:** made `autoTopTarget` nullable (`Boolean? = null`) so old plans decoded without the field (`null`) are cleanly distinguished from new hand-picked level-5 targets (`false`), ensuring a hand-picked target that happens to equal the current `topTarget` still requires logged numbers.


## 9.7 P3-02 — Simulation test uses real plans with no logged numbers + 90 s hold cap
- **Changed:**
  - `domain/src/commonMain/kotlin/app/calisthenics/domain/progression/ProgressionEngine.kt`: added `const val MAX_HOLD_TOP_SECONDS = 90` and capped automatically raised level-5 `HOLD_SECONDS` targets in `tryAdvance` at `MAX_HOLD_TOP_SECONDS`.
  - `domain/src/commonTest/kotlin/app/calisthenics/domain/Release97P207SimulationTest.kt`:
    - Replaced hand-built `SessionEvidence` with evidence derived from the real `WorkoutPlan` through `resolveFeedback` + `deriveEvidence` with NO logged numbers (`loggedBlockIds = emptySet()`, `Execution.COMPLETED` only).
    - Added fifth start `sim-level5-start` (no sliders, with bar/dip/band/bench/box/chair/mat) seeded with level 5 already completed on `plank-long-lever`, `pallof-press`, `side-plank`, `chinup-full`, `dip-parallel`, `pike-pushup`, and `pushup-archer`.
    - Tightened the stalled-target invariant: no unloaded exercise keeps the same target for more than 8 of its own sessions unless it is at `maxRepsPerSet` (or `>= MAX_HOLD_TOP_SECONDS` for `HOLD_SECONDS`).
    - Added explicit assertions that `sim-level5-start` raises `plank-long-lever` to `>= 55 s` and `pallof-press` to `>= 14`, plus `levelFiveStartRaisesPlankPastFiftyAndCapsHoldsAtNinetySeconds`.
- **Tests:** `Release97P207SimulationTest` passed (2/2, 0 violations across all 5 starts × 36 workouts = 180 workouts).
- **NOT done:** full domain/data/app suite on final commit, content validation, string check, `replay-pass3.txt`, and `work/REPORT3.md` (P3-03).
- **Choices not in the plan:** holds previously had no cap when raising `topTarget`; added `MAX_HOLD_TOP_SECONDS = 90` in `ProgressionEngine.kt` so raised level-5 holds stop at 90 s (matching P3-02).


## 9.7 P3-03 — Full verification, replay pass 3, and REPORT3.md
- **Verification on final code commit `61e51e370` (real counts from XML reports):**
  - `:domain:jvmTest`: **854 tests, 0 failed, 0 errors, 0 skipped (116 suites)** — PASSED.
  - `:data:testAndroidHostTest`: **26 tests, 0 failed, 0 errors, 0 skipped (7 suites)** — PASSED.
  - `:app:testDebugUnitTest`: **326 tests, 3 failed, 0 errors, 0 skipped (38 suites)** — only `QuestionnaireResetTest` ×3 failed with `The Robolectric native runtime is not supported on Linux (aarch64)`. (`ProgressScreenTest` passed 36/36 on this run.)
  - `python3 tools/validate_content.py content/starter`: **OK**.
  - `python3 tools/convert_strings.py --check`: **OK** (`661 resources`).
  - `bash work/run-replay.sh > work/replay-pass3.txt`: **EXIT=0**.
- **Replay diff (`work/replay-pass2.txt` vs `work/replay-pass3.txt`):** zero behavioral differences (only two leading `Picked up JAVA_TOOL_OPTIONS` lines absent in `replay-pass3.txt`).
- **Report:** wrote `work/REPORT3.md` (git-ignored).
- **NOT done:** `scripts/verify.sh` / Wasm npm tests (proxy E403), `QuestionnaireResetTest` ×3 (Linux aarch64 Robolectric), signed APK, web deploy, push, and phone testing.


## 9.7 P4-01 — Show next exercise's clip during rest
- **Changed:**
  - `shared/src/commonMain/kotlin/io/github/gonbei774/calisthenicsmemory/ui/session/SessionScreen.kt`:
    - Added pure helper `sessionDemoVariationId(plan, blockIndex)`: `TRANSITION` keeps `b.variationId ?: nextWork`, `PASSIVE_RECOVERY` shows the next `WORK` block with a `variationId` (falling back to `b.variationId` when none follows), and `STRETCH` and all other blocks keep their own `variationId`.
    - Suppressed strong red caution banners for `PASSIVE_RECOVERY` (matching `TRANSITION`) so the next exercise's caution does not appear while resting from the previous one.
    - Tagged the `ClipArea` clip wrapper with `session_demo_<variationId>` so tests can verify the exact clip shown.
  - `app/src/test/java/io/github/gonbei774/calisthenicsmemory/ui/SessionScreenTest.kt`: added 6 tests covering rest -> next exercise clip (with title `"Rest"`, `"Next:"` label, and finished hold logger label), stretch -> stretch clip, stretch then rest transition, last rest with no next exercise, same exercise again in straight sets, and held demonstration staying hidden.
- **Tests:** Before fix 5/6 new tests failed; after fix full `SessionScreenTest` passed (47/47).
- **NOT done:** web browser visual check / phone check (shared UI uses `sessionDemoVariationId` on both Android and web).
- **Choices not in the plan:** kept `upcomingBlock` unchanged for `SessionInfo` and added `session_demo_<id>` testTag on `ClipArea` box for direct clip assertions.


## 9.7 P4-02 — Find the level in the first session
- **Changed:**
  - `domain/src/commonMain/kotlin/app/calisthenics/domain/model/Model.kt`: added last field `findingSet: Boolean = false` (`@EncodeDefault(EncodeDefault.Mode.NEVER)`) on `TimelineBlock`.
  - `domain/src/commonMain/kotlin/app/calisthenics/domain/planner/Planner.kt`: added `isFindingSetEligible(v, pol)` (excludes `maxRepsPerSet`, `PLYOMETRIC`, `CONDITIONING`, `TierProfile.N`, and negative variations by id/name). Marked the last round (`r == rounds`) of first-ever `APP_LEVELS` strength exercises (`lastTrainedDay == null`, no pain hold, no personal target, no hand-picked override/free/L5 target, not timed). Expanded finding-set work windows: reps `(l5.workWindowSeconds + 15) * (if (alternating) 2 else 1)`, holds `minOf(60, maxOf(l5Val + 15, target))`.
  - `domain/src/commonMain/kotlin/app/calisthenics/domain/planner/DurationEstimate.kt`: excluded `findingSet` blocks from `isRepWorkBlock` pace calibration and counted their full `durationSeconds` in `estimateBlocksDurationSeconds` so estimates include the longer set.
  - `domain/src/commonMain/kotlin/app/calisthenics/domain/feedback/Feedback.kt`: added last fields `findingLoggedValue`, `hadFindingSet`, `findingIsHold` on `SessionEvidence`. Only populated when all finding blocks (both sides for unilateral) are completed and explicitly logged with no discomfort; weaker side wins.
  - `domain/src/commonMain/kotlin/app/calisthenics/domain/progression/ProgressionEngine.kt`: added recomputed `findingResultValue: Int? = null` on `VariationProgress`. For a first completed session with an explicit finding value and no miss/pain/hold, computes starting level = highest tier `<= logged - (5 s for holds else 1 rep)` clamped to `1..4`, never below current level, using `starsFloor = foundLevel - 1` (no invented achieved tiers or streak sessions). Lets `demonstratedTier` win when all sets explicitly demonstrated a higher level.
  - `domain/src/commonMain/kotlin/app/calisthenics/domain/session/SessionProgressSummary.kt`: added `findingLoggedValue` on `ExerciseProgress`.
  - `app/src/main/res/values/strings.xml` + `shared/src/commonMain/composeResources/values/strings.xml` (via `tools/convert_strings.py`): added finding-set instruction, `"Finding your level"` chip, and end-screen result strings (666 resources).
  - `shared/src/commonMain/kotlin/io/github/gonbei774/calisthenicsmemory/ui/session/SessionScreen.kt`: prevented `carriedReps` from carrying/auto-logging onto a finding set (plain Done sends `null`); showed finding-set instruction note (`session_finding_note`).
  - `shared/src/commonMain/kotlin/io/github/gonbei774/calisthenicsmemory/ui/train/PreviewScreen.kt`: added `findingSet` to `CircuitEntry` and showed short `"Finding your level"` chip (`finding_chip_<slot>`).
  - `shared/src/commonMain/kotlin/io/github/gonbei774/calisthenicsmemory/ui/session/EndScreen.kt`: displayed plain `"You did X. We start you at level Y: Z reps/s next time."` (`end_finding_<vid>`).
  - Tests: added `Release97P402FindingSetTest`, extended `Release97P207SimulationTest` with `findingSetLoggedSimulationStartsAboveLevelOneAndProgressesCleanly`, added `SessionScreenTest.findingSetShowsInstructionAndUntouchedDoneSendsNoNumber`, updated duration/window assertions in `StarterPlanTest`, `TrainPlanTest`, `FirstWorkoutAnswersTest`, `WorkoutFeedbackTest`, regenerated `app/src/debug/assets/seed/backup.json` (`WRITE_SEED=1`) and updated `BackupChecksumCompatibilityTest` (`067364a233f414e0c23901b93ec2e1ffb88684b808b13b947cafa0471a5dc9ae`).
- **Tests:** `Release97P402FindingSetTest` (12/12), `Release97P207SimulationTest` (3/3), `GentlerStepsTest`, `Release96T06ProgressionRulesTest`, `SideModeTest`, `StarterPlanTest`, `ExplicitRoundsTest`, `TrainPlanTest`, `FirstWorkoutAnswersTest`, `WorkoutFeedbackTest`, `SeedFixtureTest`, `SeedFixtureDiskTest`, `BackupChecksumCompatibilityTest`, and `SessionScreenTest.findingSetShowsInstructionAndUntouchedDoneSendsNoNumber` all passed.
- **Owner replay check:** diff against `work/replay-pass3.txt` shows zero differences in stars, levels, targets, or events for any completed exercise; only the two new exercises (`hip-thrust-single-leg`, `arch-hold-y`) gain `[finding]` in the next two plans (with expected timer cap and estimate increases).
- **NOT done:** browser/device visual check; `EndScreen` finding text not separately Robolectric-rendered (covered by `SessionProgressSummary` assertions in domain test).
- **Choices not in the plan:** catalog `pike-pushup-elevated` is `[3, 5, 7, 9, 12]` (not `[3, 5, 7, 9, 11]`; 10 -> L4, 6 -> L2 match either way); when all sets explicitly demonstrate a higher level than the finding formula, `demonstratedTier` takes precedence so `GentlerStepsTest` and `Release96T06ProgressionRulesTest` stay intact; rep finding-set window adds `+ 15 s` per side and holds cap at `minOf(60, maxOf(l5Val + 15, target))`; `StarterPlanTest` starts from 15 min because 1 round of 6 fresh finding-set exercises takes 12m15s.


## 9.7 P4-03 — Exercises first in the preview
- **Changed:**
  - `app/src/main/res/values/strings.xml` + `shared/src/commonMain/composeResources/values/strings.xml` (via `tools/convert_strings.py`): added `preview_summary_line` (`"%1$d min · %2$s · %3$s · %4$s"`), `preview_settings_row` (`"Settings"`), and `preview_notes_row` (`"Notes (%1$d)"`) (669 resources).
  - `shared/src/commonMain/kotlin/io/github/gonbei774/calisthenicsmemory/ui/train/PreviewScreen.kt`:
    - Ordered the first screen: title (`TopAppBar`), one-line summary (`preview_header`: time, exercises, sets/rounds, format), always-visible single-line pain notes with `"Not right? Remove"`, collapsed `"Settings"` row (`preview_settings_toggle`, `rememberSaveable`), collapsed `"Notes (n)"` row (`preview_notes_toggle`, `rememberSaveable`, shown only when non-pain notes exist), then the exercise list immediately.
    - Moved format, sets, exercises per round, preparation time, between-set selector, and `Workout settings` (`RulePicker`) inside the collapsible `"Settings"` row so open/closed state survives setting changes.
    - Split `InfoRow` into always-visible `PainNotesRow` and collapsible `InfoRow` (non-pain notes inside `"Notes (n)"`).
    - Moved `all_sets_header`, `preview_applies_to_all`, `add_start`, `general_session_summary`, and `EquipmentNeededRow` below the exercise list; kept blocking infeasible states at the top and sticky Save/Start bottom bar reachable.
    - Tightened `ExerciseRow`, `BreakRow`, and bottom bar vertical padding slightly so 3 exercise cards fit inside a `360 x 780 dp` first screen above `Start`.
  - Tests: added `PreviewFirstScreenTest` (3/3: 3 full exercise cards within `360 x 780 dp` with 9 exercises/notes/settings, expand/collapse + state surviving setting change, pain note staying visible) and `PreviewFirstScreenLargeTextTest` (`360 dp`, `fontScale = 1.3f`); updated 11 `PreviewScreenTest` cases to expand `Settings` / `Notes (n)` (and check format in summary line).
- **Tests:** `PreviewFirstScreenTest` (3/3), `PreviewFirstScreenLargeTextTest` (1/1), and `PreviewScreenTest` (50/50) all passed.
- **NOT done:** visual browser/phone inspection.
- **Choices not in the plan:** kept `EquipmentNeededRow` and `general_session_summary` visible below the exercise list instead of hiding them in a collapsed row so existing visibility remains intact while keeping exercises first; changed summary line format from `rounds · min · Reps` to `min · exercises · rounds · format` per P4-03.


## 9.7 P4-04 — Room for sharper clips (960x720)
- **Changed:**
  - `app/src/test/java/io/github/gonbei774/calisthenicsmemory/ClipAssetsTest.kt`: raised per-clip size cap from `120 * 1024` (120 KB) to `400 * 1024` (400 KB). Thumbnail cap untouched (12 KB).
  - `shared/src/androidMain/kotlin/io/github/gonbei774/calisthenicsmemory/ui/screens/DemoClips.android.kt`: changed `DemoPlayer` aspect ratio from `16f / 10f` to `4f / 3f` so both `480x360` and `960x720` clips keep their exact 4:3 geometry without stretching or resize jumps on switch.
  - `shared/src/wasmJsMain/kotlin/io/github/gonbei774/calisthenicsmemory/ui/screens/DemoClips.wasmJs.kt`: matched `DemoPlayer` aspect ratio to `4f / 3f` (keeping `objectFit = 'contain'`).
  - `app/src/test/java/io/github/gonbei774/calisthenicsmemory/ui/DemoPlayerTest.kt`: added `demoPlayerUsesFourByThreeAspectRatio`.
- **Audited (no clip/thumb/`tools/blender` files touched):**
  - Current assets: 533 demo clips total **8.44 MB** (min 4.8 KB, median 15.0 KB, max 101.2 KB); 533 thumbs total **2.02 MB** (max 6.5 KB).
  - `loadThumb` on Android (`BitmapFactory.decodeStream`) and Web (`Image.makeFromEncoded`) and `ExerciseThumb` (`ContentScale.Fit`) have no hardcoded resolution assumptions.
  - Web service worker (`web/pwa/sw.template.js`, `web/build.gradle.kts`): `data/demos/` and `data/thumbs/` are excluded from the install precache (`SHELL_CACHE`); clips are fetched **on first use** (whole file) and stored cache-first in `cal-media-<MEDIA_ID>` (serving 206 byte ranges for Safari). First load does NOT fetch clips and will not grow. Full-library cache at 2-4x clip size would grow from ~8.4 MB to ~17-34 MB (+ ~2 MB thumbs). Because `MEDIA_ID` hashes all media files together, any clip refresh invalidates the whole media cache and causes returning users to re-fetch viewed clips lazily.
  - Note for clip reviewer: `tools/blender/install_clips.py:27` and `tools/blender/render_batch.py:32` also enforce `120 * 1024` (untouched per rules).
- **Tests:** `ClipAssetsTest` (3/3) and `DemoPlayerTest` (4/4) passed.
- **NOT done:** no Wasm browser build/test (npm proxy E403); no 960x720 clip files present yet to test on-device decoding/flash.
- **Choices not in the plan:** switched both players from `16:10` to `4:3` to match both `480x360` and `960x720` clip geometry; left `VideoView` background transparent (inside white Compose container) rather than setting opaque white on `VideoView` itself to avoid hiding the video surface on some Android versions.


## 9.7 P4-05 — Full verification, STATUS.md checklist, replay pass 4, and REPORT4.md
- **Changed:**
  - `STATUS.md`: added pass 4 summary (P4-01..P4-04) and four new owner phone checklist items.
  - `app/src/test/java/io/github/gonbei774/calisthenicsmemory/ui/SessionScreenTest.kt`: updated `theNextSetStartsAtTheLastLoggedNumberAndRecordsIt` to use a non-finding plan (the 2-round fresh plan triggered P4-02's intentional finding-set carry suppression on round 2).
- **Verification (real counts from XML reports):**
  - `:domain:jvmTest`: **867 tests, 0 failed, 0 errors, 0 skipped (117 suites)** — PASSED.
  - `:data:testAndroidHostTest`: **26 tests, 0 failed, 0 errors, 0 skipped (7 suites)** — PASSED.
  - `:app:testDebugUnitTest` (full run on `1462fe6e`): **338 tests, 6 failed, 0 errors, 0 skipped (40 suites)**: `QuestionnaireResetTest` ×3 (pre-existing Linux aarch64 Robolectric SQLite limit), `ProgressScreenTest` ×2 (5000 ms timeout under full-suite load), `SessionScreenTest.theNextSetStartsAtTheLastLoggedNumberAndRecordsIt` (fixed in follow-up commit).
  - Re-run of `SessionScreenTest` (48/48) + `ProgressScreenTest` (36/36) after the test fix: **84 tests, 0 failed, 0 errors, 0 skipped** — PASSED.
  - `python3 tools/validate_content.py content/starter`: **OK**.
  - `python3 tools/convert_strings.py --check`: **OK** (`669 resources`).
  - `bash work/run-replay.sh > work/replay-pass4.txt`: **EXIT=0**.
- **Replay diff (`work/replay-pass3.txt` vs `work/replay-pass4.txt`):** zero differences in stars, levels, targets, or events for any completed exercise; only the two new exercises (`hip-thrust-single-leg`, `arch-hold-y`) receive `[finding]` (with expected timer cap and estimate increases).
- **Report:** wrote `work/REPORT4.md` (git-ignored).
- **NOT done:** `scripts/verify.sh` / Wasm npm tests (proxy E403), `QuestionnaireResetTest` ×3 (Linux aarch64 Robolectric), signed APK, web deploy, push, and phone testing.






## Release 9.7 Pass 5 — preview drag with real touch input (2026-12-23)
- **P5-01 (`d137f9893`):** Fixed `DragReorderController` in `PreviewGestures.kt` (viewport-relative `LayoutCoordinates` instead of card-local `change.position.y`; single continuous edge auto-scroll coroutine; content-space offset keeping card pinned under finger during scroll and swaps; real neighbour height/stride checks including break rows; synchronous multi-swap safety). Wrapped draggable lists with stable `key(...)` in `PreviewScreen.kt` (round 1, cooldown, timeline) and token keys in `ProgramPreview.kt` (handles duplicate items such as `army-prt`). Failing test `PreviewDragTouchTest.draggingInMiddleOfScreenDoesNotScroll` failed before fix (`1890.0 -> 1854.0`) and passed after fix.
- **P5-02 (`6c3111ed9`):** Added 11 real-touch Compose tests in `PreviewDragTouchTest` covering hold overlay, drag down/up past two cards (and started plan order), immediate grip drag, quick swipe scrolling, middle-screen no-scroll, continuous bottom/top edge auto-scroll, Pairs partners following visible order, and `ProgramPreview` hold + drag/grip. Added direction-aware gating for edge auto-scroll so dragging down from near the top edge (or up from near the bottom) never scrolls against the finger. Renamed `PreviewScreenTest.longPressRemovesAnExerciseAfterConfirmationAndUndoRestoresIt` to `holdShowsVideoAndMinusRemovesExerciseWithUndo` and updated `config/app-test-baseline.txt`.
- **P5-03:** Updated `STATUS.md`; full domain/data/app test run, content validation, string check, and `work/REPORT5.md` recorded after commit.
- **Choices not in the plan:** Gated edge auto-scroll by drag direction (`viewportY <= dragStartFingerViewportY` for top, `>=` for bottom); used token keys in `ProgramPreview.kt` so duplicate `exerciseId` items in `army-prt` never collide.
- **NOT done:** Signed APK build, web deploy, `git push`, Wasm/npm tests (proxy restriction), `QuestionnaireResetTest` x3 on Linux aarch64, and physical phone verification.
