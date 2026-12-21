"""MF-BCE: phân rã ma trận với hàm mất mát BCE có trọng số tin cậy (docs/DO_AN.md mục 4.5.2, 4.8).

Cũng là mô hình nền cho T-CE và R-CE (loss='tce' / 'rce') ở RQ4.
"""
from __future__ import annotations

import logging
from typing import Any

import numpy as np
import torch
import torch.nn.functional as F

from recsys import config
from recsys.models._torch_mf import (
    VALID_DEVICES,
    MFEmbeddings,
    extract_positives,
    positive_keys,
    resolve_device,
    sample_negatives,
    set_torch_deterministic,
)
from recsys.models.base import Recommender

log = logging.getLogger(__name__)
VALID_LOSSES: tuple[str, ...] = ("bce", "tce", "rce")


def weighted_bce(logits: torch.Tensor, labels: torch.Tensor, weights: torch.Tensor) -> torch.Tensor:
    """BCE trung bình: nhân trọng số `weights` vào mẫu dương (label=1), mẫu âm (label=0) giữ trọng số 1."""
    per_sample = F.binary_cross_entropy_with_logits(logits, labels, reduction="none")
    sample_w = torch.where(labels > 0.5, weights, torch.ones_like(weights))
    return (per_sample * sample_w).mean()


def _load_denoise_funcs() -> tuple[Any, Any, Any]:
    """Nạp các hàm T-CE / R-CE từ recsys.mitigation.denoise (B5); báo NotImplementedError nếu chưa cài."""
    try:
        from recsys.mitigation.denoise import drop_rate_schedule, rce_loss, tce_loss
    except ImportError as exc:
        raise NotImplementedError(
            "loss='tce'/'rce' cần recsys/mitigation/denoise.py (B5 chưa được cài)."
        ) from exc
    return drop_rate_schedule, tce_loss, rce_loss


class MFBCE(Recommender):
    """Phân rã ma trận bằng BCE (1 dương : neg_per_pos âm), hỗ trợ trọng số tin cậy w và T-CE/R-CE."""

    name = "mf_bce"

    def __init__(
        self,
        factors: int = 64,
        lr: float = 1e-3,
        weight_decay: float = 0.0,
        epochs: int = 20,
        batch_size: int = 1024,
        neg_per_pos: int = config.MF_BCE_NEG_PER_POS,
        loss: str = "bce",
        loss_params: dict[str, Any] | None = None,
        device: str = "cpu",
    ) -> None:
        super().__init__()
        if loss not in VALID_LOSSES:
            raise ValueError(f"loss phải thuộc {VALID_LOSSES}, nhận {loss!r}")
        self.factors = int(factors)
        self.lr = float(lr)
        self.weight_decay = float(weight_decay)
        self.epochs = int(epochs)
        self.batch_size = int(batch_size)
        self.neg_per_pos = int(neg_per_pos)
        self.loss = loss
        self.loss_params: dict[str, Any] = dict(loss_params or {})
        if device not in VALID_DEVICES:
            raise ValueError(f"device phải thuộc {VALID_DEVICES}, nhận {device!r}")
        self.device = device
        self.device_used: str | None = None   # thiết bị thực tế sau fit ('cpu' | 'cuda'), ghi vào summary
        self._model: MFEmbeddings | None = None

    def _fit(self, R, train, item_features, seed):
        drop_rate_schedule = tce_loss = rce_loss = None
        if self.loss in ("tce", "rce"):
            drop_rate_schedule, tce_loss, rce_loss = _load_denoise_funcs()

        dev = resolve_device(self.device)
        set_torch_deterministic(seed, dev)
        rng = np.random.default_rng(seed)

        n_users, n_items = R.shape
        u_pos, i_pos, w_pos = extract_positives(R)
        n_pos = len(u_pos)
        pos_keys = positive_keys(R)

        model = MFEmbeddings(n_users, n_items, self.factors).to(dev)
        opt = torch.optim.Adam(model.parameters(), lr=self.lr, weight_decay=self.weight_decay)

        step = 0
        for _ in range(self.epochs):
            perm = rng.permutation(n_pos)
            for start in range(0, n_pos, self.batch_size):
                idx = perm[start : start + self.batch_size]
                bu = u_pos[idx]
                bi = i_pos[idx]
                bw = w_pos[idx]
                b_len = len(idx)

                neg = sample_negatives(bu, R, n_items, self.neg_per_pos, rng, pos_keys=pos_keys)
                u_all = np.concatenate([bu, np.repeat(bu, self.neg_per_pos)])
                i_all = np.concatenate([bi, neg.ravel()])
                y_all = np.concatenate([
                    np.ones(b_len, dtype=np.float32),
                    np.zeros(b_len * self.neg_per_pos, dtype=np.float32),
                ])
                w_all = np.concatenate([
                    bw,
                    np.ones(b_len * self.neg_per_pos, dtype=np.float32),
                ])

                u_t = torch.from_numpy(u_all).to(dev)
                i_t = torch.from_numpy(i_all).to(dev)
                y_t = torch.from_numpy(y_all).to(dev)
                w_t = torch.from_numpy(w_all).to(dev)

                opt.zero_grad()
                logits = model.predict_pair(u_t, i_t)
                if self.loss == "bce":
                    loss_val = weighted_bce(logits, y_t, w_t)
                elif self.loss == "tce":
                    rate = drop_rate_schedule(step, **self.loss_params)
                    loss_val = tce_loss(logits, y_t, rate)
                else:
                    loss_val = rce_loss(logits, y_t, **self.loss_params)

                loss_val.backward()
                opt.step()
                step += 1

        self._model = model
        self.device_used = dev.type
        log.debug("MFBCE(%s) xong %d epoch (%d bước) trên %s", self.loss, self.epochs, step, dev.type)

    def _score(self, user_idx, item_idx):
        assert self._model is not None
        return self._model.score_matrix(user_idx, item_idx)
