from __future__ import annotations

from typing import Any

import torch
import torch.nn.functional as F


def rce_loss(logits: torch.Tensor, labels: torch.Tensor, beta: float = 1.0) -> torch.Tensor:
    """R-CE (Wang et al. 2021, eq. 6): nhân trọng số p^beta cho mẫu dương, (1-p)^beta cho mẫu âm."""
    if beta < 0:
        raise ValueError(f"beta phải >= 0, nhận {beta!r}")
    if logits.numel() == 0:
        return logits.sum() * 0.0

    per_sample = F.binary_cross_entropy_with_logits(logits, labels, reduction="none")
    probs = torch.sigmoid(logits).detach()
    pos_w = probs.clamp(min=1e-6).pow(float(beta))
    neg_w = (1.0 - probs).clamp(min=1e-6).pow(float(beta))
    sample_w = torch.where(labels > 0.5, pos_w, neg_w)
    return (per_sample * sample_w).mean()


def drop_rate_schedule(
    step: int,
    drop_rate: float = 0.2,
    num_gradual: int = 1000,
    exponent: float = 1.0,
) -> float:
    """Lịch tăng dần tỉ lệ bỏ mẫu dương cho T-CE (Wang et al. 2021): 0 -> drop_rate trong num_gradual bước."""
    if step < 0:
        raise ValueError(f"step phải >= 0, nhận {step!r}")
    if not (0.0 <= float(drop_rate) < 1.0):
        raise ValueError(f"drop_rate phải thuộc [0, 1), nhận {drop_rate!r}")
    if num_gradual < 0:
        raise ValueError(f"num_gradual phải >= 0, nhận {num_gradual!r}")
    if exponent < 0:
        raise ValueError(f"exponent phải >= 0, nhận {exponent!r}")
    if num_gradual == 0:
        return float(drop_rate)
    progress = min(1.0, float(step) / float(num_gradual))
    return float(drop_rate) * (progress ** float(exponent))


def tce_loss(logits: torch.Tensor, labels: torch.Tensor, drop_rate: float) -> torch.Tensor:
    """T-CE (Wang et al. 2021): bỏ tỉ lệ `drop_rate` mẫu dương có BCE loss lớn nhất, giữ toàn bộ mẫu âm."""
    if not (0.0 <= float(drop_rate) < 1.0):
        raise ValueError(f"drop_rate phải thuộc [0, 1), nhận {drop_rate!r}")
    if logits.numel() == 0:
        return logits.sum() * 0.0

    per_sample = F.binary_cross_entropy_with_logits(logits, labels, reduction="none")
    pos_mask = labels > 0.5
    n_pos = int(pos_mask.sum().item())
    n_drop = int(n_pos * float(drop_rate))
    if n_pos == 0 or n_drop <= 0:
        return per_sample.mean()

    n_keep = max(1, n_pos - n_drop)
    pos_idx = torch.nonzero(pos_mask, as_tuple=False).squeeze(1)
    pos_losses = per_sample[pos_idx].detach()
    _, keep_rel = torch.topk(pos_losses, k=n_keep, largest=False)
    keep_pos_idx = pos_idx[keep_rel]

    # Tạo mask trên đúng thiết bị của logits để chạy an toàn trên CPU và CUDA
    mask = (~pos_mask).to(dtype=per_sample.dtype)
    mask[keep_pos_idx] = 1.0
    return (per_sample * mask).sum() / mask.sum().clamp(min=1.0)