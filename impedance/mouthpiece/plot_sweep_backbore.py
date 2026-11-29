"""sweep_backbore.py の結果を図にする(backbore.png): 上段 バックボアの径と単純なテーパーとの差、中段 ピークの高さ、下段 音程の変化(s = 0 との差)。

    uv run python impedance/mouthpiece/plot_sweep_backbore.py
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
sys.path.insert(0, str(HERE))
import cup as C  # noqa: E402
import sweep_backbore as B  # noqa: E402
import sweep_cup as S  # noqa: E402

NS = {"Bb": range(2, 13), "F": range(2, 17)}
SHADES = ["#9ec5e8", "#2f6fb0", "#0b2f5c"]  # s の小さい順(1 つの色相の明るさの段)


def main() -> None:
    res = json.loads((HERE / "result_sweep_backbore.json").read_text())["results"]
    keys = [B.key_of(s) for s in B.S_LEVELS]
    fig, ax = plt.subplots(3, 2, figsize=(12, 10))

    x = np.linspace(C.X_BB, C.MP_LEN, 600)
    for k, col, s in zip(keys, SHADES, B.S_LEVELS):
        c = S.BASE.with_(s_bb=s)
        e = res[k]
        lab = f"s {s:g} (h {e['h']:.2f} mm, V {e['v_bb']:.3f} cm3)"
        ax[0, 0].plot(x, C.backbore(c, x), color=col, lw=1.6, label=lab)
        ax[0, 1].plot(x, C.backbore(c, x) - C.backbore(S.BASE, x), color=col, lw=1.6, label=lab)
        if s:
            ax[0, 1].plot([e["x_h"]], [e["h"]], "o", color=col, ms=5)
    ax[0, 0].set_ylabel("backbore diameter [mm]")
    ax[0, 1].set_ylabel("diameter - simple taper [mm]")
    for a in ax[0]:
        a.set_xlabel("x from rim [mm]")
        a.grid(True, lw=0.3)
        a.legend(fontsize=8)

    for j, horn in enumerate(("Bb", "F")):
        n = np.array(list(NS[horn]))
        base = {e["n"]: e for e in res["base"][horn]}
        for k, col, s in zip(keys, SHADES, B.S_LEVELS):
            e = {q["n"]: q for q in res[k][horn]}
            ax[1, j].plot(n, [e[m]["dB"] for m in n], "o-", color=col, ms=4, lw=1.6, label=f"s {s:g}")
            ax[2, j].plot(n, [e[m]["cents"] - base[m]["cents"] for m in n], "o-", color=col, ms=4, lw=1.6, label=f"s {s:g}")
        ax[1, j].set_title(f"{horn} horn (right hand)")
        ax[1, j].set_ylabel(f"peak height [dB, at input D {S.D_REF:g}]")
        ax[2, j].set_ylabel("cents - (s = 0)")
        ax[2, j].axhline(0, color="k", lw=0.6)
        ax[2, j].set_xlabel("partial")
        for a in ax[1:, j]:
            a.set_xticks(n)
            a.grid(True, lw=0.3)
            a.legend(fontsize=8)
    fig.suptitle(f"backbore x {C.X_BB:g}-{C.MP_LEN:g}, D {2 * S.BASE.Rt:g} -> {C.D_EXIT:g}, log type; cup fixed at base")
    fig.tight_layout()
    fig.savefig(HERE / "backbore.png", dpi=100)
    print("-> backbore.png")


if __name__ == "__main__":
    main()
