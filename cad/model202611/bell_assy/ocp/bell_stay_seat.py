"""朝顔1番管組立: ベルスクリューの所の大きい支柱座(2026-11-29、作り始め)。まずブランクのスケッチ。

1. 基準点: ベルスクリューの細い端の端面(上端 y = Y_SPLIT + ABOVE = 137、設計の座標)から SCREW_GAP(4)離れた
   y = 141 の平面と、ベルの外面との交線(円)と、ベル芯線の平面(設計の z = 0)との交点(最初は端面の上 y 137)。交点は軸の両側に 2 つあり、SIDE(+1: 組立で x の大きい方)を使う。
2. その点でのベルの外面の接平面。上(+v)は組立の +Y を接平面へ投影した向き、横(u)は n × v(n は外向きの法線)。
3. ブランク: 支柱座(cad/braces/ocp/brace_plate_blank.py)の笹葉形を大きくした形。高さ SEAT_H(36、上下の尖点間)、
   幅 SEAT_W(28)、中心線(v 方向)に対して左右対称な 2 本の円弧だけ(尖点の丸みはなし)。
   円弧の半径 R = ((H/2)² + (W/2)²) / W(18.9)。下の尖点を基準点に置き、+v へ伸ばす。
4. 座(2026-11-29): ブランクをベルの外面に wrap(claude_cad_surface_map の section。縦 36・横 28 の長さを保つ)で貼り、
   その輪郭で切り取ったベルの外面のコピーに、外側へ SEAT_T(0.4)の厚みを付ける。
5. C1・C2(2026-11-29): C1 = 座の表面(外側、ベルから SEAT_T の面)とベル芯線の平面の交線。C2 = ベル芯線の平面と
   1番管(壁)の交線のうち、ベルに近い側(C1 に最も近い線。外面)。C2 は y の範囲が C1 と同じになるようにトリム。

- 全体(吹込管の支柱 mouthpipe_stay まで)を出したうえで足す。

    uv run python cad/model202611/bell_assy/ocp/bell_stay_seat.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "model202611")))
import model_paths  # noqa: E402

ROOT = model_paths.add()

SEAT_H = 36.0  # 高さ(上下の尖点間、+v 方向)
SEAT_W = 28.0  # 幅(u 方向。30 → 28 2026-11-29)
SCREW_GAP = 4.0  # 基準点をベルスクリューの細い端の端面(y 137)から離す距離(ベルの軸の向き、+Y 設計。3 → 4 2026-11-29)
SEAT_T = 0.4  # 座の厚み(ベルの外面から外側へ)
SIDE = +1  # 基準点: ベル芯線の平面との 2 つの交点のうち、組立の x が大きい方(+1)/小さい方(-1)
ARC_R = ((SEAT_H / 2) ** 2 + (SEAT_W / 2) ** 2) / SEAT_W  # 18.3


def seat_frame(M, bell):
    """基準点 P、外向きの法線 n、上 v、横 u(組立の座標)。"""
    import bellscrew_thread as BT
    from build123d import Vector

    y1 = BT.Y_SPLIT + BT.ABOVE + SCREW_GAP
    Mi = np.asarray(M, float)
    # ベルの外面と、芯線の平面の中の直線 y = y1 の交点(設計の座標で x の正負の 2 つ)
    from build123d import Compound, Edge
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Section

    pts = []
    for sx in (1.0, -1.0):
        a = Mi[:3, :3] @ np.array([0.0, y1, 0.0]) + Mi[:3, 3]
        b = Mi[:3, :3] @ np.array([sx * 45.0, y1, 0.0]) + Mi[:3, 3]
        ln = Edge.make_line(Vector(*a), Vector(*b))
        sec = BRepAlgoAPI_Section(bell.wrapped, ln.wrapped)
        sec.Build()
        vs = Compound(sec.Shape()).vertices()
        d = [((Vector(*v) - Vector(*a)).length, v) for v in vs]
        far = max(d, key=lambda t: t[0])  # 外面(板厚の外側)
        pts.append(np.array(list(far[1])))
    P = max(pts, key=lambda p: SIDE * p[0])
    other = min(pts, key=lambda p: SIDE * p[0])
    # 法線: 点を含む面を探して normal_at
    best = min(bell.faces(), key=lambda f: f.distance_to(Vector(*P)))
    n = np.array(list(best.normal_at(Vector(*P))))
    ax = Mi[:3, :3] @ np.array([0.0, y1, 0.0]) + Mi[:3, 3]
    if np.dot(n, P - ax) < 0:
        n = -n
    Y = np.array([0.0, 1.0, 0.0])
    v = Y - np.dot(Y, n) * n
    v /= np.linalg.norm(v)
    u = np.cross(n, v)
    return P, n, v, u, other, best.distance_to(Vector(*P)), y1, best


def blank(P, v, u):
    """笹葉形のブランク(接平面の上の平らな面)と輪郭のワイヤ。下の尖点が P。"""
    from build123d import Edge, Face, Vector, Wire

    V = lambda a: Vector(*map(float, a))  # noqa: E731
    p0, p1 = P, P + SEAT_H * v
    m = P + SEAT_H / 2 * v
    e1 = Edge.make_three_point_arc(V(p0), V(m + SEAT_W / 2 * u), V(p1))
    e2 = Edge.make_three_point_arc(V(p1), V(m - SEAT_W / 2 * u), V(p0))
    w = Wire([e1, e2])
    return Face(w), w


def hook(M, branch, others):
    import mouthpipe_stay as MPS

    branch, p0, n0, c0 = MPS.hook(M, branch, others)
    bell = dict(others)["bell03_bell_wall"]
    screw = dict(others)["bellscrew"]
    P, n, v, u, other, dface, y1, bface = seat_frame(M, bell)
    from build123d import Vector

    print(f"stay seat: reference point (y {y1:g} design = bellscrew small end + {SCREW_GAP:g}, bell outer x bell centerline plane) "
          f"{np.round(P, 3).tolist()} (other side {np.round(other, 3).tolist()}); to bell face {dface:.2e}, "
          f"to bellscrew {screw.distance_to(Vector(*P)):.2e}")
    print(f"  normal {np.round(n, 4).tolist()}, up v {np.round(v, 4).tolist()} "
          f"(angle to +Y {np.degrees(np.arccos(np.clip(v[1], -1, 1))):.2f} deg), side u {np.round(u, 4).tolist()}")
    face, w = blank(P, v, u)
    print(f"  blank: H {SEAT_H:g} x W {SEAT_W:g}, two arcs R {ARC_R:.3f}, area {face.area:.3f} "
          f"(formula {ARC_R**2 * (2 * np.arcsin(SEAT_H / 2 / ARC_R) - np.sin(2 * np.arcsin(SEAT_H / 2 / ARC_R))):.3f}); "
          f"gap to bell at the centre {bell.distance_to(Vector(*(P + SEAT_H / 2 * v))):.3f}, at the top tip "
          f"{bell.distance_to(Vector(*(P + SEAT_H * v))):.3f}, at the side tips "
          f"{bell.distance_to(Vector(*(P + SEAT_H / 2 * v + SEAT_W / 2 * u))):.3f} / "
          f"{bell.distance_to(Vector(*(P + SEAT_H / 2 * v - SEAT_W / 2 * u))):.3f}")
    seat = build_seat(bface, P, n, v, u)
    c1, c2 = c1_c2(M, seat, bell, branch)
    return (branch, p0 + [seat, w, c1, c2], n0 + ["bell_stay_seat", "bell_stay_seat_blank_outline", "seat_C1", "seat_C2"],
            c0 + ["#c8a050", "#0060ff", "#00e0ff", "#ff00ff"])


def c1_c2(M, seat, bell, branch):
    """C1: 座の外側の面 × ベル芯線の平面。C2: 1番管 × ベル芯線の平面のうち C1 に近い線を、C1 の y の範囲にトリム。"""
    from build123d import Box, Pos, Vector, Wire

    from mouthpipe_stay import bell_plane, section_edges

    o, nb = bell_plane(M)
    e1 = [e for f in seat.faces() for e in section_edges(f, o, nb)]
    e1 = [e for e in e1 if abs(bell.distance_to(e.center()) - SEAT_T) < 0.05 and e.length > 1]
    if len(e1) != 1:
        raise ValueError(f"C1: {len(e1)} edges on the seat outer face")
    c1 = e1[0]
    bb1 = c1.bounding_box()
    y0, y1 = bb1.min.Y, bb1.max.Y
    e2 = [e for f in branch.faces() for e in section_edges(f, o, nb)]
    big = 2000.0
    win = Pos(0, (y0 + y1) / 2, 0) * Box(big, y1 - y0, big)
    cut = []
    for e in e2:
        b = e.bounding_box()
        if b.max.Y < y0 or b.min.Y > y1:
            continue
        cut += [x for x in (e & win).edges() if x.length > 1e-6]
    if not cut:
        raise ValueError("C2: branch 1 does not meet the bell plane in the y range of C1")
    # 線ごとにつないで、C1 に最も近いものを選ぶ
    groups = []
    for x in cut:
        for g in groups:
            if any((Vector(*a) - Vector(*b)).length < 1e-4 for a in (x.start_point(), x.end_point())
                   for gg in g for b in (gg.start_point(), gg.end_point())):
                g.append(x)
                break
        else:
            groups.append([x])
    dist = [min(c1.distance_to(x) for x in g) for g in groups]
    g = groups[int(np.argmin(dist))]
    c2 = Wire(g) if len(g) > 1 else g[0]
    bb2 = c2.bounding_box()
    print(f"seat C1: seat outer face x bell plane, {c1.geom_type.name} len {c1.length:.3f}, y {y0:.3f}..{y1:.3f}, "
          f"start {np.round(list(c1.start_point()), 3).tolist()} end {np.round(list(c1.end_point()), 3).tolist()}")
    print(f"seat C2: branch 1 x bell plane, {len(groups)} lines in the y range, nearest to C1 (distances "
          f"{np.round(dist, 3).tolist()}): {len(g)} edge(s), len {c2.length:.3f}, y {bb2.min.Y:.3f}..{bb2.max.Y:.3f}, "
          f"x {bb2.min.X:.3f}..{bb2.max.X:.3f}; C1-C2 min distance {c1.distance_to(c2):.3f}, "
          f"C2 to bell {bell.distance_to(c2):.3f}")
    return c1, c2


def build_seat(bface, P, n, v, u):
    """ブランクをベルの外面に wrap で貼り、外側へ SEAT_T の厚み。"""
    from build123d import Edge, Face, Vector, Wire

    from bope_claude_cad.surface_map import SeatParams, make_seat, surface_frame
    from shape_cache import cached

    fr = surface_frame(bface, tuple(P), tuple(u))
    zf, yf = np.array(list(fr.z_dir)), np.array(list(fr.y_dir))
    outward = bool(np.dot(zf, n) > 0)
    sy = 1.0 if np.dot(yf, v) > 0 else -1.0  # 局所の +y が上 v になる向き
    h, m = SEAT_H * sy, SEAT_H / 2 * sy
    V = lambda x, y: Vector(x, y, 0)  # noqa: E731
    outline = Face(Wire([Edge.make_three_point_arc(V(0, 0), V(SEAT_W / 2, m), V(0, h)),
                         Edge.make_three_point_arc(V(0, h), V(-SEAT_W / 2, m), V(0, 0))]))
    params = SeatParams(point=tuple(map(float, P)), x_dir=tuple(map(float, u)), thickness=SEAT_T, mode="wrap",
                        outward=outward, wrap_method="section")
    rep = {}

    def build():
        solid, r = make_seat(bface, outline, params)
        rep.update(r)
        return solid

    key = [np.round(P, 6).tolist(), np.round(u, 6).tolist(), SEAT_H, SEAT_W, SEAT_T, outward, sy]
    seat = cached("bell_stay_seat", key, __file__, build)
    if isinstance(seat, list):
        print(f"  seat: {len(seat)} solids (not fused)")
        seat = seat[0]
    if rep:
        print(f"  seat wrap report: long axis {params.extra.get('long_axis')}, width worst {rep.get('width_worst', 0):.4f}, "
              f"surface dev {rep.get('surface_dev', 0):.4f}, warnings {rep.get('warnings')}")
    bb = seat.bounding_box()
    print(f"stay seat: wrapped on bell face (local +y {'+' if sy > 0 else '-'}v, thicken {'+' if outward else '-'}face normal = outward), "
          f"t {SEAT_T:g}; valid {seat.is_valid}, volume {seat.volume:.3f} (area x t {SEAT_T * outline.area:.3f}), "
          f"{len(seat.faces())} faces, bbox {bb.size.X:.2f} x {bb.size.Y:.2f} x {bb.size.Z:.2f}")
    return seat


def main() -> None:
    import assy_with_valves as AW

    AW.main(hook=hook)
    __import__("shape_cache").phase("show done")


if __name__ == "__main__":
    main()
