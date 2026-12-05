"""中ブタ(inner cap、2026-12-05〜)。組立の座標(rotor.py と同じ): 軸は Z、ケースの開口側の端面が Z = 0。

- 円板: ローターの反対側の軸(-Z 側)の側で、ケースの Z = 0 の面に接する。厚さ T = 1.5(Z -1.5〜0)、外径 OD = 25。
- ボス(2026-12-05): 円板の外側の面(Z -1.5)から Z = BOSS_Z = -6 まで、φ BOSS_D = 10 の円柱(最初は 9)。
- 内側のボス(2026-12-05): 突起の先端(Z 3.5)から、ローターの本体の下端面(Z 5)に接するまで、φ IN_BOSS_D = 11 の円柱。
- 穴(2026-12-05): ローター(-Z 側の軸)と重なる部分を抜く。穴は軸と同じテーパ(Z -6 で φ6.8 → Z 3.5 で φ7.374)。
- 突起(2026-12-05): 円板から Z = PLUG_Z = 3.5 まで、植込の内面(テーパ面)に接する円錐台(Z 0 で R 11 → Z 3.5 で R 10.894)。

    python3 cad/valves/ocp/warm.py run cad/rotor/ocp/inner_cap.py
表示は第2植込組立・ローターと一緒。
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import valve2_assy  # noqa: E402,F401  (import パスを整える)

T, OD = 1.5, 25.0
PLUG_Z = 3.5  # ケースの内側へ入る突起の先端の Z
IN_BOSS_D = 11.0  # 内側(+Z)のボスの径。長さはローターに接するまで
BOSS_D, BOSS_Z = 10.0, -6.0  # 外側のボスの径(9 → 10、2026-12-05)、先端の Z


def inner_cap():
    from build123d import Align, Cone, Cylinder, Pos

    import rotor as R

    disc = Cylinder(OD / 2, T, align=(Align.CENTER, Align.CENTER, Align.MAX))  # Z -T〜0
    plug = Cone(R.bore_r(0.0), R.bore_r(PLUG_Z), PLUG_Z, align=(Align.CENTER, Align.CENTER, Align.MIN))  # Z 0〜PLUG_Z、内面に接する
    boss = Pos(0, 0, -T) * Cylinder(BOSS_D / 2, -T - BOSS_Z, align=(Align.CENTER, Align.CENTER, Align.MAX))  # Z BOSS_Z〜-T
    in_boss = Pos(0, 0, PLUG_Z) * Cylinder(IN_BOSS_D / 2, R.Z0 - PLUG_Z, align=(Align.CENTER, Align.CENTER, Align.MIN))  # Z PLUG_Z〜ローターの下端
    out = disc + plug + boss + in_boss - R.rotor()  # ローターの軸と重なる部分を抜く(軸と同じテーパの穴)
    return out.solids()[0] if len(out.solids()) == 1 else out


def main():
    from ocp_vscode import Camera

    import rotor as R
    from bope_claude_cad.viewer import show

    parts = valve2_assy.build()
    r, c = R.rotor(), inner_cap()
    case = dict(parts)["valve2_case"]
    x = c & r
    y = c & case
    print(f"plug: Z 0..{PLUG_Z:g}, R {R.bore_r(0.0):.4f} -> {R.bore_r(PLUG_Z):.4f}; overlap with the case {y.volume if y is not None else 0:.2e}; "
          f"gap to the rotor body (Z {R.Z0:g}) {R.Z0 - PLUG_Z:g}")
    print(f"inner cap: OD {OD:g}, thickness {T:g}, Z {-T:g}..0; valid {c.is_valid}, volume {c.volume:.4f}; "
          f"distance to the case {c.distance_to(case):.2e}; overlap with the rotor (shaft) {x.volume if x is not None else 0:.4f}")
    parts += [("rotor", r), ("inner_cap", c)]
    col = ["#c8a040" if n.startswith("valve2_") else "#4080d0" if n == "rotor" else "#60c080" if n == "inner_cap" else "#d8b860" for n, _ in parts]
    show(*[s for _, s in parts], names=[n for n, _ in parts], colors=col, reset_camera=Camera.KEEP)


if __name__ == "__main__":
    main()
