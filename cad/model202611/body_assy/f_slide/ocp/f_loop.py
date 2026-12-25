"""F 管のループ(2026-12-25): F 管の全長を、実際に通る流路で 3695.1 にするため、F 管 1・2 を U 字管 3 つのループにする。
座標は管体組立のワールド。ユーザーのスケッチ(2026-12-25)と指示「黄から桃への折り返しはベル平面に置く」「ベル内円からはみ出さない」。

流路(第 4 の 2 階右上から):
  枝管の直線・つなぎ A・ベルの内側に沿う曲線(f_route_r の初めの 3 区間) → 底へ入る曲線 BOTTOM_CP(ベル平面、G2 の 5 次ベジェ)
  → U1(-X 側、底 y Y_BOTTOM → Y_TOP、両方の脚がベル平面) → U2(+X 側、→ y Y_BACK、両方の脚がベル平面、U1 と同じ形) → U3(-X 側、→ F 管抜差の中管 2 の軸)
  → 中管 2 → 抜差の頭(+X 側、f_slide_inner) → 中管 1 → F 管 3(f_route)。
U 字管は基本形(ubows のピッチ 50)の相似形で、両端に直線 LEG = 5。U1 の x は、F 管の全長が F_TARGET になるように決まる。

ここには形の計算だけを置く。組立の連鎖では、抜差の頭(u_tube)を f_slide_inner が、曲線の先のループ(route)を f_route_r が使う。
表示は全体(cad/basic_parts/ocp/finger_hook_on_assy.py --whole)で。
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "model202611")))
import model_paths  # noqa: E402

ROOT = model_paths.add()

F_TARGET = 3695.1  # F 管の全長(実際に通る管だけ)。f′ +20.1 セント(impedance/model202611)
# F のとき通る管のうち、組立の芯線から測る行。残りの行は f_lengths.csv の値を使う
MEASURED = ("f_tube_12", "f_slide_gap2", "f_slide_inner2", "f_slide_bow", "f_slide_inner", "f_slide_gap", "f_tube_3", "main_bow")

# 底へ入る曲線の制御点(ベル平面の中)。始まりは f_route_r の曲線の終わり(向き・曲率をそろえる)、終わりは底の直線(-X 向き、曲率 0)。
# x = 80 で 1番管との外面の間が 1.4(支柱 f_brace_tube1_branch1 の所)、ほかでもベル・1番管・その桂から 1.4 以上の条件で、曲率の最大と変化が
# 小さくなるように解いた(2026-12-25 ユーザー指示。最小半径 105.1、桂 ferrule_bell_branch1 と 1.46。前の形は x 80 で 2.06・桂と 1.28・最小半径 91.4)
BOTTOM_CP = ((133.942244, -49.945414, 58.980102), (135.103543, -65.459092, 60.201055), (136.833293, -120.093557, 64.50088),
             (97.890429, -182.0, 69.37327), (38.265462, -182.0, 69.37327), (15.0, -182.0, 69.37327))
U_PITCH = 50.0  # U1・U2 のピッチ(ベル平面の中で測る。2026-12-25 ユーザー指示。前は 54.17・57.15)。底・U1-U2・U2-U3 の 3 本の直線はどれもベル平面の上
_DY = U_PITCH * 0.99692 / float(np.hypot(0.99692, 0.07846))  # ベル平面の中の U_PITCH の、y の向きの長さ
Y_TOP = BOTTOM_CP[-1][1] + _DY  # U1 → U2 の直線の y
Y_BACK = Y_TOP + _DY  # U2 → U3 の直線の y(前は y -72.5・z 51.5 で、ベル平面より 9.3 下)
U2_APEX, U3_APEX = 70.0, -72.0  # 芯線の頂点の x(U2 は +X 側、U3 は -X 側)。U2 は 60 → 70(2026-12-25、ピッチを 50 に縮めて短くなった分を補い、U1 の位置を保つ)
LEG = 5.0  # U 字管の両端の直線
# route() の辺の番号: 0 枝管の直線、1 つなぎ A、2 ベルに沿う曲線、3 底へ入る曲線、4 底の直線、5-7 U1、8 直線、9-11 U2、12 直線、13-15 U3、16 中管 2 の手前の直線
EDGE_U1, EDGE_U1_U2, EDGE_U2_U3 = 5, 8, 12


def bell_plane_z(y):
    """ベル平面(法線 (0, 0.07846, 0.99692))の、y での z。"""
    return 62.713 - 0.07846 / 0.99692 * (y + 97.374)


def u_base():
    """基本の U(ピッチ 50)の曲がりの辺と、曲がりの長さ・頂点の高さ・最小半径。"""
    import branch2_u as U

    w, info = U.u_wire_local(50.0)
    return w.edges()[1], w.length - 2 * LEG, info["h"], info["rmin"]


def u_tube(p0, p1, apex=None, sgn=1.0, leg_x=None):
    """(y, z) = p0 → p1 の U の芯線。sgn: 頂点の向き(±X)。apex: 頂点の x、または leg_x: 直線の始まりの x。dict: edges・length・x・pitch・rmin。"""
    from build123d import Edge, Plane, Vector
    from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
    from OCP.gp import gp_Pnt, gp_Trsf

    curve, length, h, rmin = u_base()
    a, b = np.array(p0), np.array(p1)
    pitch = float(np.linalg.norm(b - a))
    f = pitch / 50.0
    x = leg_x if leg_x is not None else apex - sgn * (LEG + h * f)
    ev = np.array([0.0, *(b - a)]) / pitch
    pl = Plane(origin=(x, *((a + b) / 2)), x_dir=tuple(ev), z_dir=tuple(np.cross(ev, [sgn, 0.0, 0.0])))
    t = gp_Trsf()
    t.SetScale(gp_Pnt(0, LEG, 0), f)  # 直線の端の高さを基準に相似に拡大する(Shape.scale は中心がずれる)
    c = pl.from_local_coords(Edge(BRepBuilderAPI_Transform(curve.wrapped, t, True).Shape()))
    s = lambda x0, x1, q: Edge.make_line(Vector(x0, *q), Vector(x1, *q))  # noqa: E731
    return dict(edges=[s(x, x + sgn * LEG, a), c, s(x + sgn * LEG, x, b)], length=2 * LEG + length * f, x=x, pitch=pitch, rmin=rmin * f, apex=x + sgn * (LEG + h * f))


def fixed_length(main_bow_length):
    """F 管のうち、f_slide_inner・f_route・f_route_r で作らない管の長さ(主管頭は組立の芯線の長さ)。"""
    with open(ROOT / "cad/model202611/bb_length/f_lengths.csv", encoding="utf-8") as f:
        return sum(float(r["length_mm"]) for r in csv.DictReader(f) if r["id"] not in MEASURED) + main_bow_length


def route(head, a2, x_end, rest):
    """第 4 の出口から中管 2 の手前までの芯線の辺と寸法。
    head: 初めの 3 区間の辺(枝管の直線・つなぎ A・ベルに沿う曲線)。a2: 中管 2 の軸の (y, z)。x_end: 終わりの x(中管 2 の端面から隙間を引いた所)。
    rest: この経路のほかの F 管の長さの和。経路の長さが F_TARGET − rest になるように U1 の x を決める。"""
    from build123d import Edge, Vector

    line = lambda x0, x1, q: Edge.make_line(Vector(x0, *q), Vector(x1, *q))  # noqa: E731
    bottom = Edge.make_bezier(head[-1] @ 1, *[Vector(*q) for q in BOTTOM_CP[1:]])  # 始点は丸めた値でなく、前の曲線の端そのもの
    xl, r0 = BOTTOM_CP[-1][0], np.array(BOTTOM_CP[-1][1:])
    r1, r2 = np.array([Y_TOP, bell_plane_z(Y_TOP)]), np.array([Y_BACK, bell_plane_z(Y_BACK)])
    u2, u3 = u_tube(r1, r2, U2_APEX, 1.0), u_tube(r2, a2, U3_APEX, -1.0)
    known = (rest + sum(e.length for e in head) + bottom.length + u_tube(r0, r1, leg_x=0.0, sgn=-1.0)["length"] + u2["length"] + u3["length"]
             + (u2["x"] - u3["x"]) + (x_end - u3["x"]))
    x1 = (known + xl + u2["x"] - F_TARGET) / 2  # 残りの直線 (xl - x1) + (u2.x - x1) で全長を合わせる
    assert x1 < min(xl, u2["x"]) and x_end > u3["x"], f"直線の長さが足りない: U1 の x {x1:.3f}"
    u1 = u_tube(r0, r1, leg_x=x1, sgn=-1.0)
    edges = [*head, bottom, line(xl, x1, r0), *u1["edges"], line(x1, u2["x"], r1), *u2["edges"], line(u2["x"], u3["x"], r2), *u3["edges"], line(u3["x"], x_end, a2)]
    return dict(edges=edges, u=(u1, u2, u3), total=rest + sum(e.length for e in edges), straights=(xl - x1, u2["x"] - x1, u2["x"] - u3["x"], x_end - u3["x"]))


def report(g):
    print(f"F side total {g['total']:.3f} (target {F_TARGET:g}), route {sum(e.length for e in g['edges']):.3f}")
    for n, u in zip(("U1", "U2", "U3"), g["u"]):
        print(f"  {n}: pitch {u['pitch']:.2f}, min bend R {u['rmin']:.2f}, apex x {u['apex']:.2f}, legs start x {u['x']:.2f}, length {u['length']:.2f}")
    es = g["edges"]
    vec = lambda p: np.array([p.X, p.Y, p.Z])  # noqa: E731
    gaps = [float(np.linalg.norm(vec(a @ 1) - vec(b @ 0))) for a, b in zip(es, es[1:])]
    kinks = [float(np.degrees(np.arccos(min(1.0, float(vec(a % 1) @ vec(b % 0)))))) for a, b in zip(es, es[1:])]
    print("  straights (bottom, U1-U2, U2-U3, before inner tube 2): " + ", ".join(f"{v:.2f}" for v in g["straights"])
          + f"; joints: gap max {max(gaps):.1e}, kink max {max(kinks):.1e} deg")
