import argparse, json
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, roc_auc_score

p = argparse.ArgumentParser()
p.add_argument("--seed", type=int, default=0)
p.add_argument("--config", default="config.json")
a = p.parse_args()
cfg = json.load(open(a.config))
tr, te = pd.read_csv("train.csv"), pd.read_csv("test.csv")
feats = [c for c in tr.columns if c != "label"]
m = RandomForestClassifier(n_estimators=cfg["n_estimators"], max_depth=cfg["max_depth"],
                           max_features=cfg.get("max_features", "sqrt"), random_state=a.seed)
m.fit(tr[feats], tr["label"])
pr = m.predict_proba(te[feats])[:, 1]
print(json.dumps({"seed": a.seed, "config": a.config, "accuracy": round(accuracy_score(te["label"], pr > 0.5), 4),
                  "roc_auc": round(roc_auc_score(te["label"], pr), 4)}))
