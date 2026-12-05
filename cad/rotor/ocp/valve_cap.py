"""バルブキャップ(底ブタ、valve cap、2026-12-05〜)。組立の座標(rotor.py と同じ): 軸は Z、ケースの開口側の端面が Z = 0。

- 円筒: Z = Z0 = -1.5〜Z1 = 3.5、外径 OD = 28。内側は M26 のめねじ。ねじは植込(ケースの上端の段 R 12.65、組立の Z 0〜4.5)と同じく、
  R THREAD_R = 12.65 の仮想の円筒面で表す(めねじとおねじは同じ面で接する。山は作らない)。
- 円板(2026-12-05): 円筒の下(Z の小さい側)に、φ DISC_D = 30、厚さ DISC_T = 2(Z -3.5〜-1.5。最初は 1.5)。
- ドーム(2026-12-05): 円板の下面(Z -3.5)から、φ DOME_D = 14 の円筒面 → R DOME_FILLET = 3 → 底、最下端 Z = DOME_Z = -8。
  底は平ら(球面の半径を無限大にしたもの): R の中心 (4, -5)。下部を球面にすると R の中心が上がり、穴の底の角 (6, -6.5) の肉厚が 0.5 を
  切るので、平らにした(穴の底の角から R まで 0.5、円筒面と穴の間 1、穴の底から底面まで 1.5)。
  (経過: φ14 の半球(下端 -10.5)→ 直径 15 の 1 つの球面(下端 -10、穴の底の角で 0.289)→ φ13 + R2 + 球面 R22.5(下端 -9、最小 0.5)
  → 下端 -8・R3・円筒 φ14 で今の形)
- 穴(2026-12-05): 中ブタ(ボス φ10、Z -6 まで)と当たらないよう、円板の上面(Z -1.5)から -Z へ φ HOLE_D = 12、深さ HOLE_DEPTH = 5
  (Z -6.5 まで、ドームの中へ入る)。
  (最初は円板の下に φ15 → 13 → 14・高さ 2 のボスを出し、その下面に半球を足したが、ボスの円筒は不要だった)

    python3 cad/valves/ocp/warm.py run cad/rotor/ocp/valve_cap.py
表示は第2植込組立・ローター・中ブタと一緒。
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import valve2_assy  # noqa: E402,F401  (import パスを整える)

Z0, Z1 = -1.5, 3.5
OD = 28.0
THREAD_R = 12.65  # M26 を表す仮想の円筒面(植込の valve_case と同じ)
DISC_D, DISC_T = 30.0, 2.0  # 下の円板(厚さ 1.5 → 2、2026-12-05)
DOME_D, DOME_Z, DOME_FILLET = 14.0, -8.0, 3.0  # 円板の下のドーム: 円筒面の径、最下端の Z、円筒面と底をつなぐ R
HOLE_D, HOLE_DEPTH = 12.0, 5.0  # 中ブタのボスの逃げの穴


def dome_profile(zb):
    """ドームの断面(XZ 平面、x = 半径)。zb: 円板の下面の Z。円筒面 → R → 平らな底。"""
    from build123d import CenterArc, Face, Line, Plane, Wire

    a, f = DOME_D / 2, DOME_FILLET
    zf = DOME_Z + f  # R の中心の高さ(底が平ら)
    edges = [Line((0, zb), (a, zb)), Line((a, zb), (a, zf)),
             CenterArc((a - f, zf), f, 0, -90),  # 円筒面との境から底との境へ
             Line((a - f, DOME_Z), (0, DOME_Z)), Line((0, DOME_Z), (0, zb))]
    return Plane.XZ * Face(Wire(edges))


def valve_cap():
    from build123d import Align, Axis, Cylinder, Pos, revolve

    al = (Align.CENTER, Align.CENTER, Align.MIN)
    ring = Pos(0, 0, Z0) * (Cylinder(OD / 2, Z1 - Z0, align=al) - Cylinder(THREAD_R, Z1 - Z0, align=al))
    disc = Pos(0, 0, Z0 - DISC_T) * Cylinder(DISC_D / 2, DISC_T, align=al)
    zb = Z0 - DISC_T  # 円板の下面
    dome = revolve(dome_profile(zb), Axis.Z)
    hole = Pos(0, 0, Z0) * Cylinder(HOLE_D / 2, HOLE_DEPTH, align=(Align.CENTER, Align.CENTER, Align.MAX))  # Z0 - HOLE_DEPTH〜Z0
    out = ring + disc + dome - hole
    return out.solids()[0] if len(out.solids()) == 1 else out


def main():
    from ocp_vscode import Camera

    import inner_cap as IC
    import rotor as R
    from bope_claude_cad.viewer import show

    parts = valve2_assy.build()
    r, ic, vc = R.rotor(), IC.inner_cap(), valve_cap()
    case = dict(parts)["valve2_case"]
    x = vc & case
    y = vc & ic
    w = vc & r
    print(f"valve cap: Z {DOME_Z:g}..{Z1:g}, OD {OD:g}, M26 as R {THREAD_R:g}; valid {vc.is_valid}, volume {vc.volume:.4f}; "
          f"distance to the case {vc.distance_to(case):.2e}, overlap {x.volume if x is not None else 0:.2e}; distance to the inner cap {vc.distance_to(ic):.4f} / the rotor {vc.distance_to(r):.4f}, overlap {y.volume if y is not None else 0:.4f}; overlap with the rotor {w.volume if w is not None else 0:.4f}")
    parts += [("rotor", r), ("inner_cap", ic), ("valve_cap", vc)]
    col = {"rotor": "#4080d0", "inner_cap": "#60c080", "valve_cap": "#c06080"}
    show(*[s for _, s in parts], names=[n for n, _ in parts],
         colors=[col.get(n, "#c8a040" if n.startswith("valve2_") else "#d8b860") for n, _ in parts], reset_camera=Camera.KEEP)


if __name__ == "__main__":
    main()
