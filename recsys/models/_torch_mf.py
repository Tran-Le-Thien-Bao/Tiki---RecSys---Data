"""Phần dùng chung cho các mô hình phân rã ma trận PyTorch (MF-BCE, BPR) — docs/DO_AN.md mục 4.5.2."""
from __future__ import annotations

import os

import numpy as np
import scipy.sparse as sp
import torch
from torch import nn

VALID_DEVICES: tuple[str, ...] = ("cpu", "cuda", "auto")
NEG_MAX_TRIES: int = 10


def resolve_device(device: str = "cpu") -> torch.device:
    """Đổi chuỗi 'cpu' | 'cuda' | 'auto' thành torch.device; 'cuda' mà máy không có GPU thì báo lỗi."""
    if device not in VALID_DEVICES:
        raise ValueError(f"device phải thuộc {VALID_DEVICES}, nhận {device!r}")
    if device == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    if device == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("device='cuda' nhưng máy không có GPU CUDA (dùng 'cpu' hoặc 'auto').")
    return torch.device(device)


def set_torch_deterministic(seed: int, device: torch.device | None = None) -> None:
    """Thiết lập hạt giống và 1 luồng CPU để cùng seed cho kết quả lặp lại.

    Trên CUDA bật thêm chế độ thuật toán tất định (cảnh báo thay vì lỗi nếu phép nào không hỗ trợ).
    Kết quả CPU và CUDA không trùng từng bit: mọi lượt cần so sánh phải chạy cùng một loại thiết bị.
    """
    torch.manual_seed(int(seed))
    torch.set_num_threads(1)
    if device is not None and device.type == "cuda":
        os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")
        torch.cuda.manual_seed_all(int(seed))
        torch.use_deterministic_algorithms(True, warn_only=True)


def extract_positives(R: sp.csr_matrix) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Trích các mẫu dương (u, i, w) từ ma trận thưa R (giá trị ô = trọng số tin cậy w)."""
    coo = R.tocoo()
    return (
        coo.row.astype(np.int64, copy=False),
        coo.col.astype(np.int64, copy=False),
        coo.data.astype(np.float32, copy=False),
    )


def positive_keys(R: sp.csr_matrix) -> np.ndarray:
    """Khóa u * n_items + i (đã sắp tăng dần) của mọi ô khác 0 trong R, dùng để tra nhanh 'đã xem'."""
    coo = R.tocoo()
    nz = coo.data != 0
    keys = coo.row[nz].astype(np.int64) * np.int64(R.shape[1]) + coo.col[nz].astype(np.int64)
    return np.unique(keys)


def _is_seen(pos_keys: np.ndarray, u: np.ndarray, j: np.ndarray, n_items: int) -> np.ndarray:
    """True nếu cặp (u[k], j[k]) là mẫu dương (tra nhị phân trên khóa đã sắp)."""
    if pos_keys.size == 0:
        return np.zeros(len(u), dtype=bool)
    q = u.astype(np.int64) * np.int64(n_items) + j
    pos = np.searchsorted(pos_keys, q)
    pos[pos == pos_keys.size] = 0
    return pos_keys[pos] == q


def sample_negatives(
    u_pos: np.ndarray,
    R: sp.csr_matrix,
    n_items: int,
    neg_per_pos: int,
    rng: np.random.Generator,
    max_tries: int = NEG_MAX_TRIES,
    pos_keys: np.ndarray | None = None,
) -> np.ndarray:
    """Lấy `neg_per_pos` mẫu âm đều trong [0, n_items) cho mỗi mẫu dương (vector hóa).

    Ô nào trùng sản phẩm user đã xem thì lấy lại, tối đa `max_tries` vòng; chỉ các ô còn trùng mới lấy lại.
    Hết vòng mà vẫn trùng (vd. user đã xem gần hết sản phẩm) thì giữ nguyên, không lặp vô hạn.
    `pos_keys` = positive_keys(R) tính sẵn một lần mỗi lần fit để không dựng lại ở từng batch.
    """
    n_pos = len(u_pos)
    if n_pos == 0 or neg_per_pos <= 0:
        return np.empty((n_pos, max(neg_per_pos, 0)), dtype=np.int64)
    if pos_keys is None:
        pos_keys = positive_keys(R)

    j_flat = rng.integers(0, n_items, size=n_pos * neg_per_pos, dtype=np.int64)
    u_rep = np.repeat(np.asarray(u_pos, dtype=np.int64), neg_per_pos)

    todo = np.flatnonzero(_is_seen(pos_keys, u_rep, j_flat, n_items))
    for _ in range(max(int(max_tries), 0)):
        if todo.size == 0:
            break
        j_flat[todo] = rng.integers(0, n_items, size=todo.size, dtype=np.int64)
        todo = todo[_is_seen(pos_keys, u_rep[todo], j_flat[todo], n_items)]
    return j_flat.reshape(n_pos, neg_per_pos)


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
        """Tính ma trận điểm P[user_idx] @ Q[item_idx].T + b[item_idx] dạng numpy float32 (trên CPU)."""
        dev = self.P.weight.device
        with torch.no_grad():
            u_t = torch.as_tensor(user_idx, dtype=torch.long, device=dev)
            i_t = torch.as_tensor(item_idx, dtype=torch.long, device=dev)
            scores = self.P.weight[u_t] @ self.Q.weight[i_t].T + self.b[i_t]
            return scores.cpu().numpy().astype(np.float32)
