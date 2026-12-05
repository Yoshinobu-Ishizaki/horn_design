"""ローター(第2植込、2026-12-05〜)。組立の座標: 軸は Z(x = y = 0)、ケースの開口側の端が Z = 0。

- 本体: F 管の階(1 階、Z = 17)の 12 手前 Z = Z0 = 5 から Z = Z1 = B 管の階 + 12 = 46 まで(2026-12-05: 最初は 8.5〜47、試しに 8.5〜42.5、そこから上下に 3.5 ずつ広げた)、ケースの内径のテーパ面に沿う円錐台(中実)。
  外径 = 内径(隙間 0)。内径のテーパ面は Z = 0 で R 11.938(Z 17 で φ22.85。2026-12-05 に R 11 から変更)、テーパ 1.73°(valve_case)。
- 通路(2026-12-05): F 管の階(Z 17)と B 管の階(Z 34)に 1 本ずつ。芯線は、中心から 135° の向きの線 → Y = PASS_Y = 6.5 の X 方向の
  直線 → 中心から 45° の向きの線(45° の線と Y = 6.5 の交点 (±6.5, 6.5) でつなぐ、角はとがったまま)。外側の端はロータの外まで(中心から
  PASS_OUT)。内径 PASS_D = 12.0 の円でスイープ(角は留め継ぎ、Transition.RIGHT)して本体から引く。
  Y = 6.5 の直線の部分は、ロータの外面を +Y 側で突き抜ける(それで良い、ユーザー確認)。
- 軸(2026-12-05): 植込のボスの穴(下の小径部の穴)に入る軸。上端面(Z = Z1)から +Z へ。テーパは穴の内面と同じ面
  (ケースの座標で z = 0 で R 3.75、z = -11 で R 3.418。組立の R = 3.75 + (47 - Z)·tan 1.73°)。先端は Z = SHAFT_Z_END = 68.5
  (最初は細い方の径が 6.5 になる所 63.554、短すぎたので +5、長さが中途半端なので 68.5 で止めた)。
- 軸の二面カット(2026-12-05、回転子(revolver)を付けるため): +Z 側の軸を、(1, -1) に直交する 2 つの平面(中心から ±FLAT_DIST = 2.5)の
  外側で、Z = FLAT_Z0 = 58.5(最初は 58.8)〜FLAT_Z1 = 68.5(軸の先端)の範囲を切り落とす(幅 5 の二面)。
  さらに 1 面: (1, 1) に直交する平面の x, y < 0 の側(中心から FLAT_DIST = 2.5、同じ Z 範囲。距離は二面と同じとした)(2026-12-05)。
- 第 4 のローター(2026-12-05): 軸のカット(3 面)を Z まわりに FLAT_ROT_V4 = -90° 回し、丸い部分が右下((1, -1) の向き)に残るようにする
  (第 1〜3 は右上 (1, 1))。rotor(flat_rot=FLAT_ROT_V4)。
- 反対側の軸(2026-12-05): 下端面(Z = Z0)から -Z へ長さ SHAFT2_L = 11、同じテーパ 1.73°(先へ細くなる)、先端の径 SHAFT2_D_MIN = 6.8。
- 肉の逃し(2026-12-05): 下端面(Z = Z0 = 5)に、外径 RELIEF_OD = 20・内径 RELIEF_ID = 11 のリング状の溝、深さ RELIEF_DEPTH = 3(Z 5〜8。最初は 3.5)。
  上端面(Z = Z1 = 46)にも同様の溝、外径 RELIEF2_OD = 18(内径 11、深さ 3、Z 43〜46)(2026-12-05)。
- 同じ形の通路を XZ 平面に対称に(Y = -6.5、225° と 315° の口をつなぐ)、各階に(2026-12-05)。

    python3 cad/valves/ocp/warm.py run cad/rotor/ocp/rotor.py
表示は第2植込組立(valve2_assy)と一緒。
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import valve2_assy  # noqa: E402,F401  (import パスを整える)

Z_F, Z_B = 17.0, 34.0  # F 管の階(1 階)、B 管の階(2 階)
Z0, Z1 = Z_F - 12.0, Z_B + 12.0  # 5〜46(2026-12-05: 8.5〜47 → 8.5〜42.5(試し)→ 上下に 3.5 ずつ広げた)
RELIEF_OD, RELIEF_ID, RELIEF_DEPTH = 20.0, 11.0, 3.0  # 下端面の肉の逃し(深さ 3.5 → 3、2026-12-05)
RELIEF2_OD = 18.0  # 上端面の肉の逃しの外径(内径・深さは下端面と同じ)
FLAT_DIR, FLAT_DIST, FLAT_Z0, FLAT_Z1 = (1.0, -1.0), 2.5, 58.5, 68.5  # 法線は最初 (-1, -1) としたが (1, -1) に訂正(2026-12-05)。 軸の二面カット: 面の法線(XY)、中心からの距離、Z 範囲
FLAT_ROT_V4 = -90.0  # 第 4 のローター: 軸のカットを Z まわりに回す角度(丸い部分が右下 (1, -1) の向きに残る。第 1〜3 は右上 (1, 1))
SHAFT2_L, SHAFT2_D_MIN = 11.0, 6.8  # 反対側(-Z)の軸: 長さ、先端(最小)の径
SHAFT_Z_END = 68.5  # 軸の先端の Z(2026-12-05: 径 6.5 の所 63.554 → +5 の 68.554 → 端数を切って 68.5)
PASS_Y, PASS_D, PASS_OUT = 6.5, 12.0, 20.0  # 通路: X 方向の直線の Y、内径、45°・135° の線の外側の端(中心から)


def bore_r(z):
    """組立の Z での、ケースの内径のテーパ面の半径。"""
    import valve_case as VC

    return VC.R_TOP_IN - z * math.tan(math.radians(VC.TAPER_DEG))


def shaft_r(z):
    """組立の Z での、ボスの穴の内面(= 軸の外面)の半径。"""
    import valve_case as VC

    return VC.R_NECK_IN_TOP + (47.0 - z) * math.tan(math.radians(VC.TAPER_DEG))


def shaft_end():
    """軸の細い端の Z。"""
    return SHAFT_Z_END


def shaft2_r():
    """反対側の軸の (根元の半径, 先端の半径)。"""
    import valve_case as VC

    rb = SHAFT2_D_MIN / 2
    return rb + SHAFT2_L * math.tan(math.radians(VC.TAPER_DEG)), rb


def flats(z0=None, z1=None, rot=0.0):
    """軸のカットで切り落とす形(3 つの箱)。Z 範囲は z0〜z1(既定は FLAT_Z0〜FLAT_Z1 + 1)。"""
    from build123d import Align, Box, Pos, Rot

    ang = math.degrees(math.atan2(FLAT_DIR[1], FLAT_DIR[0])) + rot  # 法線の向き(XY)。rot: 3 面をまとめて Z まわりに回す角度
    z0 = FLAT_Z0 if z0 is None else z0
    z1 = FLAT_Z1 + 1 if z1 is None else z1
    w = 20.0
    out = None
    cuts = [(ang, 1), (ang, -1), (math.degrees(math.atan2(-1.0, -1.0)) + rot, 1)]  # 二面(法線の +側・-側)と、(1, 1) に直交する x, y < 0 の側の面
    for a, sgn in cuts:
        b = Pos(0, 0, z0) * Rot(0, 0, a) * Pos(sgn * (FLAT_DIST + w / 2), 0, 0) * Box(w, w, z1 - z0, align=(Align.CENTER, Align.CENTER, Align.MIN))
        out = b if out is None else out + b
    return out


def passage(z):
    """階 z の通路(引く形)。"""
    from build123d import Circle, Plane, Polyline, Transition, sweep

    c = PASS_OUT / math.sqrt(2)
    pts = [(-c, c, z), (-PASS_Y, PASS_Y, z), (PASS_Y, PASS_Y, z), (c, c, z)]
    path = Polyline(*pts)
    prof = Plane(origin=pts[0], z_dir=path.tangent_at(0)) * Circle(PASS_D / 2)
    return sweep(prof, path, transition=Transition.RIGHT)


def rotor(flat_rot=0.0):
    from build123d import Align, Cone, Cylinder, Plane, Pos

    body = Pos(0, 0, Z0) * Cone(bore_r(Z0), bore_r(Z1), Z1 - Z0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    z2 = shaft_end()
    body = body + Pos(0, 0, Z1) * Cone(shaft_r(Z1), shaft_r(z2), z2 - Z1, align=(Align.CENTER, Align.CENTER, Align.MIN))  # 軸
    r2a, r2b = shaft2_r()
    body = body + Pos(0, 0, Z0 - SHAFT2_L) * Cone(r2b, r2a, SHAFT2_L, align=(Align.CENTER, Align.CENTER, Align.MIN))  # 反対側の軸
    al = (Align.CENTER, Align.CENTER, Align.MIN)
    body = body - Pos(0, 0, Z0) * (Cylinder(RELIEF_OD / 2, RELIEF_DEPTH, align=al) - Cylinder(RELIEF_ID / 2, RELIEF_DEPTH, align=al))  # 肉の逃し
    body = body - Pos(0, 0, Z1 - RELIEF_DEPTH) * (Cylinder(RELIEF2_OD / 2, RELIEF_DEPTH, align=al) - Cylinder(RELIEF_ID / 2, RELIEF_DEPTH, align=al))  # 上端面の肉の逃し
    body = body - flats(rot=flat_rot)  # 軸のカット(flat_rot: 3 面の向きを Z まわりに回す。第 4 は FLAT_ROT_V4)
    for z in (Z_F, Z_B):
        pa = passage(z)
        body = body - pa - pa.mirror(Plane.XZ)
    return body.solids()[0] if len(body.solids()) == 1 else body


def main():
    from ocp_vscode import Camera

    from bope_claude_cad.viewer import show

    parts = valve2_assy.build()
    r = rotor()
    for z in (Z_F, Z_B):
        pa = passage(z)
        print(f"passage z {z:g}: valid {pa.is_valid}, volume {pa.volume:.4f}; Y = {PASS_Y:g} line reaches y {PASS_Y + PASS_D / 2:g} (rotor R {bore_r(z):.4f})")
    z2 = shaft_end()
    print(f"shaft: Z {Z1:g}..{z2:.4f}, length {z2 - Z1:.4f}, D {2 * shaft_r(Z1):.4f} -> {2 * shaft_r(z2):.4f}")
    r2a, r2b = shaft2_r()
    print(f"shaft 2 (-Z): Z {Z0 - SHAFT2_L:g}..{Z0:g}, length {SHAFT2_L:g}, D {2 * r2a:.4f} (root) -> {2 * r2b:.4f} (tip)")
    print(f"rotor: z {Z0:g}..{Z1:g}, R {bore_r(Z0):.4f} -> {bore_r(Z1):.4f} (D {2 * bore_r(Z0):.4f} -> {2 * bore_r(Z1):.4f}); solids {len(r.solids())}, valid {r.is_valid}, volume {r.volume:.4f}")
    parts.append(("rotor", r))
    col = ["#c8a040" if n.startswith("valve2_") else "#4080d0" if n == "rotor" else "#d8b860" for n, _ in parts]
    show(*[s for _, s in parts], names=[n for n, _ in parts], colors=col, reset_camera=Camera.KEEP)


if __name__ == "__main__":
    main()
