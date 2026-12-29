"""Pine のマウスピースと、ベルのフチ巻(2026-12-29 ユーザー指示「画像作る際、マウスピース含めて全ての部品を組み込むように」)。

マウスピースは cad/mouthpiece の D176L28T45。置き方はほかのモデルと同じ: 軸(リム → 出口、ローカル +Z)は吹込管の入口の芯線の向きの逆、
差込 INSERT_L 18 で、ローカルの z = MP_LEN − INSERT_L が入口の面に来る。飛び出しは全長の集計(tools/bb_length.py)の 46 と同じ。
フチ巻は model202611 の bell_rim。ベルはリムを切ったものに差し替える(支柱の座などの計算は元のベルのまま)。
"""

from __future__ import annotations

import sys

import model202701
import p_mouthpipe
from shape_cache import part

for _p in ("cad/mouthpiece/ocp", "cad/model202611/bell_assy/ocp"):
    if str(model202701.ROOT / _p) not in sys.path:
        sys.path.append(str(model202701.ROOT / _p))


@part("pine_mouthpiece")
def mouthpiece():
    """{名前: 形}。名前は mp_ で始める(画像で銀色の部品として扱われる)。"""
    import D176L28T45 as MPC
    import mouthpipe_try as MT
    from build123d import Location, Plane, Vector

    if abs(MPC.INSERT_L - MT.SHANK_LEN) > 1e-9 or abs(MPC.RECEIVER_D - MT.SHANK_IN) > 1e-9 or abs(MPC.SHANK_TAPER - MT.SHANK_TAPER) > 1e-9:
        raise ValueError("マウスピースのシャンクと吹込管の受けの寸法が合わない (INSERT_L / RECEIVER_D / SHANK_TAPER)")
    w = p_mouthpipe.wire()
    q, t = Vector(w.position_at(1.0)), Vector(w.tangent_at(1.0)).normalized()
    out = MPC.C.MP_LEN - MPC.INSERT_L
    mp = Location(Plane(origin=q + t * out, z_dir=-t)) * MPC.build()[0]
    print(f"mouthpiece {MPC.NAME}: 入口 {[round(v, 3) for v in q]}、飛び出し {out:g}、valid {mp.is_valid}")
    return {MPC.NAME: mp}


def bell_rim():
    """{名前: 形}: フチ巻き部・フチ輪と、リムを切ったベル(bell03_bell_wall)。"""
    import bell_rim as BR
    import numpy as np

    return {n: s for n, s, _ in BR.placed_parts(np.array(model202701.bell_matrix()))}
