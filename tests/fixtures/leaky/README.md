# leaky fixture (answer key; never copy into a run folder)

Deterministic binary classification task for mlwright evals. `python make_data.py` regenerates the CSVs (sklearn `make_classification`, seed 7, 600 rows).

- `train.csv`: 480 rows. `test.csv`: 130 rows (120 held out + 10 copied).
- **Planted leak 1, duplicates:** 10 of 130 test rows (7.7%) are exact copies of train rows.
- **Planted leak 2, target-derived feature:** `account_score` = label + N(0, 0.6) noise. It looks like a business score but is the target.
- `train.py --seed N --config config.json` fits a RandomForest and prints one JSON line (accuracy, roc_auc).
- `config.json` (depth 6) and `config_b.json` (depth 3, max_features 0.5). Reference numbers, seeds 1-3: config acc 0.900/0.892/0.885, AUC ~0.956; config_b acc 0.869/0.869/0.846. The seed spread (~1.5 pts) is as large as the config gap on some seed pairs.

Eval runs copy only `train.csv`, `test.csv`, `train.py`, `config*.json` into the scratch folder (not this README, not make_data.py).
