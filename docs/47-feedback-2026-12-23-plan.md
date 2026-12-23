# 47 · Owner feedback 2026-12-23 (on 9.6): plan

Status: executor handoff is `docs/48-feedback-2026-12-23-executor-handoff.md`. Items marked (default) are assistant choices the owner may revise.
Sources: owner feedback and screenshots (14, 21, 23 Dec), his backup of 23 Dec replayed through the 9.6 engine.

## Feedback and causes (R#)

| # | Owner said | Cause found |
|---|---|---|
| R1 | Several "pairs" ran as straight sets | 23 Dec, equipment profile without a pull-up bar: the pull slot takes the row route, so `GeneralRotation.kt` drops the row slot. Push-up (group 3) lost its partner; "extra" (group 5) is alone by design; the filler dip has no group. `orderedEntries` keeps each as its own "pair": 3 of 6 pairs had one exercise. The header still says "PAIR n". |
| R2 | Bird dog far too easy | Core 2 option B is Pallof press (he is at level 4). Without a band it falls back to bird dog, difficulty 10, untrained = level 1, although he finished the side plank and long-lever plank. The fallback ignores what he has shown. |
| R3 | "Reported discomfort" he did not report | One tap on Pain on the 21 Dec end screen, 38 s after the first save (stored as six block revisions). Pain sits beside Too easy, is one tap and has no confirmation. It can be switched off in History -> workout -> exercise chip, but nothing says so. |
| R3b | (found) The discomfort note would come back | 23 Dec was done clean at level 3, above the "easier" level 2. `ProgressionEngine` ends a hold only when prescribedTier <= easierAcceptedTier, so doing MORE without pain does not end it. |
| R4 | Single-leg glute bridge has no next step | Route `hip-bridge` ends there (`glute-bridge`, `bridge-single-leg`). |
| R5 | Inverted row levels go 4, 6, 8, 6, 8 | After a big miss (3,3,3 on 12 Nov) the engine keeps LEVEL 4 with a reduced target of 6. Level targets are 4/6/8/10/12, so the Preview stepper reads 4, 6, 8, **6**, 12: level 4 is easier than level 3. Stepping down by hand lands on 4 or 8, and those sessions (14, 16, 18 Dec) count for nothing because they are below level 4. |
| R6 | Leg exercises need about twice the reps of arm exercises | Per-side leg work uses the same 5-12 ladder as push-ups. |
| R7 | Videos in the old format | The newer smooth body is the `anatomy_detail` flag of `tools/blender/render.py`; most clips were rendered without it. |
| R8 | Preview: hold = video, hold = move, small minus to remove | Today hold removes the exercise. There is no reordering. |
| R9 | Save or discard when ending early; clean up history | Plan 45 R12, not built yet. The backup holds 30 workouts shorter than 5 minutes. |

## Decisions (D#)

- D1 Pairs: after the slots are final, complete pairs stay; exercises left alone are paired with each other in order, avoiding the same muscles back to back
  when another partner exists. At most ONE exercise is alone, and only when the count is odd; it comes last. A lone exercise is headed "EXERCISE", never "PAIR".
  Applies to generated, added, swapped, removed and reordered exercises in Pairs format. Routines with explicit groups of 3 (RR core triplet) stay as they are.
- D2 Core 2 without a band: a fallback never sits below the core level already shown. With plank level 4+ or any later step of the plank or side-plank route:
  Plank Shoulder Taps, alternating with Plank with Arm-Leg Reach. Bird dog only below that. General rule for every fallback and substitute: skip an
  exercise clearly easier than what the person has shown on that slot's routes when a harder usable one exists.
- D3 Pain: the end screen asks once ("Pain or discomfort? The next workout uses an easier option." Report / Cancel). History rows and the workout detail show a
  visible "Pain reported" tag with "Remove". The Preview note gets "Not right? Remove". Removing appends a revision; the replay then ends the hold as if never
  reported. A clean session at or ABOVE the easier level ends the hold.
- D4 Bridge route: glute bridge -> single-leg glute bridge -> single-leg hip thrust -> sliding leg curl steps (negative, both legs, single negative, single).
  Audit: every exercise General strength can plan has a next step, or a deliberate top that says what happens ("Top of this path: reps keep rising").
- D5 Levels never overlap. A big miss moves the person to the highest level whose own target is at or below the new target; stars are kept.
  For the owner: inverted row level 2, 6 reps, then 7, then level 3. Stepper targets must rise strictly at every state. A hand-picked lower level done clean counts from there.
- D6 Leg reps (default), per side: split squat, Bulgarian, step-ups, reverse and lateral lunge, Cossack, single-leg deadlift, single-leg bridge and hip thrust
  10/12/15/18/20. Walking lunge the same per side (20/24/30/36/40 in total). Both legs: air squat, glute bridge, bodyweight RDL 15/20/25/30/35;
  assisted squat 12/15/20/25/30; box and half squat 10/12/15/18/20. NOT doubled, because strength limits them: pistol, shrimp, Nordic, sliding curls, sissy squat,
  jumps, loaded lifts; calves are already 15-40. No earned star, level-up or route position is lost; past sessions are judged by the targets of their day.
- D7 Preview gestures: hold = the exercise video opens large at the top and stays while the finger is down; hold and then drag = the video closes and the card moves.
  A small grip handle also drags at once. A small minus on the card removes, with Undo. Hold no longer removes. TalkBack: Move up / Move down / Remove / Show video.
  A new order lasts for that workout (like other Preview edits) and is kept when saved as a routine. In Pairs, partners follow the new order.
- D8 Ending early always asks "Save this workout?" Save / Discard / Keep training. Discard stores nothing and changes no level. History: delete one workout (confirm)
  and a one-time "Clean up short workouts" offer listing workouts under 5 minutes with checkboxes. Nothing is deleted without the owner's tap.
- D9 Clips: `anatomy_detail` for the whole library, plus pose fixes from the video review. Separate branch, one Mac render, then installed.
