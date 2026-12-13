# E24 report: hybrid Transformer + LSTM on the tabular flood-probability data (`archive/`)

Date: 2026-12-10. Protocol: `docs/TABULAR_FLOOD_PROTOCOL.md`, fixed before any model was fitted; deviations are listed below. All numbers are exploratory.

**This is a side experiment, separate from the USGS 08167500 flash-flood study.** The data has no time axis, so nothing here says anything about 30-minute river-stage forecasting, and nothing feeds E23 or the dashboards.

## What was run
- **Data.** `archive/train.csv` (1,117,957 rows, 20 integer scores, target `FloodProbability`) was randomly split with seed 20261210 into fit (894,366 rows), validation (111,796) and holdout (111,795).
- **Models.** Mean, sum-only linear, OLS, XGBoost, MLP, Transformer-only, LSTM-only, the hybrid Transformer + LSTM, and the hybrid with the column order permuted. The deep models ran with 3 seeds each; every setting came from the protocol, with no tuning.
- **Holdout.** Read once, by `scripts/eval_tabular_flood.py`.
- **`flood.csv`** (50,000 rows) is scored as a secondary check only.
- **`test.csv`** has no labels, so only predictions are produced.

## Results (holdout, 111,795 rows)
| Model | R² (seed mean ± SD) | R², 3-seed ensemble | RMSE, ensemble | MAE, ensemble |
|---|---|---|---|---|
| Mean | 0.000 | 0.000 | 0.051230 | 0.041058 |
| Sum-only linear | 0.84707 | 0.84707 | 0.020034 | 0.015777 |
| OLS linear | 0.84707 | 0.84707 | 0.020034 | 0.015778 |
| XGBoost (protocol, 2,000-tree cap) | 0.84270 | 0.84270 | 0.020319 | 0.016048 |
| MLP | 0.86386 ± 0.00013 | 0.86458 | 0.018852 | 0.014839 |
| Transformer-only | 0.86471 ± 0.0011 | 0.86601 | 0.018753 | 0.014771 |
| LSTM-only | 0.86398 ± 0.00052 | 0.86448 | 0.018859 | 0.014871 |
| **Hybrid Transformer + LSTM** | **0.86511 ± 0.0011** | **0.86611** | **0.018745** | 0.014775 |
| Hybrid, permuted columns | 0.86526 ± 0.00085 | 0.86620 | 0.018740 | 0.014719 |

The three hybrid seeds' holdout RMSEs were 0.018745, 0.018901 and 0.018800.

Source: `reports/tabular_flood/tables/T2_holdout_by_model.csv`, also shown in `tables.md` and figure 1.

### Decision (pre-registered rule: 95% interval below 0, all 3 hybrid seeds better, and ≥1% for "material")
| Hybrid ensemble vs | ΔRMSE | 95% interval | Change | All 3 seeds better | Verdict |
|---|---|---|---|---|---|
| OLS linear | −0.001289 | −0.001340 to −0.001237 | −6.43% | yes | **better (material)** |
| Sum-only linear | −0.001289 | −0.001340 to −0.001238 | −6.43% | yes | **better (material)** |
| XGBoost | −0.001573 | −0.001621 to −0.001524 | −7.74% | yes | **better (material)** |
| MLP | −0.000107 | −0.000125 to −0.000088 | −0.57% | yes, but only just (seed 1: 0.018901 vs MLP 0.018902) | better (small, <1%) |
| LSTM-only | −0.000114 | −0.000131 to −0.000098 | −0.61% | no (seed 1 is worse) | not better (seeds inconsistent) |
| Transformer-only | −0.000007 | −0.000017 to +0.000002 | −0.04% | no | not distinguishable |
| Hybrid, permuted columns | +0.000006 | −0.000003 to +0.000014 | +0.03% | no | not distinguishable |

Source: `tables/T4_paired_bootstrap_vs_hybrid.csv`, `decision.json`, figure 2.

## What this shows
1. **Deep models beat the linear and tree baselines on this holdout by about 6%.** The hybrid (R² 0.866) clearly beats OLS (0.847) and XGBoost (0.843). However, the plain MLP (0.865) gets almost all of that gain. It has fewer than half the parameters (19,329 vs 49,793) and trains in about 10 s instead of 250 to 490 s.
2. **The hybrid adds nothing measurable over its Transformer branch alone.** The difference is −0.04%, and the interval includes 0.
3. **The LSTM branch's sequence reading does not matter.** Reordering the columns the LSTM reads gives the same accuracy (+0.03%, interval includes 0). This is expected: the 20 columns have no natural order, so a recurrent model has no sequence to exploit. The protocol flagged this in advance.
4. **The hybrid is therefore a working model, not a better architecture for this data.** It is accurate because it is a reasonably sized neural network on tokenized features, not because it combines a Transformer with an LSTM.

## Secondary check: `flood.csv` (models fitted on train.csv only; nothing refitted)
| Model | R², ensemble | RMSE, ensemble |
|---|---|---|
| Sum-only linear | 0.93251 | 0.012998 |
| OLS linear | 0.93249 | 0.013000 |
| XGBoost | 0.93042 | 0.013198 |
| LSTM-only | 0.91783 | 0.014343 |
| MLP | 0.91679 | 0.014432 |
| Transformer-only | 0.91429 | 0.014648 |
| Hybrid, permuted columns | 0.91239 | 0.014810 |
| **Hybrid** | **0.90711** | **0.015250** |

**On this file the ranking reverses:** every deep model is worse than linear, and the hybrid is the worst of them. Two facts in the data are consistent with that:
- `flood.csv` has scores up to 22, against a maximum of 19 in the fit data, and the neural networks extrapolate worse than a straight line.
- Its target correlates 1.0 with the sum of the scores, which is exactly the linear structure.

The source of the two files is not verified (see the protocol), so this is a robustness warning, not a second benchmark. The deep models' holdout advantage did not carry over to this differently distributed data.

## Where the errors are (holdout; `tables/T5_holdout_error_by_target_decile.csv`)
All three models shown (OLS, XGBoost, hybrid) shrink towards the middle. They over-predict the lowest deciles: the hybrid's bias is +0.0097 for targets up to 0.44 and +0.0147 for 0.44 to 0.46. They under-predict the upper deciles: −0.0066 for targets above 0.57.

The hybrid improves on OLS mainly at the low end (RMSE 0.0211 vs 0.0244) and at the high end (0.0205 vs 0.0224). The worst bin for every model is 0.505 to 0.515 (hybrid 0.0295, OLS 0.0293), where none of them improves.

For flood risk, the high end matters most, and even there predictions are pulled about 0.007 towards the mean.

## Post-hoc sensitivity (outside the decision rule)
The protocol's XGBoost reached its 2,000-tree cap (best iteration 1,999), so it was probably under-trained. I re-ran it with a 20,000-tree cap, all else unchanged, using `scripts/run_tabular_xgb_posthoc.py`. It stopped at 4,477 trees with:
- holdout RMSE 0.020222 (R² 0.84418);
- `flood.csv` R² 0.92784.

This is better than the capped run but still worse than OLS (0.020034) and the hybrid (0.018745), so the conclusions above do not change.

Two deep runs also used all 30 epochs: MLP seed 2 (best epoch 27) and LSTM-only seed 0 (best epoch 26). They may be slightly under-trained too.

## Output
- **`reports/tabular_flood/test_predictions_hybrid.csv`**: 745,305 rows, `id` and `FloodProbability`, in the `sample_submission.csv` format (ids checked to be in the same order).
  - Values are the mean of the 3 hybrid seeds.
  - Range 0.3251 to 0.7226, mean 0.5047; correlation 0.990 with the OLS test predictions.
  - Not scored here: `test.csv` has no labels, so no leaderboard-style accuracy is claimed.
- `reports/tabular_flood/holdout_predictions.csv.gz`: holdout id, true value and each model's ensemble prediction, for failure analysis.
- Figures in `reports/tabular_flood/figures/`:
  1. Holdout RMSE by model.
  2. Paired differences.
  3. Predicted vs true (OLS and hybrid).
  4. Validation curves.

## Limitations
- One random split; three seeds; one fixed configuration per model, with no search for any model (which also means no model was tuned to win).
- The bootstrap treats holdout rows as independent. The intervals are therefore narrow (111,795 rows), and they say nothing about variation across splits or settings. Several "significant" differences are below 1% and are practically negligible.
- The target appears to be generated, not observed: it takes 83 discrete values, and in `flood.csv` it is an exact linear function of the scores. Results describe this dataset, not real flood risk, and they do not support any claim about the river project.
- The LSTM branch is applied to data with no order. That was requested, not motivated by the data.

## Deviations from the protocol
1. The evaluation was debugged on fake deep predictions in a scratch folder (deleted afterwards). That dry run displayed the baselines' holdout metrics before the deep runs finished. No setting was changed afterwards (logged in the protocol).
2. The uncapped XGBoost run above was added after seeing the results. It is reported separately and does not enter the decision table.

## Reproduce
```bash
PYTHONPATH=src .venv/bin/python scripts/run_tabular_baselines.py      # about 20 s
PYTHONPATH=src .venv/bin/python scripts/run_tabular_deep.py           # about 60 min on Apple MPS (15 runs, resumable)
PYTHONPATH=src .venv/bin/python scripts/eval_tabular_flood.py         # tables, figures, decision.json, test predictions
PYTHONPATH=src .venv/bin/python scripts/run_tabular_xgb_posthoc.py    # optional post-hoc check, about 40 s
```

GPU (MPS) training is not bit-for-bit deterministic, so re-runs can differ in the last digits.
