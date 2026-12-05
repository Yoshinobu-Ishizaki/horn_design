"""バルブキャップ(底ブタ、valve cap、2026-12-05〜)。組立の座標(rotor.py と同じ): 軸は Z、ケースの開口側の端面が Z = 0。

- 円筒: Z = Z0 = -1.5〜Z1 = 3.5、外径 OD = 28。内側は M26 のめねじ。ねじは植込(ケースの上端の段 R 12.65、組立の Z 0〜4.5)と同じく、
  R THREAD_R = 12.65 の仮想の円筒面で表す(めねじとおねじは同じ面で接する。山は作らない)。
- 円板(2026-12-05): 円筒の下(Z の小さい側)に、φ DISC_D = 30、厚さ DISC_T = 2(Z -3.5〜-1.5。最初は 1.5)。
- ボス(2026-12-05): 円板の下面から -Z へ、φ BOSS_D = 14(15 → 13 → 14)、高さ BOSS_H = 2(Z -5.5〜-3.5)。
- ドーム(2026-12-05): ボスの下面に、ボスと同じ半径 7 の半球を足す(中心はボスの下面の中心 Z -5.5、下端 Z -12.5)。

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
BOSS_D, BOSS_H = 14.0, 2.0  # 円板の下のボス(φ15 → 13 → 14、2026-12-05)


def valve_cap():
    from build123d import Align, Cylinder, Pos, Sphere

    al = (Align.CENTER, Align.CENTER, Align.MIN)
    ring = Pos(0, 0, Z0) * (Cylinder(OD / 2, Z1 - Z0, align=al) - Cylinder(THREAD_R, Z1 - Z0, align=al))
    disc = Pos(0, 0, Z0 - DISC_T) * Cylinder(DISC_D / 2, DISC_T, align=al)
    boss = Pos(0, 0, Z0 - DISC_T - BOSS_H) * Cylinder(BOSS_D / 2, BOSS_H, align=al)
    zb = Z0 - DISC_T - BOSS_H  # ボスの下面
    dome = Pos(0, 0, zb) * (Sphere(BOSS_D / 2) & Cylinder(BOSS_D / 2, BOSS_D / 2, align=(Align.CENTER, Align.CENTER, Align.MAX)))  # 下向きの半球
    out = ring + disc + boss + dome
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
    print(f"valve cap: Z {Z0 - DISC_T - BOSS_H - BOSS_D / 2:g}..{Z1:g}, OD {OD:g}, M26 as R {THREAD_R:g}; valid {vc.is_valid}, volume {vc.volume:.4f}; "
          f"distance to the case {vc.distance_to(case):.2e}, overlap {x.volume if x is not None else 0:.2e}; distance to the inner cap {vc.distance_to(ic):.4f}, overlap {y.volume if y is not None else 0:.4f}; overlap with the rotor {w.volume if w is not None else 0:.4f}")
    parts += [("rotor", r), ("inner_cap", ic), ("valve_cap", vc)]
    col = {"rotor": "#4080d0", "inner_cap": "#60c080", "valve_cap": "#c06080"}
    show(*[s for _, s in parts], names=[n for n, _ in parts],
         colors=[col.get(n, "#c8a040" if n.startswith("valve2_") else "#d8b860") for n, _ in parts], reset_camera=Camera.KEEP)


if __name__ == "__main__":
    main()
