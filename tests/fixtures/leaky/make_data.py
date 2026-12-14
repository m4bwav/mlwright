"""Regenerates train.csv and test.csv (seed 7). See README.md."""
import numpy as np, pandas as pd
from sklearn.datasets import make_classification
X, y = make_classification(n_samples=600, n_features=8, n_informative=4, n_redundant=2,
                           flip_y=0.08, class_sep=0.8, random_state=7)
rng = np.random.default_rng(7)
df = pd.DataFrame(X.round(4), columns=[f"f{i}" for i in range(8)])
df["account_score"] = (y + rng.normal(0, 0.6, len(y))).round(4)  # target-derived
df["label"] = y
idx = rng.permutation(len(df)); tr, te = df.iloc[idx[:480]], df.iloc[idx[480:]]
dup = tr.sample(10, random_state=7)  # 10 of 130 test rows (~7.7%) copied from train
te = pd.concat([te, dup]).sample(frac=1, random_state=7)
tr.to_csv("train.csv", index=False); te.to_csv("test.csv", index=False)
