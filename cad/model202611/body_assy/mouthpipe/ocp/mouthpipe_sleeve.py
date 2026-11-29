"""吹込管の補強管(2026-11-29): 吹込管の入口側にかぶせる円錐管。

- 細い端は吹込管の入口と同じ位置(入口 M、芯線の長さ 0)。内径 = そこでの吹込管の外径(bore(0) + 2·WALL_MP = 9.2)。
- 長さ SLEEVE_L(100、芯線に沿って)。太い端の内径 = そこでの吹込管の外径(bore(100) + 2·WALL_MP)。
- 両端の間は直線のテーパー(円錐)、厚み SLEEVE_WALL(0.4)。入口側の直線(170.8)の中なので、軸は入口の芯線の向き。
- 吹込管の外面は中で円錐からずれる(シャンクで細くなり log 型で太くなる)ので、両端以外はすき間がある(最大は差込の先 18 で)。
- 全体(マウスピースの差し込み mouthpiece_place まで)を出したうえで足す。

    uv run python cad/model202611/body_assy/mouthpipe/ocp/mouthpipe_sleeve.py [--check]
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "model202611")))
import model_paths  # noqa: E402

ROOT = model_paths.add()

SLEEVE_L = 100.0  # 補強管の長さ(入口から芯線に沿って)。150 → 100(2026-11-29)
SLEEVE_WALL = 0.4  # 補強管の厚み


def sleeve_dims():
    """(細い端の内径, 太い端の内径, 中のすき間(半径)の最大, その位置)。"""
    import mouthpipe_try as MT

    s = np.linspace(0.0, SLEEVE_L, 15001)
    od = MT.bore(s) + 2 * MT.WALL_MP
    d0, d1 = float(od[0]), float(od[-1])
    gap = (d0 + (d1 - d0) * s / SLEEVE_L - od) / 2
    return d0, d1, float(gap.max()), float(s[gap.argmax()])


def hook(M, branch, others):
    import mouthpiece_place as MPP
    from build123d import Axis, Location, Plane, Polyline, Vector, make_face, revolve

    branch, p0, n0, c0 = MPP.hook(M, branch, others)
    d = dict(zip(n0, p0))
    w = d["mouthpipe_centerline"]
    if w.edges()[-1].length < SLEEVE_L:
        raise ValueError(f"entry straight {w.edges()[-1].length:.3f} is shorter than the sleeve {SLEEVE_L}")
    q, t = w.position_at(1.0), w.tangent_at(1.0)
    t = Vector(t.X, t.Y, t.Z).normalized()  # 管の外へ向く
    d0, d1, gmax, sg = sleeve_dims()
    sec = Polyline((d0 / 2, 0, 0), (d1 / 2, 0, SLEEVE_L), (d1 / 2 + SLEEVE_WALL, 0, SLEEVE_L), (d0 / 2 + SLEEVE_WALL, 0, 0), close=True)
    local = revolve(make_face(sec), axis=Axis.Z)  # ローカルの +Z = 入口から管の奥へ
    sleeve = Location(Plane(origin=Vector(q), z_dir=-t)) * local
    vexp = np.pi / 12 * SLEEVE_L * (((d0 + 2 * SLEEVE_WALL) ** 2 + (d0 + 2 * SLEEVE_WALL) * (d1 + 2 * SLEEVE_WALL) + (d1 + 2 * SLEEVE_WALL) ** 2)
                                    - (d0**2 + d0 * d1 + d1**2))
    print(f"mouthpipe sleeve: from the entry M {np.round([q.X, q.Y, q.Z], 3).tolist()} for {SLEEVE_L:g} along the entry straight; "
          f"ID {d0:.3f} -> {d1:.3f} (= mouthpipe OD at both ends), wall {SLEEVE_WALL:g}, OD {d0 + 2 * SLEEVE_WALL:.3f} -> {d1 + 2 * SLEEVE_WALL:.3f}, "
          f"taper {(d1 - d0) / SLEEVE_L:.5f}; gap to the mouthpipe max {gmax:.3f} (radial) at {sg:.2f} from the entry; "
          f"valid {sleeve.is_valid}, volume {sleeve.volume:.2f} (expected {vexp:.2f})")
    import branch2_l as B2

    print("clearance (mouthpipe sleeve; it sits on the mouthpipe wall):")
    B2.report_clearance(sleeve, [(n, s) for n, s in list(others) + list(zip(n0, p0)) if n != "mouthpipe_wall" and not n.endswith("_centerline")])
    return branch, p0 + [sleeve], n0 + ["mouthpipe_sleeve"], c0 + ["#c08020"]


def main() -> None:
    import assy_with_valves as AW

    AW.main(hook=hook)
    __import__("shape_cache").phase("show done")


if __name__ == "__main__":
    main()
