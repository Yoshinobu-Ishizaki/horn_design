"""マウスピース D176L28T45(cad/mouthpiece)を model202611 の吹込管の入口に差し込む(2026-11-29)。

- 吹込管の芯線(mouthpipe_try、太い端 → 入口)の入口 M と、そこでの向き t(管の外へ向く)から置く。
- マウスピースの軸(リム → 出口、ローカルの +Z)は −t。差込長さ INSERT_L(18、メンズールの前提)で、ローカルの z = 64 − 18 = 46 が
  入口の面に来る(リムは入口から 46 外)。シャンクの外径はそこで ⌀8.4 = 吹込管の入口の内径で、テーパは両側とも 0.05 なので
  差込の全長(18)で面どうしが一致する。
- 全体(F 迂回路の右の経路 f_route_r まで)を出したうえで足す。

    uv run python cad/model202611/body_assy/mouthpiece/ocp/mouthpiece_place.py [--check]
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "model202611")))
import model_paths  # noqa: E402

ROOT = model_paths.add()


def hook(M, branch, others):
    import D176L28T45 as MPC
    import f_route_r as FRR
    import mouthpipe_try as MT
    from build123d import Location, Plane, Vector

    branch, p0, n0, c0 = FRR.hook(M, branch, others)
    d = dict(zip(n0, p0))
    w = d["mouthpipe_centerline"]
    q, t = w.position_at(1.0), w.tangent_at(1.0)  # 入口 M と、管の外へ向く芯線の向き
    t = Vector(t.X, t.Y, t.Z).normalized()
    if abs(MPC.INSERT_L - MT.SHANK_LEN) > 1e-9 or abs(MPC.RECEIVER_D - MT.SHANK_IN) > 1e-9 or abs(MPC.SHANK_TAPER - MT.SHANK_TAPER) > 1e-9:
        raise ValueError("mouthpiece shank and mouthpipe receiver disagree (INSERT_L / RECEIVER_D / SHANK_TAPER)")
    z_in = MPC.C.MP_LEN - MPC.INSERT_L  # 入口の面に来るローカルの z
    origin = Vector(q) + t * z_in  # リムの端面の中心
    loc = Location(Plane(origin=origin, z_dir=-t))
    solid, wire, *_ = MPC.build()
    mp, mpw = loc * solid, loc * wire
    od_in = MPC.TIP_D_OUT + MPC.SHANK_TAPER * MPC.INSERT_L
    print(f"mouthpiece {MPC.NAME}: entry M {np.round([q.X, q.Y, q.Z], 3).tolist()}, axis (rim -> exit) "
          f"{np.round([-t.X, -t.Y, -t.Z], 5).tolist()}, rim centre {np.round([origin.X, origin.Y, origin.Z], 3).tolist()}; "
          f"insert {MPC.INSERT_L:g} (shank OD at the entry plane {od_in:.3f} vs mouthpipe entry ID {float(MT.bore(0.0)):.3f}, "
          f"at the tip {MPC.TIP_D_OUT:.3f} vs {float(MT.bore(MT.SHANK_LEN)):.3f}); protrudes {z_in:g}; volume {mp.volume:.1f}")
    import branch2_l as B2

    print("clearance (mouthpiece; the mouthpipe wall touches it along the insert):")
    B2.report_clearance(mp, [(n, s) for n, s in list(others) + list(zip(n0, p0)) if n != "mouthpipe_wall" and not n.endswith("_centerline")])
    return branch, p0 + [mp, mpw], n0 + [f"{MPC.NAME}", f"{MPC.NAME}_profile"], c0 + ["#d4b060", "#e02020"]


def main() -> None:
    import assy_with_valves as AW

    AW.main(hook=hook)
    __import__("shape_cache").phase("show done")


if __name__ == "__main__":
    main()
