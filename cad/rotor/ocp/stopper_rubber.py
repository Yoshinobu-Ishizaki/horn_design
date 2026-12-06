"""回転ストッパーゴム(2026-12-05〜)。回転子(revolver.py)の足に当てて回転を止める。組立の座標は rotor.py と同じ。

- φ D = 5(6 → 5 2026-12-06)、高さ H = 6 の円筒。中心は、回転子の足(φ4)の中心を通る円(中心 (0, 0)、半径 = 足の中心の軸からの距離 10。
  回転子の STOP_DIST、最初は 8.5)の上で、足に接する位置(中心どうしの距離 = 2 + 3 = 5、円周上の角度の差 2·asin(5 / 20) = 28.96°)
  のうち、x が足より小さく y > 0 の側(角度 45° + 28.96° = 73.96°、中心 (2.763, 9.611))。
- もう 1 つ(2026-12-05): XZ 平面に対称な位置(中心 (2.763, -9.611))。回転の反対側の止め。
- 高さの位置は指示がないので、ケースのフランジの面(組立の Z 50.5、ケースの座標の z = -3.5)に載せた(Z 50.5〜56.5)。

    python3 cad/valves/ocp/warm.py run cad/rotor/ocp/stopper_rubber.py
表示は第2植込組立・ローター・中ブタ・バルブキャップ・回転子と一緒。
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import valve2_assy  # noqa: E402,F401  (import パスを整える)

D, H = 5.0, 6.0  # D 6 → 5(2026-12-06)
Z0 = 47.0 + 3.5  # ケースのフランジの面(組立の Z)


def centre():
    import revolver as RV

    r = RV.FOOT_DIST
    d = RV.FOOT_D / 2 + D / 2  # 足と接する中心どうしの距離
    a = math.radians(45.0) + 2 * math.asin(d / (2 * r))  # 足(45°)から反時計回り(x が小さく y > 0 の側)
    return r * math.cos(a), r * math.sin(a), math.degrees(a)


def stopper_rubber():
    from build123d import Align, Cylinder, Pos

    x, y, _ = centre()
    return Pos(x, y, Z0) * Cylinder(D / 2, H, align=(Align.CENTER, Align.CENTER, Align.MIN))


def stopper_rubbers():
    """[(名前, 形)]: 足に接する 1 つと、XZ 平面に対称な 1 つ。"""
    from build123d import Plane

    s = stopper_rubber()
    return [("stopper_rubber_1", s), ("stopper_rubber_2", s.mirror(Plane.XZ))]


def main():
    from ocp_vscode import Camera

    import inner_cap as IC
    import revolver as RV
    import rotor as R
    import valve_cap as VC
    from bope_claude_cad.viewer import show

    parts = valve2_assy.build()
    rv, sr = RV.revolver(), stopper_rubber()
    case = dict(parts)["valve2_case"]
    x, y, a = centre()
    o1, o2 = sr & rv, sr & case
    print(f"stopper rubber: D {D:g}, H {H:g}, Z {Z0:g}..{Z0 + H:g}, centre ({x:.4f}, {y:.4f}) at {a:.2f} deg on R {RV.FOOT_DIST:g}; valid {sr.is_valid}, volume {sr.volume:.4f}; "
          f"revolver distance {sr.distance_to(rv):.2e} overlap {o1.volume if o1 is not None else 0:.2e}; case distance {sr.distance_to(case):.2e} overlap {o2.volume if o2 is not None else 0:.2e}")
    srs = stopper_rubbers()
    for n, s in srs[1:]:
        o3, o4 = s & rv, s & case
        print(f"{n}: centre ({s.center().X:.4f}, {s.center().Y:.4f}); revolver distance {s.distance_to(rv):.4f} overlap {o3.volume if o3 is not None else 0:.2e}; "
              f"case distance {s.distance_to(case):.2e} overlap {o4.volume if o4 is not None else 0:.2e}")
    parts += [("rotor", R.rotor()), ("inner_cap", IC.inner_cap()), ("valve_cap", VC.valve_cap()), ("revolver", rv)] + srs
    col = {"rotor": "#4080d0", "inner_cap": "#60c080", "valve_cap": "#c06080", "revolver": "#a060d0", "stopper_rubber_1": "#303030", "stopper_rubber_2": "#303030"}
    show(*[s for _, s in parts], names=[n for n, _ in parts],
         colors=[col.get(n, "#c8a040" if n.startswith("valve2_") else "#d8b860") for n, _ in parts], reset_camera=Camera.KEEP)


if __name__ == "__main__":
    main()
