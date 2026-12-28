"""Pine の第 4 レバー(親指)と、第 4 の回転子まわり(2026-12-27 ユーザー指示)。

- ホルダは、レバー支持台 2 つに +Z の側から付ける(ユーザー指示。model_milano の m_linkage と同じ考え方)。スペーサ 2 つを挟んだまっすぐな板の右端を、
  +X へ開く U 型に曲げた 1 枚の形。鍵管の軸(Z に平行)は、板の中心線の上の x = PIVOT_X。
- 指板を −X へ押すと、レバーは反時計回り(+Z から見て)に回り、先の玉が +Y へ動いて、第 4 の回転子の足を引く。回転子は反時計回りに 90° 回り、B♭ 管 → F 管になる。
  回転子・ストッパーの向きは Dahlia の第 4 と同じ。
- 回転子の足の玉は y −6.36 → +6.36 へ動く。レバーの玉も、鍵管の軸の y を真ん中にほぼ同じだけ動く。
- 連絡棒は、足(OpenB♭: 離した時が B♭ 管)と反対側の腕(OpenF: 離した時が F 管)のどちらにもつなげる。レバーの玉の x を第 4 の軸にそろえたので、2 つのつなぎ方は
  軸について左右対称で、棒の長さ・傾き(11〜16°)・レバーの回転が同じ(2026-12-29 ユーザー指示。前は足の真上の x 78 で、OpenF では棒が 23〜29° 傾いていた)。
- 芯線: 指板の直線 → 鍵管に外から接する円弧 → 平面図でまっすぐ玉へ向かいながら +Z へ立ち上がる 5 次ベジェ(両端は曲率 0)→ Z に平行な短い直線 → 玉。
- 指板は Dahlia の第 4 と同じ形。位置は model_k と同じ(第 1 レバーから見て Dahlia とほぼ同じ所)。
"""

from __future__ import annotations

import math

import model202701  # (import のパスを足す)
import m_levers as ML  # isort: skip  共通のモジュールの値(回転子の高さなど)もここで決まる
import numpy as np
from shape_cache import part

TURN = 90.0  # 押し切ったときの回転子の回転(反時計回り)
PIVOT_X = 35.0  # 鍵管の軸の x
SPACER_D, SPACER_T = 8.0, 3.9  # 支持台とホルダの間のスペーサ。m_linkage と同じ
BALL_X = model202701.V4_X  # レバー側の玉の x(離した時)。第 4 の軸の x: OpenB♭ と OpenF で棒の動きが左右対称になる
PLATE_C = (46.66, 67.06)  # 指板の中央の、丸棒の芯線の上の点(model_k の第 4 レバーと同じ)
ARC_R = 12.0  # 鍵管に接する円弧
SPLINE = 9.0  # ベジェの制御点の間隔
END_LINE = 5.0  # 玉の下の直線


def _lh():
    import lever_holder as LH

    return LH


def seats():
    """レバー支持台の孔の中心 2 つ(板の厚さの中央)と、板の +Z の面の高さ。"""
    import lever_base as LB

    ps = [ML.base_hole(p) for p in ML.BASE_JOINTS.values()]
    return ps, float(ps[0][2]) + LB.BAR_T / 2


def pivot():
    """鍵管の軸の (x, y) と、鍵管の範囲 (z0, z1)。"""
    import key_tube as K

    ps, z = seats()
    z0 = z + SPACER_T + _lh().LEG_T
    return np.array([PIVOT_X, float(ps[0][1])]), (z0, z0 + K.LENGTH)


def ball_a(open_f=False):
    """回転子側の玉の中心(離した時)。Dahlia の第 4 と同じ向き(+X・−Y の 45°)。open_f: 反対側の腕で、−X・−Y の 45°。"""
    import bearing as BR
    import revolver as RV
    import valve_row as VR

    return np.array([VR.VALVES["valve4"] + (-1 if open_f else 1) * RV.PIN_C[1], -RV.PIN_C[0], RV.Z1 + RV.PIN_RAISE + BR.BALL_H])


def ball_b():
    """レバー側の玉の中心(離した時)。"""
    a = ball_a()
    return np.array([BALL_X, pivot()[0][1] + a[1], a[2]])


def _rot(p, c, deg):
    a = math.radians(deg)
    d = np.asarray(p, float)[:2] - np.asarray(c, float)
    return np.array([c[0] + d[0] * math.cos(a) - d[1] * math.sin(a), c[1] + d[0] * math.sin(a) + d[1] * math.cos(a), p[2]])


def lever_turn(turn, open_f=False):
    """回転子が離した時から turn 度(OpenF は時計回りで負)回ったときの、レバーの回転角(度)。連絡棒の長さが変わらない角。"""
    import valve_row as VR
    from scipy.optimize import brentq

    if not turn:
        return 0.0
    a0, b0, c = ball_a(open_f), ball_b(), pivot()[0]
    a, n = _rot(a0, (VR.VALVES["valve4"], 0.0), turn), np.linalg.norm(b0 - a0)
    return brentq(lambda t: np.linalg.norm(_rot(b0, c, t) - a) - n, 0.0, 40.0)


def centerline():
    """(芯線の Wire: 指板の先端 → 玉の下, 指板の直線の Wire)。"""
    import bearing as BR
    import lever2 as L2
    import lever4 as L4
    from build123d import Bezier, Line, ThreePointArc, Vector, Wire

    p, (z0, z1) = pivot()
    z, c, b = (z0 + z1) / 2, np.array(PLATE_C), ball_b()
    unit = lambda v: v / np.linalg.norm(v)  # noqa: E731
    u = unit(unit(c - p) + unit(b[:2] - p))
    o = p + (ARC_R + L2.HOLE_D / 2) * u  # 円弧の中心。鍵管は p の側で外から接する

    def tangent(q, side):  # q から円への接点(鍵管の側)
        v = q - o
        a = math.atan2(v[1], v[0]) + side * math.acos(ARC_R / float(np.hypot(*v)))
        return o + ARC_R * np.array([math.cos(a), math.sin(a)])

    t1, t2 = (min((tangent(q, s) for s in (1, -1)), key=lambda t: float(np.linalg.norm(t - p))) for q in (c, b[:2]))
    V = lambda q, h=z: Vector(float(q[0]), float(q[1]), float(h))  # noqa: E731
    d = unit(c - t1)
    j = c - (L4.FP_GAP + L4.FP_L / 2) * d  # lever4.finger_plate は、直線の終わり j から FP_GAP の所に指板を置く
    tip, g, up = j + L4.LINE_L * d, np.array([*unit(b[:2] - t2), 0.0]), np.array([0.0, 0.0, 1.0])
    s, end = np.array([*t2, z]), b - BR.BALL_H * up
    e = end - END_LINE * up
    ctrl = [s, s + SPLINE * g, s + 2 * SPLINE * g, e - 2 * SPLINE * up, e - SPLINE * up, e]
    path = Wire([Line(V(tip), V(t1)), ThreePointArc(V(t1), V(o - ARC_R * u), V(t2)), Bezier(*[Vector(*map(float, q)) for q in ctrl]), Line(Vector(*map(float, e)), Vector(*map(float, end)))])
    return path, Wire([Line(V(tip), V(j))])


@part("pine_lever4")
def lever():
    """{名前: 形}: 第 4 レバーの丸棒・指板・鍵管(離した時)。"""
    import key_tube as K
    import lever4 as L4
    from build123d import Align, Circle, Cylinder, Plane, Pos, sweep

    p, (z0, _) = pivot()
    path, line = centerline()
    rod = sweep(Plane(origin=path.position_at(0), z_dir=path.tangent_at(0)) * Circle(L4.ROD_D / 2), path=path)
    rod = rod - Pos(*p, z0) * Cylinder(2.5, K.LENGTH, align=(Align.CENTER, Align.CENTER, Align.MIN)) - L4.tip_cut(path)
    tube = K.key_tube()
    return {"lever4": rod.solids()[0] if len(rod.solids()) == 1 else rod, "lever4_finger_plate": L4.finger_plate(line)[0],
            "lever4_key_tube": Pos(*p, z0 - tube.bounding_box().min.Z) * tube}


@part("pine_lever4_holder")
def holder():
    """{名前: 形}: ホルダ(板と U 型)、スペーサ 2 つ、軸のナット(+Z 側の面。2026-12-29 ユーザー指示。前は −Z 側)。寸法は第 1〜3 のホルダと同じ(板の厚さ 3、幅 8、先の丸み R4、軸の孔 φ3、軸から底の面まで 8)。"""
    from build123d import Align, Box, Cylinder, Pos

    LH = _lh()
    lo, mid = (Align.MIN, Align.CENTER, Align.MIN), (Align.CENTER, Align.CENTER, Align.MIN)
    ps, zb = seats()
    (x, y), (z0, z1) = pivot()
    t, w, r = LH.LEG_T, LH.WIDTH, LH.TOP_R
    x0, xw = min(q[0] for q in ps) - w / 2, x - (LH.HEIGHT - LH.TOP_T) - t  # 板の左端、U 型の底の外側の面
    s = Pos(x0, y, z0 - t) * Box(x - x0, w, t, align=lo) + Pos(xw, y, z0 - t) * Box(t, w, z1 - z0 + 2 * t, align=lo) + Pos(xw, y, z1) * Box(x - xw, w, t, align=lo)
    for z in (z0 - t, z1):
        s += Pos(x, y, z) * Cylinder(r, t, align=mid)
    for q in ps:
        s -= Pos(q[0], q[1], zb) * Cylinder(LH.MOUNT_D / 2, 10, align=mid)
    s -= Pos(x, y, 0) * Cylinder(LH.HOLE_D / 2, 200, align=mid)
    ring = Cylinder(SPACER_D / 2, SPACER_T, align=mid) - Cylinder(LH.MOUNT_D / 2, SPACER_T, align=mid)
    return {"lever4_holder": s.solids()[0] if len(s.solids()) == 1 else s, "lever4_nut": Pos(x, y, z1 + t) * ML.nut(),
            **{f"lever4_holder_spacer_{i}": Pos(q[0], q[1], zb) * ring for i, q in enumerate(ps, 1)}}


@part("pine_rotor_parts4")
def valve_parts():
    """{名前: 形}: 第 4 の中ブタ・バルブキャップ・ストッパーゴム・ストッパー(Dahlia と同じ)と、回転子(高さ・ザグリは第 1〜3 と同じ。反対側にも腕)。"""
    import rotor as R
    import rotor_assy as RA
    import valve_row as VR
    from build123d import Pos, Rot

    out = {n: s for n, s, _ in RA.parts(["valve4"]) if n not in ("valve4_rotor", "valve4_revolver")}
    return {**out, "valve4_revolver": Pos(VR.VALVES["valve4"], 0, 0) * Rot(0, 0, R.FLAT_ROT_V4) * ML.revolver(opposite=True)}


def rotor_angle(press=0.0, open_f=False):
    """ローター・回転子の、B♭ 管の姿勢からの角度(度)。"""
    return TURN * (1.0 - press if open_f else press)


def parts(press=0.0, open_f=False):
    """{名前: 形}: 第 4 のローター以外の全部。press: 押し込みの割合 0〜1。open_f: 連絡棒を反対側の腕につなぐ(離した時が F 管)。"""
    import bearing as BR
    import bearing_on_valve2 as BV
    import valve_row as VR
    from build123d import Axis, Pos

    turn, rv = (-TURN if open_f else TURN) * press, rotor_angle(press, open_f)
    th, p, v = lever_turn(turn, open_f), pivot()[0], (VR.VALVES["valve4"], 0.0)
    out = valve_parts() | lever() | holder()
    if rv:
        out["valve4_revolver"] = out["valve4_revolver"].rotate(Axis((*v, 0), (0, 0, 1)), rv)
    if press:
        out |= {n: out[n].rotate(Axis((*map(float, p), 0), (0, 0, 1)), th) for n in ("lever4", "lever4_finger_plate")}
    la, lb = (Pos(*map(float, q)) for q in (_rot(ball_a(open_f), v, turn), _rot(ball_b(), p, th)))
    oa, ob, rod = BV._link_shapes(la, lb)
    return out | {"valve4_lever_bearing_ball": la * BR.bearing(), "valve4_lever_bearing_outer": oa, "lever4_bearing_ball": lb * BR.bearing(), "lever4_bearing_outer": ob, "lever4_link_rod": rod}


if __name__ == "__main__":
    import p_lever4 as P

    print("軸", P.pivot(), "玉 A", P.ball_a(), "玉 B", P.ball_b(), "レバーの回転", P.lever_turn(P.TURN), "芯線", P.centerline()[0].length, "モデル", model202701.HERE.name)
