"""朝顔1番管組立: ベル胴の補強板(2026-12-01)。

1. 頂点 A: ベルの外面とベル芯線の平面の交線のうち、管体組立の向きで +Y が最大の点。
2. 接平面: A でのベルの外面の接平面(ベル平面に直交。法線は平面の中)。長手 t は交線の接線(組立の X と平行)、幅の向きはベル平面の法線 nb。
3. ブランク: ベル平面に対して対称な幅 PLATE_W(24)の 2 本の線(±nb 側)を、組立の x = X_LO..X_HI(-50..50。最初は -40..40)に掛ける。
   両端は TIP_L(24)の笹葉形: 線に接する半径 R = (TIP_L² + (W/2)²) / W の円弧 2 本で中心線上に尖らせ、尖点を TIP_FILLET(R3)で丸める
   (2026-12-01。丸めで先端は 0.875 ずつ短くなる)。尖らせたままの全長 = TIP_L + (X_HI − X_LO) + TIP_L = 148(最初は 128)。
4. 板: ブランクをベルの外面に wrap(claude_cad_surface_map の section、長手 = t)で貼り、その輪郭で切り取ったベルの外面の
   コピーに、外側へ PLATE_T(0.4)の厚みを付ける。
   section はベル平面の中の線(子午線)に沿った長さしか保たず、±12 の直線は曲面の上で長さが変わる。そこで幅 y ごとに、
   子午線の弧長 x の点を、その y の線(子午線の各断面で弧長 y の点をつないだ線)に沿った A からの道のりが x になる点へ
   置き換える(ParallelMap。2026-12-01)。直線の全長(X_HI − X_LO)は曲面の上でも変わらない。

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

X_LO, X_HI = -50.0, 50.0  # 2 本の線を掛ける組立の x の範囲(接平面の上。-40..40 → -50..50 2026-12-01)
PLATE_W = 24.0  # 幅(ベル平面に対して対称)
TIP_L = 24.0  # 笹葉の範囲(両端)
PLATE_T = 0.4  # 厚み(外側へ)
TIP_R = (TIP_L**2 + (PLATE_W / 2) ** 2) / PLATE_W  # 30
TIP_FILLET = 3.0  # 笹葉の先端の丸み(2026-12-01)
X_GRID = np.arange(-110.0, 110.01, 1.0)  # ParallelMap の子午線の標本(局所 x)
Y_GRID = np.linspace(-PLATE_W / 2 - 0.5, PLATE_W / 2 + 0.5, 51)  # ParallelMap の幅 y の標本(この間は線形補間)


def apex(M, bell):
    """ベル外面 × ベル平面の交線で組立の y が最大の点 A、その面、接線 t(+X 側)、外向きの法線 n。"""
    from build123d import Vector
    from scipy.optimize import minimize_scalar

    from mouthpipe_stay import bell_plane, edge_frame, sample_points, section_edges

    o, nb = bell_plane(M)
    best = None
    for f in bell.faces():
        for e in section_edges(f, o, nb):
            ss = np.linspace(0, e.length, 4001)
            # 最大の y の近くを探す粗い点(区間を決めるだけ。最大は下の minimize_scalar で edge_frame から)。edge_frame と同じく曲線の始点(向きによらない)から
            ys = sample_points(e, 4001, oriented=False)[:, 1]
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

    r = TIP_FILLET
    dxf = np.sqrt((TIP_R - r) ** 2 - (TIP_R - h) ** 2)  # 線の端から丸みの中心まで(20.125)

    def tip(xe, sg, ys):
        """線の端 (xe, ys·h) から、線に接する半径 TIP_R の円弧で、先端の丸み(半径 r)との接点まで。"""
        c = np.array([xe, ys * (h - TIP_R)])
        f = np.array([xe + sg * dxf, 0.0])
        T = c + TIP_R * (f - c) / np.linalg.norm(f - c)
        a0, a1 = np.arctan2(ys * h - c[1], 0.0), np.arctan2(*(T - c)[::-1])
        am = 0.5 * (a0 + a1)
        mid = c + TIP_R * np.array([np.cos(am), np.sin(am)])
        return Edge.make_three_point_arc(V(xe, ys * h), V(*mid), V(*T)), T

    def nose(xe, sg):
        """先端の丸み: 下(−h 側)の接点 → 先端 → 上の接点(sg = −1 では上 → 下)。"""
        f = np.array([xe + sg * dxf, 0.0])
        _, Tl = tip(xe, sg, -1)
        _, Tu = tip(xe, sg, +1)
        p0, p1 = (Tl, Tu) if sg > 0 else (Tu, Tl)
        return Edge.make_three_point_arc(V(*p0), V(*(f + np.array([sg * r, 0.0]))), V(*p1))

    edges = [Edge.make_line(V(a, -h), V(b, -h)), tip(b, +1, -1)[0], nose(b, +1), tip(b, +1, +1)[0].reversed(),
             Edge.make_line(V(b, h), V(a, h)), tip(a, -1, +1)[0], nose(a, -1), tip(a, -1, -1)[0].reversed()]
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
          f"(arcs R {TIP_R:.3f} tangent to the lines, nose R {TIP_FILLET:g}); size {bb.size.X:.3f} x {bb.size.Y:.3f}, "
          f"area {outline.area:.3f} (sharp tips {PLATE_W * (X_HI - X_LO) + 2 * tip_area():.3f})")
    outward = bool(zf @ n > 0)
    params = SeatParams(point=tuple(map(float, A)), x_dir=tuple(map(float, t)), thickness=PLATE_T, mode="wrap",
                        outward=outward, wrap_method="section", long_axis="x")
    rep = {}

    def build():
        import bope_claude_cad.surface_map as SM

        orig = SM._SectionMap
        SM._SectionMap = parallel_map_class(orig)  # section の写し方だけ差し替える(このスクリプトの中だけ)
        try:
            solid, r = make_seat(face, outline, params)
        finally:
            SM._SectionMap = orig
        rep.update(r)
        return solid

    key = [np.round(A, 6).tolist(), np.round(t, 6).tolist(), X_LO, X_HI, PLATE_W, TIP_L, TIP_FILLET, PLATE_T, outward,
           "parallel map", X_GRID[[0, -1]].tolist(), len(Y_GRID)]
    plate = cached("bell_body_plate", key, __file__, build)
    if isinstance(plate, list):
        print(f"  plate: {len(plate)} solids (not fused)")
        plate = plate[0]
    if rep:
        print(f"  wrap report: long axis {params.extra.get('long_axis')}, width worst {rep.get('width_worst', 0):.4f}, "
              f"surface dev {rep.get('surface_dev', 0):.4f}, warnings {rep.get('warnings')}")
    ls = sorted(e.length for e in plate.edges() if abs(e.length - (X_HI - X_LO)) < 3)
    print(f"  straight edges on the surface (target {X_HI - X_LO:g}; bell side and 0.4 outside): {np.round(ls, 4).tolist()}")
    b = plate.bounding_box()
    print(f"body plate: wrapped, t {PLATE_T:g} {'+' if outward else '-'}face normal (outward); valid {plate.is_valid}, "
          f"volume {plate.volume:.3f} (area x t {outline.area * PLATE_T:.3f}), {len(plate.faces())} faces, "
          f"x {b.min.X:.3f}..{b.max.X:.3f}, y {b.min.Y:.3f}..{b.max.Y:.3f}, z {b.min.Z:.3f}..{b.max.Z:.3f}")
    return plate


def parallel_map_class(base):
    """_SectionMap(子午線の弧長 x・断面線の弧長 y)を、幅 y ごとの線に沿った道のりが x になるように直した写し方。"""
    from scipy.interpolate import CubicSpline

    class ParallelMap(base):
        def __init__(self, surface, frame, tol_x=0.02):
            super().__init__(surface, frame, tol_x)
            self._tabs = {}

        def _table(self, j):
            """Y_GRID[j] の線: 子午線の x(X_GRID)→ A からの道のり。"""
            if j not in self._tabs:
                y = float(Y_GRID[j])
                P = np.array([list(base.__call__(self, float(x), y)) for x in X_GRID])
                cs = CubicSpline(X_GRID, P)
                xf = np.linspace(X_GRID[0], X_GRID[-1], 20 * (len(X_GRID) - 1) + 1)
                d = np.linalg.norm(cs(xf, 1), axis=1)
                s = np.concatenate([[0.0], np.cumsum(0.5 * (d[1:] + d[:-1]) * np.diff(xf))])
                s -= np.interp(0.0, xf, s)
                self._tabs[j] = (xf, s)
            return self._tabs[j]

        def _x_for(self, x, j):
            xf, s = self._table(j)
            if not s[0] <= x <= s[-1]:
                raise ValueError(f"ParallelMap: x {x:.2f} is outside the sampled range (y {Y_GRID[j]:.2f})")
            return float(np.interp(x, s, xf))

        def __call__(self, x, y):
            if abs(x) < 1e-12:
                return base.__call__(self, x, y)
            j = int(np.clip(np.searchsorted(Y_GRID, y) - 1, 0, len(Y_GRID) - 2))
            w = (y - Y_GRID[j]) / (Y_GRID[j + 1] - Y_GRID[j])
            xm = (1 - w) * self._x_for(x, j) + w * self._x_for(x, j + 1)
            return base.__call__(self, xm, y)

    return ParallelMap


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
    # 頂点 A の探索(交線の 4001 点)や辺の長さの報告を毎回しないよう、M・ベルの形(指紋)とソースが同じなら板ごと読む(2026-12-02)
    from shape_cache import cached, fingerprint

    built = []
    plate = cached("bell_body_plate_step", [np.round(np.asarray(M, float), 9).tolist(), fingerprint(bell)], __file__,
                   lambda: built.append(1) or build_plate(M, bell))
    if not built:
        print(f"body plate: from the cache (inputs unchanged); valid {plate.is_valid}, volume {plate.volume:.3f}")
    return branch, p0 + [plate], n0 + ["bell_body_plate"], c0 + ["#c8a050"]


def main() -> None:
    import assy_with_valves as AW

    AW.main(hook=hook)
    __import__("shape_cache").phase("show done")


if __name__ == "__main__":
    main()
