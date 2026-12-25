"""model_k の第 4 レバー(横に長い L 字型。2026-12-25 ユーザー指示)。

- 鍵管の軸は Z 向き、中心は PIVOT(x = 35 はユーザー指示)。親指側の腕は +Y へ、長い腕は −X へ延び、第 1〜3 レバーの腕と植込の間を通って、
  第 4 の軸の x の +Y 側でレバー側の玉(BALL_XY)を載せる。連絡棒はおおまかに Y 方向。親指で −X へ押すと長い腕の先が −Y へ動き、
  第 4 の回転子を時計回りに 90° 回す(B♭ → F)。
- 芯線: 指板の直線 → 鍵管(φ5)の外面に外から接する円弧(R 12、lever4 と同じつなぎ方)→ S 字(両端とも −X 向き)
  → 玉の下の短い直線。洋白 φ5 の丸棒(しなりを減らすため。2026-12-26 ユーザー指示、前は φ4)。S 字は Z から END_Z まで上がりながら +Y へ寄る(2026-12-26 ユーザー指示「見た目としなりの改善のため、X 方向の長い部分を S 字に」。
  前はまっすぐ延ばして真上へ 32 立ち上げていた)。玉は、丸棒の先に立てた φ5 の突起に載せる。
- 指板は model202611 の第 4 レバーと同じ形(lever4.finger_plate)。中央 PLATE_C は、第 1 レバーの指板から見て model202611 とほぼ同じ所。
- ストッパー・キャップは第 2・3 植込と同じ形・同じ向きで、第 4 の軸へ平行移動する。回転子は、反対側にも腕を出す(長い足は片方だけ。2026-12-26 ユーザー指示)。
  反対側の腕に連絡棒をつなぐとオープン F: 静止が F 管、押すと回転子が反時計回りに回って B♭ 管。玉の x が第 4 の軸の x なので、2 つの腕は左右対称で連絡棒の長さが同じ。
 ローターは k_rotor4(軸のカットを同じ向きにそろえてある)。
- ホルダは、第 1 植込のケースの胴から +Y へ、45° と 135° の枝管の間に直接立てる(2026-12-26 ユーザー指示)。足 2 枚は枝管のない高さ
  (1 階と 2 階の枝管の間、2 階の枝管とフランジの間)に置く。底の板も幅 8 のままケースに付け、2 階の枝管に当たる所は Y 方向に見た円弧で切り欠く(同日)。
"""

from __future__ import annotations

import math

import k_levers as KL  # 共通のモジュールの値(回転子の高さなど)もここで決まる
import lever4 as _L4
import numpy as np
from shape_cache import part

_L4.ROD_D = 5.0  # 丸棒の径(cad/lever の lever4 は 4)。指板の付く面と先端のカットもこの径に合う。@part の外で 1 度だけ書き換える
PIVOT = (35.0, 24.0)  # 鍵管の軸の XY。y はケースの胴の外面(13)+ 11: コの字の高さを第 1〜3 のホルダと同じにする(底の板 3 + 板の面から軸まで 8。2026-12-26 ユーザー指示)
BALL_XY = (-70.0, 45.0)  # レバー側の玉の中心。x は第 4 の軸(ユーザー指示)、y は連絡棒が短すぎない所
PLATE_C = (46.66, 67.06)  # 指板の中央の、丸棒の芯線上の点
ARC_R = 12.0
S_CTRL = (22.0, 15.0)  # S 字(5 次ベジェ)の両端の制御点の間隔。両端は曲率 0。始まりを長くして +Y へ寄るのを遅らせ、第 3 レバーだけを押したときに腕と 3.0 あける(18・18 だと 0.8)
END_Z, END_X = 68.0, (6.0, 2.5)  # 玉の下の直線の芯線の z と、玉から +X・−X へ延ばす長さ
BOSS_D = 5.0  # 玉を載せる突起
TURN = -90.0  # 押し切ったときの回転子の回転(+Z から見て時計回り)
KEY_OD, KEY_ID = 5.0, 3.0
LEG_Z = (24.0, 44.0)  # ホルダの足の下の面の z。枝管の外面は z 10.6〜23.4 と 27.6〜40.4、フランジは z 48 から
LEG_T, LEG_W, WEB_Y = 3.0, 8.0, 16.0  # 足の厚さ・幅、底の板の +Y の面
Z = (LEG_Z[0] + LEG_T + LEG_Z[1]) / 2  # 指板・鍵管のまわりの芯線の高さ = 2 枚の足の間の中央(35.5。2026-12-26 ユーザー指示、前は 40)
NOTCH_R, NOTCH_X = 5.5, 2.6  # 枝管を逃がす切り欠きの R と、いちばん深い所の中心からの x(2 階の枝管の外面から 0.5 あく)
CASE_R = 13.0  # ケースの胴の外半径


def ball_a(open_f=False):
    """回転子側の玉の中心(静止)。第 2・3 植込と同じ、軸から見て (+X, +Y) の 45°。open_f: 反対側の腕で、(−X, +Y) の 45°。"""
    import bearing as BR
    import model_k as K
    import revolver as RV

    f = RV.FOOT_DIST / math.sqrt(2)
    return np.array([K.V4_X + (-f if open_f else f), K.V4_Y + f, RV.Z1 + RV.PIN_RAISE + BR.BALL_H])


def ball_b():
    return np.array([*BALL_XY, ball_a()[2]])


def path_xy():
    """平面図の点: (指板の直線の向き d, 親指側の接点, 円弧の真ん中 = 鍵管の側, S 字の始まり)。円弧の中心は 2 本の腕の二等分線の上。"""
    p, c = np.asarray(PIVOT, float), np.asarray(PLATE_C, float)
    u = (c - p) / np.linalg.norm(c - p) + np.array([-1.0, 0.0])
    u /= np.linalg.norm(u)
    o = p + (ARC_R + KEY_OD / 2) * u
    q = c - o  # 指板の中央から円への接線(鍵管の側)
    a = math.atan2(q[1], q[0]) - math.acos(ARC_R / float(np.hypot(*q)))
    t1 = o + ARC_R * np.array([math.cos(a), math.sin(a)])
    return (c - t1) / np.linalg.norm(c - t1), t1, o - ARC_R * u, o + np.array([0.0, -ARC_R])


def s_points():
    """S 字の制御点(6 × 3)。"""
    t2 = path_xy()[3]
    p, e, x = np.array([*t2, Z]), np.array([BALL_XY[0] + END_X[0], BALL_XY[1], END_Z]), np.array([-1.0, 0.0, 0.0])
    a, b = S_CTRL
    return [p, p + a * x, p + 2 * a * x, e - 2 * b * x, e - b * x, e]


def centerline():
    """(芯線の Wire: 指板の先端 → 玉の先, 指板の直線の Wire)。"""
    import lever4 as L4
    from build123d import Bezier, Line, ThreePointArc, Vector, Wire

    d, t1, mid, t2 = path_xy()
    V = lambda q, z=Z: Vector(float(q[0]), float(q[1]), z)  # noqa: E731
    c = np.asarray(PLATE_C, float)
    j = c - (L4.FP_GAP + L4.FP_L / 2) * d  # lever4.finger_plate は、直線の終わり j から FP_GAP の所に指板を置く
    tip = j + L4.LINE_L * d
    q = [Vector(*map(float, v)) for v in s_points()]
    path = Wire([Line(V(tip), V(t1)), ThreePointArc(V(t1), V(mid), V(t2)), Bezier(*q), Line(q[-1], V((BALL_XY[0] - END_X[1], BALL_XY[1]), END_Z))])
    return path, Wire([Line(V(tip), V(j))])


@part("k_lever4")
def lever():
    """{名前: 形}: 第 4 レバーの丸棒・指板・鍵管(静止)。"""
    import bearing as BR
    import lever4 as L4
    from build123d import Align, Circle, Cylinder, Plane, Pos, Transition, sweep

    path, line = centerline()
    rod = sweep(Plane(origin=path.position_at(0), z_dir=path.tangent_at(0)) * Circle(L4.ROD_D / 2), path=path, transition=Transition.RIGHT)
    rod = rod - Pos(*PIVOT, Z) * Cylinder(KEY_OD / 2, 100) - L4.tip_cut(path)
    rod += Pos(*BALL_XY, END_Z) * Cylinder(BOSS_D / 2, float(ball_b()[2]) - BR.BALL_H - END_Z, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return {"lever4": rod.solids()[0] if len(rod.solids()) == 1 else rod, "lever4_finger_plate": L4.finger_plate(line)[0],
            "lever4_key_tube": Pos(*PIVOT, Z) * (Cylinder(KEY_OD / 2, key_len()) - Cylinder(KEY_ID / 2, key_len()))}


def key_len():
    """鍵管の長さ = 2 枚の足の間。"""
    return LEG_Z[1] - LEG_Z[0] - LEG_T


@part("k_lever4_holder")
def holder():
    """第 4 レバーホルダ: ケースの胴の外面から立つ足 2 枚(先は鍵管の軸を中心に R LEG_W/2、軸の孔 φ3)と底の板。底の板は枝管の所を切り欠く。"""
    import model_k as K
    from build123d import Align, Box, Cylinder, Pos, Rot

    x, y = PIVOT
    lo = (Align.CENTER, Align.MIN, Align.MIN)
    al = (Align.CENTER, Align.CENTER, Align.MIN)
    out = Pos(x, 0, LEG_Z[0]) * Box(LEG_W, WEB_Y, LEG_Z[1] - LEG_Z[0] + LEG_T, align=lo)
    for sx in (1, -1):
        out -= Pos(x + sx * (NOTCH_X + NOTCH_R), 0, K.FLOORS["F2"]) * Rot(90, 0, 0) * Cylinder(NOTCH_R, 100)
    for z in LEG_Z:
        out += Pos(x, 0, z) * Box(LEG_W, y, LEG_T, align=lo) + Pos(x, y, z) * Cylinder(LEG_W / 2, LEG_T, align=al)
    out = out - Pos(x, 0, 0) * Cylinder(CASE_R, 200) - Pos(x, y, 0) * Cylinder(KEY_ID / 2, 200)  # 第 1 植込の軸は (35, 0)
    return out.solids()[0] if len(out.solids()) == 1 else out


@part("k_rotor_parts4")
def valve_parts():
    """{名前: 形}: 第 4 の中ブタ・バルブキャップ・ストッパーゴム・ストッパー・回転子(足が +X・+Y の側 = B♭ 管)。回転子のほかは第 2 植込の部品の平行移動。"""
    import model_k as K
    from build123d import Pos

    m = Pos(K.V4_X, K.V4_Y, 0)  # 第 2 植込は原点
    out = {n.replace("valve2", "valve4"): m * sh for n, sh in KL.rotors().items() if n.startswith("valve2_") and n not in ("valve2_rotor", "valve2_revolver")}
    return {**out, "valve4_revolver": m * KL.revolver(opposite=True)}


def _rot(p, c, deg):
    a = math.radians(deg)
    d = np.asarray(p, float)[:2] - np.asarray(c, float)
    return np.array([c[0] + d[0] * math.cos(a) - d[1] * math.sin(a), c[1] + d[0] * math.sin(a) + d[1] * math.cos(a), p[2]])


def lever_turn(turn, open_f=False):
    """回転子を静止から turn 度回したときの、レバーの回転角(度)。連絡棒の長さが変わらない角。"""
    import model_k as K
    from scipy.optimize import brentq

    a0, b0 = ball_a(open_f), ball_b()
    a, n = _rot(a0, (K.V4_X, K.V4_Y), turn), np.linalg.norm(b0 - a0)
    return 0.0 if turn == 0 else brentq(lambda t: np.linalg.norm(_rot(b0, PIVOT, t) - a) - n, 0.0, 20.0)


def rotor_angle(press=0.0, open_f=False):
    """ローター・回転子の、B♭ 管の姿勢からの角度(度)。press: 押し込みの割合 0〜1。"""
    return TURN * (1.0 - press if open_f else press)


def parts(press=0.0, open_f=False):
    """[(名前, 形)]: 第 4 のローター以外の動く部品と、鍵管・ストッパーなど。press: 押し込みの割合 0〜1。open_f: 連絡棒を反対側の腕につなぐ。"""
    import bearing as BR
    import bearing_on_valve2 as BV
    import model_k as K
    from build123d import Axis, Pos

    turn, rv = (-TURN if open_f else TURN) * press, rotor_angle(press, open_f)
    th = lever_turn(turn, open_f)
    a, b = _rot(ball_a(open_f), (K.V4_X, K.V4_Y), turn), _rot(ball_b(), PIVOT, th)
    ax4, axp = Axis((K.V4_X, K.V4_Y, 0), (0, 0, 1)), Axis((*PIVOT, 0), (0, 0, 1))
    out = {n: sh.rotate(ax4, rv) if rv and n == "valve4_revolver" else sh for n, sh in valve_parts().items()}
    out.update({n: sh.rotate(axp, th) if th and "key" not in n else sh for n, sh in lever().items()})
    la, lb = Pos(*map(float, a)), Pos(*map(float, b))
    oa, ob, rod = BV._link_shapes(la, lb)
    return [("lever4_holder", holder()), *out.items(), ("valve4_lever_bearing_ball", la * BR.bearing()), ("valve4_lever_bearing_outer", oa),
            ("lever4_bearing_ball", lb * BR.bearing()), ("lever4_bearing_outer", ob), ("lever4_link_rod", rod)]
