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


def drop_rate_schedule(step: int, **kwargs: Any) -> float:
    """Lịch tăng dần tỉ lệ bỏ mẫu dương cho T-CE (chưa cài ở bước D2)."""
    raise NotImplementedError("T-CE chưa được cài (D2 ưu tiên R-CE trước).")


def tce_loss(logits: torch.Tensor, labels: torch.Tensor, drop_rate: float) -> torch.Tensor:
    """T-CE: bỏ tỉ lệ `drop_rate` mẫu dương có loss lớn nhất (chưa cài ở bước D2)."""
    raise NotImplementedError("T-CE chưa được cài (D2 ưu tiên R-CE trước).")