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
