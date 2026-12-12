"""第 4 レバー(2026-12-06)。z = 40 の面(第 4 レバーホルダの溝の中央。34 → 40 2026-12-06)で芯線を作図する。

- 芯線の最初の円弧: 半径 ARC_R = 12。鍵管(外径 lever2.HOLE_D = 5、軸は第 4 レバーホルダの R4 の中心、Z 向き)の表面に外から接し、
  中心は鍵管の軸から右上(+X から 30°)に 12 + 2.5 = 14.5 の位置。角度は中心から見て +X を 0° とし、ARC_FROM から arc_to まで(反時計回り。ARC_FROM は直線の傾きから、終わりは arc_to(pivot) で決める)。
  鍵管の表面に接する点は 210° の点。
- 直線(2026-12-06): 円弧の ARC_FROM の端から、円弧の接線の向き(円弧から離れる側)に長さ LINE_L = 18。
  押していないときの直線の傾きは +Y から +X 側へ LINE_FROM_Y = 25°(+X から 65°。2026-12-06、15 → 20 → 15 → 25。一度 20° にしたのは、押し切ったとき
  直線が +X から 90° を超えないように。そのあと連絡棒の決め方が変わり、レバーは 25.27° 回る。押し切ったとき +X からおおよそ 90° を超えないよう、+X から 75° → 65°(押し切ると 90.27°))→ ARC_FROM = 180 - LINE_FROM_Y。
- 直線 2(260° の端の接線 5)は 2026-12-06 にやめた(スプラインを円弧に直接つなぐ)。芯線の向きは直線の先 → ARC_FROM の端 → 円弧 → 終わりの端。
- ベアリングへ(2026-12-06、to_bearing): レバー側に足すベアリング(球の中心 B、カットの面は Z に垂直で回転子の側と同じ向き)の下に、
  φ4 の末端を球の -Z のカットの面(z = B_z - bearing.BALL_H)に合わせる、Z に平行な直線(ベアリングから見て -Z の向き、長さ END_LINE = 5)。
  円弧の終わりの端と直線の下の端を 5 次ベジェのスプラインでつなぐ。Z の向きから見てまっすぐにする(2026-12-06): 円弧の終わりの角度
  arc_to は、終わりの端の接線(XY)がレバー側の球の中心 B の真上を通る角度(B から円への接線)。スプラインはその接線と Z を含む鉛直の面の中。
  制御点: P1 = P0 + a·t0、P2 = P0 + (2a + s1)·t0(始まりの曲率 0。円弧とは G1、円弧の曲率は水平で鉛直の面の中では合わせられない)、
  P3 = P5 + (2b + s2)·r、P4 = P5 + b·r(r = -Z、P5 は直線の下の端。直線とは G2)。a・b・s1・s2 は、曲率が円弧(1/12)を超えず、補助管 bb_return の外面との距離が CLEAR_MIN = 4 以上で、
  曲げのエネルギー ∫κ² ds が最小の値。
- ソリッド(2026-12-06、lever_solid): 芯線(直線 + 円弧 + スプライン + ベアリングの直線)に沿って φROD_D = 4 の円の断面でスイープし、
  鍵管と重なる部分は鍵管の外面(φ lever2.HOLE_D の円筒)で切る。
- 先端の斜めのカット(2026-12-06): Z の向きに見て、直線の先(+Y 側の先端)で残りの厚さが TIP_T = 0.5 になるように、
  芯線に対して TIP_ANGLE = 20° の Z に平行な面で切り、X の小さい側を取る。
- 連絡棒(2026-12-06): 回転子のベアリング(球の中心 A)とレバー側のベアリング(B)の外輪+軸を向かい合わせ、軸の先の間を φ3 の棒でつなぐ
  (第 1〜3 と同じ)。A–B = 12 + LINK_ROD_L + 12 = 31(連絡棒 7。5 → 12 → 7 2026-12-06)。B は A と同じ高さ。
- 連絡棒の向き(2026-12-06、rod_direction): 四節リンク(鍵管の軸 P、植込の軸 V、A は V から 9、B はレバーと一緒に P のまわりに回る)。
  回転子が -y 側のゴムから +y 側のゴムまで反時計回りに ROTOR_TURN = 90° 回って押し切ったとき、B(= スプラインの先の Z の直線)の x が
  植込の軸の x にそろう、静止のときの向き。B = A + LINK_L·(その向き)。(前は、連絡棒と +Y の角の平均が 0 の向き。2026-12-06 に変更)
- 第 4 指板(2026-12-06、finger_plate): 芯線の +Y 側の直線に直交する XY 面内の向きで +X 側から見たブランク = 長円(長さ FP_L = 25、
  幅 FP_W = 14(16 → 14 2026-12-06)、両端は幅の半分の R の半円。長さは直線の向き)。これを φFP_CYL_D = 30 の円筒面に貼り(円筒は展開できるので長さはそのまま)、
  外側へ板厚 FP_T = 1.5。円筒の軸は直線と平行で、内面(r = 15)が φ4 の丸棒の +X 側に、幅の中央の線で接する(軸は丸棒の軸から -X 側へ 13)。
  低い側の半円の端は、直線と円弧の継ぎ目(lever4 の edges_4)から直線に沿って +Y 側へ FP_GAP = 1(2 → 1 2026-12-06、ベルを避ける)。指板はそこから +Y 側へ 25。
  面は円筒の (角度, 軸方向) の面内の線(半円は楕円になる)で切り取った厳密な形。

    表示はレバー周りの表示(cad/lever_bearing/ocp/bearing_on_valve2.py)。
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

ARC_R = 12.0
ARC_DIR_DEG = 30.0  # 鍵管の軸から円弧の中心への向き(右上。45 → 30 2026-12-06)
LINE_FROM_Y = 25.0  # 押していないときの直線の傾き(+Y から +X 側へ。15 → 20 → 15 → 25 2026-12-06。+X からは 65°)
ARC_FROM = 180.0 - LINE_FROM_Y  # 170 → 165 → 160 → 165 → 155(2026-12-06)。終わりは arc_to(pivot)(270 → 260 → スプラインがまっすぐ見える角度)
LINE_L = 18.0  # ARC_FROM の端からの接線の直線(20 → 15 → 18 2026-12-06。ホルダの y 40 → 35 に合わせて 3 伸ばす)
END_LINE = 5.0  # レバー側のベアリングの下の Z に平行な直線の長さ(10 → 5 2026-12-06: スプラインを鉛直の面に限ると、10 では R12 と bb_return から 4 が両立しない)
LINK_ROD_L = 7.0  # 2 つのベアリングの軸の端面の間の連絡棒(φ3)の長さ(5 → 12 → 7 2026-12-06)
FP_L, FP_W, FP_CYL_D, FP_T, FP_GAP = 25.0, 14.0, 30.0, 1.5, 1.0  # 第 4 指板(FP_GAP 2 → 1、FP_W 16 → 14 2026-12-06、ベルを避ける)
ROTOR_TURN = 90.0  # 第 4 の回転子が -y 側のゴムから +y 側のゴムまで回る角度(反時計回り)
ROD_D = 4.0  # レバーの断面の直径
TIP_T, TIP_ANGLE = 0.5, 20.0  # 先端のカット: 先端での残りの厚さ、芯線との角度
CLEAR_MIN = 4.0  # スプラインと補助管 bb_return の外面との距離の下限


def arc_centre(pivot):
    """pivot: 鍵管の軸上の溝の中央(z = 40)の点。"""
    import lever2 as L

    d = ARC_R + L.HOLE_D / 2
    a = math.radians(ARC_DIR_DEG)
    return (pivot[0] + d * math.cos(a), pivot[1] + d * math.sin(a), pivot[2])


def centerline(pivot):
    """第 4 レバーの芯線: 直線(ARC_FROM の端の接線、長さ LINE_L)+ 円弧(ARC_FROM〜arc_to(pivot))。"""
    from build123d import CenterArc, Line, Plane, Wire

    c = arc_centre(pivot)
    arc = CenterArc((c[0], c[1]), ARC_R, ARC_FROM, arc_to(pivot) - ARC_FROM)
    a = math.radians(ARC_FROM)
    p0 = (c[0] + ARC_R * math.cos(a), c[1] + ARC_R * math.sin(a))
    u = (math.sin(a), -math.cos(a))  # 反時計回りの円弧の接線 (-sin, cos) の逆(円弧から離れる向き)
    line = Line((p0[0] + LINE_L * u[0], p0[1] + LINE_L * u[1]), p0)
    return Plane.XY.offset(c[2]).location * Wire([line, arc])


_BW = {}


def _bez_weights(n, m):
    """u = linspace(0, 1, n) での comb(k, i)·u^i·(1−u)^(k−i)(k = m, m−1, m−2)。(n, m) ごとに 1 度だけ作る。"""
    import numpy as np
    from math import comb

    W = _BW.get((n, m))
    if W is None:
        u = np.linspace(0, 1, n)[:, None]
        W = {k: [comb(k, i) * u**i * (1 - u) ** (k - i) for i in range(k + 1)] for k in (m, m - 1, m - 2)}
        _BW[(n, m)] = W
    return W


def _bezier(P, n=400, points=False):
    import numpy as np

    m = len(P) - 1
    W = _bez_weights(n, m)
    B = lambda k, d: sum(W[k][i] * d[i] for i in range(k + 1))  # noqa: E731  項の重みは覚えたもの(値は同じ、2026-12-08)
    D1 = [m * (P[i + 1] - P[i]) for i in range(m)]
    D2 = [(m - 1) * (D1[i + 1] - D1[i]) for i in range(m - 1)]
    d1, d2 = B(m - 1, D1), B(m - 2, D2)
    kap = np.linalg.norm(np.cross(d1, d2), axis=1) / np.linalg.norm(d1, axis=1) ** 3
    if points:
        return B(m, P), kap, np.linalg.norm(d1, axis=1) / (n - 1)
    return kap


def _paths():
    here = Path(__file__).resolve()
    cad = next(p for p in here.parents if p.name == "cad")
    for d in (cad / "lever_bearing" / "ocp", cad / "rotor" / "ocp", cad / "valves" / "ocp"):
        if str(d) not in sys.path:
            sys.path.append(str(d))


def ball_a():
    """第 4 の回転子のベアリングの球の中心 A(回転子の腕の先の円筒の軸、球の -Z のカットの面を腕の先の円筒の上の面 Z1 + PIN_RAISE に)。"""
    _paths()
    import bearing as B
    import revolver as RV
    import valve_row as VR

    return (VR.VALVES["valve4"] + RV.PIN_C[1], -RV.PIN_C[0], RV.Z1 + RV.PIN_RAISE + B.BALL_H)  # 腕の先の円筒のボス(+0.5、2026-12-12)


def rotor_axis_xy():
    _paths()
    import valve_row as VR

    return (VR.VALVES["valve4"], 0.0)


def lever_ball(pivot):
    """(B, 連絡棒の向き r, 情報): レバー側のベアリングの球の中心 B = A + LINK_L·r。"""
    import numpy as np

    a = ball_a()
    r, info = rod_direction(pivot, a, rotor_axis_xy())
    return np.asarray(a, float) + link_len() * r, r, info


def arc_to(pivot):
    """円弧の終わりの角度(度): 反時計回りの円弧の終わりの接線が B の真上を通る(Z の向きから見て、スプラインがまっすぐになる)。"""
    import numpy as np

    b = lever_ball(tuple(pivot))[0]
    c = np.array(arc_centre(pivot)[:2])
    d = b[:2] - c
    base = math.atan2(d[1], d[0])
    h = math.acos(ARC_R / float(np.linalg.norm(d)))
    # 接点 q = c + R(cos a, sin a)、接線 (-sin a, cos a) が B へ向く: a = base - h(反時計回りの円弧の進む向きで B に向かう側)
    a = math.degrees(base - h) % 360.0
    while a < ARC_FROM:
        a += 360.0
    return a


def link_len():
    import bearing as B

    return 2 * B.ROD_END + LINK_ROD_L


def lever_end(b):
    """レバー側のベアリングの球の中心 b の下の、φ4 の末端の中心(球の -Z のカットの面の上)。"""
    import bearing as B

    return (float(b[0]), float(b[1]), float(b[2]) - B.BALL_H)


def rod_direction(pivot, ball_centre, rotor_axis_xy, n=361):
    """静止のときの連絡棒 A → B の向き(XY、単位ベクトル)と情報(四節リンク: 鍵管の軸 P、植込の軸 V、A、B)。
    押し切ったとき(回転子 ROTOR_TURN)の B の x が植込の軸の x にそろう向き(2026-12-06。前は、連絡棒と +Y の角の平均が 0 の向き)。
    結果はディスクに覚える(2026-12-08、shape_cache.memo_value。入力と使った関数・値が同じなら探索しない)。"""
    from shape_cache import memo_value

    key = [[round(float(v), 9) for v in pivot[:2]], [round(float(v), 9) for v in ball_centre[:2]], [round(float(v), 9) for v in rotor_axis_xy], n]
    return memo_value("lever4_rod_direction", key, Path(__file__), lambda: _rod_direction(pivot, ball_centre, rotor_axis_xy, n))


def _rod_direction(pivot, ball_centre, rotor_axis_xy, n=361):
    import numpy as np
    from scipy.optimize import brentq


    P, V = np.asarray(pivot[:2], float), np.asarray(rotor_axis_xy, float)
    c = np.asarray(ball_centre[:2], float)
    R, a0 = float(np.linalg.norm(c - V)), math.atan2(c[1] - V[1], c[0] - V[0])
    L = link_len()
    phis = np.radians(np.linspace(0, ROTOR_TURN, n))

    def run(al):
        r = np.array([math.sin(al), math.cos(al)])
        b0 = c + L * r
        rb = float(np.linalg.norm(b0 - P))
        prev, out = b0, []
        for ph in phis:
            a = V + R * np.array([math.cos(a0 + ph), math.sin(a0 + ph)])
            d = float(np.linalg.norm(a - P))
            x = (rb**2 - L**2 + d**2) / (2 * d)
            u = (a - P) / d
            nn = np.array([-u[1], u[0]])
            h = math.sqrt(max(0.0, rb**2 - x**2))
            b = min((P + x * u + s * h * nn for s in (1, -1)), key=lambda q: float(np.linalg.norm(q - prev)))
            prev = b
            v = b - a
            out.append((math.atan2(v[0], v[1]), b[0], math.atan2(float((b0 - P)[0] * (b - P)[1] - (b0 - P)[1] * (b - P)[0]), float(np.dot(b0 - P, b - P)))))
        return np.array(out)

    g = lambda al: float(run(al)[-1, 1]) - float(V[0])  # noqa: E731
    als = np.radians(np.arange(-45, 45.01, 1.0))
    v = [g(x) for x in als]
    roots = [brentq(g, als[k], als[k + 1], xtol=1e-12) for k in range(len(als) - 1) if v[k] * v[k + 1] <= 0]
    al = min(roots, key=abs)
    res = run(al)
    psi, lev = np.degrees(res[:, 0]), np.degrees(res[:, 2])
    return np.array([math.sin(al), math.cos(al), 0.0]), dict(deg=math.degrees(al), psi_ends=(psi[0], psi[n // 2], psi[-1]),
                                                           psi_range=(psi.min(), psi.max()), psi_mean=float(psi.mean()), b_end_x=float(res[-1, 1]),
                                                           lever_turn=lev[-1], lever_range=(lev.min(), lev.max()))


def to_bearing(cl, pivot, end_point, obstacle, rod_dir=(0.0, 0.0, -1.0)):
    """芯線 cl の円弧の終点から、末端 end_point の直線(end_point から rod_dir へ END_LINE)の先へ G2 のスプライン + 直線(末端へ)。
    obstacle: (芯線の Wire, 外半径) よける管(補助管 bb_return)。戻り値: (Wire, 情報)。
    探索(_to_bearing_solve)の結果はディスクに覚える(2026-12-08、shape_cache.memo_value。cl・obstacle の形は指紋でキーになる)。"""
    import numpy as np
    from build123d import Bezier, Line, Wire
    from shape_cache import memo_value

    P, info = memo_value("lever4_to_bearing", [], Path(__file__), lambda: _to_bearing_solve(cl, end_point, obstacle, rod_dir))
    c = np.asarray(end_point, float)
    spl = Bezier(*[tuple(map(float, q)) for q in P])
    w = Wire([spl, Line(tuple(map(float, P[-1])), tuple(map(float, c)))])
    return w, dict(info, spline_len=spl.length)


def _to_bearing_solve(cl, end_point, obstacle, rod_dir):
    """to_bearing の探索: (ベジェの制御点、情報)。"""
    import numpy as np
    from scipy.optimize import minimize
    from scipy.spatial import cKDTree

    arc = cl.edges()[-1]
    p0 = np.array(list(arc.position_at(1)))
    t0 = np.array(list(arc.tangent_at(1)))
    k0 = 1 / ARC_R
    c = np.asarray(end_point, float)
    r = np.asarray(rod_dir, float) / np.linalg.norm(rod_dir)
    p5 = c + END_LINE * r
    ow, orad = obstacle
    tree = cKDTree(np.array([list(ow.position_at(u)) for u in np.linspace(0, 1, 4000)]))

    def pts(x):
        a, b, s1, s2 = x
        return [p0, p0 + a * t0, p0 + (2 * a + s1) * t0, p5 + (2 * b + s2) * r, p5 + b * r, p5]

    def ev(x, bound=np.inf):
        X, kap, ds = _bezier(pts(x), points=True)
        return kap, float((kap**2 * ds).sum()), float(tree.query(X, distance_upper_bound=bound)[0].min() - orad)

    def f(x):
        if min(x[0], x[1]) < 0.5:
            return 1e9
        # 罰則が効く距離(CLEAR_MIN + 0.02 + orad)より遠い点は探さない(2026-12-08)。遠ければ inf で罰則は 0 のまま、近ければ同じ値
        kap, en, clr = ev(x, CLEAR_MIN + 0.02 + orad)
        return en + 1e3 * max(0.0, kap.max() - k0 * (1 + 1e-6)) + 1e3 * max(0.0, CLEAR_MIN + 0.02 - clr)

    import itertools

    grid = [list(x) for x in itertools.product((2, 5, 10, 15, 20), (2, 5, 10, 15, 20), (0, 5, 10), (0, 5, 10))]
    starts = sorted(grid, key=f)[:8]  # 粗い格子で良いものから
    best = None
    for x0 in starts:
        res = minimize(f, x0, method="Nelder-Mead", options=dict(maxiter=6000, xatol=1e-7, fatol=1e-10))
        if best is None or res.fun < best.fun:
            best = res
    P = pts(best.x)
    kap, en, clr = ev(best.x)
    return P, dict(x=best.x, min_R=1 / float(kap.max()), kap_ends=(float(kap[0]), float(kap[-1])), energy=en,
                   clear=clr, start=p0, end=p5, chord=float(np.linalg.norm(p5 - p0)))


def lever_solid(cl, to_bearing_wire, pivot):
    """芯線 cl(直線 + 円弧)と to_bearing の Wire をつないだ芯線に沿う φROD_D の丸棒。鍵管の外面で切り、先端を斜めに切る。"""
    from build123d import Align, Circle, Cylinder, Plane, Pos, Transition, Wire, sweep

    import lever2 as L

    path = Wire(list(cl.edges()) + list(to_bearing_wire.edges()))
    prof = Plane(origin=path.position_at(0), z_dir=path.tangent_at(0)) * Circle(ROD_D / 2)
    rod = sweep(prof, path=path, transition=Transition.RIGHT)
    cut = Pos(*pivot) * Cylinder(L.HOLE_D / 2, 100, align=(Align.CENTER, Align.CENTER, Align.CENTER))
    return rod - cut - tip_cut(path)


def tip_cut(path):
    """先端(直線の先、+Y 側)の斜めのカットで取る部分(Z に平行な面の X の小さい側、直線の範囲だけ)。"""
    import numpy as np
    from build123d import Align, Box, Plane

    tip = np.array(list(path.position_at(0)))
    d = -np.array(list(path.tangent_at(0)))  # 先端へ向かう芯線の向き
    nx = np.array([d[1], -d[0], 0.0])  # 芯線に直角、X の大きい側
    if nx[0] < 0:
        nx = -nx
    a = math.radians(TIP_ANGLE)
    p = tip + (ROD_D / 2 - TIP_T) * nx  # 先端で X の大きい側の面から TIP_T
    e = -math.cos(a) * d - math.sin(a) * nx  # 先端から根元へ、X の小さい側へ寄っていく
    m = np.cross(e, [0, 0, 1.0])
    if m @ nx > 0:
        m = -m
    L = (ROD_D - TIP_T) / math.sin(a) + 2
    pl = Plane(origin=tuple(p - 3 * e), x_dir=tuple(e), z_dir=tuple(m))
    return pl * Box(L + 3, 4 * ROD_D, 3 * ROD_D, align=(Align.MIN, Align.CENTER, Align.MIN))


def finger_plate(cl):
    """第 4 指板。cl: 芯線(直線 + 円弧。edges()[0] が直線で、先端 → 円弧の継ぎ目)。"""
    import numpy as np
    from build123d import Face, Vector, thicken
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakeWire
    from OCP.BRepLib import BRepLib
    from OCP.Geom import Geom_CylindricalSurface
    from OCP.Geom2d import Geom2d_Ellipse, Geom2d_TrimmedCurve, Geom2d_Line
    from OCP.gp import gp_Ax2d, gp_Ax3, gp_Dir, gp_Dir2d, gp_Elips2d, gp_Pnt, gp_Pnt2d

    line = cl.edges()[0]
    j = np.array(list(line.position_at(1)))  # 直線と円弧の継ぎ目(丸棒の軸上)
    d = -np.array(list(line.tangent_at(1)))  # 直線の向き(先端 = +Y 側へ)
    nx = np.array([d[1], -d[0], 0.0])
    if nx[0] < 0:
        nx = -nx
    R = FP_CYL_D / 2
    o = j + (ROD_D / 2 - R) * nx  # 円筒の軸上の点(継ぎ目の高さ)
    surf = Geom_CylindricalSurface(gp_Ax3(gp_Pnt(*o), gp_Dir(*d), gp_Dir(*nx)), R)  # u: 角度(0 が接する線)、v: 直線の向き
    r = FP_W / 2
    a = r / R  # 幅の半分の角度
    v0, v1 = FP_GAP + r, FP_GAP + FP_L - r  # 半円の中心
    el = lambda vc: Geom2d_Ellipse(gp_Elips2d(gp_Ax2d(gp_Pnt2d(0, vc), gp_Dir2d(0, 1)), r, a))  # noqa: E731  主軸 v 方向 r、副軸 u 方向 a
    seg = lambda p, q: Geom2d_TrimmedCurve(Geom2d_Line(gp_Pnt2d(*p), gp_Dir2d(q[0] - p[0], q[1] - p[1])), 0.0, math.dist(p, q))  # noqa: E731
    mw = BRepBuilderAPI_MakeWire()
    for e in (BRepBuilderAPI_MakeEdge(el(v0), surf, math.pi / 2, 3 * math.pi / 2).Edge(),
              BRepBuilderAPI_MakeEdge(seg((a, v0), (a, v1)), surf).Edge(),
              BRepBuilderAPI_MakeEdge(el(v1), surf, -math.pi / 2, math.pi / 2).Edge(),
              BRepBuilderAPI_MakeEdge(seg((-a, v1), (-a, v0)), surf).Edge()):
        mw.Add(e)
    w = mw.Wire()
    BRepLib.BuildCurves3d_s(w)
    f = Face(BRepBuilderAPI_MakeFace(surf, w, True).Face())
    return thicken(f, FP_T, normal_override=Vector(*nx)), f
