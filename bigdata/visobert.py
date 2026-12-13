"""Nạp đúng kiến trúc TransformerForSpamDetection của ViSoLex cho suy luận."""
from __future__ import annotations

from pathlib import Path
from typing import Any

MODEL_ID = "visolex/visobert-spam-binary"
REVISION = "fe092af8120ce1070a4730cd05a1e4f4f3f5af75"
_FILES = ("config.json", "model.safetensors", "sentencepiece.bpe.model",
          "special_tokens_map.json", "tokenizer_config.json")


def snapshot(*, local_only: bool) -> Path:
    """Chỉ driver tải mô hình. Các worker dùng cùng phiên bản đã lưu trên máy."""
    from huggingface_hub import snapshot_download

    return Path(snapshot_download(
        repo_id=MODEL_ID, revision=REVISION, allow_patterns=list(_FILES),
        local_files_only=local_only,
    ))


def load_classifier(root: Path) -> Any:
    """Đọc safetensors nghiêm ngặt, dừng nếu sai nhãn, thiếu hoặc thừa trọng số."""
    import torch
    from safetensors.torch import load_file
    from transformers import AutoConfig, XLMRobertaModel
    from transformers.modeling_outputs import SequenceClassifierOutput

    config = AutoConfig.from_pretrained(root, local_files_only=True)
    if config.model_type != "xlm-roberta" or config.id2label != {0: "Non-spam", 1: "Spam"}:
        raise ValueError("Checkpoint không đúng kiến trúc hoặc thứ tự nhãn ViSoBERT.")

    # https://huggingface.co/visolex/visobert-spam-binary/blob/fe092af8120ce1070a4730cd05a1e4f4f3f5af75/models.py
    class ReviewClassifier(torch.nn.Module):
        def __init__(self) -> None:
            super().__init__()
            self.encoder = XLMRobertaModel(config, add_pooling_layer=True)
            self.dropout = torch.nn.Dropout(0.1)
            self.classifier = torch.nn.Linear(config.hidden_size, 2)

        def forward(self, **batch: Any) -> SequenceClassifierOutput:
            hidden = self.encoder(**batch).last_hidden_state
            return SequenceClassifierOutput(logits=self.classifier(self.dropout(hidden[:, 0, :])))

    model = ReviewClassifier()
    model.load_state_dict(load_file(str(root / "model.safetensors")), strict=True)
    return model.eval()
