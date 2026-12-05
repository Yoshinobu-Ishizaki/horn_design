"""ローター(第2植込、2026-12-05〜)。組立の座標: 軸は Z(x = y = 0)、ケースの開口側の端が Z = 0。

- 本体: F 管の階(1 階、Z = 17)の 8.5 手前 Z = Z0 = 8.5 から Z = Z1 = 47 まで、ケースの内径のテーパ面に沿う円錐台(中実)。
  外径 = 内径(隙間 0)。内径のテーパ面は Z = 0 で R 11、テーパ 1.73°(valve_case)。

    python3 cad/valves/ocp/warm.py run cad/rotor/ocp/rotor.py
表示は第2植込組立(valve2_assy)と一緒。
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import valve2_assy  # noqa: E402,F401  (import パスを整える)

Z_F = 17.0  # F 管の階(1 階)
Z0, Z1 = Z_F - 8.5, 47.0


def bore_r(z):
    """組立の Z での、ケースの内径のテーパ面の半径。"""
    import valve_case as VC

    return VC.R_TOP_IN - z * math.tan(math.radians(VC.TAPER_DEG))


def rotor():
    from build123d import Align, Cone, Pos

    return Pos(0, 0, Z0) * Cone(bore_r(Z0), bore_r(Z1), Z1 - Z0, align=(Align.CENTER, Align.CENTER, Align.MIN))


def main():
    from ocp_vscode import Camera

    from bope_claude_cad.viewer import show

    parts = valve2_assy.build()
    r = rotor()
    print(f"rotor: z {Z0:g}..{Z1:g}, R {bore_r(Z0):.4f} -> {bore_r(Z1):.4f} (D {2 * bore_r(Z0):.4f} -> {2 * bore_r(Z1):.4f}); valid {r.is_valid}, volume {r.volume:.4f}")
    parts.append(("rotor", r))
    col = ["#c8a040" if n.startswith("valve2_") else "#4080d0" if n == "rotor" else "#d8b860" for n, _ in parts]
    show(*[s for _, s in parts], names=[n for n, _ in parts], colors=col, reset_camera=Camera.KEEP)


if __name__ == "__main__":
    main()
