"""Hình H3: trọng số w_ui theo độ dài lịch sử n_u (Trust, ESAR V1, ESAR V2), thang xám, khổ 16 cm.

Số được tính bằng chính hàm trong recsys.mitigation.esar với tham số trong recsys.config.
Chạy từ thư mục gốc repo:  python docs/TB/latex/TB_H3_ve_hinh.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator

HERE = Path(__file__).resolve()
ROOT = next(p for p in HERE.parents if (p / "recsys" / "config.py").exists())
sys.path.insert(0, str(ROOT))
from recsys import config  # noqa: E402
from recsys.mitigation.esar import base_penalty, esar_v1_weight, esar_v2_weight  # noqa: E402

N_U = (1, 2, 3, 5, 10, 20, 50, 100)
OUT = HERE.parents[1] / "figures"
TEXT = {
    "vi": dict(x="Độ dài lịch sử người dùng $n_u$ (thang log)", y="Trọng số $w_{ui}$",
               promo="(a) Cờ quảng bá", burst="(b) Cờ dồn dập", fake="hồ sơ chèn ($n_u = 2$)", sep=","),
    "en": dict(x="User history length $n_u$ (log scale)", y="Weight $w_{ui}$",
               promo="(a) Promotion flag", burst="(b) Burst flag", fake="injected profiles ($n_u = 2$)", sep="."),
}
STYLES = {  # nhãn: (màu xám, kiểu nét, ký hiệu, màu nền ký hiệu)
    "Trust": ("#767676", (0, (4, 2)), "s", "#767676"),
    "ESAR V1": ("#000000", (0, (5, 1.5, 1, 1.5)), "^", "#FFFFFF"),
    "ESAR V2": ("#000000", "-", "o", "#000000"),
}


def weights(flag: str) -> dict[str, np.ndarray]:
    """Trọng số tại từng n_u khi chỉ một cờ bật: mỗi người dùng giả lập có n_u sản phẩm khác nhau."""
    train = pd.DataFrame([(u, p) for u, n in enumerate(N_U) for p in range(n)], columns=["user_id", "product_id"])
    for name in config.FLAG_NAMES:
        train[name] = name == flag
    first = ~train.duplicated("user_id").to_numpy()
    trust = np.clip(1.0 - base_penalty(train), config.TRUST_EPS, 1.0)
    return {"Trust": trust[first], "ESAR V1": esar_v1_weight(train)[first], "ESAR V2": esar_v2_weight(train)[first]}


def draw(lang: str) -> None:
    t = TEXT[lang]
    num = lambda v, d: f"{v:.{d}f}".replace(".", t["sep"])  # noqa: E731
    plt.rcParams.update({
        "font.family": "Times New Roman", "mathtext.fontset": "stix", "font.size": 9, "axes.titlesize": 9.5,
        "axes.labelsize": 9, "xtick.labelsize": 8.5, "ytick.labelsize": 8.5, "legend.fontsize": 9,
        "axes.linewidth": .6, "axes.spines.top": False, "axes.spines.right": False,
        "xtick.major.width": .6, "ytick.major.width": .6, "pdf.fonttype": 42,
    })
    fig, axes = plt.subplots(1, 2, figsize=(16 / 2.54, 6.4 / 2.54), layout="constrained")
    fig.get_layout_engine().set(wspace=.06)
    spec = {"promo": ((.86, 1.0), np.arange(.87, .991, .03), 2), "burst": ((.965, 1.0), np.arange(.97, .9951, .005), 3)}
    for ax, flag in zip(axes, ("promo", "burst")):
        ylim, ticks, digits = spec[flag]
        w = weights(flag)
        ax.axvline(2, color="#8C8C8C", lw=.7, ls=(0, (1, 1.6)), zorder=0)
        for name, (color, ls, marker, face) in STYLES.items():
            ax.plot(N_U, w[name], color=color, ls=ls, lw=1.2, marker=marker, ms=4.4, mfc=face, mec=color, mew=.9, label=name)
        for name, dx, dy, ha, va in (("ESAR V1", 4, 4, "left", "bottom"), ("ESAR V2", -3, -5, "right", "top")):
            ax.annotate(num(w[name][1], 4), (2, w[name][1]), xytext=(dx, dy), textcoords="offset points", ha=ha, va=va, fontsize=8.5)
        ax.text(2.12, ylim[1], t["fake"], fontsize=8.5, style="italic", va="top", ha="left")
        ax.set_xscale("log")
        ax.xaxis.set_major_locator(FixedLocator(N_U))
        ax.xaxis.set_minor_locator(NullLocator())
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
        ax.set_yticks(ticks)
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _, d=digits: num(v, d)))
        ax.set(xlim=(.9, 115), ylim=ylim, xlabel=t["x"], ylabel=t["y"])
        ax.set_title(t[flag], loc="left", fontweight="bold")
        print(lang, flag, {k: np.round(v, 4).tolist() for k, v in w.items()} if lang == "vi" else "")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="outside upper center", ncols=3, frameon=False, handlelength=3.2, columnspacing=2.4)
    for ext in ("pdf", "png"):
        fig.savefig(OUT / f"TB_H3_trong_so_v3_{lang}.{ext}", dpi=350, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    for language in ("vi", "en"):
        draw(language)
