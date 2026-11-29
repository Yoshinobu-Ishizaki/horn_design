"""sweep_cup.py の結果を図にする: カップの形(cup_shape.png、リムの近く cup_rim.png)、ピークの高さ(cup_db.png)、音程の変化(cup_cents.png)。

    uv run python impedance/mouthpiece/plot_sweep_cup.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "impedance/model202611"))
import cup as C  # noqa: E402
import sweep_cup as S  # noqa: E402

NS = {"Bb": range(2, 13), "F": range(2, 17)}
# 水準の色: 1 つの色相の明るさの段(小さい値 → 大きい値)。基準は真ん中の段
SHADES = ["#9ec5e8", "#2f6fb0", "#0b2f5c"]
REF = dict(color="0.55", ls="--", lw=1.2)


def keys_of(p: str) -> list[str]:
    return [("base" if v == getattr(S.BASE, p) else f"{p}={v:g}") for v in S.LEVELS[p]]


def main() -> None:
    data = json.loads((HERE / "result_sweep_cup.json").read_text())
    res = data["results"]
    params = list(S.LEVELS)
    refmp = S.M.bb_rows(S.lengths())[0][: S.M.MP_ROWS]

    # 1. 形
    fig, ax = plt.subplots(2, 3, figsize=(15, 8), sharey=True)
    ax = ax.ravel()
    xr, dr = C.profile_xy(C.mp_rows(None, refmp))
    for a, p in zip(ax, params):
        a.plot(xr, dr, label="RefMP", **REF)
        for k, col, v in zip(keys_of(p), SHADES, S.LEVELS[p]):
            x, d = C.profile_xy(C.mp_rows(S.BASE.with_(**{p: v}), refmp))
            a.plot(x, d, color=col, lw=1.6, label=f"{S.label(p, v)}  (V {res[k]['v_cup']:.2f} cm3, rim D {res[k]['cup']['rim_D']:.2f})")
        a.set_title(p)
        a.set_xlim(0, 64)
        a.set_xticks(range(0, 65, 8))
        a.set_ylim(0, 22)
        a.set_xlabel("x from rim [mm]")
        a.grid(True, lw=0.3)
        a.legend(fontsize=7, loc="upper right")
    ax[0].set_ylabel("bore diameter [mm]")
    ax[3].set_ylabel("bore diameter [mm]")
    fig.suptitle(f"mouthpiece profile (cup function, one parameter at a time; V = volume x 0-{C.X_BB:g})")
    fig.tight_layout()
    fig.savefig(HERE / "cup_shape.png", dpi=110)
    for a in ax:  # リムの近く
        a.set_xlim(0, 8)
        a.set_xticks(range(0, 9))
        a.set_ylim(14, 24)
        a.set_aspect("equal")
    fig.suptitle("rim (x 0-8, equal aspect)")
    fig.savefig(HERE / "cup_rim.png", dpi=110)

    # 2. ピークの高さ、3. 音程の変化(基準との差)
    for what, fname, ylab in (("dB", "cup_db.png", "peak height [dB, at D 21.74]"), ("cents", "cup_cents.png", "cents - base")):
        fig, ax = plt.subplots(len(params), 2, figsize=(12, 2.6 * len(params)), sharex="col")
        for i, p in enumerate(params):
            for j, horn in enumerate(("Bb", "F")):
                a = ax[i, j]
                n = np.array(list(NS[horn]))
                base = {e["n"]: e for e in res["base"][horn]}

                def y(key):
                    e = {q["n"]: q for q in res[key][horn]}
                    return np.array([e[k][what] - (base[k][what] if what == "cents" else 0) for k in n])

                a.plot(n, y("RefMP"), marker="o", ms=3, label="RefMP", **REF)
                for k, col, v in zip(keys_of(p), SHADES, S.LEVELS[p]):
                    a.plot(n, y(k), "o-", color=col, ms=4, lw=1.6, label=S.label(p, v))
                if what == "cents":
                    a.axhline(0, color="k", lw=0.6)
                a.set_xticks(n)
                a.grid(True, lw=0.3)
                a.set_ylabel(ylab)
                a.legend(fontsize=7, ncol=4, loc="best")
                if i == 0:
                    a.set_title(f"{horn} horn (right hand)")
                if i == len(params) - 1:
                    a.set_xlabel("partial")
        fig.tight_layout()
        fig.savefig(HERE / fname, dpi=100)
    print("-> cup_shape.png, cup_rim.png, cup_db.png, cup_cents.png")


if __name__ == "__main__":
    main()
