"""model_k の 1番管(2026-12-23 ユーザー指示)。ベルの細い端から、第 4 の 1 階 −Y の口((−1, −1) の斜め上を向く枝管)まで。

芯線(ワールド):
1. ベルの平面の中: model_horner の body_layout.g2_connector(ベルの端と G2 でつながり、ほぼ 1 つの円弧で、ベルの内側に外面どうし 3.4 で
   沿う円へ移る曲線)と、その先のベルに沿う渦巻き(circle_rho)を、−X 側を上がって y = START_Y になる所まで使う(2026-12-23 ユーザー指示)。
2. そこから 9 次ベジェ(3 次元)で第 4 の口の手前へ下げる。始めは G2、終わりは曲率 0。口の側は、枝管の向きの直線から +Y 側へ BULGE だけふくらむ
   ゆるい S 字にして、その先の曲がりを大きな半径で回す(2026-12-24 ユーザー指示。前は口の手前 45 が直線で、その先がくの字に折れて見えた)。
   ふくらみの向きは、上の B♭ の U 字管(bb_u2)と下の F 第 3 の頭管(f3bow_slide)の両方からできるだけ離れる向き(同日ユーザー指示)。どちらも
   GAP_PASS 以上を条件にして解く(1.5 まで広げると管が波打つ)。ほかに、ベルとの外面どうしの距離 GAP_BELL 以上、B♭ 第 3 の頭管と GAP_BB3 以上、
   曲げ半径 RMIN 以上。その中で、曲率とその変化がいちばん小さい形。第 3 の頭管を変えたら 1番管も解き直される。
3. 直線 END_STRAIGHT(桂がかぶる長さ + 1)で口へ。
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

from k_solved import solved  # noqa: E402
from shape_cache import part  # noqa: E402

START_Y = -112.0  # ここまでベルの平面の中で、ベルに沿う円に乗せる(仮)。−105 だと曲げ半径 50 まで
GAP_BELL, GAP_PASS, GAP_BB3, RMIN = 3.4, 1.0, 1.5, 55.0
BULGE = 2.0  # 口の側の S 字の、枝管の向きの直線からのふくらみ(Z から見て)
END_STRAIGHT = 5.0
DEG = 9  # ベジェの次数


def _cum(f, s):
    import numpy as np

    return np.r_[0, np.cumsum((f[1:] + f[:-1]) / 2 * np.diff(s))]


def port():
    """第 4 の 1 階 −Y の枝管の出口: (端面の中心, 外向きの軸)。"""
    import model_k as K

    return K.v4_y_exit("F1")


def inputs():
    import model_k as K

    return {"ベルの置き方": K.bell_matrix(), "第 4 の口": port(), "START_Y": START_Y, "GAP": (GAP_BELL, GAP_PASS, GAP_BB3), "RMIN": RMIN, "BULGE": BULGE, "END_STRAIGHT": END_STRAIGHT, "DEG": DEG}


def planar():
    """ベル平面の中の部分だけの芯線の点(F 管 1・2 はここだけを土台にする。第 4 へ曲がる部分には依存しない)。"""
    return centerline()["planar"]


@solved("branch1_line", inputs)
def centerline():
    return solve(START_Y)


def solve(start_y):
    """dict: planar(ワールドの点列、ベルの端 → 曲線の始まり)、t0・t1(その両端の向き)、ctrl(ベジェの制御点)、l0(曲線の始まりの L)、info。"""
    import bell03_surface as BS
    import bell_place as BP
    import body_layout as HB
    import b3bow_slide
    import f3bow_slide
    import k_tubes as KT
    import make_centerline as MC
    import model_k as K
    import numpy as np
    from knuckle import OD
    from make_mensur import diameter
    from scipy.optimize import least_squares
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

    def bow(mod):
        xy = mod.curve()["xy"][::8]
        return np.c_[-25 - xy[:, 0], mod.Y_JOINT + xy[:, 1], np.full(len(xy), mod.Z_BOW)]

    trees = [cKDTree(KT.bb_u2_axis()), cKDTree(bow(f3bow_slide)), cKDTree(bow(b3bow_slide))]
    end, out = (np.array(v) for v in port())
    w = -out  # 口へ入る向き
    p7 = end - END_STRAIGHT * w
    wx = w[:2] / np.hypot(*w[:2])
    t = np.linspace(0, 1, 141)

    def basis(n):
        return np.column_stack([math.comb(n, i) * t**i * (1 - t) ** (n - i) for i in range(n + 1)])

    b0, b1, b2 = basis(DEG), basis(DEG - 1), basis(DEG - 2)

    def ctrl(x):
        h0, a0, h1, a1 = np.abs(x[:4])
        p1 = p0 + h0 * tan
        return np.vstack([p0, p1, p1 + a0 * tan + kv * h0**2 * DEG / (DEG - 1), x[4:].reshape(-1, 3), p7 - (h1 + a1) * w, p7 - h1 * w, p7])

    def evaluate(c):
        p, d, a = b0 @ c, b1 @ (DEG * np.diff(c, axis=0)), b2 @ (DEG * (DEG - 1) * np.diff(c, n=2, axis=0))
        speed = np.linalg.norm(d, axis=1)
        k, s = np.cross(d, a) / speed[:, None] ** 3, _cum(speed, t)
        r = diameter(l0 + s) / 2 + BP.WALL  # 外面の半径
        gb = (np.sqrt(((p[:, None] - bc[None]) ** 2).sum(2)) - br).min(1) - r
        kz = (d[:, 0] * a[:, 1] - d[:, 1] * a[:, 0]) / np.hypot(d[:, 0], d[:, 1]) ** 3  # Z から見た曲率(時計回りが負)
        q = p - p7
        return p, k, s, gb, [tr.query(p)[0] - r - OD / 2 for tr in trees], kz, (q[:, 0] * wx[1] - q[:, 1] * wx[0])[70:].min()

    def resid(x):
        p, k, s, gb, (gu, gf, gq), kz, side = evaluate(ctrl(x))

        def over(v):
            return np.maximum(v, 0)

        return np.r_[over(side + BULGE) * 8, over(GAP_BB3 - gq) * 12, over(GAP_BELL - gb) * 8, over(GAP_PASS - gu) * 12, over(GAP_PASS - gf) * 12,
                     (k * np.sqrt(np.gradient(s))[:, None]).ravel() * 3, (np.diff(k, axis=0) / np.sqrt(np.diff(s))[:, None]).ravel() * 300,
                     over(np.linalg.norm(k, axis=1) - 1 / RMIN) * 1500, over(3 - np.abs(x[:4]))]

    a, b = p0 + tan * 25, p7 - w * 18
    f = np.linspace(0.15, 0.85, DEG - 5)[:, None]
    sol = least_squares(resid, np.r_[9.0, 8.0, 7.0, 7.0, (a + (b - a) * f + np.array([-8, 6, 0]) * np.sin(np.pi * f)).ravel()], max_nfev=150)
    c = ctrl(sol.x)
    p, k, s, gb, g, kz, side = evaluate(c)
    info = {"cost": float(sol.cost), "rmin": float(1 / np.linalg.norm(k, axis=1).max()), "rmin_z": float(1 / np.abs(kz).max()), "curve": float(s[-1]), "gap_bell": float(gb.min()),
            "slope": float(np.degrees(np.arcsin(np.abs(np.gradient(p[:, 2], s)))).max()), "xmin": float(p[:, 0].min()), "bulge": float(-side)}
    for n, v in zip(("u2", "f3", "bb3"), g):
        info[n] = [float(v.min()), p[int(v.argmin())].round(1).tolist()]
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
