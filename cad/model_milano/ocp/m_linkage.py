"""V4・V5 を同じ向きに 90° 回すリンクと、第 4 レバー(親指。2026-12-26 ユーザー指示)。

- レバーを押すと F 管、離すと B♭ 管。レバー —短い連絡棒— V4 の回転子の足 1、足 2 —X 方向の連絡棒— V5 の回転子の足 2。
- 足 1・足 2 は軸をはさんで反対。横の連絡棒は、両端の足が平行のまま動く(平行リンク)ので、いつも X に平行で、V5 は V4 と同じ角度だけ回る。
- ストッパーは V4 だけ。V5 は連絡棒で止まる。
- V4・V5 は回転子の側が −Z なので、リンクは −Z 側(玉の中心 Z −3.5)を通る。そこは第 1〜3 の指(Dahlia の指板は x ±28.5、y 31〜80、z 1.6〜12.3)の
  手前なので、横の連絡棒は足 2(−Y 側、y 26〜30.5)につないで指板の根元より −Y を通し、レバーは指板の右(x > 30)に置く。
- 部品は共通のもの(cad/rotor の回転子・ゴム・ストッパー、cad/lever_bearing のベアリング、cad/lever の鍵管・第 4 指板)。レバーの棒と支持台だけ、この形に合わせて作る。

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
ARM = W.ARM_REST  # 離した状態の足 1 の角度。足 2 は + 180°
PIVOT = (32.0, 28.0)  # レバーの軸(Z に平行)。V1・V4 のケース、V4 の B♭ の枝管、第 1 レバーの間
BALL_B = (45.5, 50.5)  # レバー側の玉の中心(離した状態)。V4 のケースと、人差し指の板(x 28.5)の両方から離す
HUB_Z = (23.5, 41.5)  # 鍵管(長さ 18)の範囲
LUG_T, LUG_R, PIN_D = 3.0, 4.0, 3.0  # 支持台: 板の厚さ、先の丸み(幅 8)、軸の孔
ROD_D = 4.0  # レバーの丸棒
FINGER_Z, FINGER_DEG = 38.0, 70.0  # 指板の棒の高さと、離した状態の向き
FINGER_R = (20.0, 38.0)  # 指板の棒: 指板の側の始まりと先端(軸から)。指板は始まりから 1 離れて長さ 25
ARM_Z, ARM_OUT = 27.0, 100.0  # 玉へ向かう棒: 鍵管を出る高さと向き。V4 のケースをよけて少し左へ出る
ARM_END = 5.0  # 玉の手前の、Z に平行な直線


def _d(deg):
    a = math.radians(deg)
    return np.array([math.cos(a), math.sin(a)])


def ball_z():
    """玉の中心の Z(反転した植込の回転子の足の先)。"""
    import bearing as B
    import revolver as RV

    return 2 * W.Z - (RV.Z1 + RV.PIN_RAISE + B.BALL_H)


def arm(v, n, s=0.0):
    """植込 v の足 n(1・2)の中心(x, y)。s: 回転子が離した状態から回った角度。"""
    import revolver as RV

    return np.array(XY[v]) + RV.PIN_DIST * _d(ARM + s + 180.0 * (n - 1))


def lever_turn(s=TURN):
    """回転子が s 回ったときの、レバーの回転(度)。連絡棒の長さが変わらない角度。"""
    from scipy.optimize import brentq

    p, b = np.array(PIVOT), np.array(BALL_B) - PIVOT
    length = np.linalg.norm(arm("valve4", 1) - BALL_B)

    def off(t):
        c, k = _d(t)
        return np.linalg.norm(p + [c * b[0] - k * b[1], k * b[0] + c * b[1]] - arm("valve4", 1, s)) - length

    return 0.0 if s == 0 else brentq(off, 1e-6, 50.0)


@part("milano_lever4_support")
def support():
    """支持台: V4 のケースにろう付けする 2 枚の板(鍵管の両端)。軸の孔 φ3。"""
    from build123d import Align, Box, Cylinder, Pos, Rot

    al = (Align.CENTER, Align.CENTER, Align.MIN)
    d = np.array(XY["valve4"]) - PIVOT
    out = None
    for z in (HUB_Z[0] - LUG_T, HUB_Z[1]):
        s = Pos(0, 0, z) * (Cylinder(LUG_R, LUG_T, align=al) + Box(float(np.hypot(*d)), 2 * LUG_R, LUG_T, align=(Align.MIN, Align.CENTER, Align.MIN)))
        s = Pos(*PIVOT, 0) * Rot(0, 0, math.degrees(math.atan2(d[1], d[0]))) * s
        s = s - Pos(*XY["valve4"], 0) * Cylinder(15.0, 100, align=al) - Pos(*PIVOT, 0) * Cylinder(PIN_D / 2, 100, align=al)
        out = s if out is None else out + s
    return out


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
def bar(length):
    """2 つの玉をつなぐ棒: 原点と (0, length) に外輪。軸(片側 12)が当たる長さなら真ん中で切って突き合わせ、長ければ間を φ3 の棒でつなぐ。"""
    import bearing as B
    from bearing_on_valve2 import LINK_D
    from build123d import Align, Box, Cylinder, Pos, Rot

    half = B.outer() & Box(20, 2 * min(B.ROD_END, length / 2), 20)
    out = [half, Pos(0, length, 0) * Rot(0, 0, 180) * half]
    gap = length - 2 * B.ROD_END
    if gap > 0:
        out.append(Pos(0, B.ROD_END, 0) * Rot(-90, 0, 0) * Cylinder(LINK_D / 2, gap, align=(Align.CENTER, Align.CENTER, Align.MIN)))
    return out[0].fuse(*out[1:])


def parts(s=0.0):
    """{名前: 形}: リンクとレバーの全部。s: 回転子が離した状態から回った角度(0 = B♭、90 = F)。"""
    import bearing as B
    from build123d import Pos, Rot

    z = ball_z()
    out = {f"valve4_{n}": Pos(*XY["valve4"], 0) * k for n, k in W.stoppers().items()}
    for v, (x, y) in XY.items():
        out[f"{v}_revolver"] = Pos(x, y, 0) * Rot(0, 0, s) * W.revolver(v)
    t = lever_turn(s)
    at = Pos(*PIVOT, 0) * Rot(0, 0, t) * Pos(-PIVOT[0], -PIVOT[1], 0)
    out |= {"lever4_support": support()} | {n: at * k for n, k in lever().items()}
    b = tuple((at * Pos(*BALL_B, z)).position)[:2]

    def join(name, p, q):
        p, q = np.array(p), np.array(q)
        d = q - p
        out[f"{name}_ball_1"], out[f"{name}_ball_2"] = Pos(*p, z) * B.bearing(), Pos(*q, z) * B.bearing()
        out[f"{name}_bar"] = Pos(*p, z) * Rot(0, 0, math.degrees(math.atan2(d[1], d[0])) - 90.0) * bar(round(float(np.hypot(*d)), 6))

    join("lever_link_v4", arm("valve4", 1, s), b)
    join("lever_link_v5", arm("valve4", 2, s), arm("valve5", 2, s))
    return out
