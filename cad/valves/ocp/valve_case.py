"""植込管のケース(valve の外側の部品)。FreeCAD の valve_case1.FCStd の Body(簡略モデル)を build123d で作り直したもの。

座標: 中心軸が Z。回転体のプロファイル(r, z)を Z まわりに回し、側面に ±45° 方向の R6 の貫通穴を 2 段(z = Z_LOW と Z_LOW + SPACING)開ける。
  外形: 小径部 R5.5(z=-11〜-3.5)、フランジ R15(z=-3.5〜-1)、胴 R13(z=-1〜42.5)、上端の段 R12.65(z=42.5〜47)
  内側: 上端 R11.938(z=47)から R10.503(z=-0.5)へテーパー(1.73°)。z=30(組立の F 管の階 Z 17)で φ22.85(2026-12-05。最初は上端 R11・下端 R9.565)、R5.5 の段(ボス、上面 z=BOSS_TOP=1。2026-12-05 に 0 → 1)、
  下の小径部の穴は R3.75(z=0)から R3.418(z=-11)へ同じテーパー(ボスの上面まで延長)
  穴(枝管の取り付け口): 軸が中心軸を通る方向 ±45°(+X+Y 方向と +X-Y 方向)、R6.4(枝管の外径 12.8。2026-12-05 に R6 から)、全貫通。
2 つの穴の段(平面)の間隔は 17(元の FreeCAD と同じ。一度 17.2 にしたが 17 に戻した)。下の段 z=13、上の段 z=30。
ストッパーの取付けの穴(2026-12-05): フランジの面(z = -3.5)から z = Z_BORE_END(-0.5)まで φ STOP_HOLE_D = 3、軸から STOP_HOLE_R = 9(最初は 10)、
  ケースの座標の角度 ±45°(組立では反転するので (-a, ±a)。cad/rotor の stopper の φ3.5 の穴と同心)。内側(半径 7.5〜9.565)は穴の底が
  内径の底の面(z = -0.5)と同じ高さなので、内径の中へ開く。
"""

import math

from build123d import Align, Axis, BuildLine, BuildSketch, Cylinder, Line, Plane, Pos, Rot, make_face, revolve

TAPER_DEG = 1.73
D_AT_F = 22.85  # 内径のテーパ面の、F 管の階(組立の Z 17 = ケースの座標の z 30)での直径(2026-12-05。それまでは上端 R 11 で、ここは φ20.973)
R_TOP_IN = D_AT_F / 2 + (47.0 - 30.0) * math.tan(math.radians(TAPER_DEG))  # 上端(z = 47)の内径の半径 = 11.938(最初は 11.0)
Z_TOP = 47.0
Z_BORE_END = -0.5
R_BORE_END = R_TOP_IN - (Z_TOP - Z_BORE_END) * math.tan(math.radians(TAPER_DEG))  # 10.503(最初は 9.565)
R_NECK_IN_TOP = 3.75  # 下の小径部の穴(z=0 で)
R_NECK_IN_BOT = R_NECK_IN_TOP - 11.0 * math.tan(math.radians(TAPER_DEG))  # 3.418 (z=-11)
BOSS_TOP = 1.0  # 内側の底のボス(R5.5、下の小径部の穴のまわり)の上面の z。0 → 1(2026-12-05: ローターの端面(組立の Z 46)に当たるように 1 増やした)

R_HOLE = 6.4  # 枝管の口: φ12 → φ12.8(枝管の外径、2026-12-05)
Z_LOW = 13.0
SPACING = 17.0
HOLE_ANGLES = (45.0, -45.0)  # 穴の軸の方向(Z まわり、+X から)
STOP_HOLE_D, STOP_HOLE_R, STOP_HOLE_ANGLES = 3.0, 9.0, (45.0, -45.0)  # ストッパーの取付けの穴(径、軸からの距離 10 → 9(2026-12-05)、角度)


def profile_points():
    return [
        (5.5, -11.0),
        (5.5, -3.5),
        (15.0, -3.5),
        (15.0, -1.0),
        (13.0, -1.0),
        (13.0, 42.5),
        (12.65, 42.5),
        (12.65, Z_TOP),
        (R_TOP_IN, Z_TOP),
        (R_BORE_END, Z_BORE_END),
        (5.5, Z_BORE_END),
        (5.5, BOSS_TOP),
        (R_NECK_IN_TOP + BOSS_TOP * math.tan(math.radians(TAPER_DEG)), BOSS_TOP),  # 小径部の穴のテーパをボスの上面まで延ばす
        (R_NECK_IN_BOT, -11.0),
    ]


def stopper_holes(angles=STOP_HOLE_ANGLES):
    """ストッパーの取付けの穴(フランジの面 z = -3.5 から z = Z_BORE_END まで)。angles: ケースの座標の角度。"""
    out = None
    for ang in angles:
        a = math.radians(ang)
        h = Pos(STOP_HOLE_R * math.cos(a), STOP_HOLE_R * math.sin(a), -3.5) * Cylinder(STOP_HOLE_D / 2, Z_BORE_END + 3.5, align=(Align.CENTER, Align.CENTER, Align.MIN))
        out = h if out is None else out + h
    return out


def valve_case(spacing: float = SPACING, z_low: float = Z_LOW, openings=None, stop_angles=STOP_HOLE_ANGLES):
    """openings=None: 各段に ±45° の貫通穴(4 か所の開口)。
    openings = {z: [角度, ...]}: その段(z)は、軸から外向きに、指定した角度(Z まわり、+X から。ケースの座標)の穴だけを開ける
    (片側ずつの穴。段ごとに指定。書かれていない段は穴なし)。
    stop_angles: ストッパーの取付けの穴の角度(ケースの座標)。第 4 は (45, 135)(ストッパーを -90° 回すため、2026-12-05)。"""
    pts = profile_points()
    with BuildSketch(Plane.XZ) as sk:  # x=半径、y=Z
        with BuildLine():
            for a, b in zip(pts, pts[1:] + pts[:1]):
                Line(a, b)
        make_face()
    body = revolve(sk.sketch, Axis.Z)
    body = body - stopper_holes(stop_angles)
    if openings is None:
        for z in (z_low, z_low + spacing):
            for ang in HOLE_ANGLES:
                hole = Pos(0, 0, z) * Rot(0, 0, ang) * Rot(0, 90, 0) * Cylinder(R_HOLE, 60)
                body = body - hole
        return body
    for z, angles in openings.items():
        for ang in angles:  # 軸(x=0)から外向きに 25(ケースの外径 15 より十分長い)
            hole = Pos(0, 0, z) * Rot(0, 0, ang) * Rot(0, 90, 0) * Cylinder(R_HOLE, 25, align=(Align.CENTER, Align.CENTER, Align.MIN))
            body = body - hole
    return body


def main():
    from ocp_vscode import Camera

    from bope_claude_cad.viewer import show

    case = valve_case()
    show(case, names=["valve_case"], reset_camera=Camera.KEEP)
    bb = case.bounding_box()
    print(f"valid={case.is_valid} volume={case.volume:.2f} faces={len(case.faces())} "
          f"x=[{bb.min.X:.2f},{bb.max.X:.2f}] z=[{bb.min.Z:.2f},{bb.max.Z:.2f}]  上の段 z={Z_LOW + SPACING}")


if __name__ == "__main__":
    main()
