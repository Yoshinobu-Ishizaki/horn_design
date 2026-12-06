"""F第2抜差組立: 頭管(f2bow、R10 の半円 + 直管 5)の頭に、指掛け座と指掛けリングを付ける。

指掛け座(2026-12-02。最初は「補強板」と呼んでいた。2026-12-03 に指掛け座と呼ぶことにした):

- ブランク(2026-12-06 から楕円: 長さ PLATE_L 36 × 幅 PLATE_W 10。BLANK = "leaf" で下の笹葉形):
- 笹葉形(2026-12-03 改): 最大幅 PLATE_W = 10・長さ PLATE_L = 36 の笹葉形。上下それぞれ 1 本の円弧(中央 x = 0 で幅 10)で、
  先端を R TIP_R = 2 で丸める(円弧と先端の R は接する。先端の R の外側の端が全長 36)。中央の幅一定の部分(FLAT_L)は 0(12 にしたのは取りやめ)。
  円弧の半径 R は、先端の R の中心 (a - r, 0) と円弧の中心 (f, b - R) の距離が R - r になる条件から
  R = ((a - r - f)² + b² - r²) / (2(b - r)) = 277/6 ≈ 46.167(a = 18、b = 5、f = 0、r = 2)。
- 位置: 頭の外側のいちばん先(U の外周の頂点。スライド座標の -Y の端、管の表面)。長さは管軸に沿って、頂点から左右均等に 18 ずつ。
- マップ: surface_map の wrap(section)。長手(長さ 36)を管軸方向(頂点の接線 = X)に、幅 10 を管の周方向に、どちらも長さを保って貼る。
- 厚さ PLATE_T = 0.4、管の外側へ。
- 裏面を頭管のトーラスそのものにする(2026-12-05): wrap で写した座の裏面は B スプライン面で、トーラスから -0.08〜+0.10 ずれ、頭管と
  重なっていた(F2 で 24.07)。写した座を法線の両側へ CUT_T = 1 ずつ厚くした形を型抜きに使い、頭管のトーラス(小半径 r)と、
  小半径 r + PLATE_T の同心のトーラスの間の殻から切り出す。輪郭は写したものと同じ、裏面と表面は厳密なトーラス。
指掛けリング(2026-12-03): 内径 RING_ID = 20、断面の円が φ RING_D = 3 のトーラス(中心円の半径 11.5)。
- リングの中心円の面を、頭管の芯線の面(z = 頭管の z の中央)に一致させる。
- 中心の x は頭(U の曲げ)の中心にそろえ、y は指掛け座の外側に接するまで -Y 側から寄せる(距離 0 になるまで、距離の分だけ動かす)。

    python3 cad/valves/ocp/warm.py run cad/model202611/valve_assy/f2_slide/ocp/f2_finger_hook.py
表示は F第2抜差(cad/valves/ocp/valve2_f2_slide.py の部品)と第 2 植込みに、指掛け座と指掛けリングを足す。
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "model202611")))
import model_paths  # noqa: E402

ROOT = model_paths.add()

PLATE_L, PLATE_W, PLATE_T = 36.0, 10.0, 0.4
FLAT_L = 0.0  # 中央の、幅が一定の長方形の長さ
TIP_R = 2.0  # 先端の丸み
COLOR = "#d4b060"
RING_ID, RING_D = 20.0, 3.0  # 指掛けリングの内径と、断面の円の直径
CUT_T = 1.0  # 写した座を型抜きにするときの、法線の両側への厚さ
BLANK = "ellipse"  # ブランクの形: "ellipse"(2026-12-06、全部の座を楕円に)または "leaf"


def leaf(length=PLATE_L, width=PLATE_W, flat=FLAT_L, r=TIP_R):
    """笹葉形の輪郭(XY 平面、中心が原点、長さは X)。中央 flat は幅一定、その先は長辺に接する円弧、先端は R r。"""
    import math

    from build123d import Face, Line, ThreePointArc, Wire

    a, b, f = length / 2, width / 2, flat / 2
    R = ((a - r - f) ** 2 + b * b - r * r) / (2 * (b - r))  # 円弧の半径
    out = []
    for sx in (1, -1):  # +X の先端、-X の先端(x を反転)
        c = (f, b - R)  # 上側の円弧の中心(+X 側)
        u = ((a - r - c[0]), -c[1])
        n = math.hypot(*u)
        t = (c[0] + R * u[0] / n, c[1] + R * u[1] / n)  # 円弧と先端の R の接点
        def arc_mid(c, p, q, rad):  # 中心 c、半径 rad の円の、p と q の間の点
            m = ((p[0] + q[0]) / 2 - c[0], (p[1] + q[1]) / 2 - c[1])
            k = rad / math.hypot(*m)
            return (c[0] + m[0] * k, c[1] + m[1] * k)
        pts = [(f, b), arc_mid(c, (f, b), t, R), t, (a, 0.0), (t[0], -t[1]), arc_mid((c[0], -c[1]), (t[0], -t[1]), (f, -b), R), (f, -b)]
        out.append([(sx * x, y if sx == 1 else -y) for x, y in pts])
    p, q = out
    line = (lambda u, v: [Line(u, v)]) if f > 0 else (lambda u, v: [])  # f = 0 なら上下の円弧は中央でそのままつながる
    edges = ([ThreePointArc(p[0], p[1], p[2]), ThreePointArc(p[2], p[3], p[4]), ThreePointArc(p[4], p[5], p[6])] + line(p[6], q[0])
             + [ThreePointArc(q[0], q[1], q[2]), ThreePointArc(q[2], q[3], q[4]), ThreePointArc(q[4], q[5], q[6])] + line(q[6], p[0]))
    return Face(Wire(edges))


def outline(length=PLATE_L, width=PLATE_W):
    """座のブランク(XY 平面、中心が原点、長さは X)。BLANK の形。"""
    if BLANK != "ellipse":
        return leaf(length, width)
    from build123d import BuildSketch, Ellipse

    with BuildSketch() as sk:
        Ellipse(length / 2, width / 2)
    return sk.sketch.faces()[0]


def plate(bow):
    """頭管 bow(ワールド)の頭に指掛け座。戻り値: (板, 報告, 頂点)。"""
    import numpy as np
    from build123d import Vector

    from bope_claude_cad.surface_map import SeatParams, make_seat

    bb = bow.bounding_box()
    tor = [f for f in bow.faces() if f.geom_type.name == "TORUS"]
    # 頭の外側の頂点: 曲げの部分の -Y の端(管軸は X 向き)
    top = Vector((bb.min.X + bb.max.X) / 2, bb.min.Y, (bb.min.Z + bb.max.Z) / 2)
    face = min(tor, key=lambda f: f.distance_to(top))
    cutter = None
    for outward in (True, False):  # 写した座を法線の両側へ厚くした形(型抜き)
        params = SeatParams(point=tuple(top), x_dir=(1.0, 0.0, 0.0), thickness=CUT_T, mode="wrap", outward=outward, long_axis="x")
        sol, rep = make_seat(face, outline(), params)
        cutter = sol if cutter is None else cutter + sol
    n = face.normal_at(top)
    if float(np.dot([n.X, n.Y, n.Z], [0, -1, 0])) < 0:
        print("warning: face normal points inward at the top")
    shell = torus_shell(face, PLATE_T)
    solid = shell & cutter
    solid = solid.solids()[0] if len(solid.solids()) == 1 else solid
    return solid, rep, top


def torus_shell(face, t):
    """トーラスの面 face(頭管の外面)と、同じ中心円で小半径を t だけ大きくしたトーラスの間の殻(全周)。"""
    from build123d import Solid
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeTorus
    from OCP.gp import gp_Ax2

    tor = BRepAdaptor_Surface(face.wrapped).Torus()
    ax3 = tor.Position()
    ax2 = gp_Ax2(ax3.Location(), ax3.Direction(), ax3.XDirection())
    R, r = tor.MajorRadius(), tor.MinorRadius()
    return Solid(BRepPrimAPI_MakeTorus(ax2, R, r + t).Shape()) - Solid(BRepPrimAPI_MakeTorus(ax2, R, r).Shape())


def ring(bow, seat, tol=1e-4):
    """指掛けリング。戻り値: (リング, 中心, seat との距離)。頭管の芯線の面に置き、-Y 側から seat(指掛け座。Bb第2 では棒)に接するまで寄せる。"""
    from build123d import Pos, Torus

    R, r = RING_ID / 2 + RING_D / 2, RING_D / 2
    bb, sb = bow.bounding_box(), seat.bounding_box()
    xc, zc = (bb.min.X + bb.max.X) / 2, (bb.min.Z + bb.max.Z) / 2  # 頭の中心の x、芯線の面の z
    yc = sb.min.Y - R - r - 1.0  # 1 mm 離して始める
    for _ in range(50):
        t = Pos(xc, yc, zc) * Torus(R, r)
        d = t.distance_to(seat)
        if d < tol:
            break
        yc += d  # 接点は x = 0 付近の頂点どうしなので、距離の分だけ +Y へ寄せる
    return t, (xc, yc, zc), d


def build():
    """F第2抜差の部品と、指掛け座・指掛けリング。戻り値: (抜差の部品 dict, 座, リング)。"""
    import valve2_f2_slide as V2F

    parts, info, _ = V2F.build()
    bow = parts["bow"]
    p, rep, top = plate(bow)
    print(f"finger seat: top {[round(v, 3) for v in top]}, valid {p.is_valid}, volume {p.volume:.4f}, "
          f"distance to the bow {p.distance_to(bow):.4f}")  # 板の裏はトーラスとほぼ一致するので、& の体積は当てにならない(負になる)
    for k in ("long_axis", "widths", "width_worst", "area_ratio", "warnings"):
        if k in rep:
            print(f"  {k}: {rep[k]}")
    rg, rc, rd = ring(bow, p)
    rb = rg.bounding_box()
    print(f"finger ring: ID {RING_ID:g}, section D {RING_D:g}, centre {[round(v, 4) for v in rc]}, distance to the seat {rd:.2e}, "
          f"to the bow {rg.distance_to(bow):.3f}, valid {rg.is_valid}, y {rb.min.Y:.3f}..{rb.max.Y:.3f}")
    pb = p.bounding_box()
    print(f"  plate bbox x {pb.min.X:.3f}..{pb.max.X:.3f} (span {pb.max.X - pb.min.X:.3f}), y {pb.min.Y:.3f}..{pb.max.Y:.3f}, z {pb.min.Z:.3f}..{pb.max.Z:.3f}")
    return parts, p, rg


def main():
    from ocp_vscode import Camera

    import valve2_f2_slide as V2F
    from bope_claude_cad.viewer import show
    from valve_row import build_row_cached

    parts, p, rg = build()
    row = build_row_cached()
    case, ks, names = row[V2F.VALVE]
    show(case, *ks, *parts.values(), p, rg,
         names=[f"{V2F.VALVE}_case"] + names + [f"fslide2_{k}" for k in parts] + ["fslide2_finger_seat", "fslide2_finger_ring"],
         colors=[None] * (1 + len(ks) + len(parts)) + [COLOR, COLOR], reset_camera=Camera.KEEP)


if __name__ == "__main__":
    main()
