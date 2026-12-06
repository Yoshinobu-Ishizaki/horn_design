"""ストッパー(回転ストッパーゴムのホルダー、2026-12-05〜)。組立の座標は rotor.py と同じ。

- 2 つのゴム(stopper_rubber.py)と同心で同じ高さ(Z 50.5〜56.5)の、外径 OD = 6.5(最初は 7、7.5 → 6.5 2026-12-06)の円筒。中はゴム(φ5)の分を抜く(厚さ 0.75 の筒)。
- V 字のカット(2026-12-05): 足に当たるゴム(stopper_rubber_1、y > 0)で、ゴムの中心から回転子の足(φ4)の中心へ向かう線に対称に、
  内角 V_ANGLE = 150° の V 字(頂点はゴムの中心)の内側の筒を切り取り、ゴムと足が接するようにする。もう 1 つ(y < 0)は XZ 平面に対称な形。
- C 型の部分(2026-12-05): 2 つのホルダーを、植込の中心を中心とする 2 つの同心円の間の円弧でつなぐ。内側の円は φ7.5 の筒の内側に、
  外側の円は外側に接する(半径 10 ∓ 3.75 = 6.25〜13.75)。厚さは Z 方向に C_T = 2(ケースのフランジの面から、Z 50.5〜52.5)。
  円弧は X < 0 の側を通り、2 つのゴムの中心の角度(±73.96°)の間。(最初は厚さを半径方向と取り違え、半径 9〜11・高さ 6 にしていた)
- 穴(2026-12-05): 軸から HOLE_R = 9(最初は C 型の部分の幅の中央の円、半径 10)の円の上の (-a, a)・(-a, -a)(135°・225°、a = 6.364)に
  φ HOLE_D = 3.5 の通し穴(Z 方向)。植込の φ3 の穴と同心。
  ゴムと重なる所はゴムの分を抜く。

    python3 cad/valves/ocp/warm.py run cad/rotor/ocp/stopper.py
表示は第2植込組立・ローター・中ブタ・バルブキャップ・回転子・ゴムと一緒。
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import valve2_assy  # noqa: E402,F401  (import パスを整える)

OD = 6.5  # 7 → 7.5(2026-12-05)→ 6.5(2026-12-06、ゴム φ5 に合わせて。厚さ 0.75 のまま)
V_ANGLE = 150.0  # 足の側の V 字のカットの内角
C_T = 2.0  # C 型の部分の厚さ(Z 方向)
HOLE_D, HOLE_R = 3.5, 9.0  # C 型の部分の穴(135°・225°): 径、軸からの距離(10 → 9、2026-12-05。植込の φ3 の穴と同心)


def stopper():
    from build123d import Align, Cylinder, Plane, Pos

    import stopper_rubber as SR

    rs = SR.stopper_rubbers()
    c = rs[0][1].center()
    s = Pos(c.X, c.Y, SR.Z0) * Cylinder(OD / 2, SR.H, align=(Align.CENTER, Align.CENTER, Align.MIN)) - rs[0][1] - v_cut()
    out = s + s.mirror(Plane.XZ) + c_part() - rs[0][1] - rs[1][1]
    for x, y in hole_xy():
        out = out - Pos(x, y, SR.Z0 - 1) * Cylinder(HOLE_D / 2, SR.H + 2, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return out.solids()[0] if len(out.solids()) == 1 else out


def hole_xy():
    """C 型の部分の穴の中心(XY): 半径 HOLE_R、135° と 225°。"""
    import math

    a = HOLE_R / math.sqrt(2)
    return [(-a, a), (-a, -a)]


def c_part():
    """2 つのホルダーをつなぐ C 型の部分(X < 0 の側の円弧、ゴムの中心の角度の間)。"""
    import math

    from build123d import Align, Cylinder, Polygon, Pos, extrude

    import revolver as RV
    import stopper_rubber as SR

    cr = RV.FOOT_DIST  # ゴムの中心の円の半径
    _, _, ang = SR.centre()
    al = (Align.CENTER, Align.CENTER, Align.MIN)
    ring = Pos(0, 0, SR.Z0) * (Cylinder(cr + OD / 2, C_T, align=al) - Cylinder(cr - OD / 2, C_T, align=al))  # 筒の内側・外側に接する同心円、Z 方向に厚さ C_T
    big = 3 * cr
    pts = [(0, 0)] + [(big * math.cos(math.radians(a)), big * math.sin(math.radians(a))) for a in (-ang, -ang / 2, 0, ang / 2, ang)]
    return ring - Pos(0, 0, SR.Z0 - 1) * extrude(Polygon(*pts, align=None), SR.H + 2)  # X > 0 の側(-ang〜ang)を除く


def v_cut():
    """足に当たるゴムの側の V 字(頂点はゴムの中心、足の中心へ向かう線に対称、内角 V_ANGLE)の柱。"""
    import math

    from build123d import Polygon, Pos, extrude

    import revolver as RV
    import stopper_rubber as SR

    cx, cy, _ = SR.centre()
    f = RV.FOOT_DIST / 2**0.5  # 足の中心 (f, f)
    a = math.atan2(f - cy, f - cx)
    h, L = math.radians(V_ANGLE / 2), 20.0
    pts = [(cx, cy), (cx + L * math.cos(a - h), cy + L * math.sin(a - h)), (cx + L * math.cos(a + h), cy + L * math.sin(a + h))]
    return Pos(0, 0, SR.Z0 - 1) * extrude(Polygon(*pts, align=None), SR.H + 2)


def main():
    from ocp_vscode import Camera

    import inner_cap as IC
    import revolver as RV
    import rotor as R
    import stopper_rubber as SR
    import valve_cap as VC
    from bope_claude_cad.viewer import show

    parts = valve2_assy.build()
    rv, st = RV.revolver(), stopper()
    case = dict(parts)["valve2_case"]
    o1, o2 = st & rv, st & case
    print(f"stopper: OD {OD:g}, Z {SR.Z0:g}..{SR.Z0 + SR.H:g}, around the 2 rubbers; solids {len(st.solids())}, valid {st.is_valid}, volume {st.volume:.4f}; "
          f"revolver distance {st.distance_to(rv):.2e} overlap {o1.volume if o1 is not None else 0:.4f}; case distance {st.distance_to(case):.2e} overlap {o2.volume if o2 is not None else 0:.2e}")
    parts += [("rotor", R.rotor()), ("inner_cap", IC.inner_cap()), ("valve_cap", VC.valve_cap()), ("revolver", rv)] + SR.stopper_rubbers() + [("stopper", st)]
    col = {"rotor": "#4080d0", "inner_cap": "#60c080", "valve_cap": "#c06080", "revolver": "#a060d0", "stopper_rubber_1": "#303030", "stopper_rubber_2": "#303030", "stopper": "#e0e0e0"}
    show(*[s for _, s in parts], names=[n for n, _ in parts],
         colors=[col.get(n, "#c8a040" if n.startswith("valve2_") else "#d8b860") for n, _ in parts], reset_camera=Camera.KEEP)


if __name__ == "__main__":
    main()
