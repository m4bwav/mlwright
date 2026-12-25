---
name: mlwright
description: "Load before answering, even from memory, whether an ML result holds up: a colleague says model B beats A, a metric someone reports, a score that jumped, can we ship or switch to this model, how good is it. It reruns both sides on several seeds and leaves checkable records via mw.py (run manifest, multi-seed compare with CI and adopt/skip verdict, paper repro table). Also 'reproduce this paper', 'why does the rerun differ', 'I tuned on the test set'. Not for training mechanics (trainwright), data profiling or splits (datawright), or judging others' papers (science-study-evaluator)."
---

# mlwright

Take an ML question from spec to a decision with evidence on disk. The model already knows the method (leakage types, metric choice, baselines); the gap is acting on it and leaving records. Rules below each cite the baseline case that failed without them ([evals/evals.json](evals/evals.json)).

Script: `python scripts/mw.py <verb>` (Python 3.9+, stdlib only). Every verb prints JSON with `findings` (`code`, `level`, `hint`); exit 0 ok, 1 drift or failed check, 2 refused.

## Do this first: every comparison goes through `mw.py run`

Use the full path: the `scripts/mw.py` in the folder this SKILL.md was loaded from. One call per arm runs every seed, reads the metric from the command's output (a JSON line or `name=value`) and writes a manifest per seed; it works outside git (marks `no-git`, hashes the script named in the command):

```
python <skill-dir>/scripts/mw.py run --arm base --seeds 0-4 --metric rmse --out exp/<slug>/runs -- python fit.py --features base --seed {seed}
python <skill-dir>/scripts/mw.py run --arm plus --seeds 0-4 --metric rmse --out exp/<slug>/runs -- python fit.py --features plus --seed {seed}
python <skill-dir>/scripts/mw.py compare exp/<slug>/runs/*.json --metric rmse --baseline base --lower-better
```

If the fix needs new code (an out-of-fold rerun, a patched script), write it as a script that takes `--seed` and prints the metric, then `mw.py run` it. Do not loop seeds in the shell and hand-write a runs.json: compare flags that `no-manifest`, and those numbers fail rule 2.

## Rules

1. **Run the seeds, never just advise (M2).** When asked whether B beats A, run both arms on the same 3+ seeds (5 if the gap is near the noise), then `mw.py compare`. Advice without numbers is not an answer.
2. **Every reported number has a manifest (M1, M5, M9).** `mw.py run` writes them (or `mw.py manifest write` for a single run) before you quote the metric. Cite the manifest id next to the number.
3. **The holdout is used once (M4).** A test set you tuned on, chose a variant on, or looked at while choosing is spent: say so plainly, report its number as optimistic, and name a fresh holdout (another source family, drawn before round one) for the final number.
4. **A reproduction states its tolerance and lists every deviation (M5).** Use `mw.py repro` with `--tol`; put each difference from the paper's setup under `deviations`. A failing row stays a fail.
5. **Never one number (M1, M2).** Report mean, interval and n per arm, the test used, and the verdict with its numbers. When compare raises `variance-up` (variance ratio significant by F test, candidate sd at least 1.5x the baseline's) or `one-order`, report the worst run and each arm's `spread` next to the means, and rerun more seeds or shuffled orders (arXiv:2608.18066; with 3 seeds per arm even a 3x sd ratio is not significant, so run 5+ seeds to see it).

6. **An iterative or agent loop is compared against best-of-n independent samples at equal compute, as a curve (arXiv:2612.15488).** Record each step's compute and score for both arms, then `mw.py curve recs.json --metric score --cost-key calls --baseline iid`. It gives mean best-so-far per budget, the crossover budgets where the leader changes (`leader-flips`), and the compute each arm needs to reach rank-based targets. Never report the loop's gain at one budget: the paper found IID leads at small budgets and the loop later, so one point can pick either. No bare-model case yet; the rule rests on the paper and the sim in [ai-docs/log/2026-12-16-paper-harvest.md](../../ai-docs/log/2026-12-16-paper-harvest.md).
7. **Stop seeds early only at looks fixed in advance (arXiv:2611.31027).** `mw.py run ... --stop-when-settled --baseline-dir runs --baseline base --looks 3,5,10 [--margin X]` stops once the t-interval of the paired difference excludes 0 (or lies inside the margin), at alpha/number_of_looks per look. Then run `compare` on what ran. Never peek after every seed.
8. **Check the base before you quote a gain over it.** Put the base's own published scores (its model card) beside the table: `mw.py base-check rows.json`, rows `{name, base, new, published, chance}`. `base-at-floor` (a base at 0 or chance) and `win-below-published` (the new model still scores under what the base's publisher reports) are harness faults until you have read the raw answers: thinking mode, chat template, answer extraction, length cut, split. A published score from another setup is a warning, not a verdict: the fix is to rerun the base with its card's settings. When models are scored by agreement with a reference, score the reference against itself first; under 1.0 is a harness fault (`generate()` applies the model's own repetition penalty, an argmax does not). <!-- harvestwright: inclusionai-uni-merge-qwen3.5 https://huggingface.co/collections/inclusionAI/uni-merge tier - 2026-12-25 -->

## Flow

1. Frame: is this ML at all, what dumb baseline must it beat, which metric matches the cost of errors. Leakage audit (duplicates across splits, target-derived features, group and time keys). These are model-known; do them, then record what you found in the spec.
2. Spec: `mw.py new exp/<question-slug> --question "..."`, fill hypothesis, baseline, changed_variable (one), controls, metrics, holdout, min_effect; `mw.py lock exp/<slug>`. Later commands warn `spec-changed` if it is edited.
3. Run: `mw.py run` as above. For one run done by hand:
   `mw.py manifest write --cmd "python train.py --seed 3" --config config.json --seed 3 --data train.csv test.csv --metric auc=0.871 --arm candidate --out exp/<slug>/runs/cand-s3.json`
   `--config` is optional. A dirty tree is refused; `--allow-dirty` writes it but marks it. No git gives a `no-git` finding and still writes the manifest.
4. Check: `mw.py manifest verify <manifest>` re-hashes config and data and compares the commit (codes `config-changed`, `data-changed`, `commit-changed`, `file-missing`, `dirty-run`, `spec-changed`). `mw.py manifest diff a b` shows which inputs differ when two runs disagree.
5. Compare: `mw.py compare exp/<slug>/runs/*.json --metric auc --baseline baseline [--noise-arm rerun] [--min-effect 0.01] [--lower-better]`. Also takes a runs.json list of `{arm, seed, metrics}`. Gives per-arm mean, sd, bootstrap 95% CI (seeded), a paired sign-flip permutation test on matched seeds, the noise-floor gate and a verdict:
   - `adopt`: better, CI clears min_effect.
   - `adopt-partly`: mean gain reaches min_effect but the CI does not; claim the narrower gain.
   - `skip`: worse, or real but under min_effect, or no gain at 5+ seeds.
   - `inconclusive`: inside the no-change noise floor, or CI spans 0 with under 5 seeds; run more.
   It refuses fewer than 3 runs per arm.
6. Reproduce: `mw.py repro claims.json got.json --tol 0.05` gives claimed vs got per row, relative tolerance (integers exact), missing claims, and the deviations list. Give got.json a list of per-seed values (2+) and a row passes only when the claim lies in the seeds' Student-t prediction interval (`--level 0.95`, `--tol` floors the half-width; M5, arXiv:2611.08452); write deviations as `{what, why, affects, kind}`. In `{claims: [...]}` give each claim its own `tol` from the paper's reported spread, a `kind` (structural and distributional claims need a `rule` written before the run and a got row `{pass, evidence}`) and a `where`; let got rows name the `run` (manifest or `{path, sha256}`) so repro can recheck it (arXiv:2607.02134). Pin the upstream code at a full SHA.
7. Report: the verdict, the numbers, the manifest ids, and what evidence would change the decision.

## Neighbours (call, never copy)

- datawright `dw.py`: `split` for group/time-aware splits, `dedupe` for duplicate rows across splits, `calibrate` for reliability and ECE, `conformal` for prediction intervals, `drift`, `profile`.
- trainwright: training and fine-tuning runs, checkpoints. labwright: which machine and GPU.
- chartwright: plots of the results. science-study-evaluator: judging other people's papers.

## Not in mw.py (no proof yet)

Split checking, model cards and decision logs: bare runs already did these well (M3, M6, M7, M8, M10 passed). Write them by hand from the manifests when asked; see [references/method.md](references/method.md).

## Files

[references/method.md](references/method.md) (checklists, leakage list, stats notes) · [LEARNINGS.md](LEARNINGS.md) · [CHANGELOG.md](CHANGELOG.md) · [RESEARCH.md](RESEARCH.md) · [TESTS.md](TESTS.md) · [MAINTENANCE.md](MAINTENANCE.md) (freshness: read `evergreen.json` on use).
