"""model_imp.py の結果(result_model.json)を図にする: ピークの高さ(dB)と音程(f' との差、セント)。参考に bell03 の計算(上流は RefHorn)を灰色で。

    uv run python impedance/model202611/plot_model.py
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
N = 16
REF_N = {"Bb": 6, "F": 8}


def main() -> None:
    res = json.loads((HERE / "result_model.json").read_text())["peaks"]
    ref = json.loads((ROOT / "impedance/mouthpipe/result_peaks.json").read_text())["ref"]["peaks"]
    n = np.arange(2, N + 1)
    fig, ax = plt.subplots(2, 2, figsize=(12, 8), sharex=True)
    for j, key in enumerate(("Bb", "F")):
        a = {e["n"]: e for e in res[key]}
        b = {e["n"]: e for e in ref[key]}
        r = REF_N[key]
        ax[0, j].plot(n, [a[k]["dB"] for k in n], "o-", label="model202611 (cup base, log s = 1.75)")
        ax[0, j].plot(n, [b[k]["dB"] for k in n], "o--", color="0.6", ms=3, label="bell03 calc (RefHorn upstream)")
        ax[1, j].plot(n, [a[k]["cents"] - a[r]["cents"] for k in n], "o-", label=f"model202611 (f' {a[r]['cents']:+.1f})")
        ax[1, j].plot(n, [b[k]["cents"] - b[r]["cents"] for k in n], "o--", color="0.6", ms=3, label=f"bell03 calc (f' {b[r]['cents']:+.1f})")
        ax[0, j].set_ylabel("peak height [dB]")
        ax[1, j].set_ylabel("cents vs f'")
        ax[1, j].axhline(0, color="k", lw=0.6)
        ax[1, j].set_xlabel(f"partial ({key} horn, right hand)")
        for a_ in ax[:, j]:
            a_.set_xticks(n)
            a_.grid(True, lw=0.3)
            a_.legend(fontsize=8)
        for k in n:
            ax[1, j].annotate(a[k]["note"], (k, a[k]["cents"] - a[r]["cents"]), xytext=(0, 6), textcoords="offset points", fontsize=7, ha="center")
    fig.tight_layout()
    fig.savefig(HERE / "model_peaks.png", dpi=110)
    print(f"-> {HERE / 'model_peaks.png'}")


if __name__ == "__main__":
    main()
