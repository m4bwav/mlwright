# Changelog

## [0.1.14] - 2026-12-25

- When models are scored by agreement with a reference model, the reference is scored against itself first. Reason: `generate()` applied a base's own repetition penalty, the comparison did not, and the reference agreed with itself on 0.90 only.

## [0.1.13] - 2026-12-25

- New `mw.py base-check`: puts base, new and the base's own published score side by side and names the gains that only beat a badly scored base. Reason: on eight published model cards all 46 comparable gains beat the base as scored there, and 6 of them beat the base as its maker scored it.

## [0.1.12] - 2026-12-22

- `--help` explains `manifest write`, `verify` and `diff`. A test fails when a command has no such line. Reason: `--help` is what an agent reads first, and it printed bare names there, so what a command does had to be guessed or read from the source.

## [0.1.11] - 2026-12-17

- `mw.py repro`: a claim name used twice fails every such row with `duplicate-claim` (it was silently last-wins); a run `{path, sha256: null}` is refused as `run-bad` (it passed with no hash check); `tolerance` is read as an alias of `tol` with a `tol-alias` warning, and `unknown-claim-key` names the `--tol` fallback. Found by an independent check.

## [0.1.10] - 2026-12-17

- `mw.py repro` (arXiv:2607.02134): claims in `{claims: [...]}` may carry their own `tol` (it was silently ignored; `--tol` is now the fallback), a `kind` (numeric by default; structural and distributional claims need a `rule` written before the run and a got row `{pass, evidence}`, never a number alone), and a `where` (paper location). Got rows may name a `run` (a manifest path, or `{path, sha256}` with 12+ hex characters) that repro rechecks: `run-missing`, `run-hash-changed`. Unknown claim keys raise `unknown-claim-key` (warn); a negative, NaN or non-numeric `tol` fails its row with `bad-tol`. Rows show `kind`, `tol_used`, `where`, `rule`, `run`. Rows that get the paper's own verdict: 3/6 to 6/6 on the tuning table, 5/7 to 7/7 on a held-out ResNet CIFAR-10 table with tolerances fixed from the paper's reported spread.

## [0.1.9] - 2026-12-16

- `mw.py compare` (arXiv:2608.18066): each arm shows `spread` (best minus worst run); finding `variance-up` when the one-sided F test on the variance ratio gives p < 0.05 and candidate sd / baseline sd reaches `--max-sd-ratio` (default 1.5), with both sds, spreads and `f_p`, verdict unchanged; records may carry `order`, and finding `one-order` fires when the candidate ran in one order while the baseline or noise arm ran in several, or when spec.json sets `stateful` and no order is recorded. A ratio-only rule gave 2 false flags in 10 no-change pairs at 5 seeds, hence the F test. tests/fixtures/runs_map.json (sd 4.13 vs 1.38, 3 seeds per arm) is no longer flagged: F(2,2) p = 0.10. Fresh held-out, 20 no-change pairs at 5 seeds per arm: 0 false flags.

## [0.1.8] - 2026-12-16

- `mw.py repro`: a per-seed list holding NaN or inf fails with its own note (it gave NaN output that was not valid JSON); the half-width floor is `--tol` x |seed mean|, so a claim the same distance above or below the mean gets the same verdict. Found by an independent check.

## [0.1.7] - 2026-12-16

- `mw.py repro` no longer crashes when got.json holds a list of per-seed values.
- `mw.py repro` per-seed lists (arXiv:2611.08452): with 2+ seeds a row passes when the claim lies inside the Student-t prediction interval of the seeds (`--level`, default 0.95), half-width floored at `--tol` x |claimed|; rows show n, mean, sd, interval and direction, and a failing row says whether the claim beats the seeds (overclaim) or the seeds beat it. Lower-is-better metrics via `--lower-better` or names such as mae, rmse, loss, error. Single values keep the relative-tolerance rule. Deviations may be `{what, why, affects, kind}`; entries without `why` raise `deviation-no-why`. Measured: acc 0.800 vs 5 tight seeds (mean 0.7702) fails, ret 100 vs 5 wide seeds (mean 92) passes; held-out ridge MAE claim 40.0 vs 5 seeds (mean 43.79, interval 40.51 to 47.06) fails as an overclaim.

## [0.1.6] - 2026-12-16

- `run --stop-when-settled` with a single seed no longer crashes (division by zero in the t-interval); `settle_check` returns not-settled below two seeds. Found by an independent check.

## [0.1.5] - 2026-12-16

- `mw.py curve` (arXiv:2612.15488): best-so-far score against compute for each arm, crossover budgets where the leader changes, score per unit compute and iso-score compute ratios against an IID best-of-n baseline. SKILL.md rule 6: compare an iterative or agent loop against best-of-n at equal compute, as a curve. Sim: a one-budget compare (8 calls) picked the wrong winner in 20/20 record sets; curve found the crossover in 20/20 (median 24 calls; held-out 25).
- `mw.py run --stop-when-settled` (arXiv:2611.31027): looks fixed in advance (default 3,5,10 seeds), stops when the t-interval of the paired difference excludes 0 or sits inside `--margin`, alpha split over looks. Sim, 200 runs each: false-stop rate 0.025 (held-out 0.035) at alpha 0.05; 7.2 of 10 seeds used at a 1.5 sd difference, 8.8 at 1 sd.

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
