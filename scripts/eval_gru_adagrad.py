"""Evaluate E26 (docs/GRU_ADAGRAD_PROTOCOL.md): GRU 24 h trained with Adagrad (lr 1e-2) and dropout 0.2, seeds 0-2, on the six Phase 1D folds,
against the saved Adam GRU 24 h (Phase 1E seeds 0-2) and the saved classical comparators (Phase 1D).

The comparator predictions were lost, so their numbers come from the saved tables. Metrics are computed exactly as in eval_phase1e.py
(seed mean = sqrt of the seed-averaged MSE, pooled over the held-out blocks and per fold). Before anything else the script recomputes the
persistence rows of the saved Phase 1D table D1 and stops unless rows, storm groups and RMSE agree, i.e. unless E26 is scored on the same rows.
Usage: PYTHONPATH=src python scripts/eval_gru_adagrad.py [--runs reports/gru_adagrad]
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from flashflood import experiment, metrics

HZ = experiment.HZ
SEEDS = (0, 1, 2)
PRIMARY = ("1h", "3h")
SUB_D1 = {"all": "all", "flood_windows_10ft": "event_windows_stage10ft", "flood_windows_rise4": "event_windows_rise4ft3h"}   # E1 name -> D1 name
B = 2000


def md(df: pd.DataFrame, path: Path) -> None:
    df.to_csv(path.with_suffix(".csv"), index=False)
    path.with_suffix(".md").write_text(df.to_markdown(index=False, floatfmt=".4f"))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", default="reports/gru_adagrad")
    out = Path(ap.parse_args().runs)
    tab = out / "tables"
    tab.mkdir(parents=True, exist_ok=True)

    ctx = experiment.build_context()
    n, idx = ctx.n, ctx.s.index
    cols = ["train_start", "train_end", "val_start", "val_end", "test_start", "test_end"]
    spec = pd.read_csv(out / "fold_specification.csv", parse_dates=cols)
    saved = pd.read_csv("reports/phase1d/fold_specification.csv", parse_dates=cols)
    for c in cols[1:]:
        assert (pd.to_datetime(spec[c], utc=True).values == pd.to_datetime(saved[c], utc=True).values).all(), f"folds differ from Phase 1D in {c}"

    P = {(s, h): np.full(n, np.nan) for s in SEEDS for h in HZ}
    fold_of = np.zeros(n, int)
    diag = []
    for r in spec.itertuples():
        for s in SEEDS:
            d = out / "runs" / f"fold{r.fold}_gru_h64_s{s}"
            z = np.load(d / "predictions.npz")
            for hi, h in enumerate(HZ):
                P[(s, h)][z["test_idx"]] = z["pred_test"][:, hi]
            c = json.load(open(d / "config.json"))
            assert (c["optimizer"], c["lr"], c["summary_dropout"], c["seed"], c["quick"]) == ("adagrad", 0.01, 0.2, s, False), d
            diag.append({"fold": r.fold, "seed": s, "epochs_run": c["epochs_run"], "best_epoch": c["best_epoch"], "best_val_scaled_loss": c["best_val_scaled_loss"], "train_seconds": c["train_seconds"]})
        fold_of[(idx >= r.test_start) & (idx <= r.test_end)] = r.fold
    elig = {h: ctx.elig[h] & (fold_of > 0) for h in HZ}
    for key, a in P.items():
        a[~elig[key[1]]] = np.nan
        assert np.isfinite(a[elig[key[1]]]).all(), key
    ev_eval = {d: ev[(fold_of[ev.i0.values] > 0)].reset_index(drop=True) if len(ev) else ev for d, ev in ctx.ev_all.items()}
    subsets = {"all": np.ones(n, bool), "flood_windows_10ft": ctx.win_mask(ev_eval["experimental_stage_10ft"], "exceed"),
               "flood_windows_rise4": ctx.win_mask(ev_eval["experimental_rise_4ft_3h"], "rapid")}

    d1 = pd.read_csv("reports/phase1d/tables/D1_pooled_regression_metrics.csv")
    e1 = pd.read_csv("reports/phase1e/tables/E1_pooled_metrics.csv")
    e2 = pd.read_csv("reports/phase1e/tables/E2_per_fold_paired.csv")
    adam = e1[e1.window_h.astype(str) == "24"].set_index(["subset", "horizon"])

    pooled, perfold, check = [], [], []
    for sub, sm in subsets.items():
        for h in HZ:
            mk = elig[h] & sm
            y = ctx.tg[h][mk]
            gb = metrics.GroupBoot(ctx.groups[mk], b=B, seed=0)
            # same-rows check against the saved persistence row
            ref = d1[(d1.subset == SUB_D1[sub]) & (d1.horizon == h) & (d1.model == "persistence")].iloc[0]
            rp = float(np.sqrt(np.mean(y ** 2)))
            ok = int(mk.sum()) == ref.n_rows and len(gb.ug) == ref.n_storm_groups and abs(rp - ref.rmse_ft) < 1e-9
            check.append({"subset": sub, "horizon": h, "n_rows": int(mk.sum()), "saved_n_rows": int(ref.n_rows), "storm_groups": len(gb.ug), "saved_storm_groups": int(ref.n_storm_groups),
                          "persistence_rmse": rp, "saved_persistence_rmse": float(ref.rmse_ft), "identical": ok})
            assert ok, check[-1]
            ps = [float(np.sqrt(np.mean((P[(s, h)][mk] - y) ** 2))) for s in SEEDS]
            mean = float(np.sqrt(np.mean([p ** 2 for p in ps])))
            lo, hi = gb.ci(np.sqrt(np.mean([gb.mse(P[(s, h)][mk] - y) for s in SEEDS], axis=0)))
            a = adam.loc[(sub, h)]
            row = {"subset": sub, "horizon": h, "n_rows": int(mk.sum()), "storm_groups": len(gb.ug), "adagrad_rmse_seed_mean": mean, "adagrad_ci_lo": lo, "adagrad_ci_hi": hi,
                   **{f"adagrad_seed{s}": v for s, v in zip(SEEDS, ps)}, "adam_rmse_seed_mean": float(a.rmse_ft_seed_mean), **{f"adam_seed{s}": float(a[f"rmse_seed{s}"]) for s in SEEDS},
                   "diff_adagrad_minus_adam": mean - float(a.rmse_ft_seed_mean)}
            for m in ("ridge_H", "trend_v2", "xgb_H", "persistence"):
                row[m] = float(d1[(d1.subset == SUB_D1[sub]) & (d1.horizon == h) & (d1.model == m)].rmse_ft.iloc[0])
            pooled.append(row)
            for f in range(1, 7):
                mf = mk & (fold_of == f)
                if mf.sum() < 30:
                    continue
                yf = ctx.tg[h][mf]
                rf = float(np.sqrt(np.mean([np.mean((P[(s, h)][mf] - yf) ** 2) for s in SEEDS])))
                af = e2[(e2.subset == sub) & (e2.horizon == h) & (e2.fold == f)]
                perfold.append({"subset": sub, "horizon": h, "fold": f, "n_rows": int(mf.sum()), "adagrad_rmse_seed_mean": rf,
                                "adam_rmse_seed_mean": float(af.rmse_24h.iloc[0]) if len(af) else np.nan})
    pooled, perfold = pd.DataFrame(pooled), pd.DataFrame(perfold)
    perfold["adagrad_better"] = perfold.adagrad_rmse_seed_mean < perfold.adam_rmse_seed_mean

    rule = []
    for h in PRIMARY:
        p = pooled[(pooled.subset == "flood_windows_10ft") & (pooled.horizon == h)].iloc[0]
        f = perfold[(perfold.subset == "flood_windows_10ft") & (perfold.horizon == h)].dropna(subset=["adam_rmse_seed_mean"])
        seeds = [p[f"adagrad_seed{s}"] for s in SEEDS]
        better = p.adagrad_rmse_seed_mean < p.adam_rmse_seed_mean and all(v < p.adam_rmse_seed_mean for v in seeds) and int(f.adagrad_better.sum()) >= 4
        worse = p.adagrad_rmse_seed_mean > p.adam_rmse_seed_mean and all(v > p.adam_rmse_seed_mean for v in seeds) and int((~f.adagrad_better).sum()) >= 4
        rule.append({"horizon": h, "adagrad_seed_mean": p.adagrad_rmse_seed_mean, "adam_seed_mean": p.adam_rmse_seed_mean, "seeds_below_adam_mean": int(sum(v < p.adam_rmse_seed_mean for v in seeds)),
                     "folds_compared": len(f), "folds_adagrad_better": int(f.adagrad_better.sum()), "verdict": "better" if better else "worse" if worse else "not distinguishable"})
    rule = pd.DataFrame(rule)
    overall = "better" if (rule.verdict == "better").all() else "worse" if (rule.verdict == "worse").all() else "not better"

    md(pd.DataFrame(check), tab / "G0_same_rows_check")
    md(pooled, tab / "G1_pooled_rmse")
    md(perfold, tab / "G2_per_fold_rmse")
    md(rule, tab / "G3_decision_rule")
    md(pd.DataFrame(diag), tab / "G4_training_diagnostics")
    dec = {"experiment": "E26", "protocol": "docs/GRU_ADAGRAD_PROTOCOL.md", "adagrad_dropout_vs_adam_flood_windows": overall, "per_horizon": rule.to_dict(orient="records"),
           "rule": "better only if, at 1 h and 3 h in >= 10 ft flood windows: seed-mean RMSE lower, all 3 seeds below the Adam seed mean, lower in >= 4 of 6 folds"}
    (out / "decision.json").write_text(json.dumps(dec, indent=2))
    print(f"same-rows check: {len(check)} of {len(check)} subset x horizon rows identical to the saved Phase 1D persistence rows")
    show = pooled[pooled.subset != "flood_windows_rise4"][["subset", "horizon", "adagrad_rmse_seed_mean", "adagrad_seed0", "adagrad_seed1", "adagrad_seed2", "adam_rmse_seed_mean", "adam_seed0", "adam_seed1", "adam_seed2", "ridge_H", "trend_v2"]]
    print(show.to_string(index=False, float_format=lambda v: f"{v:.4f}"))
    print(rule.to_string(index=False, float_format=lambda v: f"{v:.4f}"))
    print("overall:", overall)


if __name__ == "__main__":
    main()
