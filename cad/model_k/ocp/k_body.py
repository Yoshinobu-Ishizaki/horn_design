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
F2_SLIDE_STRAIGHT = 5.0  # 抜差の中管 2 の側の直線(2026-12-24 ユーザー指示。30 のうち 25 を中管 2 にした)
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




def loop_profile(a, th0, k1, b, length, x0):
    """solve_f1_loop の初期の形: 円(曲率 k1)→ +X を向くまで R1 → 直線 → −X を向くまで R2 → 直線 → もう一度 +X を向くまで R3(ずっと時計回りの長円)。
    両端と道のりが合うように、円の長さ・3 つの半径・2 つの直線を決める。(曲率の [(t, k)], 区間の終わりの t)。"""
    import numpy as np
    from scipy.optimize import least_squares

    def segs(x):
        s1, r1, l1, r2, l2, r3 = x
        return [(s1, k1), ((th0 + s1 * k1 + 2 * np.pi) * r1, -1 / r1), (l1, 0.0), (np.pi * r2, -1 / r2), (l2, 0.0), (np.pi * r3, -1 / r3)]

    def end(x):
        p, th = np.array(a, float), th0
        for n, k in segs(x):
            q = np.linspace(0, n, 60)
            d = np.c_[np.cos(th + k * q), np.sin(th + k * q)]
            p, th = p + ((d[1:] + d[:-1]) / 2).sum(0) * n / 59, th + k * n
        return p

    x0 = np.array(x0)

    def resid(x):
        return np.r_[end(x) - b, sum(n for n, _ in segs(x)) - length, (x - x0) * [0.02, 0.05, 0.01, 0.05, 0.01, 0.05]]

    x = least_squares(resid, x0, bounds=([0, 25, 0, 25, 0, 21], [260, 90, 150, 80, 150, 60])).x
    sg = segs(x)
    e = np.cumsum([n for n, _ in sg]) / sum(n for n, _ in sg)
    t = np.linspace(0, 1, 400)
    k = np.array([sg[min(int(np.searchsorted(e, v)), 5)][1] for v in t])
    k = np.convolve(np.pad(k, 12, mode="edge"), np.ones(25) / 25, "valid")
    print("[f1 loop] 初期: 円・R1・直線・R2・直線・R3", np.round(x, 1).tolist(), "端のずれ", np.round(end(x) - b, 1).tolist(), flush=True)
    return list(zip(t.tolist(), k.tolist())), e


F1_ALONG = 6.4 + 1.4  # ベル平面の中で 1番管に沿わせる所の、1番管の内側の輪郭から F 管 1 の芯線までの距離(2026-12-24 ユーザー指示)
F1_ROLL = 140.0  # 1番管の下から内側へ回り込むのに使う、1番管の芯線に沿った長さ
F1_ALONG_END = -128.0  # 1番管から離れる所(ベルの内円の中心から見た角度、度)


def bell_plane():
    """ベルの芯線が乗る平面 n·p = c(n は +Z 側。水平から約 4.5° 傾き、−Y ほど高い)。"""
    import model_k as K
    import numpy as np

    m = np.array(K.bell_matrix())
    n = m[:3, 2] * np.sign(m[2, 2])
    return n, float(n @ m[:3, 3])


@memo("k_f1_along")
def f1_along(roll=F1_ROLL, end=F1_ALONG_END):
    """円を離れる点(F1_LEAVE_Y)→ 1番管のまわりを下から内側へ回り込んでベル平面へ上がる → ベル平面の中で、1番管の内側の輪郭から F1_ALONG の線に沿う。
    1番管の芯線に直交する断面の中の極座標(距離・角度)を、円の続きから目標へ滑らかに(両端で G2)移す。点列(約 1 mm おき)。"""
    import k_branch1 as B1
    import bell_place as BP
    import model_k as K
    import numpy as np
    from scipy.interpolate import CubicSpline

    w = B1.wire()
    u = np.linspace(0, 1, int(w.length / 2))
    sl, dd = B1.inner_diameter(w.length)
    sp = CubicSpline(u * w.length, np.array([list(w.position_at(v)) for v in u]))
    s = np.arange(0, w.length * 0.8, 1.0)
    p, tan = sp(s), sp(s, 1)
    tan /= np.linalg.norm(tan, axis=1)[:, None]
    n, _ = bell_plane()
    c = np.array(K.BELL_CENTER[:2])
    inw = np.cross(tan, n)
    inw /= np.linalg.norm(inw, axis=1)[:, None]
    inw *= np.sign(((c - p[:, :2]) * inw[:, :2]).sum(1))[:, None]
    down = np.cross(tan, inw)
    down *= -np.sign(down @ n)[:, None]
    # 円の続き(F 管 1 の平面の上)と、断面との交点
    pl = f1_plane()
    a0 = np.arcsin((F1_LEAVE_Y - c[1]) / (RI + F1_OFFSET))
    a = np.linspace(a0, a0 - np.radians(110), 2000)
    g = np.c_[c + (RI + F1_OFFSET) * np.c_[np.cos(a), np.sin(a)], np.zeros(len(a))]
    g[:, 2] = (pl["c"] - g[:, :2] @ np.array(pl["n"])[:2]) / pl["n"][2]
    s0 = float(s[int(np.argmin(np.linalg.norm(p - g[0], axis=1)))])
    ang = np.degrees(np.arctan2(p[:, 1] - c[1], p[:, 0] - c[0]))
    on = (s >= s0) & (ang < 0) & (ang >= end)
    out = []
    for k in np.flatnonzero(on):
        h = (g - p[k]) @ tan[k]
        near = np.linalg.norm(g - p[k], axis=1) < 60
        i = int(np.flatnonzero(near[1:] & (h[1:] * h[:-1] <= 0))[0]) if (near[1:] & (h[1:] * h[:-1] <= 0)).any() else int(np.argmin(np.where(near, abs(h), 1e9)))
        i = min(i, len(g) - 2)
        f = np.clip(-h[i] / (h[i + 1] - h[i]), -1, 2)
        o = g[i] + f * (g[i + 1] - g[i]) - p[k]
        x, y = o @ inw[k], o @ down[k]
        q, qr = (v**3 * (10 - 15 * v + 6 * v * v) for v in (min((s[k] - s0) / r, 1.0) for r in (roll, roll * 0.5)))  # 距離は先に合わせる(途中で 1番管に近づかない)
        rho = (1 - qr) * np.hypot(x, y) + qr * (np.interp(s[k], sl, dd) / 2 + BP.WALL + F1_ALONG)
        phi = (1 - q) * np.arctan2(y, x)
        out.append(p[k] + rho * (np.cos(phi) * inw[k] + np.sin(phi) * down[k]))
    return np.array(out).tolist()


F1_LOOP_LENGTH = 307.1  # 1番管から離れたあとの、Z から見た道のり。F 管の全長が tools/f_length.py の目標 3695.109 になるように決める


def solve_f1_loop(length=F1_LOOP_LENGTH, rmin=22.5, up=0.5, w=(0.6, 1.0), nk=22, hold=150.0, x0=(7.0, 31.0, 23.0, 35.0, 10.0, 23.0), roll=F1_ROLL, end=F1_ALONG_END, own=1.2):
    """f1_along(1番管のまわりを回り込み、ベル平面の中で 1番管に沿う)→ ベル平面の中で、+X へ伸ばした長円を時計回りに 1 周 → 上がりながら内側を回って、
    +X を向いて中管 1 の手前の直線の始まりへ(2026-12-24 ユーザー指示)。length: 1番管から離れたあとの Z から見た道のり。
    x0: 長円の初期の形(loop_profile)。hold: その形の近くに保つ重み。up: 平面を離れて上がり始める t。own: 1番管に沿う部分との隙間。
    形の条件: ずっと同じ向きに曲がる(うねらせない)。"""
    import k_mouthpipe as MP
    import numpy as np
    from scipy.interpolate import CubicSpline

    al = np.array(f1_along(roll, end))
    h = np.r_[0, np.cumsum(np.linalg.norm(np.diff(al[:, :2], axis=0), axis=1))]
    sp = CubicSpline(h, al)
    d1, d2 = sp(h[-4], 1), sp(h[-4], 2)
    a, k1 = sp(h[-4]), float(d1[0] * d2[1] - d1[1] * d2[0])
    al = np.r_[al[:-4], [a]]
    th0 = float(np.arctan2(d1[1], d1[0]))
    th0 -= 2 * np.pi if th0 > 0 else 0.0
    z0 = [a[2], float(d1[2]), float(d2[2])]
    q, dq = KS.tube_end("f_slide", 1)
    b = np.array(q) - F1_SLIDE_STRAIGHT * np.array(dq)
    n, cb = bell_plane()

    def zp(y):
        return (cb - n[1] * y) / n[2]

    bp, br = bell_points(3.0)
    near = (bp[:, 1] < -20) & (br < 60)
    mp = MP.points(MP.route())[0]
    f2 = np.array(f2_route()["pts"] + f2_tail()["pts"])[::4]
    bb = bb_points()
    aux = R.points(main_aux_route())[::2]
    obs = [(bp[near], br[near], F2_GAP_MIN), (f2, 6.4, 1.0), (slide_points(1), R_OUT, 1.0), (mp[mp[:, 1] < -20][::2], 6.4, 1.0),
           (aux[aux[:, 1] < -20], 6.4, 1.0), (bb[bb[:, 1] < -20], 6.4, 1.0)]
    prof, frac = loop_profile(a[:2], th0, k1, b[:2], length, x0)
    f = [float(v) for v in frac]
    first = [(0, a[2]), (0.3, zp(-85.0)), (up, zp(-110.0)), (0.75, 80.0), (1, b[2])]
    out = R.planned(a[:2], th0, k1, z0, b[:2], float(np.arctan2(dq[1], dq[0])) - 4 * np.pi, b[2], length, prof, first, obs, rmin=rmin, w=w, nk=nk, hold=hold, own=(60.0, own), pre=al[::-1][::3],
                    kband=[(0, -1 / rmin, 0), (1, -1 / rmin, 0)], targets=[("plane", 0.0, up, (n.tolist(), cb), 2.0)])
    names = ("bell", "f_tube_2", "slides", "mouthpipe", "main_aux", "bb")
    out["frac"] = f
    out["gaps"] = {m: [min(v), np.round(out["pts"][int(np.argmin(v))], 1).tolist()] for m, v in zip(names, out["gaps"])}
    out["along"] = al.tolist()
    out["loop"] = out["pts"]
    out["pts"] = al[:-1][::3].tolist() + out["pts"]
    out["length"] += F1_SLIDE_STRAIGHT + float(np.linalg.norm(np.diff(al, axis=0), axis=1).sum())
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
