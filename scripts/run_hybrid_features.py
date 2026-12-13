"""E27: hybrid Transformer+LSTM (setting S0) with extra inputs (discharge, ERA5 rainfall, seven upstream gauges, season) on the six Phase 1D
folds, per docs/HYBRID_FEATURES_PROTOCOL.md. Same training recipe, rows, targets and folds as the stage-only E23 main runs; only the inputs differ.
Resumable; writes only under --out.
Usage (project root): PYTHONPATH=src python scripts/run_hybrid_features.py [--seeds 0,1,2 --out reports/hybrid_features --quick --folds 1,2]
"""
import argparse
import json
import platform
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from flashflood import data, dl, experiment, feature_seq, folds, hybrid

sys.path.insert(0, str(Path(__file__).parent))
from run_hybrid_h1 import MIN_HISTORY, log, sha256_file, write_manifest  # noqa: E402

HZ = experiment.HZ


class Setup:
    def __init__(self, out: Path, quick: bool, fold_list, upstream_dir: str):
        self.out, self.quick = out, quick
        self.device = "mps" if torch.backends.mps.is_available() else "cpu"
        self.ctx = experiment.build_context()
        self.idx, self.pos = self.ctx.s.index, np.arange(self.ctx.n)
        self.spec = folds.design_folds(self.idx, self.ctx.clusters)
        saved = pd.read_csv("reports/phase1d/fold_specification.csv", parse_dates=["train_start", "train_end", "val_start", "val_end", "test_start", "test_end"])
        for c in ("train_end", "val_start", "val_end", "test_start", "test_end"):
            assert (pd.to_datetime(self.spec[c], utc=True).values == pd.to_datetime(saved[c], utc=True).values).all(), f"fold specification differs from Phase 1D in {c}"
        reg = data.load_stage()
        assert reg.index.equals(self.idx)
        up = feature_seq.load_upstream(upstream_dir, self.idx)
        self.step, self.static = feature_seq.build_inputs(self.idx, reg.q_cfs, data.load_rain_hourly(), up)
        out.mkdir(parents=True, exist_ok=True)
        self.spec.to_csv(out / "fold_specification.csv", index=False)
        cov = self.step.notna().groupby(np.searchsorted(self.spec.test_start.values.astype("datetime64[ns]"), self.idx.tz_convert(None).values.astype("datetime64[ns]"), side="right")).mean()
        cov.index.name = "block (0 = before fold 1 test)"
        cov.round(4).to_csv(out / "input_coverage_by_block.csv")
        log("input availability by block:\n" + cov.round(3).to_string())
        self.fold_list = fold_list or list(range(1, 7))
        self.any_elig = np.zeros(self.ctx.n, bool)
        for h in HZ:
            self.any_elig |= self.ctx.elig[h]
        self.kw = dict(max_epochs=2, rows_per_epoch=20000) if quick else dict(max_epochs=40, patience=6, rows_per_epoch=120000)
        self.env = {"python": platform.python_version(), "torch": torch.__version__, "device": self.device, "platform": platform.platform(), "numpy": np.__version__, "pandas": pd.__version__}
        self._cache = {}

    def fold(self, r):
        if r.fold in self._cache:
            return self._cache[r.fold]
        tr, va, te = folds.fold_masks(self.idx, r)
        train_idx = np.where(self.any_elig & tr & (self.pos >= MIN_HISTORY))[0]
        val_idx = np.where(self.any_elig & va)[0]
        test_idx = np.where(self.any_elig & te)[0]
        sigma = np.array([np.nanstd(self.ctx.tg[h][self.ctx.elig[h] & tr]) for h in HZ], dtype=np.float32)
        Y = np.stack([np.nan_to_num(self.ctx.tg[h], nan=0.0) for h in HZ], axis=1).astype(np.float32) / sigma
        Mk = np.stack([self.ctx.elig[h] for h in HZ], axis=1).astype(np.float32)
        sd = feature_seq.FeatureSeqData(self.ctx.sv, self.device, self.step, self.static, window=96)
        sd.fit_stats(train_idx)                                       # per fold, training windows only
        d = {"train_idx": train_idx, "val_idx": val_idx, "test_idx": test_idx, "sigma": sigma, "sd": sd, "Y": torch.tensor(Y, device=self.device),
             "M": torch.tensor(Mk, device=self.device), "sig_t": torch.tensor(sigma, device=self.device)}
        self._cache = {r.fold: d}
        return d


def run_one(S: Setup, r, directory: Path, cfg: hybrid.HybridCfg, seed: int) -> None:
    if (directory / "predictions.npz").exists():
        return
    directory.mkdir(parents=True, exist_ok=True)
    fd = S.fold(r)
    sd = fd["sd"]
    t0 = time.time()
    net, hist = hybrid.train_run_hybrid(cfg, seed, sd, fd["Y"], fd["M"], fd["train_idx"], fd["val_idx"], log=lambda *_: None, in_ch=sd.in_ch, static_dim=sd.static_dim, **S.kw)
    pt = dl.predict(net, sd, fd["test_idx"], fd["sig_t"])
    torch.save(net.state_dict(), directory / "checkpoint.pt")
    np.savez_compressed(directory / "predictions.npz", test_idx=fd["test_idx"], pred_test=pt.astype(np.float32))
    best = min(hist, key=lambda x: x["val_loss"])
    c = {"experiment": "E27 hybrid with extra inputs", "fold": r.fold, "kind": "hybrid_features", "setting": cfg.as_dict(), "seed": seed, "n_params": net.n_params(),
         "inputs": {"step": sd.step_names, "static": sd.static_names, "in_ch": sd.in_ch, "static_dim": sd.static_dim, "upstream_delay_steps": feature_seq.UPSTREAM_DELAY_STEPS},
         "optimizer": cfg.optimizer, "batch": 512, "grad_clip": 1.0, "max_epochs": S.kw["max_epochs"], "patience": S.kw.get("patience"), "rows_per_epoch": S.kw["rows_per_epoch"],
         "epochs_run": len(hist), "best_epoch": best["epoch"], "best_val_scaled_loss": best["val_loss"], "final_val_loss": hist[-1]["val_loss"], "train_seconds": round(time.time() - t0, 1),
         "min_history_steps_for_training_rows": MIN_HISTORY, "norm_stats_fit_on_fold_train_only": sd.stats, "sigma_ft": dict(zip(HZ, map(float, fd["sigma"]))),
         "rows": {"train": len(fd["train_idx"]), "val": len(fd["val_idx"]), "test": len(fd["test_idx"])},
         "boundaries": {k_: str(getattr(r, k_)) for k_ in ("train_start", "train_end", "val_start", "val_end", "test_start", "test_end")}, "environment": S.env,
         "checkpoint_sha256": sha256_file(directory / "checkpoint.pt"), "predictions_sha256": sha256_file(directory / "predictions.npz"), "quick": S.quick}
    (directory / "config.json").write_text(json.dumps(c, indent=2))
    (directory / "history.json").write_text(json.dumps(hist, indent=2))
    log(f"saved {directory.name}: best epoch {best['epoch']} val {best['val_loss']:.4f} in {c['train_seconds']}s ({c['epochs_run']} epochs, {c['n_params']} params)")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="reports/hybrid_features")
    ap.add_argument("--seeds", default="0,1,2")
    ap.add_argument("--upstream-dir", default="data/raw/upstream/full_iv")
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--folds", default="")
    a = ap.parse_args()
    out = Path(a.out)
    S = Setup(out, a.quick, [int(x) for x in a.folds.split(",")] if a.folds else None, a.upstream_dir)
    cfg = hybrid.SETTINGS["S0"]                                       # the setting E23 selected on validation; not re-selected here
    for seed in [int(x) for x in a.seeds.split(",")]:
        for r in S.spec.itertuples():
            if r.fold in S.fold_list:
                log(f"=== fold {r.fold}, seed {seed}")
                run_one(S, r, out / "runs" / f"fold{r.fold}_hybridF_S0_s{seed}", cfg, seed)
    write_manifest(out / "runs")
    log("done")


if __name__ == "__main__":
    main()
