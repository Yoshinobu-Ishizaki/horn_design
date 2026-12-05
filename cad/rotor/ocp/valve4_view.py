"""第 4 植込の周辺だけを表示する(2026-12-05)。

- 第 4 植込: ケース(孔 6 個、valve_row.place_unit の valve4)と枝管 6 本(all_slides.valve4_knuckles、内径で切ったもの)。今のソースから作る。
- 第 4 のローター(軸のカットの向きが第 1〜3 と違う、rotor.FLAT_ROT_V4)を x = 70 に。
- 周辺の部品: 全体モデルを最後に表示したときの記録(--registry のフォルダ。既定は output/viewer_registry)から、第 4 のケース・枝管に
  NEAR = 3 mm 以内のもの(植込・枝管そのものは除く)。

    PYTHONDONTWRITEBYTECODE=1 uv run python cad/rotor/ocp/valve4_view.py [--registry DIR]
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import valve2_assy  # noqa: E402,F401  (import パスを整える)

NEAR = 3.0


def valve4_parts():
    import all_slides as A
    import valve_row as VR

    from build123d import Pos

    import rotor as R

    x0 = VR.VALVES["valve4"]
    case, _, _ = VR.place_unit(x0, knuckles=False)
    return [("valve4_case", case)] + list(zip(A.V4_NAMES, A.valve4_knuckles())) + [("valve4_rotor", Pos(x0, 0, 0) * R.rotor(R.FLAT_ROT_V4))]


def nearby(core, reg):
    from build123d import import_brep

    names = list(json.load(open(reg / "index.json"))["parts"])
    out = []
    for n in names:
        if n.startswith("valve4_") or any(k in n for k in ("rotor", "cap", "revolver", "stopper")):
            continue
        s = import_brep(str(reg / f"{n}.brep"))
        b = s.bounding_box()
        if any(b.min.X - NEAR <= c.bounding_box().max.X and c.bounding_box().min.X - NEAR <= b.max.X
               and b.min.Y - NEAR <= c.bounding_box().max.Y and c.bounding_box().min.Y - NEAR <= b.max.Y
               and b.min.Z - NEAR <= c.bounding_box().max.Z and c.bounding_box().min.Z - NEAR <= b.max.Z for _, c in core):
            if min(s.distance_to(c) for _, c in core) <= NEAR:
                out.append((n, s))
    return out


def main():
    from ocp_vscode import Camera

    from bope_claude_cad.viewer import show

    reg = Path(sys.argv[sys.argv.index("--registry") + 1]) if "--registry" in sys.argv else Path("output/viewer_registry")
    core = valve4_parts()
    near = nearby(core, reg)
    print(f"valve 4: {[n for n, _ in core]}")
    print(f"nearby (<= {NEAR:g} mm, from {reg}): {[n for n, _ in near]}")
    parts = core + near
    show(*[s for _, s in parts], names=[n for n, _ in parts],
         colors=["#4080d0" if n == "valve4_rotor" else "#c8a040" if n.startswith("valve4_") else "#d8b860" for n, _ in parts], reset_camera=Camera.KEEP)


if __name__ == "__main__":
    main()
