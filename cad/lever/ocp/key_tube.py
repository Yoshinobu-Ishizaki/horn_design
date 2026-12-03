"""鍵管(2026-12-03)。2レバー(lever2.py)の R の中心の φ5 の孔に通す管。

- 外径 = 孔の径 HOLE_D = 5(孔にぴったり)、内径 ID = 3、長さ LENGTH = 18。
- 軸は孔の軸(Z、原点)。レバーの厚さの中央(z = THICK / 2 = 1.5)から両側へ均等に 9 ずつ(z = -7.5〜10.5)。

    uv run python cad/lever/ocp/key_tube.py
表示は 2レバー・レバー指板と一緒。
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

LENGTH = 18.0
ID = 3.0


def key_tube():
    from build123d import Align, Cylinder, Pos

    import lever2 as L

    od = L.HOLE_D
    c = Pos(0, 0, L.THICK / 2)
    al = (Align.CENTER, Align.CENTER, Align.CENTER)
    return c * (Cylinder(od / 2, LENGTH, align=al) - Cylinder(ID / 2, LENGTH, align=al))


def main():
    import math

    from ocp_vscode import Camera

    import finger_plate as F
    import lever2 as L
    from bope_claude_cad.viewer import show

    lv, fp, kt = L.lever2(), F.finger_plate(), key_tube()
    bb = kt.bounding_box()
    x = kt & lv
    print(f"key tube: OD {L.HOLE_D:g}, ID {ID:g}, length {LENGTH:g}; valid {kt.is_valid}, volume {kt.volume:.4f} "
          f"(expected {math.pi / 4 * (L.HOLE_D**2 - ID**2) * LENGTH:.4f}); z {bb.min.Z:.3f}..{bb.max.Z:.3f}; "
          f"distance to the lever {kt.distance_to(lv):.2e}, overlap {x.volume if x is not None else 0:.2e}")
    show(lv, fp, kt, names=["lever2", "finger_plate", "key_tube"], colors=["#d4b060", "#c8c8c8", "#b0b0b0"], reset_camera=Camera.KEEP)


if __name__ == "__main__":
    main()
