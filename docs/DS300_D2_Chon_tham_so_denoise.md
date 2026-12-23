# D2 (2.3) — Chọn tham số `RCE_PARAMS` và `TCE_PARAMS` trên validation sạch

- **Người thực hiện:** Nhật Bảo (NB)
- **Ngày chốt:** 23/12/2026
- **Điều kiện chạy:** `all_0core` sạch (`attack=None, attack_level=0.0`), `--eval-split val`, `seed=0`, `model=mf_bce` (`factors=64, lr=1e-3, epochs=40, neg_per_pos=4`), thiết bị **`cuda` (Colab T4 GPU)**.
- **File kết quả thô:** [`results/stage2/d2_tuning_summary.json`](../results/stage2/d2_tuning_summary.json)

## Bảng kết quả trên validation sạch (`all_0core`)

| Biện pháp | `loss_params` | Device | `fit_s` (s) | NDCG@10 | Recall@10 | NDCG@20 | Recall@20 | Ghi chú |
|---|---|---|---:|---:|---:|---:|---:|---|
| `none` (M0 gốc) | `{}` | `cuda` | 81.15 | 0.01617 | 0.02740 | 0.02213 | 0.04749 | Đối chứng sạch |
| **`rce`** | **`{"beta": 0.5}`** | `cuda` | 69.65 | **0.01600** | **0.02669** | **0.02208** | **0.04736** | **Chọn `RCE_PARAMS`** |
| `rce` | `{"beta": 1.0}` | `cuda` | 69.92 | 0.00432 | 0.00930 | 0.00824 | 0.02280 | Sụt mạnh |
| `rce` | `{"beta": 1.5}` | `cuda` | 69.74 | 0.00262 | 0.00619 | 0.00487 | 0.01403 | Sụt mạnh |
| `rce` | `{"beta": 2.0}` | `cuda` | 69.88 | 0.00264 | 0.00656 | 0.00456 | 0.01316 | Sụt mạnh |
| **`tce`** | **`{"drop_rate": 0.1, "num_gradual": 1000, "exponent": 1.0}`** | `cuda` | 72.98 | **0.01496** | **0.02630** | **0.02060** | **0.04530** | **Chọn `TCE_PARAMS`** |
| `tce` | `{"drop_rate": 0.2, "num_gradual": 1000, "exponent": 1.0}` | `cuda` | 73.06 | 0.01420 | 0.02538 | 0.01951 | 0.04342 | Thấp hơn `0.1` |
| `tce` | `{"drop_rate": 0.3, "num_gradual": 1000, "exponent": 1.0}` | `cuda` | 73.41 | 0.01326 | 0.02334 | 0.01833 | 0.04088 | Thấp hơn `0.1` |

## Quyết định cập nhật `recsys/config.py`

- **`RCE_PARAMS = {"beta": 0.5}`**: giữ gần như nguyên vẹn chất lượng trên tập sạch (`NDCG@10 = 0.01600` so với `0.01617` của M0), tránh sụt giảm mạnh như giá trị tạm `beta = 1.0` (`0.00432`).
- **`TCE_PARAMS = {"drop_rate": 0.1, "num_gradual": 1000, "exponent": 1.0}`**: đạt `NDCG@10 = 0.01496` cao nhất trong các mức `drop_rate` thử nghiệm (`0.1, 0.2, 0.3`).
