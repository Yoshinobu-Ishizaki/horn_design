"""植込組立の桂: 植込みどうし・植込みと管の継ぎ目に、L8 の桂(cad/tubes/ocp/ferrule.py)をはめる。

決まった位置の継ぎ目(植込みの枝管どうし。管軸 X、y = 10):
  第 1・第 2: 第 2 の 135° 枝管(+X)と第 1 の 45° 枝管(-X)の端面(x = 17.5)。F 階 z = 17・B 階 z = 34。
  第 2・第 3: 第 2 の 45° 枝管(-X)と第 3 の 135° 枝管(+X)の端面(x = -17.5)。F 階・B 階。
  第 4・第 1: 第 4 の F1_135_45deg と第 1 の 135° 枝管(L2_135)の端面(x = 52.5)。F 階だけ(2026-12-02)。
上流の管の芯線の端から取る継ぎ目(2026-12-02):
  bb_return と第 1 の tube_F2_45: bb_return_centerline の終点。
  bb_return と U(v4_f1_315_U): bb_return_centerline の始点。
  U と第 4 の F1_315_45deg_plusx: v4_f1_315_U_centerline の始点。
  第 3 の L1_45 と bb34 の U: bb34_U_centerline の始点。U と直管: その終点。直管と L 字管: bb34_L_centerline の始点。
第 4 の枝管の外側の端面から取る継ぎ目(2026-12-02。端面は第 4 の中心 (70, 0) から遠い方):
  F1_225 と主管補助管 1、F2_225 と bb34 の L 字管、F2_45 と F ループの管(f_route_r)、F2_315 と 1番管の L 字管。
  1番管の L 字管は 1番管のメンズールで、端の外径(12.979)が桂の内径 12.8 より太い。この桂だけ、内径をその外径に広げる
  (WIDE_BORE。端面の外周の半径を測って使う。枝管側には 0.09 のすき間が残る。2026-12-02 ユーザー指示)。
  第 3 の 1 階の tube_F1_135(まっすぐな管)と f_route の管: 端面は第 3 の中心 (-35, 0) から遠い方(2026-12-02)。
f_route_r の管の中の継ぎ目(2026-12-02。ビューアの f_route_r_wall の edges_36・44・68 = 管の区切りの円):
  edge36 = ベル平面の直線(芯線の 5 本目の辺)の始点、edge44 = その終点(U の始まり)、edge68 = 最後の直線(内管 2 側)の始点。
桂(外径 13.6 / 内径 12.8 = 管の外径、飾り線は両側)の幅の中央を継ぎ目に合わせ、管軸を芯線の向きにそろえる。
抜差頭(U 字管)と中管の継ぎ目(2026-12-02): 主管頭(main_bow)・F管抜差頭(f_slide_bow)の芯線の両端。L10 の片側飾りの桂
(飾り線は端から 3)を、飾りの側を U 字管へ向け、U 字管に BOW_INSERT = 4 はめる(中管の側に 6)。

    uv run python cad/model202611/valve_assy/ferrules/ocp/valve12_ferrules.py [--check]
表示は管体組立(bell_body_plate の hook までの部品)に足す。--check は表示せず、はまる 2 本の管・近くの部品との距離と重なりを出す。
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "model202611")))
import model_paths  # noqa: E402

ROOT = model_paths.add()
sys.path.insert(0, str(ROOT / "cad/bellscrew/ocp"))

FERRULE_L = 8
X = (1.0, 0.0, 0.0)
# 決まった位置の継ぎ目: 名前 → (点, 管軸, 突き合う 2 本の管)
FIXED = {
    "ferrule_v12_F": ((17.5, 10.0, 17.0), X, ("valve2_knuckle_L2_135", "valve1_knuckle_L2_45")),
    "ferrule_v12_B": ((17.5, 10.0, 34.0), X, ("valve2_knuckle_L1_135", "valve1_knuckle_L1_45")),
    "ferrule_v23_F": ((-17.5, 10.0, 17.0), X, ("valve2_knuckle_L2_45", "valve3_knuckle_L2_135")),
    "ferrule_v23_B": ((-17.5, 10.0, 34.0), X, ("valve2_knuckle_L1_45", "valve3_knuckle_L1_135")),
    "ferrule_v14_F": ((52.5, 10.0, 17.0), X, ("valve4_knuckle_F1_135_45deg", "valve1_knuckle_L2_135")),
}
# 芯線の端から取る継ぎ目: 名前 → (芯線, 端 0/1, 突き合う 2 本の管)
ON_LINES = {
    "ferrule_bbr_v1": ("bb_return_centerline", 1.0, ("bb_return_wall", "valve1_tube_F2_45")),
    "ferrule_bbr_u": ("bb_return_centerline", 0.0, ("bb_return_wall", "v4_f1_315_U_wall")),
    "ferrule_u_v4": ("v4_f1_315_U_centerline", 0.0, ("v4_f1_315_U_wall", "valve4_knuckle_F1_315_45deg_plusx")),
    "ferrule_v3_u34": ("bb34_U_centerline", 0.0, ("valve3_knuckle_L1_45", "bb34_U_wall")),
    "ferrule_u34_st": ("bb34_U_centerline", 1.0, ("bb34_U_wall", "bb34_straight_wall")),
    "ferrule_st_l34": ("bb34_L_centerline", 0.0, ("bb34_straight_wall", "bb34_L_wall")),
}
# 芯線の辺の端から取る継ぎ目: 名前 → (芯線, 辺の番号, 端 0/1, はまる管)
ON_EDGES = {
    "ferrule_fr_r_36": ("f_route_r_centerline", 4, 0.0, ("f_route_r_wall",)),
    "ferrule_fr_r_44": ("f_route_r_centerline", 4, 1.0, ("f_route_r_wall",)),
    "ferrule_fr_r_68": ("f_route_r_centerline", -1, 0.0, ("f_route_r_wall",)),
}
# 抜差頭(U 字管)の芯線の端: 名前 → (芯線, 端 0/1, (U 字管, 中管))。桂は L10・片側飾りで、飾りの側が U 字管
BOW_L, BOW_INSERT = 10, 4.0
BOW_ENDS = {
    "ferrule_mbow_1": ("main_bow_centerline", 0.0, ("main_bow_wall", "main_slide_inner_tube")),
    "ferrule_mbow_2": ("main_bow_centerline", 1.0, ("main_bow_wall", "main_slide_inner_tube2")),
    "ferrule_fbow_1": ("f_slide_bow_centerline", 0.0, ("f_slide_bow_wall", "f_slide_inner_tube1")),
    "ferrule_fbow_2": ("f_slide_bow_centerline", 1.0, ("f_slide_bow_wall", "f_slide_inner_tube2")),
}
# 植込みの枝管(管)の外側の端面: 名前 → (枝管, つながる管, 植込みの中心 xy。端面はそこから遠い方)
V4_CENTRE, V3_CENTRE = (70.0, 0.0), (-35.0, 0.0)
WIDE_BORE = {"ferrule_v4_f2_315": "branch1_L_wall"}  # 桂 → 内径を合わせる太い方の管
KNUCKLE_ENDS = {
    "ferrule_v4_f1_225": ("valve4_knuckle_F1_225_twisted", "main_aux1_wall", V4_CENTRE),
    "ferrule_v4_f2_225": ("valve4_knuckle_F2_225_twisted", "bb34_L_wall", V4_CENTRE),
    "ferrule_v4_f2_45": ("valve4_knuckle_F2_45_twisted", "f_route_r_wall", V4_CENTRE),
    "ferrule_v4_f2_315": ("valve4_knuckle_F2_315_twisted_mirror", "branch1_L_wall", V4_CENTRE),
    "ferrule_v3_fr": ("valve3_tube_F1_135", "f_route_wall", V3_CENTRE),
}
COLOR = "#d4b060"


def joints(parts):
    """名前 → (点, 単位の管軸, 突き合う 2 本の管)。parts は組立の部品の {名前: 形}(芯線・枝管の端を取る)。"""
    import numpy as np

    out = {k: (np.array(p), np.array(t), pr) for k, (p, t, pr) in FIXED.items()}
    for k, (line, at, pr) in ON_LINES.items():
        w = parts[line]
        q, t = w.position_at(at), w.tangent_at(at)
        out[k] = (np.array([q.X, q.Y, q.Z]), np.array([t.X, t.Y, t.Z]) / t.length, pr)
    for k, (line, i, at, pr) in ON_EDGES.items():
        e = parts[line].edges()[i]
        q, t = e.position_at(at), e.tangent_at(at)
        out[k] = (np.array([q.X, q.Y, q.Z]), np.array([t.X, t.Y, t.Z]) / t.length, pr)
    for k, (line, at, pr) in BOW_ENDS.items():  # 管軸は U 字管の側から中管の側へ(桂の原点 = 飾りの側を U 字管へ)
        w = parts[line]
        q, t = w.position_at(at), w.tangent_at(at)
        t = np.array([t.X, t.Y, t.Z]) / t.length
        out[k] = (np.array([q.X, q.Y, q.Z]), -t if at == 0.0 else t, pr)
    ring = np.pi / 4 * (12.8**2 - 12.0**2)  # 端面(円環)の面積
    for k, (kn, to, ctr) in KNUCKLE_ENDS.items():
        fs = [f for f in parts[kn].faces() if f.geom_type.name == "PLANE" and abs(f.area - ring) < 0.5]
        f = max(fs, key=lambda f: np.hypot(f.center().X - ctr[0], f.center().Y - ctr[1]))
        c, n = f.center(), f.normal_at(f.center())
        out[k] = (np.array([c.X, c.Y, c.Z]), np.array([n.X, n.Y, n.Z]), (kn, to))
    return out


def end_radius(tube, p):
    """管 tube の、点 p にある端面(平面)の外周の半径。"""
    import numpy as np
    from build123d import Vector

    f = min((f for f in tube.faces() if f.geom_type.name == "PLANE"), key=lambda f: f.distance_to(Vector(*p)))
    return max(float(np.linalg.norm(np.array(list(f.outer_wire().position_at(u))) - p)) for u in np.linspace(0, 1, 73))


def ferrules(js, parts=None):
    """(名前, 形) の並び。桂の管軸 Z(片端が原点)を継ぎ目の管軸に向け、幅の中央を継ぎ目に置く。
    WIDE_BORE の桂は、内径を太い方の管の端の外径に広げる(parts から測る)。"""
    from build123d import Align, Cylinder, Location, Plane, Vector

    from ferrule import ID, ferrule

    f = ferrule(FERRULE_L)  # 飾り線は両側(z = 2, 6)で、中央に対して対称
    fb = ferrule(BOW_L)  # 片側飾り(z = 3)。原点側の端を U 字管へ
    out = []
    for k, (p, t, _) in js.items():
        g, s = (fb, BOW_INSERT) if k in BOW_ENDS else (f, FERRULE_L / 2)
        if k in WIDE_BORE and parts is not None:
            r = end_radius(parts[WIDE_BORE[k]], p)
            if r > ID / 2:
                g = f - Cylinder(r, FERRULE_L, align=(Align.CENTER, Align.CENTER, Align.MIN))
                print(f"{k}: bore widened to {2 * r:.3f} (end of {WIDE_BORE[k]}; ferrule ID {ID:g})")
        out.append((k, Location(Plane(origin=Vector(*(p - s * t)), z_dir=Vector(*t))) * g))
    return out


def check(fs, js, others):
    """はまる 2 本の管との距離・重なり(はまっていれば 0)と、ほかの部品との最小距離(外形の箱が 10 mm 以内のものだけ測る)。"""
    named = dict(others)
    for name, f in fs:
        bb = f.bounding_box()
        c = bb.center()
        print(f"{name}: centre ({c.X:.3f}, {c.Y:.3f}, {c.Z:.3f}) axis {[round(float(v), 4) for v in js[name][1]]} "
              f"valid={f.is_valid} volume={f.volume:.4f}")
        pair = js[name][2]
        for k in pair:
            print(f"  {k}: distance {f.distance_to(named[k]):.4f}, overlap {(f & named[k]).volume:.2e}")
        near = []
        for n, s in list(others) + [x for x in fs if x[0] != name]:
            if n in pair or not hasattr(s, "bounding_box") or "centerline" in n:
                continue
            sb = s.bounding_box()
            gap = max(max(sb.min.X - bb.max.X, bb.min.X - sb.max.X), max(sb.min.Y - bb.max.Y, bb.min.Y - sb.max.Y),
                      max(sb.min.Z - bb.max.Z, bb.min.Z - sb.max.Z))
            if gap < 10:
                near.append((f.distance_to(s), n))
        for d, n in sorted(near)[:5]:
            print(f"  {n}: {d:.4f}")


def hook(M, branch, others):
    import bell_body_plate as BBP

    branch, p0, n0, c0 = BBP.hook(M, branch, others)
    parts = dict(list(others) + list(zip(n0, p0)))
    js = joints(parts)
    fs = ferrules(js, parts)
    if "--check" in sys.argv:  # 表示せず、距離だけ
        check(fs, js, list(others) + list(zip(n0, p0)))
        raise SystemExit(0)
    return branch, p0 + [s for _, s in fs], n0 + [n for n, _ in fs], c0 + [COLOR] * len(fs)


def main() -> None:
    import assy_with_valves as AW

    AW.main(hook=hook)


if __name__ == "__main__":
    main()
