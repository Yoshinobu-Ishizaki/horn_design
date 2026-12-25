"""F管の右側の経路(F 管 1・2): 第 4 植込の 2 階右上の枝管(valve4_knuckle_F2_45_twisted)から F管抜差の中管 2 まで。座標は管体組立のワールド。

- 枝管側: 枝管の出口の端面の中心 E から、出口の軸の延長に BR_ST まっすぐ。
- つなぎ A: 枝管側の直線の端 → ベルに沿う曲線の y = Y_HIGH の端(G2 の 5 次ベジェ)。
- ベルに沿う曲線(2026-11-27): 左側と同じ、ベルの曲げ内側の外面をベル平面の中で内側へ BELL_OFF(f_route と同じ 7.8)ずらした曲線の、
  x > 0 の部分、y = Y_LOW .. Y_HIGH。
- その先(2026-12-25): 底へ入る曲線と U 字管 3 つのループ(f_loop.route)で、中管 2 の -X の端面から GAP2 離した点まで。
  F 管の全長が f_loop.F_TARGET になるように U1 の x が決まる。それまでのベル平面の直線・つなぎ B・U(ピッチ 50)は git の履歴(5f85d68 まで)。
- 管: 外径 12.8・内径 12.0 を、全部で 1 本の芯線に沿って掃引。

    uv run python cad/model202611/body_assy/f_slide/ocp/f_route_r.py [--br-st 6] [--bell-off 7.8] [--y-low -50] [--y-high -10] [--w-xy 5] [--gap2 1]
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "model202611")))
import model_paths  # noqa: E402

ROOT = model_paths.add()

BRANCH = "valve4_knuckle_F2_45_twisted"  # 第 4 の 2 階・右上(孔 45°)のねじった枝管
BR_ST = 6.0  # 枝管の出口から軸の延長にまっすぐ出す長さ
GAP2 = 1.0  # 中管 2 の -X の端面から経路の終わりまで
Y_LOW, Y_HIGH = -50.0, -10.0  # 中間部の作図の曲線の y の範囲(ワールド)。[-40, 0](左と同じ)→ [-40, -10] → [-50, -10](2026-11-27)


def arg(k, d):
    return float(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d


def vec(v):
    return np.array([v.X, v.Y, v.Z])


def branch_exit(shape):
    """枝管の出口の端面の中心と外向きの軸。端面 = 平面の面のうち、第 4 の中心から最も遠いもの。
    軸は valve4_knuckle の式(twisted_knuckle_2f_upper_right と同じ θ・ψ)で、端面の法線と向きを確かめる。"""
    import valve4_knuckle as VK

    c0 = np.array([VK.X_VALVE4, 0.0, VK.Z_F2])
    faces = [f for f in shape.faces() if f.geom_type.name == "PLANE"]
    f = max(faces, key=lambda f: np.linalg.norm(vec(f.center()) - c0))
    # 面の重心(数値積分)は、作った直後の形とキャッシュから読んだ形とで最後の桁(1e-14 mm)が違い、下流の管のキャッシュの
    # キー(形の指紋)が実行ごとに変わっていた。1e-9 mm に丸めて決める(2026-12-08)
    E = np.round(vec(f.center()), 9) + 0.0
    th = math.radians(VK.THETA)
    ps = math.degrees(math.acos(-1.0 / math.tan(th)))
    u = np.array(VK.exit_axis_world(VK.THETA, ps, 45.0))
    nf = vec(f.normal_at())
    return E, u, float(abs(nf @ u))


def hook(M, branch, others):
    import branch2_l as B2
    import branch2_u as U
    import f_loop as FL
    import f_route as FR
    import f_slide_inner as FS
    from build123d import Edge, Vector, Wire
    from shape_cache import cached

    branch, p0, n0, c0 = FR.hook(M, branch, others)
    d = dict(list(others) + list(zip(n0, p0)))
    br_st, gap2 = arg("--br-st", BR_ST), arg("--gap2", GAP2)

    # 枝管側の直線
    E, u, par = branch_exit(d[BRANCH])
    E1 = E + br_st * u
    print(f"F route (right): branch {BRANCH} exit E {E.round(3).tolist()}, axis {u.round(4).tolist()} (|face normal . axis| {par:.6f}) -> {E1.round(3).tolist()}")
    # ベルに沿う曲線(y = Y_LOW .. Y_HIGH、x > 0)
    off, y_lo, y_hi = arg("--bell-off", FR.BELL_OFF), arg("--y-low", Y_LOW), arg("--y-high", Y_HIGH)
    e_mid, info = offset_edge(M, off, y_lo, y_hi)
    print(f"bell inner offset {off:g} (bell plane): world y {y_lo:g} .. {y_hi:g}, x > 0: {info['runs']} run(s), from {info['p0'].round(3).tolist()} "
          f"to {info['p1'].round(3).tolist()} ({e_mid.length:.3f}), x {info['xmin']:.3f}..{info['xmax']:.3f}")
    # つなぎ A: E1(向き u、曲率 0)→ 曲線の y = Y_HIGH の端(向き・曲率ベクトル)。XY へ投影した曲率も小さく(W_XY)
    w_xy = arg("--w-xy", FR.W_XY)
    A, ta, Ka = FR.frame(e_mid, 0.0)
    cpa, ia = FR.memo_join("f_route_r_joinA", (E1, u, A, ta, Ka, w_xy), lambda: FR.g2_join(E1, u, np.zeros(3), A, ta, Ka, w_xy=w_xy))
    e_a = Edge.make_bezier(*[Vector(*q) for q in cpa])
    print(f"join A (branch straight -> offset curve y = {y_hi:g}): quintic Bezier {e_a.length:.3f}, min R {ia['rmin']:.2f}")

    # ループ: 中管 2 の -X の端面から gap2 離した所まで
    b2 = d["f_slide_inner_tube2"].bounding_box(optimal=False)
    a2, x_end = np.array([(b2.min.Y + b2.max.Y) / 2, (b2.min.Z + b2.max.Z) / 2]), b2.min.X - gap2
    rest = (FL.fixed_length(d["main_bow_centerline"].length) + d["f_route_centerline"].length + d["f_slide_bow_centerline"].length
            + arg("--len1", FS.LEN1) + arg("--len2", FS.LEN2) + arg("--gap", FR.GAP) + gap2)
    g = FL.route([Edge.make_line(Vector(*E), Vector(*E1)), e_a, e_mid], a2, x_end, rest)
    FL.report(g)

    # 管(2026-11-27): 外径 12.8・内径 12.0(f_route と同じ)を、第 4 の出口から中管 2 の手前まで 1 本の芯線に沿って掃引(辺ごと、キャッシュ)
    wt = Wire(g["edges"])
    key = [np.round(np.array([[v.X, v.Y, v.Z] for v in wt.vertices()]), 9).tolist(), round(wt.length, 9), FR.TUBE_OD, FR.TUBE_ID]
    tube = cached("f_route_r_tube", key, __file__, lambda: U.const_d_tube(wt, FR.TUBE_ID, (FR.TUBE_OD - FR.TUBE_ID) / 2))
    vol = sum(x.volume for x in tube.solids())
    vexp = np.pi / 4 * (FR.TUBE_OD**2 - FR.TUBE_ID**2) * wt.length
    print(f"F route (right) tube D {FR.TUBE_ID:g}/{FR.TUBE_OD:g}: valid {tube.is_valid}, {len(tube.solids())} solids, volume {vol:.2f} "
          f"(expected {vexp:.2f}, {100 * (vol / vexp - 1):+.3f}%), centerline {wt.length:.3f}")
    B2.report_clearance(tube, others + list(zip(n0, p0)) + [("bell03_branch1_wall", branch)])
    return (branch, p0 + [tube, wt, e_mid], n0 + ["f_route_r_wall", "f_route_r_centerline", "f_route_r_bell_offset"],
            c0 + ["#40c040", "#ff2020", "#ff80ff"])


def offset_edge(M, off, y_lo, y_hi):
    """f_route.bell_inner_offset の曲線(ワールド)のうち、y_lo ≤ y ≤ y_hi・x > 0 の部分のスプライン(左側と同じ作り方: 範囲の外へ延ばして作り、端で切る)。"""
    import f_route as FR
    from build123d import Edge, Vector

    Mw = np.asarray(M, float)
    qw = FR.bell_inner_offset(off) @ Mw[:3, :2].T + Mw[:3, 3]
    idx = np.flatnonzero((qw[:, 1] <= y_hi) & (qw[:, 1] >= y_lo) & (qw[:, 0] > 0.0))
    runs = np.split(idx, np.flatnonzero(np.diff(idx) > 1) + 1)
    run = max(runs, key=len)
    i0, i1 = max(0, run[0] - FR.EXT), min(len(qw) - 1, run[-1] + FR.EXT)
    step = max(1, (run[-1] - run[0]) // 200)
    nodes = sorted(set(range(i0, i1 + 1, step)) | {run[0], run[-1], i1})
    e = Edge.make_spline([Vector(*qw[i]) for i in nodes]).trim(Vector(*qw[run[0]]), Vector(*qw[run[-1]]))
    pts = qw[run]
    return e, dict(runs=len(runs), p0=pts[0], p1=pts[-1], xmin=pts[:, 0].min(), xmax=pts[:, 0].max())


def main() -> None:
    import assy_with_valves as AW

    AW.main(hook=hook)
    __import__("shape_cache").phase("show done")


if __name__ == "__main__":
    main()
