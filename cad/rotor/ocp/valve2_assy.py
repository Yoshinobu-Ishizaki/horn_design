"""第2植込組立(ローター関係の設計の土台、2026-12-05)。

- 第2植込: ケース + 8 本の枝管(valve_row.build_row_cached の valve2。組立の座標、軸は Z、x = 0)。
- 枝管のうちケースの内径(テーパ面)へ飛び出している部分は、今の内径のテーパ面で切り取ってある(2026-12-05。最初はここで切ったが、
  第 1・3・4 も切ることになり、valve_row・all_slides の側で切るようにした: cad/valves/ocp/bore_cut.py)。
- F第2・Bb第2抜差と、指掛け(座・リング・棒)も一緒に表示する。

    python3 cad/valves/ocp/warm.py run cad/rotor/ocp/valve2_assy.py
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "cad") / "model202611"))
import model_paths  # noqa: E402

ROOT = model_paths.add()


def build():
    """[(名前, 形)]。"""
    import bb2_finger_hook as BFH
    import valve2_bb2_slide as B2
    import valve2_f2_slide as F2
    import valve_row as VR

    case, ks, names = VR.build_row_cached()["valve2"]  # 枝管は内径のテーパ面で切ってある(valves/ocp/bore_cut)
    parts = [("valve2_case", case)] + list(zip(names, ks))
    slides = {f"F2_{k}": v for k, v in F2.build()[0].items()} | {f"Bb2_{k}": v for k, v in B2.build()[0].items()}
    parts += list(slides.items())
    parts += BFH.finger_parts(slides)
    return parts


def main():
    from ocp_vscode import Camera

    from bope_claude_cad.viewer import show

    parts = build()
    col = ["#c8a040" if n.startswith("valve2_") else "#d8b860" for n, _ in parts]
    show(*[s for _, s in parts], names=[n for n, _ in parts], colors=col, reset_camera=Camera.KEEP)


if __name__ == "__main__":
    main()
