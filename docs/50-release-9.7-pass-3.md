# 50 · Release 9.7 pass 3: raised targets must keep rising

Same rules as docs/48 and docs/49 (this clone and branch only, never push, no clip changes, no owner data in the repo). Bug fix only. Failing test first.

## P3-01 Clean sessions at a raised level 5 target are ignored
Reproduced on the owner replay: `plank-long-lever` rises 45 -> 50 s and `pallof-press` 12 -> 13, then never again in 36 clean workouts (streakDays stays empty).
Cause: `deriveEvidence` in Feedback.kt, `val tier = tierByVariation[vid].takeUnless { (flowProgram || work.any { it.levelFiveEligible }) && !explicitlyLogged }`.
A session at a raised target counts only when every set has a logged number. The owner taps Done without editing the number (63 of 782 sets have one), so it never counts.
- Rule: when the raised target was planned by the app (the person's own `topTarget`), completing all sets counts exactly like any other level: clean unless a set is logged below target, skipped, or painful.
- A target the person typed or picked by hand above level 5 keeps today's rule (needs logged numbers). Flow programs keep today's rule.
- If a timeline block cannot tell the two apart, add a last field with a default, so old plans and backups still decode. Old plans without the field: treat the target as app-planned only
  if it equals the topTarget the replay held on that day; otherwise keep today's rule.
- Stars, levels and past results must not drop in the owner replay. List every difference.
- Check the same gap for SLOW_STEP exercises at level 5 and for `chinup-full`, `dip-parallel`, `pike-pushup`.

## P3-02 Make the simulation test catch it
In Release97P207SimulationTest: evidence must come from the real plan through `resolveFeedback` + `deriveEvidence` with NO logged numbers (as in the app when only Done is tapped), not hand-built SessionEvidence.
Add a fifth start: a person with level 5 already done on several exercises (synthetic). Limit: no unloaded exercise keeps the same target for more than 8 of its own sessions unless it is at `maxRepsPerSet`.
Holds have no cap in code: if a hold would pass 90 s, stop there and treat 90 s as the cap (record this under choices).

## P3-03 Finish
Full domain, data and app tests on the FINAL commit, content validation, string check, `work/run-replay.sh` into `work/replay-pass3.txt`. Write `work/REPORT3.md`: commits, test counts, replay differences against `work/replay-pass2.txt`, not done, risks.
