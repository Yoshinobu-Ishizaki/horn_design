"""sweep_s.py の結果(result_sweep_s.json)を図にする。dB はそのままの値。

- sweep_shape.png: 吹込管の径(左、そのままの値)と、直線のテーパーからの差(右)。点は最も差が大きくなる位置 x_h
- sweep_db_partial.png: ピークの高さ(dB)を倍音ごとに、s ごとの線で(左 Bb 管、右 F 管)
- sweep_db_h.png: ピークの高さ(dB)を膨らみ h に対して、倍音ごとの線で(左 Bb 管、右 F 管)

    uv run python impedance/mouthpipe/plot_sweep_s.py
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
import compare_peaks as C  # noqa: E402
import sweep_s as W  # noqa: E402

N_MAX = 16
N_H = range(2, 13)  # dB−h の図に描く倍音


def main() -> None:
    res = json.loads((HERE / "result_sweep_s.json").read_text())
    cmap = plt.get_cmap("coolwarm")
    s_all = [e["s"] for e in res]
    col = {s: cmap((s - min(s_all)) / (max(s_all) - min(s_all))) for s in s_all}

    x = np.linspace(0, C.L_DESIGN, 2001)
    lin = C.D0_DESIGN + (C.D1 - C.D0_DESIGN) * x / C.L_DESIGN
    xw = np.linspace(0, C.LEN_MP, 2001)  # 吹込管の区間全体(450 の先は ⌀12 の円筒)
    fig, ax = plt.subplots(1, 2, figsize=(12, 4.5))
    for e in res:
        d = np.where(xw <= C.L_DESIGN, W.mouthpipe(np.minimum(xw, C.L_DESIGN), e["s"]), C.D1)
        ax[0].plot(xw, d, color=col[e["s"]], label=f"s = {e['s']:+.1f} (h = {e['h']:+.3f})")
        ax[1].plot(x, W.mouthpipe(x, e["s"]) - lin, color=col[e["s"]])
        if abs(e["h"]) > 1e-9:
            ax[0].plot(e["x_h"], float(W.mouthpipe(e["x_h"], e["s"])), "o", color=col[e["s"]], ms=4)
            ax[1].plot(e["x_h"], e["h"], "o", color=col[e["s"]], ms=4)
    ax[0].set_ylabel("D [mm]")
    ax[0].legend(fontsize=7)
    ax[1].axhline(0, color="k", lw=0.6)
    ax[1].set_ylabel("D - linear taper [mm]")
    for a in ax:
        a.set_xlabel("x [mm] from the mouthpipe entry (mouthpiece exit)")
        a.grid(True, lw=0.3)
    fig.tight_layout()
    fig.savefig(HERE / "sweep_shape.png", dpi=110)

    fig, axs = plt.subplots(1, 2, figsize=(12, 4.5), sharey=True)
    n = np.arange(1, N_MAX + 1)
    for a, key in zip(axs, ("Bb", "F")):
        for e in res:
            db = {z["n"]: z["dB"] for z in e["peaks"][key]}
            a.plot(n, [db[k] for k in n], "o-", ms=3, lw=1, color=col[e["s"]], label=f"s = {e['s']:+.1f} (h = {e['h']:+.2f})")
        a.set_xticks(n)
        a.set_xlabel(f"partial ({key} horn, right hand)")
        a.grid(True, lw=0.3)
    axs[0].set_ylabel("peak height [dB]")
    axs[1].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(HERE / "sweep_db_partial.png", dpi=110)

    fig, axs = plt.subplots(1, 2, figsize=(12, 5), sharey=True)
    h = [e["h"] for e in res]
    pc = plt.get_cmap("viridis")
    for a, key in zip(axs, ("Bb", "F")):
        for i, k in enumerate(N_H):
            v = [next(z for z in e["peaks"][key] if z["n"] == k) for e in res]
            c = pc(i / (len(N_H) - 1))
            a.plot(h, [z["dB"] for z in v], "o-", ms=3, color=c)
            a.annotate(f"{k} {v[-1]['note']}", (h[-1], v[-1]["dB"]), xytext=(4, 0), textcoords="offset points", fontsize=7,
                       color=c, va="center")
        a.axvline(0, color="k", lw=0.6)
        a.set_xlim(min(h) - 0.05, max(h) + 0.35)
        a.set_xlabel(f"bulge h [mm] (max deviation from the linear taper)  —  {key} horn, right hand")
        a.grid(True, lw=0.3)
    axs[0].set_ylabel("peak height [dB]")
    fig.tight_layout()
    fig.savefig(HERE / "sweep_db_h.png", dpi=110)

    print("s      h      x_h   | Bb dB 3-11: min  max  range | F dB 3-13: min  max  range")
    for e in res:
        b = [z["dB"] for z in e["peaks"]["Bb"] if 3 <= z["n"] <= 11]
        f = [z["dB"] for z in e["peaks"]["F"] if 3 <= z["n"] <= 13]
        print(f"{e['s']:+.1f} {e['h']:+.3f} {e['x_h']:6.1f} | {min(b):6.2f} {max(b):6.2f} {max(b) - min(b):5.2f} | "
              f"{min(f):6.2f} {max(f):6.2f} {max(f) - min(f):5.2f}")


if __name__ == "__main__":
    main()
