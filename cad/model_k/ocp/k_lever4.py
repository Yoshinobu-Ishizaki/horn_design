"""model_k の第 4 レバー(横に長い L 字型。2026-12-25 ユーザー指示)。

- 鍵管の軸は Z 向き、中心は PIVOT(x = 35 はユーザー指示)。親指側の腕は +Y へ、長い腕は −X へ延び、第 1〜3 レバーの腕と植込の間を通って、
  第 4 の軸の x の +Y 側で立ち上がり、レバー側の玉(BALL_XY)を載せる。連絡棒はおおまかに Y 方向。親指で −X へ押すと長い腕の先が −Y へ動き、
  第 4 の回転子を時計回りに 90° 回す(B♭ → F)。
- 芯線: 指板の直線 → 鍵管(φ5)の外面に外から接する円弧(R 12、lever4 と同じつなぎ方)→ 長い直線 → R BEND_R で真上へ → 玉の座。φ4 の丸棒。
- 指板は model202611 の第 4 レバーと同じ形(lever4.finger_plate)。中央 PLATE_C は、第 1 レバーの指板から見て model202611 とほぼ同じ所。
- 回転子・ストッパー・キャップは第 2・3 植込と同じ形・同じ向きで、第 4 の軸へ平行移動する。ローターは k_rotor4(軸のカットを同じ向きにそろえてある)。
- ホルダは、第 1 植込のケースの胴から +Y へ、45° と 135° の枝管の間に直接立てる(2026-12-26 ユーザー指示)。足 2 枚は枝管のない高さ
  (1 階と 2 階の枝管の間、2 階の枝管とフランジの間)に置き、枝管の間を通る細い板でつなぐ。
"""

from __future__ import annotations

import math

import k_levers as KL  # 共通のモジュールの値(回転子の高さなど)もここで決まる
import numpy as np
from shape_cache import part

PIVOT = (35.0, 18.5)  # 鍵管の軸の XY。y は指板のストロークが約 7 になる値(2026-12-26 ユーザー指示「7mm ぐらいなのを許容」。26 だと 5.9)
Z = 40.0  # 指板・鍵管・長い腕の芯線の高さ(model202611 と同じ)
BALL_XY = (-70.0, 45.0)  # レバー側の玉の中心。x は第 4 の軸(ユーザー指示)、y は連絡棒が短すぎない所
PLATE_C = (46.66, 67.06)  # 指板の中央の、丸棒の芯線上の点
ARC_R, BEND_R = 12.0, 8.0
TURN = -90.0  # 押し切ったときの回転子の回転(+Z から見て時計回り)
KEY_OD, KEY_ID = 5.0, 3.0
LEG_Z = (24.0, 44.0)  # ホルダの足の下の面の z。枝管の外面は z 10.6〜23.4 と 27.6〜40.4、フランジは z 48 から
LEG_T, LEG_W, WEB_W, WEB_Y = 3.0, 8.0, 5.0, 15.0  # 足の厚さ・幅、足をつなぐ板の幅と +Y の面(枝管の間の空きは y 13 で ±3.9)
CASE_R = 13.0  # ケースの胴の外半径


def ball_a():
    """回転子側の玉の中心(静止)。第 2・3 植込と同じ、軸から見て (+X, +Y) の 45°。"""
    import bearing as BR
    import model_k as K
    import revolver as RV

    f = RV.FOOT_DIST / math.sqrt(2)
    return np.array([K.V4_X + f, K.V4_Y + f, RV.Z1 + RV.PIN_RAISE + BR.BALL_H])


def ball_b():
    return np.array([*BALL_XY, ball_a()[2]])


def _tangent(c, q, side):
    """円(中心 c、半径 ARC_R)への、外の点 q からの接線の接点。side: q から見て円の中心のどちら側か(±1)。"""
    d = np.asarray(q, float) - c
    a = math.atan2(d[1], d[0]) + side * math.acos(ARC_R / float(np.hypot(*d)))
    return c + ARC_R * np.array([math.cos(a), math.sin(a)])


def path_xy():
    """平面図の点: (指板の中央の向き d, 親指側の接点, 円弧の真ん中 = 鍵管の側, 長い腕の側の接点)。円弧の中心は 2 本の腕の二等分線の上。"""
    p, c, b = (np.asarray(v, float) for v in (PIVOT, PLATE_C, BALL_XY))
    u = (c - p) / np.linalg.norm(c - p) + (b - p) / np.linalg.norm(b - p)
    u /= np.linalg.norm(u)
    o = p + (ARC_R + KEY_OD / 2) * u
    t1, t2 = _tangent(o, c, -1), _tangent(o, b, 1)
    return (c - t1) / np.linalg.norm(c - t1), t1, o - ARC_R * u, t2


def centerline():
    """(芯線の Wire: 先端 → 玉の座, 指板の直線の Wire)。"""
    import bearing as BR
    import lever4 as L4
    from build123d import Line, ThreePointArc, Vector, Wire

    d, t1, mid, t2 = path_xy()
    V = lambda q, z=Z: Vector(float(q[0]), float(q[1]), z)  # noqa: E731
    c, b = np.asarray(PLATE_C, float), np.asarray(BALL_XY, float)
    j = c - (L4.FP_GAP + L4.FP_L / 2) * d  # lever4.finger_plate は、直線の終わり j から FP_GAP の所に指板を置く
    tip = j + L4.LINE_L * d
    e = (b - t2) / np.linalg.norm(b - t2)
    s = BEND_R * (1 - math.sqrt(0.5))
    top = float(ball_b()[2]) - BR.BALL_H
    path = Wire([Line(V(tip), V(t1)), ThreePointArc(V(t1), V(mid), V(t2)), Line(V(t2), V(b - BEND_R * e)),
                 ThreePointArc(V(b - BEND_R * e), V(b - s * e, Z + s), V(b, Z + BEND_R)), Line(V(b, Z + BEND_R), V(b, top))])
    return path, Wire([Line(V(tip), V(j))])


@part("k_lever4")
def lever():
    """{名前: 形}: 第 4 レバーの丸棒・指板・鍵管(静止)。"""
    import lever4 as L4
    from build123d import Circle, Cylinder, Plane, Pos, Transition, sweep

    path, line = centerline()
    rod = sweep(Plane(origin=path.position_at(0), z_dir=path.tangent_at(0)) * Circle(L4.ROD_D / 2), path=path, transition=Transition.RIGHT)
    rod = rod - Pos(*PIVOT, Z) * Cylinder(KEY_OD / 2, 100) - L4.tip_cut(path)
    return {"lever4": rod.solids()[0] if len(rod.solids()) == 1 else rod, "lever4_finger_plate": L4.finger_plate(line)[0],
            "lever4_key_tube": Pos(*PIVOT, (LEG_Z[0] + LEG_T + LEG_Z[1]) / 2) * (Cylinder(KEY_OD / 2, key_len()) - Cylinder(KEY_ID / 2, key_len()))}


def key_len():
    """鍵管の長さ = 2 枚の足の間。"""
    return LEG_Z[1] - LEG_Z[0] - LEG_T


@part("k_lever4_holder")
def holder():
    """第 4 レバーホルダ: ケースの胴の外面から立つ足 2 枚(先は鍵管の軸を中心に R LEG_W/2、軸の孔 φ3)と、それをつなぐ板。"""
    from build123d import Align, Box, Cylinder, Pos

    x, y = PIVOT
    lo = (Align.CENTER, Align.MIN, Align.MIN)
    al = (Align.CENTER, Align.CENTER, Align.MIN)
    out = Pos(x, 0, LEG_Z[0]) * Box(WEB_W, WEB_Y, LEG_Z[1] - LEG_Z[0] + LEG_T, align=lo)
    for z in LEG_Z:
        out += Pos(x, 0, z) * Box(LEG_W, y, LEG_T, align=lo) + Pos(x, y, z) * Cylinder(LEG_W / 2, LEG_T, align=al)
    out = out - Pos(x, 0, 0) * Cylinder(CASE_R, 200) - Pos(x, y, 0) * Cylinder(KEY_ID / 2, 200)  # 第 1 植込の軸は (35, 0)
    return out.solids()[0] if len(out.solids()) == 1 else out


@part("k_rotor_parts4")
def valve_parts():
    """{名前: 形}: 第 4 の中ブタ・バルブキャップ・ストッパーゴム・ストッパー・回転子(静止)。第 2 植込の部品の平行移動。"""
    import model_k as K
    from build123d import Pos

    m = Pos(K.V4_X, K.V4_Y, 0)  # 第 2 植込は原点
    return {n.replace("valve2", "valve4"): m * sh for n, sh in KL.rotors().items() if n.startswith("valve2_") and n != "valve2_rotor"}


def _rot(p, c, deg):
    a = math.radians(deg)
    d = np.asarray(p, float)[:2] - np.asarray(c, float)
    return np.array([c[0] + d[0] * math.cos(a) - d[1] * math.sin(a), c[1] + d[0] * math.sin(a) + d[1] * math.cos(a), p[2]])


def lever_turn(turn):
    """回転子を turn 度回したときの、レバーの回転角(度)。連絡棒の長さが変わらない角。"""
    import model_k as K
    from scipy.optimize import brentq

    a0, b0 = ball_a(), ball_b()
    a, n = _rot(a0, (K.V4_X, K.V4_Y), turn), np.linalg.norm(b0 - a0)
    return 0.0 if turn == 0 else brentq(lambda t: np.linalg.norm(_rot(b0, PIVOT, t) - a) - n, 0.0, 20.0)


def parts(turn=0.0):
    """[(名前, 形)]: 第 4 のローター以外の動く部品と、鍵管・ストッパーなど。turn: 回転子の回転(静止 0、押し切り TURN)。"""
    import bearing as BR
    import bearing_on_valve2 as BV
    import model_k as K
    from build123d import Axis, Pos

    th = lever_turn(turn)
    a, b = _rot(ball_a(), (K.V4_X, K.V4_Y), turn), _rot(ball_b(), PIVOT, th)
    ax4, axp = Axis((K.V4_X, K.V4_Y, 0), (0, 0, 1)), Axis((*PIVOT, 0), (0, 0, 1))
    out = {n: sh.rotate(ax4, turn) if turn and n == "valve4_revolver" else sh for n, sh in valve_parts().items()}
    out.update({n: sh.rotate(axp, th) if turn and "key" not in n else sh for n, sh in lever().items()})
    la, lb = Pos(*map(float, a)), Pos(*map(float, b))
    oa, ob, rod = BV._link_shapes(la, lb)
    return [("lever4_holder", holder()), *out.items(), ("valve4_lever_bearing_ball", la * BR.bearing()), ("valve4_lever_bearing_outer", oa),
            ("lever4_bearing_ball", lb * BR.bearing()), ("lever4_bearing_outer", ob), ("lever4_link_rod", rod)]
