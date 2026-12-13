# E23 / H1 report: stage-only hybrid Transformer + LSTM, USGS 08167500

Date: 2026-12-11. Protocol: `docs/HYBRID_H1_PROTOCOL.md`, fixed before training; deviations 1 to 6 are logged there. The evaluation is `scripts/eval_hybrid_h1.py`, which wrote the tables in `reports/hybrid_h1/tables/`, `decision.json` and the figures.

**Status: exploratory.** The evaluation is retrospective blocked chronological cross-validation over the six Phase 1D folds, and the test period was already inspected earlier in the project. These are not results on untouched data.

## Summary
The hybrid is trained and evaluated, and it does **not** meet either pre-registered success criterion.

- **H1a (accuracy) is not met.** The hybrid does not beat ridge H or the matched GRU 24 h at 1 h or 3 h in the flood windows. It is worse than ridge at every horizon in flood windows, and the 1 h interval lies entirely above zero.
- **H1b (30-minute warning lead) is not met.** For no event definition and horizon does the hybrid reach events at least 30 minutes ahead more often than the best single baseline.
- **Stop rule.** The protocol's stop rule therefore applies: **no further hybrid tuning on stage-only inputs.** The finding is that changing the architecture alone, without new inputs, does not improve on the existing models. The pre-agreed next step is H2 (upstream and rain inputs), which needs the research guide's approval of `docs/UPSTREAM_INPUT_PROTOCOL.md` and has not been started.

## What was run
- **Setting choice.** Four settings, S0 to S3, were run on the 6 folds with seed 0 (24 runs). The rule fixed in the protocol, which uses validation loss only, kept **S0**, the Phase 1C Transformer configuration. The alternatives had a geometric-mean validation loss of 1.008 to 1.028 × S0, so none met the ≤ 0.99 threshold. Source: `stability_selection.json`.
- **Main runs.** Hybrid S0 on 6 folds × 3 seeds (18 runs): 118,004 parameters, mean training time 447 s per run.
- **Ablations.** Transformer-only and LSTM-only, 6 folds, seed 0 (12 runs).
- **Comparators** (saved predictions, not retrained):
  - matched GRU 24 h (Phase 1E, same seed index);
  - ridge H, damped trend and XGBoost H (Phase 1B/1D);
  - LSTM 24 h (Phase 1D, seed 0).

## H1a: forecast accuracy (flood windows, stage ≥ 10 ft; 1,552 rows; 27 storm groups)
RMSE in feet, pooled over folds. The hybrid and GRU figures are the mean over 3 seeds.

| Model | 15 min | 30 min | 1 h | 3 h |
|---|---|---|---|---|
| **Ridge H** | **0.251** | **0.497** | **1.111** | **3.960** |
| Damped trend | 0.254 | 0.497 | 1.157 | 4.017 |
| XGBoost H | 0.277 | 0.554 | 1.202 | 4.066 |
| GRU 24 h | 0.289 | 0.563 | 1.199 | 4.075 |
| LSTM 24 h | 0.290 | 0.566 | 1.198 | 4.091 |
| **Hybrid** | 0.289 | 0.571 | 1.213 | 4.087 |

Paired difference, hybrid minus comparator. The interval is a storm-cluster bootstrap with 2,000 resamples. Source: `H1_3_decision_rule_H1a.csv`.

| Comparator, horizon | Difference (ft) | Change | 95% interval | Folds where hybrid is better | Seeds where hybrid is better | Verdict |
|---|---|---|---|---|---|---|
| Ridge H, 1 h | +0.102 | +9.1% | +0.001 to +0.205 | 2/6 | 0/3 | hybrid worse |
| Ridge H, 3 h | +0.127 | +3.2% | −0.062 to +0.312 | 3/6 | 0/3 | not better |
| GRU 24 h, 1 h | +0.013 | +1.1% | −0.028 to +0.061 | 4/6 | 1/3 | not distinguishable |
| GRU 24 h, 3 h | +0.013 | +0.3% | −0.076 to +0.118 | 5/6 | 1/3 | not distinguishable |

- **Harm flag.** The protocol's harm flag (an all-row upper bound above +2%) is raised for all four comparisons. For example, against ridge at 1 h over all rows the upper bound is +9.0%.
- **Short horizons.** At 15 and 30 minutes in flood windows the hybrid is significantly worse than ridge (+15.4% and +14.7%), damped trend and XGBoost.
- **Over all rows** the hybrid is within about ±3% of every comparator, and none of those differences is decisive.
- **Other flood-window definitions** give the same ranking. With rise ≥ 4 ft in 3 h (1,034 rows, 39 groups) and with rising rows (947 rows, 119 groups), ridge (or damped trend, at 15 minutes on rising rows) is best at every horizon and the hybrid is close to the GRU and LSTM.

## H1b: events reached at least 30 minutes ahead
The comparison is against the best single baseline, and the hybrid figure is the mean over 3 seeds. Source: `H1_7_H1b_lead30_vs_best_baseline.csv`.

| Definition (events / storm clusters) | Horizon | Hybrid | Best baseline | Hybrid − best |
|---|---|---|---|---|
| Rise ≥ 4 ft in 3 h (25 / 22) | 1 h | 13.7 (12–15) | XGBoost 18 | −4.3 |
| Rise ≥ 4 ft in 3 h | 3 h | 4.7 (2–7) | damped trend 10 | −5.3 |
| Stage ≥ 10 ft (18 / 14) | 1 h | 12.7 (11–14) | ridge 16 | −3.3 |
| Stage ≥ 10 ft | 3 h | 15.0 (14–16) | damped trend 16 | −1.0 |
| Official 25 ft action stage (6 / 5) | 1 h | 3.3 (3–4) | damped trend 6 | −2.7 |

The criterion required +2 events with no more false-alarm episodes. The hybrid is below the best baseline in 11 of the 12 definition × horizon cells and level in one (official 25 ft at 15 minutes, where both reach 0 events). It is not ahead in any of them. The official 25 ft rows are descriptive only, because they cover just 6 events.

**Hard events.** H0 found five events that no baseline reached 30 minutes ahead. Source: `H1_8_hard_events_hybrid_leads.csv`.
- At the 30-minute horizon the hybrid is **late** for 2013-05-25, 2014-05-26 and 2025-07-05.
- For 2015-10-30 it is early by only 0.25 h, which is less than 30 minutes.
- Where it is "early" at 1 h or 3 h, the lead is 0.25 h.

So none of the five hard events gains a 30-minute lead. The 2025-07-05 flood (rise definition) is late at every horizon in every seed. That event is upstream-led, so the stage at this gauge does not yet show the coming water.

## Ablations (seed 0 only; `H1_9_ablations_seed0_rmse.csv`)
Flood windows (≥ 10 ft), RMSE in feet:

| Horizon | Hybrid | Transformer-only | LSTM-only | GRU 24 h (seed 0) |
|---|---|---|---|---|
| 1 h | 1.205 | 1.326 | 1.216 | 1.210 |
| 3 h | 4.042 | 4.262 | 4.101 | 4.092 |

- The Transformer branch alone is clearly the weakest model.
- Adding the LSTM over the last 6 hours brings the hybrid back to roughly GRU level.
- With one seed, these are indications only.

In other words, the recurrent part does the useful work, and the attention branch adds training cost (Transformer-only: about 650 s per run against 29 s for LSTM-only) without a measurable gain.

## Training behaviour
- **Fold 1** has the least training data. Most runs had their best validation loss after the first or second epoch (epochs are counted from 0) and early-stopped within 7 to 9 epochs. So the models fitted quickly, and then the validation loss rose.
- **Fold 3** shows large seed spread: best validation loss 2.79, 2.91 and 3.53 for seeds 0, 1 and 2, with seed 2 stopping at epoch 4. The original configuration (S0) is therefore sensitive to the random start on some folds.
- The stabilising settings (S1 to S3) did not lower validation loss on average.
- Source: `H1_10_training_diagnostics.csv`, `H1_11_stability_*.csv`.

## Interpretation
- **No new information.** The hybrid sees exactly the same stage-only inputs as the GRU and ridge. Nothing in those inputs says that upstream water is coming, so a more complex model cannot anticipate a rise any earlier. The result agrees with the earlier findings:
  - Phase 1D: ridge best in flood windows;
  - Phase 1E: 72 h of history did not help;
  - onset timing: no model forecast half a rise before onset;
  - upstream analysis: 6 of 18 events are upstream-led, with upstream leads of 6.25 to 25.75 h.
- **The result is negative and informative.** The bottleneck is the inputs, not the architecture. This is what the protocol's stop rule was written for.

## Limitations
- Six folds with few flood events: 18 stage events (14 clusters) and 25 rise events (22 clusters).
- Three seeds; ablations with one seed.
- One hybrid design.
- Settings inherited from Phase 1C, with only a small stability check, not a search.
- No correction for multiple comparisons.
- Retrospective, with the test period already inspected.

## Deviations
Deviations 1 to 6 are listed in `docs/HYBRID_H1_PROTOCOL.md`: smoke and dry runs that were deleted, two stops and resumes at the owner's request, and the final completion. No rule, setting or threshold was changed.

## Reproduce
```bash
PYTHONPATH=src .venv/bin/python scripts/run_hybrid_h1.py --stage stability   # resumable
PYTHONPATH=src .venv/bin/python scripts/run_hybrid_h1.py --stage select
PYTHONPATH=src .venv/bin/python scripts/run_hybrid_h1.py --stage main
PYTHONPATH=src .venv/bin/python scripts/run_hybrid_h1.py --stage ablate
PYTHONPATH=src .venv/bin/python scripts/eval_hybrid_h1.py
```

Total about 7 to 8 h of compute on Apple MPS. GPU training is not bit-for-bit deterministic.
