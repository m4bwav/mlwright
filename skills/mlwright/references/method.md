# Method notes: mlwright

Loaded on demand. The model knows most of this; it is here as a checklist so nothing is skipped.

## Framing
- Is this ML at all? If a rule or a lookup gets the target, ship the rule.
- The dumb baseline to beat: majority class, last value, linear model, the current system.
- Metric from the cost of errors: precision/recall at a threshold or PR-AUC for rare positives; never accuracy alone on imbalanced data.

## Leakage audit (Kapoor & Narayanan, 2023, eight types, condensed)
1. No clean train/test split (preprocessing or feature selection fit on all data).
2. Duplicates or near-duplicates across splits (exact rows, normalised text). Use datawright `dedupe`.
3. Features that encode the target (derived from it, recorded after it).
4. Temporal leakage: test rows earlier than training rows. Split by time (datawright `split`).
5. Group leakage: the same user, patient or source on both sides. Split by group key.
6. Sampling bias between train and the population the model will see.
7. Illegitimate features not available at prediction time.
8. Test set used during model selection (it is then a selection set, and spent).

## Holdout
- Fixed before round one, drawn from another source family, used once at the end. If it was used to choose, it is spent: report its number as optimistic and draw a fresh one.

## Seeds and statistics
- 3 seeds per arm minimum, 5 near the noise floor; same seeds across arms so the test is paired.
- Noise floor: rerun the baseline with no change (`--noise-arm`). A gap inside it is noise.
- Bootstrap 95% percentile CI on the mean (or paired difference); seeded so numbers repeat.
- Sign-flip permutation test on paired differences: exact up to 16 pairs. The smallest two-sided p with n pairs is 2/2^n (n=3: 0.25, n=5: 0.0625, n=6: 0.031).
- min_effect: the smallest gain worth acting on, set in the spec before the run.

## Model card and datasheet (by hand, from manifests)
Intended use and out-of-scope use; training and evaluation data with hashes and licences; metrics with intervals and n per slice; known failure slices; the manifest ids behind each number. Reporting checklists: NeurIPS paper checklist, REFORMS.

## Decision log (by hand)
One line per decision: date, decision, the verdict and numbers behind it, manifest ids, and the evidence that would change course.

## LLM-as-judge
Calibrate the judge against human labels (record judge model and kappa) before counting its fails; give each case a reference answer; blind pairwise with seeded order when arms are close.
