# Changelog

## [0.1.1] - 2026-12-14

- Description now fires before the model answers from memory (fired 3/30 behaviour runs before, 10/12 on the value cases after).
- `mw.py compare`: with 5 or fewer matched seeds, a result at the paired test's smallest possible p counts as significant (it said "skip" when one config won every seed).
- Step F prove results in ai-docs/notes/prove.md.

## [0.1.0] - 2026-12-14

First release.

- mlwright skill: spec before the run, run manifests, multi-seed comparison with a verdict, paper reproduction with a tolerance table. Each rule cites the bare-model case that failed without it.
- `mw.py` (standard-library Python): `new`, `lock`, `manifest write|verify|diff`, `compare`, `repro`.
- Eval suite (10 behaviour cases, triggers, decoys) with a leaky fixture, unit tests, and a leak test that fails without a term list.
