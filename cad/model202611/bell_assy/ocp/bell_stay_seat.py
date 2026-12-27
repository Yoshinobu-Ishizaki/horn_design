"""朝顔1番管組立: ベルスクリューの所の大きい支柱座(2026-11-29、作り始め)。まずブランクのスケッチ。

1. 基準点: ベルスクリューの細い端の端面(上端 y = Y_SPLIT + ABOVE = 137、設計の座標)から SCREW_GAP(4)離れた
   y = 141 の平面と、ベルの外面との交線(円)と、ベル芯線の平面(設計の z = 0)との交点(最初は端面の上 y 137)。交点は軸の両側に 2 つあり、SIDE(+1: 組立で x の大きい方)を使う。
2. その点でのベルの外面の接平面。上(+v)はベル芯線の平面と接平面の交線の向き(+Y の側。2026-12-01 から。以前は +Y を接平面へ投影)、横(u)は n × v(n は外向きの法線)。
3. ブランク(2026-12-06 から楕円。高さ SEAT_H・幅 SEAT_W はそのまま、下の端を基準点に置く。以前の笹葉形は BLANK = "leaf"):
   支柱座(cad/braces/ocp/brace_plate_blank.py)の笹葉形を大きくした形。高さ SEAT_H(29.6、上下の尖点間。2026-12-07 に楕円 30 × 20)、
   幅 SEAT_W(15.244、28 × 19.6/36)、中心線(v 方向)に対して左右対称な 2 本の円弧だけ(尖点の丸みはなし)。
   円弧の半径 R = ((H/2)² + (W/2)²) / W(18.9)。下の尖点を基準点に置き、+v へ伸ばす。
4. 座(2026-11-29): ブランクをベルの外面に wrap(claude_cad_surface_map の section。縦 36・横 28 の長さを保つ)で貼り、
   その輪郭で切り取ったベルの外面のコピーに、外側へ SEAT_T(0.4)の厚みを付ける。
5. C1・C2(2026-11-29): C1 = 座の表面(外側、ベルから SEAT_T の面)とベル芯線の平面の交線
   (スクリュー側の端は P1 から C1_LEG(4.5)、2026-12-01)。C2 = ベル芯線の平面と
   1番管(壁)の交線のうち、ベルに近い側(C1 に最も近い線。外面)。C2 の上は C1 の上の端の y、下はベルスクリューの
   細い端の端面の平面(設計の y 137、2026-11-30)でトリム。P1・P2 は FROM_TIP の点から線に沿って組立の -Y へ DY(5)ずらす。
6. 中間曲線(2026-11-29): C1・C2 は上の端(V の先)で近づき、下へ V 字に開く。P1 = C1 のスクリュー側の端から P1_FROM_LOW(11.792)、
   P2 = C2 のスクリュー側の端から P2_FROM_LOW(20.769)(2026-12-01。以前は V の先からの道のり + -Y のずらし)。吹込管の支柱(mouthpipe_stay の u_curve)と同じく、7 次ベジェを両端 G2
   (線の接線と曲率ベクトル)で、V の先を回る U にする。目的は長さ L/L0 + U_SHAPE_W·L³∫(dκ/ds)² ds、条件は中の点が
   ベル・1番管・座の外。ベル平面の中に収まる(中の制御点 2 つは平面の中の 2 座標、端の長さ 4 つと合わせて 8 変数)。
   外の判定は、ベル・1番管・座とベル平面の交線の点列と、平面の中の外向きの法線(壁の内側を is_inside で決めた)。
7. 支柱(2026-11-30): C1 のスクリュー側の端 → P1 → 中間曲線 → P2 → C2 のスクリュー側の端の 3 本を、1 本の B スプライン
   (GeomAPI_PointsToBSpline、C2、許容差 FIT_TOL)に近似した芯線に沿って、直径 STAY_D(4)の円を掃引
   (BRepOffsetAPI_MakePipe、discrete trihedron)。座・1番管・ベルで切り、中間曲線の中点を含むかけらを残す。
   両端は、表面(座・1番管)の外向きの法線へ TIP_T(0.5)の点を通り、脚の向きに対して TIP_DEG(30°)の平面で切る。

- 全体(吹込管の支柱 mouthpipe_stay まで)を出したうえで足す。表示は座と支柱だけ(ブランクの輪郭・C1・C2・芯線は 2026-12-07 から出さない)。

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

SEAT_H = 30.0  # 高さ(+v 方向。下の端が基準点。36 → 19.6 → 29.6 2026-12-01、楕円にして 30 2026-12-07)
SEAT_W = 20.0  # 幅(u 方向。30 → 28 → 15.244(28 × 19.6/36)2026-12-01、楕円が細いので 20 2026-12-07)
SCREW_GAP = 4.0  # 基準点をベルスクリューの細い端の端面(y 137)から離す距離(ベルの軸の向き、+Y 設計。3 → 4 2026-11-29)
SEAT_T = 0.4  # 座の厚み(ベルの外面から外側へ)
P1_FROM_LOW = 11.792  # P1: C1(座の上)のスクリュー側の端(座の下の尖点)から道のり(2026-12-01、12/12 の位置: 35.031 − 23.239)
P2_FROM_LOW = 20.769  # P2: C2(1番管の上)のスクリュー側の端(ベルスクリューの細い端の平面)から道のり(2026-12-01、12/12 の位置)
STAY_D = 4.0  # 支柱の直径(2026-11-30)
TIP_T = 0.5  # 両端の先端の厚さ(座・1番管の表面から)
TIP_DEG = 30.0  # 両端の斜めカットの角度(脚の向きに対して)
FIT_TOL = 1e-3  # 3 本の線を 1 本のスプラインに近似するときの許容差
C1_LEG = 4.5  # C1 の脚: P1 からスクリュー側の端までの道のり。端は P1 と一緒に動く(C1_TRIM_LOW 10 の代わり、2026-11-30。9.5 → 4.5 2026-12-01)
U_SHAPE_W = 0.001  # 中間曲線の目的の滑らかさの項の重み(吹込管の支柱と同じ)
CLEAR_MIN = 0.0  # 中間曲線の中の点とベル・1番管・座の外面との最小の離れ(ベル平面の中で)
SIDE = +1  # 基準点: ベル芯線の平面との 2 つの交点のうち、組立の x が大きい方(+1)/小さい方(-1)
ARC_R = ((SEAT_H / 2) ** 2 + (SEAT_W / 2) ** 2) / SEAT_W  # 18.3(笹葉のとき)
BLANK = "ellipse"  # ブランクの形: "ellipse"(2026-12-06、全部の座を楕円に)または "leaf"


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
    # 上 v はベル芯線の平面の中(断面の線の接線)に取り、ブランクを平面に対して対称に置く(2026-12-01。
    # 以前は +Y を接平面へ投影した向きで、平面から約 5° 傾いていた)
    from mouthpipe_stay import bell_plane

    nb = bell_plane(M)[1]
    n = n - np.dot(n, nb) * nb
    n /= np.linalg.norm(n)
    v = np.cross(nb, n)
    v = v if v[1] > 0 else -v
    u = np.cross(n, v)
    return P, n, v, u, other, best.distance_to(Vector(*P)), y1, best


def blank(P, v, u):
    """ブランク(接平面の上の平らな面)と輪郭のワイヤ。下の端が P。BLANK = "ellipse" なら楕円(長軸 SEAT_H が v、短軸 SEAT_W が u)、
    "leaf" なら笹葉形(2 本の円弧)。"""
    from build123d import Edge, Face, Plane, Vector, Wire

    V = lambda a: Vector(*map(float, a))  # noqa: E731
    p0, p1 = P, P + SEAT_H * v
    m = P + SEAT_H / 2 * v
    if BLANK == "ellipse":
        e = Edge.make_ellipse(SEAT_H / 2, SEAT_W / 2, Plane(origin=V(m), x_dir=V(v), z_dir=V(np.cross(v, u))))
        w = Wire([e])
        return Face(w), w
    e1 = Edge.make_three_point_arc(V(p0), V(m + SEAT_W / 2 * u), V(p1))
    e2 = Edge.make_three_point_arc(V(p1), V(m - SEAT_W / 2 * u), V(p0))
    w = Wire([e1, e2])
    return Face(w), w


def hook(M, branch, others):
    """座・C1・C2・支柱・芯線を足す。M・ベル・ベルスクリュー・1番管の形(指紋)とソースが同じなら、計算も検証もせずにキャッシュから読む(2026-12-02)。"""
    import mouthpipe_stay as MPS
    from shape_cache import cached, fingerprint

    branch, p0, n0, c0 = MPS.hook(M, branch, others)
    bell = dict(others)["bell03_bell_wall"]
    screw = dict(others)["bellscrew"]
    key = [np.round(np.asarray(M, float), 9).tolist()] + [fingerprint(x) for x in (bell, screw, branch)] + [MPS.checks_enabled()]
    built = []
    shapes = cached("bell_stay_seat_step", key, __file__, lambda: built.append(1) or build(M, branch, bell, screw))
    if not built:
        seat, rod, path = shapes[0], shapes[4], shapes[5]
        print(f"stay seat: from the cache (inputs unchanged); seat volume {seat.volume:.3f}, seat stay valid {rod.is_valid}, "
              f"volume {rod.volume:.2f}, centerline {path.length:.3f}")
    # 表示は座と支柱だけ(2026-12-07): ブランクの輪郭・C1・C2・支柱の芯線は作図用なので出さない(shapes[1], [2], [3], [5])
    return (branch, p0 + [shapes[0], shapes[4]], n0 + ["bell_stay_seat", "seat_stay"], c0 + ["#c8a050", "#d4b060"])


def build(M, branch, bell, screw):
    """座・ブランクの輪郭・C1・C2・支柱・芯線(手順 1〜7)。検証もここで(作り直すときだけ)。"""
    P, n, v, u, other, dface, y1, bface = seat_frame(M, bell)
    from build123d import Vector

    print(f"stay seat: reference point (y {y1:g} design = bellscrew small end + {SCREW_GAP:g}, bell outer x bell centerline plane) "
          f"{np.round(P, 3).tolist()} (other side {np.round(other, 3).tolist()}); to bell face {dface:.2e}, "
          f"to bellscrew {screw.distance_to(Vector(*P)):.2e}")
    print(f"  normal {np.round(n, 4).tolist()}, up v {np.round(v, 4).tolist()} "
          f"(angle to +Y {np.degrees(np.arccos(np.clip(v[1], -1, 1))):.2f} deg), side u {np.round(u, 4).tolist()}")
    face, w = blank(P, v, u)
    expect = (np.pi * SEAT_H * SEAT_W / 4 if BLANK == "ellipse"
              else ARC_R**2 * (2 * np.arcsin(SEAT_H / 2 / ARC_R) - np.sin(2 * np.arcsin(SEAT_H / 2 / ARC_R))))
    print(f"  blank ({BLANK}): H {SEAT_H:g} x W {SEAT_W:g}, area {face.area:.3f} "
          f"(formula {expect:.3f}); "
          f"gap to bell at the centre {bell.distance_to(Vector(*(P + SEAT_H / 2 * v))):.3f}, at the top tip "
          f"{bell.distance_to(Vector(*(P + SEAT_H * v))):.3f}, at the side tips "
          f"{bell.distance_to(Vector(*(P + SEAT_H / 2 * v + SEAT_W / 2 * u))):.3f} / "
          f"{bell.distance_to(Vector(*(P + SEAT_H / 2 * v - SEAT_W / 2 * u))):.3f}")
    seat = build_seat(bface, P, n, v, u)
    c1, c2 = c1_c2(M, seat, bell, branch)
    uc, s1 = seat_u_curve(M, c1, c2, seat, bell, branch)
    L1 = c1.length
    c1 = trim_low_end(c1, L1 - s1 - C1_LEG)
    print(f"seat C1: screw-side end trimmed to P1 + {C1_LEG:g}: length {L1:.3f} -> {c1.length:.3f}; not under the core: "
          f"above P1 {L1 - P1_FROM_LOW:.3f}, below the leg {P1_FROM_LOW - C1_LEG:.3f}, "
          f"end {np.round(list(min(c1.start_point(), c1.end_point(), key=lambda v: v.Y)), 3).tolist()}")
    path = stay_path(c1, uc, c2)
    rod = build_stay(path, uc, seat, bell, branch)
    return [seat, w, c1, c2, rod, path]


def stay_path(c1, uc, c2):
    """C1 のスクリュー側の端 → P1(C1)→ 中間曲線 → P2 → C2 のスクリュー側の端(平面)を、1 本の B スプラインに近似する。"""
    from build123d import Edge, Vector, Wire
    from OCP.GeomAbs import GeomAbs_C2
    from OCP.GeomAPI import GeomAPI_PointsToBSpline
    from OCP.gp import gp_Pnt
    from OCP.collections import Array1_gp_Pnt

    from mouthpipe_stay import edge_frame

    def leg(c, P, low_first):
        """線 c(1 本のエッジ)の y の低い端と点 P の間。low_first なら低い端 → P、そうでなければ P → 低い端の点列。"""
        e = c if isinstance(c, Edge) else c.edges()[0]
        from scipy.optimize import minimize_scalar

        sg = np.linspace(0, e.length, 2001)
        k = int(np.argmin([np.linalg.norm(edge_frame(e, x)[0] - P) for x in sg]))
        r = minimize_scalar(lambda x: np.linalg.norm(edge_frame(e, x)[0] - P),
                            bounds=(sg[max(k - 1, 0)], sg[min(k + 1, len(sg) - 1)]), method="bounded", options={"xatol": 1e-10})
        s_p = float(r.x)
        s_lo = 0.0 if e.start_point().Y < e.end_point().Y else e.length
        ss = np.linspace(s_lo, s_p, max(int(abs(s_p - s_lo) / 0.25), 4) + 1)
        pts = [edge_frame(e, x)[0] for x in ss]
        return pts if low_first else pts[::-1]

    P1 = np.array(list(uc.start_point()))
    P2 = np.array(list(uc.end_point()))
    a = leg(c1, P1, True)
    m = [np.array(list(uc.position_at(t))) for t in np.linspace(0, 1, max(int(uc.length / 0.25), 8) + 1)]
    b = leg(c2, P2, False)
    # 最短点の探索の誤差(1e-7 台)で確認用の ref の Wire が「Edges are disconnected」になる環境があるので、端点を P1・P2 に一致させる
    # (2026-12-26。path を作る pts には a[-1]・b[0] を使わないので、形は変わらない)
    a[-1], b[0] = P1, P2
    pts = a[:-1] + m + b[1:]
    arr = Array1_gp_Pnt(1, len(pts))
    for i, q in enumerate(pts):
        arr.SetValue(i + 1, gp_Pnt(*map(float, q)))
    fit = GeomAPI_PointsToBSpline(arr, 3, 8, GeomAbs_C2, FIT_TOL)
    path = Edge(__import__("OCP.BRepBuilderAPI", fromlist=["x"]).BRepBuilderAPI_MakeEdge(fit.Curve()).Edge())
    ref = Wire([Edge.make_spline([Vector(*q) for q in a]), uc, Edge.make_spline([Vector(*q) for q in b])])
    dev = max(ref.distance_to(path.position_at(t)) for t in np.linspace(0, 1, 401))
    dev2 = max(path.distance_to(Vector(*q)) for q in pts)
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.BRepLProp import BRepLProp_CLProps

    ad = BRepAdaptor_Curve(path.wrapped)
    us = np.linspace(ad.FirstParameter(), ad.LastParameter(), 4001)
    kk = np.array([BRepLProp_CLProps(ad, float(u), 2, 1e-9).Curvature() for u in us])
    print(f"stay path: C1 leg {len(a)} pts + U curve + C2 leg {len(b)} pts -> one B-spline (deg {fit.Curve().Degree()}, "
          f"{fit.Curve().NbPoles()} poles, C2, tol {FIT_TOL:g}); length {path.length:.3f} "
          f"(legs {Wire([Edge.make_spline([Vector(*q) for q in a])]).length:.3f} + {uc.length:.3f} + "
          f"{Wire([Edge.make_spline([Vector(*q) for q in b])]).length:.3f}); deviation from the 3 curves {max(dev, dev2):.5f}; "
          f"max curvature {kk.max():.5f} (R {1 / kk.max():.3f}); start {np.round(pts[0], 3).tolist()} end {np.round(pts[-1], 3).tolist()}")
    return path


def build_stay(path, uc, seat, bell, branch):
    """芯線に沿って直径 STAY_D の円を掃引し、座・1番管(とベル)で切って外側を残し、両端を TIP_DEG で斜めに切る。"""
    from build123d import Circle, Plane, PositionMode, Polyline, Solid, Vector, Wire, extrude, make_face

    from mouthpipe_stay import section_edges
    from shape_cache import cached

    um = uc.position_at(0.5)
    cutters = [seat, branch, bell]

    def outward(sh, q):
        f = min(sh.faces(), key=lambda f: f.distance_to(Vector(*q)))
        nn = np.array(list(f.normal_at(Vector(*q))))
        return -nn if sh.is_inside(Vector(*(q + 0.05 * nn))) else nn

    th = np.deg2rad(TIP_DEG)

    def tip_cut(shape, A0, tl, nout, label):
        nout = nout - (nout @ tl) * tl
        nout = nout / np.linalg.norm(nout)
        side = np.cross(tl, nout)
        u1 = (STAY_D / 2 - TIP_T) / np.tan(th) + 2.0
        to3 = lambda uu, hh: Vector(*(A0 + uu * tl + hh * nout - 5.0 * side))  # noqa: E731
        poly = Polyline(to3(-2.0, TIP_T - 2.0 * np.tan(th)), to3(u1, TIP_T + u1 * np.tan(th)), to3(u1, 6.0), to3(-2.0, 6.0),
                        close=True)
        v0 = shape.volume
        out = shape - extrude(make_face(poly), amount=10.0, dir=Vector(*side))
        out = out if isinstance(out, Solid) else max(out.solids(), key=lambda x: x.volume)
        print(f"seat stay tip ({label}): cut {TIP_DEG:g} deg to the leg through {np.round(A0 + TIP_T * nout, 3).tolist()} "
              f"({TIP_T:g} above the surface), reaches the rod top {(STAY_D / 2 - TIP_T) / np.tan(th):.3f} from the end; "
              f"volume {v0:.2f} -> {out.volume:.2f}, valid {out.is_valid}")
        return out

    def build():
        from OCP.BRepOffsetAPI import BRepOffsetAPI_MakePipe
        from OCP.GeomFill import GeomFill_Trihedron

        sec = (Plane(origin=path.start_point(), z_dir=path.tangent_at(0.0)) * Circle(STAY_D / 2)).face()
        mp = BRepOffsetAPI_MakePipe(Wire([path]).wrapped, sec.wrapped, GeomFill_Trihedron.GeomFill_IsDiscreteTrihedron, False)
        mp.Build()
        sh = mp.Shape()
        rod = Solid.cast(sh) if isinstance(Solid.cast(sh), Solid) else Solid(sh)
        print(f"  seat stay rod: swept volume {rod.volume:.2f} (pi r^2 L {np.pi * STAY_D**2 / 4 * path.length:.2f}), "
              f"valid {rod.is_valid}", flush=True)
        out = rod
        for c in cutters:
            out = out - c
        keep = [x for x in out.solids() if x.is_inside(um)]
        print(f"  seat stay rod: {len(out.solids())} pieces after the cuts (seat, branch 1, bell), {len(keep)} with the U-curve midpoint")
        if len(keep) != 1:
            raise ValueError("seat stay: the outer piece is not unique")
        out = keep[0]
        if not out.is_valid:
            out = out.fix()
        A0 = np.array(list(path.start_point()))
        out = tip_cut(out, A0, np.array(list(path.tangent_at(0.0))), outward(seat, A0), "seat side")
        A1 = np.array(list(path.end_point()))
        out = tip_cut(out, A1, -np.array(list(path.tangent_at(1.0))), outward(branch, A1), "branch 1 side")
        return out

    pts = np.array([list(path.position_at(t)) for t in np.linspace(0, 1, 21)])
    key = [np.round(pts, 6).tolist(), STAY_D, TIP_T, TIP_DEG, [round(c.volume, 6) for c in cutters], "pipe discrete, tips"]
    stay = cached("bell_seat_stay", key, __file__, build)
    from mouthpipe_stay import checks_enabled

    gaps = None
    if checks_enabled():  # 断面の途切れの確認は --check のときだけ(2026-12-08、約 1 分かかるため)
        gaps = []
        for x in np.arange(0.25, path.length, 0.5):
            pq = path.position_at(x, position_mode=PositionMode.LENGTH)
            tq = path.tangent_at(x, position_mode=PositionMode.LENGTH)
            if not section_edges(stay, list(pq), list(tq)):
                gaps.append(round(float(x), 2))
    print(f"seat stay: D {STAY_D:g} along the {path.length:.3f} centerline, cut by the seat, branch 1 and the bell, tips {TIP_DEG:g} deg / "
          f"{TIP_T:g}; valid {stay.is_valid}, volume {stay.volume:.2f}"
          + ("" if gaps is None else f"; cross-sections every 0.5: {len(gaps)} empty" + (f" at {gaps[:20]}" if gaps else "")))
    return stay


def tip_frame(e, s_from_tip, tip_at_start, dy=0.0):
    """線 e の V の先から道のり s の点を、さらに線に沿って組立の y が dy 下がるところまで動かした点、
    U へ入る向き(V の先へ)、曲率ベクトル。"""
    from mouthpipe_stay import edge_frame

    at = lambda s: edge_frame(e, s if tip_at_start else e.length - s)  # noqa: E731
    s = s_from_tip
    if dy:
        y0 = at(s)[0][1]
        lo, hi = s, e.length
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if at(mid)[0][1] > y0 - dy else (lo, mid)
        s = 0.5 * (lo + hi)
    p, T, k, N = at(s)
    return p, (-T if tip_at_start else T), k * N, s


def low_frame(e, s_from_low):
    """線 e の y の低い端(スクリュー側)から道のり s の点、U へ入る向き(低い端から離れる向き)、曲率ベクトル、V の先からの道のり。"""
    from build123d import Edge

    from mouthpipe_stay import edge_frame

    e = e if isinstance(e, Edge) else e.edges()[0]
    low_at_start = e.start_point().Y < e.end_point().Y
    p, T, k, N = edge_frame(e, s_from_low if low_at_start else e.length - s_from_low)
    return p, (T if low_at_start else -T), k * N, e.length - s_from_low


def seat_u_curve(M, c1, c2, seat, bell, branch):
    """P1(C1 上)→ P2(C2 上)を、V の先を回る平面の 7 次ベジェ(両端 G2)でつなぐ。"""
    from build123d import Edge, Vector
    from scipy.optimize import minimize
    from scipy.spatial import cKDTree

    from claude_cad.solved import solved
    from mouthpipe_stay import bell_plane, bez, bez_curv, section_edges
    from shape_cache import memo_value

    o, nb = bell_plane(M)
    ends = lambda e: (np.array(list(e.start_point())), np.array(list(e.end_point())))  # noqa: E731
    a = ends(c1)
    b = ends(c2)
    dmin = min((np.linalg.norm(x - y), i, j) for i, x in enumerate(a) for j, y in enumerate(b))
    t1s, t2s = dmin[1] == 0, dmin[2] == 0  # V の先が始点か
    print(f"  V tip detection: C1 tip at {'start' if t1s else 'end'}, C2 tip at {'start' if t2s else 'end'} (min end distance {dmin[0]:.3f})")
    pa, Ta, Ka, s1 = low_frame(c1, P1_FROM_LOW)
    pb, Tb_in, Kb, s2 = low_frame(c2, P2_FROM_LOW)
    Tb = -Tb_in  # U から出る向き(V の先から離れる)
    proj = lambda v: v - (v @ nb) * nb  # noqa: E731
    Ta, Tb, Ka, Kb = proj(Ta), proj(Tb), proj(Ka), proj(Kb)
    Ta, Tb = Ta / np.linalg.norm(Ta), Tb / np.linalg.norm(Tb)
    e1 = (pb - pa) / np.linalg.norm(pb - pa)
    e1 = proj(e1)
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(nb, e1)
    # 外の判定の点列: ベル・1番管・座とベル平面の交線(P1・P2 のまわり)
    box_c, R = 0.5 * (pa + pb), 60.0
    cloud, normals = [], []
    for sh in (bell, branch, seat):
        for e in section_edges(sh, o, nb):
            bb = e.bounding_box()
            if (bb.max.X < box_c[0] - R or bb.min.X > box_c[0] + R or bb.max.Y < box_c[1] - R or bb.min.Y > box_c[1] + R):
                continue
            nsmp = max(int(e.length / 0.25), 8)
            sg = None  # 外向きの側は線ごとに 1 回だけ決める(壁の内側の反対。法線は接線 × 平面の法線で線に沿って連続)
            for t in np.linspace(0, 1, nsmp + 1):
                q = np.array(list(e.position_at(t)))
                if np.linalg.norm(q - box_c) > R:
                    continue
                tg = np.array(list(e.tangent_at(t)))
                nn = np.cross(nb, tg)
                nn /= np.linalg.norm(nn)
                if sg is None:
                    sg = -1.0 if sh.is_inside(Vector(*(q + 0.1 * nn))) else 1.0
                cloud.append(q)
                normals.append(sg * nn)
    cloud, normals = np.array(cloud), np.array(normals)
    tree = cKDTree(cloud)
    print(f"seat U curve: clearance cloud {len(cloud)} points (bell, branch 1, seat x bell plane within {R:g})", flush=True)

    def clear(pts):
        _, jj = tree.query(pts)
        return np.einsum("ij,ij->i", pts - cloud[jj], normals[jj]) - CLEAR_MIN

    n = 7
    t = np.linspace(0, 1, 801)
    tc = np.linspace(0.03, 0.97, 95)
    L0 = float(np.linalg.norm(pb - pa))

    def cps(x):
        a0, b0, a1, b1 = x[:4]
        P1 = pa + a0 * Ta
        P2 = P1 + b0 * Ta + n / (n - 1) * a0 * a0 * Ka
        P6 = pb - a1 * Tb
        P5 = P6 - b1 * Tb + n / (n - 1) * a1 * a1 * Kb
        q3 = pa + x[4] * e1 + x[5] * e2
        q4 = pa + x[6] * e1 + x[7] * e2
        return np.array([pa, P1, P2, q3, q4, P5, P6, pb])

    def metrics(cp):
        k, sp = bez_curv(cp, t)
        ds = sp / (len(t) - 1)
        dm = 0.5 * (ds[1:] + ds[:-1])
        L = float(dm.sum())
        return k, L, float(np.sum((np.diff(k) / dm) ** 2 * dm))

    def obj(x):
        _, L, J = metrics(cps(x))
        return L / L0 + U_SHAPE_W * J * L**3

    def solve():
        g = 0.5 * L0
        q3 = pa + g * Ta + 0.3 * (pb - pa)
        q4 = pb - g * Tb + 0.3 * (pa - pb)
        x0 = np.r_[g / 3, g / 3, g / 3, g / 3, (q3 - pa) @ e1, (q3 - pa) @ e2, (q4 - pa) @ e1, (q4 - pa) @ e2]
        cons = [{"type": "ineq", "fun": lambda x: clear(bez(cps(x), tc))}]
        bnds = [(0.3, 60)] * 4 + [(None, None)] * 4
        r = minimize(obj, x0, method="SLSQP", bounds=bnds, constraints=cons, options=dict(maxiter=1000, ftol=1e-12))
        return r.x.tolist(), bool(r.success), str(r.message)

    key = [np.round(np.r_[pa, Ta, Ka, pb, Tb, Kb], 9).tolist(), len(cloud), U_SHAPE_W, CLEAR_MIN, n]
    # 答えは git の solved/seat_u_curve.json から(計算機による差をなくす。2026-12-27)。点群の数は計算機で変わりうるので条件に入れない。
    # 両端は 1番管・座とベル平面の交線の上にあり、CPU によって位置が 6e-5 mm、向きが 8e-4(0.05°)ほど動くので、分けて比べる。
    # 制御点は今の両端と向きから組むので、答えを使っても、つなぎ目の位置と向きはずれない
    rnd = lambda *v: np.round(np.r_[v], 9).tolist()  # noqa: E731
    inputs = {"point": rnd(*pa, *pb), "dir": rnd(*Ta, *Tb), "curvature": rnd(*Ka, *Kb), "const": [U_SHAPE_W, CLEAR_MIN, n]}
    tol = {"point": 1e-3, "dir": 3e-3, "curvature": 1e-3}
    x, ok, msg = memo_value("seat_u_curve", key, __file__,
                            lambda: solved(Path(__file__).resolve().parent / "solved/seat_u_curve.json", inputs, solve, tol=tol))
    cp = cps(np.array(x))
    k, L, J = metrics(cp)
    uc = Edge.make_bezier(*[Vector(*p) for p in cp])
    off = max(abs((q - o) @ nb) for q in cp)
    print(f"seat U curve: deg-7 Bezier, {'ok' if ok else 'NOT CONVERGED: ' + msg}; P1 {np.round(pa, 3).tolist()} "
          f"({P1_FROM_LOW:g} from the screw-side end of C1, {s1:.3f} from the V tip), P2 {np.round(pb, 3).tolist()} "
          f"({P2_FROM_LOW:g} from the screw-side end of C2, {s2:.3f} from the V tip); "
          f"length {L:.3f} (|P1 P2| {L0:.3f}), max curvature {k.max():.5f} (R {1 / k.max():.3f}) at t {t[k.argmax()]:.3f}, "
          f"end curvature {k[0]:.5f} / {k[-1]:.5f} (lines {np.linalg.norm(Ka):.5f} / {np.linalg.norm(Kb):.5f}), "
          f"L^3 int(dk/ds)^2 ds {J * L**3:.3f}; control points off the bell plane {off:.1e}; "
          f"min clearance (model) {clear(bez(cp, tc)).min() + CLEAR_MIN:.4f}")
    from build123d import Vertex

    ti = np.linspace(0.02, 0.98, 49)
    pts = bez(cp, ti)
    from mouthpipe_stay import checks_enabled

    for nm, sh in ((("bell", bell), ("branch 1", branch), ("seat", seat)) if checks_enabled() else ()):  # 確認は --check のときだけ(2026-12-08)
        dd = np.array([sh.distance_to(Vertex(*q)) for q in pts])
        ins = sum(bool(sh.is_inside(Vector(*q))) for q in pts)
        print(f"  U curve (t 0.02..0.98) to {nm}: min {dd.min():.3f} at t {ti[dd.argmin()]:.2f}, points inside {ins}")
    return uc, s1


def trim_low_end(e, d):
    """エッジ e の y の低い方(ベルスクリューの側)の端を、道のりで d 短くする。"""
    from build123d import Edge
    from OCP.BRep import BRep_Tool
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge
    from OCP.GCPnts import GCPnts_AbscissaPoint

    if d <= 0:
        return e
    ad = BRepAdaptor_Curve(e.wrapped)
    u0, u1 = ad.FirstParameter(), ad.LastParameter()
    curve = BRep_Tool.Curve_s(e.wrapped, u0, u1)
    if e.start_point().Y < e.end_point().Y:
        u0 = GCPnts_AbscissaPoint(ad, float(d), u0).Parameter()
    else:
        u1 = GCPnts_AbscissaPoint(ad, -float(d), u1).Parameter()
    return Edge(BRepBuilderAPI_MakeEdge(curve, u0, u1).Edge())


def c1_c2(M, seat, bell, branch):
    """C1: 座の外側の面 × ベル芯線の平面(トリムしない)。C2: 1番管 × ベル芯線の平面のうち C1 に近い線を、上は C1 の上の端の y、
    下はベルスクリューの細い端の端面の平面でトリム。"""
    from build123d import Box, Pos, Vector, Wire

    from mouthpipe_stay import bell_plane, section_edges

    o, nb = bell_plane(M)
    e1 = [e for f in seat.faces() for e in section_edges(f, o, nb)]
    e1 = [e for e in e1 if abs(bell.distance_to(e.center()) - SEAT_T) < 0.05 and e.length > 1]
    if len(e1) != 1:
        raise ValueError(f"C1: {len(e1)} edges on the seat outer face")
    c1 = e1[0]  # スクリュー側の端は P1 が決まってから C1_LEG でトリム(hook)
    bb1 = c1.bounding_box()
    y0, y1 = bb1.min.Y, bb1.max.Y
    e2 = [e for f in branch.faces() for e in section_edges(f, o, nb)]
    # C2 の上(V の先)は C1 の上の端の y、下はベルスクリューの細い端の端面の平面(設計の y = Y_SPLIT + ABOVE、2026-11-30)
    import bellscrew_thread as BT
    from build123d import Align, Plane

    Mi = np.asarray(M, float)
    ys = BT.Y_SPLIT + BT.ABOVE
    q = Mi[:3, :3] @ np.array([0.0, ys, 0.0]) + Mi[:3, 3]
    ny = Mi[:3, :3] @ np.array([0.0, 1.0, 0.0])
    big = 2000.0
    yb = y0 - 100.0
    win = Pos(0, (yb + y1) / 2, 0) * Box(big, y1 - yb, big)
    half = Plane(origin=tuple(q), z_dir=tuple(ny)) * Box(big, big, big, align=(Align.CENTER, Align.CENTER, Align.MIN))
    win = win & half
    cut = []
    for e in e2:
        b = e.bounding_box()
        if b.max.Y < yb or b.min.Y > y1:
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
          f"C2 to bell {bell.distance_to(c2):.3f}; lower end trimmed by the bellscrew small-end plane (design y {ys:g}), "
          f"end off the plane {[round(float((np.array(list(v)) - q) @ ny), 6) for v in (c2.start_point(), c2.end_point())]}")
    return c1, c2


def build_seat(bface, P, n, v, u):
    """ブランクをベルの外面に wrap で貼り、外側へ SEAT_T の厚み。"""
    from build123d import Edge, Face, Plane, Vector, Wire

    from claude_cad.surface_map import SeatParams, make_seat, surface_frame
    from shape_cache import cached

    fr = surface_frame(bface, tuple(P), tuple(u))
    zf, yf = np.array(list(fr.z_dir)), np.array(list(fr.y_dir))
    outward = bool(np.dot(zf, n) > 0)
    sy = 1.0 if np.dot(yf, v) > 0 else -1.0  # 局所の +y が上 v になる向き
    h, m = SEAT_H * sy, SEAT_H / 2 * sy
    V = lambda x, y: Vector(x, y, 0)  # noqa: E731
    if BLANK == "ellipse":  # 2026-12-07: ここも楕円に(12-06 は表示用の輪郭 blank() だけ楕円で、貼る輪郭は笹葉のままだった)
        outline = Face(Wire([Edge.make_ellipse(SEAT_H / 2, SEAT_W / 2, Plane(origin=(0, m, 0), x_dir=(0, 1, 0), z_dir=(0, 0, 1)))]))
    else:
        outline = Face(Wire([Edge.make_three_point_arc(V(0, 0), V(SEAT_W / 2, m), V(0, h)),
                             Edge.make_three_point_arc(V(0, h), V(-SEAT_W / 2, m), V(0, 0))]))
    params = SeatParams(point=tuple(map(float, P)), x_dir=tuple(map(float, u)), thickness=SEAT_T, mode="wrap",
                        outward=outward, wrap_method="section")
    rep = {}

    def build():
        solid, r = make_seat(bface, outline, params)
        rep.update(r)
        return solid

    key = [np.round(P, 6).tolist(), np.round(u, 6).tolist(), SEAT_H, SEAT_W, SEAT_T, outward, sy, BLANK]
    seat = cached("bell_stay_seat", key, __file__, build)
    if isinstance(seat, list):
        print(f"  seat: {len(seat)} solids (not fused)")
        seat = seat[0]
    if rep:
        print(f"  seat wrap report: long axis {params.extra.get('long_axis')}, width worst {rep.get('width_worst', 0):.4f}, "
              f"surface dev {rep.get('surface_dev', 0):.4f}, warnings {rep.get('warnings')}")
    bb = seat.bounding_box()
    print(f"stay seat: wrapped on bell face (local +y {'+' if sy > 0 else '-'}v, thicken {'+' if outward else '-'}face normal = outward), "
          f"t {SEAT_T:g}; valid {seat.is_valid}, volume {seat.volume:.3f} (area x t {SEAT_T * outline.area:.3f}; blank {BLANK}, area {outline.area:.3f}), "
          f"{len(seat.faces())} faces, bbox {bb.size.X:.2f} x {bb.size.Y:.2f} x {bb.size.Z:.2f}")
    return seat


def main() -> None:
    import assy_with_valves as AW

    AW.main(hook=hook)
    __import__("shape_cache").phase("show done")


if __name__ == "__main__":
    main()
