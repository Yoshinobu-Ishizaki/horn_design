"""V4・V5 を同じ向きに 90° 回す横の連絡棒と、第 4 レバー(親指。2026-12-27 ユーザー指示)。

- レバーは Z に平行な軸のまわりに揺れる天秤。+Y の側の指板を親指で −X へ押すと、−Y の側の端が +X へ動き、横の連絡棒を X 方向に押す。
  押すと F 管、離すと B♭ 管(open F への組み替えは wing_valve)。
- レバーの先は φ6・厚さ 5 の円板(厚さの中央がレバーの棒の芯)で、そこから −Z へ φ4 の軸が出る。軸に φ6×φ4・高さ 4 の管を被せ、管に V4 への連絡棒を付ける(管の高さの中央が連絡棒の芯)。軸の先には、V5 への
  連絡棒のベアリングの玉を載せる(2026-12-27 ユーザー指示)。V5 への棒は両端とも、V4 への棒は足の側が、第 1〜3 と同じ軸付きのベアリング。
  V4 と V5 へ 1 本の通し棒にしないのは、足の円弧(半径 9)とレバーの先の円弧(半径 25)が合わず、こじれるため。
- V4・V5 の回転子は同じ部品で、足の玉の高さも同じ。V5 への棒は、レバーの先の玉が 4.1 低い(−Z)ので、その分だけ傾く(約 2.6°。両端が玉なので動きに障らない)。
- 軸の真下(−Y)を中心に左右対称に振れるので、V4・V5 の足とピンの y の差は、離した状態と押し切りで同じになり、どちらでも V4 と V5 の角度は
  ちょうどそろう(途中の差は最大 1.4°)。ストッパーは V4 だけ。ピンを −X へ寄せると両端でずれる(2 で ±0.8°)ので、寄せない。
- レバーの棒は、指板 → 鍵管の横 → −Z へ下りる → 第 1〜3 レバーのホルダの下(−Z 側)を −Y へくぐる → ピン。
- ホルダは、レバー支持台 2 つを第 1〜3 レバーのホルダと反対側(+Z)から挟む板と、+X へ開く U 型。V4 のケースには何も付けない。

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

import m_levers  # noqa: E402  cad/lever_holder などのパスもここで足す
import lever_holder as LH  # noqa: E402
import wing_valve as W  # noqa: E402
from shape_cache import part  # noqa: E402

XY = {"valve4": (55.0, 35.0), "valve5": (-55.0, 35.0)}  # 単弁の軸(model_milano.WING_XY と同じ)
SPAN = XY["valve4"][0] - XY["valve5"][0]  # 横の連絡棒の両端の玉の間隔
TURN = 90.0  # 押すと、ストッパーのゴムからゴムまで反時計回りに回る
AXIS = (35.0, 50.0)  # レバーの軸(Z に平行)
PIN_AT = (0.0, -25.0)  # 振れる範囲の真ん中での、軸から見たピンの (x, y)。x が 0 なら V4 と V5 の角度が両端でそろう。指板の送りは 足の動き 12.73 × (指板までの 17) / 25
SPACER_D, SPACER_T = 8.0, 3.9  # レバー支持台とホルダの間のスペーサ(ねじを通す)。レバーの棒が鍵管に接する所(z 34.4)が U 型の間の中央に来る厚さ(2026-12-27 ユーザー指示)
HUB_Z = (21.5 + SPACER_T, 39.5 + SPACER_T)  # 鍵管(長さ 18)の範囲
# ホルダの U 型は、第 1〜3 レバーのホルダと同じ寸法(2026-12-27 ユーザー指示): 板の厚さ 3、先の丸み R4(幅 8)、軸の孔 φ3、軸から底の面まで 8(鍵管の外面から 5.5)
LUG_T, LUG_R, PIN_D, U_DEPTH = LH.LEG_T, LH.TOP_R, LH.HOLE_D, LH.HEIGHT - LH.TOP_T
STRAP_X, STRAP_W = -21.5, LH.WIDTH  # レバー支持台に沿う板の左端の x、幅
WALL_X = (AXIS[0] - U_DEPTH - LH.TOP_T, AXIS[0] - U_DEPTH)  # U 型の底の板の x の範囲(24〜27)
LEG_X = (WALL_X[0], WALL_X[0] + 6.0)  # 支持台に沿う板から +Y へ延びる部分の x の範囲(24〜30)。左の縁は U 型の底の板の外側の面にそろえ、幅 6(2026-12-27 ユーザー指示)
ROD_D = 4.0  # レバーの丸棒
FINGER_Z, FINGER_L = 35.0, 18.0  # 指板の直線の高さ、長さ。指板は根元から 1 離れて長さ 25
# 棒は 1 つの平面の中の曲げだけで作る(2026-12-27 ユーザー指示)。面は Z に平行で、軸から 2.5(鍵管の外面)離れ、ピンの軸を通る。指板の直線もこの面の向きに傾く。
# 指板の直線 → 円弧(半径 FINGER_S − DROP_S = 10.5)→ −Z へ下りる直線 → 円弧(半径 ROD_R2)→ ピンまでの直線(第 1〜3 レバーのホルダの下をくぐる)
# s は面に沿った水平の位置(軸にいちばん近い所が 0、指板の側が +)。DROP_S は、U 型の下の耳(先は軸から 4)と、押し切ったときの V4 のケースの間を通る位置
ROD_OFF, FINGER_S, DROP_S, ROD_R2 = 2.5, 3.5, -7.0, 9.0
DISC_D, DISC_T = 6.0, 5.0  # レバーの先の円板
SHAFT_D, SHAFT_OVER = 4.0, 0.1  # 円板から −Z へ出る軸の径と、管の端から出る量(玉を締めても、管は回る)
SLEEVE_D, SLEEVE_H = 6.0, 4.0  # 軸に被せる管(内径は SHAFT_D)。V4 への連絡棒が付く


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


def pin(t):
    """レバーが真ん中から t(ラジアン、反時計回り = 押す向きが正)のときの、ピンの (x, y)。"""
    c, s = math.cos(t), math.sin(t)
    return np.array(AXIS) + np.array([[c, -s], [s, c]]) @ np.array(PIN_AT)


def half_swing():
    """レバーの振れの半分(ラジアン)。V4 の足までの長さが、離した状態と押し切りで同じになる角度。"""
    from scipy.optimize import brentq

    return brentq(lambda h: np.linalg.norm(arm("valve4") - pin(-h)) - np.linalg.norm(arm("valve4", TURN) - pin(h)), 0.1, 0.5)


def rod_len(v):
    """ピンから v の足の玉までの長さ。V4 は離した状態と押し切りで同じ。V5 はその 2 つの平均(PIN_AT の x が 0 なら同じ)。"""
    h = half_swing()
    return float(np.linalg.norm(arm(v) - pin(-h)) + np.linalg.norm(arm(v, TURN) - pin(h))) / 2


def pose(s):
    """V4 の回転子が離した状態から s 度回ったときの (レバーの角度: 真ん中で 0、押すと正、V5 の回転子の角度)。度。"""
    from scipy.optimize import brentq

    h = half_swing()
    t = brentq(lambda t: np.linalg.norm(arm("valve4", s) - pin(t)) - rod_len("valve4"), -1.2 * h, 1.2 * h)
    return math.degrees(t), brentq(lambda q: np.linalg.norm(arm("valve5", q) - pin(t)) - rod_len("valve5"), -10.0, TURN + 10.0)


@part("milano_lever4_holder")
def holder():
    """ホルダ(直角だけの形): レバー支持台を +Z から挟む板と、その右端から +Y へ延びた先の、+X へ開く U 型。2 か所のねじで共締めする。軸の孔 φ3。"""
    from build123d import Align, Box, Cylinder, Pos

    lo, mid = (Align.MIN, Align.MIN, Align.MIN), (Align.CENTER, Align.CENTER, Align.MIN)
    seats = [m_levers.base_hole(p) for p in m_levers.BASE_JOINTS.values()]
    (x, y), (z0, z1), (w0, w1) = AXIS, HUB_Z, WALL_X
    z0, ys = z0 - LUG_T, seats[0][1] - STRAP_W / 2
    s = Pos(STRAP_X, ys, z0) * Box(LEG_X[1] - STRAP_X, STRAP_W, LUG_T, align=lo) + Pos(LEG_X[0], ys, z0) * Box(LEG_X[1] - LEG_X[0], y + LUG_R - ys, LUG_T, align=lo)
    s += Pos(w0, y - LUG_R, z0) * Box(w1 - w0, 2 * LUG_R, z1 + LUG_T - z0, align=lo)
    for z in (z0, z1):
        s += Pos(w0, y - LUG_R, z) * Box(x - w0, 2 * LUG_R, LUG_T, align=lo) + Pos(x, y, z) * Cylinder(LUG_R, LUG_T, align=mid)
    for sx, sy, _ in seats:
        s -= Pos(sx, sy, z0 - 50) * Cylinder(4.5 / 2, 100, align=mid)
    return s - Pos(x, y, z0 - 50) * Cylinder(PIN_D / 2, 200, align=mid)


@part("milano_lever4_nut")
def nut():
    """第 4 レバーの軸のナット(−Z の側だけ。2026-12-27 ユーザー指示)。ホルダの下の耳の外側の面に当てる。"""
    from build123d import Pos

    return {"lever4_nut": Pos(*AXIS, HUB_Z[0] - LUG_T - m_levers.NUT_L) * m_levers.nut()}


@part("milano_lever4_spacers")
def spacers():
    """{名前: 形}: レバー支持台の +Z の面とホルダの間のスペーサ 2 つ(孔はホルダと同じ φ4.5)。"""
    from build123d import Align, Cylinder, Pos

    al = (Align.CENTER, Align.CENTER, Align.MIN)
    ring = Cylinder(SPACER_D / 2, SPACER_T, align=al) - Cylinder(LH.MOUNT_D / 2, SPACER_T, align=al)
    z = HUB_Z[0] - LUG_T - SPACER_T
    return {f"lever4_holder_spacer_{n}": Pos(*m_levers.base_hole(p)[:2], z) * ring for n, p in m_levers.BASE_JOINTS.items()}


def rod_path():
    """棒の芯線の Edge(指板の先から順に: 直線・円弧・直線・円弧・直線)。1 つの平面の中。レバーが振れる範囲の真ん中の姿勢。"""
    from build123d import Line, ThreePointArc

    w, ze, c = -np.array(PIN_AT), rod_end_z(), 1 - math.sqrt(0.5)
    a, n = math.asin(ROD_OFF / np.linalg.norm(w)), math.sqrt(w @ w - ROD_OFF**2)
    u = np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]) @ w / np.linalg.norm(w)  # 面の水平の向き(ピンから指板の側へ)
    o, r1 = pin(0.0) + n * u, FINGER_S - DROP_S

    def q(s, z):
        return (*(float(k) for k in o + s * u), z)

    z1, z2 = FINGER_Z - r1, ze + ROD_R2
    return [Line(q(FINGER_S + FINGER_L, FINGER_Z), q(FINGER_S, FINGER_Z)),
            ThreePointArc(q(FINGER_S, FINGER_Z), q(DROP_S + c * r1, FINGER_Z - c * r1), q(DROP_S, z1)),
            Line(q(DROP_S, z1), q(DROP_S, z2)),
            ThreePointArc(q(DROP_S, z2), q(DROP_S - c * ROD_R2, ze + c * ROD_R2), q(DROP_S - ROD_R2, ze)),
            Line(q(DROP_S - ROD_R2, ze), q(-n, ze))]


@part("milano_lever4")
def lever():
    """{名前: 形}: 第 4 レバー(振れる範囲の真ん中の姿勢)。指板からピンの真上まで 1 本の丸棒で、鍵管は横に付ける。"""
    import key_tube as K
    import lever4 as L4
    from build123d import Align, Circle, Cylinder, Plane, Pos, Wire, sweep

    al = (Align.CENTER, Align.CENTER, Align.MIN)
    tube = K.key_tube()
    tube = Pos(*AXIS, HUB_Z[0] - tube.bounding_box().min.Z) * tube
    hub = Pos(*AXIS, HUB_Z[0]) * Cylinder(2.5, HUB_Z[1] - HUB_Z[0], align=al)
    edges = rod_path()
    path = Wire(edges)
    rod = sweep(Plane(origin=path.position_at(0), z_dir=path.tangent_at(0)) * Circle(ROD_D / 2), path=path) - hub - L4.tip_cut(path)
    (ex, ey), ez = pin(0.0), rod_end_z()
    rod = rod.fuse(Pos(ex, ey, ez - DISC_T / 2) * Cylinder(DISC_D / 2, DISC_T, align=al), Pos(ex, ey, shaft_z()) * Cylinder(SHAFT_D / 2, disc_z() - shaft_z(), align=al))
    return {"lever4_key_tube": tube, "lever4": rod, "lever4_finger_plate": L4.finger_plate(Wire(edges[:1]))[0]}


def rod_end_z():
    """棒の末端の芯の Z(= 円板の厚さの中央)。管の高さの中央が、V4 への連絡棒の芯(ball_z)に合う高さ。"""
    return ball_z() + (SLEEVE_H + DISC_T) / 2


def disc_z():
    """レバーの先の円板の、管が当たる面(−Z の側)の Z。"""
    return rod_end_z() - DISC_T / 2


def shaft_z():
    """レバーの先の軸の端面(玉が載る面)の Z。"""
    return disc_z() - SLEEVE_H - SHAFT_OVER


def lever_ball_z():
    """レバーの先の玉の中心の Z。"""
    import bearing as B

    return shaft_z() - B.BALL_H


@part("milano_link_rod")
def link_rod(v):
    """{名前: 形}: v への連絡棒。足の玉が原点、レバーの先が +X。ベアリング(外輪 + 軸)と φ3 の棒は、第 1〜3 と同じ物をそのまま使う(棒は長さだけ違う)。
    V5 への棒は両端ともベアリング、V4 への棒はレバーの先の側が管。"""
    import bearing as B
    from bearing_on_valve2 import LINK_D
    from build123d import Align, Cylinder, Pos, Rot

    n, al = rod_len(v), (Align.CENTER, Align.CENTER, Align.MIN)
    out = {"bearing_outer": Rot(0, 0, -90) * B.outer()}  # 軸が +X へ出る

    def rod(x1):
        return Pos(B.ROD_END, 0, 0) * Rot(0, 90, 0) * Cylinder(LINK_D / 2, x1 - B.ROD_END, align=al)

    if v == "valve5":
        n = math.hypot(n, lever_ball_z() - ball_z())
        return out | {"link_rod": rod(n - B.ROD_END), "tip_bearing_outer": Pos(n, 0, 0) * Rot(0, 0, 90) * B.outer()}
    at = Pos(n, 0, disc_z() - SLEEVE_H / 2 - ball_z())
    return out | {"link_rod": (rod(n) + at * Cylinder(SLEEVE_D / 2, SLEEVE_H)) - at * Cylinder(SHAFT_D / 2, 4 * SLEEVE_H)}


def parts(s=0.0):
    """{名前: 形}: リンクとレバーの全部。s: V4 の回転子が離した状態から回った角度(0 = 離した状態、90 = 押した状態)。"""
    import bearing as B
    from build123d import Pos, Rot

    z, (t, s5) = ball_z(), pose(s)
    p = pin(math.radians(t))
    tilt = {"valve4": 0.0, "valve5": math.degrees(math.atan2(z - lever_ball_z(), rod_len("valve5")))}
    out = {f"valve4_{n}": Pos(*XY["valve4"], 0) * q for n, q in W.stoppers().items()}
    for v, a in (("valve4", s), ("valve5", s5)):
        (x, y), b = XY[v], arm(v, a)
        out[f"{v}_revolver"] = Pos(x, y, 0) * Rot(0, 0, a) * W.revolver(v)
        out[f"lever_link_{v}_bearing_ball"] = Pos(*b, z) * B.bearing()
        at = Pos(*b, z) * Rot(0, 0, math.degrees(math.atan2(*(p - b)[::-1]))) * Rot(0, tilt[v], 0)
        out |= {f"lever_link_{v}_{n}": at * q for n, q in link_rod(v).items()}
    out["lever_link_lever4_bearing_ball"] = Pos(*p, lever_ball_z()) * B.bearing()
    at = Pos(*AXIS, 0) * Rot(0, 0, t) * Pos(-AXIS[0], -AXIS[1], 0)
    return out | {"lever4_holder": holder()} | nut() | spacers() | {n: at * q for n, q in lever().items()}
