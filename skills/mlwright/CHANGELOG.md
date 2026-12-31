# Changelog: mlwright

Every change to [SKILL.md](SKILL.md) and its companions, newest first, each with the reason. Reasons cite [RESEARCH.md](RESEARCH.md) (`R-`), [LEARNINGS.md](LEARNINGS.md) (`L-`) and [TESTS.md](TESTS.md) (`T-`). State in `evergreen.json`. Protocol: [MAINTENANCE.md](MAINTENANCE.md).

Entry shape: `### C-YYYYMMDD-n · date · one-line summary`, then `because:`, `files:`, and a sentence on what changed.

### C-20261231-1 · 2026-12-31 · the wish for papers is in a form that is read
- because: harvestwright reads `kind: papers` with `match` and `arxiv`; no command read the old `kind: arxiv` with a `query`, so no paper scan ever looked for this plugin.
- files: harvest.json, version files
- Same subjects and categories as before.

### C-20261225-2 · 2026-12-25 · score the reference against itself
- because: L-038.
- files: SKILL.md (Rules), LEARNINGS.md
- Rule 8 also covers scores by agreement with a reference model.

### C-20261225-1 · 2026-12-25 · base-check: is the base in a gain table scored fairly?
- because: R-20261225-1, L-037; no command or rule looked at the base's side of a claimed gain.
- files: scripts/mw.py, SKILL.md (Rules), RESEARCH.md, LEARNINGS.md, tests/test_mw.py, README.md
- `mw.py base-check` sets base, new and the base's published score side by side: `base-at-floor`, `win-below-published`, `weak-base`, `no-published`.

### C-20261217-2 · 2026-12-17 · repro refuses duplicate claims and null run hashes
- because: independent check of C-20261217-1 (duplicates were last-wins, a null sha256 skipped the hash check, `tolerance` fell back to --tol with only a vague warning).
- files: scripts/mw.py, tests/test_mw.py
- `duplicate-claim`, `run-bad` for a null sha256, `tolerance` alias with `tol-alias`.

### C-20261217-1 · 2026-12-17 · repro takes per-claim acceptance rules (paper harvest)
- because: arXiv:2607.02134 (R-20261217-2: self-chosen acceptance rules drift between runs and passed results outside the paper's accuracy class); a per-claim `tol` was silently ignored.
- files: scripts/mw.py, SKILL.md, RESEARCH.md, tests/test_mw.py
- per-claim `tol`, `kind` (numeric, structural, distributional with a `rule`), `where`; got rows may name a `run` whose hash is rechecked; unknown claim keys warn.

### C-20261216-3 · 2026-12-16 · compare flags a candidate whose seeds swing wider (paper harvest)
- because: arXiv:2608.18066 (a method can tie on the mean while its per-seed sd triples; stateful methods also depend on task order); compare printed sd without saying so.
- files: scripts/mw.py, SKILL.md, tests/test_mw.py, tests/fixtures/runs_map.json
- per-arm `spread`, findings `variance-up` (one-sided F test p < 0.05 plus `--max-sd-ratio` floor, default 1.5) and `one-order`; neither changes the verdict.

### C-20261216-2 · 2026-12-16 · repro per-seed prediction interval (paper harvest)
- because: arXiv:2611.08452 (a claim is compatible with a rerun when it lies in the seeds' prediction interval, not within a fixed tolerance of the mean); baseline case M5 (no tolerance reasoning); `repro` crashed on per-seed lists.
- files: scripts/mw.py, SKILL.md, tests/test_mw.py
- `repro` takes per-seed lists, Student-t prediction interval with `--tol` as the floor, lower-is-better aware; structured deviations warn without `why`.

### C-20261216-1 · 2026-12-16 · curve verb and stop-when-settled (paper harvest)
- because: arXiv:2612.15488 (loop gains flip with budget) and arXiv:2611.31027 (agents run every seed when an interim look would settle it).
- files: SKILL.md (rules 6, 7), scripts/mw.py (curve, run --stop-when-settled), tests/test_mw.py.
Two new measurements, each with unit tests and a seeded simulation (numbers in the top-level CHANGELOG).

### C-20261214-5 · 2026-12-14 · description names user situations
- because: held-out M11 fired 1/3 on 0.1.2 (ai-docs/notes/prove.md).
- files: SKILL.md (description), evals/evals.json (M12, M13).
Description lists concrete situations and says to load before answering from memory. Fired M11 3/3, M12 2/3, M13 2/3; decoys 0/3.

### C-20261214-4 · 2026-12-14 · repro refuses empty claims; held-out case M11
- because: step F prove, M5 r1 (ai-docs/notes/prove.md): the agent wrote claims.json in a shape repro read as empty, and repro reported ok while comparing nothing. The description was also tuned on the cases that measured it, so a held-out case was needed
- files: scripts/mw.py (cmd_repro), tests/test_mw.py (test_empty_claims_refused, test_unparseable_claims_refused), evals/evals.json (M11-ship-b)
- `repro` now exits 2 with code `no-claims` and a hint naming the accepted shapes when the claims file has no numeric claims. M11 held-out: bare 0/3, with skill 1/3 (fired 1/3); no description change made from it.

### C-20261214-3 · 2026-12-14 · compare: adopt when the paired test is at its smallest possible p
- because: step F prove, M2 with the skill (ai-docs/notes/prove.md): 5 matched seeds, config A won all 5, CI +0.025 to +0.037, but `compare` said "skip, no detectable gain" because 5 pairs cannot give p below 0.0625; all 3 runs overrode it by hand
- files: scripts/mw.py (compare verdict), tests/test_mw.py (test_five_seeds_all_win_adopts)
- With 5 or fewer pairs a result at the test's floor p now counts as significant; the low-power finding still prints.

### C-20261214-2 · 2026-12-14 · Description: fire before answering from memory
- because: step F prove: with the 0.1.0 description the skill fired in 3 of 30 behaviour runs (M1 only); M2, M4, M5, M9 answered from model knowledge and failed like bare. New description fired 10 of 12 on those four
- files: SKILL.md (description)
- Leads with "Load before answering whether an ML model, run or result can be trusted, even when you could answer from memory" and adds 'should I switch' and 'set up an experiment'.

### C-20261214-1 · 2026-12-14 · Build 0.1.0
- because: bare baseline cases M1, M2, M4, M5, M9 (ai-docs/notes/baseline.md); harvest lessons L-001 to L-030
- files: SKILL.md (all), scripts/mw.py (new, lock, manifest write/verify/diff, compare, repro), references/method.md, tests/
- Hub skill and script built from the design; split-check, card and decide left out because their bare cases passed.
