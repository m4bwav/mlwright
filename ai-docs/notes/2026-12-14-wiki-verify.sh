#!/bin/sh
# wiki verification for mlwright v0.1.4; run in an empty folder holding mw.py (from tag v0.1.4) and train.py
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
