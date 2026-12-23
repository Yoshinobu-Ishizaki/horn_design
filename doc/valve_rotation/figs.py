"""valve_rotation.md の図と数値を作る。

ローター(cad/rotor/ocp/rotor.py)の通路の芯線を植込の断面(XY、+Z = 回転子の側から見る)に描き、
静止・押した位置(−90°・+90°)で、重力の向きに一番低い点(水のたまる所)を求める。

入力: rotor.py の通路の寸法、valve_case.py の内径、重力の向き(model202611 の構え、
      cad/model202611/valve_assy/a103_parts/ocp/a103_export.py の gravity() の値)
出力: doc/valve_rotation/fig/water.png、標準出力に各通路の一番低い点

    PYTHONDONTWRITEBYTECODE=1 uv run python doc/valve_rotation/figs.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "cad" / "valves" / "ocp"))

import valve_case as VC  # noqa: E402

FIG = HERE / "fig"
plt.rcParams["font.family"] = ["Noto Sans CJK JP", "DejaVu Sans"]

# rotor.py の通路(同じ値。rotor.py は build123d の組立を読み込むので数値だけ写す)
PASS_Y, PASS_D = 6.5, 12.0
Z_F = 17.0
R = VC.R_TOP_IN - Z_F * math.tan(math.radians(VC.TAPER_DEG))  # F 管の階のローターの半径
G = np.array([-0.612, -0.791])  # 重力(model202611 の構え: 吹込管の入口の直線がマウスピースへ 20° 上がる)
G = G / np.linalg.norm(G)

# 口(ワールドの角度、+X から反時計回り)と、第 1〜3 での役割
PORTS = {45: "主管(隣の植込へ)", 135: "主管(隣の植込へ)", 225: "抜差の脚", 315: "抜差の脚"}


def passage(rot_deg: float, upper: bool) -> np.ndarray:
    """通路の芯線(ローターの外面まで)。upper: 静止で 45°–135° をつなぐ通路(主管の通路)。rot_deg: ローターの回転(+Z まわり)。"""
    s = 1.0 if upper else -1.0
    c = R / math.sqrt(2)
    leg = np.linspace(0, 1, 40)[:, None]
    a = np.array([-c, s * c]) + leg * (np.array([-PASS_Y, s * PASS_Y]) - np.array([-c, s * c]))
    b = np.array([-PASS_Y, s * PASS_Y]) + leg * (np.array([PASS_Y, s * PASS_Y]) - np.array([-PASS_Y, s * PASS_Y]))
    d = np.array([PASS_Y, s * PASS_Y]) + leg * (np.array([c, s * c]) - np.array([PASS_Y, s * PASS_Y]))
    pts = np.vstack([a, b, d])
    t = math.radians(rot_deg)
    m = np.array([[math.cos(t), -math.sin(t)], [math.sin(t), math.cos(t)]])
    return pts @ m.T


def lowest(pts: np.ndarray) -> tuple[np.ndarray, str]:
    """重力の向きに一番進んだ点と、それが口の端なら口の角度(そうでなければ「中」)。"""
    i = int(np.argmax(pts @ G))
    p = pts[i]
    if abs(np.linalg.norm(p) - R) < 1e-6:
        ang = round(math.degrees(math.atan2(p[1], p[0]))) % 360
        return p, f"{ang}°の口"
    return p, "ローターの中"


def main():
    FIG.mkdir(exist_ok=True)
    g_ang = math.degrees(math.atan2(G[1], G[0])) % 360
    print(f"rotor R at F level {R:.3f}; gravity {G.round(4).tolist()}, {g_ang:.2f} deg ({g_ang - 225:.2f} deg from the 225 deg port)")
    for p in PORTS:
        u = np.array([math.cos(math.radians(p)), math.sin(math.radians(p))])
        print(f"  port {p:3d}: angle to gravity {math.degrees(math.acos(u @ G)):6.2f} deg")
    states = [("静止", 0.0), ("押した: −90°(第 2・3)", -90.0), ("押した: +90°(第 1)", 90.0)]
    fig, axs = plt.subplots(1, 3, figsize=(13.5, 5.2))
    cols = {True: "#1f77b4", False: "#ff7f0e"}
    names = {True: "通路 A(静止で主管)", False: "通路 B(静止で抜差)"}
    for ax, (title, rot) in zip(axs, states):
        ax.add_patch(plt.Circle((0, 0), R, fill=False, color="0.4", lw=1.5))
        for p, role in PORTS.items():
            u = np.array([math.cos(math.radians(p)), math.sin(math.radians(p))])
            ax.plot(*np.c_[u * R, u * (R + 7)], color="0.6", lw=10, solid_capstyle="butt", alpha=0.5)
            ax.text(*(u * (R + 11.5)), f"{p}°\n{role}", ha="center", va="center", fontsize=8)
        for up in (True, False):
            pts = passage(rot, up)
            ax.plot(pts[:, 0], pts[:, 1], color=cols[up], lw=2.5, label=names[up])
            q, where = lowest(pts)
            ax.plot(*q, "o", ms=9, color=cols[up], mec="k")
            print(f"{title:18s} {names[up]:14s}: lowest {q.round(2).tolist()} -> {where}")
        ax.annotate("", xy=G * 9, xytext=(0, 0), arrowprops=dict(arrowstyle="-|>", color="k", lw=1.5))
        ax.text(*(G * 4 + np.array([3.5, 0])), "g", fontsize=11)
        ax.set_title(title, fontsize=11)
        ax.set_aspect("equal")
        ax.set_xlim(-27, 27)
        ax.set_ylim(-27, 27)
        ax.axis("off")
    h, lab = axs[0].get_legend_handles_labels()
    fig.legend(h, lab, loc="lower center", ncol=2, fontsize=9)
    fig.suptitle("第 1〜3 植込の F 管の階(+Z = 回転子の側から見る)。● は重力 g の向きに一番低い点(水のたまる所)", fontsize=11)
    fig.tight_layout(rect=(0, 0.06, 1, 0.93))
    out = FIG / "water.png"
    fig.savefig(out, dpi=110)
    print(f"saved {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
