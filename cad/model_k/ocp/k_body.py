"""model_k の管体組立の管: 主管補助管と F 管 2(2026-12-24 ユーザー指示)。芯線は k_route.solve で、周りの部品との隙間を条件に解く。

- main_aux: 第 4 の 2 階 −Y の枝管(+Z 側へ 45°)→ 主管抜差の中管 1。B♭ の戻りの直管 bb_s1 の上を越える。
- F 管 2: 第 4 の 2 階 −X → −X へ出て、+X を向いた F 管抜差の中管 2(−Y 側)へ(2026-12-24 ユーザー指示)。中間部は、1番管に平行な平面(f2_plane)の上で、
  ベルの内円をオフセットした円に乗せる。
- F 管 1: 第 1 の 1 階 +X → ベルの下を時計回りに(−Y 側を)→ F 管抜差の中管 1(+Y 側)。大部分は、中管の平面をベルの平面で鏡映した
  平面(f1_plane)の上で、ベルの内円を外側へずらした円(f1_guide)に乗せる(2026-12-24 ユーザー指示)。y −120 から内側へ巻き込みながら上がり、+X を向いて中管へ。
第 1〜3 の軸のまわりは、回転子と連絡棒のために半径 RESERVE_R・高さ RESERVE_Z まで空けておく(レバーはまだ作っていない)。
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT / "cad/valves/ocp") not in sys.path:
    sys.path.append(str(ROOT / "cad/valves/ocp"))

import k_route as R  # noqa: E402
import k_slides as KS  # noqa: E402
from shape_cache import memo, part  # noqa: E402

RI = 137.5  # ベルの曲げの内側の円の半径
RESERVE_R, RESERVE_Z = 17.0, 92.0
R_OUT = 7.8  # 外管の端のつばの半径(管の部分は 6.8)
V1_F_EXIT = (52.5, 10.0, 17.0)  # 第 1 の 1 階右の枝管の出口(+X 向き)
GAP_BELL = 3.4


def bell_points(step=4.0):
    """ベルと 1番管の(芯線の点, 外面の半径)。"""
    import bell03_surface as BS
    import bell_place as BP
    import k_branch1 as B1
    import model_k as K
    import numpy as np

    m = np.array(K.bell_matrix())
    cl = BS.centerline()
    t = np.linspace(0, 1, int(cl.length / step))
    p = np.array([list(cl.position_at(v)) for v in t]) @ m[:3, :3].T + m[:3, 3]
    ld, dd = BS.read_ld(BS.LD_CSV)
    w = B1.wire()
    u = np.linspace(0, 1, int(w.length / step))
    s, d = B1.inner_diameter(w.length)
    return (np.r_[p, [list(w.position_at(v)) for v in u]], np.r_[np.interp(t * cl.length, ld, dd), np.interp(u * w.length, s, d)] / 2 + BP.WALL)


def bb_points():
    """B♭ の戻り(bb_u1・bb_s1・bb_u2)の芯線の点。"""
    import k_tubes as T
    import numpy as np

    a, b = np.array(T.BB_U1_START), np.array(T.bb_u1_end())
    r = np.linalg.norm((b - a)[1:]) / 2
    top, c = max(a[0], b[0]) + T.U_STRAIGHT, (a + b) / 2
    q = np.linspace(0, np.pi, 40)[:, None]
    arc = np.r_[1.0, 0, 0] * (top + r * np.sin(q)) + (c + (a - c) * np.cos(q)) * np.r_[0.0, 1, 1]
    s = np.arange(T.bb_u2_ends()[0][0], top, 3.0)
    return np.r_[arc, np.c_[s, np.full(len(s), b[1]), np.full(len(s), b[2])], T.bb_u2_axis(3.0)]


def valve_points(xs):
    """軸 x が xs の植込の、よける円柱の芯の点。第 4 は (−70, 10)。"""
    import numpy as np

    z = np.arange(0.0, RESERVE_Z - RESERVE_R + 1, 4.0)
    return np.concatenate([np.c_[np.full(len(z), x), np.full(len(z), 10.0 if x == -70.0 else 0.0), z] for x in xs])


AUX_BEND_END_X = -10.0  # 主管補助管の曲げの終わり。ここから中管 1 までは一直線(2.0 だと Z が 0.3 行き過ぎて戻る)


def solve_aux(**kw):
    """枝管から 1 つのゆるい曲げで +X へ向け、あとは中管 1 の芯の延長の上を一直線に。"""
    import model_k as K

    e, d = K.v4_y_exit("F2")
    q, dq = KS.tube_end("main_slide", 1)
    obs = [(bb_points(), 6.4, 1.0), (valve_points([-35.0, 0.0, 35.0]), RESERVE_R, 0.5)]
    return R.solve(e, d, q, dq, [(-52, q[1], 70)], obs, **{"rmin": 25.0, "straight": (5.0, q[0] - AUX_BEND_END_X), "n": 10, **kw})


@memo("k_main_aux_route")
def main_aux_route():
    return solve_aux()


@part("k_main_aux")
def main_aux():
    return R.tube(main_aux_route())


def slide_points(skip):
    """主管抜差・F 管抜差の芯線の点。F 管の中管 skip(1・2)は、つながる相手なので除く。"""
    import numpy as np

    f = KS.axes("f_slide")
    y = KS.legs("f_slide")[skip - 1]
    return np.r_[KS.axes("main_slide"), f[np.abs(f[:, 1] - y) > 1.0]]


F2_GAP = 6.4 + 1.4  # F 管 2 の芯と、1番管・朝顔の外面の距離(2026-12-24 ユーザー指示)
F2_MID_Y = (-80.0, -110.0)  # 中間部: f2_plane の上で、Z から見てベルの内円を内側へオフセットした円に乗せる y の範囲(2026-12-24 ユーザー指示)
F2_OFFSET = 8.0  # ベルの内円(半径 RI)から内側へのオフセット
F2_RAMP = (6.0, 16.0)  # 最初の曲げの、曲率の立ち上がり・下がりの長さ
F2_SLIDE_STRAIGHT = 30.0  # 抜差の中管 2 の側の直線(暫定。2026-12-24 ユーザー指示)
F2_STRAIGHT = 5.0  # 第 4 の口の側の直線
F2_GAP_MIN = 1.4  # 朝顔・1番管との隙間(F2_GAP − 6.4)


@memo("k_f2_plane")
def f2_plane():
    """F 管 2 の中央部の芯線を載せる平面 n·p = c: 1番管(ベルの平面の中にある部分)の +Z 側で、外面からほぼ F2_GAP。1番管は先細りなので最小二乗で当てはめる。
    dict: n・c・dist(1番管の外面からの距離の最小・最大)。"""
    import bell_place as BP
    import k_branch1 as B1
    import model_k as K
    import numpy as np
    from scipy.optimize import least_squares

    p = np.array(B1.centerline()["planar"])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    w = B1.wire()
    u = np.linspace(0, s[-1], 80)  # 平面の中の部分だけ
    q = np.array([list(w.position_at(v / w.length)) for v in u])
    r = np.interp(u, *B1.inner_diameter(w.length)) / 2 + BP.WALL
    n0 = np.array(K.bell_matrix())[:3, 2]
    n0 = n0 * np.sign(n0[2])

    def plane(x):
        n = np.array([x[0], x[1], 1.0])
        return n / np.linalg.norm(n), x[2]

    def dist(x):
        n, c = plane(x)
        return c - q @ n - r

    x = least_squares(lambda x: dist(x) - F2_GAP, [n0[0] / n0[2], n0[1] / n0[2], float((q @ n0).mean()) + 15], x_scale=[0.01, 0.01, 1.0]).x
    n, c = plane(x)
    return {"n": n.tolist(), "c": float(c), "dist": [float(dist(x).min()), float(dist(x).max())], "tilt": float(np.degrees(np.arccos(n @ n0)))}


def solve_f2(offset=F2_OFFSET, ramp=F2_RAMP):
    """第 4 の 2 階 −X の口(直線 5)→ 中間部の終わり(F2_MID_Y)。bb_u2 とベルの間を上がる。
    Z から見た形は曲率から直接作る(自由な曲線を解くと、途中で曲がりが抜けてうねって見えた。2026-12-24):
    曲率 0 → 最初の曲げ → 一定。ベルの内円のオフセット円に接し、あとはずっとその円の上。
    高さは、中間部では f2_plane、そこまでは道のりの 5 次 B スプラインで、曲がりの変化を小さく、隙間を条件に解く。
    dict: pts(直線のあとの点)・rmin・length・gaps など。"""
    import model_k as K
    import numpy as np
    from scipy.interpolate import CubicSpline
    from scipy.optimize import fsolve, least_squares

    c = np.array(K.BELL_CENTER[:2])
    a = np.array([K.V4_X - K.V4_TUBE_END - F2_STRAIGHT, K.V4_Y])
    z0, r1 = K.FLOORS["F2"], RI - offset
    pl = f2_plane()
    pn = np.array(pl["n"])

    def smooth(u):
        u = np.clip(u, 0, 1)
        return u**3 * (10 - 15 * u + 6 * u * u)

    def bend(x):  # 曲げの終わりまでの (点, 向き)
        kp, lp = x
        s = np.linspace(0, ramp[0] + lp + ramp[1], 1201)
        k = kp * smooth(s / ramp[0]) + (1 / r1 - kp) * smooth((s - ramp[0] - lp) / ramp[1])
        h = np.diff(s)
        th = np.pi + np.r_[0, np.cumsum((k[1:] + k[:-1]) / 2 * h)]
        d = np.c_[np.cos(th), np.sin(th)]
        return a + np.r_[[[0, 0]], np.cumsum((d[1:] + d[:-1]) / 2 * h[:, None], axis=0)], d

    def touch(x):
        p, d = bend(x)
        return p[-1] + r1 * np.array([-d[-1][1], d[-1][0]]) - c

    x, _, ok, msg = fsolve(touch, [1 / 20, 8.0], full_output=True)
    assert ok == 1 and x[1] > 0, (msg, x)
    p, _ = bend(x)
    q = p[-1] - c
    f0 = np.arctan2(q[1], q[0]) % (2 * np.pi)
    fj, f1 = (np.pi + np.arcsin((c[1] - y) / r1) for y in F2_MID_Y)  # 中間部の始まり・終わりの角度

    def ring(f):
        return c + r1 * np.c_[np.cos(f), np.sin(f)]

    xy = np.r_[p, ring(np.linspace(f0, fj, 1201))[1:]]
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(xy, axis=0).T))]
    u = np.linspace(0, s[-1], 241)
    xy = np.c_[np.interp(u, s, xy[:, 0]), np.interp(u, s, xy[:, 1])]
    e = np.array([np.cos(fj), np.sin(fj)])
    zj, zj1, zj2 = (pl["c"] - pn[:2] @ (c + r1 * e)) / pn[2], -(pn[:2] @ [-e[1], e[0]]) / pn[2], (pn[:2] @ e) / r1 / pn[2]  # 平面の高さ・傾き・曲がり
    n = 10
    b0, b1, b2, b3 = (R.basis(n, len(u), i) / s[-1] ** i for i in range(4))
    fix = np.vstack([b0[0], b1[0], b2[0], b0[-1], b1[-1], b2[-1]])  # 両端の高さ・傾き・曲がり
    base = np.linalg.lstsq(fix, [z0, 0, 0, zj, zj1, zj2], rcond=None)[0]
    null = np.linalg.svd(fix)[2][6:].T
    bp, br = bell_points()
    near = (bp[:, 0] < -60) & (bp[:, 1] > -140)
    aux = R.points(main_aux_route())
    v4 = valve_points([-70.0])
    v4 = v4[v4[:, 2] < 60]
    bb = bb_points()
    bb = bb[bb[:, 0] < -40]
    aux = aux[aux[:, 0] < -40]
    obs = [("bell", bp[near], br[near], F2_GAP_MIN), ("bb", bb, 6.4, 1.0), ("aux", aux, 6.4, 1.0), ("v4", v4, 15.0, 0.5)]

    def gaps(z):
        t = np.c_[xy, z]
        return [np.sqrt(((t[:, None] - o[None]) ** 2).sum(2)) - r - 6.4 for _, o, r, _ in obs]

    def resid(y):
        g = base + null @ y
        out = [b2 @ g * 30, b3 @ g * 300, np.maximum(-(b1 @ g), 0) * 100]
        return np.concatenate(out + [np.maximum(o[3] - m.min(1), 0) * 6 for o, m in zip(obs, gaps(b0 @ g))])

    first = np.interp(-xy[:, 1], [-10, 1, 11, 26, 45, 61, 80], [z0, 40, 48, 57, 67, 73, zj])  # bb_u2 の上を越える初期の形
    y0 = np.linalg.lstsq(b0 @ null, first - b0 @ base, rcond=None)[0]
    g = base + null @ least_squares(resid, y0).x
    z = b0 @ g
    m = gaps(z)
    end = ring(np.linspace(fj, f1, 41))[1:]
    pts = np.r_[np.c_[xy, z], np.c_[end, (pl["c"] - end @ pn[:2]) / pn[2]]]
    u = np.r_[u, u[-1] + r1 * np.linspace(0, f1 - fj, 41)[1:]]
    sp = CubicSpline(u, pts)
    d1, d2 = sp(u, 1), sp(u, 2)
    k = np.linalg.norm(np.cross(d1, d2), axis=1) / np.linalg.norm(d1, axis=1) ** 3
    kz = (d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / np.hypot(d1[:, 0], d1[:, 1]) ** 3
    return {"pts": pts.tolist(), "rmin": float(1 / k.max()), "kz": kz.tolist(), "slope": (b1 @ g).tolist(), "ddz": (b2 @ g).tolist(),
            "length": float(F2_STRAIGHT + np.linalg.norm(np.diff(pts, axis=0), axis=1).sum()),
            "gaps": {o[0]: [float(q.min()), pts[int(q.min(1).argmin())].round(1).tolist()] for o, q in zip(obs, m)}}


@memo("k_f_tube_2_v4_route")
def f2_route():
    return solve_f2()


@memo("k_f_tube_2_tail")
def f2_tail():
    """中間部の終わり(オフセット円の上、y = F2_MID_Y[1])→ 中管 2 の手前の直線の始まり(k_route.ease)。dict: pts・rmin・length・kz。"""
    import numpy as np

    q, dq = KS.tube_end("f_slide", 2)
    b = np.array(q) - F2_SLIDE_STRAIGHT * np.array(dq)
    return leave_circle(f2_route()["pts"][-1], RI - F2_OFFSET, f2_plane()["n"], b, dq, F2_SLIDE_STRAIGHT)


def leave_circle(a, r1, n, b, tb, straight):
    """ベルの内円と同心の円(半径 r1、法線 n の平面の上、反時計回り)を点 a で離れ、b へ向き tb(水平)で入る曲線。straight: b から先の直線(長さに足す)。"""
    import model_k as K
    import numpy as np

    a, n = np.array(a), np.array(n)
    e = (a[:2] - K.BELL_CENTER[:2]) / r1
    t = np.array([-e[1], e[0]])
    s, xy, k = R.ease(a, t, r1, b, tb)
    pts, rmin = R.rise(s, xy, [a[2], -(n[:2] @ t) / n[2], (n[:2] @ e) / r1 / n[2]], [b[2], 0, 0])
    return {"pts": pts[::5].tolist(), "rmin": rmin, "length": float(np.linalg.norm(np.diff(pts, axis=0), axis=1).sum() + straight), "kz": k[::5].tolist()}


@part("k_f_tube_2")
def f_tube_2():
    """第 4 の口 → F 管抜差の中管 2(隙間 1)。直線・曲線(1 本のスプライン)・直線。"""
    from build123d import Edge, Vector

    import model_k as K

    p, q = f2_route()["pts"], f2_tail()["pts"]
    mid = [Vector(*v) for v in [*p[::7], *q[4::4]]]
    end = KS.tube_end("f_slide", 2)[0]
    e = Edge.make_spline(mid, tangents=[Vector(-1, 0, 0), Vector(1, 0, 0)], scale=False)
    return R.sweep([Edge.make_line(Vector(K.V4_X - K.V4_TUBE_END, *p[0][1:]), mid[0]), e, Edge.make_line(mid[-1], Vector(*end))])


F1_OFFSET = 3.0  # F 管 1 の芯線を、ベルの内円(半径 RI)から外側へずらす量(暫定。2026-12-24 ユーザー指示)
F1_JOIN_Y = -40.0  # 第 1 の側で円に乗る y(2026-12-24 ユーザー指示)
F1_GAP = 1.4  # 円に乗る中間部での、ベルの細い側との表面の距離(最小)。平面をこの距離まで平行移動する(2026-12-24 ユーザー指示)
F1_LEAVE_Y = -120.0  # +X 側で円を離れ、内側へ巻き込み始める y(2026-12-24 ユーザー指示)
F1_SLIDE_STRAIGHT = 30.0  # 抜差の中管 1 の側の直線(暫定。ユーザー指示)
F1_STRAIGHT = 5.0  # 第 1 の口の側の直線


@memo("k_f1_plane")
def f1_plane():
    """F 管 1 の大部分を載せる平面 n·p = c: 主管・F 管抜差の中管の平面を、ベルの芯線の平面で鏡映した物(−Z 側)を、
    中間部とベルの細い側の表面の距離が F1_GAP になるまでベルの側へ平行移動した物。
    dict: n・c・tilt(ベルの平面との角度)・shift(鏡映した位置からの移動量)。"""
    import model_k as K
    import numpy as np
    from scipy.optimize import brentq

    m = np.array(K.bell_matrix())
    b, o = m[:3, 2], m[:3, 3]
    n = np.array([0.0, -KS.PLANE_A, 1.0])
    ln = np.linalg.norm(n)
    n, c = n / ln, KS.PLANE_B / ln
    q = n * c  # 元の平面の点を 1 つ鏡映する
    q = q - 2 * ((q - o) @ b) * b
    n = n - 2 * (n @ b) * b
    n = n * np.sign(n[2])
    c = float(n @ q)
    bp, br = bell_points(2.0)
    near = (bp[:, 0] > 60) & (br < 15)

    def gap(d):
        g = on_f1_circle(n, c + d)
        return float((np.linalg.norm(g[:, None] - bp[near][None], axis=2) - br[near]).min()) - 6.4

    d = brentq(lambda d: gap(d) - F1_GAP, 0.0, 10.0, xtol=1e-4)
    return {"n": n.tolist(), "c": c + d, "tilt": float(np.degrees(np.arccos(abs(n @ b)))), "shift": d}


def on_f1_circle(n, c):
    """平面 n·p = c の上で、Z から見てベルの内円を F1_OFFSET 外側へずらした円の点(y = F1_JOIN_Y → F1_LEAVE_Y、+X 側)。"""
    import model_k as K
    import numpy as np

    a = np.linspace(*(np.arcsin((y - K.BELL_CENTER[1]) / (RI + F1_OFFSET)) for y in (F1_JOIN_Y, F1_LEAVE_Y)), 41)
    xy = np.array(K.BELL_CENTER[:2]) + (RI + F1_OFFSET) * np.c_[np.cos(a), np.sin(a)]
    return np.c_[xy, (c - xy @ np.asarray(n)[:2]) / n[2]]


@memo("k_f1_guide")
def f1_guide():
    """f1_plane の上の円の点(第 1 の側 → 抜差の側)。"""
    import numpy as np

    pl = f1_plane()
    return on_f1_circle(np.array(pl["n"]), pl["c"]).tolist()


@memo("k_f_tube_1_head")
def f1_head():
    """円に乗る点(y = F1_JOIN_Y)→ 第 1 の口の手前の直線の始まり(流れと逆向きに解く。k_route.ease)。"""
    b = (V1_F_EXIT[0] + F1_STRAIGHT, *V1_F_EXIT[1:])
    return leave_circle(f1_guide()[0], RI + F1_OFFSET, f1_plane()["n"], b, (-1.0, 0.0, 0.0), F1_STRAIGHT)


F1_LOOP_Z = 51.0  # 迂回する平面の高さ = B♭ 第 3 の頭管の 34 + 17(2026-12-24 ユーザー指示)


def loop_profile(a, th0, k1, b, length, u_r, r_end):
    """solve_f1_loop の初期の形: 円(曲率 k1)→ +Y を向くまで曲がる → 直線 → 時計回りの U(半径 u_r)→ 直線 → 反時計回り 90°(r_end)→ 直線。
    両端と道のりが合うように、円の長さ・曲がりの半径・直線を決める。(曲率の [(t, k)], 区間の終わりの t(円・曲がり・直線・U・直線・曲がり))。"""
    import numpy as np
    from scipy.optimize import least_squares

    def segs(x):
        s1, r2, l1, l2, l3 = x
        turn = (th0 + s1 * k1) + 1.5 * np.pi  # +Y を向く(-270°)までの残り
        return [(s1, k1), (turn * r2, -1 / r2), (l1, 0.0), (np.pi * u_r, -1 / u_r), (l2, 0.0), (np.pi / 2 * r_end, 1 / r_end), (l3, 0.0)]

    def end(x):
        p, th = np.array(a, float), th0
        for n, k in segs(x):
            q = np.linspace(0, n, 60)
            d = np.c_[np.cos(th + k * q), np.sin(th + k * q)]
            p, th = p + ((d[1:] + d[:-1]) / 2).sum(0) * n / 59, th + k * n
        return p

    def resid(x):
        return np.r_[end(x) - b, sum(n for n, _ in segs(x)) - length, (x - [150, 55, 20, 40, 10]) * 0.02]

    x = least_squares(resid, [150, 55, 20, 40, 10], bounds=([20, 25, 0, 0, 0], [260, 130, 200, 200, 80])).x
    sg = segs(x)
    e = np.cumsum([n for n, _ in sg]) / sum(n for n, _ in sg)
    t = np.linspace(0, 1, 400)
    k = np.array([sg[min(int(np.searchsorted(e, v)), 6)][1] for v in t])
    k = np.convolve(np.pad(k, 8, mode="edge"), np.ones(17) / 17, "valid")
    print("[f1 loop] 初期: 円・半径・直線", np.round(x, 1).tolist(), "端のずれ", np.round(end(x) - b, 1).tolist(), flush=True)
    return list(zip(t.tolist(), k.tolist())), e


F1_LOOP_LENGTH = 452.0  # Z から見た道のり。長くすると折り返しの頂点が B♭ の管に、−X 側が 1番管に当たって形が崩れる(464 で崩れる。2026-12-24)


def solve_f1_loop(length=F1_LOOP_LENGTH, rmin=22.0, u_r=24.0, r_end=45.0, inside=6.4, along=5.0, r_arc=105.0, t_in=0.45, w=(0.6, 1.0)):
    """円を離れる点(F1_LEAVE_Y)→ ベルの細い側に沿って −Y 側を回り、z = F1_LOOP_Z の平面で B♭ 第 3 の頭管のように +Y 側へ張り出して回り込み、
    −Y へ下がりながら上がって、+X を向いて中管 1 の手前の直線の始まりへ(2026-12-24 ユーザー指示。F 管の全長を稼ぐ)。length: Z から見た道のり。
    形の条件(2026-12-24 ユーザー指示): 折り返しが終わるまで曲がる向きを変えない(うねらせない)。−Y 側は t_in までに、管の外面がベルの内円から出ない所
    (芯線が RI - inside)まで内側へ寄せ、円弧の部分は半径 r_arc 以上。中管の手前は半径 r_end 以上で、吹込管の曲がりと隙間 along ほどで少し並走させる。"""
    import k_bb3bow as B3
    import k_mouthpipe as MP
    import model_k as K
    import numpy as np

    c, r1, n1 = np.array(K.BELL_CENTER[:2]), RI + F1_OFFSET, np.array(f1_plane()["n"])
    a = np.array(f1_guide()[-1])
    q, dq = KS.tube_end("f_slide", 1)
    b = np.array(q) - F1_SLIDE_STRAIGHT * np.array(dq)
    e = (a[:2] - c) / r1
    t = np.array([e[1], -e[0]])  # 時計回り
    th0 = float(np.arctan2(t[1], t[0]))
    z0 = [a[2], -(n1[:2] @ t) / n1[2], (n1[:2] @ e) / r1 / n1[2]]
    bp, br = bell_points(3.0)
    near = (bp[:, 1] < 0) & (br < 60)
    x3 = B3.curve()["xy"][::25]
    bow3 = np.c_[-25 - x3[:, 0], B3.Y_JOINT + x3[:, 1], np.full(len(x3), B3.Z_BOW)]
    ys = np.arange(-90.0, -14.0, 4.0)
    bb3 = np.concatenate([np.c_[np.full(len(ys), x), ys, np.full(len(ys), 34.0)] for x in (-45.0, -25.0)])
    f2 = np.array(f2_route()["pts"] + f2_tail()["pts"])[::4]
    mp = MP.points(MP.route())[0]
    mp = mp[mp[:, 1] < 0][::2]
    aux = R.points(main_aux_route())[::2]
    bb = bb_points()
    obs = [(bp[near], br[near], F2_GAP_MIN), (bow3, 6.4, 1.0), (bb3, R_OUT, 1.0), (f2, 6.4, 1.0), (slide_points(1), R_OUT, 1.0), (mp, 6.4, 1.0), (aux, 6.4, 1.0), (bb[bb[:, 1] < 0], 6.4, 1.0)]
    k1 = -1 / r1
    prof, frac = loop_profile(a[:2], th0, k1, b[:2], length, u_r, r_end)
    f = [float(v) for v in frac]
    first = [(0, a[2]), (f[0] / 2, 54), (f[1], F1_LOOP_Z), (f[3], F1_LOOP_Z), (1, b[2])]
    zr = (f[1], f[3])
    out = R.planned(a[:2], th0, k1, z0, b[:2], th0 - ((th0 - float(np.arctan2(dq[1], dq[0]))) % (2 * np.pi)), b[2], length, prof, first, obs, rmin=rmin, w=w, ring=(c, [(0, r1 + 0.3), (0.05, r1), (t_in, RI - inside), (1, RI - inside)]),
                    kband=[(0, -1 / r_arc, -1 / 200), (t_in, -1 / r_arc, -1 / 200), (f[1], -1 / 60, -1 / 300), (f[2], -1 / rmin, 0), (f[3], -1 / rmin, 0), (f[3] + 0.04, -1 / rmin, 1 / r_end), (1, 0, 1 / r_end)],
                    targets=[("z", zr[0], zr[1], F1_LOOP_Z, 1.0), ("gap", 0, 0.08, 0.28, 1.5, 1.0), ("gap", 5, 0.90, 1.0, along, 0.3)])
    names = ("bell", "bb3_bow", "bb3_slide", "f_tube_2", "slides", "mouthpipe", "main_aux", "bb")
    out["gap_bell"] = out["gaps"][0]
    out["gaps"] = {n: [min(v), np.round(out["pts"][int(np.argmin(v))], 1).tolist()] for n, v in zip(names, out["gaps"])}
    out["length"] += F1_SLIDE_STRAIGHT
    return out


@memo("k_f_tube_1_tail")
def f1_tail():
    return solve_f1_loop()


@part("k_f_tube_1")
def f_tube_1():
    """第 1 の口 → 円 → F 管抜差の中管 1(隙間 1)。直線・曲線(1 本のスプライン)・直線。"""
    from build123d import Edge, Vector

    q = [Vector(*v) for v in [*f1_head()["pts"][::-4], *f1_guide()[4::4], *f1_tail()["pts"][4::4]]]
    e = Edge.make_spline(q, tangents=[Vector(1, 0, 0), Vector(1, 0, 0)], scale=False)
    return R.sweep([Edge.make_line(Vector(*V1_F_EXIT), q[0]), e, Edge.make_line(q[-1], Vector(*KS.tube_end("f_slide", 1)[0]))])


def body():
    """[(名前, 形)]: 主管抜差・F 管抜差、主管補助管。F 管 2、F 管 1。"""
    return [*KS.slides().items(), ("main_aux_tube", main_aux()), ("f_tube_2", f_tube_2()), ("f_tube_1", f_tube_1())]
