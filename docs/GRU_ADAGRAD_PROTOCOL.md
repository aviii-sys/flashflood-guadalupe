# E26 protocol: GRU 24 h trained with Adagrad and dropout 0.2 (written 2026-12-13, before training)

**Status: exploratory.** Same retrospective six-fold blocked chronological CV as Phase 1D; the test blocks have already been inspected, so nothing here is confirmatory.

## Question
Does training the Phase 1D GRU with Adagrad and dropout 0.2, instead of Adam with no dropout, change its forecast accuracy, especially in flood windows?

## What changes and what stays fixed
| | Comparator (saved) | E26 |
|---|---|---|
| Model | GRU, hidden 64, 24 h window, 4 horizon heads (Phase 1C/1D) | same |
| Optimizer | Adam, lr 1e-3 | **Adagrad, lr 1e-2** (PyTorch's default rate for Adagrad; fixed here, not tuned) |
| Dropout | none on the GRU path | **0.2 on the GRU summary before the heads** (training only) |
| Folds, rows, normalisation, targets, early stopping (patience 6, max 40 epochs, 120,000 rows per epoch, batch 512, gradient clip 1.0) | Phase 1D | same |
| Seeds | 0, 1, 2 (Phase 1E GRU 24 h; seed 0 is the Phase 1D GRU) | 0, 1, 2 |

The comparator's predictions were lost; its metrics are taken from the saved tables (`reports/phase1e/tables/E1_pooled_metrics.csv`, `E2_per_fold_paired.csv`; `reports/phase1d/tables/D1_pooled_regression_metrics.csv`). The evaluation first checks that it reproduces the saved persistence rows exactly (same rows, storm groups and RMSE), which shows E26 is scored on the same rows.

Command: `PYTHONPATH=src .venv/bin/python scripts/run_phase1d_cv.py --stage dl --archs gru --seeds 0,1,2 --optimizer adagrad --lr 0.01 --dropout 0.2 --out reports/gru_adagrad`

## Decision rule (fixed now)
Primary metric: pooled RMSE in the >= 10 ft flood windows at **1 h and 3 h**. Adagrad + dropout counts as **better** than Adam only if, at both horizons:
1. its seed-mean RMSE is lower than the Adam seed-mean RMSE,
2. all three of its seeds are below the Adam seed mean, and
3. its seed-mean RMSE is lower in at least 4 of the 6 folds.

It counts as **worse** if the mirror conditions hold; otherwise **not distinguishable**. The Adam seed range (1 h: 1.163 to 1.224 ft; 3 h: 4.022 to 4.109 ft) is the scale of seed noise. Reported but not part of the rule: all-row RMSE, 15 and 30 min, the rise >= 4 ft windows, and the position relative to ridge H and damped trend. No further optimizer or dropout settings are tried on the test blocks on the basis of this result.
