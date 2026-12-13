"""Forward-looking flood target (data.flood_within), the Adagrad / dropout training options, the guards that keep option runs out of
the saved result folders, and the USGS Water Data API to legacy-layout conversion."""
import subprocess
import sys

import numpy as np
import pandas as pd
import pytest
import torch

from flashflood import data, dl, hybrid
from flashflood.seq import SeqData

sys.path.insert(0, "scripts")


def _stage(vals):
    return pd.Series(vals, index=pd.date_range("2020-01-01", periods=len(vals), freq="15min", tz="UTC"), dtype=float)


# ---------------------------------------------------------------- target class
def test_flood_within_looks_only_at_the_next_k_readings():
    s = _stage([5, 6, 9, 10.5, 8, 7, 6, 5])
    y = data.flood_within(s, k=1)
    assert y.tolist()[:7] == [0, 0, 1, 0, 0, 0, 0]          # row 2 is positive because row 3 reaches 10.5 ft; row 3 itself is 0 (next reading 8 ft)
    assert pd.isna(y.iloc[-1])                               # no future reading at the end of the record
    y4 = data.flood_within(s, k=4)
    assert y4.tolist()[:4] == [1, 1, 1, 0] and y4.iloc[4:].isna().all()


def test_flood_within_never_guesses_negative_across_a_gap_but_keeps_observed_positives():
    s = _stage([5, np.nan, 6, 7, np.nan, 12, 6, 6, 6])
    y = data.flood_within(s, k=2)
    assert pd.isna(y.iloc[0])                                # (t, t+2] = [nan, 6]: a gap could hide an exceedance
    assert y.iloc[3] == 1                                    # [nan, 12]: the observed 12 ft settles it
    assert y.iloc[5] == 0 and y.iloc[6] == 0                 # fully observed and below 10 ft
    assert str(y.dtype) == "Int8"


def test_flood_within_does_not_use_the_current_value():
    s = _stage([15, 15, 4, 4, 4])
    assert data.flood_within(s, k=1).iloc[1] == 0            # flooding now, not in the next 15 min


# ---------------------------------------------------------------- Adagrad and dropout
def test_optimizer_factory():
    p = [torch.nn.Parameter(torch.zeros(2))]
    assert isinstance(dl.make_optimizer(p, "adam", 1e-3), torch.optim.Adam)
    opt = dl.make_optimizer(p, "adagrad", 1e-2)
    assert isinstance(opt, torch.optim.Adagrad) and opt.param_groups[0]["lr"] == 1e-2
    with pytest.raises(ValueError):
        dl.make_optimizer(p, "sgd")


@pytest.mark.parametrize("arch", ["gru", "lstm", "transformer"])
def test_default_network_is_unchanged_and_dropout_is_parameter_free(arch):
    torch.manual_seed(0); legacy = dl.Net(arch, 32)
    torch.manual_seed(0); dropped = dl.Net(arch, 32, summary_dropout=0.3)
    assert isinstance(legacy.drop, torch.nn.Identity) and isinstance(dropped.drop, torch.nn.Dropout) and dropped.drop.p == 0.3
    assert legacy.state_dict().keys() == dropped.state_dict().keys()          # saved checkpoints load either way
    assert all(torch.equal(a, b) for a, b in zip(legacy.state_dict().values(), dropped.state_dict().values()))
    x, st = torch.randn(3, 96, 3), torch.randn(3, 2)
    assert torch.allclose(legacy.eval()(x, st), dropped.eval()(x, st))       # dropout is inactive at prediction time
    dropped.train()
    assert not torch.allclose(dropped(x, st), dropped(x, st))                # and active in training


def test_dropout_ratio_is_validated():
    for bad in (-0.1, 1.0, 1.5):
        with pytest.raises(ValueError):
            dl.Net("gru", 16, summary_dropout=bad)
        with pytest.raises(ValueError):
            hybrid.HybridNet(hybrid.HybridCfg("x", summary_dropout=bad))


def test_hybrid_settings_keep_their_saved_values():
    for cfg in hybrid.SETTINGS.values():
        assert cfg.optimizer == "adam" and cfg.summary_dropout == 0.0
        assert isinstance(hybrid.HybridNet(cfg).drop, torch.nn.Identity)


def _synthetic(n=2500, seed=0):
    r = np.random.default_rng(seed)
    sv = 2 + np.cumsum(r.normal(0, 0.05, n)).clip(-1, 8)
    sd = SeqData(sv, "cpu")
    idx = np.arange(400, n - 20)
    sd.fit_stats(idx[:1200])
    y = np.stack([np.r_[sv[k:] - sv[:-k], np.zeros(k)] for k in (1, 2, 4, 12)], axis=1).astype(np.float32)
    return sd, torch.tensor(y / y.std(0)), torch.ones(n, 4), idx


def test_adagrad_with_dropout_trains_both_model_families():
    sd, Y, M, idx = _synthetic()
    kw = dict(max_epochs=2, rows_per_epoch=1000, batch=256, log=lambda *_: None)
    net, hist = dl.train_run("gru", 16, 0, sd, Y, M, torch.ones(4), idx[:1200], idx[1200:1600], optimizer="adagrad", lr=1e-2, summary_dropout=0.2, **kw)
    assert isinstance(net.drop, torch.nn.Dropout) and len(hist) == 2 and np.isfinite([h["val_loss"] for h in hist]).all()
    cfg = hybrid.HybridCfg("A", d_model=16, lstm_hidden=16, optimizer="adagrad", lr=1e-2, dropout=0.2, summary_dropout=0.2)
    hnet, hh = hybrid.train_run_hybrid(cfg, 0, sd, Y, M, idx[:1200], idx[1200:1600], **kw)
    assert hnet.drop.p == 0.2 and np.isfinite([h["val_loss"] for h in hh]).all()


@pytest.mark.parametrize("cmd", [["scripts/run_phase1d_cv.py", "--stage", "dl", "--optimizer", "adagrad"],
                                 ["scripts/run_phase1d_cv.py", "--stage", "classical", "--dropout", "0.2", "--out", "reports/_never"],
                                 ["scripts/run_hybrid_h1.py", "--stage", "main", "--dropout", "0.2"]])
def test_option_runs_cannot_write_into_the_saved_result_folders(cmd):
    r = subprocess.run([sys.executable, *cmd], capture_output=True, text=True, env={"PYTHONPATH": "src", "PATH": ""}, timeout=120)
    assert r.returncode == 2 and ("--out" in r.stderr or "--stage dl only" in r.stderr)


# ---------------------------------------------------------------- USGS API -> legacy layout
def test_api_rows_become_legacy_iv_columns_that_load_stage_reads(tmp_path):
    from fetch_usgs import to_legacy
    t = pd.to_datetime(["2020-01-01T00:00Z", "2020-01-01T00:15Z"], utc=True)
    raw = pd.DataFrame({"parameter_code": ["00065", "00060", "00065", "00060", "00065"], "time": [t[0], t[0], t[1], t[1], t[1]],
                        "value": [4.0, 800.0, 4.1, 810.0, 4.2], "approval_status": ["Approved", "Approved", "Provisional", "Provisional", "Approved"],
                        "qualifier": [None, None, ["Ice"], None, None]})
    wide, n_conf = to_legacy(raw, ["00065", "00060"])
    assert n_conf == 2 and list(wide.columns) == ["00065", "00065_cd", "00060", "00060_cd"]
    assert wide["00065"].tolist() == [4.0, 4.2] and wide["00065_cd"].tolist() == ["A", "A"]   # the approved reading wins a conflict
    assert wide["00060_cd"].tolist() == ["A", "P"]
    wide.to_csv(tmp_path / "iv_08167500_2020-01-01_2020-12-31.csv")
    reg = data.load_stage(str(tmp_path))
    assert reg.s.tolist() == [4.0, 4.2] and reg.provisional.tolist() == [False, False] and reg.q_cfs.tolist() == [800.0, 810.0]


def test_loaders_cut_at_the_saved_record_end_unless_asked_not_to(tmp_path):
    t = pd.date_range(data.STAGE_END - pd.Timedelta("30min"), periods=5, freq="15min", tz="UTC")
    pd.DataFrame({"00065": [3.0, 3.1, 3.2, 3.3, 3.4], "00065_cd": "A", "00060": 100.0, "00060_cd": "A"}, index=pd.Index(t, name="datetime")).to_csv(tmp_path / "iv_x.csv")
    assert data.load_stage(str(tmp_path)).index.max() == data.STAGE_END
    assert data.load_stage(str(tmp_path), end=None).index.max() == t[-1]


def test_nws_danger_levels_match_the_fetched_gauge_file_and_categorise_readings():
    import json
    from pathlib import Path
    assert data.NWS_STAGES == {"action": 25.0, "minor": 30.0, "moderate": 36.0, "major": 39.0}
    f = Path("data/raw/meta/nws_gauge.json")
    if f.exists():
        cats = json.loads(f.read_text())["flood"]["categories"]
        assert {k: float(v["stage"]) for k, v in cats.items()} == data.NWS_STAGES
    got = data.nws_category(pd.Series([np.nan, 3.0, 24.99, 25.0, 29.99, 30.0, 36.0, 39.0])).tolist()
    assert got[1:] == ["no_flooding", "no_flooding", "action", "action", "minor", "moderate", "major"]
    assert pd.isna(got[0])
