"""吹込補強板(2026-11-29): 吹込管の外面(つなぎ 2・オフセット曲線に沿う区間・入口側の直線)に、厚み PLATE_T(0.4)で
かぶせる半割りの板。ビューアの mouthpipe_wall faces_16(つなぎ 2)・faces_20(沿う区間)・faces_24(入口側の直線)を外へ 0.4
オフセットしたもの。

- 範囲(芯線の長さ): edges_25(ガイドの円弧 B とつなぎ 2 の境目)から芯線に沿って入口(細い端)の側へ START_FROM_B(10)、
  edges_32(沿う区間と入口側の直線の境目)から芯線に沿って +X(入口)の側へ END_PAST_FOLLOW(18)まで。
  両端は芯線に垂直な断面で切る(芯線は吹込管平面の中なので、吹込管平面(曲げ平面)にも垂直)。
- 内面 = 吹込管の外面(bore + 2·WALL_MP)、外面 = それ + 2·PLATE_T。吹込管と同じ可変断面の掃引で作る。
- 吹込管平面で半分に切り、+Z の側だけ残す。
- 太い端の斜めカット(2026-11-29): 太い端の端面の軸線を通り吹込管平面に直交する平面を正面から見て、太い端の内径の頂点
  (端面の中心から吹込管平面の法線 +Z の向きへ内半径)へ向かって、軸に対して BEVEL_DEG(20°)で斜めに切る。
  切る平面は、その頂点を通り、見る向き(端の接線 × 法線)を含み、軸から 20° 傾く。端の両脇(吹込管平面の近く)が
  頂点から内半径 / tan 20° ≈ 16 mm の所まで落ちる。
- 全体(補強管・吹込桂の mouthpipe_sleeve まで)を出したうえで足す。

    uv run python cad/model202611/body_assy/mouthpipe/ocp/mouthpipe_plate.py [--check]
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "model202611")))
import model_paths  # noqa: E402

ROOT = model_paths.add()

PLATE_T = 0.4  # 板の厚み
START_FROM_B = 10.0  # edges_25(円弧 B / つなぎ 2)から入口の側へ
END_PAST_FOLLOW = 18.0  # edges_32(沿う区間 / 入口側の直線)から入口の側へ
N_SEC = 21  # 辺ごとの断面の数
BEVEL_DEG = 20.0  # 太い端の斜めカットの角度(軸に対して)


def sub_edges(w, s0, s1):
    """芯線 w(太い端 → 入口)の長さ s0〜s1 の部分を、辺ごとに [(太い端からの始まりの長さ, 辺)]。"""
    import build123d as bd

    out, a = [], 0.0
    for e in w.edges():
        b = a + e.length
        lo, hi = max(a, s0), min(b, s1)
        if hi > lo + 1e-6:
            p = lambda s: bd.Vector(e.position_at(s - a, position_mode=bd.PositionMode.LENGTH))  # noqa: E731
            cur = e
            if lo > a + 1e-6 or hi < b - 1e-6:
                cur = e.trim(p(lo) if lo > a + 1e-6 else e.position_at(0), p(hi) if hi < b - 1e-6 else e.position_at(1))
            out.append((lo, cur))
        a = b
    return out


def hook(M, branch, others):
    import mouthpipe_sleeve as MS
    import mouthpipe_try as MT
    from build123d import Compound, Keep, Plane, Vector, Wire, split
    from shape_cache import cached

    from bope_claude_cad.vss import variable_pipe_law

    branch, p0, n0, c0 = MS.hook(M, branch, others)
    d = dict(zip(n0, p0))
    w = d["mouthpipe_centerline"]
    L = [e.length for e in w.edges()]  # thick, join1, guide, join2, follow, entry
    sB = sum(L[:3])  # 円弧 B(edges_25)
    sF = sum(L[:5])  # 沿う区間の終わり(edges_32)
    s0, s1 = sB + START_FROM_B, sF + END_PAST_FOLLOW
    Ltot = w.length
    P = np.array([[v.X, v.Y, v.Z] for v in w.vertices()])
    nrm = np.linalg.svd(P - P.mean(axis=0))[2][2]
    nrm = nrm if nrm[2] > 0 else -nrm  # 吹込管平面の法線、+Z の側
    org = P.mean(axis=0)
    parts = sub_edges(w, s0, s1)

    def build():
        walls = []
        for sa, e in parts:
            ss = np.linspace(0.0, e.length, N_SEC)
            od = MT.bore(Ltot - (sa + ss)) + 2 * MT.WALL_MP
            kw = {} if e.geom_type.name == "LINE" else {"binormal": tuple(float(x) for x in nrm)}
            inner, _ = variable_pipe_law(Wire([e]), ss, od, solid=True, **kw)
            outer, _ = variable_pipe_law(Wire([e]), ss, od + 2 * PLATE_T, solid=True, **kw)
            half = split(outer - inner, bisect_by=Plane(origin=Vector(*org), z_dir=Vector(*nrm)), keep=Keep.TOP)
            walls += list(half.solids())
        return Compound(walls)

    key = [np.round(P, 9).tolist(), round(Ltot, 9), round(s0, 9), round(s1, 9), PLATE_T, MT.SHANK_IN, MT.SHANK_TAPER, MT.SHANK_LEN,
           MT.BORE_OUT, MT.LOG_L, MT.LOG_S, MT.WALL_MP, N_SEC]
    plate = cached("mouthpipe_plate", key, __file__, build)
    vol = sum(x.volume for x in plate.solids())  # 斜めカットの前
    valid0 = plate.is_valid
    # 太い端の斜めカット: 頂点 A = 端の中心 + 内半径·法線、平面は見る向き e と d = cos·t − sin·n を含む
    q0v, t0v = w.position_at(s0 / Ltot), w.tangent_at(s0 / Ltot)
    t0 = np.array([t0v.X, t0v.Y, t0v.Z]) / t0v.length  # 端から板の中へ(入口の側)
    t0 = t0 - (t0 @ nrm) * nrm
    t0 /= np.linalg.norm(t0)
    ri0 = float(MT.bore(Ltot - s0)) / 2 + MT.WALL_MP
    A = np.array([q0v.X, q0v.Y, q0v.Z]) + ri0 * nrm
    e_side = np.cross(t0, nrm)
    th = np.deg2rad(BEVEL_DEG)
    dvec = np.cos(th) * t0 - np.sin(th) * nrm
    pn = np.cross(e_side, dvec)
    if pn @ (30.0 * t0) < 0:  # 板の奥(A + 30 t)の側を残す
        pn = -pn
    cut_pl = Plane(origin=Vector(*A), z_dir=Vector(*pn))
    plate = Compound([s for x in plate.solids() for s in split(x, bisect_by=cut_pl, keep=Keep.TOP).solids()])
    bev_len = ri0 / np.tan(th)
    ls = np.linspace(s0, s1, 20001)
    od = MT.bore(Ltot - ls) + 2 * MT.WALL_MP
    vexp = float(np.trapezoid(np.pi / 8 * ((od + 2 * PLATE_T) ** 2 - od**2), ls))
    q0, q1 = w.position_at(s0 / Ltot), w.position_at(s1 / Ltot)
    print(f"mouthpipe plate: centerline {s0:.3f} -> {s1:.3f} from the thick end ({s1 - s0:.3f}; arc B {sB:.3f} + {START_FROM_B:g}, "
          f"follow end {sF:.3f} + {END_PAST_FOLLOW:g}), ends {np.round([q0.X, q0.Y, q0.Z], 3).tolist()} -> {np.round([q1.X, q1.Y, q1.Z], 3).tolist()}; "
          f"ID = mouthpipe OD {od.max():.3f}..{od.min():.3f}, thickness {PLATE_T:g}, +Z half of the mouthpipe plane (normal {np.round(nrm, 5).tolist()}); "
          f"{len(parts)} edges, valid {valid0}, volume before the bevel {vol:.2f} (expected {vexp:.2f}, {100 * (vol / vexp - 1):+.3f}%)")
    import branch2_l as B2

    print(f"thick-end bevel: {BEVEL_DEG:g} deg to the axis through the inner apex {np.round(A, 3).tolist()} (inner radius {ri0:.3f}), "
          f"reaches the mouthpipe plane {bev_len:.3f} from the end; valid {plate.is_valid}, {len(plate.solids())} solids, "
          f"volume {sum(x.volume for x in plate.solids()):.2f}")
    print("clearance (mouthpipe plate; it sits on the mouthpipe wall):")
    B2.report_clearance(plate, [(n, s) for n, s in list(others) + list(zip(n0, p0)) if n != "mouthpipe_wall" and not n.endswith("_centerline")])
    return branch, p0 + [plate], n0 + ["mouthpipe_plate"], c0 + ["#c08020"]


def main() -> None:
    import assy_with_valves as AW

    AW.main(hook=hook)
    __import__("shape_cache").phase("show done")


if __name__ == "__main__":
    main()
