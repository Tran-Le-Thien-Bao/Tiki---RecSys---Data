from __future__ import annotations

import numpy as np
import pytest
import torch
import torch.nn.functional as F

from recsys import config
from recsys.experiments import stage2
from recsys.mitigation.denoise import drop_rate_schedule, rce_loss, tce_loss
from recsys.models.mf_bce import MFBCE
from recsys.schema import RunConfig


def test_rce_loss_and_gradient_finite():
    logits = torch.tensor([-2.0, -0.5, 0.5, 2.5, -1.2, 1.8], dtype=torch.float32, requires_grad=True)
    labels = torch.tensor([1.0, 1.0, 1.0, 1.0, 0.0, 0.0], dtype=torch.float32)

    loss = rce_loss(logits, labels, beta=1.0)
    assert loss.ndim == 0
    assert torch.isfinite(loss)

    loss.backward()
    assert logits.grad is not None
    assert torch.isfinite(logits.grad).all()


def test_rce_beta_zero_matches_bce_and_negative_beta_raises():
    logits = torch.tensor([-1.5, 0.2, 1.7, -0.8], dtype=torch.float32)
    labels = torch.tensor([1.0, 1.0, 0.0, 0.0], dtype=torch.float32)

    loss_rce = rce_loss(logits, labels, beta=0.0)
    loss_bce = F.binary_cross_entropy_with_logits(logits, labels)
    assert torch.allclose(loss_rce, loss_bce, atol=1e-6)

    with pytest.raises(ValueError):
        rce_loss(logits, labels, beta=-0.1)


def test_rce_downweights_low_prob_positives():
    # Hai mẫu dương: mẫu logit=-3 (xác suất thấp, nghi nhiễu) và mẫu logit=+3 (xác suất cao)
    logits_noisy = torch.tensor([-3.0, 0.0], dtype=torch.float32)
    logits_clean = torch.tensor([3.0, 0.0], dtype=torch.float32)
    labels = torch.tensor([1.0, 0.0], dtype=torch.float32)

    bce_noisy = F.binary_cross_entropy_with_logits(logits_noisy, labels)
    rce_noisy = rce_loss(logits_noisy, labels, beta=1.0)
    bce_clean = F.binary_cross_entropy_with_logits(logits_clean, labels)
    rce_clean = rce_loss(logits_clean, labels, beta=1.0)

    # R-CE giảm loss mẫu nhiễu mạnh hơn hẳn mẫu sạch
    assert (bce_noisy - rce_noisy) > (bce_clean - rce_clean)


def test_rce_downweights_high_prob_negatives():
    # Hai mẫu âm (label=0): mẫu logit=+3 (p cao -> (1-p)^beta nhỏ) và mẫu logit=-3 (p thấp -> (1-p)^beta lớn)
    logits_high_p = torch.tensor([3.0], dtype=torch.float32)
    logits_low_p = torch.tensor([-3.0], dtype=torch.float32)
    labels = torch.tensor([0.0], dtype=torch.float32)

    beta = 1.0
    bce_high_p = F.binary_cross_entropy_with_logits(logits_high_p, labels)
    rce_high_p = rce_loss(logits_high_p, labels, beta=beta)
    bce_low_p = F.binary_cross_entropy_with_logits(logits_low_p, labels)
    rce_low_p = rce_loss(logits_low_p, labels, beta=beta)

    expected_high_p = bce_high_p * (1.0 - torch.sigmoid(logits_high_p)) ** beta
    expected_low_p = bce_low_p * (1.0 - torch.sigmoid(logits_low_p)) ** beta
    assert torch.allclose(rce_high_p, expected_high_p, atol=1e-6)
    assert torch.allclose(rce_low_p, expected_low_p, atol=1e-6)
    assert (bce_high_p - rce_high_p) > (bce_low_p - rce_low_p)


def test_mfbce_and_stage2_rce_interface(toy_interactions):
    model = stage2.model_for(RunConfig(stage="stage2", model="mf_bce", mitigation="rce"))
    assert isinstance(model, MFBCE)
    assert model.loss == "rce"
    assert model.loss_params == config.RCE_PARAMS

    model.epochs = 2
    model.batch_size = 4
    model.fit(toy_interactions, seed=0)
    scores = model.score([1, 2])
    assert np.isfinite(scores).all()


def test_drop_rate_schedule_ramp_and_validation():
    assert drop_rate_schedule(0, drop_rate=0.2, num_gradual=10) == pytest.approx(0.0)
    assert drop_rate_schedule(5, drop_rate=0.2, num_gradual=10) == pytest.approx(0.1)
    assert drop_rate_schedule(10, drop_rate=0.2, num_gradual=10) == pytest.approx(0.2)
    assert drop_rate_schedule(25, drop_rate=0.2, num_gradual=10) == pytest.approx(0.2)
    assert drop_rate_schedule(0, drop_rate=0.2, num_gradual=0) == pytest.approx(0.2)

    with pytest.raises(ValueError):
        drop_rate_schedule(-1)
    with pytest.raises(ValueError):
        drop_rate_schedule(0, drop_rate=-0.1)
    with pytest.raises(ValueError):
        drop_rate_schedule(0, drop_rate=1.0)
    with pytest.raises(ValueError):
        drop_rate_schedule(0, num_gradual=-1)


def test_tce_loss_drops_highest_loss_positives_and_keeps_negatives():
    # 2 mẫu dương: logit=-4 (loss rất cao, bị bỏ ở drop_rate=0.5) và logit=+2 (giữ);
    # 2 mẫu âm: logit=+3 (loss cao nhưng là mẫu âm -> luôn giữ) và logit=-2 (giữ).
    logits = torch.tensor([-4.0, 2.0, 3.0, -2.0], dtype=torch.float32, requires_grad=True)
    labels = torch.tensor([1.0, 1.0, 0.0, 0.0], dtype=torch.float32)

    loss = tce_loss(logits, labels, drop_rate=0.5)
    assert loss.ndim == 0
    assert torch.isfinite(loss)

    per_sample = F.binary_cross_entropy_with_logits(logits.detach(), labels, reduction="none")
    expected = per_sample[[1, 2, 3]].mean()
    assert torch.allclose(loss, expected, atol=1e-6)

    loss.backward()
    assert logits.grad is not None
    assert torch.isfinite(logits.grad).all()
    assert logits.grad[0].item() == pytest.approx(0.0)
    assert logits.grad[2].item() != 0.0


def test_tce_loss_edge_cases():
    logits = torch.tensor([-1.5, 0.5, 1.2, -0.7], dtype=torch.float32)
    labels = torch.tensor([1.0, 1.0, 0.0, 0.0], dtype=torch.float32)

    assert torch.allclose(
        tce_loss(logits, labels, drop_rate=0.0),
        F.binary_cross_entropy_with_logits(logits, labels),
        atol=1e-6,
    )

    empty = torch.tensor([], dtype=torch.float32)
    assert tce_loss(empty, empty, drop_rate=0.2).item() == pytest.approx(0.0)

    all_neg = torch.tensor([0.0, 0.0], dtype=torch.float32)
    assert torch.allclose(
        tce_loss(logits[:2], all_neg, drop_rate=0.5),
        F.binary_cross_entropy_with_logits(logits[:2], all_neg),
        atol=1e-6,
    )

    with pytest.raises(ValueError):
        tce_loss(logits, labels, drop_rate=-0.1)
    with pytest.raises(ValueError):
        tce_loss(logits, labels, drop_rate=1.0)


def test_mfbce_tce_interface(toy_interactions):
    model = MFBCE(
        factors=8,
        epochs=2,
        batch_size=4,
        loss="tce",
        loss_params={"drop_rate": 0.25, "num_gradual": 4, "exponent": 1.0},
    )
    model.fit(toy_interactions, seed=0)
    scores = model.score([1, 2])
    assert np.isfinite(scores).all()


@pytest.mark.skipif(not torch.cuda.is_available(), reason="Cần CUDA để kiểm tra tce_loss trên GPU")
def test_tce_loss_cuda_device():
    logits = torch.tensor([-3.0, 2.0, 1.5, -1.0], device="cuda", requires_grad=True)
    labels = torch.tensor([1.0, 1.0, 0.0, 0.0], device="cuda")
    loss = tce_loss(logits, labels, drop_rate=0.5)
    assert loss.device.type == "cuda"
    loss.backward()
    assert logits.grad is not None and logits.grad.device.type == "cuda"