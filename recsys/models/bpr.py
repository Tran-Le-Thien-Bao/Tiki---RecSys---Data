"""BPR (Rendle và cs. 2009) bằng PyTorch, nhân trọng số tin cậy w vào loss từng cặp (docs/DO_AN.md mục 4.5.2, 4.8)."""
from __future__ import annotations

import logging

import numpy as np
import torch
import torch.nn.functional as F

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


def weighted_bpr(pos_scores: torch.Tensor, neg_scores: torch.Tensor, weights: torch.Tensor) -> torch.Tensor:
    """Loss BPR có trọng số: -(w * log σ(ŷ_ui - ŷ_uj)).mean()."""
    return -(weights * F.logsigmoid(pos_scores - neg_scores)).mean()


class BPR(Recommender):
    """Bayesian Personalized Ranking dùng phân rã ma trận PyTorch, 1 mẫu âm / 1 mẫu dương."""

    name = "bpr"

    def __init__(
        self,
        factors: int = 64,
        lr: float = 1e-3,
        weight_decay: float = 0.0,
        epochs: int = 20,
        batch_size: int = 1024,
        device: str = "cpu",
    ) -> None:
        super().__init__()
        self.factors = int(factors)
        self.lr = float(lr)
        self.weight_decay = float(weight_decay)
        self.epochs = int(epochs)
        self.batch_size = int(batch_size)
        if device not in VALID_DEVICES:
            raise ValueError(f"device phải thuộc {VALID_DEVICES}, nhận {device!r}")
        self.device = device
        self.device_used: str | None = None   # thiết bị thực tế sau fit ('cpu' | 'cuda'), ghi vào summary
        self._model: MFEmbeddings | None = None

    def _fit(self, R, train, item_features, seed):
        dev = resolve_device(self.device)
        set_torch_deterministic(seed, dev)
        rng = np.random.default_rng(seed)

        n_users, n_items = R.shape
        u_pos, i_pos, w_pos = extract_positives(R)
        n_pos = len(u_pos)
        pos_keys = positive_keys(R)

        model = MFEmbeddings(n_users, n_items, self.factors).to(dev)
        opt = torch.optim.Adam(model.parameters(), lr=self.lr, weight_decay=self.weight_decay)

        for _ in range(self.epochs):
            perm = rng.permutation(n_pos)
            for start in range(0, n_pos, self.batch_size):
                idx = perm[start : start + self.batch_size]
                bu = u_pos[idx]
                bi = i_pos[idx]
                bw = w_pos[idx]
                bj = sample_negatives(bu, R, n_items, neg_per_pos=1, rng=rng, pos_keys=pos_keys).ravel()

                u_t = torch.from_numpy(bu).to(dev)
                i_t = torch.from_numpy(bi).to(dev)
                j_t = torch.from_numpy(bj).to(dev)
                w_t = torch.from_numpy(bw).to(dev)

                opt.zero_grad()
                pos_s = model.predict_pair(u_t, i_t)
                neg_s = model.predict_pair(u_t, j_t)
                loss_val = weighted_bpr(pos_s, neg_s, w_t)
                loss_val.backward()
                opt.step()

        self._model = model
        self.device_used = dev.type
        log.debug("BPR xong %d epoch trên %s", self.epochs, dev.type)

    def _score(self, user_idx, item_idx):
        assert self._model is not None
        return self._model.score_matrix(user_idx, item_idx)
