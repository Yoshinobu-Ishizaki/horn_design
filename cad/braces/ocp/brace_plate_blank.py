"""支柱座の、曲げる前の平らなブランク。2026-12-06 から楕円(SHAPE = "ellipse"、長さ CHORD 18 × 幅 WIDTH 6)。
笹葉形(下の説明)は leaf_face() で残す。

座標: 長手(巻き付ける方向)が X、幅が Y、中心が原点。板の面は z=0、厚みは +Z 側(外向き)に t。
  ※管に貼るときは z=0 の面が管の外面に接する想定(貼り付けは claude_cad_surface_map)。

輪郭: 弦 CHORD=18(長手の両端の尖点間)、中央の幅 WIDTH=6 の葉形。
  2 本の円弧を中心線(X 軸)に対して対称に置く。矢高 s=WIDTH/2=3 から、円弧の半径
  R = ((CHORD/2)² + s²) / (2 s) = 15。両端の尖点に R0.8 の丸みを付ける。
  丸みの分だけ、実際の長さは CHORD(18)より短くなる(16.784。丸みの中心は円弧の中心から R15-0.8=14.2 の位置)。
厚み t は 0.4 または 0.7(0.8 から変更)。
ellipse_face(length, width): 同じ縦横の楕円のブランク(比較用。`--size 18x6 --ellipse` で葉形の横(+Y 側 10)に並べて表示)。
blank_face(chord=, width=) で別の寸法も作れる(2026-12-06。標準的な 18×8 を検討: `--size 18x8` で、そのブランクだけを表示)。
"""

import math

from build123d import BuildLine, BuildSketch, ThreePointArc, extrude, fillet, make_face

CHORD = 18.0
WIDTH = 6.0
CORNER_R = 0.8
THICKNESSES = (0.4, 0.7)
SHAPE = "ellipse"  # "ellipse"(2026-12-06 採用、全部の座を楕円に)または "leaf"
SAGITTA = WIDTH / 2
ARC_R = ((CHORD / 2) ** 2 + SAGITTA**2) / (2 * SAGITTA)  # 15


def blank_face(corner_r: float = CORNER_R, chord: float = CHORD, width: float = WIDTH, shape: str | None = None):
    """標準のブランク(SHAPE の形)。ellipse なら corner_r は使わない。"""
    if (shape or SHAPE) == "ellipse":
        return ellipse_face(chord, width)
    return leaf_face(corner_r, chord, width)


def leaf_face(corner_r: float = CORNER_R, chord: float = CHORD, width: float = WIDTH):
    """笹葉形(2 本の円弧、尖点に R corner_r)。"""
    h, sag = chord / 2, width / 2
    with BuildSketch() as sk:
        with BuildLine():
            ThreePointArc((-h, 0), (0, sag), (h, 0))
            ThreePointArc((h, 0), (0, -sag), (-h, 0))
        make_face()
        if corner_r > 0:
            fillet(sk.vertices(), corner_r)
    return sk.sketch


def brace_plate_blank(thickness: float = 0.8, corner_r: float = CORNER_R):
    assert thickness in THICKNESSES or thickness > 0
    return extrude(blank_face(corner_r), thickness)


def ellipse_face(length: float, width: float):
    """長さ length(X)× 幅 width(Y)の楕円のブランク。中心が原点。"""
    from build123d import Ellipse

    with BuildSketch() as sk:
        Ellipse(length / 2, width / 2)
    return sk.sketch


def show_size(chord: float, width: float, thickness: float = THICKNESSES[0], ellipse: bool = False):
    """chord × width のブランク(厚み thickness)だけを表示する。ellipse なら同じ縦横の楕円を +Y 側に並べる。"""
    from build123d import Pos
    from ocp_vscode import Camera

    from bope_claude_cad.viewer import show

    f = leaf_face(chord=chord, width=width)
    s = extrude(f, thickness)
    bb = f.bounding_box()
    r = ((chord / 2) ** 2 + (width / 2) ** 2) / width
    print(f"blank {chord:g} x {width:g}: arc R {r:.4f}, corner R {CORNER_R:g}; length {bb.size.X:.4f} width {bb.size.Y:.4f}, "
          f"area {f.area:.4f}; t {thickness:g}: valid {s.is_valid}, volume {s.volume:.4f} (area x t {f.area * thickness:.4f})")
    shapes, names, colors = [s], [f"brace_plate_blank_{chord:g}x{width:g}"], ["#d4b060"]
    if ellipse:
        fe = ellipse_face(chord, width)
        se = Pos(0, width + 4, 0) * extrude(fe, thickness)
        bbe = fe.bounding_box()
        print(f"ellipse {chord:g} x {width:g}: length {bbe.size.X:.4f} width {bbe.size.Y:.4f}, area {fe.area:.4f} "
              f"(pi a b {math.pi * chord * width / 4:.4f}); t {thickness:g}: valid {se.is_valid}, volume {se.volume:.4f}; "
              f"placed at y {width + 4:g}")
        shapes.append(se)
        names.append(f"brace_plate_ellipse_{chord:g}x{width:g}")
        colors.append("#60a0d4")
    show(*shapes, names=names, colors=colors, reset_camera=Camera.KEEP)


def main():
    import sys

    from build123d import Pos
    from ocp_vscode import Camera

    from bope_claude_cad.viewer import show

    if "--size" in sys.argv:
        c, w = (float(v) for v in sys.argv[sys.argv.index("--size") + 1].lower().split("x"))
        show_size(c, w, ellipse="--ellipse" in sys.argv)
        return

    parts = [Pos(0, i * 10, 0) * brace_plate_blank(t) for i, t in enumerate(THICKNESSES)]
    show(*parts, names=[f"brace_plate_blank_t{t}" for t in THICKNESSES], reset_camera=Camera.KEEP)

    # 検算
    phi = math.asin((CHORD / 2) / ARC_R)
    lens = 2 * (ARC_R**2 / 2) * (2 * phi - math.sin(2 * phi))  # 丸みを付ける前の面積
    f0, f = leaf_face(0).area, leaf_face().area
    print(f"ARC_R={ARC_R:.4f}  丸みなし面積={f0:.4f} (式 {lens:.4f})  丸みあり面積={f:.4f}")
    bb = leaf_face().bounding_box()
    print(f"丸みあり: 長さ={bb.size.X:.4f}  幅={bb.size.Y:.4f}")
    for t in THICKNESSES:
        s = brace_plate_blank(t)
        print(f"t={t}: valid={s.is_valid} volume={s.volume:.4f} (面積×t={f * t:.4f}) z=[{s.bounding_box().min.Z},{s.bounding_box().max.Z}]")
    # 巻き付け角(接する面で長さを保つとして)
    for name, od in (("中管", 12.8), ("外管", 13.6)):
        for L, lab in ((CHORD, "丸みなし 18"), (bb.size.X, "丸みあり")):
            print(f"{name} φ{od}: {lab} {L:.3f} → 巻き付け角 {math.degrees(L / (od / 2)):.1f}°(上限 180°)")


if __name__ == "__main__":
    main()
