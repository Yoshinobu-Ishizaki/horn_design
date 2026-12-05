"""中ブタ(inner cap、2026-12-05〜)。組立の座標(rotor.py と同じ): 軸は Z、ケースの開口側の端面が Z = 0。

- 円板: ローターの反対側の軸(-Z 側)の側で、ケースの Z = 0 の面に接する。厚さ T = 1.5(Z -1.5〜0)、外径 OD = 25。

    python3 cad/valves/ocp/warm.py run cad/rotor/ocp/inner_cap.py
表示は第2植込組立・ローターと一緒。
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import valve2_assy  # noqa: E402,F401  (import パスを整える)

T, OD = 1.5, 25.0


def inner_cap():
    from build123d import Align, Cylinder

    return Cylinder(OD / 2, T, align=(Align.CENTER, Align.CENTER, Align.MAX))  # Z -T〜0


def main():
    from ocp_vscode import Camera

    import rotor as R
    from bope_claude_cad.viewer import show

    parts = valve2_assy.build()
    r, c = R.rotor(), inner_cap()
    case = dict(parts)["valve2_case"]
    x = c & r
    print(f"inner cap: OD {OD:g}, thickness {T:g}, Z {-T:g}..0; valid {c.is_valid}, volume {c.volume:.4f}; "
          f"distance to the case {c.distance_to(case):.2e}; overlap with the rotor (shaft) {x.volume if x is not None else 0:.4f}")
    parts += [("rotor", r), ("inner_cap", c)]
    col = ["#c8a040" if n.startswith("valve2_") else "#4080d0" if n == "rotor" else "#60c080" if n == "inner_cap" else "#d8b860" for n, _ in parts]
    show(*[s for _, s in parts], names=[n for n, _ in parts], colors=col, reset_camera=Camera.KEEP)


if __name__ == "__main__":
    main()
