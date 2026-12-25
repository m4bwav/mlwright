# Learnings: mlwright

Related: [RESEARCH.md](RESEARCH.md), [CHANGELOG.md](CHANGELOG.md), [TESTS.md](TESTS.md).

Lessons that shaped [SKILL.md](SKILL.md) and mw.py. Seeded 2026-12-14 from the general lessons of a harvest of one owner's ML notes (ai-docs/notes/harvest.md); owner-specific lessons stay out of this repo. Entry shape: `L-NNN code-name · date · source · lesson · fix`.

- L-001 `same-seed-not-same-weights` · 2026-12-14 · harvest · The same seed does not give the same weights (GPU kernels, dropout). · Judge a rerun by outputs on a fixed held-out set, never by file hash.
- L-002 `noise-floor-first` · 2026-12-14 · harvest · A before/after gap inside the no-change gap is noise. · Rerun the baseline with no change; pass it to compare as --noise-arm.
- L-003 `power-before-paying` · 2026-12-14 · harvest · Runs that cannot detect the smallest useful gain waste money. · Put noise x runs next to min_effect before paying; add runs or cases first.
- L-004 `stop-when-verdict-fixed` · 2026-12-14 · harvest · Extra runs that cannot change the verdict are waste. · Stop and record that no result could move it.
- L-005 `three-seeds-five-near-noise` · 2026-12-14 · harvest · One run per arm cannot separate change from noise. · 3 runs per arm by default, 5 when the result is near the noise margin.
- L-006 `ceiling-narrows-claim` · 2026-12-14 · harvest · A held-out at ceiling on both sides proves nothing about accuracy. · Narrow the claim; say 'no accuracy claim'.
- L-007 `retry-pass-is-fail` · 2026-12-14 · harvest · A case that passes only on retry hid a failure. · Count it as a fail and show the retry cost.
- L-008 `holdout-before-round-one` · 2026-12-14 · harvest · Tuning on the test set biases it upward. · Fix the holdout before round one; run it last; a vanishing win is a skip.
- L-009 `holdout-other-family` · 2026-12-14 · harvest · Sibling data leaks what tuning learned. · Draw the holdout from another source family and name the family.
- L-010 `selection-set-is-not-test` · 2026-12-14 · harvest · Any set used to pick between variants is a selection set. · Call it that; keep a separate untouched holdout.
- L-011 `cases-after-edit` · 2026-12-14 · harvest · Cases written before the edit they test are in-sample. · Write one case after the edit or keep a holdout.
- L-012 `feature-leaks-target` · 2026-12-14 · harvest · A feature folding in the row's own target inflated the score (+0.36 vs +0.17). · Audit features for target derivation before trusting a metric.
- L-013 `holdout-through-built-code` · 2026-12-14 · harvest · A prototype's held-out number is not the shipped code's. · Measure the held-out by calling the built code, before writing docs.
- L-014 `control-arm-always` · 2026-12-14 · harvest · A sweep looked flat because the control already looked right. · Always run the zero/control arm.
- L-015 `judge-the-served-model` · 2026-12-14 · harvest · Results on one model variant did not carry to another. · Evaluate on the model that will be used; take its id from what answered.
- L-016 `perplexity-needs-same-window` · 2026-12-14 · harvest · Window length alone moved perplexity from 800 to 185. · Compare perplexity only at the same tokens, window, stride and tokenizer.
- L-017 `name-the-metric-formula` · 2026-12-14 · harvest · Two people's 'Laplacian variance' gave 56.8 vs 216.9. · Write the exact formula (kernel, dtype, crop); prefer kernel-free cross-checks.
- L-018 `baseline-is-a-run` · 2026-12-14 · harvest · A baseline note is often a prediction. · Actually run the no-change arm.
- L-019 `prove-the-checker` · 2026-12-14 · harvest · An A/B can measure its own harness. · Prove each checker on a known-good copy first; re-check 0% arms by hand.
- L-020 `treatment-reached-arm` · 2026-12-14 · harvest · A contaminated control voids the comparison. · Check the treatment reached the treated arm only.
- L-021 `grade-on-evidence` · 2026-12-14 · harvest · Wording is not evidence. · Grade on files, values and exit codes.
- L-022 `non-discriminating-checks` · 2026-12-14 · harvest · A verdict resting on checks that pass without treatment is hollow. · Split checks into discriminating, non-discriminating, broken, flaky.
- L-023 `uncalibrated-judge-is-review` · 2026-12-14 · harvest · An LLM judge's fail is not yet a fail. · Mark it review until the judge is calibrated against humans; record model and kappa.
- L-024 `judge-needs-reference` · 2026-12-14 · harvest · A judge with nothing to compare drifts. · Give each judged case a short reference answer.
- L-025 `blind-pairwise` · 2026-12-14 · harvest · Graders that cannot separate arms may be biased by labels. · Blind A/B with seeded order and the key in a separate file.
- L-026 `independent-rerun` · 2026-12-14 · harvest · A fresh agent caught a regression the builder showed as a gain. · A non-builder reruns the held-out; 5% relative tolerance, integers exact.
- L-027 `pin-both-revisions` · 2026-12-14 · harvest · A half-edited tree is not 'before'. · Record git HEAD for both sides; reject the same sha twice.
- L-028 `freeze-scoring-key` · 2026-12-14 · harvest · Labels edited after seeing scores make scores optimistic. · Hash the scoring key before the first scored run.
- L-029 `manifest-per-run` · 2026-12-14 · harvest · Numbers without commit, config hash and seed cannot be rerun. · mw.py manifest write for every run.
- L-030 `spec-before-run` · 2026-12-14 · harvest · Questions drift after results arrive. · mw.py new + lock before the first run.
- L-031 `pin-upstream-sha` · 2026-12-14 · harvest · Upstream repos move under a reproduction. · Pin upstream at a full SHA; edit only in copies.
- L-032 `numbers-on-disk` · 2026-12-14 · harvest · A verdict number not in a file cannot be checked. · Save raw outputs; every verdict number appears in a manifest.
- L-033 `decisions-with-change-evidence` · 2026-12-14 · harvest · Decisions get relitigated without their reason. · Log each with the evidence that would change course.
- L-034 `graded-verdicts` · 2026-12-14 · harvest · Rounding a partial win up overclaims. · adopt / adopt-partly / skip with the numbers.
- L-035 `new-run-new-name` · 2026-12-14 · harvest · A trainer silently resumed an old run with the same name. · Every run gets a new id or folder; mw.py refuses to overwrite.
- L-036 `licences-carry-through` · 2026-12-14 · harvest · Non-commercial data or base-model clauses carry into the model. · Record base model and data licences.
- L-037 `zero-is-the-harness` · 2026-12-25 · harvest · Five public classifier adapters scored 0.000 in a new test although their cards say 0.78 to 0.96: they answer with a space token before the digit, and the test read only the first token. · A score of 0 or chance means read ten raw answers first; reproduce one published number before comparing anything.
- L-038 `reference-against-itself` · 2026-12-25 · harvest · A model was scored by how many of a reference model's tokens it would also pick. The reference came from `generate()`, which applied the base's own repetition penalty of 1.1 (generation_config.json); the comparison was a plain argmax. The reference agreed with itself on 0.90 only, and every model compared with it was marked down. A second tester found it. · Score the reference against itself first: anything under 1.0 is the harness. Set the sampling options yourself in every `generate()` call.
