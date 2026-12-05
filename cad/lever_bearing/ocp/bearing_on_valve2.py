"""レバーベアリングを第 2 植込の回転子の上に乗せる(2026-12-06)。

- 球(φ5)の中心の x・y = 回転子の足の中心 (f, f)(f = FOOT_DIST / √2 = 7.0711、第 2 植込は x = 0)。
- 向き: ベアリングの単品の座標のまま(軸 rod は +Y、植込組立の Y と同じ)。
- 高さ: 球のカットの -Z の面(単品で z = -BALL_H = -2)を、回転子の +Z の面(Z1 = 69)に合わせる → 球の中心 Z = 71。
2レバーの先端の突起(φ5 の円柱、lever2 の faces_16)にも 1 つ(2026-12-06):
- 球の中心は突起の軸の上。球のカットの -Z の面を突起の端面(faces_17)に合わせる(単品の +Z = 突起の外向き)。
- 軸(単品の +Y)は組立の -Y へ向ける。
2 つの軸をつなぐ φ3 のロッド(2026-12-06):
- 外輪+軸は、φ5 の玉に対して球の中心のまわりに回れる。2 つの外輪+軸を、それぞれ球の中心のまわりに(いちばん小さい回転で)回し、
  2 つの軸を、2 つの球の中心を結ぶ直線の上に乗せる(玉は動かさない)。
- その間(2 つの軸の先端の面の間)を φ3(LINK_D)のロッドでつなぐ(同じ直線の上)。

    uv run python cad/lever_bearing/ocp/bearing_on_valve2.py
表示は第 2 植込(ケース・枝管・抜差・指掛け)と、ローター・回転子など、レバー周り(レバーベース・レバーホルダ・2レバーの組)と一緒。
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "cad") / "rotor" / "ocp"))
import valve2_assy  # noqa: E402,F401  (import パスを整える)


def location(valve="valve2"):
    """単品の座標 → 植込組立の座標(平行移動だけ)。"""
    from build123d import Pos

    import bearing as B
    import revolver as RV
    import valve_row as VR

    f = RV.FOOT_DIST / 2**0.5
    return Pos(VR.VALVES[valve] + f, f, RV.Z1 + B.BALL_H)


def lever_location():
    """2レバーの突起の端面に置く Location(単品の +Z = 突起の外向き、単品の +Y = 組立の -Y)。"""
    from build123d import Location, Plane, Vector

    import bearing as B
    import lever2 as L
    import lever_assy as LA
    import valve12_ferrules as VF

    hloc, _ = VF.holder_location()
    lloc = LA.lever_location(hloc)
    m = L.tip_centre()
    top = L.THICK + L.BOSS_H  # 突起の端面(レバーの単品の z)
    c = lloc * Location((m.X, m.Y, top + B.BALL_H))
    o = lloc * Location((m.X, m.Y, top))
    p, n = c.position, (c.position - o.position).normalized()
    y = Vector(0, -1, 0)
    assert abs(n.dot(y)) < 1e-9, f"突起の軸 {n} が Y に垂直でない"
    return Location(Plane(origin=p, x_dir=y.cross(n), z_dir=n))


LINK_D = 3.0  # 2 つの軸をつなぐロッドの径


def _turned(loc, new_y):
    """loc(単品 → 組立)を、原点(球の中心)のまわりに、単品の +Y の向きが new_y になるよう、いちばん小さい回転で回した Location。"""
    import numpy as np
    from build123d import Location, Plane, Vector

    y0 = np.array(list(loc.y_axis.direction))
    z0 = np.array(list(loc.z_axis.direction))
    y1 = np.array(new_y, float) / np.linalg.norm(new_y)
    ax = np.cross(y0, y1)
    s, c = np.linalg.norm(ax), float(y0 @ y1)
    if s > 1e-15:
        k = ax / s
        K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
        R = np.eye(3) + s * K + (1 - c) * K @ K
    else:
        R = np.eye(3)
    z1 = R @ z0
    return Location(Plane(origin=loc.position, x_dir=Vector(*np.cross(y1, z1)), z_dir=Vector(*z1)))


def link():
    """(回転子側の外輪+軸の Location, レバー側の Location, 2 つの球の中心, 結ぶロッドの両端)。"""
    import numpy as np

    import bearing as B

    la, lb = location(), lever_location()
    a, b = np.array(list(la.position)), np.array(list(lb.position))
    u = (b - a) / np.linalg.norm(b - a)
    ta, tb = _turned(la, u), _turned(lb, -u)
    return ta, tb, a, b, (a + B.ROD_END * u, b - B.ROD_END * u)


def parts(valve="valve2"):
    import numpy as np
    from build123d import Align, Cylinder, Location, Plane, Vector

    import bearing as B

    ta, tb, a, b, (p, q) = link()
    out = [(f"{valve}_lever_bearing_ball", location(valve) * B.bearing()), (f"{valve}_lever_bearing_outer", ta * B.outer()),
           ("lever2_bearing_ball", lever_location() * B.bearing()), ("lever2_bearing_outer", tb * B.outer())]
    d = q - p
    rod = Location(Plane(origin=Vector(*p), z_dir=Vector(*d))) * Cylinder(LINK_D / 2, float(np.linalg.norm(d)), align=(Align.CENTER, Align.CENTER, Align.MIN))
    return out + [("lever_link_rod", rod)]


def main():
    from ocp_vscode import Camera

    import rotor_assy as RA
    from bope_claude_cad.viewer import show

    base = valve2_assy.build()
    rot = RA.parts(["valve2"])
    import valve12_ferrules as VF

    lv = VF.lever_parts()  # レバー周り(桂の位置は固定の値から)
    lb = parts()
    names = [n for n, _ in base] + [n for n, _, _ in rot] + [n for n, _ in lv] + [n for n, _ in lb]
    shapes = [s for _, s in base] + [s for _, s, _ in rot] + [s for _, s in lv] + [s for _, s in lb]
    colors = (["#c8a040" if n.startswith("valve2_") else "#d8b860" for n, _ in base] + [c for _, _, c in rot] + [VF.COLOR] * len(lv)
              + ["#c8c8c8", "#e0e0e0"] * 2 + ["#a0a0a0"])
    p = location().position
    print(f"球の中心 ({p.X:.4f}, {p.Y:.4f}, {p.Z:.4f})、球の -Z の面 Z {p.Z - __import__('bearing').BALL_H:.4f}")
    q = lever_location()
    print(f"2レバーの突起: 球の中心 {tuple(round(v, 4) for v in q.position)}、球の +Z(突起の外向き){tuple(round(v, 4) for v in q.z_axis.direction)}")
    import math

    import numpy as np

    ta, tb, a, b, (p0, p1) = link()
    for nm, t, y in (("回転子側", ta, (0, 1, 0)), ("レバー側", tb, (0, -1, 0))):
        ang = math.degrees(math.acos(min(1.0, float(np.dot(list(t.y_axis.direction), y)))))
        print(f"{nm}: 外輪+軸を球の中心のまわりに {ang:.4f}° 回した。軸の向き {tuple(round(v, 5) for v in t.y_axis.direction)}")
    print(f"球の中心の距離 {np.linalg.norm(b - a):.4f}、ロッド φ{LINK_D:g} 長さ {np.linalg.norm(p1 - p0):.4f}、"
          f"両端 {np.round(p0, 4).tolist()} → {np.round(p1, 4).tolist()}")
    show(*shapes, names=names, colors=colors, reset_camera=Camera.KEEP)


if __name__ == "__main__":
    main()
