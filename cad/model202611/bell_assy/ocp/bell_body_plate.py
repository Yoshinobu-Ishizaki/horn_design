"""朝顔1番管組立: ベル胴の補強板(2026-12-01)。

1. 頂点 A: ベルの外面とベル芯線の平面の交線のうち、管体組立の向きで +Y が最大の点。
2. 接平面: A でのベルの外面の接平面(ベル平面に直交。法線は平面の中)。長手 t は交線の接線(組立の X と平行)、幅の向きはベル平面の法線 nb。
3. ブランク: ベル平面に対して対称な幅 PLATE_W(24)の 2 本の線(±nb 側)を、組立の x = X_LO..X_HI(-40..40)に掛ける。
   両端は TIP_L(24)の笹葉形: 線に接する半径 R = (TIP_L² + (W/2)²) / W の円弧 2 本で中心線上に尖らせる(尖点の丸みなし)。
   全長 = TIP_L + (X_HI − X_LO) + TIP_L = 128。
4. 板: ブランクをベルの外面に wrap(claude_cad_surface_map の section、長手 = t)で貼り、その輪郭で切り取ったベルの外面の
   コピーに、外側へ PLATE_T(0.4)の厚みを付ける。

- 全体(ベルスクリューの支柱座 bell_stay_seat まで)を出したうえで足す。

    uv run python cad/model202611/bell_assy/ocp/bell_body_plate.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "model202611")))
import model_paths  # noqa: E402

ROOT = model_paths.add()

X_LO, X_HI = -40.0, 40.0  # 2 本の線を掛ける組立の x の範囲
PLATE_W = 24.0  # 幅(ベル平面に対して対称)
TIP_L = 24.0  # 笹葉の範囲(両端)
PLATE_T = 0.4  # 厚み(外側へ)
TIP_R = (TIP_L**2 + (PLATE_W / 2) ** 2) / PLATE_W  # 30


def apex(M, bell):
    """ベル外面 × ベル平面の交線で組立の y が最大の点 A、その面、接線 t(+X 側)、外向きの法線 n。"""
    from build123d import Vector
    from scipy.optimize import minimize_scalar

    from mouthpipe_stay import bell_plane, edge_frame, section_edges

    o, nb = bell_plane(M)
    best = None
    for f in bell.faces():
        for e in section_edges(f, o, nb):
            ss = np.linspace(0, e.length, 4001)
            ys = [edge_frame(e, s)[0][1] for s in ss]
            k = int(np.argmax(ys))
            r = minimize_scalar(lambda s: -edge_frame(e, s)[0][1], bounds=(ss[max(k - 1, 0)], ss[min(k + 1, len(ss) - 1)]),
                                method="bounded", options={"xatol": 1e-10})
            y = -r.fun
            if best is None or y > best[0]:
                best = (y, f, e, float(r.x))
    _, face, e, s = best
    A, T = edge_frame(e, s)[:2]
    t = T if T[0] > 0 else -T
    n = np.array(list(face.normal_at(Vector(*A))))
    n = n - (n @ nb) * nb
    n /= np.linalg.norm(n)
    if n[1] < 0:  # 頂点では外向き = +Y
        n = -n
    return A, face, t, n, nb


def outline_local(x0):
    """ブランクの輪郭(局所の x = t、y = nb、原点 A)。x0 は A の組立の x(局所では x − x0)。"""
    from build123d import Edge, Face, Vector, Wire

    h = PLATE_W / 2
    a, b = X_LO - x0, X_HI - x0
    V = lambda x, y: Vector(x, y, 0)  # noqa: E731

    def tip(xe, sg, ys):
        """線の端 (xe, ys·h) から尖点 (xe + sg·TIP_L, 0) へ、線に接する半径 TIP_R の円弧。"""
        c = np.array([xe, ys * (h - TIP_R)])
        th = np.arcsin(TIP_L / TIP_R) / 2
        mid = c + TIP_R * np.array([sg * np.sin(th), ys * np.cos(th)])
        return Edge.make_three_point_arc(V(xe, ys * h), V(*mid), V(xe + sg * TIP_L, 0))

    edges = [Edge.make_line(V(a, -h), V(b, -h)), tip(b, +1, -1), tip(b, +1, +1).reversed(),
             Edge.make_line(V(b, h), V(a, h)), tip(a, -1, +1), tip(a, -1, -1).reversed()]
    return Face(Wire(edges))


def build_plate(M, bell):
    from build123d import Vector

    from bope_claude_cad.surface_map import SeatParams, make_seat, surface_frame
    from shape_cache import cached

    A, face, t, n, nb = apex(M, bell)
    fr = surface_frame(face, tuple(A), tuple(t))
    zf, xf, yf = (np.array(list(d)) for d in (fr.z_dir, fr.x_dir, fr.y_dir))
    print(f"body plate: apex A {np.round(A, 3).tolist()} (bell outer x bell plane, max y), tangent t {np.round(t, 4).tolist()}, "
          f"outward n {np.round(n, 4).tolist()}, nb {np.round(nb, 4).tolist()}; frame x {np.round(xf, 4).tolist()} "
          f"y {np.round(yf, 4).tolist()} z {np.round(zf, 4).tolist()}; A to face {face.distance_to(Vector(*A)):.1e}")
    outline = outline_local(float(A[0]))
    bb = outline.bounding_box()
    print(f"  blank: lines x {X_LO:g}..{X_HI:g} (local {X_LO - A[0]:.3f}..{X_HI - A[0]:.3f}), W {PLATE_W:g}, tips {TIP_L:g} "
          f"(arcs R {TIP_R:.3f} tangent to the lines); size {bb.size.X:.3f} x {bb.size.Y:.3f}, area {outline.area:.3f} "
          f"(formula {PLATE_W * (X_HI - X_LO) + 2 * tip_area():.3f})")
    outward = bool(zf @ n > 0)
    params = SeatParams(point=tuple(map(float, A)), x_dir=tuple(map(float, t)), thickness=PLATE_T, mode="wrap",
                        outward=outward, wrap_method="section", long_axis="x")
    rep = {}

    def build():
        solid, r = make_seat(face, outline, params)
        rep.update(r)
        return solid

    key = [np.round(A, 6).tolist(), np.round(t, 6).tolist(), X_LO, X_HI, PLATE_W, TIP_L, PLATE_T, outward]
    plate = cached("bell_body_plate", key, __file__, build)
    if isinstance(plate, list):
        print(f"  plate: {len(plate)} solids (not fused)")
        plate = plate[0]
    if rep:
        print(f"  wrap report: long axis {params.extra.get('long_axis')}, width worst {rep.get('width_worst', 0):.4f}, "
              f"surface dev {rep.get('surface_dev', 0):.4f}, warnings {rep.get('warnings')}")
    b = plate.bounding_box()
    print(f"body plate: wrapped, t {PLATE_T:g} {'+' if outward else '-'}face normal (outward); valid {plate.is_valid}, "
          f"volume {plate.volume:.3f} (area x t {outline.area * PLATE_T:.3f}), {len(plate.faces())} faces, "
          f"x {b.min.X:.3f}..{b.max.X:.3f}, y {b.min.Y:.3f}..{b.max.Y:.3f}, z {b.min.Z:.3f}..{b.max.Z:.3f}")
    return plate


def tip_area():
    """笹葉 1 つの面積(2 本の円弧と端の幅で囲む)。"""
    from scipy.integrate import quad

    h = PLATE_W / 2
    f = lambda x: (h - TIP_R) + np.sqrt(TIP_R**2 - x**2)  # noqa: E731
    return 2 * quad(f, 0, TIP_L)[0]


def hook(M, branch, others):
    import bell_stay_seat as BSS

    branch, p0, n0, c0 = BSS.hook(M, branch, others)
    bell = dict(others)["bell03_bell_wall"]
    plate = build_plate(M, bell)
    return branch, p0 + [plate], n0 + ["bell_body_plate"], c0 + ["#c8a050"]


def main() -> None:
    import assy_with_valves as AW

    AW.main(hook=hook)
    __import__("shape_cache").phase("show done")


if __name__ == "__main__":
    main()
