# E24 side experiment: hybrid Transformer + LSTM on the tabular flood-probability data (`archive/`)

Status: protocol fixed on 2026-12-10, BEFORE any model was fitted. Requested by the project owner ("use hybrid transformer and lstm on this data set and give output").

**Not part of the flash-flood study.** This data has no time axis, station or location. It cannot inform 30-minute river-stage forecasting at USGS 08167500, and nothing here feeds E23 (H1), the dashboards or the river results.

## Data (as profiled on 2026-12-10)
- `archive/train.csv`: 1,117,957 rows, `id`, 20 integer scores (0 to 19) and the target `FloodProbability` (0.285 to 0.725, 83 distinct values). No missing values, no duplicate feature rows.
- `archive/test.csv`: 745,305 rows, the same 20 scores and NO target. Predictions only; it cannot be scored here.
- `archive/sample_submission.csv`: `id`, `FloodProbability` (all 0.5). This sets the format of the test predictions.
- `archive/flood.csv`: 50,000 rows, 20 scores (0 to 22) and a target. In this file the target correlates 1.0 (to 4 decimals) with the plain sum of the 20 scores; in `train.csv` the correlation is 0.919.
- Provenance (inferred from the names and sizes, not verified): a Kaggle tabular playground competition (`train`, `test`, `sample_submission`) plus its original source data (`flood.csv`). The project owner should confirm the source.

## Split (rows have no time or group structure, so a seeded random split is used)
`train.csv` is permuted with seed 20261210 and split into fit 80%, validation 10%, holdout 10%.
- Fit: model fitting, plus the feature and target scaling statistics.
- Validation: early stopping and XGBoost's number of trees, nothing else.
- Holdout: read once, at the end, for the reported metrics. Nothing is chosen on it.
- `flood.csv` is a secondary, out-of-sample check. Models are fitted on `train.csv` only and are only scored on it; nothing is fitted on it. Its scores go up to 22 (above the fit range of 0 to 19), so it is also a distribution-shift check.

## Models (all settings fixed here; no search)
Baselines:
1. Mean of the fit split.
2. Sum-only linear: least squares on one feature, the sum of the 20 scores.
3. OLS linear regression on the 20 scores.
4. XGBoost: hist, depth 6, learning rate 0.05, up to 2,000 trees, early stopping after 50 rounds on validation RMSE.
5. MLP: 20 → 128 → 128 → 1, ReLU (a deep baseline without attention or recurrence).

Deep models share the tokenizer, the training recipe and the head. Each of the 20 features becomes one token (value × learned vector + learned bias, d = 32, as in FT-Transformer). The features carry their identity in their own weights, so no positional encoding is used.
6. Transformer-only: 2 pre-LayerNorm encoder layers, 4 heads, feed-forward 64, then a final LayerNorm and mean-pooling over tokens.
7. LSTM-only: one LSTM, hidden 64, reads the 20 tokens in the files' column order; its last hidden state is used.
8. **Hybrid (main model)**: both branches run in parallel on the same tokens. The pooled Transformer output (32) and the LSTM state (64) are concatenated and fed to the head. This mirrors the E23 design: parallel branches, concatenation fusion.
9. Hybrid, permuted control: identical, except the columns are put in a fixed random order (seed 7) before tokenizing. The feature order is arbitrary, and only the LSTM branch is order-sensitive, so this checks whether the order the LSTM happens to read matters.

Head: 64 ReLU units, then 1 output. Training: MSE on the standardized target, Adam with learning rate 1e-3, batch 2,048, gradient clipping at 1.0, dropout 0, at most 30 epochs, early stopping with patience 4 on validation MSE, keeping the best epoch. Every deep model runs with seeds 0, 1 and 2. The features and target are standardized with fit-split statistics.

## Metrics and decision rules (holdout)
- R², RMSE and MAE for every run, the mean and SD over seeds, and the seed-ensemble (the mean of the 3 seeds' predictions).
- Paired row bootstrap (2,000 resamples, seed 0) of the RMSE difference: hybrid ensemble minus each comparator.
- "Hybrid better than X" requires all three:
  - the 95% bootstrap interval of ΔRMSE lies below 0;
  - each of the 3 hybrid seeds individually has a lower holdout RMSE than X (a single fitted X: mean, OLS, sum-only, XGBoost) or than X's seed-mean (deep X);
  - the reduction is at least 1% of X's RMSE ("material"; below 1% it is reported as "small").
- Rows are assumed independent. That holds only if the generator produced independent rows; the intervals are conditional on that and on the 3 trained seeds.

## Outputs
Everything goes to `reports/tabular_flood/`:
- tables, figures, `decision.json` and the run metadata;
- `test_predictions_hybrid.csv`: `id`, `FloodProbability`, the mean of the 3 hybrid seeds, in the sample-submission format.

No leaderboard score is claimed: `test.csv` has no labels here.

## Limitations (stated in advance)
- One split, three seeds, and one fixed configuration per model; no hyperparameter search for any model.
- The tabular rows have no order. The LSTM's sequence bias is therefore not motivated by the data, and the hybrid is applied because it was requested, not because the data calls for it.
- The target appears to be close to a linear function of the scores, which favours linear models.
- Exploratory.

## Deviations
1. (2026-12-10, while the deep runs were training.) The evaluation script was debugged on a throwaway copy in the session scratch folder. That copy used the real baseline predictions plus FAKE deep-model predictions (OLS plus noise), and it was deleted afterwards. The dry run displayed the baselines' holdout metrics (OLS and sum-only linear R² 0.84707, XGBoost 0.8427) before any deep model had finished. No setting, model or rule was changed after that: every setting was already fixed above, and the deep runs were already running with them. Figure titles and table number formats were adjusted for readability only.
