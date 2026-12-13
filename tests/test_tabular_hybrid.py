"""E24 side experiment (docs/TABULAR_FLOOD_PROTOCOL.md): split, scaling and model-structure checks. CPU only, synthetic inputs."""
import numpy as np
import pytest
import torch

from flashflood.tabular_data import Standardizer, column_permutation, split_indices
from flashflood.tabular_hybrid import KINDS, TabularNet, build, train


def test_split_is_disjoint_complete_and_deterministic():
    f, v, h = split_indices(1001)
    assert len(f) + len(v) + len(h) == 1001
    assert len(set(f) | set(v) | set(h)) == 1001
    assert not (set(f) & set(v)) and not (set(f) & set(h)) and not (set(v) & set(h))
    f2, v2, h2 = split_indices(1001)
    assert (f == f2).all() and (v == v2).all() and (h == h2).all()
    assert abs(len(f) / 1001 - 0.8) < 0.01 and abs(len(h) / 1001 - 0.1) < 0.01


def test_standardizer_uses_only_the_data_it_is_given():
    fit = np.array([[0.0, 1.0], [2.0, 1.0]])
    s = Standardizer(fit)
    assert np.allclose(s.mean, [1.0, 1.0]) and np.allclose(s.std, [1.0, 1.0])  # constant column -> std 1, no division by zero
    assert np.allclose(s.inverse(s.transform(np.array([[5.0, 3.0]]))), [[5.0, 3.0]])


@pytest.mark.parametrize("kind", KINDS)
def test_output_shape(kind):
    m = build(kind, 20, 0)
    assert m(torch.randn(7, 20)).shape == (7,)


def test_same_seed_gives_same_init_for_hybrid_and_permuted_control():
    a, b = build("hybrid", 20, 3), build("hybrid_perm", 20, 3)
    sa, sb = a.state_dict(), b.state_dict()
    assert [k for k in sa if k != "order"] == [k for k in sb if k != "order"]
    assert all(torch.equal(sa[k], sb[k]) for k in sa if k != "order")
    assert not torch.equal(sa["order"], sb["order"])
    assert sorted(sb["order"].tolist()) == list(range(20))
    assert (sb["order"].numpy() == column_permutation(20)).all()


def test_transformer_only_is_invariant_to_column_order_but_lstm_is_not():
    torch.manual_seed(0)
    x = torch.randn(5, 20)
    p = column_permutation(20)
    for kind, invariant in (("tonly", True), ("lonly", False)):
        m = build(kind, 20, 0).eval()
        m2 = build(kind, 20, 0).eval()
        m2.order = torch.as_tensor(p)
        with torch.no_grad():
            same = torch.allclose(m(x), m2(x), atol=1e-5)
        assert same == invariant, kind


def test_training_reduces_loss_and_restores_best_epoch():
    torch.manual_seed(0)
    x = torch.randn(4000, 20)
    y = x.sum(1) / 20 ** 0.5
    m = build("hybrid", 20, 0)
    info = train(m, x[:3000], y[:3000], x[3000:], y[3000:], seed=0, batch=256, max_epochs=4, patience=4, log=lambda s: None)
    assert info["best_val_mse"] < 0.5 * float(y.var())
    assert info["best_epoch"] == 1 + int(np.argmin([h["val_mse"] for h in info["history"]]))
