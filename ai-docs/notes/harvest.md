# mlwright harvest (step A, 2026-12-14)

Lessons from existing notes that fit mlwright's scope: ML method, not training mechanics. 41 lessons: splits/leakage 6, seeds/stats 7, eval design 9, LLM-judge 5, manifests/repro 7, decisions 4, tooling/env 3. 36 are [general] and 5 are [mark]. The [mark] items go to a private sidecar, not the public plugin.

Abbreviations: HW = ../harvestwright, METHOD = HW/skills/harvestwright/references/method.md, TW = ../trainwright/skills/trainwright/LEARNINGS.md, EG = ../evergreen, SRF = ../technique-harvest/ai-docs/sources/repo/samynhn-research-framework.md.

## Splits and leakage
- Set a held-out case aside before tuning and run it last. A win that disappears on held-out is a skip, and you record the numbers. METHOD "Held-out case" [general]
- Take held-out data from a different source family (author, pack, generator, seed range) than the tuning data, because siblings leak what tuning learned. Name the family. METHOD (earshot-family-split) [general]
- A selection set is any input used to pick between rounds or variants, even when people call it a test set. Choosing the best of several on it biases the score upward. Fix the holdout before round one and don't look at it while choosing. METHOD "Selection set" [general]
- When cases were written before the edit they were meant to test, a pass on them is in-sample. Write at least one case after the edit or keep a holdout. EG/skills/evergreen-worth/SKILL.md (cases predate edit) [general]
- A feature can leak its target. A Spearman of +0.36 came from a variant that folded in the row's own value, and the honest feature scored +0.17. HW/LEARNINGS.md L-074 [general]
- Measure the held-out by calling the code you built, not the scratch prototype, and do it before writing the docs. HW/LEARNINGS.md L-074 `held-out-through-built-code` [general]

## Seeds and statistics
- The same seed does not give the same weights, because GPU kernels and caption dropout are nondeterministic (cosine 0.96, loss 0.010 vs 0.023). Judge a rerun by its outputs on a fixed held-out sheet, never by file hash. TW L-015 [general]
- Noise floor: rebuild a stochastic artifact once with no change and measure the same metric twice. A before/after gap inside that no-change gap is noise. METHOD "Noise floor" [general]
- Do a power check before paying for runs. Put the noise floor at cases x runs next to the headroom over the baseline and the smallest gain worth acting on. If it can't detect that gain, use the cheapest lever: more runs or more cases. EG/skills/evergreen-worth/SKILL.md (--power) [general]
- Add runs only while the outcome can still change. When no possible result of extra runs moves the verdict, stop and record that. EG evergreen-worth SKILL.md (stable yes) [general]
- Use three runs per arm as the default for A/B work, and five when a result lands inside the noise margin. EG evergreen-test and evergreen-worth SKILL.md [general]
- A held-out can show the gain was already at the ceiling (15/15 both sides). In that case, narrow the claim to what was actually shown and state "no accuracy claim". HW/LEARNINGS.md L-041 [general]
- A case that passes only on retry counts as a fail, and retries show up in the cost. METHOD "Serving identity" [general]

## Eval design
- Always include the zero/control arm, such as strength 0 against the base. A sweep can look flat because the control already looked right. TW L-008 [general]
- Judge and train on the model that will actually be used. A LoRA trained on a base barely showed on its turbo variant. TW L-007 [general]
- Perplexity is only comparable with the same tokens, window, stride and tokenizer. Window length alone moved one model from 800 to 185. TW L-017 [general]
- Name the exact metric formula (kernel, grayscale, dtype, crop). Two people computing "Laplacian variance" got 56.8 vs 216.9 on the same image. Prefer kernel-free metrics for cross-checks. HW/LEARNINGS.md L-044 [general]
- A baseline note is usually a prediction, not a run. Actually run the no-change arm. EG/LEARNINGS.md L-029 [general]
- An A/B can end up measuring its own harness. Prove each checker on a known-correct copy, the real output and the untouched fixture before any paid run. Re-check an arm that scores 0% by hand. EG/LEARNINGS.md L-030 [general]
- Check that the treatment actually reached the treated arm and not the control (the skill fired in the with-arm, and did not fire in the without-arm, which would mean a contaminated baseline). EG evergreen-worth SKILL.md [general]
- Grade outcomes on evidence outside the model's reply (files, values, exit codes), never on its wording. EG/skills/evergreen-test/SKILL.md [general]
- Per-assertion read: split checks into discriminating, non-discriminating (pass without treatment), broken (fail both), harmful and flaky. A KEEP verdict that rests on non-discriminating checks is hollow. EG evergreen-worth SKILL.md (worth-assert) [general]

## LLM-as-judge
- An llm-graded case that fails counts as "review", not as a failure, until that judge has been calibrated against humans. Record the judge model and its kappa. EG/skills/evergreen-test/SKILL.md [general]
- Give every judged case a short reference answer so the judge is comparing against something. EG evergreen-test SKILL.md [general]
- When graders can't separate two arms, run a blind pairwise comparison: label outputs A and B, draw their order from a seed, redact names, and keep the key in a separate file. EG evergreen-worth SKILL.md (worth-blind) [general]
- A rule can be implemented exactly as written and still pass bad work. Ask the verifier for a practitioner's judgement next to rule agreement. In one harvest, 3 of 4 real faults showed only there. METHOD "Craft judgement" [general]
- Independent check: a fresh agent that did not build the thing reruns the held-out with its own command. A mismatch it reproduces twice blocks adoption. Tolerance is 5% relative, and integers must match exactly. Record rates as decimals. METHOD "Independent check", HW/LEARNINGS.md L-042, L-051 (fresh agent caught a regression the builder showed as a gain) [general]

## Manifests and reproducibility
- Pin revisions: record `git rev-parse HEAD` for the before and after sides. Reject the same sha on both sides. Run "before" on the code as it was, not a half-edited tree. METHOD "Pinned revisions", SRF [general]
- Freeze the scoring key: save labels, vocabulary, expected outputs or rubric before the first scored run and record its sha256. Count entries added after a score was seen, and mark scores on inputs seen during that editing as optimistic. METHOD "Frozen scoring key" [general]
- Run manifest per run: schema_version, ids, full git commit, config path + sha256, command, seeds, env, status. SRF [general]
- Write an experiment spec before the run, one folder per question: hypothesis, baseline, changed variable, controls, metrics. SRF [general]
- Pin upstream code read-only at a full SHA, and make edits only in separate copies or worktrees. SRF [general]
- Serving identity: take the model id from whatever answered (response, server log), not from the config. A different model on the two sides voids the comparison. METHOD "Serving identity" [general]
- Numeric provenance: every number in a verdict must appear in a measurement or raw output file, so save raw outputs to disk. Hash-lock the built files after review so later edits make the review stale. METHOD "Numeric provenance", "Independent check" (hw.py claims, lock) [general]

## Decisions
- Keep a directions log of cross-experiment decisions, each with "evidence that would justify changing course". SRF [general]
- Verdicts are graded (adopt, adopt-partly, skip) and come with their numbers. A partial win gets the narrower claim, not a rounded-up one. HW/LEARNINGS.md L-041, SRF verdict [general]
- A useful finding ends in a reusable change or a recorded gap, never as a chat-only remark. memory/harvest-findings-must-land.md [mark]
- Mark wants tests, GPU A/Bs and eval renders run without asking. Ask only about a disk-floor break, security, legal, or many GPU hours. memory/tests-always-allowed.md [mark]

## Tooling and environment
- Every run gets a new name or output folder. A trainer silently resumed an old run that had the same name. TW L-001, L-002 [general]
- Record the licences of the base model and the data, because no-train/non-commercial clauses carry through into the model. TW L-013 [general]
- The owner's GPU host, queue and memory budgets are machine facts: they live in the labwright/trainwright private overlays and the user vault, not here. [mark, sidecar]

## Sidecar candidates (keep out of the public repo)
- Hostnames, LAN IPs, GPU model and VRAM, tool install paths (ai-toolkit and venv locations): ENVIRONMENTS.md, labwright private overlay.
- Mark's run-without-asking and findings-must-land preferences: memory files above.
- Concrete dataset and project names from harvest notes (parcelwright tracts, sprite packs) should become generic examples in public text.

## Not read
- Transcripts (skipped on purpose). datawright/labwright LEARNINGS had nothing on method beyond labwright host scheduling. Vault notes were only grepped.
