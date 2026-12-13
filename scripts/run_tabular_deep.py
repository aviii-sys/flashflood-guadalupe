"""E24 deep models (docs/TABULAR_FLOOD_PROTOCOL.md): MLP, Transformer-only, LSTM-only, hybrid, hybrid with permuted column order;
seeds 0-2. Resumable: a run with predictions.npz is skipped.
Writes reports/tabular_flood/deep/<kind>_s<seed>/{predictions.npz, run.json}; predictions are in original target units.
--timing runs one short epoch per kind (no files written, validation metrics not printed) to estimate the cost."""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, "src")
from flashflood.tabular_data import TARGET, Standardizer, load_frames, split_indices  # noqa: E402
from flashflood.tabular_hybrid import KINDS, build, predict, train  # noqa: E402

OUT = Path("reports/tabular_flood/deep")
SEEDS = (0, 1, 2)


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kinds", default=",".join(KINDS))
    ap.add_argument("--seeds", default=",".join(map(str, SEEDS)))
    ap.add_argument("--timing", action="store_true")
    a = ap.parse_args()
    kinds = a.kinds.split(",")
    seeds = [int(s) for s in a.seeds.split(",")]
    dev = torch.device("mps" if torch.backends.mps.is_available() else "cpu")

    tr, te, fl, feats = load_frames()
    fit, val, hold = split_indices(len(tr))
    X = tr[feats].to_numpy(np.float64)
    y = tr[TARGET].to_numpy(np.float64)
    xs, ys = Standardizer(X[fit]), Standardizer(y[fit])

    def T(a):
        return torch.as_tensor(np.asarray(a, np.float32), device=dev)

    xf, yf = T(xs.transform(X[fit])), T(ys.transform(y[fit]))
    xv, yv = T(xs.transform(X[val])), T(ys.transform(y[val]))
    others = {"holdout": T(xs.transform(X[hold])), "flood": T(xs.transform(fl[feats].to_numpy(np.float64))),
              "test": T(xs.transform(te[feats].to_numpy(np.float64)))}
    log(f"device {dev}; fit {len(fit)}, validation {len(val)}, holdout {len(hold)}, flood {len(fl)}, test {len(te)}")

    if a.timing:
        for k in kinds:
            m = build(k, len(feats), 0).to(dev)
            t0 = time.time()
            train(m, xf, yf, xv, yv, seed=0, max_epochs=1, patience=1, max_rows_per_epoch=100_000, log=lambda s: None)
            dt = time.time() - t0
            log(f"timing {k}: {dt:.1f}s per 100k rows -> about {dt * len(fit) / 100_000:.0f}s per full epoch")
        return

    OUT.mkdir(parents=True, exist_ok=True)
    for k in kinds:
        for s in seeds:
            d = OUT / f"{k}_s{s}"
            if (d / "predictions.npz").exists():
                log(f"skip {d.name} (done)")
                continue
            d.mkdir(parents=True, exist_ok=True)
            log(f"=== {d.name}")
            m = build(k, len(feats), s).to(dev)
            info = train(m, xf, yf, xv, yv, seed=s, log=log)
            preds = {"val": ys.inverse(predict(m, xv).astype(np.float64))}
            for name, x in others.items():
                preds[name] = ys.inverse(predict(m, x).astype(np.float64))
            np.savez_compressed(d / "predictions.npz", **preds)
            info.update({"kind": k, "seed": s, "device": str(dev), "torch": torch.__version__,
                         "config": {"d": 32, "heads": 4, "layers": 2, "ff": 64, "lstm_hidden": 64, "head_hidden": 64, "dropout": 0.0,
                                    "lr": 1e-3, "batch": 2048, "max_epochs": 30, "patience": 4, "clip": 1.0},
                         "order": m.order.cpu().tolist() if hasattr(m, "order") else None})
            (d / "run.json").write_text(json.dumps(info, indent=2))
            log(f"saved {d.name}: best epoch {info['best_epoch']} of {info['epochs_run']}, {info['seconds']}s, {info['n_params']} params")
    log("ALL DEEP RUNS DONE")


if __name__ == "__main__":
    main()
