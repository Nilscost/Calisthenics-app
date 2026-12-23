# 51 · Release 9.7 pass 4: improvements approved by the owner (2026-12-23)

Same rules as docs/48 (this clone and branch only, never push, no changes to clips, thumbs or tools/blender, owner backup read-only and never in the repo).
Failing test first, one commit per task ("9.7 P4-xx: ..."), progress-note entry each. Android and web share the UI; both must work.

## P4-01 Next exercise's video during rest
Owner: "ok if there is no stretch".
- PASSIVE_RECOVERY block: the clip area shows the NEXT exercise's clip (next WORK block with a variationId), the same way TRANSITION already does in `SessionScreen.kt` (`upcomingBlock`, `demoVariationId`).
- When the break is a STRETCH, nothing changes: the stretch's own clip stays. In a break that has a stretch and then a rest, the stretch clip shows during the stretch and the next exercise during the rest part.
- The title must still say "Rest" and "Next: <exercise>". The logger during rest still belongs to the set just done, so its label must stay clearly about that set.
- After the last set (no next exercise) the area stays as today. Held demonstrations (`demonstrationHold`) stay hidden.
- Tests: rest -> next exercise clip; stretch -> stretch clip; stretch then rest; last rest; same exercise again in straight sets.

## P4-02 Find the level in the first session
Applies when a planned strength exercise has no completed session by this person yet, in APP_LEVELS mode. Not for flow programs, fixed programs, personal rules, hand-picked targets, or an exercise under a pain hold.
- All sets but the last use the starting target as today. The LAST set is a finding set: "As many clean reps as you can. Stop when your form slips, with about 1-2 reps left." Holds: "Hold as long as your form stays clean", up to 60 s.
- Per-side exercises: the weaker side counts. If the exercise has one set only, that set is the finding set.
- The logger on that set starts at the starting target and asks for the number. A plain Done without changing the number keeps today's behaviour (no level change). Never infer a level from an assumed number.
- Result: starting level = the highest level whose target is at or below the logged number minus 1 (reps) or minus 5 s (holds), minimum level 1, maximum level 4, so level 5 is always earned normally.
  Never lower than the level the app would have used. Skipped lower levels are not shown as failed; use the same star handling as an accepted starting level today, no invented sessions.
- If the finding set is below the starting target, the normal missed-set rules apply.
- Loaded exercises: same rule with the planned weight. Exercises with a safety cap (`maxRepsPerSet`, explosive work, negatives): no finding set.
- The set's work window must fit the longer set (cap by the level 5 target + a margin); the time estimate must include it.
- End screen says plainly: "You did 9. We start you at level 3: 8 reps next time." Preview marks the exercise with a short "Finding your level" chip.
- New plan/evidence fields go last with a default; old plans and backups decode and replay exactly as before. Replaying the owner backup must give NO difference to `work/replay-pass3.txt` in stars, levels or targets
  of exercises he has already done; the two next plans may differ only by the finding-set mark on exercises that are new to him.
- Tests: elevated pike push-up [3,5,7,9,11] with 10 logged -> level 4; 6 logged -> level 2; Done untouched -> no change; per side uses the weaker side; pain on that session -> no raise; discard -> no trace;
  backup and restore keeps the result; removal of the workout from History removes the level it found.
- Extend `Release97P207SimulationTest`: the no-logged-numbers simulation must be unchanged; add one where the finding set is logged.

## P4-03 Exercises first in the preview
- The first screen of the Preview shows, in this order: title, one summary line (time, exercises, sets, format), then the exercise list. Start stays reachable as today.
- Format, sets, breaks and similar settings move into one collapsed "Settings" row; notes into one collapsed "Notes (n)" row. Both go above the list as single lines and open in place.
- A pain note is the exception: it stays visible as one line with its "Not right? Remove" action, because it changes the workout.
- Anything that blocks starting (missing equipment, infeasible plan) stays visible.
- Keep every current setting reachable, keep test tags where possible, and check large text and a 360 dp wide screen. Hold for video, hold and drag, minus and Undo must keep working.
- Tests: with 9 exercises, notes and settings present, at least three exercise cards are within a 360 x 780 dp first screen; expand and collapse; state survives a settings change.

## P4-04 Room for sharper clips
Clips will be delivered later at 960x720 (now 480x360) by the reviewer; do not touch the files.
- Check that the player, thumbnails, web player and any size assumption work with both sizes, without stretching or a flash when switching. `ClipAssetsTest` caps a file at 120 KB: raise it to 400 KB.
- Web: confirm how clips are cached offline and state in the report what about 2-4 times larger clips means for first load and cache limits. Do not make the first load fetch all clips if it does not do so today.

## P4-05 Finish
Full domain, data and app tests on the FINAL commit, content validation, string check, `work/run-replay.sh` into `work/replay-pass4.txt`, STATUS.md and the owner phone checklist updated with these four items.
Write `work/REPORT4.md`: commits, real test counts, replay differences, choices not in the plan, not done, risks. Never claim a phone or web-build test that was not run.
