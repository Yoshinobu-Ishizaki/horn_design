"""F第2抜差組立: 頭管(f2bow、R10 の半円 + 直管 5)の頭に補強板を貼る(2026-12-02)。

- ブランク: 幅 PLATE_W = 8・長さ PLATE_L = 24 の笹葉形(両端がとがった、2 本の円弧で囲む形。円弧の半径 = (12² + 4²) / (2·4) = 20)。
- 位置: 頭の外側のいちばん先(U の外周の頂点。スライド座標の -Y の端、管の表面)。長さは管軸に沿って、頂点から左右均等に 12 ずつ。
- マップ: surface_map の wrap(section)。長手(長さ 24)を管軸方向(頂点の接線 = X)に、幅 8 を管の周方向に、どちらも長さを保って貼る。
- 厚さ PLATE_T = 0.4、管の外側へ。

    python3 cad/valves/ocp/warm.py run cad/model202611/valve_assy/f2_slide/ocp/f2_bow_plate.py
表示は F第2抜差(cad/valves/ocp/valve2_f2_slide.py の部品)と第 2 植込みに補強板を足す。
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "model202611")))
import model_paths  # noqa: E402

ROOT = model_paths.add()

PLATE_L, PLATE_W, PLATE_T = 24.0, 8.0, 0.4
COLOR = "#d4b060"


def leaf(length=PLATE_L, width=PLATE_W):
    """笹葉形の輪郭(XY 平面、中心が原点、長さは X)。"""
    from build123d import Face, ThreePointArc, Wire

    a, b = length / 2, width / 2
    w = Wire([ThreePointArc((-a, 0), (0, b), (a, 0)), ThreePointArc((a, 0), (0, -b), (-a, 0))])
    return Face(w)


def plate(bow):
    """頭管 bow(ワールド)の頭に補強板。戻り値: (板, 報告, 頂点)。"""
    import numpy as np
    from build123d import Vector

    from bope_claude_cad.surface_map import SeatParams, make_seat

    bb = bow.bounding_box()
    tor = [f for f in bow.faces() if f.geom_type.name == "TORUS"]
    # 頭の外側の頂点: 曲げの部分の -Y の端(管軸は X 向き)
    top = Vector((bb.min.X + bb.max.X) / 2, bb.min.Y, (bb.min.Z + bb.max.Z) / 2)
    face = min(tor, key=lambda f: f.distance_to(top))
    params = SeatParams(point=tuple(top), x_dir=(1.0, 0.0, 0.0), thickness=PLATE_T, mode="wrap", outward=True, long_axis="x")
    solid, rep = make_seat(face, leaf(), params)
    n = face.normal_at(top)
    if float(np.dot([n.X, n.Y, n.Z], [0, -1, 0])) < 0:
        print("warning: face normal points inward at the top")
    return solid, rep, top


def main():
    from ocp_vscode import Camera

    import valve2_f2_slide as V2F
    from bope_claude_cad.viewer import show
    from valve_row import build_row_cached

    parts, info, _ = V2F.build()
    bow = parts["bow"]
    p, rep, top = plate(bow)
    print(f"plate: top {[round(v, 3) for v in top]}, valid {p.is_valid}, volume {p.volume:.4f}, "
          f"distance to the bow {p.distance_to(bow):.4f}, overlap {(p & bow).volume:.2e}")
    for k in ("long_axis", "widths", "width_worst", "area_ratio", "warnings"):
        if k in rep:
            print(f"  {k}: {rep[k]}")
    pb = p.bounding_box()
    print(f"  plate bbox x {pb.min.X:.3f}..{pb.max.X:.3f} (span {pb.max.X - pb.min.X:.3f}), y {pb.min.Y:.3f}..{pb.max.Y:.3f}, z {pb.min.Z:.3f}..{pb.max.Z:.3f}")
    row = build_row_cached()
    case, ks, names = row[V2F.VALVE]
    show(case, *ks, *parts.values(), p,
         names=[f"{V2F.VALVE}_case"] + names + [f"fslide2_{k}" for k in parts] + ["fslide2_bow_plate"],
         colors=[None] * (1 + len(ks) + len(parts)) + [COLOR], reset_camera=Camera.KEEP)


if __name__ == "__main__":
    main()
