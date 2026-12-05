"""回転子(revolver、2026-12-05〜)。ローターの +Z 側の軸の先(カットした部分)にはめる。組立の座標は rotor.py と同じ。

- 円筒: Z = Z0 = 58.5〜Z1 = 69、外径 OD = 10(最初は 11)。
- 腕の先の円筒(2026-12-05): 中心は 45° の線上 (c, c)、軸からの距離 PIN_DIST = 7.5(c = 5.303)、半径 PIN_R = 3、同じ Z 範囲。
  本体(R 5)と 0.5 重なってつながる。(最初は中心 (7.5, 7.5) としたが、指示の間違いで距離 7.5 に訂正)
- 足(2026-12-05): 腕の先の円筒の下(Z の小さい側)へ、φ FOOT_D = 4・長さ FOOT_L = 7(Z 51.5〜58.5)。中心 (f, f) は、いちばん外側が
  腕の先の円筒(φ6)と同じ(軸から 10.5)になる位置: 軸から 8.5、f = 6.0104。
- 中の穴: ローターの軸と同じ形(テーパ R = 3.75 + (47 - Z)·tan 1.73° を Z 69 まで延長、3 面のカットも同じ面)。すき間 0。

    python3 cad/valves/ocp/warm.py run cad/rotor/ocp/revolver.py
表示は第2植込組立・ローター・中ブタ・バルブキャップと一緒。
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import valve2_assy  # noqa: E402,F401  (import パスを整える)

Z0, Z1 = 58.5, 69.0
OD = 10.0  # 11 → 10(2026-12-05)
PIN_DIST, PIN_R = 7.5, 3.0  # 腕の先の円筒: 中心からの距離(45° の線上 (c, c))、半径
PIN_C = (PIN_DIST / 2**0.5, PIN_DIST / 2**0.5)
FOOT_D, FOOT_L = 4.0, 7.0  # 足: 径、長さ(-Z へ)
FOOT_DIST = PIN_DIST + PIN_R - FOOT_D / 2  # 足の中心の軸からの距離(外側を腕の先の円筒にそろえる)


def hole():
    """ローターの軸と同じ形の穴(Z0 - 1〜Z1 + 1)。"""
    from build123d import Align, Cone, Pos

    import rotor as R

    a, b = Z0 - 1, Z1 + 1
    cone = Pos(0, 0, a) * Cone(R.shaft_r(a), R.shaft_r(b), b - a, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return cone - R.flats(a - 1, b + 1)


def revolver():
    from build123d import Align, Cylinder, Pos

    al = (Align.CENTER, Align.CENTER, Align.MIN)
    out = Pos(0, 0, Z0) * Cylinder(OD / 2, Z1 - Z0, align=al) - hole()
    out = out + Pos(PIN_C[0], PIN_C[1], Z0) * Cylinder(PIN_R, Z1 - Z0, align=al)
    f = FOOT_DIST / 2**0.5
    out = out + Pos(f, f, Z0) * Cylinder(FOOT_D / 2, FOOT_L, align=(Align.CENTER, Align.CENTER, Align.MAX))  # 足
    return out.solids()[0] if len(out.solids()) == 1 else out


def main():
    from ocp_vscode import Camera

    import inner_cap as IC
    import rotor as R
    import valve_cap as VC
    from bope_claude_cad.viewer import show

    parts = valve2_assy.build()
    r, rv = R.rotor(), revolver()
    case = dict(parts)["valve2_case"]
    x = rv & r
    print(f"revolver: Z {Z0:g}..{Z1:g}, OD {OD:g}; hole = rotor shaft (taper extended to Z {Z1:g}: D {2 * R.shaft_r(Z0):.4f} -> {2 * R.shaft_r(Z1):.4f}, 3 flats); "
          f"solids {len(rv.solids())}, valid {rv.is_valid}, volume {rv.volume:.4f}; distance to the rotor {rv.distance_to(r):.2e}, overlap {x.volume if x is not None else 0:.2e}; "
          f"distance to the case {rv.distance_to(case):.4f}")
    parts += [("rotor", r), ("inner_cap", IC.inner_cap()), ("valve_cap", VC.valve_cap()), ("revolver", rv)]
    col = {"rotor": "#4080d0", "inner_cap": "#60c080", "valve_cap": "#c06080", "revolver": "#a060d0"}
    show(*[s for _, s in parts], names=[n for n, _ in parts],
         colors=[col.get(n, "#c8a040" if n.startswith("valve2_") else "#d8b860") for n, _ in parts], reset_camera=Camera.KEEP)


if __name__ == "__main__":
    main()
