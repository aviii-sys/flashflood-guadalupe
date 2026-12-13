"""E24 side experiment data utilities (torch-free, so the XGBoost baseline can import them; see docs/TABULAR_FLOOD_PROTOCOL.md).
NOT part of the USGS 08167500 flash-flood study."""
from pathlib import Path

import numpy as np
import pandas as pd

ARCHIVE = Path("archive")
TARGET = "FloodProbability"
SPLIT_SEED = 20261210
PERM_SEED = 7


def load_frames(root: Path = ARCHIVE):
    train = pd.read_csv(root / "train.csv")
    test = pd.read_csv(root / "test.csv")
    flood = pd.read_csv(root / "flood.csv")
    features = [c for c in flood.columns if c != TARGET]
    assert list(train.columns) == ["id", *features, TARGET], "train.csv columns differ from flood.csv"
    assert list(test.columns) == ["id", *features], "test.csv columns differ"
    return train, test, flood, features


def split_indices(n: int, seed: int = SPLIT_SEED, frac=(0.8, 0.1, 0.1)):
    """Seeded random split into fit / validation / holdout row positions (disjoint, covering 0..n-1)."""
    assert abs(sum(frac) - 1) < 1e-9
    p = np.random.default_rng(seed).permutation(n)
    a = int(round(n * frac[0]))
    b = a + int(round(n * frac[1]))
    return p[:a], p[a:b], p[b:]


class Standardizer:
    """Mean/SD scaling fitted on the fit split only."""

    def __init__(self, x: np.ndarray):
        self.mean = x.mean(axis=0)
        self.std = x.std(axis=0)
        self.std = np.where(self.std > 0, self.std, 1.0)

    def transform(self, x):
        return (x - self.mean) / self.std

    def inverse(self, z):
        return z * self.std + self.mean


def column_permutation(n_features: int, seed: int = PERM_SEED) -> np.ndarray:
    return np.random.default_rng(seed).permutation(n_features)
