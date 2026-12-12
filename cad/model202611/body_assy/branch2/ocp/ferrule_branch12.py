"""1番管と 2番管をつなぐ桂(ferrule_branch12、2026-12-05)。径が特殊なので、共通の桂(cad/tubes/ocp/ferrule.py)とは別のファイル
(共通の桂を変えると、それを使う部品のキャッシュが作り直しになる)。

- 1番管の L 字の部分(末端の直線の x = JOINT_X から先、L 字管まで)を別の部品(2番管)とみなし、継ぎ目 x = JOINT_X = 25 に付ける。
  継ぎ目は 1番管の末端の直線(+X 向き、軸 y -60.1866・z 61.7861。L 字管の始点 E = x 32.008 の手前)の上。継ぎ目を中央に x 20〜30。
- 長さ L = 10、外径 OD = 14.3、両側飾り(飾り線は共通の桂と同じ断面、中心は端から 2)。
- 内径: 1番管の外径(メンズールの内径 + 板厚 0.4 × 2)に合わせたテーパ。両端の管の外径を直線で結ぶ(単純テーパの近似)。
  管の外径は直線の内側にある(半径の差 0〜0.00004)ので、体積の干渉はない(2026-12-05、表示した管 bell03_branch1_wall と距離 0・重なり 0)。

    表示は管体組立(main_slide_fit の hook)。
"""

from __future__ import annotations

import numpy as np

JOINT_X = 25.0
L, OD = 10.0, 14.3


def tube_od(M):
    """(継ぎ目の中心, 管軸, 継ぎ目の芯線の L, 管の外径の関数 s → OD(s は継ぎ目から管軸に沿って))。"""
    import bell03_surface as BS
    import bell_place as BP
    import branch2_l as B2
    from make_centerline import build_branch_wire
    from make_mensur import X_END, diameter

    E, ex = B2.branch1_end(M)  # 1番管の末端(L 字管の始点)と向き
    ex = ex / np.linalg.norm(ex)
    s = (E[0] - JOINT_X) / ex[0]  # 末端から継ぎ目まで
    l_joint = BS.centerline().length + build_branch_wire().length - s

    def od(u):
        return diameter(np.minimum(l_joint + np.asarray(u, dtype=float), X_END)) + 2 * BP.WALL

    return E - s * ex, ex, l_joint, od


def ferrule_branch12(id_a, id_b):
    """単品(管軸 Z、z = 0〜L)。内径は z = 0 で id_a、z = L で id_b の直線テーパ。"""
    from build123d import Axis, Plane, Polyline, make_face, revolve
    from ferrule import BEAD_H, BEAD_OFFSET_BOTH, BEAD_W

    r, w = OD / 2, BEAD_W / 2
    pts = [(id_a / 2, 0), (r, 0)]
    for zc in (BEAD_OFFSET_BOTH, L - BEAD_OFFSET_BOTH):
        pts += [(r, zc - w), (r + BEAD_H, zc), (r, zc + w)]
    pts += [(r, L), (id_b / 2, L)]
    prof = make_face(Plane.XZ * Polyline(*pts, close=True))
    return revolve(prof, Axis.Z)


def parts(M):
    """[(名前, 形)] と情報。M はベルの置き方(hook の M)。"""
    from build123d import Location, Plane, Vector

    c, ex, l_joint, od = tube_od(M)
    id_a, id_b = (float(od(u)) for u in (-L / 2, L / 2))
    u = np.linspace(-L / 2, L / 2, 201)
    gap = (id_a + (id_b - id_a) * (u + L / 2) / L - od(u)) / 2  # 桂の内面と管の外面の隙間(半径)
    loc = Location(Plane(origin=Vector(*(c - L / 2 * ex)), z_dir=Vector(*ex)))
    info = dict(centre=c, ex=ex, l_joint=l_joint, od_joint=float(od(0)), ids=(id_a, id_b), gap=(gap.min(), gap.max()))
    return [("ferrule_branch12", loc * ferrule_branch12(id_a, id_b))], info


def report(fs, info):
    c, e = info["centre"], info["ex"]
    print(f"ferrule_branch12: L {L:g}, both beads, OD {OD:g}, ID taper {info['ids'][0]:.4f} -> {info['ids'][1]:.4f} (branch1 OD at the ends; "
          f"{info['od_joint']:.4f} at x {JOINT_X:g}, L {info['l_joint']:.3f}); centre {np.round(c, 4).tolist()}, axis {np.round(e, 5).tolist()}; "
          f"radial gap to the mensur OD {info['gap'][0]:.2e}..{info['gap'][1]:.2e}")
    for n, x in fs:
        print(f"{n}: valid {x.is_valid}, volume {x.volume:.4f}")
