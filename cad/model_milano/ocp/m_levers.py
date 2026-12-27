"""model_milano の第 1〜3 レバーまわり(2026-12-27 ユーザー指示「先に1-3レバーを配置して」)。

形・位置は model_k と同じ(k_levers.py の写し。第 1〜3 植込とベルの内側の円の位置が同じ): レバー支持台、レバーホルダ、レバー(腕は lever2.ARM_COMMON_123)・指板 48・鍵管、
ローター・キャップ・回転子(高さ +2.5、ザグリ)・ストッパー、ベアリングと連絡棒。V4・V5 の回転子(wing_valve)も、ここの revolver を使う。

共通のモジュールの値の書き換えは、import のときに 1 度だけ行う(setup)。@part の中で書き換えると毎回作り直しになる。
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _d in ("cad/valves/ocp", "cad/tubes/ocp", "cad/lever/ocp", "cad/lever_base/ocp", "cad/lever_holder/ocp", "cad/lever_bearing/ocp", "cad/rotor/ocp"):
    if str(ROOT / _d) not in sys.path:
        sys.path.append(str(ROOT / _d))

from shape_cache import part  # noqa: E402

VALVES = ("valve1", "valve2", "valve3")
LEVERS = ("lever1", "lever2", "lever3")
JOINTS = {f"v{a}_{f}": (x, 10.0, z) for a, x in (("12", 17.5), ("23", -17.5)) for f, z in (("F", 17.0), ("B", 34.0))}  # 第 1〜3 の間の継ぎ目(管軸 X)
BASE_JOINTS = {n: JOINTS[n] for n in ("v12_F", "v23_F")}  # レバー支持台を付ける桂
BASE_BAR_L = 17.5  # レバー支持台の板の長さ。第 2 レバーの指板の先(+Y の頂点)が、ベルの内円に接するか 1〜2 出る長さ。17.5 はユーザー指定で、第 2 は 0.2 内側(model_k で 2026-12-25 にユーザー指示。horner・a103 は 33.5)
FINGER_PLATE_L = 48.0
REVOLVER_EXTRA = 2.5  # 回転子を軸の先端の側(+Z)へ高くする量
NUT = ((6.0, 2.0), (8.0, 2.0), (6.0, 2.0))  # レバーの軸のナット: 軸の向きに並ぶ (直径, 幅)。model_a103・horner と同じ
NUT_L = sum(w for _, w in NUT)
NUT_HOLE = 3.0  # 軸の通る孔(ねじは作らない)
REVOLVER_CBORE = (8.0, 2.5)  # 回転子の中央の円筒の、先端の側の端面からのザグリ(径、深さ)


def setup():
    """共通のモジュールの値を、このモデルの値にする(何度呼んでも同じ)。"""
    import finger_plate as F
    import lever2 as L
    import lever_base as LB
    import revolver as RV

    for k, v in L.ARM_COMMON_123.items():
        setattr(L, k, v)
    F.PLATE_L, LB.BAR_L = FINGER_PLATE_L, BASE_BAR_L
    if not hasattr(RV, "_Z1_202611"):
        RV._Z1_202611 = RV.Z1
    RV.Z1 = RV._Z1_202611 + REVOLVER_EXTRA


setup()


def base_hole(p):
    """レバー支持台の孔の中心(板の厚さの中央)。"""
    import lever_base as LB

    return tuple(LB.placed_hole(p)[0])


def holder_location():
    """レバーホルダの Location: レバー支持台の孔の中心、板の −Z の面の上。"""
    import lever_base as LB
    import lever_holder as LH

    holes = sorted((LB.placed_hole(p) for p in BASE_JOINTS.values()), key=lambda h: h[0][0])
    seat = [c - LB.BAR_T / 2 * a for c, a in holes]
    return LH.placed_location(seat[0], seat[1], -holes[0][1])


def _ferrule(p):
    from build123d import Plane, Pos
    from ferrule import ferrule

    return Plane(origin=p, z_dir=(1, 0, 0)) * Pos(0, 0, -4.0) * ferrule(8)


@part("milano_ferrules123")
def ferrules():
    """{名前: 形}: 第 1〜3 の間の桂 4 つ。"""
    return {f"ferrule_{n}": _ferrule(p) for n, p in JOINTS.items()}


@part("milano_lever_bases")
def bases():
    """{名前: 形}: レバー支持台 2 つ(桂を掴む部分は、桂の形で切る)とレバーホルダ。"""
    import lever_base as LB
    import lever_holder as LH

    out = {}
    for n, p in BASE_JOINTS.items():
        b = LB.placed(p) - _ferrule(p)
        out[f"lever_base_{n}"] = b.solids()[0] if len(b.solids()) == 1 else b
    return {**out, "lever_holder": holder_location() * LH.lever_holder()}


def nut():
    """レバーの軸のナット: 局所の +Z へ 0〜NUT_L。"""
    from build123d import Align, Cylinder, Pos

    al = (Align.CENTER, Align.CENTER, Align.MIN)
    z, out = 0.0, None
    for d, w in NUT:
        c = Pos(0, 0, z) * Cylinder(d / 2, w, align=al)
        out, z = c if out is None else out + c, z + w
    return out - Cylinder(NUT_HOLE / 2, z, align=al)


@part("milano_lever_nuts")
def nuts():
    """{名前: 形}: 第 1〜3 レバーの軸の両端のナット(2026-12-27 ユーザー指示)。端面をホルダの外側の面に当てる。"""
    import lever_holder as LH
    from build123d import Location, Plane

    h = holder_location()
    return {f"lever_nut_{i}": h * Location(Plane(origin=(x, 0, LH.TOP_R), z_dir=(1, 0, 0))) * nut() for i, x in ((1, -NUT_L), (2, LH.DEPTH))}


@part("milano_levers123")
def levers():
    """{名前: 形}: 第 1〜3 レバー・指板・鍵管(静止)。"""
    import finger_plate as F
    import key_tube as K
    import lever2 as L
    import lever_assy as LA

    out = {}
    for name in LEVERS:
        slot, _, h, side = LA.LEVERS[name]
        loc = LA.lever_location(holder_location(), slot)
        out.update({name: loc * L.lever2(L.BOSS_H if h is None else h, side), f"{name}_finger_plate": loc * F.finger_plate(), f"{name}_key_tube": loc * K.key_tube()})
    return out


def revolver(opposite=False):
    """回転子(軸が原点、第 2・3 植込の向き)。高さ +REVOLVER_EXTRA とザグリ込み。opposite: 足と反対の側にも腕(第 4 用)。"""
    import revolver as RV
    from build123d import Align, Cylinder, Pos

    d, depth = REVOLVER_CBORE
    rv = RV.revolver(opposite=opposite) - Pos(0, 0, RV.Z1 - depth) * Cylinder(d / 2, depth + 1, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return rv.solids()[0] if len(rv.solids()) == 1 else rv


@part("milano_rotors123")
def rotors():
    """{名前: 形}: 第 1〜3 のローター・中ブタ・バルブキャップ・回転子・ストッパーゴム・ストッパー。"""
    import rotor_assy as RA
    import valve_row as VR
    from build123d import Plane, Pos

    rv = revolver()
    out = {n: sh for n, sh, _ in RA.parts(list(VALVES)) if not n.endswith("_revolver")}
    return {**out, **{f"{v}_revolver": Pos(VR.VALVES[v], 0, 0) * (rv.mirror(Plane.YZ) if v in RA.MIRRORED else rv) for v in VALVES}}


@part("milano_lever_links123")
def links():
    """{名前: 形}: 回転子の足の上とレバーの先の突起をつなぐ、ベアリング(玉・外輪 + 軸)と φ3 の連絡棒。"""
    import bearing as BR
    import bearing_on_valve2 as BV
    import lever2 as L
    import lever_assy as LA
    from build123d import Location, Plane, Vector

    out = {}
    for name in LEVERS:
        slot, valve, h, side = LA.LEVERS[name]
        h = L.BOSS_H if h is None else h
        loc, m = LA.lever_location(holder_location(), slot), L.tip_centre()
        end = L.THICK + h if side > 0 else -h  # 突起の端面(レバーの単品の z)
        c, o = (loc * Location((m.X, m.Y, z)) for z in (end + side * BR.BALL_H, end))
        n = (c.position - o.position).normalized()
        la, lb = BV.location(valve), Location(Plane(origin=c.position, x_dir=Vector(0, -1, 0).cross(n), z_dir=n))
        oa, ob, rod = BV._link_shapes(la, lb)
        out.update({f"{valve}_lever_bearing_ball": la * BR.bearing(), f"{valve}_lever_bearing_outer": oa,
                    f"{name}_bearing_ball": lb * BR.bearing(), f"{name}_bearing_outer": ob, f"{name}_link_rod": rod})
    return out


def parts():
    """{名前: 形}: 第 1〜3 レバーまわりの全部。"""
    return ferrules() | bases() | nuts() | levers() | rotors() | links()
