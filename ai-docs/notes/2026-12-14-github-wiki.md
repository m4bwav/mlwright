# GitHub wiki (2026-12-14, mlwright 0.1.4; updated 2027-01-01 to 0.1.15)

The script and its saved output are those of 0.1.15, with cases for `curve`, `base-check`, the early stop, `variance-up`, seed lists and claim rules, and the noise arm. Inaccuracy 1 below is fixed in the README.

Wiki: https://github.com/m4bwav/mlwright/wiki (commit 1e68b97, branch master). Made with the wikiwright skill; the first Home page was saved by the owner, these pages replaced it with a fast-forward push.

## Pages

Home, Getting-Started, Mw-Py-Reference, Recipes, FAQ, Versions, Development, _Sidebar, _Footer. Pages naming the version: Home, Getting-Started, Versions, Development (test count), _Footer.

## How the examples were verified

No registry: the plugin installs from GitHub, so the examples ran against `mw.py` taken from tag v0.1.4 (`git show v0.1.4:skills/mlwright/scripts/mw.py`) in an empty scratch folder outside git, with the toy `2026-12-14-wiki-verify-train.py` (renamed `train.py` there). Script: `2026-12-14-wiki-verify.sh`; output: `2026-12-14-wiki-verify.out.txt`. `wikiwright.py outputs` 7/7 found; `check` 0 errors; `live` 7 pages ok. The Recipes noise-arm example was run separately (noise_floor 0.0001, verdict adopt) and is not in the script. Not tested: runs inside a git repository (dirty-tree, commit pinning), `--data`, `name=value` metric output. Unit tests: 24 pass.

## Facts the README lacks

- `lock` refuses an empty spec (`spec-incomplete`, exit 2) until hypothesis, baseline, changed_variable, controls, metrics and holdout.path are filled.
- `run` reads the last JSON line holding the metric, else the last `name=value` or `name: value`; refusals no-command, no-seed-slot, bad-seeds, run-failed, no-metric.
- With 5 seeds the smallest exact paired p is 0.0625 (`low-power` warning), and the verdict can still be adopt.
- `manifest verify` reports `no-commit` as an error for runs written outside git.

## Inaccuracies in shipped docs

1. README Quick start runs `mw.py lock` straight after `mw.py new`; that fails with `spec-incomplete` until the spec is filled. Fix in the next release.

## Update procedure

Pull the wiki, read CHANGELOG since 0.1.4, rerun the script against the new tag's mw.py, `wikiwright.py diffout` the old and new outputs, fix the pages that name the version, then check, outputs, push, live.
