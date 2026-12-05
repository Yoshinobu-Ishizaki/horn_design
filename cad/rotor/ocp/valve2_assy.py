"""第2植込組立(ローター関係の設計の土台、2026-12-05)。

- 第2植込: ケース + 8 本の枝管(valve_row.build_row_cached の valve2。組立の座標、軸は Z、x = 0)。
- 枝管のうちケースの内径(テーパ面)へ飛び出している部分を、今の内径のテーパ面で切り取る(cut_knuckles)。
  内径のテーパ面: ケースの座標で上端 R 11(z = 47)から R 9.565(z = -0.5)、テーパ 1.73°(valve_case)。組立ではケースを反転して
  置くので、組立の Z = 0 で R 11、Z = 47.5 で R 9.565。この面の内側(円錐台)を枝管から引く。
- F第2・Bb第2抜差と、指掛け(座・リング・棒)も一緒に表示する。

    python3 cad/valves/ocp/warm.py run cad/rotor/ocp/valve2_assy.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "cad") / "model202611"))
import model_paths  # noqa: E402

ROOT = model_paths.add()


def bore_cone(margin=1.0):
    """組立の座標の、ケースの内径のテーパ面の内側(円錐台)。軸方向は両端を margin 延ばす(半径は同じテーパで延長)。"""
    from build123d import Align, Cone, Pos

    import valve_case as VC
    import valve_row as VR

    tan = math.tan(math.radians(VC.TAPER_DEG))
    z0, z1 = VR.Z_TOP - VC.Z_TOP, VR.Z_TOP - VC.Z_BORE_END  # 0, 47.5
    r0, r1 = VC.R_TOP_IN + margin * tan, VC.R_BORE_END - margin * tan
    return Pos(0, 0, z0 - margin) * Cone(r0, r1, z1 - z0 + 2 * margin, align=(Align.CENTER, Align.CENTER, Align.MIN))


def cut_knuckles(knuckles):
    """枝管からテーパ面の内側を引く。戻り値: (切った枝管, 切り取った体積)。"""
    cone = bore_cone()
    out, vols = [], []
    for k in knuckles:
        c = k - cone
        out.append(c.solids()[0] if len(c.solids()) == 1 else c)
        vols.append(k.volume - c.volume)
    return out, vols


def build():
    """[(名前, 形)]。"""
    from shape_cache import cached

    import bb2_finger_hook as BFH
    import valve2_bb2_slide as B2
    import valve2_f2_slide as F2
    import valve_row as VR

    case, ks, names = VR.build_row_cached()["valve2"]

    def cut():
        return cut_knuckles(ks)

    cks, vols = cached("valve2_knuckles_cut", "bore", Path(__file__), cut)
    for n, v, k in zip(names, vols, cks):
        print(f"{n}: cut {v:.4f} mm3, valid {k.is_valid}")
    parts = [("valve2_case", case)] + list(zip(names, cks))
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
