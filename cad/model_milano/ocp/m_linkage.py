"""V4・V5 を同じ向きに 90° 回すリンクと、第 4 レバー(親指。2026-12-26 ユーザー指示)。

- レバーを押すと F 管、離すと B♭ 管。レバー —連絡棒— V4 の回転子の足、90° 隣の足 —X 方向の連絡棒— V5 の回転子の足。
- 横の連絡棒は、両端の足が平行のまま動く(平行リンク)ので、いつも X に平行で、V5 は V4 と同じ角度だけ回る。
- レバーの足は +X 側を −45° から +45° へ(ほぼ +Y へ)、横の棒の足は −Y 側を 225° から 315° へ(ほぼ X へ)動く。90° ずらすと、どちらの棒も足をよく回せる。
- 「離すと F、押すと B♭」(open F)にするときは、V4・V5 とも、回転子を外してローターを 90° 回し、戻すだけ(軸のカットは 4 面。通路が 2 本なので 180° で同じ)。リンクも回る向きも変えない(2026-12-27 ユーザー案)。
- ストッパーは V4 だけ。V5 は連絡棒で止まる。
- V4・V5 は回転子の側が −Z なので、リンクは −Z 側を通る。玉の中心は、レバーの棒が Z −6、横の棒はその手前の段で Z −10.5(wing_valve.BAR_UP)。横の棒は両端を斜めにし、真ん中を −Y へ 8 下げて(DIP。y 18〜20.6)、第 1〜3 レバー(m_levers)から離す(2026-12-27 ユーザー指示)。
- レバーの軸は (32, 48)。ホルダは「コ」の字の板で、第 1〜3 レバーのホルダ(lever_holder)の +X の端の +Y の面に付ける。V4 のケースには何も付けない。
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

import wing_valve as W  # noqa: E402
from shape_cache import part  # noqa: E402

XY = {"valve4": (55.0, 35.0), "valve5": (-55.0, 35.0)}  # 単弁の軸(model_milano.WING_XY と同じ)
TURN = 90.0  # 押すと、ストッパーのゴムからゴムまで反時計回りに回る
PIVOT = (32.0, 48.0)  # レバーの軸(Z に平行)。第 1 レバーの腕(x 26 まで)のすぐ横。玉から遠いほど、レバーの回る角度が小さい
BALL_B = (66.0, 55.0)  # レバー側の玉の中心(離した状態)
HUB_Z = (23.5, 41.5)  # 鍵管(長さ 18)の範囲
BASE_Y, BASE_Z = 37.3, 5.5  # ホルダの背の板: 第 1〜3 レバーのホルダ(Z 0.5〜15.5)の +Y の面と、下の端
LUG_T, LUG_R, PIN_D = 3.0, 4.0, 3.0  # ホルダ: 板の厚さ、先の丸み(幅 8)、軸の孔
ROD_D = 4.0  # レバーの丸棒
FINGER_Z, FINGER_DEG = 38.0, 58.0  # 指板の棒の高さと、離した状態の向き
FINGER_R = (5.0, 23.0)  # 指板の棒: 指板の側の始まりと先端(軸から)。指板は始まりから 1 離れて長さ 25、中央は 18.5
ARM_Z, ARM_OUT = 28.0, 30.0  # 玉へ向かう棒: 鍵管を出る高さと向き。V4 のケースの外側を回る
DIP, SLOPE, BEND_R = 8.0, 30.0, 10.0  # 横の棒: 真ん中を −Y へ下げる量、両端の傾き(度)、曲げ半径
ARM_END = 5.0  # 玉の手前の、Z に平行な直線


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

    return np.array(XY[v]) + RV.PIN_DIST * _d(W.ARM_REST + W.ARMS[name] + s)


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
    """ホルダ: 背の板と、鍵管の両端の耳 2 枚の「コ」の字。背の板の下の端を、第 1〜3 レバーのホルダの +Y の面にろう付けする。軸の孔 φ3。"""
    from build123d import Align, Box, Cylinder, Pos

    al = (Align.CENTER, Align.MIN, Align.MIN)
    (x, y), top = PIVOT, HUB_Z[1] + LUG_T
    s = Pos(x, BASE_Y, BASE_Z) * Box(2 * LUG_R, LUG_T, top - BASE_Z, align=al)
    for z in (HUB_Z[0] - LUG_T, HUB_Z[1]):
        s += Pos(x, BASE_Y, z) * Box(2 * LUG_R, y - BASE_Y, LUG_T, align=al)
        s += Pos(x, y, z) * Cylinder(LUG_R, LUG_T, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return s - Pos(x, y, 0) * Cylinder(PIN_D / 2, 100, align=(Align.CENTER, Align.CENTER, Align.MIN))


@part("milano_lever4")
def lever():
    """{名前: 形}: 離した状態の第 4 レバー。鍵管に、指板の棒と、玉へ向かう棒をろう付けした形。"""
    import bearing as B
    import key_tube as K
    import lever4 as L4
    from build123d import Align, Circle, Cylinder, Line, Plane, Pos, Spline, Wire, sweep

    al = (Align.CENTER, Align.CENTER, Align.MIN)
    hub = Pos(*PIVOT, HUB_Z[0]) * Cylinder(2.5, HUB_Z[1] - HUB_Z[0], align=al)
    tube = K.key_tube()
    tube = Pos(*PIVOT, HUB_Z[0] - tube.bounding_box().min.Z) * tube

    def rod(path):
        return sweep(Plane(origin=path.position_at(0), z_dir=path.tangent_at(0)) * Circle(ROD_D / 2), path=path) - hub

    u = _d(FINGER_DEG)
    at = lambda r: (*(np.array(PIVOT) + r * u), FINGER_Z)  # noqa: E731
    end = ball_z() + B.BALL_H  # 玉の +Z のカットの面
    top = (*BALL_B, end + ARM_END)
    curve = Spline((*PIVOT, ARM_Z), top, tangents=[(*_d(ARM_OUT), 0), (0, 0, -1)], tangent_scalars=[1.0, 1.0])
    return {"lever4_key_tube": tube, "lever4_finger_rod": rod(Wire([Line(at(FINGER_R[1]), at(0))])),
            "lever4_arm": rod(Wire([curve, Line(top, (*BALL_B, end))])),
            "lever4_finger_plate": L4.finger_plate(Wire([Line(at(FINGER_R[1]), at(FINGER_R[0]))]))[0]}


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
