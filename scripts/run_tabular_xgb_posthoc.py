"""E24 POST-HOC sensitivity (not in the pre-registered decision rule): the protocol's XGBoost hit its 2,000-tree cap
(best_iteration 1999), so it may be under-trained. Same settings, cap raised to 20,000 trees, early stopping 50 on validation.
Writes reports/tabular_flood/posthoc/xgboost_uncapped.npz + meta. No torch import (see run_tabular_baselines.py)."""
import json
import sys
import time
from pathlib import Path

import numpy as np
import xgboost as xgb

sys.path.insert(0, "src")
from flashflood.tabular_data import TARGET, load_frames, split_indices  # noqa: E402

OUT = Path("reports/tabular_flood/posthoc")
OUT.mkdir(parents=True, exist_ok=True)
tr, te, fl, feats = load_frames()
fit, val, hold = split_indices(len(tr))
X, y = tr[feats].to_numpy(np.float64), tr[TARGET].to_numpy(np.float64)
t0 = time.time()
m = xgb.XGBRegressor(n_estimators=20000, max_depth=6, learning_rate=0.05, tree_method="hist", early_stopping_rounds=50,
                     eval_metric="rmse", random_state=0, n_jobs=-1)
m.fit(X[fit], y[fit], eval_set=[(X[val], y[val])], verbose=False)
sets = {"val": X[val], "holdout": X[hold], "flood": fl[feats].to_numpy(np.float64), "test": te[feats].to_numpy(np.float64)}
np.savez_compressed(OUT / "xgboost_uncapped.npz", **{k: m.predict(v).astype(np.float64) for k, v in sets.items()})
(OUT / "xgboost_uncapped_meta.json").write_text(json.dumps({"best_iteration": int(m.best_iteration), "seconds": round(time.time() - t0, 1),
                                                            "n_estimators_max": 20000}, indent=2))
print("best_iteration", m.best_iteration, "seconds", round(time.time() - t0, 1))
