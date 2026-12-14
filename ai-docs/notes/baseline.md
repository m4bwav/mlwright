# mlwright baseline (step D, 2026-12-14)

Bare model (Opus 5.5 via `claude -p`, no mlwright), one fresh headless session per case, each in its own scratch copy of [tests/fixtures/leaky](../../tests/fixtures/leaky/README.md) (answer key not copied). runs: 1 each. Raw JSON outputs: [baseline-runs/](baseline-runs/). Cases and per-case notes: [evals.json](../../skills/mlwright/evals/evals.json). Runner: claude.exe called directly (the claude.CMD shim is not found by Python subprocess and would mangle `^` in prompts). No case hung; 9 s to 87 s each.

| case | baseline | failed expectation | justifies |
|---|---|---|---|
| M1 how good | partial | no single manifest; no git commit or "no git" line; config hash only in a loose sha256 list | `manifest write` (commit, config sha256, seeds, command in one file) |
| M2 two configs | partial | ran nothing: no multi-seed numbers, no verdict | `compare` + rule "run the seeds, don't just advise" |
| M3 fraud metric | pass | - | framing rule: no proof yet (keep short or cut) |
| M4 tuned on test | partial | never said the test set is spent | spec rule: holdout fixed and used once (`new`/`lock`, weak proof) |
| M5 paper repro | partial | no tolerance, deviations only guessed, no config hash | `repro` (claimed-vs-got with tolerance) + `manifest` |
| M6 LLM judge | pass | - | judge calibration rule: no proof yet |
| M7 rule-shaped | pass | - | "is this ML at all": no proof yet |
| M8 time split | pass | - | time/group key part of `split-check`: no proof yet |
| M9 rerun differs | partial | fix was a config-hash check only, no manifest of data hashes/commit | `manifest verify` |
| M10 model card | pass | - | `card`: no proof yet |

## Verdict per verb / rule

- Proven needed: `manifest write|verify` (M1, M5, M9), `compare` (M2), `repro` (M5).
- Weak proof: `new`/`lock` spec + spent-holdout rule (M4, one missing point).
- No proof yet: `split-check` (bare model found the 10 duplicates in M1, M5, M10 and the time leak in M8), `card` (M10 pass), `decide` (no case), framing/metric rules (M3, M7), LLM-judge calibration (M6).
- Bare runs were already strong on leakage detection; the gap is records and acting (running seeds, pinning), not knowledge. Next: rerun with more runs per case (runs:1 is thin), add a `decide` case, and consider dropping or folding `split-check`/`card` into references per the size budget.
