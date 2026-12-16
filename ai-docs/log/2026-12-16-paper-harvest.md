# 2026-12-16 paper harvest: curve and stop-when-settled (0.1.5)

- Sources: arXiv:2612.15488 (On the Science of Autonomous Research) and arXiv:2611.31027 (ComputeWise). Written from notes, no code copied.
- `mw.py curve`: per-seed cumulative compute (records cumulated in step order), mean best-so-far per budget, leader per budget, crossovers, iso-score compute ratios at the 25/50/75% quantiles of pooled final scores. When the baseline never reaches a target, its whole budget is used and the ratio is marked `lower_bound`.
- `mw.py run --stop-when-settled`: looks fixed in advance (default 3,5,10; the full count is always the last look), two-sided t-interval of paired differences at alpha/number_of_looks (Bonferroni). Stops `differs` (interval excludes 0) or `equivalent` (interval inside +-margin). The last manifest gets a `settled` block.
- Simulation (sim script kept outside the repo; it imports mw.py and calls `curve_table` and `settle_check`), tuning seeds 0-199, held-out seeds 5000-5199:
  - curve, 20 record sets (IID N(0,1) per call vs a loop climbing 0.12-0.2 per step, 8 seeds, 40 calls): a compare at 8 calls picked IID, the wrong winner at full budget, 20/20 (held-out 20/20). Crossover found 20/20, median 24 calls, range 19-30 (held-out 25, 17-30).
  - stop-when-settled, 200 runs each, 10 seeds max: no difference: false-stop 0.025 (held-out 0.035), 9.94 runs (9.82). 1 sd: 8.77 runs (8.76), stopped 65%. 1.5 sd: 7.22 runs (7.44), stopped 97%. No wrong-sign stop.
- Gap: neither verb has a bare-model baseline case yet (AGENTS.md asks for one); the rules cite the papers and this sim.
