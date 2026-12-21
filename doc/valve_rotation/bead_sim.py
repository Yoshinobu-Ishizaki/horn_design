"""水を小さなビーズ玉に置き換えた、ローターの中の水の動き(2 次元の運動学シミュレーション)。

第 1〜3 植込の 1 つの階の断面(XY、+Z = 回転子の側から見る)。抜差の頭(枝管の −Y の脚)が右上 45° を向く構え
(座奏の休み・非演奏時)で、重力 g は 135° の向き(+X から反時計回り)になる。

1. 静止: 抜差から降りてきた水(玉)が、315° の口からローターの通路 B に降りてたまる。
2. レバーを押す: ローターを 90° 回す。左は時計回り(−90°、第 2・3)、右は反時計回り(+90°、第 1)。
3. 押したまま: 玉がどこへ行くか。

モデル:
- 通路は cad/rotor/ocp/rotor.py の芯線(135° の線 → y = ±6.5 の直線 → 45° の線、内径 12)。ローターの外面(F 管の階の半径)の内側だけ。
- 口と枝管: 孔の向きの直線(軸から 10√2 の角まで)と 45° 折れた 2 本目(cad/valves/ocp/valve_assy.py の向き)。内径 12。
- 玉: 半径 RB の円板。重力・壁(符号付き距離の関数への射影)・玉どうしの押し合い(位置ベースの解法)。表面張力・空気は扱わない。
- 押す → 押したまま → 戻す → 静止 → もう一度押す → 押したまま(ローターを 2 回操作する)。
- ローターは T_TURN 秒で 90° 回る(余弦の加減速)。単位は mm と s(g = 9810 mm/s²)。

出力: doc/valve_rotation/fig/bead_sim_<角度>.webp(左右に並べたアニメーション)、標準出力に各段の終わりの玉の居場所

    PYTHONDONTWRITEBYTECODE=1 timeout 1500 uv run python doc/valve_rotation/bead_sim.py [抜差の頭の角度、既定 45]

文書には 45° と 30° の 2 つを載せる。
"""

from __future__ import annotations

import math
import sys
import time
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

# 形(rotor.py・valve_assy.py の値)
PASS_Y, PASS_R, PASS_OUT = 6.5, 6.0, 20.0
R = VC.R_TOP_IN - 17.0 * math.tan(math.radians(VC.TAPER_DEG))  # F 管の階のローターの半径 11.425
CORNER = 10.0 * math.sqrt(2)  # 枝管の角(軸から)
LEG2 = 28.0  # 枝管の 2 本目の長さ。主管(45°・135°)はこの先へ出た玉を数える。抜差の脚(225°・315°)は先を閉じる(抜差の管は上り坂に続くので、玉は出ていかない)
N_BEADS = 100  # はじめの玉の数
EXITS = (45, 135)
PORT_LEG2 = {45: (1.0, 0.0), 135: (-1.0, 0.0), 225: (0.0, -1.0), 315: (0.0, -1.0)}
ROLE = {45: "主管", 135: "主管", 225: "抜差", 315: "抜差"}

# 構えと動き
HEAD_DEG = float(sys.argv[1]) if len(sys.argv) > 1 else 45.0  # 抜差の頭(−Y)が、+Z から見て +X から何度の向きに見えるか(右上。文書は 45° と 30°)
G_DEG = 180.0 - HEAD_DEG  # 重力の向き(モデルの XY、+X から反時計回り)
G = 9810.0 * np.array([math.cos(math.radians(G_DEG)), math.sin(math.radians(G_DEG))])
T_SETTLE, T_TURN, T_HOLD = 0.35, 0.06, 0.25
# (名前, 始め, 終わり, ローターの角度の始め・終わり(押す向きの 90° を 1 とする))
PHASES = []
_t = 0.0
for _nm, _dt, _a0, _a1 in (("静止: 抜差から水が降りる", T_SETTLE, 0, 0), ("押す(スローモーション)", T_TURN, 0, 1), ("押したまま", T_HOLD, 1, 1),
                           ("戻す(スローモーション)", T_TURN, 1, 0), ("静止", T_HOLD, 0, 0), ("もう一度押す(スローモーション)", T_TURN, 0, 1),
                           ("押したまま", T_HOLD + 0.05, 1, 1)):
    PHASES.append((_nm, _t, _t + _dt, _a0, _a1))
    _t += _dt
T_END = _t
DT = 5e-5
RB = 0.75  # 玉の半径(100 個で、前の 0.9 mm・70 個とほぼ同じ水の量)
DAMP = 0.9993  # 1 ステップごとの速度の残り(水の粘りの代わり)
ITERS = 3


def seg_dist(p, a, b):
    ab = b - a
    t = np.clip(((p - a) @ ab) / (ab @ ab), 0.0, 1.0)
    return np.linalg.norm(p - (a + t[:, None] * ab), axis=1)


def poly_dist(p, pts):
    return np.min([seg_dist(p, pts[i], pts[i + 1]) for i in range(len(pts) - 1)], axis=0)


C = PASS_OUT / math.sqrt(2)
PASS_A = np.array([(-C, C), (-PASS_Y, PASS_Y), (PASS_Y, PASS_Y), (C, C)])
PASS_B = PASS_A * np.array([1.0, -1.0])


def port_poly(a):
    u = np.array([math.cos(math.radians(a)), math.sin(math.radians(a))])
    return np.array([u * (R - 3.0), u * CORNER, u * CORNER + LEG2 * np.array(PORT_LEG2[a])])


PORTS = {a: port_poly(a) for a in PORT_LEG2}


def rot(p, deg):
    t = math.radians(deg)
    m = np.array([[math.cos(t), -math.sin(t)], [math.sin(t), math.cos(t)]])
    return p @ m.T


def sdf_exact(p, rot_deg):
    """流体の領域の符号付き距離(負が中)。ローターの中は通路、外は枝管。"""
    q = rot(p, -rot_deg)
    r = np.linalg.norm(p, axis=1)
    d_pass = np.minimum(poly_dist(q, PASS_A), poly_dist(q, PASS_B)) - PASS_R
    d_port = np.min([poly_dist(p, pl) for pl in PORTS.values()], axis=0) - PASS_R
    return _join(d_pass, d_port, r)


def _join(d_pass, d_port, r):
    """ローターの中は通路、外は枝管。境目(ローターの外面)は、口と通路が重なる所だけ通れる。
    中の点: 壁は通路の壁と、外側の口のない所(距離 ≈ max(R − r, −d_port) の集合)。外の点も同じように。"""
    d_in = np.maximum(d_pass, np.minimum(r - R, d_port))
    d_out = np.maximum(d_port, np.minimum(R - r, d_pass))
    return np.where(r < R, d_in, d_out)


# 速くするため、通路(ローターの座標)と枝管の距離を格子に置いて、線形補間で引く
GL, GH = 46.0, 0.08
_gx = np.arange(-GL, GL + GH / 2, GH)
_GP = np.stack(np.meshgrid(_gx, _gx, indexing="ij"), -1).reshape(-1, 2)
D_PASS = (np.minimum(poly_dist(_GP, PASS_A), poly_dist(_GP, PASS_B)) - PASS_R).reshape(len(_gx), len(_gx))
D_PORT = (np.min([poly_dist(_GP, pl) for pl in PORTS.values()], axis=0) - PASS_R).reshape(len(_gx), len(_gx))


def _interp(grid, p):
    from scipy.ndimage import map_coordinates

    return map_coordinates(grid, ((p[:, 0] + GL) / GH, (p[:, 1] + GL) / GH), order=1, mode="nearest")


def sdf(p, rot_deg):
    q = rot(p, -rot_deg)
    r = np.linalg.norm(p, axis=1)
    return _join(_interp(D_PASS, q), _interp(D_PORT, p), r)


def project_walls(x, rot_deg):
    d = sdf(x, rot_deg)
    bad = d > -RB
    if not bad.any():
        return x
    xb = x[bad]
    h = 0.02
    gx = (sdf(xb + [h, 0], rot_deg) - sdf(xb - [h, 0], rot_deg)) / (2 * h)
    gy = (sdf(xb + [0, h], rot_deg) - sdf(xb - [0, h], rot_deg)) / (2 * h)
    gr = np.c_[gx, gy]
    gr /= np.maximum(np.linalg.norm(gr, axis=1), 1e-9)[:, None]
    x = x.copy()
    x[bad] = xb - (d[bad] + RB)[:, None] * gr
    return x


def project_beads(x):
    n = len(x)
    if n < 2:
        return x
    dx = x[:, None, :] - x[None, :, :]
    dist = np.linalg.norm(dx, axis=2) + np.eye(n) * 1e9
    ov = np.clip(2 * RB - dist, 0.0, None)
    if not ov.any():
        return x
    push = (ov / dist)[:, :, None] * dx * 0.5
    return x + push.sum(axis=1)


def initial_beads():
    """315° の枝管(抜差の脚)の中に玉を詰める。"""
    pl = PORTS[315]
    lo, hi = pl.min(axis=0) - 6, pl.max(axis=0) + 6
    s = 2 * RB + 0.15
    xs, ys = np.meshgrid(np.arange(lo[0], hi[0], s), np.arange(lo[1], hi[1], s))
    p = np.c_[xs.ravel(), ys.ravel()]
    v = pl[2] - pl[1]
    t = (p - pl[1]) @ v / (v @ v)
    keep = (poly_dist(p, pl) < PASS_R - RB - 0.1) & (np.linalg.norm(p, axis=1) > R + 1.0) & (t < 0.95)
    p, t = p[keep], t[keep]
    assert len(p) >= N_BEADS, f"枝管に {len(p)} 個しか入らない"
    return p[np.argsort(t, kind="stable")[:N_BEADS]]  # ローターに近い側から N_BEADS 個


def phase_of(t):
    for ph in PHASES:
        if t <= ph[2] + 1e-9:
            return ph
    return PHASES[-1]


def turn_angle(t, sign):
    _, t0, t1, a0, a1 = phase_of(t)
    u = min(max((t - t0) / (t1 - t0), 0.0), 1.0)
    return sign * 90.0 * (a0 + (a1 - a0) * (1 - math.cos(math.pi * u)) / 2)


def simulate(sign, x0=None, t0=0.0, t1=T_END, frame_times=()):
    x = initial_beads() if x0 is None else x0.copy()
    xp = x.copy()
    out = {a: 0 for a in PORTS}
    frames, ft = [], list(frame_times)
    t, n = t0, 0
    tic = time.time()
    while t < t1 - 1e-12:
        ang = turn_angle(t + DT, sign)
        v = (x - xp) * DAMP
        xp = x
        x = x + v + G * DT * DT
        for _ in range(ITERS):
            x = project_beads(x)
            x = project_walls(x, ang)
        t += DT
        n += 1
        keep = np.ones(len(x), bool)
        for a in EXITS:
            pl = PORTS[a]
            v = pl[2] - pl[1]
            gone = ((x - pl[1]) @ v / (v @ v) > 0.98) & (seg_dist(x, pl[1], pl[2]) < PASS_R + 1)
            out[a] += int((gone & keep).sum())
            keep &= ~gone
        x, xp = x[keep], xp[keep]
        while ft and t >= ft[0] - 1e-9:
            frames.append((ft.pop(0), ang, x.copy()))
        if n % 4000 == 0:
            print(f"  sign {sign:+d} t {t:.3f}s beads {len(x)} out {out} ({time.time() - tic:.0f}s)", flush=True)
    return x, xp, out, frames


def where(x, rot_deg):
    """玉の居場所: ローターの中(通路 A・B)か、どの枝管か。"""
    q = rot(x, -rot_deg)
    r = np.linalg.norm(x, axis=1)
    res = {}
    for i in range(len(x)):
        if r[i] < R:
            k = "通路 A" if poly_dist(q[i : i + 1], PASS_A)[0] < poly_dist(q[i : i + 1], PASS_B)[0] else "通路 B"
        else:
            k = min(PORTS, key=lambda a: poly_dist(x[i : i + 1], PORTS[a])[0])
            k = f"{k}° の枝管"
        res[k] = res.get(k, 0) + 1
    return res


TURN = HEAD_DEG - 270.0  # 図を回して、重力を真下に描く(抜差の頭が右上を向く)


def render(frames_cw, frames_ccw, n0):
    from PIL import Image

    lim = 40
    gx, gy = np.meshgrid(np.linspace(-lim, lim, 280), np.linspace(-lim, lim, 280))
    grid = rot(np.c_[gx.ravel(), gy.ravel()], -TURN)  # 図の点 → モデルの点
    imgs = []
    for (t, a1, x1), (_, a2, x2) in zip(frames_cw, frames_ccw):
        fig, axs = plt.subplots(1, 2, figsize=(9.6, 5.6), dpi=70)
        for ax, ang, x, title in ((axs[0], a1, x1, "時計回り(−90°、第 2・3)"), (axs[1], a2, x2, "反時計回り(+90°、第 1)")):
            d = sdf(grid, ang).reshape(gx.shape)
            ax.contourf(gx, gy, d, levels=[-100, 0], colors=["#e4eef8"])
            ax.contour(gx, gy, d, levels=[0], colors=["0.3"], linewidths=1.0)
            ax.add_patch(plt.Circle((0, 0), R, fill=False, color="#b07020", lw=1.0, ls="--"))
            for p in PORTS:
                u = rot(np.array([[math.cos(math.radians(p)), math.sin(math.radians(p))]]), TURN)[0]
                ax.text(*(u * 33), f"{p}°\n{ROLE[p]}", ha="center", va="center", fontsize=8, color="0.3")
            for k, pl in ((0, PASS_A), (1, PASS_B)):
                q = rot(rot(pl, ang), TURN)
                ax.plot(q[:, 0], q[:, 1], color=["#1f77b4", "#ff7f0e"][k], lw=0.8, alpha=0.6)
                c = rot(rot(np.array([[0.0, 6.5 if k == 0 else -6.5]]), ang), TURN)[0]
                ax.text(*c, "AB"[k], fontsize=9, weight="bold", color=["#1f77b4", "#ff7f0e"][k], ha="center", va="center")
            xv = rot(x, TURN) if len(x) else x
            if len(xv):
                ax.scatter(xv[:, 0], xv[:, 1], s=26, color="#1060d0", edgecolors="none", zorder=4)
            ax.annotate("", xy=(-36, -36), xytext=(-36, -24), arrowprops=dict(arrowstyle="-|>", color="k"))
            ax.text(-34, -31, "重力", fontsize=8)
            ax.set_title(f"{title}\nローター {ang:+.0f}°", fontsize=10)
            ax.set_xlim(-lim, lim)
            ax.set_ylim(-lim, lim)
            ax.set_aspect("equal")
            ax.axis("off")
        ph = phase_of(t)[0]
        fig.suptitle(f"t = {t * 1000:4.0f} ms  {ph}\n抜差の頭を右上 {HEAD_DEG:.0f}° に向けた構え。玉 {n0} 個、+Z(回転子の側)から見る", fontsize=10)
        fig.tight_layout(rect=(0, 0, 1, 0.92))
        fig.canvas.draw()
        imgs.append(Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[:, :, :3].copy()))
        plt.close(fig)
    return imgs


def main():
    FIG.mkdir(exist_ok=True)
    print(f"R {R:.3f}, gravity {G_DEG:.1f} deg (head of slides at {HEAD_DEG:g} deg), turn {T_TURN * 1000:.0f} ms", flush=True)
    ft, durs = [], []
    for nm, t0, t1, a0, a1 in PHASES:
        n, d = (16, 110) if a0 != a1 else (10, 130)
        pts = list(np.linspace(t0, t1, n + 1)[1:]) if ft else list(np.linspace(t0, t1, n))
        ft += pts
        durs += [d] * len(pts)
        durs[-1] = 900  # 各段の終わりで止める
    durs[-1] = 3000
    x0 = initial_beads()
    n0 = len(x0)
    print(f"beads {n0}", flush=True)
    t_set = PHASES[0][2]
    xs, _, out0, fr0 = simulate(+1, x0, 0.0, t_set, [t for t in ft if t <= t_set + 1e-9])
    print(f"settled: {where(xs, 0.0)}, out {out0}", flush=True)
    res = {}
    for sign in (-1, +1):
        x, _, out, fr = simulate(sign, xs, t_set, T_END, [t for t in ft if t > t_set + 1e-9])
        res[sign] = fr0 + fr
        for nm, t0, t1, a0, a1 in PHASES[1:]:
            if a0 == a1:
                f = min(res[sign], key=lambda q: abs(q[0] - t1))
                print(f"sign {sign:+d} end of '{nm}' ({t1 * 1000:.0f} ms): {where(f[2], f[1])}", flush=True)
        print(f"sign {sign:+d}: flowed out {out}", flush=True)
    imgs = render(res[-1], res[+1], n0)
    out = FIG / f"bead_sim_{HEAD_DEG:.0f}.webp"
    imgs[0].save(out, save_all=True, append_images=imgs[1:], duration=durs[: len(imgs)], loop=0, quality=55, method=6)
    print(f"saved {out.relative_to(ROOT)} ({out.stat().st_size / 1e6:.2f} MB, {len(imgs)} frames)")


if __name__ == "__main__":
    main()
