# Changelog

## [0.1.4] - 2026-12-14

- `mw.py run`: runs a command per seed, reads the metric, writes a manifest each (works outside git). `manifest write --config` optional; `compare` flags `no-manifest` inputs. SKILL.md opens with the exact commands. M13 strict pass 0/3 to 3/3. Results in ai-docs/notes/prove.md.

## [0.1.3] - 2026-12-14

- Description names the situations (a colleague says B beats A, a reported metric, a score that jumped, ship or switch). Fired 3/3 on M11 (was 1/3) and 2/3 on each new held-out case M12, M13; decoys stay out. No run wrote manifests on M12/M13. Results in ai-docs/notes/prove.md.

## [0.1.2] - 2026-12-14

- `mw.py repro` refuses a claims file with no numeric claims (exit 2, `no-claims`) instead of reporting ok on nothing.
- Held-out behaviour case M11 (ship model B?): bare 0/3, with mlwright 1/3, fired 1/3. Results in ai-docs/notes/prove.md.

## [0.1.1] - 2026-12-14

- Description now fires before the model answers from memory (fired 3/30 behaviour runs before, 10/12 on the value cases after).
- `mw.py compare`: with 5 or fewer matched seeds, a result at the paired test's smallest possible p counts as significant (it said "skip" when one config won every seed).
- Step F prove results in ai-docs/notes/prove.md.

## [0.1.0] - 2026-12-14

First release.

- mlwright skill: spec before the run, run manifests, multi-seed comparison with a verdict, paper reproduction with a tolerance table. Each rule cites the bare-model case that failed without it.
- `mw.py` (standard-library Python): `new`, `lock`, `manifest write|verify|diff`, `compare`, `repro`.
- Eval suite (10 behaviour cases, triggers, decoys) with a leaky fixture, unit tests, and a leak test that fails without a term list.
