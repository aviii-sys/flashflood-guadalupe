"""Multi-input sequences for the feature hybrid (E27, docs/HYBRID_FEATURES_PROTOCOL.md).

Adds to the Phase 1C stage channels (seq.SeqData): discharge, ERA5 basin rainfall, the seven upstream gauges (per-step value + availability
mask, normalised on training windows only) and static season and antecedent-rain inputs. Every value used at issue time t has a timestamp
<= t; upstream readings are additionally delayed by UPSTREAM_DELAY_STEPS (an assumed 15-minute receipt delay, as in the upstream pilots).
ERA5 is a reanalysis with about 5 days of latency, so a model using it is a retrospective study, not a deployable forecaster."""
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from . import data
from .seq import SeqData

UPSTREAM_STATIONS = ("08165300", "08165500", "08166000", "08166140", "08166200", "08166250", "08167000")
UPSTREAM_DELAY_STEPS = 1
USGS_MISSING = -999999.0


def load_upstream(directory: str | Path, index: pd.DatetimeIndex, stations=UPSTREAM_STATIONS, delay_steps: int = UPSTREAM_DELAY_STEPS) -> pd.DataFrame:
    """Upstream stage (ft) on the 15-min grid, delayed by `delay_steps`: the value at t is the reading stamped t - delay. Off-grid stamps
    (some gauges report every 5 min) are dropped, as in upstream_ridge; USGS missing sentinels become NaN."""
    out = pd.DataFrame(index=index)
    for st in stations:
        files = sorted(Path(directory).glob(f"{st}_*.csv"))
        if not files:
            out[st] = np.nan
            continue
        d = pd.concat([pd.read_csv(f) for f in files])
        t = pd.to_datetime(d.observation_time, utc=True)
        v = pd.to_numeric(d.stage_ft, errors="coerce").where(lambda x: x > USGS_MISSING / 2)
        ser = pd.Series(v.to_numpy(), index=t)
        ser = ser[ser.index.floor("15min") == ser.index]
        ser = ser[~ser.index.duplicated(keep="last")].sort_index()
        out[st] = ser.reindex(index).shift(delay_steps).to_numpy()
    return out


def build_inputs(idx: pd.DatetimeIndex, q_cfs: pd.Series, p_hourly: pd.Series, upstream: pd.DataFrame) -> tuple:
    """Returns (per-step channels, static inputs) as DataFrames on `idx`, NaN where unavailable."""
    step = pd.DataFrame(index=idx)
    step["log_q"] = np.log1p(pd.to_numeric(q_cfs, errors="coerce").clip(lower=0)).to_numpy()
    rain = data.rain_features(p_hourly, idx)                                   # hourly labels <= floor(t, 1 h): causal
    step["log_rain_1h"] = np.log1p(rain.rain_1h.clip(lower=0)).to_numpy()
    for st in upstream:
        step[f"up_{st}"] = upstream[st].to_numpy()
    static = pd.DataFrame(index=idx)
    doy = idx.dayofyear.to_numpy() + idx.hour.to_numpy() / 24
    static["season_sin"] = np.sin(2 * np.pi * doy / 365.25)
    static["season_cos"] = np.cos(2 * np.pi * doy / 365.25)
    static["log_rain_72h"] = np.log1p(rain.rain_sum_72h.clip(lower=0)).to_numpy()
    static["log_rain_168h"] = np.log1p(rain.rain_sum_168h.clip(lower=0)).to_numpy()
    return step, static


class FeatureSeqData(SeqData):
    """SeqData plus extra per-step channels (value and mask each) and extra static inputs. Channel order: the 3 stage channels, the k
    normalised extra channels, their k masks. Static order: the 2 stage statics, then the extra statics (missing -> 0 after normalising)."""

    def __init__(self, sv: np.ndarray, device: str, step: pd.DataFrame, static: pd.DataFrame, window: int = 96):
        super().__init__(sv, device, window)
        self.step_names, self.static_names = list(step.columns), list(static.columns)
        e = step.to_numpy(dtype=np.float32)
        self.E = torch.tensor(np.nan_to_num(e, nan=0.0), device=device)
        self.EM = torch.tensor(~np.isnan(e), dtype=torch.float32, device=device)
        z = static.to_numpy(dtype=np.float32)
        self.Z = torch.tensor(np.nan_to_num(z, nan=0.0), device=device)
        self.ZM = torch.tensor(~np.isnan(z), dtype=torch.float32, device=device)
        self.in_ch = 3 + 2 * e.shape[1]
        self.static_dim = 2 + z.shape[1]

    def fit_stats(self, train_idx: np.ndarray, n_sample: int = 20000, seed: int = 0):
        stats = super().fit_stats(train_idx, n_sample, seed)
        rng = np.random.default_rng(seed + 1)
        sel = torch.tensor(rng.choice(train_idx, size=min(n_sample, len(train_idx)), replace=False), device=self.device)
        pos = sel[:, None] + self.offs[None, 1:]
        ev, em = self.E[pos], self.EM[pos]
        em_sum = em.sum(dim=(0, 1)).clamp(min=1.0)
        mean = (ev * em).sum(dim=(0, 1)) / em_sum
        std = torch.sqrt((((ev - mean) * em) ** 2).sum(dim=(0, 1)) / em_sum) + 1e-6
        zv, zm = self.Z[torch.tensor(train_idx, device=self.device)], self.ZM[torch.tensor(train_idx, device=self.device)]
        zs = zm.sum(dim=0).clamp(min=1.0)
        zmean = (zv * zm).sum(dim=0) / zs
        zstd = torch.sqrt((((zv - zmean) * zm) ** 2).sum(dim=0) / zs) + 1e-6
        self.xstats = (mean, std, zmean, zstd)
        stats["extra_step"] = {n: (float(m), float(s)) for n, m, s in zip(self.step_names, mean, std)}
        stats["extra_static"] = {n: (float(m), float(s)) for n, m, s in zip(self.static_names, zmean, zstd)}
        stats["extra_step_train_coverage"] = {n: float(c) for n, c in zip(self.step_names, em.mean(dim=(0, 1)))}
        self.stats = stats
        return stats

    def batch(self, idx: torch.Tensor):
        x, static = super().batch(idx)
        mean, std, zmean, zstd = self.xstats
        pos = idx[:, None] + self.offs[None, 1:]
        em = self.EM[pos]
        ex = ((self.E[pos] - mean) / std) * em
        zm = self.ZM[idx]
        z = ((self.Z[idx] - zmean) / zstd) * zm
        return torch.cat([x, ex, em], dim=-1), torch.cat([static, z], dim=-1)
