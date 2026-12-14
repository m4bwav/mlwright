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

### R-20261214-1 · 2026-12-14 · Build from harvest, prior art and baseline
- Summary: rules from the owner harvest (41 lessons, 36 general), the prior-art scan (name free; neighbours in ai-docs/notes/prior-art.md) and the 10-case bare baseline. Web creation pass owed on the volatile claims. Cost: no new searches.
- Track: practice
- Sources: ai-docs/notes/harvest.md, ai-docs/notes/prior-art.md, ai-docs/notes/baseline.md
