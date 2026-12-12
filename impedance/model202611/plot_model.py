"""model_imp.py の結果を図にする。
- model_peaks.png: ピークの高さ(dB)と音程(f' との差、セント)。参考に bell03 の計算(上流は RefHorn)を灰色で(result_model.json)。
- model_curve.png: 入力インピーダンスの曲線(Bb 管・F 管、右手補正あり。out/model202611_*.imp。右手補正はベル側の行に掛けてから calcimp に渡している)。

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
    plot_curve(res)


def plot_curve(res: dict, f_max: float = 1000.0) -> None:
    """入力インピーダンスの大きさ(calcimp の dB)を周波数に対して。ピークに音名を付ける。"""
    fig, ax = plt.subplots(2, 1, figsize=(12, 7), sharex=True)
    for j, (key, color) in enumerate((("Bb", "C0"), ("F", "C1"))):
        d = np.genfromtxt(HERE / f"out/model202611_{key}.imp", delimiter=",", names=True)
        m = (d["freq"] > 0) & (d["freq"] <= f_max)
        ax[j].plot(d["freq"][m], d["mag"][m], color=color, lw=0.9)
        for e in res[key]:
            if e["n"] >= 2 and e["f"] <= f_max:
                ax[j].plot(e["f"], e["dB"], "o", color=color, ms=3)
                ax[j].annotate(f"{e['note']}\n{e['cents']:+.0f}", (e["f"], e["dB"]), xytext=(0, 4), textcoords="offset points", fontsize=7, ha="center")
        ax[j].set_ylabel("|Z| [dB]")
        ax[j].set_title(f"{key} horn, right hand (cents from equal temperament, a' = 442 Hz)", fontsize=10)
        ax[j].grid(True, lw=0.3)
    ax[1].set_xlabel("frequency [Hz]")
    ax[1].set_xlim(0, f_max)
    fig.tight_layout()
    fig.savefig(HERE / "model_curve.png", dpi=110)
    print(f"-> {HERE / 'model_curve.png'}")


if __name__ == "__main__":
    main()
