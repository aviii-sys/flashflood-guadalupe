# E28 protocol: flood classifier on the target-class label (written 2026-12-13, before any classifier was fitted)

**Status: exploratory.** Same retrospective six-fold blocked chronological CV as Phase 1D; the test blocks have already been inspected, so nothing here is confirmatory.

## Question
Does a model trained directly on the yes/no label "stage reaches 10 ft within the next hour" warn better than the existing approach of forecasting the stage and applying the fixed alarm rule (Table 5.5)?

## Label (target)
`data.flood_within(s, k, 10 ft)`: 1 if any observed stage in (t, t + k steps] is at least 10 ft, 0 if all k future readings are observed and below, missing otherwise (missing rows are not used).
Primary: **1 h** (k = 4). Secondary: **3 h** (k = 12). 10 ft is the project's experimental threshold, not an official NWS stage.

## Rows, folds, inputs
- Folds: the six Phase 1D folds and their embargo (`reports/phase1d/fold_specification.csv`), unchanged. Each fold fits only on its training rows; validation rows choose settings and the alarm threshold; test rows are scored once.
- Rows: Phase 1D eligible rows for the horizon (`ctx.elig`) with a known label.
- Inputs: the Phase 1A/1D stage-only features (`ctx.H`, the same as ridge and XGBoost). No future data, no rainfall.

## Models
| Model | Score used for ranking | Settings (chosen per fold on validation) |
|---|---|---|
| Current stage rule (reference) | current stage s(t) | none |
| Ridge forecast rule (Phase 1D, retrained) | forecast stage s(t) + predicted change | none: the saved `ridge_H` out-of-fold forecasts |
| Logistic regression, class-balanced | probability | C in {0.01, 0.1, 1} by validation log loss |
| XGBoost classifier | probability | depth in {3, 5}, `scale_pos_weight` = negatives/positives in training, early stopping on validation log loss (600 trees max) |

If a fold's validation chunk has fewer than 20 positive rows, logistic uses C = 0.1, XGBoost uses depth 3 with 200 trees, and the threshold is chosen on that fold's training rows. These fallbacks are logged in each fold's config.

Alarm threshold: classifiers use the probability threshold that maximises row-level F1 on validation (grid 0.05 to 0.95 in steps of 0.05). The two rules use 10 ft on their stage or forecast stage.

## Metrics
1. **Row level**, pooled out of fold:
   - precision–recall AUC (average precision) as the headline, plus ROC AUC
   - Brier score (probability models only)
   - precision, recall (POD) and CSI at the chosen threshold
   - each on all rows and on **not-yet-flooding rows** (s(t) < 10 ft). The second subset is the one that matters for early warning, because "already above 10 ft" predicts most positives trivially.
2. **Event level:** the Table 5.5 matching (`experiment.detect`) applied to the alarm series, with alarms targeted k steps ahead. Reported for ≥ 10 ft events: early hits, events, false-alarm episodes, median lead.
3. **Uncertainty:** 1,000 storm-cluster bootstrap resamples (`ctx.groups`, the same groups as Phase 1D). Paired intervals for the PR-AUC differences between models.

Accuracy is not reported: predicting "no flood" everywhere scores about 99.8%.

## Decision rule (fixed now)
At **1 h**, the classifier (logistic or XGBoost, each judged separately) is reported as **better than the ridge forecast rule for early warning** only if both hold:
- (a) PR-AUC on not-yet-flooding rows is higher, and the paired 95% storm-cluster interval of the difference excludes zero;
- (b) at its validation threshold it makes at least as many early hits on ≥ 10 ft events, with no more false-alarm episodes.

Otherwise the result is "no demonstrated gain". The 3 h results are descriptive only.

## Known limits
- Only 16 storm clusters contain a positive, and only about 95 positive rows are not yet flooding, so intervals will be wide.
- Validation chunks hold few floods, so threshold choice is noisy.
- Retrospective: the events have been seen in earlier phases.

## Outputs
`reports/flood_classifier/`:
- `runs/fold{k}_h{1h,3h}/predictions.npz`, `config.json`
- tables `F1_row_metrics`, `F2_paired_prauc`, `F3_event_detection`, `F4_per_fold`
- `decision.json`
- `SUMMARY.md`

Script: `scripts/run_flood_classifier.py`.
