"""E28: flood classifier on the target-class label "stage reaches 10 ft within the next k steps" (docs/FLOOD_CLASSIFIER_PROTOCOL.md).

Logistic regression and an XGBoost classifier on the Phase 1D stage-only features and folds, compared with two rules that need no training:
the current stage (>= 10 ft now) and the retrained Phase 1D ridge forecast (forecast stage >= 10 ft). Row-level PR-AUC on all rows and on
not-yet-flooding rows, Table 5.5-style event detection, storm-cluster bootstrap intervals.

CPU only (no PyTorch: XGBoost and PyTorch crash in one process on this machine). Resumable per fold and horizon.
    python scripts/run_flood_classifier.py                # full run
    python scripts/run_flood_classifier.py --quick        # smoke test: fold 1, few trees, 50 resamples, writes to reports/flood_classifier_quick
"""
import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from flashflood import data, experiment, folds, models, oof

THR_FT = data.FLOOD_FT
HORIZONS = {"1h": 4, "3h": 12}
C_GRID = (0.01, 0.1, 1.0)
DEPTHS = (3, 5)
P_GRID = np.round(np.arange(0.05, 0.951, 0.05), 2)
MIN_VAL_POS = 20
MODELS = ["stage_now", "ridge_rule", "logit", "xgb_clf"]
PROB_MODELS = ["logit", "xgb_clf"]
CHUNK = 20                     # bootstrap resamples per batch (memory: CHUNK x rows x 8 bytes, several copies)


def log(m):
    print(f"[{time.strftime('%H:%M:%S')}] {m}", flush=True)


def md(df: pd.DataFrame, tab: Path, name: str) -> None:
    df.to_csv(tab / f"{name}.csv", index=False)
    (tab / f"{name}.md").write_text(df.to_markdown(index=False, floatfmt=".4g"))


def weighted_ap(y: np.ndarray, score: np.ndarray, w: np.ndarray, order: np.ndarray, last_of_tie: np.ndarray) -> np.ndarray:
    """Average precision (sklearn definition, ties grouped) for several weight vectors at once. w: (B, n) or (n,). order sorts score descending;
    last_of_tie marks the last position of each group of equal scores in that order."""
    w = np.atleast_2d(w)[:, order]
    ys = y[order].astype(float)
    tp = np.cumsum(w * ys, axis=1)[:, last_of_tie]
    fp = np.cumsum(w * (1 - ys), axis=1)[:, last_of_tie]
    prec = np.divide(tp, tp + fp, out=np.zeros_like(tp), where=(tp + fp) > 0)
    rec_step = np.diff(np.concatenate([np.zeros((tp.shape[0], 1)), tp], axis=1), axis=1)
    tot = tp[:, -1]
    return np.divide((rec_step * prec).sum(axis=1), tot, out=np.full(len(tot), np.nan), where=tot > 0)


def ap_prep(score: np.ndarray):
    order = np.argsort(-score, kind="mergesort")
    s = score[order]
    last = np.r_[s[1:] != s[:-1], True]
    return order, np.where(last)[0]


def best_threshold(y: np.ndarray, p: np.ndarray) -> tuple:
    best = (-1.0, 0.5)
    for t in P_GRID:
        a = p >= t
        tp, fp, fn = int((a & (y == 1)).sum()), int((a & (y == 0)).sum()), int((~a & (y == 1)).sum())
        f1 = 2 * tp / (2 * tp + fp + fn) if tp else 0.0
        if f1 > best[0]:
            best = (f1, float(t))
    return best[1], best[0]


def logloss(y, p) -> float:
    p = np.clip(p, 1e-7, 1 - 1e-7)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def fit_fold(ctx, r, h, k, lab, Xlin, Xraw, quick, rdir: Path) -> None:
    idx = ctx.s.index
    tr, va, te = folds.fold_masks(idx, r)
    known = ~np.isnan(lab)
    base = ctx.elig[h] & known
    trm, vam, tem = base & tr, base & va, base & te
    ytr, yva = lab[trm].astype(int), lab[vam].astype(int)
    n_val_pos = int(yva.sum())
    fallback = n_val_pos < MIN_VAL_POS
    cfg = {"experiment": "E28 flood classifier", "fold": int(r.fold), "horizon": h, "k_steps": k, "threshold_ft": THR_FT,
           "train_rows": int(trm.sum()), "train_pos": int(ytr.sum()), "val_rows": int(vam.sum()), "val_pos": n_val_pos,
           "test_rows": int(tem.sum()), "test_pos": int(lab[tem].sum()), "validation_fallback": fallback, "quick": quick}
    out = {}
    # logistic regression, class-balanced
    if fallback:
        lg = models.fit_logit(Xlin[trm], ytr, c=0.1, class_weight="balanced")
        cfg["logit_C"] = 0.1
    else:
        best = None
        for c in C_GRID:
            m = models.fit_logit(Xlin[trm], ytr, c=c, class_weight="balanced")
            ll = logloss(yva, m.predict_proba(Xlin[vam])[:, 1])
            if best is None or ll < best[0]:
                best = (ll, c, m)
        _, cfg["logit_C"], lg = best
    # XGBoost classifier
    spw = (len(ytr) - ytr.sum()) / max(1, ytr.sum())
    n_est = 40 if quick else 600
    if fallback:
        xg, nt = models.fit_xgb_clf(Xraw[trm], ytr, depth=3, spw=spw, n_estimators=40 if quick else 200)
        cfg.update(xgb_depth=3, xgb_trees=nt)
    else:
        best = None
        for d in DEPTHS:
            m, nt = models.fit_xgb_clf(Xraw[trm], ytr, depth=d, spw=spw, x_val=Xraw[vam], y_val=yva, n_estimators=n_est)
            ll = logloss(yva, m.predict_proba(Xraw[vam])[:, 1])
            if best is None or ll < best[0]:
                best = (ll, d, nt, m)
        _, d, nt, xg = best
        cfg.update(xgb_depth=d, xgb_trees=nt)
    cfg["xgb_scale_pos_weight"] = float(spw)
    # thresholds: validation F1, or training F1 when validation has too few positives
    sel_m, sel_y = (trm, ytr) if fallback else (vam, yva)
    for name, mdl, X in (("logit", lg, Xlin), ("xgb_clf", xg, Xraw)):
        thr, f1 = best_threshold(sel_y, mdl.predict_proba(X[sel_m])[:, 1])
        cfg[f"{name}_threshold"], cfg[f"{name}_selection_f1"] = thr, f1
        out[f"p_{name}"] = mdl.predict_proba(X[tem])[:, 1].astype(np.float32)
    cfg["threshold_chosen_on"] = "training rows (fallback)" if fallback else "validation rows"
    test_idx = np.where(tem)[0]
    np.savez_compressed(rdir / "predictions.npz", test_idx=test_idx, **out)
    (rdir / "config.json").write_text(json.dumps(cfg, indent=2))
    log(f"fold {r.fold} {h}: train {cfg['train_rows']} ({cfg['train_pos']} pos), val pos {n_val_pos}{' FALLBACK' if fallback else ''}, "
        f"test {cfg['test_rows']} ({cfg['test_pos']} pos); C={cfg['logit_C']}, xgb depth {cfg['xgb_depth']} x {cfg['xgb_trees']}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--out", default=None)
    ap.add_argument("--ridge-runs", default="reports/phase1d_rerun/runs", help="Phase 1D runs holding fold{k}_classical/predictions.npz")
    a = ap.parse_args()
    out = Path(a.out or ("reports/flood_classifier_quick" if a.quick else "reports/flood_classifier"))
    runs, tab = out / "runs", out / "tables"
    runs.mkdir(parents=True, exist_ok=True)
    tab.mkdir(parents=True, exist_ok=True)
    B = 50 if a.quick else 1000

    ctx = experiment.build_context()
    n, idx = ctx.n, ctx.s.index
    spec = oof.fold_spec()
    if a.quick:
        spec = spec[spec.fold == 1]
    Hcols = list(ctx.H.columns)
    Xraw = ctx.H[Hcols].values.astype(np.float32)
    Xlin = data.prep_linear(ctx.H, Hcols).astype(np.float32)
    labels = {h: data.flood_within(ctx.s, k, THR_FT).astype("float").to_numpy() for h, k in HORIZONS.items()}
    ridge = oof.classical_changes(n, models=("ridge_H",), folds_=list(spec.fold), root=Path(a.ridge_runs))

    for h, k in HORIZONS.items():
        for r in spec.itertuples():
            rdir = runs / f"fold{r.fold}_h{h}"
            if (rdir / "predictions.npz").exists():
                continue
            rdir.mkdir(parents=True, exist_ok=True)
            fit_fold(ctx, r, h, k, labels[h], Xlin, Xraw, a.quick, rdir)

    # ---------------- pooled out-of-fold evaluation
    fold_of = oof.fold_of_array(idx, spec)
    years = (idx[-1] - spec.test_start.min()).days / 365.25
    ev10 = ctx.ev_all["experimental_stage_10ft"]
    ev10 = ev10[fold_of[ev10.i0.values] > 0].reset_index(drop=True)
    rng = np.random.default_rng(0)
    f1_rows, f2_rows, f3_rows, f4_rows, decision = [], [], [], [], {}
    for h, k in HORIZONS.items():
        lab = labels[h]
        S = {m: np.full(n, np.nan) for m in MODELS}
        thr = {}
        for r in spec.itertuples():
            z = np.load(runs / f"fold{r.fold}_h{h}" / "predictions.npz")
            c = json.loads((runs / f"fold{r.fold}_h{h}" / "config.json").read_text())
            for m in PROB_MODELS:
                S[m][z["test_idx"]] = z[f"p_{m}"]
                thr[(m, int(r.fold))] = c[f"{m}_threshold"]
        ev_rows = np.isfinite(S["logit"])                                   # eligible held-out rows with a known label
        S["stage_now"] = np.where(ev_rows, ctx.sv, np.nan)
        S["ridge_rule"] = np.where(ev_rows, ctx.sv + ridge[("ridge_H", h)], np.nan)
        assert np.isfinite(S["ridge_rule"][ev_rows]).all()
        alarm = {"stage_now": S["stage_now"] >= THR_FT, "ridge_rule": S["ridge_rule"] >= THR_FT}
        for m in PROB_MODELS:
            t_row = np.array([thr.get((m, f), np.nan) for f in fold_of])
            alarm[m] = np.where(ev_rows, S[m] >= t_row, False)
        subsets = {"all": ev_rows, "not_yet_flooding": ev_rows & (ctx.sv < THR_FT)}
        for sub, sm in subsets.items():
            y = lab[sm].astype(int)
            g = ctx.groups[sm]
            ug, inv = np.unique(g, return_inverse=True)
            draws = rng.integers(0, len(ug), size=(B, len(ug)))
            W = np.zeros((B, len(ug)))
            np.add.at(W, (np.repeat(np.arange(B), len(ug)), draws.ravel()), 1.0)
            ap_boot = {}
            for m in MODELS:
                sc = S[m][sm]
                order, last = ap_prep(sc)
                ap_pt = float(weighted_ap(y, sc, np.ones(len(y)), order, last)[0])
                ap_boot[m] = np.concatenate([weighted_ap(y, sc, W[b0:b0 + CHUNK][:, inv], order, last) for b0 in range(0, B, CHUNK)])
                a_ = alarm[m][sm]
                tp, fp, fn = int((a_ & (y == 1)).sum()), int((a_ & (y == 0)).sum()), int((~a_ & (y == 1)).sum())
                f1_rows.append({"horizon": h, "subset": sub, "model": m, "rows": int(len(y)), "positives": int(y.sum()),
                                "storm_clusters_with_pos": int(len(np.unique(g[y == 1]))), "pr_auc": ap_pt,
                                "pr_auc_ci_lo": float(np.nanpercentile(ap_boot[m], 2.5)), "pr_auc_ci_hi": float(np.nanpercentile(ap_boot[m], 97.5)),
                                "roc_auc": float(roc_auc_score(y, sc)) if 0 < y.sum() < len(y) else np.nan,
                                "brier": float(np.mean((sc - y) ** 2)) if m in PROB_MODELS else np.nan,
                                "alarm_tp": tp, "alarm_fp": fp, "alarm_fn": fn, "precision": tp / (tp + fp) if tp + fp else np.nan,
                                "recall_pod": tp / (tp + fn) if tp + fn else np.nan, "csi": tp / (tp + fp + fn) if tp + fp + fn else np.nan})
            for m in PROB_MODELS:
                for ref in ("ridge_rule", "stage_now"):
                    d = ap_boot[m] - ap_boot[ref]
                    pt = [x["pr_auc"] for x in f1_rows if x["horizon"] == h and x["subset"] == sub and x["model"] == m][0] - \
                         [x["pr_auc"] for x in f1_rows if x["horizon"] == h and x["subset"] == sub and x["model"] == ref][0]
                    lo, hi = float(np.nanpercentile(d, 2.5)), float(np.nanpercentile(d, 97.5))
                    f2_rows.append({"horizon": h, "subset": sub, "model": m, "reference": ref, "pr_auc_diff": pt, "ci_lo": lo, "ci_hi": hi,
                                    "interval_excludes_zero": bool(lo > 0 or hi < 0)})
        # event detection, Table 5.5 matching (alarm targeted k steps ahead)
        for m in MODELS:
            summ, _ = experiment.detect(ctx, alarm[m] & ev_rows, ev10, k, ev_rows, years)
            if summ:
                f3_rows.append({"horizon": h, "model": m, **summ})
        # per fold PR-AUC, not-yet-flooding rows
        for r in spec.itertuples():
            sm = subsets["not_yet_flooding"] & (fold_of == r.fold)
            y = lab[sm].astype(int)
            for m in MODELS:
                sc = S[m][sm]
                o, l_ = ap_prep(sc)
                f4_rows.append({"horizon": h, "fold": int(r.fold), "model": m, "rows": int(len(y)), "positives": int(y.sum()),
                                "pr_auc": float(weighted_ap(y, sc, np.ones(len(y)), o, l_)[0]) if y.sum() else np.nan})
    f1, f2, f3, f4 = map(pd.DataFrame, (f1_rows, f2_rows, f3_rows, f4_rows))
    for df, name in ((f1, "F1_row_metrics"), (f2, "F2_paired_prauc"), (f3, "F3_event_detection"), (f4, "F4_per_fold")):
        md(df, tab, name)

    # ---------------- decision rule (1 h only)
    for m in PROB_MODELS:
        dd = f2[(f2.horizon == "1h") & (f2.subset == "not_yet_flooding") & (f2.model == m) & (f2.reference == "ridge_rule")].iloc[0]
        a_ok = bool(dd.pr_auc_diff > 0 and dd.ci_lo > 0)
        e_m = f3[(f3.horizon == "1h") & (f3.model == m)]
        e_r = f3[(f3.horizon == "1h") & (f3.model == "ridge_rule")]
        b_ok = bool(len(e_m) and len(e_r) and e_m.early_hits.iloc[0] >= e_r.early_hits.iloc[0]
                    and e_m.false_alarm_episodes.iloc[0] <= e_r.false_alarm_episodes.iloc[0])
        decision[m] = {"a_prauc_not_yet_flooding_better_ci_excludes_zero": a_ok, "pr_auc_diff": float(dd.pr_auc_diff), "ci": [float(dd.ci_lo), float(dd.ci_hi)],
                       "b_events_at_least_as_many_early_hits_no_more_false_alarms": b_ok,
                       "early_hits": [int(e_m.early_hits.iloc[0]) if len(e_m) else None, int(e_r.early_hits.iloc[0]) if len(e_r) else None],
                       "false_alarm_episodes": [int(e_m.false_alarm_episodes.iloc[0]) if len(e_m) else None, int(e_r.false_alarm_episodes.iloc[0]) if len(e_r) else None],
                       "verdict": "better than the ridge forecast rule" if (a_ok and b_ok) else "no demonstrated gain"}
    decision["_note"] = "Exploratory (retrospective CV). Rule fixed in docs/FLOOD_CLASSIFIER_PROTOCOL.md before fitting. early_hits / false_alarm_episodes: [classifier, ridge rule]."
    (out / "decision.json").write_text(json.dumps(decision, indent=2))

    show = f1[f1.horizon == "1h"][["subset", "model", "rows", "positives", "pr_auc", "pr_auc_ci_lo", "pr_auc_ci_hi", "roc_auc", "precision", "recall_pod", "csi"]]
    ev = f3[["horizon", "model", "n_events", "early_hits", "misses", "false_alarm_episodes", "median_lead_h"]] if len(f3) else f3
    txt = ["# E28 flood classifier: summary (exploratory)", "",
           f"Label: stage >= {THR_FT:g} ft within the next 1 h (primary) / 3 h. Protocol: docs/FLOOD_CLASSIFIER_PROTOCOL.md. Folds: Phase 1D. {B} storm-cluster resamples.", "",
           "## 1 h, row level", show.to_markdown(index=False, floatfmt=".3f"), "",
           "## Event detection (>= 10 ft events, Table 5.5 matching)", ev.to_markdown(index=False, floatfmt=".2f") if len(ev) else "(none)", "",
           "## Decision (1 h)"] + [f"- **{m}**: {decision[m]['verdict']} (PR-AUC difference vs ridge rule on not-yet-flooding rows "
                                   f"{decision[m]['pr_auc_diff']:+.3f}, 95% CI [{decision[m]['ci'][0]:+.3f}, {decision[m]['ci'][1]:+.3f}]; early hits "
                                   f"{decision[m]['early_hits'][0]} vs {decision[m]['early_hits'][1]}, false-alarm episodes {decision[m]['false_alarm_episodes'][0]} vs "
                                   f"{decision[m]['false_alarm_episodes'][1]})" for m in PROB_MODELS]
    (out / "SUMMARY.md").write_text("\n".join(txt) + "\n")
    log(f"done -> {out}")
    print("\n".join(txt))


if __name__ == "__main__":
    main()
