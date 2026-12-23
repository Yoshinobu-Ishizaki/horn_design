"""model_horner のマウスピース(2026-12-23 ユーザー指示「全体組立と図にマウスピースを含めよう」)。

形は cad/mouthpiece の D176L28T45。置き方は model_a103 の _b_mouthpiece・model202611 の mouthpiece_place と同じ: 軸(リム → 出口、ローカル +Z)は
吹込管の入口の芯線の向きの逆、差込 INSERT_L 18 で、ローカルの z = MP_LEN − INSERT_L が入口の面に来る。
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for _p in (HERE, ROOT / "cad/mouthpiece/ocp"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
from shape_cache import part  # noqa: E402


@part("horner_mouthpiece")
def mouthpiece():
    """{名前: 形}。名前は mp_ で始める(銀色の部品として扱われる。model202611 の top_spin_gif.material)。"""
    import D176L28T45 as MPC
    import horner_mouthpipe as HMP
    import m202611
    from build123d import Location, Plane, Vector

    m202611.install()
    import mouthpipe_try as MT

    if abs(MPC.INSERT_L - MT.SHANK_LEN) > 1e-9 or abs(MPC.RECEIVER_D - MT.SHANK_IN) > 1e-9 or abs(MPC.SHANK_TAPER - MT.SHANK_TAPER) > 1e-9:
        raise ValueError("mouthpiece shank and mouthpipe receiver disagree (INSERT_L / RECEIVER_D / SHANK_TAPER)")
    w = HMP.centerline()
    q, t = w.position_at(1.0), w.tangent_at(1.0)
    t = Vector(t.X, t.Y, t.Z).normalized()
    z_in = MPC.C.MP_LEN - MPC.INSERT_L
    origin = Vector(q) + t * z_in  # リムの端面の中心
    solid, *_ = MPC.build()
    mp = Location(Plane(origin=origin, z_dir=-t)) * solid
    print(f"mouthpiece {MPC.NAME}: entry {[round(v, 3) for v in q]}, rim centre {[round(v, 3) for v in origin]}, insert {MPC.INSERT_L:g}, "
          f"protrudes {z_in:g}; valid {mp.is_valid}, volume {mp.volume:.1f}")
    return {MPC.NAME: mp}
