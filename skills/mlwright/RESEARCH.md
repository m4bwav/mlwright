# Research: mlwright

Findings that back [SKILL.md](SKILL.md). Changes they caused are in [CHANGELOG.md](CHANGELOG.md); lessons in [LEARNINGS.md](LEARNINGS.md); runs in [TESTS.md](TESTS.md); state in `evergreen.json`. Protocol: [MAINTENANCE.md](MAINTENANCE.md).

Topic: running and recording ML experiments (specs, run manifests, seed comparisons, reproductions). Tier `moderate`, 60 days.

## Current understanding

- A bare frontier model already spots leakage, picks sensible metrics and writes decent model cards (M3, M6, M7, M8, M10 passed). It fails at acting and recording: it advises instead of running seeds (M2), leaves numbers without a manifest pinned to commit and hashes (M1, M9), does not call a tuned-on test set spent (M4), and reproduces papers without a tolerance or a deviation list (M5).
- Community practice: experiment trackers (MLflow, Weights & Biases, DVC, Aim) record params, metrics, artifacts and git commit; DVC pins data by content hash. mlwright writes a plain JSON manifest so it works with none of them installed and can be imported into any.
- Reporting standards: the NeurIPS paper checklist (reproducibility, error bars, compute) and REFORMS (Kapoor et al., 2024) ask for seeds, intervals and data provenance; Kapoor & Narayanan's leakage taxonomy (eight types) is the audit list in references/method.md.
- Stats: bootstrap percentile CIs and paired permutation (sign-flip) tests are standard for small-n seed comparisons; with n pairs the smallest exact two-sided p is 2/2^n, so 5 pairs are needed for p < 0.05.

## Open questions

- Has the NeurIPS checklist changed for the 2027 cycle (volatile claim)?
- Do MLflow or DVC now ship a standard run-manifest schema worth exporting to (volatile claim)?
- Is there a maintained "paper reproduction report" format (ML Reproducibility Challenge) to align `repro` with?

## Search plan

Subject: `NeurIPS paper checklist <year>`; `REFORMS checklist machine learning science`; `ML reproducibility challenge report template <year>`; `data leakage machine learning reproducibility crisis <year>`.
Tooling: `MLflow run metadata git commit dataset hash <year>`; `DVC experiments reproducibility <year>`; `path:SKILL.md experiment manifest` and `path:SKILL.md "ablation"` on GitHub; `registry.modelcontextprotocol.io/v0/servers?search=experiment`.
Practice: `r/MachineLearning seeds variance report <year>`; `arXiv stat.ML cs.LG "random seeds" significance deep learning`; `"papers with code" reproducibility report`.
Testing: `bootstrap confidence interval seeds deep learning evaluation`; `paired permutation test model comparison small n`.

## Findings log

### R-20261225-1 · 2026-12-25 · Practice: a large gain can be the base scored badly
- Track: practice
- Sources: the eight model cards of https://huggingface.co/collections/inclusionAI/uni-merge and the four Qwen3.5 cards (0.8B, 2B, 4B, 9B) by Qwen, all read 2026-12-25
- Finding: the cards report merged models at up to +60 points over base. On the 46 rows where Qwen publishes a score for the same benchmark, the merged model beats the base as scored there 46 times and the base as Qwen scored it 6 times. Example, 4B on MMMU: base 40.44, merged 60.67, Qwen's own figure for the base 77.6. The 0.8B base stands at 0.00 on GPQA Diamond; Qwen reports 11.9.
- Own run, 50 GSM8K test items, 768 new tokens, greedy: the 0.8B base, listed there at 0.00, scores 0.52 in its default (non-thinking) mode and 0.00 with thinking on, where all 50 answers were cut off before the final one. The merged 0.8B model (General-10in1, listed at 46.10) scores 0.40.
- Limits: Qwen mostly reports thinking mode, and splits or prompts may differ, so the table shows that the setups disagree, not which is right.
- Effect: `mw.py base-check`, rule 8.

### R-20261217-3 · 2026-12-17 · Practice: a judge-scored metric is a noisy estimate
- Track: practice
- harvestwright: 2607.05391 https://arxiv.org/abs/2607.05391 tier - 2026-12-17
- Summary: Taking the expectation over a judge's score-token probabilities instead of its top label gives continuous scores and removes ties. On our held-out 30 labelled pairs it removed every tie but did not beat a dedicated decision model (0.933 vs 0.967 accuracy), and rewording the rubric alone moved accuracy by 0.07. Rule for mlwright: treat a judge-scored metric like a seed-dependent one: score repeatedly, report the spread, and hold the rubric text fixed (record it in the manifest) across arms.
- Sources: https://arxiv.org/abs/2607.05391

### R-20261217-2 · 2026-12-17 · Practice: fix each claim's acceptance rule from the paper before the run
- Track: practice
- harvestwright: 2607.02134 https://arxiv.org/abs/2607.02134 tier - 2026-12-17
- Summary: Coding agents replicating scientific ML papers (12 runs, four papers) all reached the completion gate, but independent runs picked different rule types for the same claim (numeric vs structural), and 2 of 39 scalar observations counted as matched although they fell outside the paper's own accuracy class, because the agent's recorded rule was looser. No prompt-only baseline, so the finding is descriptive. Rule for mlwright: each claim carries its own tolerance taken from the paper (reported sd or precision), a kind, and for structural or distributional claims a written rule; each got value links to the run that produced it. `mw.py repro` 0.1.10 reads these per claim.
- Sources: https://arxiv.org/abs/2607.02134

### R-20261217-1 · 2026-12-17 · Practice: evolved-harness gains that only show at pass@k are sampling
- Track: practice
- harvestwright: 2607.12227 https://arxiv.org/abs/2607.12227 tier - 2026-12-17
- Summary: Harness Evolution, Rethought (arXiv:2607.12227, read 2026-12-17). At matched feedback and inference budget, evolving the agent harness did not beat plain parallel sampling on Terminal-Bench, and the evolved harness gained nothing on a held-out split; its edge appeared only at pass@5, so it came from picking among samples, not from a better harness. Rule for verdicts: a gain that shows when choosing the best of several runs but not in a single run counts as sampling, and the comparison baseline is best-of-n at equal compute (rule 6), scored on tasks the search never saw.
- Sources: https://arxiv.org/abs/2607.12227

### R-20261216-1 · 2026-12-16 · Practice: forget and restart in automated search loops
- Track: practice
- harvestwright: 2610.20563 https://arxiv.org/abs/2610.20563 tier - 2026-12-16
- Summary: After a plateau, restarting from only the best candidate, with every session and all history dropped, gave the next 30 proposals 4.5 to 9.2 percent gains against 1.4 to 1.9 percent for continuing, at about half the cost; a team of four that forgets beat parallel agents and a single agent on all four tasks, most of the gain at the first forget. For mlwright: an autoresearch loop that tunes against a metric should reset to the best run after a plateau, and the held-out set stays outside the loop so the reset cannot leak it. chainwright ships the reset as `chain_lanes.py best --reset` (0.26.0).
- Sources: https://arxiv.org/abs/2610.20563

### R-20261214-1 · 2026-12-14 · Build from harvest, prior art and baseline
- Summary: rules from the owner harvest (41 lessons, 36 general), the prior-art scan (name free; neighbours in ai-docs/notes/prior-art.md) and the 10-case bare baseline. Web creation pass owed on the volatile claims. Cost: no new searches.
- Track: practice
- Sources: ai-docs/notes/harvest.md, ai-docs/notes/prior-art.md, ai-docs/notes/baseline.md

### R-20261217-5 · 2026-12-17 · Red Queen Godel Machine: co-evolved evaluators
- Summary: arXiv 2606.26294 co-evolves a grader with the agent, freezing it during a comparison and replacing it only when a challenger agrees better with human grades; beats its fixed-evaluator search baseline at equal search cost but not against best-of-n at matched compute, no seeds. evergreen-test already freezes judges and gates on human-label agreement. New rule worth keeping: when a judge is replaced, rescore the outputs the old judge passed against the human labels (a self-preference check).
- Track: subject
- Sources: https://arxiv.org/abs/2606.26294
- Magnitude: minor
- Applied: none

### R-20261217-4 · 2026-12-17 · Request routing services undermine the reproducibility of open weight LLMs
- Summary: Through OpenRouter, the same open-weight model at temperature 0 gave different labels across 100 runs because requests went to different hosts. Plus prompt stability scoring (doi 10.1017/psrm.2026.10159) and LLM replication practice (doi 10.7910/dvn/8grwur). Rule for run manifests: pin the provider, not just model and temperature, and report a stability score across reruns and prompt paraphrases.
- Track: subject
- Sources: https://doi.org/10.31235/osf.io/sr9hy_v1
- Magnitude: minor
- Applied: none (note from the institutions backfill, technique-harvest candidates/inst-2026-backfill-keepers.json)

### R-20261218-1 · 2026-12-18 · Coding Agents Have Converged: Why the SWE-bench Leaderboard Can No Longer Order Its Top Entries
- Summary: Auditing 254 SWE-bench submissions, exact paired McNemar tests separate none of the 29 adjacent top-thirty pairs on Verified, while scaffold choice alone moves a model by up to 29.8 points, more than the 8.8-point spread of the top thirty. The paper releases a five-step audit (shared outcomes, paired tests, grouping sensitivity). For mlwright: compare two agents with a paired per-instance test on shared items and report tiers, not ranks, when differences are not significant.
- Track: subject
- Sources: https://arxiv.org/abs/2609.17394
- Magnitude: minor
- Applied: none (note from the institutions backfill, technique-harvest candidates/inst-2026-backfill-b1-keepers.json)

### R-20261218-2 · 2026-12-18 · Benchmarking the Benchmarks: A Validity Audit of Tool-Calling Evaluation
- Summary: Across 496 expert-reviewed tasks in BFCL v4, tau2-Bench, LiveMCPBench and MCP-Atlas, evaluators disagreed with humans 18.5% of the time, and 23 reruns of one LiveMCPBench setup ranged 57.9% to 76.8%. Failure modes include brittle state matching, wrong ground truths and LLM-judge rubric drift. For mlwright: before trusting a tool-calling score, rerun the evaluator several times and spot-check a sample of its verdicts against human reading.
- Track: subject
- Sources: https://arxiv.org/abs/2607.02577
- Magnitude: minor
- Applied: none (note from the institutions backfill, technique-harvest candidates/inst-2026-backfill-b1-keepers.json)

### R-20261218-3 · 2026-12-18 · Phantom Gains: Auditing Self-Improvement Against a Measured Null
- Summary: Auditing LoRA self-training on Qwen3-8B against a frozen control run through the same pipeline found seven measurement failures, each of which inverts a reported finding; a single greedy decode manufactured 'capability changes' on an untrained model, largely from inference batching. A per-problem exact test against a pooled baseline under FDR control found nothing on held-out replicates. For mlwright: always push an unchanged model through the identical eval pipeline as a null, and never build per-problem gain/loss ledgers from one greedy decode.
- Track: subject
- Sources: https://arxiv.org/abs/2608.20290
- Magnitude: minor
- Applied: none (note from the institutions backfill, technique-harvest candidates/inst-2026-backfill-b1-keepers.json)

### R-20261218-4 · 2026-12-18 · Inference after coding agents
- Summary: On simulated data with zero true effect, four frontier coding agents asked for a compelling finding reported significant p-values 54-98% of the time. The authors correct this by replaying the agent's analysis on subsamples to estimate how often it would pick that analysis when it looks favorable, giving a selection-adjusted test. For mlwright: flag any agent-run analysis as post-selection, and replay it on subsamples or null data before accepting its p-value.
- Track: subject
- Sources: https://arxiv.org/abs/2611.23174
- Magnitude: minor
- Applied: none (note from the institutions backfill, technique-harvest candidates/inst-2026-backfill-b1-keepers.json)

### R-20261219-1 · 2026-12-19 · Auditing widely used biomolecular benchmarks reveals systematic data inconsistencies
- Summary: Widely used benchmarks contain duplicates and inconsistent labels that inflate scores. For mlwright: audit benchmark integrity (duplicates, leakage) before trusting a compare.
- Track: subject
- Sources: https://doi.org/10.1039/d6sc01799a
- Magnitude: minor
- Applied: none (note from the institutions backfill, technique-harvest candidates/inst-2026-backfill-b2-keepers.json)

### R-20261219-2 · 2026-12-19 · What Are We Measuring? Trivial Baselines and the Observability Ceiling in Video-Based Mind Wandering Detection
- Summary: A decade of mind-wandering detectors barely beat trivial baselines once compared properly. For mlwright: always report a trivial baseline next to the model.
- Track: subject
- Sources: https://arxiv.org/abs/2612.24386
- Magnitude: minor
- Applied: none (note from the institutions backfill, technique-harvest candidates/inst-2026-backfill-b2-keepers.json)

### R-20261220-1 · 2026-12-20 · One Checkpoint, Many Runs: Recipe Cards for Fine-Tuned Models
- Summary: Argues fine-tuning setups should report how often a run of the recipe fails, not one checkpoint's score. For mlwright: report run-failure rate across seeds as part of the adopt/skip verdict.
- Track: subject
- Sources: https://arxiv.org/abs/2610.16825
- Magnitude: minor
- Applied: none (note from the institutions backfill, technique-harvest candidates/inst-2026-backfill-b3-keepers.json)

### R-20261220-2 · 2026-12-20 · tideguard: a decision-aware model-selection harness for data-scarce surveillance forecasting
- Summary: Rolling-origin benchmark with a baseline-first rule and Model Confidence Set selection. For mlwright: baseline-first plus MCS as the model-choice rule for small forecasting data.
- Track: subject
- Sources: https://doi.org/10.5281/zenodo.24245473
- Magnitude: minor
- Applied: none (note from the institutions backfill, technique-harvest candidates/inst-2026-backfill-b3-keepers.json)
