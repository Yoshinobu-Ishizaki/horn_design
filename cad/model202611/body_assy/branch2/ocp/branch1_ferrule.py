"""1番管と 2番管の継ぎ目の桂(2026-12-05)。

- 1番管の L 字の部分(末端の直線の x = JOINT_X から先、L 字管まで)を別の部品(2番管)とみなし、継ぎ目 x = JOINT_X = 25 に桂を付ける。
  継ぎ目は 1番管の末端の直線(+X 向き、軸 y -60.1866・z 61.7861。L 字管の始点 E = x 32.008 の手前)の上。
- 桂: 長さ L = 10、両側飾り(線の中心は端から 2)、外径 OD = 14.3、内径 = 継ぎ目での 1番管の外径(メンズールの内径 + 板厚 0.4 × 2)。
  継ぎ目を中央に、両側へ 5 ずつ(x 20〜30)。1番管は細くなっていくので、x 20 の側でわずかに重なり、x 30 の側でわずかに隙間(報告する)。

    表示は管体組立(main_slide_fit の hook)。
"""

from __future__ import annotations

import numpy as np

JOINT_X = 25.0
L, OD = 10.0, 14.3


def parts(M):
    """[(名前, 形)] と情報。M はベルの置き方(hook の M)。"""
    from build123d import Location, Plane, Vector

    import bell03_surface as BS
    import bell_place as BP
    import branch2_l as B2
    from ferrule import BEAD_OFFSET_BOTH, ferrule
    from make_centerline import build_branch_wire
    from make_mensur import X_END, diameter

    E, ex = B2.branch1_end(M)  # 1番管の末端(L 字管の始点)と向き
    ex = ex / np.linalg.norm(ex)
    s = (E[0] - JOINT_X) / ex[0]  # 末端から継ぎ目まで(芯線に沿って)
    c = E - s * ex  # 継ぎ目の中心
    l_joint = BS.centerline().length + build_branch_wire().length - s
    od_tube = float(diameter(min(l_joint, X_END))) + 2 * BP.WALL
    f = ferrule(L, beads=[BEAD_OFFSET_BOTH, L - BEAD_OFFSET_BOTH], od=OD, id_=od_tube)
    loc = Location(Plane(origin=Vector(*(c - L / 2 * ex)), z_dir=Vector(*ex)))
    ends = [float(diameter(min(l_joint + d, X_END))) + 2 * BP.WALL for d in (-L / 2, L / 2)]
    info = dict(centre=c, ex=ex, l_joint=l_joint, od_tube=od_tube, tube_ends=ends)
    return [("ferrule_branch12", loc * f)], info


def report(fs, info):
    c, e = info["centre"], info["ex"]
    print(f"branch1/2 ferrule: L {L:g}, both beads, OD {OD:g}, ID {info['od_tube']:.4f} (= branch1 OD at x {JOINT_X:g}, L {info['l_joint']:.3f}); "
          f"centre {np.round(c, 4).tolist()}, axis {np.round(e, 5).tolist()}; branch1 OD at the ferrule ends {info['tube_ends'][0]:.4f} / {info['tube_ends'][1]:.4f}")
    for n, x in fs:
        print(f"{n}: valid {x.is_valid}, volume {x.volume:.4f}")

