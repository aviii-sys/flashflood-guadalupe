"""E24 evaluation (docs/TABULAR_FLOOD_PROTOCOL.md). Reads the saved predictions; fits nothing; touches the holdout once.
Writes reports/tabular_flood/{tables/*.csv, tables.md, figures/*.png, decision.json, holdout_predictions.csv.gz, test_predictions_hybrid.csv}."""
import json
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, "src")
from flashflood.tabular_data import TARGET, load_frames, split_indices  # noqa: E402

OUT = Path(os.environ.get("TAB_OUT", "reports/tabular_flood"))  # override only for throwaway pipeline checks
TAB, FIG = OUT / "tables", OUT / "figures"
BASE = ["mean", "sum_linear", "ols", "xgboost"]
DEEP = ["mlp", "tonly", "lonly", "hybrid", "hybrid_perm"]
SEEDS = (0, 1, 2)
B = 2000
NAME = {"mean": "Mean", "sum_linear": "Sum-only linear", "ols": "OLS linear", "xgboost": "XGBoost", "mlp": "MLP",
        "tonly": "Transformer-only", "lonly": "LSTM-only", "hybrid": "Hybrid Transformer+LSTM", "hybrid_perm": "Hybrid, permuted columns"}
C = dict(surface="#fcfcfb", ink="#0b0b0b", ink2="#52514e", grid="#e6e5e1", hybrid="#6250d6", ref="#8d8c88", ols="#1baf7a")
plt.rcParams.update({"figure.facecolor": C["surface"], "axes.facecolor": C["surface"], "savefig.facecolor": C["surface"], "axes.edgecolor": C["grid"],
                     "axes.labelcolor": C["ink2"], "text.color": C["ink"], "xtick.color": C["ink2"], "ytick.color": C["ink2"], "axes.grid": True,
                     "grid.color": C["grid"], "grid.linewidth": 0.6, "axes.spines.top": False, "axes.spines.right": False, "font.size": 8,
                     "axes.titleweight": "bold", "axes.titlelocation": "left"})


def metrics(y, p):
    e = p - y
    rmse = float(np.sqrt(np.mean(e ** 2)))
    return {"R2": float(1 - np.sum(e ** 2) / np.sum((y - y.mean()) ** 2)), "RMSE": rmse, "MAE": float(np.mean(np.abs(e)))}


def load():
    preds, runinfo = {}, {}
    for b in BASE:
        z = np.load(OUT / "baselines" / f"{b}.npz")
        preds[b] = {None: {k: z[k] for k in z.files}}
    for k in DEEP:
        preds[k] = {}
        for s in SEEDS:
            d = OUT / "deep" / f"{k}_s{s}"
            z = np.load(d / "predictions.npz")
            preds[k][s] = {n: z[n] for n in z.files}
            runinfo[(k, s)] = json.loads((d / "run.json").read_text())
    return preds, runinfo


def ensemble(preds, model, split):
    runs = preds[model]
    return np.mean([runs[s][split] for s in runs], axis=0)


def main():
    for p in (TAB, FIG):
        p.mkdir(parents=True, exist_ok=True)
    tr, te, fl, feats = load_frames()
    fit, val, hold = split_indices(len(tr))
    y = tr[TARGET].to_numpy(np.float64)
    truth = {"val": y[val], "holdout": y[hold], "flood": fl[TARGET].to_numpy(np.float64)}
    preds, runinfo = load()
    models = BASE + DEEP

    # T1: every run, every scored split
    rows = []
    for m in models:
        for s, pr in preds[m].items():
            r = {"model": m, "seed": s}
            for split, yt in truth.items():
                for key, v in metrics(yt, pr[split]).items():
                    r[f"{split}_{key}"] = v
            if s is not None:
                info = runinfo[(m, s)]
                r.update(best_epoch=info["best_epoch"], epochs_run=info["epochs_run"], seconds=info["seconds"], n_params=info["n_params"])
            rows.append(r)
    t1 = pd.DataFrame(rows)
    t1.to_csv(TAB / "T1_all_runs.csv", index=False)

    # T2/T3: per model, seed mean +- SD and seed-ensemble (holdout, flood.csv)
    def per_model(split):
        out = []
        for m in models:
            sub = t1[t1.model == m]
            ens = metrics(truth[split], ensemble(preds, m, split))
            r = {"model": m, "name": NAME[m], "n_seeds": len(sub)}
            for key in ("R2", "RMSE", "MAE"):
                r[f"{key}_seed_mean"] = sub[f"{split}_{key}"].mean()
                r[f"{key}_seed_sd"] = sub[f"{split}_{key}"].std(ddof=1) if len(sub) > 1 else np.nan
                r[f"{key}_ensemble"] = ens[key]
            out.append(r)
        return pd.DataFrame(out)

    t2, t3 = per_model("holdout"), per_model("flood")
    t2.to_csv(TAB / "T2_holdout_by_model.csv", index=False)
    t3.to_csv(TAB / "T3_flood_csv_by_model.csv", index=False)

    # T4: paired row bootstrap of holdout RMSE differences, hybrid ensemble minus each comparator (ensemble for deep models)
    yh = truth["holdout"]
    n = len(yh)
    se = {m: (ensemble(preds, m, "holdout") - yh) ** 2 for m in models}
    rng = np.random.default_rng(0)
    S = np.stack([se[m] for m in models])  # models x rows; the same resample is applied to every model (paired)
    bm = np.empty((B, len(models)))
    for b in range(B):
        bm[b] = S @ np.bincount(rng.integers(0, n, n), minlength=n) / n
    boot = {m: np.sqrt(bm[:, i]) for i, m in enumerate(models)}
    rmse = {m: float(np.sqrt(se[m].mean())) for m in models}
    hyb_seed = t1[t1.model == "hybrid"].sort_values("seed")["holdout_RMSE"].to_numpy()
    rows = []
    for m in models:
        if m == "hybrid":
            continue
        d = boot["hybrid"] - boot[m]
        lo, hi = np.percentile(d, [2.5, 97.5])
        ref = float(t1[t1.model == m]["holdout_RMSE"].mean())  # single fit, or deep seed-mean
        delta = rmse["hybrid"] - rmse[m]
        all_seeds = bool((hyb_seed < ref).all())
        rel = -delta / rmse[m]
        if hi < 0 and all_seeds:
            verdict = "better (material, >=1%)" if rel >= 0.01 else "better (small, <1%)"
        elif lo > 0:
            verdict = "worse"
        else:
            verdict = "not distinguishable" if lo <= 0 <= hi else "not better (seeds inconsistent)"
        rows.append({"comparator": m, "name": NAME[m], "hybrid_rmse": rmse["hybrid"], "comparator_rmse": rmse[m], "delta_rmse": delta,
                     "ci_lo": lo, "ci_hi": hi, "relative_change_pct": -100 * rel, "hybrid_seeds_rmse": ";".join(f"{v:.6f}" for v in hyb_seed),
                     "comparator_reference_rmse": ref, "all_3_hybrid_seeds_better": all_seeds, "verdict": verdict})
    t4 = pd.DataFrame(rows)
    t4.to_csv(TAB / "T4_paired_bootstrap_vs_hybrid.csv", index=False)

    # T5: holdout RMSE by true-target decile (where are the errors?), ensembles
    q = pd.qcut(yh, 10, duplicates="drop")
    rows = []
    for m in ["ols", "xgboost", "hybrid"]:
        e = ensemble(preds, m, "holdout") - yh
        for k, g in pd.Series(e).groupby(np.asarray(q.codes)):
            rows.append({"model": m, "target_bin": str(q.categories[k]), "n": len(g), "RMSE": float(np.sqrt(np.mean(g ** 2))), "bias": float(g.mean())})
    t5 = pd.DataFrame(rows)
    t5.to_csv(TAB / "T5_holdout_error_by_target_decile.csv", index=False)

    # Outputs: holdout predictions and test predictions (hybrid seed-ensemble, sample-submission format)
    hp = pd.DataFrame({"id": tr["id"].to_numpy()[hold], "y_true": yh, **{f"pred_{m}": ensemble(preds, m, "holdout") for m in models}})
    hp.to_csv(OUT / "holdout_predictions.csv.gz", index=False, float_format="%.6f")
    sub = pd.read_csv("archive/sample_submission.csv", usecols=["id"])
    assert (sub["id"].to_numpy() == te["id"].to_numpy()).all(), "test.csv and sample_submission.csv ids differ in order"
    ptest = ensemble(preds, "hybrid", "test")
    pd.DataFrame({"id": te["id"], TARGET: ptest}).to_csv(OUT / "test_predictions_hybrid.csv", index=False, float_format="%.6f")
    test_summary = {"rows": int(len(ptest)), "min": float(ptest.min()), "max": float(ptest.max()), "mean": float(ptest.mean()),
                    "corr_with_ols_test_prediction": float(np.corrcoef(ptest, ensemble(preds, "ols", "test"))[0, 1])}

    decision = {"protocol": "docs/TABULAR_FLOOD_PROTOCOL.md", "note": "Side experiment E24; not part of the USGS 08167500 flash-flood study. Exploratory.",
                "holdout_rows": n, "bootstrap_resamples": B,
                "hybrid_vs": {r.comparator: {"delta_rmse": r.delta_rmse, "ci": [r.ci_lo, r.ci_hi], "relative_change_pct": r.relative_change_pct,
                                             "all_3_seeds_better": r.all_3_hybrid_seeds_better, "verdict": r.verdict} for r in t4.itertuples()},
                "test_predictions": test_summary}
    (OUT / "decision.json").write_text(json.dumps(decision, indent=2))

    # Figures
    order = [m for m in models if m != "mean"]
    fig, ax = plt.subplots(figsize=(7.6, 3.6), constrained_layout=True)
    for j, m in enumerate(order):
        sub_ = t1[t1.model == m]
        col = C["hybrid"] if m == "hybrid" else C["ref"]
        ax.plot(sub_["holdout_RMSE"], [j] * len(sub_), "o", ms=6 if len(sub_) == 1 else 4, color=col, alpha=0.9 if len(sub_) == 1 else 0.6)
        if len(sub_) > 1:
            ax.plot([rmse[m]], [j], "D", ms=6, color=col, markeredgecolor=C["ink"], markeredgewidth=0.6)
    ax.set_yticks(range(len(order)), [NAME[m] for m in order])
    ax.invert_yaxis()
    ax.set_xlabel("Holdout RMSE (FloodProbability units; lower is better)")
    ax.set_title(f"Holdout RMSE, {n:,} rows. Dots: single fit or each seed; diamond: 3-seed ensemble.\nMean baseline ({rmse['mean']:.4f}) omitted.",
                 fontsize=8)
    fig.savefig(FIG / "fig1_holdout_rmse.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.6, 3.2), constrained_layout=True)
    t4p = t4[t4.comparator != "mean"].reset_index(drop=True)
    for j, r in t4p.iterrows():
        ax.errorbar(r.delta_rmse, j, xerr=[[r.delta_rmse - r.ci_lo], [r.ci_hi - r.delta_rmse]], fmt="o", color=C["hybrid"], capsize=3, ms=4)
    ax.axvline(0, color=C["ink2"], lw=1)
    ax.set_yticks(range(len(t4p)), [NAME[m] for m in t4p.comparator])
    ax.invert_yaxis()
    ax.set_xlabel("Hybrid RMSE minus comparator RMSE (negative = hybrid better)")
    ax.set_title("Hybrid ensemble minus comparator, holdout RMSE: paired row bootstrap 95% interval", fontsize=8)
    fig.savefig(FIG / "fig2_paired_differences.png", dpi=150)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(8, 3.8), constrained_layout=True, sharex=True, sharey=True)
    lim = (min(yh.min(), 0.25), max(yh.max(), 0.75))
    for ax, m in zip(axes, ["ols", "hybrid"]):
        p = ensemble(preds, m, "holdout")
        ax.hexbin(yh, p, gridsize=60, bins="log", cmap="Purples", mincnt=1, extent=(*lim, *lim))
        ax.plot(lim, lim, color=C["ink2"], lw=1)
        ax.set_title(f"{NAME[m]}: R² {metrics(yh, p)['R2']:.4f}")
        ax.set_xlabel("True FloodProbability")
    axes[0].set_ylabel("Predicted (holdout)")
    fig.savefig(FIG / "fig3_predicted_vs_true.png", dpi=150)
    plt.close(fig)

    fig, axes = plt.subplots(1, len(DEEP), figsize=(13, 2.8), constrained_layout=True, sharey=True)
    for ax, m in zip(axes, DEEP):
        for s in SEEDS:
            h = pd.DataFrame(runinfo[(m, s)]["history"])
            ax.plot(h.epoch, h.val_mse, color=C["hybrid"] if m == "hybrid" else C["ref"], lw=1.2, alpha=0.5 + 0.2 * s)
        ax.set_title(NAME[m])
        ax.set_xlabel("epoch")
    axes[0].set_ylabel("validation MSE (standardized target)")
    fig.savefig(FIG / "fig4_validation_curves.png", dpi=150)
    plt.close(fig)

    # tables.md for the report
    def md(df, cols, fmt):
        d = df[cols].copy()
        for c, f in fmt.items():
            d[c] = d[c].map(lambda v: "" if pd.isna(v) else format(v, f))
        return d.to_markdown(index=False)

    parts = ["## Holdout, per model (T2)", md(t2, ["name", "n_seeds", "R2_seed_mean", "R2_seed_sd", "R2_ensemble", "RMSE_seed_mean", "RMSE_seed_sd", "RMSE_ensemble", "MAE_ensemble"],
                                                {"R2_seed_mean": ".5f", "R2_seed_sd": ".1e", "R2_ensemble": ".5f", "RMSE_seed_mean": ".6f", "RMSE_seed_sd": ".1e", "RMSE_ensemble": ".6f", "MAE_ensemble": ".6f"}),
             "## Hybrid ensemble vs each comparator, holdout (T4)", md(t4, ["name", "hybrid_rmse", "comparator_rmse", "delta_rmse", "ci_lo", "ci_hi", "relative_change_pct", "all_3_hybrid_seeds_better", "verdict"],
                                                                       {"hybrid_rmse": ".6f", "comparator_rmse": ".6f", "delta_rmse": ".6f", "ci_lo": ".6f", "ci_hi": ".6f", "relative_change_pct": ".2f"}),
             "## flood.csv check, per model (T3)", md(t3, ["name", "R2_seed_mean", "R2_seed_sd", "R2_ensemble", "RMSE_ensemble"], {"R2_seed_mean": ".5f", "R2_seed_sd": ".1e", "R2_ensemble": ".5f", "RMSE_ensemble": ".6f"}),
             "## Holdout error by true-target decile (T5)", md(t5, ["model", "target_bin", "n", "RMSE", "bias"], {"RMSE": ".5f", "bias": ".5f"}),
             "## Deep runs (T1)", md(t1[t1.seed.notna()], ["model", "seed", "holdout_R2", "holdout_RMSE", "val_RMSE", "best_epoch", "epochs_run", "seconds", "n_params"],
                                     {"holdout_R2": ".5f", "holdout_RMSE": ".6f", "val_RMSE": ".6f"}),
             "## Test predictions (hybrid 3-seed ensemble)", "```\n" + json.dumps(test_summary, indent=2) + "\n```"]
    (OUT / "tables.md").write_text("\n\n".join(parts) + "\n")
    print((OUT / "tables.md").read_text()[:6000])


if __name__ == "__main__":
    main()
