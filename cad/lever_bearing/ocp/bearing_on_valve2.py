"""レバーベアリングを第 2 植込の回転子の上に乗せる(2026-12-06)。

- 球(φ5)の中心の x・y = 回転子の足の中心 (f, f)(f = FOOT_DIST / √2 = 7.0711、第 2 植込は x = 0)。
- 向き: ベアリングの単品の座標のまま(軸 rod は +Y、植込組立の Y と同じ)。
- 高さ: 球のカットの -Z の面(単品で z = -BALL_H = -2)を、回転子の +Z の面(Z1 = 69)に合わせる → 球の中心 Z = 71。
2レバーの先端の突起(φ5 の円柱、lever2 の faces_16)にも 1 つ(2026-12-06):
- 球の中心は突起の軸の上。球のカットの -Z の面を突起の端面(faces_17)に合わせる(単品の +Z = 突起の外向き)。
- 軸(単品の +Y)は組立の -Y へ向ける。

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


def parts(valve="valve2"):
    import bearing as B

    loc = location(valve)
    out = [(f"{valve}_lever_bearing_ball", loc * B.bearing()), (f"{valve}_lever_bearing_outer", loc * B.outer())]
    ll = lever_location()
    return out + [("lever2_bearing_ball", ll * B.bearing()), ("lever2_bearing_outer", ll * B.outer())]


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
              + ["#c8c8c8", "#e0e0e0"] * 2)
    p = location().position
    print(f"球の中心 ({p.X:.4f}, {p.Y:.4f}, {p.Z:.4f})、球の -Z の面 Z {p.Z - __import__('bearing').BALL_H:.4f}")
    q = lever_location()
    print(f"2レバーの突起: 球の中心 {tuple(round(v, 4) for v in q.position)}、球の +Z(突起の外向き){tuple(round(v, 4) for v in q.z_axis.direction)}")
    show(*shapes, names=names, colors=colors, reset_camera=Camera.KEEP)


if __name__ == "__main__":
    main()
