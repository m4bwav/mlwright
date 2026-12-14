# mlwright

An agent plugin for machine learning experiments that someone else can check. It keeps a locked spec per question, writes a manifest for every run (git commit, config and data hashes, seed, command, environment, metrics), compares arms across seeds with bootstrap intervals, a paired permutation test and a noise floor, and ends in a verdict: adopt, adopt-partly, skip or inconclusive, with the numbers. It also turns a paper reproduction into a claimed-vs-got table with a stated tolerance.

Models already know the ML method. What they skip, when nobody makes them, is running the seeds and leaving records. mlwright makes both the default.

## Install

```
claude plugin marketplace add m4bwav/mlwright
claude plugin install mlwright@mlwright
```

Other agents: copy `skills/mlwright` into the agent's skills folder.

## Quick start

Ask "is config B better than A?" or "reproduce the numbers in this paper". The skill runs the seeds and uses `mw.py`:

```
python skills/mlwright/scripts/mw.py new exp/lr-sweep --question "does lr 0.05 beat 0.1?"
python skills/mlwright/scripts/mw.py lock exp/lr-sweep
python skills/mlwright/scripts/mw.py manifest write --cmd "python train.py --seed 1" --config config.json --seed 1 --data train.csv --metric auc=0.87 --arm candidate --out exp/lr-sweep/runs/cand-s1.json
python skills/mlwright/scripts/mw.py manifest verify exp/lr-sweep/runs/cand-s1.json
python skills/mlwright/scripts/mw.py compare exp/lr-sweep/runs/*.json --metric auc --baseline baseline --min-effect 0.01
python skills/mlwright/scripts/mw.py repro claims.json got.json --tol 0.05
```

Python 3.9+, standard library only. Every command prints JSON with findings and hints.

## Works with

datawright (splits, dedupe, calibration, conformal intervals), trainwright (training runs), chartwright (plots), science-study-evaluator (judging other people's papers).

## Development

`python -m unittest discover -s tests`. The leak test needs a term list at `~/.mlwright/leak-terms.txt` (or `$MLWRIGHT_HOME/leak-terms.txt`) and fails without one.

## License

MIT
