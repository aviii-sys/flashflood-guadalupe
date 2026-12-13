"""E24 baselines (docs/TABULAR_FLOOD_PROTOCOL.md): mean, sum-only linear, OLS, XGBoost. No torch import here
(torch and xgboost crash when loaded in the same process on this machine).
Writes reports/tabular_flood/baselines/<name>.npz with predictions for validation, holdout, flood.csv and test.csv (original units)."""
import json
import sys
import time
from pathlib import Path

import numpy as np
import xgboost as xgb
from sklearn.linear_model import LinearRegression

sys.path.insert(0, "src")
from flashflood.tabular_data import TARGET, load_frames, split_indices  # noqa: E402  (torch-free module)

OUT = Path("reports/tabular_flood/baselines")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    train, test, flood, feats = load_frames()
    fit, val, hold = split_indices(len(train))
    X = train[feats].to_numpy(np.float64)
    y = train[TARGET].to_numpy(np.float64)
    sets = {"val": X[val], "holdout": X[hold], "flood": flood[feats].to_numpy(np.float64), "test": test[feats].to_numpy(np.float64)}
    meta = {}

    def save(name, preds, info):
        np.savez_compressed(OUT / f"{name}.npz", **{k: np.asarray(v, np.float64) for k, v in preds.items()})
        meta[name] = info
        rmse = float(np.sqrt(np.mean((preds["val"] - y[val]) ** 2)))
        print(f"{name}: saved (validation RMSE {rmse:.5f})", flush=True)

    m = float(y[fit].mean())
    save("mean", {k: np.full(len(v), m) for k, v in sets.items()}, {"value": m})

    s = LinearRegression().fit(X[fit].sum(1, keepdims=True), y[fit])
    save("sum_linear", {k: s.predict(v.sum(1, keepdims=True)) for k, v in sets.items()},
         {"intercept": float(s.intercept_), "slope": float(s.coef_[0])})

    ols = LinearRegression().fit(X[fit], y[fit])
    save("ols", {k: ols.predict(v) for k, v in sets.items()},
         {"intercept": float(ols.intercept_), "coef": dict(zip(feats, map(float, ols.coef_)))})

    t0 = time.time()
    model = xgb.XGBRegressor(n_estimators=2000, max_depth=6, learning_rate=0.05, tree_method="hist", early_stopping_rounds=50,
                             eval_metric="rmse", random_state=0, n_jobs=-1)
    model.fit(X[fit], y[fit], eval_set=[(X[val], y[val])], verbose=False)
    save("xgboost", {k: model.predict(v) for k, v in sets.items()},
         {"best_iteration": int(model.best_iteration), "seconds": round(time.time() - t0, 1),
          "params": {"max_depth": 6, "learning_rate": 0.05, "tree_method": "hist", "early_stopping_rounds": 50, "n_estimators_max": 2000}})
    (OUT / "meta.json").write_text(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
