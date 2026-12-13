"""Phần dùng chung cho các mô hình phân rã ma trận PyTorch (MF-BCE, BPR) — docs/DO_AN.md mục 4.5.2."""
from __future__ import annotations

import numpy as np
import scipy.sparse as sp
import torch
from torch import nn


def set_torch_deterministic(seed: int) -> None:
    """Thiết lập hạt giống và 1 luồng CPU để cùng seed cho kết quả lặp lại hoàn toàn."""
    torch.manual_seed(int(seed))
    torch.set_num_threads(1)


def extract_positives(R: sp.csr_matrix) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Trích các mẫu dương (u, i, w) từ ma trận thưa R (giá trị ô = trọng số tin cậy w)."""
    coo = R.tocoo()
    return (
        coo.row.astype(np.int64, copy=False),
        coo.col.astype(np.int64, copy=False),
        coo.data.astype(np.float32, copy=False),
    )


def sample_negatives(
    u_pos: np.ndarray,
    R: sp.csr_matrix,
    n_items: int,
    neg_per_pos: int,
    rng: np.random.Generator,
) -> np.ndarray:
    """Lấy `neg_per_pos` mẫu âm đều trong [0, n_items) cho mỗi mẫu dương; trùng sản phẩm đã xem thì lấy lại 1 lần."""
    n_pos = len(u_pos)
    if n_pos == 0 or neg_per_pos <= 0:
        return np.empty((n_pos, max(neg_per_pos, 0)), dtype=np.int64)

    neg = rng.integers(0, n_items, size=(n_pos, neg_per_pos), dtype=np.int64)
    u_rep = np.repeat(u_pos, neg_per_pos)
    j_flat = neg.ravel()

    # Tra nhanh trên ma trận CSR: vị trí khác 0 nghĩa là user đã tương tác sản phẩm đó
    seen = np.asarray(R[u_rep, j_flat]).ravel() != 0
    if seen.any():
        j_flat[seen] = rng.integers(0, n_items, size=int(seen.sum()), dtype=np.int64)
        neg = j_flat.reshape(n_pos, neg_per_pos)
    return neg


class MFEmbeddings(nn.Module):
    """Nhúng người dùng P, nhúng sản phẩm Q và độ lệch sản phẩm b (khởi tạo N(0, 0.01))."""

    def __init__(self, n_users: int, n_items: int, factors: int) -> None:
        super().__init__()
        self.P = nn.Embedding(n_users, factors)
        self.Q = nn.Embedding(n_items, factors)
        self.b = nn.Parameter(torch.empty(n_items))
        nn.init.normal_(self.P.weight, mean=0.0, std=0.01)
        nn.init.normal_(self.Q.weight, mean=0.0, std=0.01)
        nn.init.normal_(self.b, mean=0.0, std=0.01)

    def predict_pair(self, u: torch.Tensor, i: torch.Tensor) -> torch.Tensor:
        """Tính logit (P[u] · Q[i]) + b[i] cho từng cặp (u, i)."""
        return (self.P(u) * self.Q(i)).sum(dim=-1) + self.b[i]

    def score_matrix(self, user_idx: np.ndarray, item_idx: np.ndarray) -> np.ndarray:
        """Tính ma trận điểm P[user_idx] @ Q[item_idx].T + b[item_idx] dạng numpy float32."""
        with torch.no_grad():
            u_t = torch.as_tensor(user_idx, dtype=torch.long)
            i_t = torch.as_tensor(item_idx, dtype=torch.long)
            scores = self.P.weight[u_t] @ self.Q.weight[i_t].T + self.b[i_t]
            return scores.cpu().numpy().astype(np.float32)
