"""model_k の管体組立の管: 主管補助管と F 管 2 本(2026-12-24 ユーザー指示)。芯線は k_route.solve で、周りの部品との隙間を条件に解く。

- main_aux: 第 4 の 2 階 −Y の枝管(+Z 側へ 45°)→ 主管抜差の中管 1。B♭ の戻りの直管 bb_s1 の上を越える。
- f_tube_1: 第 4 の 2 階 −X → ベルの内側に沿って上を時計回りに回る → F 管抜差の中管 1。中ほどはベル内円(半径 137.5)を内側へオフセットした円に沿わせる。
- f_tube_2: 第 1 の 1 階 +X → +X へ張り出す U ターン → F 管抜差の中管 2(model_a103 の F 管 4 のような形)。中ほどは、主管頭平面をベル平面で鏡映した
  平面の上で、ベル内円を外側へオフセットした円(Z から見てベルの細い側の真下)に沿わせる(ユーザー指示)。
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


def on_bell_plane(xy):
    """Z から見た点 (x, y) を、ベルの芯線の平面へ。"""
    import model_k as K
    import numpy as np

    m = np.array(K.bell_matrix())
    n, o = m[:3, 2], m[:3, 3]
    xy = np.asarray(xy, float)
    return np.c_[xy, o[2] - ((xy - o[:2]) @ n[:2]) / n[2]]


def ring(offset, deg0, deg1):
    """ベル内円を offset(+ が外側)ずらした円の、角度 deg0 → deg1 の点(Z から見た x, y)。"""
    import model_k as K
    import numpy as np

    a = np.radians(np.linspace(deg0, deg1, 200))
    return np.c_[K.BELL_CENTER[0] + (RI + offset) * np.cos(a), K.BELL_CENTER[1] + (RI + offset) * np.sin(a)]


def mirrored(xy, toward=0.0):
    """Z から見た点を、主管頭平面をベル平面で鏡映した平面へ。toward: そこからベルの側へ近づける量。"""
    import numpy as np

    b = on_bell_plane(xy)
    return np.c_[b[:, :2], 2 * b[:, 2] - (KS.PLANE_A * b[:, 1] + KS.PLANE_B) + toward]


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


AUX_BEND_END_X = 2.0  # 主管補助管の曲げの終わり。ここから中管 1 までは一直線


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


F1_ARC, F1_OFFSET = (115.0, 0.0), 6.4 + 3.4  # f_tube_1 が沿う円の角度と、ベル内円から内側へずらす量
F2_ARC, F2_OFFSET = (5.0, -20.0), 9.5  # f_tube_2 が沿う円の角度と、ベル内円から外側へずらす量(ベルの細い側の芯の真下)


def solve_f1(obs_extra=(), arc=F1_ARC, t=(0.3, 0.7), offset=F1_OFFSET, **kw):
    """第 4 の口から −X へ出て、ベルの丸みの下側へ少し潜りながら +Y へ回り、ベルの内側に沿って上がる。"""
    import model_k as K
    import numpy as np

    start = np.array([K.V4_X - K.V4_TUBE_END, K.V4_Y, K.FLOORS["F2"]])
    q, dq = KS.tube_end("f_slide", 1)
    g = on_bell_plane(ring(-offset, *arc))
    bp, br = bell_points()
    v4 = valve_points([-70.0])
    obs = [(bp, br, GAP_BELL), (bb_points(), 6.4, 1.0), (slide_points(1), R_OUT, 1.0), (R.points(main_aux_route()), 6.4, 1.0), (v4[v4[:, 2] < 60], 15.0, 0.5), *obs_extra]
    via = np.r_[[(-107, 26, 33), (-98, 48, 38), (-76, 65, 44)], g[::50], [(112, -90, 68)]]
    return R.solve(start, (-1, 0, 0), q, dq, via, obs, guide=(g, t), **{"rmin": 18.0, "n": 20, **kw})


def solve_f2(obs_extra=(), arc=F2_ARC, t=(0.35, 0.5), toward=0.0, **kw):
    import numpy as np

    q, dq = KS.tube_end("f_slide", 2)
    g = mirrored(ring(F2_OFFSET, *arc), toward)
    bp, br = bell_points()
    obs = [(bp, br, GAP_BELL), (bb_points(), 6.4, 1.0), (slide_points(2), R_OUT, 1.0), *obs_extra]
    return R.solve(V1_F_EXIT, (1, 0, 0), q, dq, np.r_[[(110, 14, 25)], g[::50], [(85, -160, 72)]], obs, guide=(g, t), **{"rmin": 40.0, "n": 14, "w_smooth": 1200.0, **kw})


@memo("k_f_tube_1_route")
def f1_route():
    return solve_f1()


@memo("k_f_tube_2_route")
def f2_route():
    return solve_f2([(R.points(f1_route()), 6.4, 1.0)])


@part("k_f_tube_1")
def f_tube_1():
    return R.tube(f1_route())


@part("k_f_tube_2")
def f_tube_2():
    return R.tube(f2_route())


def body():
    """[(名前, 形)]: 主管抜差・F 管抜差、主管補助管、F 管 1・2。"""
    return [*KS.slides().items(), ("main_aux_tube", main_aux()), ("f_tube_1", f_tube_1()), ("f_tube_2", f_tube_2())]
