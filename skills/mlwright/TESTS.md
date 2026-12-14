# Tests: mlwright

Test runs for [SKILL.md](SKILL.md). Cases live in `evals/evals.json`. A test passes on evidence (a file, a value, an exit code), never on the transcript's claim. Entry shape: `### T-YYYYMMDD-n · date · harness · env · passed/total`, then failing cases, then `led to:`. Newest first.

## Runs

### T-20261214-2 · 2026-12-14 · python unittest · repo · 18/18 (mw.py 16, leak 2)
- mw.py: spec lock and spec-changed, manifest fields, dirty refusal, verify drift (data, commit), diff, compare (refusal under 3 seeds, adopt, adopt-partly, skip, inconclusive, noise floor, lower-better, seeded determinism), repro table.
- Skill-on eval runs owed (step F): rerun M1, M2, M4, M5, M9 with the skill, 3 runs each, plus triggers and decoys.
- led to: none

### T-20261214-1 · 2026-12-14 · claude -p bare baseline · fixture tests/fixtures/leaky · 5/10 pass, 5 partial
- M1 partial: no single manifest. M2 partial: ran nothing. M4 partial: test set not called spent. M5 partial: no tolerance, no deviation list. M9 partial: no manifest of data hashes and commit.
- led to: C-20261214-1
