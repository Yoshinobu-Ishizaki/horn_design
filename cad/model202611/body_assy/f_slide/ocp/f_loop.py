"""F 管のループ(2026-12-25): F 管の全長を、実際に通る流路で 3695.1 にするため、F 管 1・2 を U 字管 3 つのループにする。
座標は管体組立のワールド。ユーザーのスケッチ(2026-12-25)と指示「黄から桃への折り返しはベル平面に置く」「ベル内円からはみ出さない」。

流路(第 4 の 2 階右上から):
  今の F 管 1 の初めの 3 区間(枝管の直線・つなぎ A・ベルの内側に沿う曲線、f_route_r) → 底へ入る曲線 BOTTOM_CP(ベル平面、G2 の 5 次ベジェ)
  → U1(-X 側、底 y Y_BOTTOM → Y_TOP、両方の脚がベル平面) → U2(+X 側、→ y Y_BACK・z Z_BACK) → U3(-X 側、→ F 管抜差の中管 2 の軸)
  → 中管 2 → 抜差の頭(+X 側、ピッチ SLIDE_PITCH) → 中管 1(軸は今と同じ) → F 管 3(今の f_route の、中管側の直線だけ長さを変える)。
U 字管は基本形(ubows のピッチ 50)の相似形で、両端に直線 LEG = 5。U1 の x は、F 管の全長が F_TARGET になるように決まる。

F 管抜差の位置とピッチが変わるので、f_slide_inner・f_route・f_route_r の表示とは一緒に使わない。組立の連鎖(main_slide_fit など)にはまだつないでいない
(支柱 f_brace_branch1・f_brace_mouthpipe・f_brace_routes・brace_ms2_f1 と桂 ferrule_fr_r_* の付け直しが要る)。
周りの部品は、保存した全体の形 output/model202611/f_loop/base(finger_hook_on_assy.py --whole を表示したあとの viewer_registry の写し)から読む。

    uv run python cad/model202611/body_assy/f_slide/ocp/f_loop.py            # 全体に重ねて表示
    uv run python cad/model202611/body_assy/f_slide/ocp/f_loop.py --lengths  # 表示せず、寸法と全長だけ
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "model202611")))
import model_paths  # noqa: E402

ROOT = model_paths.add()
from shape_cache import part  # noqa: E402

BASE = ROOT / "output/model202611/f_loop/base"
F_TARGET = 3695.1  # F 管の全長(実際に通る管だけ)。f′ +20.1 セント(impedance/model202611)
# 迂回路・抜差・主管頭のほかの、F のとき通る管: f_lengths.csv(2026-12-12 の値)から取る行
NOT_FIXED = ("f_tube_12", "f_slide_gap2", "f_slide_inner2", "f_slide_bow", "f_slide_inner", "f_slide_gap", "f_tube_3", "main_bow")

# 底へ入る曲線の制御点(ベル平面の中)。始まりは f_route_r の曲線の終わり(向き・曲率をそろえる)、終わりは底の直線(-X 向き、曲率 0)。
# 1番管・ベルの内側から管の外面で 1.4 離し、曲率の最大が小さくなるように解いた(最小半径 91.4)
BOTTOM_CP = ((133.942244, -49.945414, 58.980102), (137.651086, -99.491458, 62.87946), (117.421789, -150.816139, 66.9188),
             (65.610396, -182.0, 69.37327), (40.303511, -182.0, 69.37327), (15.0, -182.0, 69.37327))
Y_TOP = -128.0  # U1 → U2 の直線の y(ベル平面の上)
Y_BACK, Z_BACK = -72.5, 51.5  # U2 → U3 の直線。下は B♭ の抜差(外管の上端 z 42)、上は吹込管(下端 z 74)、横は 1番管
U2_APEX, U3_APEX, SLIDE_APEX = 60.0, -72.0, 95.0  # 芯線の頂点の x(U2 は +X 側、U3 は -X 側、抜差の頭は +X 側)
SLIDE_PITCH = 65.0  # F 管抜差の中管の軸間(50 → 65、-Y 側へ)
LEN1, LEN2, GAP = 50.0, 65.0, 1.0  # 中管 1・2 の長さと、次の管との隙間(f_slide_inner と同じ)
OD, ID, LEG = 12.8, 12.0, 5.0
FERRULE_L, BOW_L, BOW_INSERT, OVERLAP = 8.0, 10.0, 4.0, 4.0  # 桂・外管(valve12_ferrules・f_slide_fit と同じ)

GREEN, FERRULE_COLOR, OUTER_COLOR = "#40c040", "#e0b050", "#c8c8c8"
# 新しい形に置き換えるので出さない部品と、位置が合わなくなるので外した支柱
REPLACED = ("f_route_", "f_slide_", "ferrule_fbow_", "ferrule_fr_r_")
REMOVED_BRACES = ("f_brace_branch1", "f_brace_mouthpipe", "f_brace_routes", "brace_ms2_f1")


def load(name):
    from build123d import import_brep

    return import_brep(str(BASE / f"{name}.brep"))


def vec(p):
    return np.array([p.X, p.Y, p.Z])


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


def fixed_length():
    """F 管のうち、このファイルで作らない管の長さ(主管頭は今の CAD の芯線)。"""
    import csv

    with open(ROOT / "cad/model202611/bb_length/f_lengths.csv", encoding="utf-8") as f:
        t = sum(float(r["length_mm"]) for r in csv.DictReader(f) if r["id"] not in NOT_FIXED)
    return t + load("main_bow_centerline").length


def layout():
    """芯線の辺と寸法。"""
    from build123d import Edge, Vector

    e3, er = load("f_route_centerline").edges(), load("f_route_r_centerline").edges()
    s1, s2 = vec(e3[0] @ 0), vec(er[8] @ 1)  # 今の中管 1・2 の軸の点
    n = s2 - s1
    n[0] = 0.0
    a1 = s1[1:]
    a2 = a1 + SLIDE_PITCH * (n / np.linalg.norm(n))[1:]
    line = lambda x0, x1, q: Edge.make_line(Vector(x0, *q), Vector(x1, *q))  # noqa: E731
    bottom = Edge.make_bezier(er[2] @ 1, *[Vector(*q) for q in BOTTOM_CP[1:]])  # 始点は丸めた値でなく、前の曲線の端そのもの
    r0, r1, r2 = np.array(BOTTOM_CP[-1][1:]), np.array([Y_TOP, bell_plane_z(Y_TOP)]), np.array([Y_BACK, Z_BACK])
    u2, u3 = u_tube(r1, r2, U2_APEX, 1.0), u_tube(r2, a2, U3_APEX, -1.0)
    bow = u_tube(a1, a2, SLIDE_APEX, 1.0)
    xs, xl = bow["x"], BOTTOM_CP[-1][0]
    x_t2 = xs - LEN2 - GAP  # U3 の先の直線の終わり(中管 2 の手前)
    head, tail3 = list(er[:3]) + [bottom], list(e3[1:])
    x3_end = (e3[0] @ 1).X
    u1_len = u_tube(r0, r1, leg_x=0.0, sgn=-1.0)["length"]
    known = (fixed_length() + sum(e.length for e in head) + u1_len + u2["length"] + u3["length"] + bow["length"] + sum(e.length for e in tail3)
             + LEN1 + LEN2 + 2 * GAP + (u2["x"] - u3["x"]) + (x_t2 - u3["x"]) + (xs - LEN1 - GAP - x3_end))
    x1 = (known + xl + u2["x"] - F_TARGET) / 2  # 残り (xl - x1) + (u2.x - x1) で全長を合わせる
    u1 = u_tube(r0, r1, leg_x=x1, sgn=-1.0)
    m1, m2 = (x1 + u2["x"]) / 2, (u2["x"] + u3["x"]) / 2  # U1-U2・U2-U3 の継ぎ目(直線の中央)
    tubes = {
        "f_loop_tube1": head + [line(xl, x1, r0)],
        "f_loop_u1": u1["edges"] + [line(x1, m1, r1)],
        "f_loop_u2": [line(m1, u2["x"], r1)] + u2["edges"] + [line(u2["x"], m2, r2)],
        "f_loop_u3": [line(m2, u3["x"], r2)] + u3["edges"] + [line(u3["x"], x_t2, a2)],
        "f_loop_bow": bow["edges"],
        "f_loop_tube3": [line(xs - LEN1 - GAP, x3_end, a1)] + tail3,
    }
    total = known + (xl - x1) + (u2["x"] - x1)
    joints = {"ferrule_f_loop_1": (x1, r0), "ferrule_f_loop_2": (m1, r1), "ferrule_f_loop_3": (m2, r2)}
    return dict(tubes=tubes, joints=joints, a1=a1, a2=a2, xs=xs, u=(u1, u2, u3, bow), total=total,
                straights=dict(底=xl - x1, U1_U2=u2["x"] - x1, U2_U3=u2["x"] - u3["x"], 中管2の手前=x_t2 - u3["x"]))


@part("f_loop_tube_v1")
def tube(name):
    """管 1 本(芯線に沿って、内径 12・外径 12.8 を辺ごとに掃引)。"""
    import branch2_u as U
    from build123d import Wire

    return U.const_d_tube(Wire(layout()["tubes"][name]), ID, (OD - ID) / 2)


@part("f_loop_fittings_v1")
def fittings():
    """[(名前, 形)]: 中管・継ぎ目の桂・抜差の頭の桂・外管。"""
    import slide_u as SU
    from build123d import Location, Plane, Pos, Rot
    from ferrule import ferrule
    from outer_tube import outer_tube

    g = layout()
    xs, a1, a2 = g["xs"], g["a1"], g["a2"]
    at = lambda x, q, sx: Location(Plane(origin=(x, *q), z_dir=(sx, 0, 0)))  # noqa: E731
    out = [(f"f_loop_inner_tube{i}", Pos(xs - ln, *q) * (Rot(0, 0, 90) * SU.inner_tube_part(ln))) for i, ln, q in ((1, LEN1, a1), (2, LEN2, a2))]
    out += [(k, at(x - FERRULE_L / 2, q, 1.0) * ferrule(FERRULE_L)) for k, (x, q) in g["joints"].items()]
    for i, ln, q in ((1, LEN1, a1), (2, LEN2, a2)):  # 桂は頭へ BOW_INSERT かかり、外管のつばは桂の中管側の端面。次の管に OVERLAP かぶる
        out.append((f"ferrule_f_loop_bow{i}", at(xs + BOW_INSERT, q, -1.0) * ferrule(BOW_L)))
        out.append((f"f_loop_outer_tube{i}", at(xs + BOW_INSERT - BOW_L, q, -1.0) * outer_tube(ln + GAP + OVERLAP - (BOW_L - BOW_INSERT))))
    return out


def parts():
    """[(名前, 形, 色)]"""
    from build123d import Wire

    g = layout()
    out = [(n, tube(n), GREEN) for n in g["tubes"]]
    out += [(n, s, GREEN if "inner" in n else OUTER_COLOR if "outer" in n else FERRULE_COLOR) for n, s in fittings()]
    return out + [(f"{n}_centerline", Wire(e), "#ff2020") for n, e in g["tubes"].items()]


def report():
    g = layout()
    print(f"F 管の全長 {g['total']:.3f}(目標 {F_TARGET:g})")
    for n, u in zip(("U1", "U2", "U3", "抜差の頭"), g["u"]):
        print(f"  {n}: ピッチ {u['pitch']:.2f}、最小半径 {u['rmin']:.2f}、頂点 x {u['apex']:.2f}、直線の始まり x {u['x']:.2f}、長さ {u['length']:.2f}")
    print("  直線:", "、".join(f"{k} {v:.2f}" for k, v in g["straights"].items()), f"; 抜差の端 X {g['xs']:.3f}、中管 2 の軸 y {g['a2'][0]:.3f} z {g['a2'][1]:.3f}")
    for n, es in g["tubes"].items():
        jumps = [np.degrees(np.arccos(min(1.0, float(vec(a % 1) @ vec(b % 0))))) for a, b in zip(es, es[1:])]
        gaps = [float(np.linalg.norm(vec(a @ 1) - vec(b @ 0))) for a, b in zip(es, es[1:])]
        print(f"  {n}: {sum(e.length for e in es):.3f}、つなぎ目のずれ {max(gaps):.1e}、折れ {max(jumps):.1e} 度")


def surroundings():
    """保存した全体から、置き換える管と外した支柱を除いた (名前, 形)。"""
    names = json.loads((BASE / "index.json").read_text(encoding="utf-8"))["parts"]
    return [(n, load(n)) for n in names if not n.startswith(REPLACED + REMOVED_BRACES)]


def base_color(n):
    if n.endswith("centerline"):
        return "#ff2020"
    return "#c8c8c8" if any(k in n for k in ("outer", "ferrule", "brace", "case", "lever", "stopper", "screw", "seat")) else "#d4b060"


def main():
    report()
    if "--lengths" in sys.argv:
        return
    from ocp_vscode import Camera

    from claude_cad.viewer import show

    ps = parts()
    print("valid", all(s.is_valid for _, s, _ in ps), len(ps), "部品", flush=True)
    b = surroundings()
    show(*[s for _, s in b], *[s for _, s, _ in ps], names=[n for n, _ in b] + [n for n, _, _ in ps], colors=[base_color(n) for n, _ in b] + [c for _, _, c in ps],
         reset_camera=Camera.KEEP)


if __name__ == "__main__":
    import f_loop

    f_loop.main()
