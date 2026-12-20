from __future__ import annotations

from typing import Any

import torch
import torch.nn.functional as F


def rce_loss(logits: torch.Tensor, labels: torch.Tensor, beta: float = 1.0) -> torch.Tensor:
    """R-CE: BCE nhân trọng số sigmoid(logit)^beta vào mẫu dương (label=1), mẫu âm giữ trọng số 1."""
    if beta < 0:
        raise ValueError(f"beta phải >= 0, nhận {beta!r}")
    if logits.numel() == 0:
        return logits.sum() * 0.0

    per_sample = F.binary_cross_entropy_with_logits(logits, labels, reduction="none")
    probs = torch.sigmoid(logits).detach().clamp(min=1e-6)
    pos_w = probs.pow(float(beta))
    sample_w = torch.where(labels > 0.5, pos_w, torch.ones_like(pos_w))
    return (per_sample * sample_w).mean()


def drop_rate_schedule(step: int, **kwargs: Any) -> float:
    """Lịch tăng dần tỉ lệ bỏ mẫu dương cho T-CE (chưa cài ở bước D2)."""
    raise NotImplementedError("T-CE chưa được cài (D2 ưu tiên R-CE trước).")


def tce_loss(logits: torch.Tensor, labels: torch.Tensor, drop_rate: float) -> torch.Tensor:
    """T-CE: bỏ tỉ lệ `drop_rate` mẫu dương có loss lớn nhất (chưa cài ở bước D2)."""
    raise NotImplementedError("T-CE chưa được cài (D2 ưu tiên R-CE trước).")