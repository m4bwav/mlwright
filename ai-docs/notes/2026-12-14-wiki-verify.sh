#!/bin/sh
# wiki verification for mlwright v0.1.15; run in an empty folder holding mw.py (from the release tag) and train.py
t() { echo "=== $1"; shift; "$@"; echo "exit $?"; }
t new python mw.py new exp/lr-sweep --question "does lr 0.05 beat 0.1?"
t lock-empty python mw.py lock exp/lr-sweep
python - <<'PY'
import json; p="exp/lr-sweep/spec.json"; s=json.load(open(p))
s.update(hypothesis="lr 0.05 raises AUC", baseline="lr 0.1", changed_variable="lr", controls=["data","epochs"],
         metrics=["auc"], min_effect=0.01); s["holdout"]["path"]="data/holdout.csv"; json.dump(s,open(p,"w"),indent=2)
PY
t lock python mw.py lock exp/lr-sweep
t run-base python mw.py run --arm baseline --seeds 0-4 --metric auc --out exp/lr-sweep/runs -- python train.py --lr 0.1 --seed {seed}
t run-cand python mw.py run --arm candidate --seeds 0-4 --metric auc --out exp/lr-sweep/runs -- python train.py --lr 0.05 --seed {seed}
t compare python mw.py compare exp/lr-sweep/runs/*.json --metric auc --baseline baseline --min-effect 0.01
t compare-3 python mw.py compare exp/lr-sweep/runs/baseline-s0.json exp/lr-sweep/runs/candidate-s0.json --metric auc
echo '{"top1": 76.1, "top5": 92.9, "params_m": 25}' > claims.json
echo '{"metrics": {"top1": 75.4, "top5": 92.7, "params_m": 25}, "deviations": ["torch 2.5 instead of 1.13", "90 epochs on 1 GPU"]}' > got.json
t repro python mw.py repro claims.json got.json --tol 0.01
t repro-strict python mw.py repro claims.json got.json --tol 0.005
echo '{}' > empty.json
t repro-empty python mw.py repro empty.json got.json
echo '{"auc": 0.81}' > cfg.json
t manifest-write python mw.py manifest write --cmd "python train.py --lr 0.1 --seed 3" --config cfg.json --seed 3 --metric auc=0.81 --arm baseline --out exp/lr-sweep/hand/s3.json --allow-dirty
t verify python mw.py manifest verify exp/lr-sweep/hand/s3.json
echo '{"auc": 0.82}' > cfg.json
t verify-changed python mw.py manifest verify exp/lr-sweep/hand/s3.json
t diff python mw.py manifest diff exp/lr-sweep/runs/baseline-s0.json exp/lr-sweep/runs/candidate-s0.json
t run-noise python mw.py run --arm rerun --seeds 5-9 --metric auc --out exp/lr-sweep/runs -- python train.py --lr 0.1 --seed {seed}
t compare-noise python mw.py compare exp/lr-sweep/runs/*.json --metric auc --baseline baseline --noise-arm rerun
# 0.1.5 and later
python - <<'PY'
import json, random
r, out = random.Random(3), []
for seed in range(6):                     # best-of-n: each call an independent try; loop: slow start, then it learns
    for step in range(1, 41):
        out.append({"arm": "best-of-n", "seed": seed, "step": step, "calls": 1, "score": round(r.gauss(0.50, 0.08), 3)})
        out.append({"arm": "loop", "seed": seed, "step": step, "calls": 1, "score": round(0.42 + 0.35 * step / 40 + r.gauss(0, 0.03), 3)})
json.dump(out, open("recs.json", "w"))
json.dump([{"arm": a, "seed": s, "metrics": {"auc": m + d * w}} for a, m, w in (("old", 0.80, 0.002), ("new", 0.83, 0.02))
           for s, d in enumerate((-1, -0.5, 0, 0.5, 1))], open("swing.json", "w"))
PY
t curve python mw.py curve recs.json --metric score --cost-key calls --baseline best-of-n --budgets 5,10,20,40
t compare-swing python mw.py compare swing.json --metric auc --baseline old
t run-settled python mw.py run --arm quick --seeds 0-4 --metric auc --out exp/lr-sweep/runs --stop-when-settled --baseline-dir exp/lr-sweep/runs --baseline baseline --looks 3,5 -- python train.py --lr 0.05 --seed {seed}
echo '[{"name": "arith", "base": 0.0, "new": 41.5, "published": 62.0, "chance": 0}, {"name": "reading", "base": 55.1, "new": 61.0, "published": 64.3}, {"name": "code", "base": 48.0, "new": 53.2, "published": 47.5}]' > rows.json
t base-check python mw.py base-check rows.json
echo '{"top1": 76.1, "top5": 92.9}' > claims2.json
echo '{"metrics": {"top1": [75.2, 75.9, 76.4, 75.6, 76.0], "top5": [91.0, 91.2, 91.1, 90.9, 91.1]}, "deviations": [{"what": "90 epochs on 1 GPU", "why": "one card here", "affects": "top1", "kind": "execution"}]}' > got2.json
t repro-seeds python mw.py repro claims2.json got2.json --tol 0.005
echo '{"claims": [{"name": "top1", "value": 76.1, "tol": 0.01, "where": "Table 2"}, {"name": "loss falls", "kind": "structural", "rule": "validation loss lower at epoch 90 than at epoch 30 on every seed", "where": "Figure 3"}]}' > claims3.json
echo '{"metrics": {"top1": 75.4, "loss falls": {"pass": true, "evidence": "logs/val-loss.csv, 5 of 5 seeds"}}, "deviations": ["torch 2.5 instead of 1.13"]}' > got3.json
t repro-rules python mw.py repro claims3.json got3.json --tol 0.005
