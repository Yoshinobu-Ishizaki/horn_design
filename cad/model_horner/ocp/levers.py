"""model_horner のレバーまわり: 第 1 植込の回転子まわりと、第 1 レバーのベアリング・連絡棒(2026-12-21 ユーザー指示
「干渉を見ながら設計するために、1 レバーと連絡棒、回転子を配置」)。作りは model_a103 の valve_layout._b_rotors123・_b_lever123_links と同じ
(horner の第 1〜3 植込・支持台・レバーの形は a103 と同じ)。

共通のモジュールの値の書き換え(第 1〜3 レバーの腕 LEVER_ARM・指板の長さ、レバー支持台の板の長さ、回転子の高さ +2.5)は、このモジュールを
import したときに 1 度だけ行う(setup)。部品の関数(@part)の中で書き換えると、キャッシュの判定のとき(書き換える前)と作ったときで
値が違い、毎回作り直しになる(.claude/skills/claude_cad_general/references/speedup.md の 0)。
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for _p in (HERE, ROOT / "cad/valves/ocp", ROOT / "src", ROOT / "cad/lever/ocp", ROOT / "cad/lever_base/ocp", ROOT / "cad/lever_holder/ocp",
           ROOT / "cad/lever_bearing/ocp", ROOT / "cad/rotor/ocp"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from shape_cache import part  # noqa: E402

REVOLVER123_EXTRA = 2.5  # 第 1〜3 の回転子を軸の先端の側(+Z)へ高くする量(a103 と同じ)
REVOLVER123_CBORE = (8.0, 2.5)  # 回転子の中央の円筒の、先端の側の端面からのザグリ(径、深さ。a103 と同じ)
ROTOR_VALVES = ("valve1",)  # 回転子まわりを置く植込
LINK_LEVERS = ("lever1",)  # ベアリング・連絡棒を置くレバー(lever_assy.LEVERS の名前)


def setup():
    """共通のモジュールの値を horner の値にする(import のときに 1 度。何度呼んでも同じ)。"""
    import finger_plate as F
    import lever2 as L
    import lever_base as LB
    import revolver as RV

    import model_horner as MH
    import valve_layout as VL

    for k, v in MH.LEVER_ARM.items():
        setattr(L, k, v)
    F.PLATE_L = MH.FINGER_PLATE_L
    LB.BAR_L = VL.LEVER_BASE_BAR_L
    if not hasattr(RV, "_Z1_202611"):
        RV._Z1_202611 = RV.Z1
    RV.Z1 = RV._Z1_202611 + REVOLVER123_EXTRA


@part("horner_rotors123")
def rotors(valves=ROTOR_VALVES):
    """[(名前, 形)]: 植込のローター・中ブタ・バルブキャップ・回転子・ストッパーゴム 2 つ・ストッパー(cad/rotor の rotor_assy.parts、第 1 は反転)。
    回転子は高さ +REVOLVER123_EXTRA とザグリで作り直す(a103 の _b_rotors123 と同じ)。"""
    from build123d import Align, Cylinder, Plane, Pos

    import revolver as RV
    import rotor_assy as RA
    import valve_row as VR

    rv = RV.revolver() - Pos(0, 0, RV.Z1 - REVOLVER123_CBORE[1]) * Cylinder(REVOLVER123_CBORE[0] / 2, REVOLVER123_CBORE[1] + 1, align=(Align.CENTER, Align.CENTER, Align.MIN))
    rv = rv.solids()[0] if len(rv.solids()) == 1 else rv
    out = [(n, sh) for n, sh, _ in RA.parts(list(valves)) if not n.endswith("_revolver")]
    for v in valves:
        s = rv.mirror(Plane.YZ) if v in RA.MIRRORED else rv
        out.append((f"{v}_revolver", Pos(VR.VALVES[v], 0, 0) * s))
    print(f"rotors {', '.join(valves)}: revolver Z {RV.Z0:g}..{RV.Z1:g} (+{REVOLVER123_EXTRA:g}), counterbore D {REVOLVER123_CBORE[0]:g} x {REVOLVER123_CBORE[1]:g}")
    return out


@part("horner_lever_links")
def lever_links(levers=LINK_LEVERS):
    """[(名前, 形)]: レバーと回転子をつなぐベアリング(玉・外輪+軸)と φ3 の連絡棒(a103 の _b_lever123_links と同じ。cad/lever_bearing の
    bearing_on_valve2: 回転子側の玉は足の上のボス、レバー側の玉はレバーの先端の突起の端面)。レバーの位置は horner のレバーホルダ。"""
    import numpy as np
    from build123d import Location, Plane, Vector

    import bearing as BR
    import bearing_on_valve2 as BV
    import lever2 as L
    import lever_assy as LA

    import valve_layout as VL

    hloc = VL.lever_holder_location()
    out = []
    for name in levers:
        slot, valve, h, side = LA.LEVERS[name]
        h = L.BOSS_H if h is None else h
        lloc = LA.lever_location(hloc, slot)
        m = L.tip_centre()
        end = L.THICK + h if side > 0 else -h  # 突起の端面(レバーの単品の z)
        c = lloc * Location((m.X, m.Y, end + side * BR.BALL_H))
        o = lloc * Location((m.X, m.Y, end))
        n = (c.position - o.position).normalized()
        lb = Location(Plane(origin=c.position, x_dir=Vector(0, -1, 0).cross(n), z_dir=n))
        la = BV.location(valve)
        oa, ob, rod = BV._link_shapes(la, lb)
        a, b = np.array(list(la.position)), np.array(list(lb.position))
        print(f"{name} link: rotor-side ball {np.round(a, 3).tolist()}, lever-side ball {np.round(b, 3).tolist()}, A-B {np.linalg.norm(b - a):.3f}, "
              f"rod {np.linalg.norm(b - a) - 2 * BR.ROD_END:.3f}")
        out += [(f"{valve}_lever_bearing_ball", la * BR.bearing()), (f"{valve}_lever_bearing_outer", oa),
                (f"{name}_bearing_ball", lb * BR.bearing()), (f"{name}_bearing_outer", ob), (f"{name}_link_rod", rod)]
    return out


def v4_offset():
    """model202611 の第 4 植込 → horner の第 4 植込の平行移動 (dx, dy, dz)(valve_layout の第 4 の置き方と同じ)。"""
    import valve_layout as VL

    return (VL.V4_X - VL.V4_X_202611, VL.V4_Y, VL.V4_DZ)


def v4_ball_a():
    """第 4 の回転子側のベアリングの球の中心 A(model202611 の cad/lever の lever4.ball_a を v4_offset だけ動かす。回転子は +REVOLVER123_EXTRA)。"""
    import lever4 as L4

    return tuple(float(a + o) for a, o in zip(L4.ball_a(), v4_offset()))


@part("horner_rotor4")
def rotor4():
    """[(名前, 形)]: 第 4 植込のローター・中ブタ・バルブキャップ・回転子(両側に腕)・ストッパーゴム・ストッパー(cad/rotor の rotor_assy.parts の
    valve4、−90° 回した形)を horner の第 4 の位置へ。回転子側のベアリングの玉も(2026-12-21 ユーザー指示「先に V4 に回転子とベアリングを載せた方が
    設計しやすいかも?」)。回転子の高さは第 1〜3 と同じ +REVOLVER123_EXTRA(setup)。"""
    from build123d import Pos

    import bearing as BR
    import rotor_assy as RA

    d = Pos(*v4_offset())
    out = [(n, d * sh) for n, sh, _ in RA.parts(["valve4"])]
    a = v4_ball_a()
    out.append(("valve4_lever_bearing_ball", Pos(*a) * BR.bearing()))
    print(f"rotor 4: moved by {v4_offset()}, rotor-side ball A {[round(v, 3) for v in a]}")
    return out


def parts():
    return rotors() + lever_links() + rotor4()


setup()
