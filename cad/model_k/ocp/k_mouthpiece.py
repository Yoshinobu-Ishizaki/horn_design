"""model_k のマウスピース(2026-12-27 ユーザー指示「マウスピース付けたいです」)。

形は cad/mouthpiece の D176L28T45。置き方は model202611・a103・horner と同じ: 軸(リム → 出口、ローカル +Z)は吹込管の入口の芯線の向きの逆、
差込 INSERT_L 18 で、ローカルの z = MP_LEN − INSERT_L が入口の面に来る。飛び出しは全長の集計(tools/bb_length.py)の 46 と同じ。
"""

from __future__ import annotations

import k_mouthpipe  # import のパスも足す
from shape_cache import part


@part("k_mouthpiece")
def mouthpiece():
    """[(名前, 形)]。名前は mp_ で始める(画像で銀色の部品として扱われる)。"""
    import D176L28T45 as MPC
    import mouthpipe_try as MT
    from build123d import Location, Plane, Vector

    if abs(MPC.INSERT_L - MT.SHANK_LEN) > 1e-9 or abs(MPC.RECEIVER_D - MT.SHANK_IN) > 1e-9 or abs(MPC.SHANK_TAPER - MT.SHANK_TAPER) > 1e-9:
        raise ValueError("マウスピースのシャンクと吹込管の受けの寸法が合わない (INSERT_L / RECEIVER_D / SHANK_TAPER)")
    w = k_mouthpipe.wire()
    q, t = Vector(w.position_at(1.0)), Vector(w.tangent_at(1.0)).normalized()
    z_in = MPC.C.MP_LEN - MPC.INSERT_L
    solid, *_ = MPC.build()
    mp = Location(Plane(origin=q + t * z_in, z_dir=-t)) * solid
    print(f"mouthpiece {MPC.NAME}: entry {[round(v, 3) for v in q]}, protrudes {z_in:g}; valid {mp.is_valid}, volume {mp.volume:.1f}")
    return [(MPC.NAME, mp)]
