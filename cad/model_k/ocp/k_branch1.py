"""model_k の 1番管(2026-12-23 ユーザー指示)。ベルの細い端から、第 4 の 1 階 −Y の口((−1, −1) を向く 45° 枝管)まで。

芯線(ワールド):
1. ベルの平面の中: model_horner の body_layout.g2_connector(ベルの端と G2 でつながり、ほぼ 1 つの円弧で、ベルの内側に外面どうし 3.4 で
   沿う円へ移る曲線)と、その先のベルに沿う渦巻き(circle_rho)を、−X 側を上がって y = START_Y になる所まで使う(2026-12-23 ユーザー指示)。
2. そこから 7 次ベジェ(3 次元)で第 4 の口の手前へ下げる。始めは G2、終わりは曲率 0。K2(曲率の 2 乗の積分)が最小の形で、条件は
   Z から見て円弧状に見えること(ベルに沿う円の外へ出ない、逆向きの曲がりは作らない。2026-12-23 ユーザー指示)、
   ベルとの外面どうしの距離 GAP_BELL 以上、B♭ の戻りの直管・U 字管(下をくぐる)との距離 GAP_U2 以上、最小曲げ半径 RMIN 以上。第 3 の抜差との距離は条件にせず、info に出す。
3. 直線 END_STRAIGHT で口へ。
内径: bell03 の分布のままで、口で打ち切る(2026-12-23 ユーザー指示)。第 4 の枝管(内径 12)との径の段差は、段付きの桂(ferrule)で受ける。
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for p in (ROOT / "src", ROOT / "cad/valves/ocp", ROOT / "cad/bell03/tools", ROOT / "cad/bell03/ocp", ROOT / "cad/model_horner/ocp", ROOT / "cad/tubes/ocp"):
    if str(p) not in sys.path:
        sys.path.append(str(p))

from shape_cache import memo, part  # noqa: E402

START_Y = -80.0  # ここまでベルの平面の中で、ベルに沿う円に乗せる。口が 1 階 −X だったときは −40(ユーザー指示)。口を (−1, −1) 向きにした後は、−40 だと
# 45° を超えて曲がって戻る S 字になり、曲げ半径も 14 しか取れない。−70 で 17、−90 で 28 だが第 3 の B♭ 抜差に 3 まで近づく。その間を取った(仮)
GAP_BELL, RMIN = 3.4, 20.0
GAP_U2 = 0.2  # くぐる相手(B♭ の戻りの直管 bb_s1 と U 字管 bb_u2)との外面どうしの距離(2026-12-24 ユーザー指示)
END_STRAIGHT = 5.0


def _cum(f, s):
    import numpy as np

    return np.r_[0, np.cumsum((f[1:] + f[:-1]) / 2 * np.diff(s))]


def port():
    """第 4 の 1 階 −Y の枝管の出口: (端面の中心, 外向きの軸)。"""
    import model_k as K

    return K.v4_y_exit("F1")


@memo("k_branch1_line")
def centerline():
    return solve(START_Y, RMIN)


def solve(start_y, rmin):
    """dict: planar(ワールドの点列、ベルの端 → 曲線の始まり)、t0・t1(その両端の向き)、ctrl(ベジェの制御点)、l0(曲線の始まりの L)、info。"""
    import bell03_surface as BS
    import bell_place as BP
    import body_layout as HB
    import k_tubes as KT
    import make_centerline as MC
    import model_k as K
    import numpy as np
    from knuckle import OD
    from make_mensur import diameter
    from scipy.optimize import minimize
    from scipy.spatial import cKDTree

    m = np.array(K.bell_matrix())

    def world(p):
        return p @ m[:3, :3].T + m[:3, 3]

    g, g2 = MC.geometry(), HB.g2_connector()
    i0 = int(np.searchsorted(g["L_fine"], MC.TOTAL))
    t0, lg = g["tan_fine"][i0], g2["L"]
    th = math.atan2(t0[1], t0[0]) + _cum(g2["kappa"], lg - lg[0])
    flat = np.c_[g["fine"][i0][0] + _cum(np.cos(th), lg), g["fine"][i0][1] + _cum(np.sin(th), lg), np.zeros(len(lg))]
    c0 = np.array(g["c"])[:2]
    l2 = np.arange(lg[-1], lg[-1] + 120, 0.1)
    rho = np.array([float(HB.circle_rho(v)) for v in l2])
    drho = np.gradient(rho, l2)
    d0 = flat[-1, :2] - c0
    phi = math.atan2(d0[1], d0[0]) + _cum(-np.sqrt(1 - drho**2) / rho, l2)
    flat = np.r_[flat, np.c_[c0[0] + rho * np.cos(phi), c0[1] + rho * np.sin(phi), np.zeros(len(l2))][1:]]
    lg = np.r_[lg, l2[1:]]
    pw = world(flat)
    low = int(np.argmin(pw[:, 1]))
    l0 = float(np.interp(start_y, pw[low:, 1], lg[low:]))
    sel = np.abs(lg - l0) < 8
    q = np.polynomial.polynomial.polyfit(lg[sel] - l0, pw[sel], 4)
    p0, tan = q[0], q[1] / np.linalg.norm(q[1])
    kv = 2 * q[2] - tan * (2 * q[2] @ tan)

    cl = BS.centerline()
    tt = np.linspace(0, 1, 800)
    bc = world(np.array([list(cl.position_at(v)) for v in tt]))
    ld, dd = BS.read_ld(BS.LD_CSV)
    br = np.interp(tt * cl.length, ld, dd) / 2 + BP.WALL
    near = (bc[:, 0] < -60) & (bc[:, 1] > -260)
    bc, br = bc[near][::2], br[near][::2]
    trees = {n: cKDTree(np.array([list(v) for s in f().values() for v in s.tessellate(0.2, 0.15)[0]])) for n, f in (("bb3", K.bb3_slide), ("f3", K.f3_slide))}

    u2 = cKDTree(KT.bb_u2_axis())
    end, out = (np.array(v) for v in port())
    w = -out  # 口へ入る向き
    p7 = end - END_STRAIGHT * w
    t = np.linspace(0, 1, 61)

    def basis(n):
        return np.column_stack([math.comb(n, i) * t**i * (1 - t) ** (n - i) for i in range(n + 1)])

    b7, b6, b5 = basis(7), basis(6), basis(5)

    def ctrl(x):
        h0, a0, h1, a1 = np.abs(x[:4])
        p1 = p0 + h0 * tan
        return np.array([p0, p1, p1 + a0 * tan + kv * h0**2 * 7 / 6, x[4:7], x[7:10], p7 - (h1 + a1) * w, p7 - h1 * w, p7])

    r0 = math.hypot(p0[0] - K.BELL_CENTER[0], p0[1] - K.BELL_CENTER[1])

    def evaluate(c):
        p, d, a = b7 @ c, b6 @ (7 * np.diff(c, axis=0)), b5 @ (42 * np.diff(c, n=2, axis=0))
        speed = np.linalg.norm(d, axis=1)
        k, s = np.linalg.norm(np.cross(d, a), axis=1) / speed**3, _cum(speed, t)
        r = diameter(l0 + s) / 2 + BP.WALL  # 外面の半径
        gb = (np.sqrt(((p[:, None] - bc[None]) ** 2).sum(2)) - br).min(1) - r
        kz = (d[:, 0] * a[:, 1] - d[:, 1] * a[:, 0]) / np.hypot(d[:, 0], d[:, 1]) ** 3  # Z から見た曲率(時計回りが負)
        off = np.hypot(p[:, 0] - K.BELL_CENTER[0], p[:, 1] - K.BELL_CENTER[1]) - r0  # 円からのずれ
        return p, k, s, gb, r, kz, off

    def cost(x):
        p, k, s, gb, rad, kz, off = evaluate(ctrl(x))
        e = np.sum((k[1:] ** 2 + k[:-1] ** 2) / 2 * np.diff(s))
        pen = np.sum(np.minimum(gb - GAP_BELL, 0) ** 2) + np.sum(np.maximum(off, 0) ** 2)
        pen += 1e4 * np.sum(np.maximum(kz, 0) ** 2) + 100 * np.sum(np.minimum(u2.query(p)[0] - rad - OD / 2 - GAP_U2 - 0.02, 0) ** 2)  # 0.02 は点の間隔の分
        return 100 * e + 4 * pen + 1e3 * max(0.0, k.max() * rmin - 1) ** 2 + sum(max(0.0, 3 - abs(v)) ** 2 for v in x[:4])

    best = None
    for h, up in ((12.0, 0.0), (18.0, 15.0)):
        a, b = p0 + tan * h * 2.5, p7 - w * h * 1.6
        x = np.r_[h, h * 0.8, h * 0.6, h * 0.6, a + (b - a) * 0.25 + [0, up, 0], a + (b - a) * 0.7 + [-8, up, 0]]
        for n in (2500, 2000):
            sol = minimize(cost, x, method="Nelder-Mead", options={"maxfev": n, "xatol": 1e-3, "fatol": 1e-6, "adaptive": True})
            x = sol.x
        if best is None or sol.fun < best.fun:
            best = sol
    c = ctrl(best.x)
    p, k, s, gb, rad, kz, off = evaluate(c)
    info = {"cost": float(best.fun), "rmin": float(1 / k.max()), "curve": float(s[-1]), "gap_bell": float(gb.min()), "kz_max": float(kz.max()), "off": [float(off[p[:, 1] < start_y + 5].min()), float(off.max())],
            "slope": float(np.degrees(np.arcsin(np.abs(np.gradient(p[:, 2], s)))).max()), "xmin": float(p[:, 0].min()), "ymax": float(p[:, 1].max())}
    gu = u2.query(p)[0] - rad - OD / 2
    info["u2"] = [float(gu.min()), p[int(gu.argmin())].round(1).tolist()]
    before = np.flatnonzero(lg < l0)[::10]
    pl, rl = pw[before], diameter(lg[before]) / 2 + BP.WALL
    for n, tree in trees.items():  # 第 3 の抜差(202611 の形)との外面どうしの距離(点での概算)と、その所の芯線の点
        dc, dp = tree.query(p)[0] - rad, tree.query(pl)[0] - rl
        i, j = int(dc.argmin()), int(dp.argmin())
        info[n] = {"curve": [float(dc[i]), p[i].round(1).tolist()], "planar": [float(dp[j]), pl[j].round(1).tolist()]}
    return {"planar": np.r_[pw[lg < l0 - 4][::160], [p0]].tolist(), "t0": (m[:3, :3] @ np.array([t0[0], t0[1], 0.0])).tolist(), "t1": tan.tolist(),
            "ctrl": c.tolist(), "l0": l0, "info": info}


def wire():
    """芯線(ワールド)。ベルの細い端 → 第 4 の口。"""
    from build123d import Edge, Line, Spline, Vector, Wire

    c = centerline()
    pts = [Vector(*p) for p in c["ctrl"]]
    pl = [Vector(*p) for p in c["planar"]]
    return Wire([Spline(*pl, tangents=(Vector(*c["t0"]), Vector(*c["t1"]))), Edge.make_bezier(*pts).to_splines(), Line(pts[-1], Vector(*port()[0]))])


def inner_diameter(length):
    """(1番管の始めからの距離の列, 内径の列)。bell03 の分布のまま、length で打ち切る。"""
    import numpy as np
    from make_centerline import TOTAL
    from make_mensur import diameter

    s = np.linspace(0, length, 401)
    return s, diameter(TOTAL + s)


@part("k_branch1_wall")
def branch1():
    """1番管の壁(ワールド、板厚 0.4)。"""
    import bell_place as BP
    from claude_cad.vss import variable_pipe_wall

    path = wire()
    s, d = inner_diameter(path.length)
    return variable_pipe_wall(path, s, d, BP.WALL, method="sweep", binormal="discrete")[0]


@part("k_branch1_ferrule")
def end_ferrule():
    """1番管と第 4 の枝管(外径 12.8)の継ぎ目の段付きの桂(2026-12-23 ユーザー指示)。L8、中央 = 突き合わせ面。第 4 側は cad/tubes の L8 と同じ
    外径 13.6・内径 12.8、1番管側は内径 = 1番管の外径、肉厚は同じ 0.4。段の所は肩(長さ 0.4)でつなぐ。飾り線は両側。"""
    import bell_place as BP
    import ferrule as FE
    from build123d import Align, Axis, Cylinder, Plane, Polyline, Pos, make_face, revolve

    s, d = inner_diameter(wire().length)
    ri = float(d[s > s[-1] - 4.5][0]) / 2 + BP.WALL  # 桂がかぶる範囲の 1番管の外面の半径(太い側)
    wall, low = (FE.OD - FE.ID) / 2, (Align.CENTER, Align.CENTER, Align.MIN)
    ro = ri + wall
    body = Cylinder(ro, 4 + wall, align=low) + Pos(0, 0, 4) * Cylinder(FE.R, 4, align=low)
    body = body + Pos(0, 0, 4) * FE._bead(2.0)
    w = FE.BEAD_W / 2
    body = body + revolve(make_face(Plane.XZ * Polyline((ro, 2 - w), (ro + FE.BEAD_H, 2), (ro, 2 + w), (ro, 2 - w))), Axis.Z)
    body = body - Cylinder(ri, 4, align=low) - Cylinder(FE.ID / 2, 8, align=low)
    end, out = port()
    return Plane(origin=end, z_dir=[-v for v in out]) * Pos(0, 0, -4) * body
