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


def v4_ball_a_placed():
    """第 4 の回転子側の玉の中心 A(Vector): 反転(VL.v4_flip)・移動・回転子と同じ回転(ROTOR4_FLAT_CW)をした後(2026-12-22)。"""
    from build123d import Pos, Rot

    import lever4 as L4
    import valve_layout as VL

    ax = Pos(VL.V4_X, VL.V4_Y, 0)
    return (ax * Rot(0, 0, ROTOR4_FLAT_CW) * ax.inverse() * Pos(*v4_offset()) * VL.v4_flip() * Pos(*L4.ball_a())).position


ROTOR4_PASS_ROT_B = 90.0  # 第 4 のローターの B 管の階(単品の Z_B 34。反転して horner では −Z 側の 1 階、Z 34)の通路を Z まわりに回す角度(2026-12-22)


def _rotor4(flat_rot):
    """第 4 のローター(単品の座標)。cad/rotor の rotor.rotor と同じ作り方で、B 管の階の通路だけ ROTOR4_PASS_ROT_B 回す(2026-12-22 ユーザー指示「第 4 ローターの
    ポートの方向を変更。−Z 側の階は 90 度回して、2 階と 1 階で 90 度向きの違うようにする」)。通路は XZ・YZ 平面に対称なので ±90° は同じ形。
    rotor.py は第 1〜3・model202611・a103 と共通なので書き換えない。"""
    from build123d import Align, Cone, Cylinder, Plane, Pos, Rot

    import rotor as R

    body = Pos(0, 0, R.Z0) * Cone(R.bore_r(R.Z0), R.bore_r(R.Z1), R.Z1 - R.Z0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    z2 = R.shaft_end()
    body = body + Pos(0, 0, R.Z1) * Cone(R.shaft_r(R.Z1), R.shaft_r(z2), z2 - R.Z1, align=(Align.CENTER, Align.CENTER, Align.MIN))
    r2a, r2b = R.shaft2_r()
    body = body + Pos(0, 0, R.Z0 - R.SHAFT2_L) * Cone(r2b, r2a, R.SHAFT2_L, align=(Align.CENTER, Align.CENTER, Align.MIN))
    al = (Align.CENTER, Align.CENTER, Align.MIN)
    body = body - Pos(0, 0, R.Z0) * (Cylinder(R.RELIEF_OD / 2, R.RELIEF_DEPTH, align=al) - Cylinder(R.RELIEF_ID / 2, R.RELIEF_DEPTH, align=al))
    body = body - Pos(0, 0, R.Z1 - R.RELIEF_DEPTH) * (Cylinder(R.RELIEF2_OD / 2, R.RELIEF_DEPTH, align=al) - Cylinder(R.RELIEF_ID / 2, R.RELIEF_DEPTH, align=al))
    body = body - R.flats(rot=flat_rot)
    for z, rot in ((R.Z_F, 0.0), (R.Z_B, ROTOR4_PASS_ROT_B)):
        pa = R.passage(z)
        body = body - Rot(0, 0, rot) * (pa + pa.mirror(Plane.XZ))
    return body.solids()[0] if len(body.solids()) == 1 else body


ROTOR4_FLAT_CW = -45.0  # 第 4 のローターの軸のかまぼこ切り欠き・回転子・回転子側の玉を、−Z(軸の先の側)から見て時計回りに回す角度(2026-12-22 に 45、同日「ローターの回転子と切り欠きを時計回りに 90 度」→「反対方向だった」で −90)
ROTOR4_STOPPER_CW = -45.0  # 第 4 のストッパー・ストッパーゴムを、−Z から見て時計回りに回す角度(逆方向に 45°、2026-12-22)


@part("horner_rotor4")
def rotor4():
    """[(名前, 形)]: 第 4 植込のローター・中ブタ・バルブキャップ・回転子(両側に腕)・ストッパーゴム・ストッパー(cad/rotor の rotor_assy.parts の
    valve4、−90° 回した形)を horner の第 4 の位置へ。回転子側のベアリングの玉も(2026-12-21 ユーザー指示「先に V4 に回転子とベアリングを載せた方が
    設計しやすいかも?」)。回転子の高さは第 1〜3 と同じ +REVOLVER123_EXTRA(setup)。"""
    from build123d import Pos

    import bearing as BR
    import rotor_assy as RA
    import valve_layout as VL

    # 2026-12-22 ユーザー指示「反転により当然、キャップや回転子も反対に付きます」: ケース(VL.v4_case)と同じ反転(VL.v4_flip)をしてから動かす
    d = Pos(*v4_offset()) * VL.v4_flip()
    out = [(n, d * sh) for n, sh, _ in RA.parts(["valve4"])]
    # ローターの軸のかまぼこ切り欠きを、軸の先の側(−Z)から見て時計回りに ROTOR4_FLAT_CW 度(2026-12-22 ユーザー指示「4 ローターのかまぼこ切り欠きを
    # 時計回しに 45 度する」)。−Z から見て時計回り = ワールドの +Z まわりに +45°。v4_flip(X 軸まわりの 180°)で、ローターの単品の Z まわりは
    # ワールドでは向きが逆になるので、単品では −45°(rotor.FLAT_ROT_V4 −90° → −135°)。
    # 回転子・回転子側の玉も同じだけ回す(同日「回転子も合わせて回転」)。ストッパー・ストッパーゴムは逆向きに ROTOR4_STOPPER_CW(同日「ストッパーは逆方向に 45 度」。
    # −Z から見て反時計回り = ワールドの +Z まわり −45°)。どちらも第 4 の軸(ワールドの (V4_X, V4_Y))まわり
    import rotor as R
    import valve_row as VR
    from build123d import Rot

    ax = Pos(VL.V4_X, VL.V4_Y, 0)

    def spin(cw):  # −Z から見て時計回りに cw 度 = ワールドの +Z まわり +cw
        return ax * Rot(0, 0, cw) * ax.inverse()

    for i, (n, sh) in enumerate(out):
        if n == "valve4_rotor":
            out[i] = (n, d * Pos(VR.VALVES["valve4"], 0, 0) * _rotor4(R.FLAT_ROT_V4 - ROTOR4_FLAT_CW))
        elif n == "valve4_revolver":
            out[i] = (n, spin(ROTOR4_FLAT_CW) * sh)
        elif n in ("valve4_stopper", "valve4_stopper_rubber_1", "valve4_stopper_rubber_2"):
            out[i] = (n, spin(-ROTOR4_STOPPER_CW) * sh)
    p = v4_ball_a_placed()  # 玉は上下に対称(球を ±Z で切った形)なので、位置だけ動かす
    out.append(("valve4_lever_bearing_ball", Pos(p) * BR.bearing()))
    print(f"rotor 4: flipped and moved by {v4_offset()}, rotor-side ball A {[round(v, 3) for v in (p.X, p.Y, p.Z)]}")
    return out


@part("horner_lever4_link")
def lever4_link():
    """[(名前, 形)]: 第 4 レバーのベアリングと連絡棒(2026-12-22 ユーザー指示「ベアリングと連絡棒を配置。z = −3.5 にベアリングを乗せる」)。
    レバー側の玉 B: 第 4 レバーの分岐の直線の末端(z −3.5 の端面、horner_lever4.BRANCH_END_Z)に切り口の面を当てて下に吊る(中心は z −3.5 − BALL_H)。
    回転子側の玉 A は rotor4 の玉(v4_ball_a_placed)。外輪+軸と φ3 の連絡棒は第 1〜3 と同じ(bearing_on_valve2._link_shapes、まっすぐ)。"""
    import numpy as np
    from build123d import Pos

    import bearing as BR
    import bearing_on_valve2 as BV
    import horner_lever4 as HL4

    _, _, info = HL4.l_curve()
    b1 = info["b1"]
    a = v4_ball_a_placed()
    la = Pos(a)
    lb = Pos(float(b1[0]), float(b1[1]), float(b1[2]) - BR.BALL_H)
    oa, ob, rod = BV._link_shapes(la, lb)
    pa, pb = np.array(list(la.position)), np.array(list(lb.position))
    print(f"lever4 link: rotor-side ball A {np.round(pa, 3).tolist()}, lever-side ball B {np.round(pb, 3).tolist()} (cut face z {b1[2]:g}), "
          f"A-B {np.linalg.norm(pb - pa):.3f}, rod {np.linalg.norm(pb - pa) - 2 * BR.ROD_END:.3f}")
    return [("valve4_lever_bearing_outer", oa), ("lever4_bearing_ball", lb * BR.bearing()), ("lever4_bearing_outer", ob), ("lever4_link_rod", rod)]


def parts():
    return rotors() + lever_links() + rotor4() + lever4_link()


setup()
