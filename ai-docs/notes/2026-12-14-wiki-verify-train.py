import argparse, json, random
p = argparse.ArgumentParser(); p.add_argument("--lr", type=float); p.add_argument("--seed", type=int)
a = p.parse_args(); r = random.Random(a.seed)
base = 0.80 if a.lr == 0.1 else 0.83
print(json.dumps({"auc": round(base + r.uniform(-0.01, 0.01), 4)}))
