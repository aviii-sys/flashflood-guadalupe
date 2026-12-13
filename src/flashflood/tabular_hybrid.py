"""E24 side experiment (NOT part of the USGS 08167500 flash-flood study): a hybrid Transformer + LSTM regressor for the tabular
flood-probability CSVs in archive/ (protocol: docs/TABULAR_FLOOD_PROTOCOL.md).

Each row has 20 integer scores and no time axis, so every feature becomes one token (value x learned vector + learned bias,
FT-Transformer style). The Transformer branch is permutation-invariant over tokens (no positional encoding: identity lives in the
per-feature weights); the LSTM branch reads the tokens in column order. Kinds: 'mlp', 'tonly', 'lonly', 'hybrid', 'hybrid_perm'."""
import copy
import time
import numpy as np
import torch
from torch import nn

from .tabular_data import column_permutation

KINDS = ("mlp", "tonly", "lonly", "hybrid", "hybrid_perm")


class TabularNet(nn.Module):
    def __init__(self, n_features: int, kind: str, d: int = 32, heads: int = 4, layers: int = 2, ff: int = 64,
                 lstm_hidden: int = 64, head_hidden: int = 64, dropout: float = 0.0, perm=None):
        super().__init__()
        assert kind in KINDS, kind
        self.kind = kind
        if kind == "mlp":
            self.net = nn.Sequential(nn.Linear(n_features, 128), nn.ReLU(), nn.Linear(128, 128), nn.ReLU(), nn.Linear(128, 1))
            return
        self.use_t = kind in ("tonly", "hybrid", "hybrid_perm")
        self.use_l = kind in ("lonly", "hybrid", "hybrid_perm")
        order = np.arange(n_features) if perm is None else np.asarray(perm)
        assert sorted(order.tolist()) == list(range(n_features))
        self.register_buffer("order", torch.as_tensor(order, dtype=torch.long))
        bound = d ** -0.5
        self.tok_w = nn.Parameter(torch.empty(n_features, d).uniform_(-bound, bound))
        self.tok_b = nn.Parameter(torch.empty(n_features, d).uniform_(-bound, bound))
        width = 0
        if self.use_t:
            layer = nn.TransformerEncoderLayer(d, heads, ff, dropout, batch_first=True, norm_first=True)
            self.encoder = nn.TransformerEncoder(layer, layers, enable_nested_tensor=False)
            self.enc_norm = nn.LayerNorm(d)
            width += d
        if self.use_l:
            self.lstm = nn.LSTM(d, lstm_hidden, batch_first=True)
            width += lstm_hidden
        self.head = nn.Sequential(nn.Linear(width, head_hidden), nn.ReLU(), nn.Linear(head_hidden, 1))

    def tokens(self, x):
        x = x[:, self.order]
        return x.unsqueeze(-1) * self.tok_w[self.order] + self.tok_b[self.order]

    def forward(self, x):
        if self.kind == "mlp":
            return self.net(x).squeeze(-1)
        tok = self.tokens(x)
        parts = []
        if self.use_t:
            parts.append(self.enc_norm(self.encoder(tok)).mean(dim=1))
        if self.use_l:
            _, (h, _) = self.lstm(tok)
            parts.append(h[-1])
        return self.head(torch.cat(parts, dim=-1)).squeeze(-1)


def build(kind: str, n_features: int, seed: int) -> TabularNet:
    torch.manual_seed(seed)
    perm = column_permutation(n_features) if kind == "hybrid_perm" else None
    return TabularNet(n_features, kind, perm=perm)


@torch.no_grad()
def predict(model: nn.Module, x: torch.Tensor, batch: int = 32768) -> np.ndarray:
    model.eval()
    out = [model(x[i:i + batch]) for i in range(0, len(x), batch)]
    return torch.cat(out).float().cpu().numpy()


def train(model, xf, yf, xv, yv, seed: int, lr: float = 1e-3, batch: int = 2048, max_epochs: int = 30, patience: int = 4,
          max_rows_per_epoch=None, log=print):
    """Adam on MSE (standardized target); early stopping on validation MSE; returns the best-epoch model and a history."""
    gen = torch.Generator().manual_seed(seed)
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    best, best_state, best_epoch, bad, hist = float("inf"), None, -1, 0, []
    n = len(xf)
    t0 = time.time()
    for ep in range(max_epochs):
        model.train()
        order = torch.randperm(n, generator=gen)
        if max_rows_per_epoch:
            order = order[:max_rows_per_epoch]
        order = order.to(xf.device)
        tr_loss, steps = 0.0, 0
        for i in range(0, len(order), batch):
            idx = order[i:i + batch]
            loss = torch.mean((model(xf[idx]) - yf[idx]) ** 2)
            opt.zero_grad(set_to_none=True)
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            tr_loss += loss.item()
            steps += 1
        pv = predict(model, xv)
        val = float(np.mean((pv - yv.cpu().numpy()) ** 2))
        hist.append({"epoch": ep + 1, "train_mse": tr_loss / steps, "val_mse": val, "seconds": round(time.time() - t0, 1)})
        log(f"  epoch {ep + 1:2d}  train {tr_loss / steps:.5f}  val {val:.5f}  ({time.time() - t0:.0f}s)")
        if val < best - 1e-7:
            best, best_state, best_epoch, bad = val, copy.deepcopy(model.state_dict()), ep + 1, 0
        else:
            bad += 1
            if bad >= patience:
                break
    model.load_state_dict(best_state)
    return {"best_epoch": best_epoch, "best_val_mse": best, "epochs_run": len(hist), "seconds": round(time.time() - t0, 1),
            "history": hist, "n_params": int(sum(p.numel() for p in model.parameters()))}
