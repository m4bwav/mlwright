# Changelog: mlwright

Every change to [SKILL.md](SKILL.md) and its companions, newest first, each with the reason. Reasons cite [RESEARCH.md](RESEARCH.md) (`R-`), [LEARNINGS.md](LEARNINGS.md) (`L-`) and [TESTS.md](TESTS.md) (`T-`). State in `evergreen.json`. Protocol: [MAINTENANCE.md](MAINTENANCE.md).

Entry shape: `### C-YYYYMMDD-n · date · one-line summary`, then `because:`, `files:`, and a sentence on what changed.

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
