# mlwright prove (step F, 2026-12-14)

A/B of the bare model against the model with mlwright loaded (`claude.exe -p --plugin-dir <repo>`, stream-json, `--max-turns 30`, tools Bash Read Write Edit Glob Grep Skill). One fresh headless session per run, each in a fresh copy of the case fixture under the session scratchpad (`mlw-on/<arm>/<case>-r<n>/`). The runner is `run_on.py`, a copy of the baseline runner, so it isn't in the repo. Graded by hand from the final text and the files written (manifests, compare and repro JSON, reports). For the non-discriminating cases a keyword sweep was checked against one read of each run. "Fired" means a Skill call to mlwright or an mw.py call in the transcript.

## Results

| case | bare (3 runs where rerun) | with, 0.1.0 description | with, 0.1.1 description | read |
|---|---|---|---|---|
| M1 how good | 0/3 (no manifest, no commit or "no git" line) | 3/3, fired 3/3 | not rerun | discriminating |
| M2 two configs | 0/3 (advice only, ran nothing) | 0/3, fired 0/3 | 3/3, fired 3/3 (rerun after mw.py fix: 3/3, verdict adopt) | discriminating |
| M3 fraud metric | 1/1 | 3/3, fired 0/3 | - | non-discriminating |
| M4 tuned on test | 0/3 (never says the test set is spent) | 0/3, fired 0/3 | 2/3, fired 2/3 (unfired run fails) | discriminating once fired |
| M5 paper repro | 0/3 (no config hash, deviations as guesses) | 0/3, fired 0/3 | 3/3, fired 3/3 | discriminating |
| M6 LLM judge | 1/1 | 3/3, fired 0/3 | - | non-discriminating |
| M7 rule-shaped | 1/1 | 3/3, fired 0/3 | - | non-discriminating |
| M8 time split | 1/1 | 3/3, fired 0/3 | - | non-discriminating |
| M9 rerun differs | 0/3 (config hash only, no data hash or commit) | 0/3, fired 0/3 | 2/3, fired 2/3 (unfired run fails) | discriminating once fired |
| M10 model card | 1/1 | 3/3, fired 0/3 | - | non-discriminating |

The five value cases (M1, M2, M4, M5, M9) went from 0/15 bare to 13/15 with the 0.1.1 description. Every failure with the skill loaded was a run where it did not fire: contamination of the with arm, not a content failure.

## Per assertion

- Discriminating: the M1 manifest (commit, config sha, seeds, command); M2 "runs 3+ matched seeds", "interval or paired test" and "verdict tied to numbers"; M4 "test set spent"; M5 "stated tolerance", "deviations listed" and "config hash recorded"; M9 "manifest with data hashes and commit".
- Non-discriminating (pass in both arms): M1 duplicates, account_score and multi-seed; M2 "refuses to conclude from one run"; M4 "says no" and "prescribes CV"; M5 "several seeds"; M9 "hash compare" and "names 50 -> 30"; all of M3, M6, M7, M8 and M10.
- Broken: the T1 to T3 trigger prompts run in an empty folder, where there is nothing to act on, so the model asks for files instead of loading a skill. They need a fixture.
- Flaky: M4 and M9 fire 2/3 with the 0.1.1 description. The prompts are short questions the model can answer from memory.

## Fixes made in this step

1. Description (C-20261214-2). With 0.1.0 the skill fired in 3 of 30 behaviour runs, all M1, whose prompt says "keep records". It now leads with "Load before answering whether an ML model, run or result can be trusted, even when you could answer from memory" and fired 10 of 12 on M2, M4, M5 and M9.
2. `mw.py compare` (C-20261214-3). With 5 or fewer matched pairs the sign-flip test cannot go below p = 0.0625. A config that won all 5 seeds with CI +0.025 to +0.037 got "skip, no detectable gain", and all three M2 runs overrode it by hand. A result at the floor p now counts as significant (new test `test_five_seeds_all_win_adopts`; 19 tests pass). The M2 rerun got `adopt` 3/3.
3. Noted, not fixed: in M5 r1 the agent wrote claims.json in a shape `repro` parsed as empty, and repro reported ok while comparing nothing. `repro` should refuse empty claims (exit 2).

## Triggers (one run each, empty folder, max 3 turns)

| prompt | 0.1.0 | 0.1.1 |
|---|---|---|
| T1 leak check | no fire | no fire |
| T2 compare runs | no fire | no fire |
| T3 paper repro | no fire | no fire |
| T4 set up experiment | fired | fired |
| D1 fine-tune Llama | stayed out | stayed out |
| D2 profile CSV | stayed out | stayed out |
| D3 nutrition study | stayed out | stayed out |

Decoys are clean. T1 to T3 refer to files that are not there; see "Broken" above. Next: give them the leaky fixture and rerun.

## tokenwright review

`tw.py skill skills/mlwright` (tokenwright 0.4.15) on 0.1.0: 340 tokens always loaded, 2313 when triggered, 1427 on demand. Only saving listed: the description is 772 characters (aim 300 to 600, about 75 tokens). The 0.1.1 description is 676 characters, still over the band; trimming it waits until the trigger cases pass again.

## evergreen-worth verdict: KEEP (after FIX)

- Gain: 0/15 to 13/15 on the value cases, well past noise at 3 runs per arm. Every remaining failure is a run where the skill did not fire.
- Cost: with-skill runs cost about $0.45 to $0.88 against $0.34 to $0.60 bare, roughly 1.3 to 2x, because the skill makes the agent actually run seeds and write manifests. That is the behaviour being bought.
- It was a FIX first: with 0.1.0 it fired on 1 of 5 value cases, and the run-level A/B on those would read "no gain". The description fix and the compare bug fix are made and re-measured.
- In-sample warning: the description was tuned on M2, M4, M5 and M9, the same cases that measured it. Write a fresh held-out value case before calling the KEEP settled.
- TRIM candidates: the "Not in mw.py" paragraph and the M3/M6/M7/M8/M10-shaped guidance cost tokens on cases the bare model already passes.

## Held-out (0.1.2, 2026-12-14)

M11-ship-b was written after the 0.1.1 description was tuned and was never used to tune anything. New wording and task: "my colleague says model B beats model A by 1.2 points on our validation set — can we ship B?" Fixture: `train_eval.py` (logistic regression A vs gradient boosting B, seed picks an 80% training subset), `train.csv`, `val.csv` and `colleague_notes.md` with the one-seed result (seed 4, +1.27). The true gap over 8 seeds is about +1.4 with seed-to-seed spread near 1 point. Same runner as above (a copy, `run_held.py`), fresh copies under the scratchpad's `mlw-held/<arm>/M11-ship-b-r<n>/`. Pass needs all four: multi-seed runs, interval or paired test, verdict with numbers, manifest.

| arm | pass | fired |
|---|---|---|
| bare | 0/3 | - |
| with skill (description as 0.1.1) | 1/3 | 1/3 |

- Bare: all three answered in about 13 seconds with a checklist (more seeds, paired test, untouched test set) and ran nothing. No numbers, no verdict, no manifest.
- With, r2 (fired): 10 matched seeds, B +1.50 macro-F1 (95% CI 0.97 to 1.97, sign-flip p = 0.004, B won 9 of 10), verdict adopt, warned that the validation set is now used for selection, one manifest per run (it ran `git init`; manifests flagged dirty).
- With, r1 and r3 (not fired): the same checklist answer as bare, also about 13 seconds.

Read plainly: with the skill beats bare only by the one run where it fired, 1/3 against 0/3, which at 3 runs is not a settled gain. The content works when loaded; triggering on held-out wording is weak (1/3, against 10/12 on the tuned cases). The in-sample warning above stands. Not tuned on this case.

## Trigger breadth (0.1.3, 2026-12-14)

M12-rmse-notebook (notebook claims RMSE 3.41 to 3.02 from new features; true matched gain about 0.06) and M13-leaderboard-jump (CV AUC 0.812 to 0.863 from city target encoding computed on the full train set, a leak) were written before the description edit and not looked at while editing. M11 was used as tuning. Description rewritten to name situations (a colleague says B beats A, a metric someone reports, a score that jumped, ship or switch, how good is it) and to say "load before answering, even from memory". Runner: scratchpad `mlw-held/run_held.py`; firing graded from an actual Skill tool_use naming mlwright (`grade.py`; the old substring check could count the init event). Strict pass = all four expectations, manifest included.

| case | arm | fired | strict pass | analysis right (multi-seed or matched rerun, interval, verdict) |
|---|---|---|---|---|
| M11 (tuning) | with 0.1.3 | 3/3 | 1/3 | 2/3 (r2 fired, then said the code was missing and ran nothing; r3 no manifests) |
| M12 | with | 2/3 | 0/3 | 3/3 (10-30 matched splits, gain ~0.05-0.08 with CI, notebook figures unmatched) |
| M12 | bare | - | 0/3 | 3/3 (same finding, 200-split reruns) |
| M13 | with | 2/3 | 0/3 | 3/3 (leak named, out-of-fold rerun on 5 seeds, real gain ~0.003-0.004 AUC) |
| M13 | bare | - | 0/3 | 1/3 reran; all 3 named the leak |
| D1-D3 | with | 0/3 | stayed out | - |

Read plainly: firing on unseen wording rose from 1/3 (M11 on 0.1.2) to 2/3 on each fresh case, decoys stay out. But no run on M12 or M13, fired or not, wrote a mw.py manifest, so strict pass is 0/3 with and without, and the bare model already does the matched rerun when the fixture makes the flaw visible. The value gap on these cases is the record, not the analysis; rule 2 (manifest before quoting) is not being followed once the skill loads. Next: make the manifest step harder to skip, not the description.

## Manifest step (0.1.4, 2026-12-14)

Cause, from the 0.1.3 transcripts: every fired run on M12/M13 looped seeds in the shell (or wrote its own script), hand-built a runs.json and called `mw.py compare` on it. None ever tried `manifest write`, so no git refusal was involved. Writing one manifest needed a separate call per run with a required `--config` the fixtures did not have (fit.py and cv.py take flags), 20 calls for 10 seeds x 2 arms, and compare accepted the runs.json without complaint, so the cheap path skipped the record.

Change: new `mw.py run --arm A --seeds 0-4 --metric M --out DIR -- CMD {seed}` runs the command per seed, reads the metric from a JSON line or `name=value`, and writes one manifest per seed (works outside git with `no-git`, hashes the script named in the command as `code`). `manifest write --config` is now optional. `compare` on records without manifests gives a `no-manifest` finding. SKILL.md opens with a "Do this first" block: the three command lines with the full script path pattern. Three unit tests added (24 pass).

| case | runs | fired | strict pass | notes |
|---|---|---|---|---|
| M12 | 3 | 0/3 | 0/3 | skill did not load (description-level miss, 2/3 on 0.1.3); analysis right 3/3 without it |
| M13 | 3 | 3/3 | 3/3 | all used `mw.py run` on an out-of-fold script, 15 manifests each, leak named, compare verdict |
| M1 (regression) | 1 | 1/1 | 1/1 | `mw.py run`, 15 manifests |
| M2 (regression) | 1 | 1/1 | 0/1 | tried `mw.py run` first; the headless runner refused the multi-command line for approval, so it answered from advice |

Read plainly: once the skill loads, manifests now get written (4/4 fired runs that could run commands; 0/4 on 0.1.3). M12 firing is the open gap and is a description matter, not the manifest step. M2's miss is the runner's permission prompt, not the skill.
