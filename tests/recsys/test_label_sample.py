"""Test công cụ tính λ và kappa từ file nhãn tay (dữ liệu giả)."""
from __future__ import annotations

from recsys.mitigation.label_sample import cohen_kappa, compute_lambda

HEADER = ["dau_hieu", "review_id", "rating", "title", "content", "nhan", "nguoi_gan", "ghi_chu"]


def _write(path, rows, sep=","):
    lines = [sep.join(HEADER)] + [sep.join(str(v) for v in r) for r in rows]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8-sig")
    return path


ROWS_A = [
    ["promo", 1, 5, "t", "noi dung a", 1, "", ""],
    ["promo", 2, 5, "t", "noi dung b", 0, "", ""],
    ["promo", 3, 5, "t", "noi dung c", 0, "", ""],
    ["burst", 4, 5, "t", "", "", "", "khong co noi dung"],  # ô nhãn trống
    ["burst", 5, 5, "t", "noi dung d", 1, "", ""],
]


def test_lambda_bo_qua_o_trong(tmp_path):
    out = compute_lambda(_write(tmp_path / "a.csv", ROWS_A))
    assert out["promo"] == {"n_da_gan": 3, "precision": round(1 / 3, 3)}
    assert out["burst"] == {"n_da_gan": 1, "precision": 1.0}


def test_doc_duoc_dau_cham_phay(tmp_path):
    out = compute_lambda(_write(tmp_path / "a.csv", ROWS_A, sep=";"))
    assert out["promo"]["n_da_gan"] == 3


def test_kappa_hai_file_khac_dau_phan_cach(tmp_path):
    a = _write(tmp_path / "a.csv", ROWS_A)
    rows_b = [r.copy() for r in ROWS_A]
    rows_b[1][5] = 1  # lệch 1 dòng
    b = _write(tmp_path / "b.csv", rows_b, sep=";")
    out = cohen_kappa(a, b)
    assert out["n"] == 4  # dòng nhãn trống bị bỏ
    assert out["dong_y"] == 0.75
