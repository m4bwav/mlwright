# mlwright

![mlwright banner](.github/images/banner.jpg)

An agent plugin for machine learning experiments that someone else can check. It keeps a locked spec per question, writes a manifest for every run (git commit, config and data hashes, seed, command, environment, metrics), compares arms across seeds with bootstrap intervals, a paired permutation test and a noise floor, and ends in a verdict: adopt, adopt-partly, skip or inconclusive, with the numbers. It also turns a paper reproduction into a claimed-vs-got table with a stated tolerance.

Models already know the ML method. What they skip, unless something makes them, is running the seeds and leaving records. mlwright makes both the default.

Documentation: the [wiki](https://github.com/m4bwav/mlwright/wiki) (getting started, the `mw.py` reference, recipes, FAQ).

## Install

Claude Code:

```
claude plugin marketplace add m4bwav/mlwright
claude plugin install mlwright@mlwright
```

Google Antigravity: `agy plugin install https://github.com/m4bwav/mlwright`.

Other agents (Copilot, Codex, Cursor, Gemini CLI): copy `skills/mlwright` into the agent's skills folder.

Python 3.9 or later. `mw.py` uses the standard library only.

## Quick start

Ask "my colleague says model B beats A by 1.2 points, can we ship B?", "is config B better than A?" or "reproduce the numbers in this paper". The skill runs both sides on several seeds and records each run with `mw.py`:

```
python skills/mlwright/scripts/mw.py new exp/lr-sweep --question "does lr 0.05 beat 0.1?"
# fill in exp/lr-sweep/spec.json, then:
python skills/mlwright/scripts/mw.py lock exp/lr-sweep
python skills/mlwright/scripts/mw.py run --arm baseline --seeds 0-4 --metric auc --out exp/lr-sweep/runs -- python train.py --lr 0.1 --seed {seed}
python skills/mlwright/scripts/mw.py run --arm candidate --seeds 0-4 --metric auc --out exp/lr-sweep/runs -- python train.py --lr 0.05 --seed {seed}
python skills/mlwright/scripts/mw.py compare exp/lr-sweep/runs/*.json --metric auc --baseline baseline --min-effect 0.01
python skills/mlwright/scripts/mw.py repro claims.json got.json --tol 0.05
```

## Commands

| verb | what it does |
|---|---|
| `new` | experiment folder and `spec.json` (question, metric, arms, seeds) |
| `lock` | stamps the spec's sha256 so later edits show |
| `manifest write` / `verify` / `diff` | one run's record: commit, dirty flag, config, code and data hashes, seed, command, environment, metrics |
| `run` | runs a command once per seed, reads the metric from its output, writes a manifest each (works outside git); `--stop-when-settled` stops at looks fixed in advance |
| `compare` | arms across matched seeds: mean gap, bootstrap interval, paired sign-flip test, noise floor, verdict, and a warning when the candidate swings more between seeds |
| `curve` | an agent loop against best-of-n at equal compute: best score so far per budget, and where the leader changes |
| `repro` | claimed vs got per number with a tolerance, or against the spread of your own seeds; a rule per claim; refuses an empty claims file |
| `base-check` | a gain table beside the base's own published scores: which wins only beat a badly scored base |

Every command prints JSON with findings and hints.

## Evidence

Headless A/B runs, bare model against the model with mlwright loaded, three runs per arm, graded from the files written. Full notes: [ai-docs/notes/prove.md](ai-docs/notes/prove.md).

| cases | bare | with mlwright |
|---|---|---|
| five value cases (how good, two configs, tuned on test, paper repro, rerun differs), 0.1.1 | 0/15 | 13/15 |
| M11 held-out "ship model B?", 0.1.2 | 0/3 | 1/3 (fired 1/3) |
| M11, 0.1.3 description | - | fired 3/3, strict pass 1/3 |
| M12 held-out notebook RMSE claim, 0.1.4 | 0/3 | 0/3 (fired 0/3) |
| M13 held-out leaderboard jump, 0.1.4 | 0/3 | 3/3 (fired 3/3) |
| decoys (fine-tune, profile a CSV, nutrition study) | - | stayed out 3/3 |

What this does not show: the five value cases also tuned the description, so 13/15 is in-sample. On held-out wording the skill still misses some prompts (M12 fired 0/3 on 0.1.4), and when it does not load the result is the same as bare. Where the fixture makes the flaw visible, the bare model often finds it too; the gap is the record (manifests, a verdict with an interval), not the analysis.

## Works with

datawright (splits, dedupe, calibration, conformal intervals), trainwright (training runs), chartwright (plots), science-study-evaluator (judging other people's papers).

## Development

`python -m unittest discover -s tests`. The leak test needs a term list at `~/.mlwright/leak-terms.txt` (or `$MLWRIGHT_HOME/leak-terms.txt`) and fails without one.

## License

MIT
