"""LightFM (Kula 2015) có đặc trưng sản phẩm (category, brand_name) và hỗ trợ user mới (docs/DO_AN.md mục 4.5.2).

Lưu ý kỹ thuật: gói `lightfm` 1.17 trên Windows 64-bit có lỗi C ở `rand_r` (`(long)temper(seed) / 2` tràn
số nguyên 32-bit có dấu trên Windows LLP64 → chỉ số sản phẩm âm → access violation với loss WARP/BPR).
Vì vậy mô hình được cài trực tiếp bằng PyTorch theo đúng công thức gốc Kula 2015:
  q_i = Σ_{f ∈ F_i} e_f^I,   b_i = Σ_{f ∈ F_i} b_f^I,   ŷ_ui = p_u · q_i + b_i
với hai hàm mất mát xếp hạng `warp` và `bpr`, đảm bảo tất định theo `seed` và chạy ổn định trên cả Windows lẫn Linux.
"""
from __future__ import annotations

import logging

import numpy as np
import pandas as pd
import scipy.sparse as sp
import torch
import torch.nn.functional as F
from torch import nn

from recsys.models._torch_mf import extract_positives, sample_negatives, set_torch_deterministic
from recsys.models.base import Recommender

log = logging.getLogger(__name__)
VALID_LIGHTFM_LOSSES: tuple[str, ...] = ("warp", "bpr")


def build_item_feature_matrix(
    item_ids: np.ndarray,
    item_features: pd.DataFrame | None,
) -> sp.csr_matrix:
    """Dựng ma trận đặc trưng sản phẩm (định danh + category + brand_name) theo đúng thứ tự `item_ids`.

    Sản phẩm không có trong bảng `item_features` chỉ có đặc trưng định danh.
    Sản phẩm có trong bảng nhưng thiếu `brand_name` được gán `"unknown"`.
    """
    n_items = len(item_ids)
    blocks: list[sp.spmatrix] = [sp.eye(n_items, format="csr", dtype=np.float32)]

    if item_features is None or item_features.empty or "product_id" not in item_features.columns:
        return blocks[0]

    feat = item_features.drop_duplicates("product_id", keep="first").set_index("product_id")
    present_mask = np.isin(item_ids, feat.index.to_numpy())
    if not present_mask.any():
        return blocks[0]

    aligned = feat.reindex(item_ids)

    # One-hot cho category (chỉ sản phẩm có mặt và không thiếu category)
    if "category" in aligned.columns:
        cats = aligned["category"].where(present_mask)
        cats = cats.map(lambda v: str(v).strip() if pd.notna(v) and str(v).strip() != "" else None)
        uniq_cats = sorted({c for c in cats.dropna()})
        if uniq_cats:
            cat_idx = {c: j for j, c in enumerate(uniq_cats)}
            rows = [i for i, c in enumerate(cats) if c is not None]
            cols = [cat_idx[cats.iloc[i]] for i in rows]
            blocks.append(
                sp.csr_matrix(
                    (np.ones(len(rows), dtype=np.float32), (rows, cols)),
                    shape=(n_items, len(uniq_cats)),
                    dtype=np.float32,
                )
            )

    # One-hot cho brand_name (thiếu ở sản phẩm có trong bảng -> "unknown")
    if "brand_name" in aligned.columns:
        brands: list[str | None] = []
        raw_b = aligned["brand_name"]
        for i in range(n_items):
            if not present_mask[i]:
                brands.append(None)
            else:
                v = raw_b.iloc[i]
                s = str(v).strip() if pd.notna(v) else ""
                brands.append(s if s else "unknown")
        uniq_brands = sorted({b for b in brands if b is not None})
        if uniq_brands:
            brand_idx = {b: j for j, b in enumerate(uniq_brands)}
            rows = [i for i, b in enumerate(brands) if b is not None]
            cols = [brand_idx[brands[i]] for i in rows]
            blocks.append(
                sp.csr_matrix(
                    (np.ones(len(rows), dtype=np.float32), (rows, cols)),
                    shape=(n_items, len(uniq_brands)),
                    dtype=np.float32,
                )
            )

    return sp.hstack(blocks, format="csr", dtype=np.float32)


def _csr_to_padded_feature_table(feat_mat: sp.csr_matrix) -> tuple[torch.Tensor, int]:
    """Chuyển ma trận đặc trưng nhị phân (n_items × n_features) sang bảng chỉ số có đệm để cộng nhanh."""
    n_items, n_features = feat_mat.shape
    row_nnz = np.diff(feat_mat.indptr)
    max_nnz = max(1, int(row_nnz.max())) if n_items > 0 else 1
    pad_idx = n_features  # chỉ số đệm ngoài vùng đặc trưng thật (vector nhúng cố định = 0)
    table = np.full((n_items, max_nnz), pad_idx, dtype=np.int64)
    for r in range(n_items):
        s, e = feat_mat.indptr[r], feat_mat.indptr[r + 1]
        if e > s:
            table[r, : e - s] = feat_mat.indices[s:e]
    return torch.from_numpy(table), pad_idx


class _LightFMNet(nn.Module):
    """Mạng LightFM (Kula 2015): biểu diễn sản phẩm = tổng nhúng các đặc trưng đang bật."""

    def __init__(self, n_users: int, n_features: int, no_components: int, pad_idx: int) -> None:
        super().__init__()
        self.user_emb = nn.Embedding(n_users, no_components)
        self.feat_emb = nn.Embedding(n_features + 1, no_components, padding_idx=pad_idx)
        self.feat_bias = nn.Embedding(n_features + 1, 1, padding_idx=pad_idx)
        nn.init.normal_(self.user_emb.weight, mean=0.0, std=0.01)
        nn.init.normal_(self.feat_emb.weight, mean=0.0, std=0.01)
        nn.init.normal_(self.feat_bias.weight, mean=0.0, std=0.01)
        with torch.no_grad():
            self.feat_emb.weight[pad_idx].zero_()
            self.feat_bias.weight[pad_idx].zero_()

    def item_repr(self, item_feat_idx: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        """Trả (item_emb, item_bias) theo tổng nhúng đặc trưng của từng sản phẩm."""
        emb = self.feat_emb(item_feat_idx).sum(dim=-2)
        bias = self.feat_bias(item_feat_idx).sum(dim=-2).squeeze(-1)
        return emb, bias


class LightFMModel(Recommender):
    """LightFM (WARP/BPR) kèm đặc trưng sản phẩm; hỗ trợ user mới, không dùng trọng số w."""

    name = "lightfm"
    supports_cold = True
    uses_weight = False

    def __init__(
        self,
        no_components: int = 64,
        loss: str = "warp",
        epochs: int = 20,
        learning_rate: float = 0.01,
        item_alpha: float = 0.0,
        user_alpha: float = 0.0,
        batch_size: int = 1024,
        max_sampled: int = 10,
        num_threads: int = 1,
    ) -> None:
        super().__init__()
        if loss not in VALID_LIGHTFM_LOSSES:
            raise ValueError(f"loss phải thuộc {VALID_LIGHTFM_LOSSES}, nhận {loss!r}")
        self.no_components = int(no_components)
        self.loss = str(loss)
        self.epochs = int(epochs)
        self.learning_rate = float(learning_rate)
        self.item_alpha = float(item_alpha)
        self.user_alpha = float(user_alpha)
        self.batch_size = int(batch_size)
        self.max_sampled = int(max_sampled)
        self.num_threads = int(num_threads)
        self.user_embeddings: np.ndarray = np.empty((0, 0), dtype=np.float32)
        self.item_embeddings: np.ndarray = np.empty((0, 0), dtype=np.float32)
        self.item_biases: np.ndarray = np.empty(0, dtype=np.float32)

    def _fit(self, R, train, item_features, seed):
        set_torch_deterministic(seed)
        rng = np.random.default_rng(seed)

        n_users, n_items = R.shape
        feat_mat = build_item_feature_matrix(self.item_ids, item_features)
        feat_table, pad_idx = _csr_to_padded_feature_table(feat_mat)

        # LightFM không dùng trọng số tin cậy w -> nhị phân hóa (R > 0)
        R_bin = (R > 0).tocsr().astype(np.float32)
        u_pos, i_pos, _ = extract_positives(R_bin)
        n_pos = len(u_pos)

        net = _LightFMNet(n_users, feat_mat.shape[1], self.no_components, pad_idx)
        param_groups = [
            {"params": [net.user_emb.weight], "weight_decay": self.user_alpha},
            {"params": [net.feat_emb.weight, net.feat_bias.weight], "weight_decay": self.item_alpha},
        ]
        opt = torch.optim.Adam(param_groups, lr=self.learning_rate)

        k_neg = self.max_sampled if self.loss == "warp" else 1

        for _ in range(self.epochs):
            perm = rng.permutation(n_pos)
            for start in range(0, n_pos, self.batch_size):
                idx = perm[start : start + self.batch_size]
                bu = u_pos[idx]
                bi = i_pos[idx]
                neg = sample_negatives(bu, R_bin, n_items, neg_per_pos=k_neg, rng=rng)

                u_t = torch.from_numpy(bu)
                i_t = torch.from_numpy(bi)
                u_vec = net.user_emb(u_t)

                pos_emb, pos_bias = net.item_repr(feat_table[i_t])
                pos_s = (u_vec * pos_emb).sum(dim=-1) + pos_bias

                opt.zero_grad()
                if self.loss == "bpr":
                    j_t = torch.from_numpy(neg.ravel())
                    neg_emb, neg_bias = net.item_repr(feat_table[j_t])
                    neg_s = (u_vec * neg_emb).sum(dim=-1) + neg_bias
                    loss_val = -F.logsigmoid(pos_s - neg_s).mean()
                else:
                    # WARP (Weston 2011 / Kula 2015): chọn mẫu âm vi phạm đầu tiên & nhân trọng số hạng
                    j_t = torch.from_numpy(neg)  # (B, K)
                    neg_emb, neg_bias = net.item_repr(feat_table[j_t])  # (B, K, D), (B, K)
                    neg_s = (u_vec.unsqueeze(1) * neg_emb).sum(dim=-1) + neg_bias  # (B, K)
                    margins = 1.0 - pos_s.unsqueeze(1) + neg_s  # (B, K)
                    viol = margins > 0.0
                    has_viol = viol.any(dim=1)
                    if not has_viol.any():
                        continue
                    # Vị trí vi phạm đầu tiên (0..K-1) -> số lần thử trials = first_k + 1
                    first_k = viol.float().argmax(dim=1)
                    rows_idx = torch.arange(len(bu), dtype=torch.long)
                    sel_margin = margins[rows_idx, first_k]
                    trials = (first_k + 1).float()
                    rank_est = torch.clamp(torch.floor((n_items - 1) / trials), min=1.0)
                    # Xấp xỉ tổng điều hòa H(rank) ≈ 1 + ln(rank) như WARP
                    warp_w = (1.0 + torch.log(rank_est)).detach()
                    loss_val = (warp_w * F.relu(sel_margin) * has_viol.float()).mean()

                loss_val.backward()
                opt.step()

        with torch.no_grad():
            all_item_emb, all_item_bias = net.item_repr(feat_table)
            self.user_embeddings = net.user_emb.weight.cpu().numpy().astype(np.float32)
            self.item_embeddings = all_item_emb.cpu().numpy().astype(np.float32)
            self.item_biases = all_item_bias.cpu().numpy().astype(np.float32)

        log.debug("LightFMModel(%s) xong %d epoch, feat=%s", self.loss, self.epochs, feat_mat.shape)

    def _score(self, user_idx, item_idx):
        return (
            self.user_embeddings[user_idx] @ self.item_embeddings[item_idx].T
            + self.item_biases[item_idx]
        ).astype(np.float32)

    def _score_cold(self, n_users, item_idx):
        return np.broadcast_to(
            self.item_biases[item_idx][None, :], (n_users, len(item_idx))
        ).astype(np.float32, copy=True)
