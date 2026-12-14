# mlwright design note (step C, 2026-12-14)

Sources: [harvest](../notes/harvest.md) (41 lessons), [prior art](../notes/prior-art.md) (name free; neighbour table; gap list).

## What it holds

The method between the neighbours: an ML question goes from framing to a decision with evidence a fresh agent can rerun.

1. Framing: is this ML at all, what is the dumb baseline to beat, which metric matches the goal and its cost of errors.
2. Spec before the run: one folder per question, hypothesis, baseline, changed variable, controls, metrics, the holdout and the smallest gain worth acting on. The spec is hashed; a run against a changed spec is flagged.
3. Splits and leakage: holdout fixed before round one and drawn from another source family; exact and near-duplicate rows across splits; group and time keys; target-shuffle check; the eight Kapoor & Narayanan leakage types as an audit list.
4. Run manifest: ids, full git commit (dirty tree refused unless forced and marked), config path + sha256, command, seeds, environment, data file hashes, metrics, status. `verify` reruns nothing but proves the pins still hold; a fresh agent reruns from the manifest alone.
5. Comparison across seeds: mean, bootstrap CI, paired test on matched seeds/folds, noise floor from a no-change pair, verdict adopt / adopt-partly / skip with the numbers. Never one number.
6. Error analysis by slice, calibration method (reliability by bins, ECE with its caveats; numbers from datawright `calibrate`).
7. Paper reproduction: claimed vs got table with tolerance, pinned upstream SHA, every deviation listed.
8. Model card and datasheet filled from the run records; NeurIPS/REFORMS checklist answers pointing at evidence.
9. Decision log: each decision with the evidence that would change course.

## What stays with neighbours (call, never copy)

trainwright trains and checkpoints; datawright profiles, splits, calibrates, conformal, drift, compare; labwright picks hosts and GPU time; chartwright draws result plots; science-study-evaluator judges other people's papers; evergreen-test / evergreen-worth judge skills (their A/B method is cited, not rebuilt).

## Shape

One skill `mlwright` (hub), references loaded on demand, no siblings yet: the steps form one flow and the package size budget favours one SKILL.md under ~120 lines. A sibling is added only if evals show the hub misfires.

Script `scripts/mw.py`, Python 3.9+ standard library only (numpy optional, never required):

| verb | does |
|---|---|
| `new <dir> --question` | experiment folder + spec.json template, then `lock` stamps its sha256 |
| `manifest write|verify` | run manifest pinned to commit and config hash; verify reports drift |
| `split-check a.csv b.csv --key` | exact and normalised-text duplicates across splits, shared group keys, time order |
| `compare runs.json` | per-arm mean, bootstrap CI, paired sign-flip / t test on matched seeds, noise-floor gate, verdict |
| `card` | model card + datasheet skeleton filled from manifests |
| `repro` | claimed-vs-got table with tolerance |
| `decide` | append to decisions.jsonl with the change-course evidence |

Each verb ships only if an eval case fails without it (step D).

## Sidecar

Ruling (small, flagged in the log): no sidecar. The Mark-specific facts the harvest found (hosts, GPU, paths) already belong to labwright and trainwright's overlays; mlwright points at those plugins instead of copying facts. Public examples use generic datasets. A leak test still ships (terms from `~/.mlwright/leak-terms.txt`, fails if the file is missing) so nothing slips in later.

## Proof for each rule

Rule enters only with a failing bare case (step D) or as a setup fact. The headline case: a small scikit-learn task with a planted leak (duplicated rows across train/test plus a target-derived feature). Bare vs with mlwright: must catch the leak, report seeds with an interval, and write a manifest that a fresh agent reruns to the same metric.
