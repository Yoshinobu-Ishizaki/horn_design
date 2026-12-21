"""F 管 3 の 2 つの道(low = F 管抜差 2 の中管 2・外管の下を通る、high = 上を通る)の図と曲げ量(K2)を README 用に出す
(2026-12-21 ユーザー指示「README に F 管 3 が F 管 1 につながる外管の上を通るか下を通るかの比較を論じる。それぞれの図と曲げ量 K2 を比較」)。
図: 横から(+X から見る、Y-Z)と上から(Z-Y の top view: X が左、+Y が上)、周りの管(吹込管・主管の中管 2・F 管抜差 2 の中管 2 と外管・J 字管)の芯線と、
X に沿う管は断面の円(外管 R 6.8、管 R 6.4)で。ほかに曲率の分布の比較。
出力: cad/model_horner/img/f3_route_{low,high}.png、f3_route_curvature.png
実行: PYTHONDONTWRITEBYTECODE=1 uv run python cad/model_horner/tools/f3_route_figure.py
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "ocp"))
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "doc/eval_curvature"))
import bow_plane as BPL  # noqa: E402
import horner_mouthpipe as MP  # noqa: E402
import slides as SL  # noqa: E402
import tubes as TB  # noqa: E402
import valve_layout as VL  # noqa: E402
from eval_curvature import k2  # noqa: E402

OUT = HERE.parent / "img"
plt.rcParams["font.family"] = ["Noto Sans CJK JP", "IPAexGothic", "sans-serif"]


def pts(w, n=1500):
    return np.array([tuple(w.position_at(t)) for t in np.linspace(0, 1, n)])


def curvature(P):
    d1 = np.gradient(P, axis=0)
    d2 = np.gradient(d1, axis=0)
    return np.linalg.norm(np.cross(d1, d2), axis=1) / np.linalg.norm(d1, axis=1) ** 3


def j_tube():
    X = np.array([1.0, 0, 0])
    ja = np.array(VL.plusx_knuckle_exit(VL.V4_X, VL.V4_Y, 34.0 + VL.V4_DZ, upper=False))
    jb = np.array(VL.plusx_knuckle_exit(VL.V1_X, 0.0, 34.0, upper=True))
    x1 = ja[0] + VL.J_SHORT
    p1, q2 = np.array([x1, ja[1], ja[2]]), np.array([x1, jb[1], jb[2]])
    c = (p1 + q2) / 2
    uu = (p1 - c) / VL.J_R
    th = np.linspace(0, np.pi, 200)[:, None]
    return np.vstack([np.linspace(ja, p1, 50), c + VL.J_R * (np.cos(th) * uu + np.sin(th) * X), np.linspace(q2, jb, 100)])


def surroundings():
    (_, ym2), _, _ = SL.SLIDES["main_slide"]
    x0m = SL.open_x("main_slide", 2)
    main2 = np.array([[x0m, ym2, BPL.A * ym2 + BPL.B], [x0m + SL.inner_len("main_slide", 2), ym2, BPL.A * ym2 + BPL.B]])
    (_, _), (p2, l2) = SL.f2_axes()
    f2 = np.array([p2, np.array(p2) + [l2, 0, 0]])
    return {"吹込管": (pts(MP.centerline(), 3000), "tab:green", 6.4), "主管抜差 中管 2": (main2, "tab:purple", 6.8),
            "F 管抜差 2 中管 2(F 管 1 へ)": (f2, "tab:red", 6.8), "J 字管": (j_tube(), "tab:olive", 6.4)}


def route_info(route):
    w = TB.f3_centerline(route)
    P = pts(w, 3000)
    bez = pts(type(w)([w.edges()[1]]), 3000)
    k = curvature(bez)[5:-5]
    return w, P, k2(P), 1 / k.max(), k  # K2 は直線を含む全体(最適化のときと同じ)


def figure(route, label, sur):
    w, P, K2, rmin, _ = route_info(route)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 4.6))
    for name, (Q, col, r) in sur.items():
        along_x = np.ptp(Q[:, 1]) < 1e-6 and np.ptp(Q[:, 2]) < 1e-6
        if along_x:
            a1.add_patch(plt.Circle((Q[0, 1], Q[0, 2]), r, color=col, alpha=0.35, label=name))
        else:
            a1.plot(Q[:, 1], Q[:, 2], color=col, lw=1.2, label=name)
        a2.plot(-Q[:, 0], Q[:, 1], color=col, lw=6 if along_x else 1.2, alpha=0.5 if along_x else 1, solid_capstyle="butt")
    for ax in (a1, a2):
        ax.set_aspect("equal")
        ax.grid(alpha=0.3)
    a1.plot(P[:, 1], P[:, 2], color="tab:blue", lw=2.2, label=f"F 管 3({label})")
    a2.plot(-P[:, 0], P[:, 1], color="tab:blue", lw=2.2)
    a1.set_xlim(-95, 25)
    a1.set_ylim(0, 100)
    a1.set_xlabel("y")
    a1.set_ylabel("z")
    a1.set_title("横から(+X から見る)")
    a2.set_xlim(-130, -20)
    a2.set_ylim(-95, 25)
    a2.set_xticks(a2.get_xticks(), [f"{-v:g}" for v in a2.get_xticks()])
    a2.set_xlabel("x(左が +X)")
    a2.set_ylabel("y")
    a2.set_title("上から(top view)")
    a1.legend(fontsize=7, loc="lower left")
    fig.suptitle(f"F 管 3 {label}: K2 {K2:.3f}、最小 R {rmin:.1f}、芯線 {w.length:.1f}")
    fig.tight_layout()
    out = OUT / f"f3_route_{route}.png"
    fig.savefig(out, dpi=90)
    plt.close(fig)
    print(f"{route}: K2 {K2:.3f}, Rmin {rmin:.2f}, length {w.length:.3f} -> {out}")


def curvature_figure():
    fig, ax = plt.subplots(figsize=(7, 3.2))
    for route, label, col in (("low", "下(採用)", "tab:blue"), ("high", "上(Horner と同じ)", "tab:orange")):
        w, _, K2, _, k = route_info(route)
        s = np.linspace(0, w.edges()[1].length, len(k))
        ax.plot(s, k, color=col, label=f"{label} K2 {K2:.3f}")
    ax.axhline(1 / 25, color="gray", ls="--", lw=0.8, label="1/25(最小 R 25)")
    ax.set_xlabel("曲線部の芯線に沿った長さ")
    ax.set_ylabel("曲率 1/mm")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(OUT / "f3_route_curvature.png", dpi=90)
    plt.close(fig)


def main():
    OUT.mkdir(exist_ok=True)
    sur = surroundings()
    figure("low", "下を通す(採用)", sur)
    figure("high", "上を通す(Horner と同じ)", sur)
    curvature_figure()


if __name__ == "__main__":
    main()
