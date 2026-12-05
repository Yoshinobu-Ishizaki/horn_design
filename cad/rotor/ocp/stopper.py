"""ストッパー(回転ストッパーゴムのホルダー、2026-12-05〜)。組立の座標は rotor.py と同じ。

- 2 つのゴム(stopper_rubber.py)と同心で同じ高さ(Z 50.5〜56.5)の、外径 OD = 7.5(最初は 7)の円筒。中はゴム(φ6)の分を抜く(厚さ 0.75 の筒)。
- V 字のカット(2026-12-05): 足に当たるゴム(stopper_rubber_1、y > 0)で、ゴムの中心から回転子の足(φ4)の中心へ向かう線に対称に、
  内角 V_ANGLE = 150° の V 字(頂点はゴムの中心)の内側の筒を切り取り、ゴムと足が接するようにする。もう 1 つ(y < 0)は XZ 平面に対称な形。

    python3 cad/valves/ocp/warm.py run cad/rotor/ocp/stopper.py
表示は第2植込組立・ローター・中ブタ・バルブキャップ・回転子・ゴムと一緒。
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import valve2_assy  # noqa: E402,F401  (import パスを整える)

OD = 7.5  # 7 → 7.5(2026-12-05)
V_ANGLE = 150.0  # 足の側の V 字のカットの内角


def stopper():
    from build123d import Align, Cylinder, Plane, Pos

    import stopper_rubber as SR

    rs = SR.stopper_rubbers()
    c = rs[0][1].center()
    s = Pos(c.X, c.Y, SR.Z0) * Cylinder(OD / 2, SR.H, align=(Align.CENTER, Align.CENTER, Align.MIN)) - rs[0][1] - v_cut()
    return s + s.mirror(Plane.XZ)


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
