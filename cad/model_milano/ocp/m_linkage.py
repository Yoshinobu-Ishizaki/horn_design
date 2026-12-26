"""V4・V5 を同じ向きに 90° 回すリンクと、第 4 レバー(親指。2026-12-26 ユーザー指示)。

- レバーを押すと F 管、離すと B♭ 管。レバー —連絡棒— V4 の回転子の足、90° 隣の足 —X 方向の連絡棒— V5 の回転子の足。
- 横の連絡棒は、両端の足が平行のまま動く(平行リンク)ので、いつも X に平行で、V5 は V4 と同じ角度だけ回る。
- レバーの足は +X 側を −45° から +45° へ(ほぼ +Y へ)、横の棒の足は −Y 側を 225° から 315° へ(ほぼ X へ)動く。90° ずらすと、どちらの棒も足をよく回せる。
- 「離すと F、押すと B♭」(open F)にするときは、V4・V5 とも、回転子を外してローターを 90° 回し、戻すだけ(軸のカットは 4 面。通路が 2 本なので 180° で同じ)。リンクも回る向きも変えない(2026-12-27 ユーザー案)。
- ストッパーは V4 だけ。V5 は連絡棒で止まる。
- V4・V5 は回転子の側が −Z なので、リンクは −Z 側を通る。玉の中心は、レバーの棒が Z −6、横の棒はその手前の段で Z −10.5(wing_valve.BAR_UP)。横の棒は両端を斜めにし、真ん中を −Y へ 8 下げて(DIP。y 18〜20.6)、第 1〜3 レバー(m_levers)から離す(2026-12-27 ユーザー指示)。
- レバーの軸は (35, 42)。ホルダは、レバー支持台を第 1〜3 レバーのホルダと反対側(+Z)から挟む板と、右端の U 型(+Y へ開く。直角だけの形)。2 か所のねじで共締めするので、ねじのまわりに回らない(2026-12-27 ユーザー指示)。
- レバーは指板から玉まで 1 本の丸棒。a103 と同じく弧の外側に鍵管が付き、弧の内側が親指の入る所になる。V4 のケースの手前(−Z)へ下りて玉へ(同日)。
- 指板を +Y へ上げると軸から遠くなって送りが増えるので、V4 のレバーの足だけ半径 7 にした(wing_valve.LEVER_R)。
- 部品は共通のもの(cad/rotor の回転子・ゴム・ストッパー、cad/lever_bearing のベアリング、cad/lever の鍵管・第 4 指板)。レバーの棒とホルダだけ、この形に合わせて作る。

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
from shape_cache import part  # noqa: E402

XY = {"valve4": (55.0, 35.0), "valve5": (-55.0, 35.0)}  # 単弁の軸(model_milano.WING_XY と同じ)
TURN = 90.0  # 押すと、ストッパーのゴムからゴムまで反時計回りに回る
PIVOT = (35.0, 42.0)  # レバーの軸(Z に平行)。+Z から見て右下へ寄せるほど、親指の送りが増える
BALL_B = (68.0, 53.0)  # レバー側の玉の中心(離した状態)
HUB_Z = (21.5, 39.5)  # 鍵管(長さ 18)の範囲。下の端は、ホルダの板の上の面
STRAP_X, STRAP_W = -21.5, 8.0  # ホルダの板: レバー支持台 2 つ(幅 8、x ±17.5)の +Z の面に沿う部分の左端の x、幅
CLEAR_BB = (37.3, 34.3)  # V4 の B♭ の枝管(x 38.6 から、y 33.3 まで)を逃がす切り欠き: これより +X・−Y を取る
LUG_T, LUG_R, PIN_D = 3.0, 4.0, 3.0  # ホルダ: 板の厚さ、先の丸み(幅 8)、軸の孔
ROD_D = 4.0  # レバーの丸棒
FINGER_Z, FINGER_DEG = 36.0, 64.0  # 指板の高さと、離した状態の向き
FINGER_J = (39.58, 54.87)  # 指板の直線の根元。指板は 1 離れて長さ 25、中央は (45.5, 67)
BOSS_D = 5.0  # 玉を載せる突起
FINGER_L = 18.0  # 指板の直線の長さ
# レバーの棒の曲がる部分: 3 次 B スプライン(節は等間隔)の制御点。指板の直線の根元から、a103 と同じく鍵管を弧の外側(左下)に付けて回り、
# V4 のケースの手前(−Z)へ下りながら玉の下へ。曲げのエネルギー ∫κ² ds が小さく、V4 のケース・回転子・ホルダ・親指(φ20)に当たらない形を数値で探した。最小の曲げ半径 8.3
ROD_PTS = [(39.58, 54.87, 36.0), (37.29, 50.16, 36.0), (35.84, 44.49, 30.87), (40.79, 43.64, 22.75), (44.15, 52.3, 16.71),
           (54.42, 53.05, 3.59), (63.79, 52.64, 0.04), (67.36, 52.94, 0.0), (68.0, 53.0, 0.0)]
DIP, SLOPE, BEND_R = 8.0, 30.0, 10.0  # 横の棒: 真ん中を −Y へ下げる量、両端の傾き(度)、曲げ半径


def _d(deg):
    a = math.radians(deg)
    return np.array([math.cos(a), math.sin(a)])


def ball_z():
    """玉の中心の Z(反転した植込の回転子の足の先)。"""
    import bearing as B
    import revolver as RV

    return 2 * W.Z - (RV.Z1 + RV.PIN_RAISE + B.BALL_H)


def arm(v, name, s=0.0):
    """植込 v の足 name(wing_valve.ARMS)の中心(x, y)。s: 回転子が B♭ の状態から回った角度。"""
    import revolver as RV

    return np.array(XY[v]) + (W.LEVER_R if name == "lever" else RV.PIN_DIST) * _d(W.ARM_REST + W.ARMS[name] + s)


def lever_turn(s=TURN):
    """回転子が s のときの、レバーの回転(度)。連絡棒の長さが変わらない角度。"""
    from scipy.optimize import brentq

    p, b = np.array(PIVOT), np.array(BALL_B) - PIVOT
    length = np.linalg.norm(arm("valve4", "lever") - BALL_B)

    def off(t):
        c, k = _d(t)
        return np.linalg.norm(p + [c * b[0] - k * b[1], k * b[0] + c * b[1]] - arm("valve4", "lever", s)) - length

    return 0.0 if s == 0 else brentq(off, 1e-6, 60.0)


@part("milano_lever4_holder")
def holder():
    """ホルダ(直角だけの形): レバー支持台を、第 1〜3 レバーのホルダと反対側(+Z)から挟む板と、その右端に +Y へ開いて立つ U 型。

    板は 2 か所のねじで共締めする。U 型の下の足は板の続き、底の板は板の −Y の縁から +Z へ。軸の孔 φ3。"""
    from build123d import Align, Box, Cylinder, Pos

    lo, mid = (Align.MIN, Align.MIN, Align.MIN), (Align.CENTER, Align.CENTER, Align.MIN)
    seats = [m_levers.base_hole(p) for p in m_levers.BASE_JOINTS.values()]
    (x, y), z0, z1 = PIVOT, HUB_Z[0] - LUG_T, HUB_Z[1]
    y0, x0 = seats[0][1] - STRAP_W / 2, x - LUG_R
    s = Pos(STRAP_X, y0, z0) * Box(x + LUG_R - STRAP_X, STRAP_W, LUG_T, align=lo)
    s += Pos(x0, y0, z0) * Box(2 * LUG_R, LUG_T, z1 + LUG_T - z0, align=lo)
    for z in (z0, z1):
        s += Pos(x0, y0, z) * Box(2 * LUG_R, y - y0, LUG_T, align=lo) + Pos(x, y, z) * Cylinder(LUG_R, LUG_T, align=mid)
    for sx, sy, _ in seats:
        s -= Pos(sx, sy, 0) * Cylinder(4.5 / 2, 100, align=mid)
    s -= Pos(CLEAR_BB[0], CLEAR_BB[1] - 20, HUB_Z[0]) * Box(20, 20, 50, align=lo)
    return s - Pos(x, y, 0) * Cylinder(PIN_D / 2, 100, align=mid)


def rod_edge():
    """ROD_PTS の B スプライン。"""
    from build123d import Edge
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge
    from OCP.collections import Array1_double, Array1_gp_Pnt, Array1_int
    from OCP.Geom import Geom_BSplineCurve
    from OCP.gp import gp_Pnt

    n, m = len(ROD_PTS), len(ROD_PTS) - 2
    poles, knots, mults = Array1_gp_Pnt(1, n), Array1_double(1, m), Array1_int(1, m)
    for i, q in enumerate(ROD_PTS):
        poles.SetValue(i + 1, gp_Pnt(*q))
    for i in range(m):
        knots.SetValue(i + 1, i / (m - 1))
        mults.SetValue(i + 1, 4 if i in (0, m - 1) else 1)
    return Edge(BRepBuilderAPI_MakeEdge(Geom_BSplineCurve(poles, knots, mults, 3)).Edge())


@part("milano_lever4")
def lever():
    """{名前: 形}: 離した状態の第 4 レバー。指板の先から玉の下まで 1 本の丸棒で、鍵管は曲がりの外側に付ける。玉は棒の先の突起に載せる。"""
    import bearing as B
    import key_tube as K
    import lever4 as L4
    from build123d import Align, Circle, Cylinder, Line, Plane, Pos, Wire, sweep

    al = (Align.CENTER, Align.CENTER, Align.MIN)
    tube = K.key_tube()
    tube = Pos(*PIVOT, HUB_Z[0] - tube.bounding_box().min.Z) * tube
    root = np.array(FINGER_J)
    line = Line((*(root + FINGER_L * _d(FINGER_DEG)), FINGER_Z), (*root, FINGER_Z))
    path = Wire([line, rod_edge()])
    rod = sweep(Plane(origin=path.position_at(0), z_dir=path.tangent_at(0)) * Circle(ROD_D / 2), path=path)
    end = ball_z() + B.BALL_H  # 玉の +Z のカットの面
    x, y, z = ROD_PTS[-1]
    rod = rod - Pos(*PIVOT, HUB_Z[0]) * Cylinder(2.5, HUB_Z[1] - HUB_Z[0], align=al) - L4.tip_cut(path)
    rod += Pos(x, y, end) * Cylinder(BOSS_D / 2, z + BOSS_D / 2 - end, align=al)
    return {"lever4_key_tube": tube, "lever4": rod, "lever4_finger_plate": L4.finger_plate(Wire([line]))[0]}


@part("milano_link_bar")
def bar(length, dip=0.0):
    """2 つの玉をつなぐ棒: 原点と (0, length) に外輪。軸(片側 12)が当たる長さなら真ん中で切って突き合わせ、長ければ間を φ3 の棒でつなぐ。

    dip: 両端を SLOPE 傾けて、真ん中を −X へ dip 平行にずらす(\\____/ の形)。"""
    import bearing as B
    from bearing_on_valve2 import LINK_D
    from build123d import Align, Box, Circle, Cylinder, FilletPolyline, Plane, Pos, Rot, Wire, sweep

    half = B.outer() & Box(20, 2 * min(B.ROD_END, length / 2), 20)
    if dip:
        k, c = math.sin(math.radians(SLOPE)), math.cos(math.radians(SLOPE))
        e, y = B.ROD_END, dip * c / k
        pts = [(-e * k, e * c, 0), (-dip, y, 0), (-dip, length - y, 0), (-e * k, length - e * c, 0)]
        path = Wire(FilletPolyline(*pts, radius=BEND_R).edges())
        rod = sweep(Plane(origin=path.position_at(0), z_dir=path.tangent_at(0)) * Circle(LINK_D / 2), path=path)
        return (Rot(0, 0, SLOPE) * half).fuse(Pos(0, length, 0) * Rot(0, 0, 180 - SLOPE) * half, rod)
    out = [half, Pos(0, length, 0) * Rot(0, 0, 180) * half]
    gap = length - 2 * B.ROD_END
    if gap > 0:
        out.append(Pos(0, B.ROD_END, 0) * Rot(-90, 0, 0) * Cylinder(LINK_D / 2, gap, align=(Align.CENTER, Align.CENTER, Align.MIN)))
    return out[0].fuse(*out[1:])


def parts(s=0.0):
    """{名前: 形}: リンクとレバーの全部。s: 回転子が B♭ の状態から回った角度(0 = 離した状態、90 = 押した状態)。"""
    import bearing as B
    from build123d import Pos, Rot

    z = ball_z()
    out = {f"valve4_{n}": Pos(*XY["valve4"], 0) * k for n, k in W.stoppers().items()}
    for v, (x, y) in XY.items():
        out[f"{v}_revolver"] = Pos(x, y, 0) * Rot(0, 0, s) * W.revolver(v)
    t = lever_turn(s)
    at = Pos(*PIVOT, 0) * Rot(0, 0, t) * Pos(-PIVOT[0], -PIVOT[1], 0)
    out |= {"lever4_holder": holder()} | {n: at * k for n, k in lever().items()}
    b = tuple((at * Pos(*BALL_B, z)).position)[:2]

    def join(name, p, q, z, dip=0.0):
        p, q = np.array(p), np.array(q)
        d = q - p
        out[f"{name}_ball_1"], out[f"{name}_ball_2"] = Pos(*p, z) * B.bearing(), Pos(*q, z) * B.bearing()
        out[f"{name}_bar"] = Pos(*p, z) * Rot(0, 0, math.degrees(math.atan2(d[1], d[0])) - 90.0) * bar(round(float(np.hypot(*d)), 6), dip)

    join("lever_link_v4", arm("valve4", "lever", s), b, z)
    join("lever_link_v5", arm("valve4", "bar", s), arm("valve5", "bar", s), z - W.BAR_UP, DIP)
    return out
