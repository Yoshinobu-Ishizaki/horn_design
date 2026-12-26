"""V4・V5 を同じ向きに 90° 回す横の連絡棒と、シーソー式の第 4 レバー(親指。2026-12-27 ユーザー指示)。

- レバーは Y に平行な軸のまわりに揺れる 1 本の丸棒。上の端(指板)を親指で −X へ押すと、下の端が +X へ動き、横の連絡棒を X 方向に押す。
  押すと F 管、離すと B♭ 管(open F への組み替えは wing_valve)。
- 横の連絡棒は、両端の玉で V4・V5 の回転子の足(225° → 315°)に付く。平行リンクなので、V4 と V5 は同じ角度だけ回る。ストッパーは V4 だけ。
- レバーの下の端の玉は、連絡棒の途中に直接入れる。足は X に 12.7 動く間に y が 2.64 下がって戻り、レバーの端は z が 0.6 動く。連絡棒を −Z へ
  \\____/ の形に DIP だけ曲げておくと、連絡棒が両端の玉を結ぶ線のまわりに首を振って(±10°)、この 2 つを一度に吸収する(両端と真ん中で
  ずれ 0、間で最大 0.14。玉のすき間に収まる)。連絡棒は 3 つの玉で支えられ、がたつかない。
- ホルダは、レバー支持台 2 つを第 1〜3 レバーのホルダと反対側(+Z)から挟む板と、+X へ開く U 型。V4 のケースには何も付けない。
- 指板の送りは、指板の y によらない(軸が Y に平行なので)。

角度は Z まわり、+X から、+Z から見て反時計回り。
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (ROOT / "src", ROOT / "cad/valves/ocp", ROOT / "cad/rotor/ocp", ROOT / "cad/lever_bearing/ocp", ROOT / "cad/lever/ocp", HERE):
    if str(p) not in sys.path:
        sys.path.append(str(p))

import m_levers  # noqa: E402
import wing_valve as W  # noqa: E402
from shape_cache import memo, part  # noqa: E402

XY = {"valve4": (55.0, 35.0), "valve5": (-55.0, 35.0)}  # 単弁の軸(model_milano.WING_XY と同じ)
SPAN = XY["valve4"][0] - XY["valve5"][0]  # 横の連絡棒の両端の玉の間隔
TURN = 90.0  # 押すと、ストッパーのゴムからゴムまで反時計回りに回る
AXIS = (32.0, 19.0)  # レバーの軸の x と z(Y に平行)。第 1〜3 レバーのホルダ(z 15.5 まで)のすぐ +Z 側
HUB_Y = (22.5, 40.5)  # 鍵管(長さ 18)の範囲
DIP = 8.0  # 横の連絡棒を曲げる量(両端の玉の線から、レバーの玉まで)
BEND_X, BEND_R = (7.0, 13.5), 4.0  # 連絡棒の曲がり: 両端の玉からの距離(始まり、終わり)と曲げ半径
RING_ROD, BAR_D = 6.5, 4.0  # 玉の外輪から残す φ5 の軸の長さと、間の丸棒の径
LUG_T, LUG_R, PIN_D = 3.0, 3.5, 3.0  # ホルダ: 板の厚さ、耳の先の丸み、軸の孔
STRAP_X, STRAP_W, STRAP_Z = -21.5, 8.0, 18.5  # レバー支持台に沿う板の左端の x、幅、−Z の面
BASE_X, BASE_Z = (22.5, 25.5), 16.2  # U 型の底の板の x の範囲と、−Z の端
ROD_D = 4.0  # レバーの丸棒
FINGER_J, FINGER_Z, FINGER_L = (43.0, 52.5), 40.0, 18.0  # 指板の直線(Y に平行)の根元の (x, y)、高さ、長さ。指板は 1 離れて長さ 25、中央の y は 66
# 指板の直線の根元からレバーの玉までの 3 次 B スプライン(節は等間隔)の制御点。鍵管の +X 側に接し、曲げのエネルギー ∫κ² ds が小さく、V4 のケース・枝管・
# 第 1〜3 レバーのホルダに動く間も当たらない形を数値で探した。最小の曲げ半径 10.8。最後の 2 点は玉の下の軸(鍵管の軸から放射方向)
ROD_PTS = [(43.0, 52.5, 40.0), (43.0, 50.4, 40.0), (42.29, 46.16, 39.0), (39.47, 40.43, 34.47), (35.84, 34.96, 25.87),
           (36.36, 28.15, 17.04), (33.68, 24.61, 6.12)]
ROD_END = 6.35  # 最後の制御点の間隔


def ball_z():
    """横の連絡棒の両端の玉の中心の Z(反転した植込の回転子の足の先)。"""
    import bearing as B
    import revolver as RV

    return 2 * W.Z - (RV.Z1 + RV.PIN_RAISE + B.BALL_H) - W.BAR_UP


def arm(v, s=0.0):
    """植込 v の回転子の足の中心(x, y)。s: 回転子が B♭ の状態から回った角度。"""
    import revolver as RV

    a = math.radians(W.ARM_REST + s)
    return np.array(XY[v]) + RV.PIN_DIST * np.array([math.cos(a), math.sin(a)])


@memo("milano_seesaw")
def seesaw():
    """{レバーの玉の半径 r(軸から)、玉の y、連絡棒の傾き(−Z から −Y へ。度)の端 b0 と真ん中 b1}。両端(s = 0、90)と真ん中でずれ 0。"""
    from scipy.optimize import fsolve

    (x0, y0), y1 = arm("valve4"), arm("valve4", TURN / 2)[1]
    h, up = arm("valve4", TURN / 2)[0] - x0, AXIS[1] - ball_z()

    def f(v):
        r = up + DIP * math.cos(v[1])
        return [DIP * (math.sin(v[0]) - math.sin(v[1])) - (y0 - y1), up + DIP * math.cos(v[0]) - math.sqrt(r * r - h * h)]

    b0, b1 = (float(b) for b in fsolve(f, [0.4, 0.05]))
    return {"r": up + DIP * math.cos(b1), "y": float(y0 - DIP * math.sin(b0)), "b0": math.degrees(b0), "b1": math.degrees(b1)}


def pose(s):
    """回転子が s のときの (レバーの角度: 真ん中で 0、押すと正、連絡棒の傾き)。度。"""
    k = seesaw()
    t = math.asin((arm("valve4", s)[0] - XY["valve4"][0]) / k["r"])
    return math.degrees(t), math.degrees(math.asin((arm("valve4", s)[1] - k["y"]) / DIP))


@part("milano_lever4_holder")
def holder():
    """ホルダ(直角だけの形): レバー支持台を +Z から挟む板と、その右端の、+X へ開く U 型。2 か所のねじで共締めする。軸の孔 φ3。"""
    from build123d import Align, Box, Cylinder, Pos, Rot

    lo, mid = (Align.MIN, Align.MIN, Align.MIN), (Align.CENTER, Align.CENTER, Align.MIN)
    seats = [m_levers.base_hole(p) for p in m_levers.BASE_JOINTS.values()]
    (x, z), (y0, y1), (b0, b1) = AXIS, HUB_Y, BASE_X
    top = STRAP_Z + LUG_T
    s = Pos(STRAP_X, seats[0][1] - STRAP_W / 2, STRAP_Z) * Box(b1 - STRAP_X, STRAP_W, LUG_T, align=lo)
    s += Pos(b0, y0 - LUG_T, BASE_Z) * Box(b1 - b0, y1 - y0 + 2 * LUG_T, z + LUG_R - BASE_Z, align=lo)
    for y in (y0 - LUG_T, y1):
        s += Pos(b0, y, BASE_Z) * Box(x - b0, LUG_T, z + LUG_R - BASE_Z, align=lo) + Pos(x, y, z) * Rot(-90, 0, 0) * Cylinder(LUG_R, LUG_T, align=mid)
    for sx, sy, _ in seats:
        s -= Pos(sx, sy, top - 50) * Cylinder(4.5 / 2, 100, align=mid)
    return s - Pos(x, 0, z) * Rot(-90, 0, 0) * Cylinder(PIN_D / 2, 100, align=mid)


def bspline(pts):
    """制御点 pts の 3 次 B スプライン(両端は制御点を通り、節は等間隔)の Edge。"""
    from build123d import Edge
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge
    from OCP.collections import Array1_double, Array1_gp_Pnt, Array1_int
    from OCP.Geom import Geom_BSplineCurve
    from OCP.gp import gp_Pnt

    n, m = len(pts), len(pts) - 2
    poles, knots, mults = Array1_gp_Pnt(1, n), Array1_double(1, m), Array1_int(1, m)
    for i, q in enumerate(pts):
        poles.SetValue(i + 1, gp_Pnt(*map(float, q)))
    for i in range(m):
        knots.SetValue(i + 1, i / (m - 1))
        mults.SetValue(i + 1, 4 if i in (0, m - 1) else 1)
    return Edge(BRepBuilderAPI_MakeEdge(Geom_BSplineCurve(poles, knots, mults, 3)).Edge())


def lever_ball(s=0.0):
    """(レバーの玉の中心, 鍵管の軸から玉への単位ベクトル)。"""
    k, t = seesaw(), math.radians(pose(s)[0])
    u = np.array([math.sin(t), 0.0, -math.cos(t)])
    return np.array([AXIS[0], k["y"], AXIS[1]]) + k["r"] * u, u


@part("milano_lever4")
def lever():
    """{名前: 形}: 離した状態の第 4 レバー。指板から玉まで 1 本の丸棒で、鍵管は横に付ける。指板は、押す途中の真ん中で面が X を向く。"""
    import bearing as B
    import key_tube as K
    import lever4 as L4
    from build123d import Circle, Cylinder, Line, Plane, Pos, Rot, Wire, sweep

    tube = K.key_tube()
    tube = Pos(AXIS[0], HUB_Y[0], AXIS[1]) * Rot(-90, 0, 0) * Pos(0, 0, -tube.bounding_box().min.Z) * tube
    hub = Pos(AXIS[0], sum(HUB_Y) / 2, AXIS[1]) * Rot(90, 0, 0) * Cylinder(2.5, HUB_Y[1] - HUB_Y[0])
    c, u = lever_ball()
    end = c - B.BALL_H * u  # 玉の切り口の面
    (x, y), z = FINGER_J, FINGER_Z
    line = Line((x, y + FINGER_L, z), (x, y, z))
    path = Wire([line, bspline([*ROD_PTS, end - ROD_END * u, end])])
    face = Pos(x, 0, z) * Rot(0, -pose(0.0)[0], 0) * Pos(-x, 0, -z)  # 指板だけ、直線のまわりに回す
    rod = sweep(Plane(origin=path.position_at(0), z_dir=path.tangent_at(0)) * Circle(ROD_D / 2), path=path) - hub - face * L4.tip_cut(path)
    return {"lever4_key_tube": tube, "lever4": rod, "lever4_finger_plate": face * L4.finger_plate(Wire([line]))[0]}


@part("milano_link_bar")
def bar():
    """横の連絡棒: V4 の側の玉が原点、V5 の側が (−SPAN, 0, 0)、レバーの玉は途中。3 つの外輪は平行(Z に垂直)で、首を振る角度の真ん中の姿勢。"""
    import bearing as B
    from build123d import Box, Circle, FilletPolyline, Plane, Pos, Rot, Wire, sweep

    k = seesaw()
    b = math.radians((k["b0"] + k["b1"]) / 2)
    dy, dz = -DIP * math.sin(b), -DIP * math.cos(b)
    ring = B.outer() & Box(20, 2 * RING_ROD, 20)
    left, right = Rot(0, 0, 90) * ring, Rot(0, 0, -90) * ring  # 軸が −X、+X へ出る
    xl = lever_ball()[0][0] - arm("valve4")[0]
    e = RING_ROD - 2.0  # 丸棒は、外輪の軸の中から始める

    def rod(*pts):
        path = Wire(FilletPolyline(*pts, radius=BEND_R).edges())
        return sweep(Plane(origin=path.position_at(0), z_dir=path.tangent_at(0)) * Circle(BAR_D / 2), path=path)

    x0, x1 = BEND_X
    out = left.fuse(Pos(-SPAN, 0, 0) * right, Pos(xl, dy, dz) * left, Pos(xl, dy, dz) * right)
    out = out.fuse(rod((-e, 0, 0), (-x0, 0, 0), (-x1, dy, dz), (xl + e, dy, dz)), rod((xl - e, dy, dz), (-SPAN + x1, dy, dz), (-SPAN + x0, 0, 0), (-SPAN + e, 0, 0)))
    for q in ((0, 0, 0), (-SPAN, 0, 0), (xl, dy, dz)):
        out -= Pos(*q) * B.bearing()
    return out


def parts(s=0.0):
    """{名前: 形}: リンクとレバーの全部。s: 回転子が離した状態から回った角度(0 = 離した状態、90 = 押した状態)。"""
    import bearing as B
    from build123d import Pos, Rot

    z, (t, b), k = ball_z(), pose(s), seesaw()
    out = {f"valve4_{n}": Pos(*XY["valve4"], 0) * q for n, q in W.stoppers().items()}
    for v, (x, y) in XY.items():
        out[f"{v}_revolver"] = Pos(x, y, 0) * Rot(0, 0, s) * W.revolver(v)
        out[f"lever_link_{v}_ball"] = Pos(*arm(v, s), z) * B.bearing()
    at = Pos(AXIS[0], 0, AXIS[1]) * Rot(0, pose(0.0)[0] - t, 0) * Pos(-AXIS[0], 0, -AXIS[1])
    out |= {"lever4_holder": holder()} | {n: at * q for n, q in lever().items()}
    out["lever_link_lever4_ball"] = Pos(*lever_ball(s)[0]) * Rot(0, -t, 0) * B.bearing()
    out["lever_link_bar"] = Pos(*arm("valve4", s), z) * Rot((k["b0"] + k["b1"]) / 2 - b, 0, 0) * bar()
    return out
