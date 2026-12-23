"""model_k の組立を OCP Viewer に出す入口。

- 第 1〜3 植込: cad/valves の valve_row をそのまま置く(X = +35 / 0 / −35)。枝管は model202611 のもので、仮。
  第 3 の 1 階の外側(135°)だけは、第 4 へつなぐため −X を向く 45° 枝管に替える(202611 はまっすぐな管)。
  第 1 の 2 階の外側(45°)も、+X を向く 45° 枝管に替える(2026-12-23 ユーザー指示)。
- 第 4 植込(120° 回転、ケースは第 1〜3 と同じ大きさ。2026-12-23 ユーザー指示): 孔は 2 階とも 120° 刻みの 30°・150°・270°(−Y)の 6 つ。Z は第 1〜3 と同じ。
  30°・150° の枝管は 30° 折れて ±X を向く(指示は「15° 折れ」だが、X を向けるには 30°)。角までの長さは V4_SIDE_D1、出口は軸から X に 18。
  出口は第 3 の 45° 枝管の出口(x = −52.5。枝管は変えない)に突き合わせるので、軸の X は −70.5。
  出口の Y を第 3 の 45° 枝管の出口(y = 10)にそろえるので、軸の Y は 10 − 13.459·sin30° = 3.270 になる(90° 回転のときは 10)。
  −Y の 2 本は、−Y へ出てから +Z 側へ持ち上がる枝管で、曲げは 2 階 45°・1 階 30°。角までは曲がった部分がケースにかからない長さ(V4_BEND_D1)。
  ローターは k_rotor4。ストッパーの穴の向きは第 1〜3 と同じまま(仮)。
- ベル: bell03。Z 軸まわりの回転は 15°(make_centerline.ASSEMBLY_ROT_Z)。
  曲げ内側の円の中心は BELL_CENTER、傾き(TILT_DEG)は model202611 と同じ値で仮。1番管は k_branch1。

    uv run python cad/model_k/ocp/model_k.py           # 植込組立と管体組立
    uv run python cad/model_k/ocp/model_k.py --f       # 第 4 ローターを F 管の状態で(既定は基本姿勢 = B♭ 管の状態)
    uv run python cad/model_k/ocp/model_k.py --valves  # 植込まわりだけ
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (ROOT / "src", ROOT / "cad/valves/ocp", ROOT / "cad/bell03/tools", ROOT / "cad/bell03/ocp", ROOT / "cad/tubes/ocp", HERE):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from shape_cache import memo, part  # noqa: E402

V4_ANGLES = (30.0, 150.0, 270.0)  # 第 4 の孔の向き(ワールド、2 階とも)
V4_SIDE_D1 = 13.0 / math.cos(math.radians(15))  # 13.459。±X を向く枝管の、軸から角まで。折れの線がケースの胴(R 13)に触れる(2026-12-23 ユーザー指示)。
# 折れは水平なので、軸から横に u の所の折れの線は D1 − u·tan15°、胴の外面は √(13² − u²)。両者が触れるのは u = 13·sin15° = 3.36(一番内側の u = 6.4 では 0.43 あく)
V4_SIDE_EXIT_X = 18.0  # ±X を向く枝管の出口の、軸からの X の距離。折れから端面まで(内側の一番短い所)が 4.5 以上になる 0.5 刻みの値(4.629。同日ユーザー指示)
V4_X = -35.0 - 17.5 - V4_SIDE_EXIT_X  # −70.5。出口の X が第 3 の 45° 枝管の出口(−52.5)に来る(2026-12-23 ユーザー指示「第 3 の枝管は触らない、第 4 の X が変わる」。前は −70)
V4_Y = 10.0 - V4_SIDE_D1 * 0.5  # 3.270。出口の Y が第 3 の 45° 枝管の出口(10)にそろう
V4_BEND = {"F1": 30.0, "F2": 45.0}  # −Y の枝管が +Z 側へ曲がる角度
V4_BEND_D1 = {"F1": 15.0, "F2": 16.0}  # −Y の枝管の、軸から角までの長さ。曲がり始め(内側の角)= D1 − 6.4·tan(曲げ/2) が
# ケースの胴の外面 R 13 の外に出る値(隙間 0.285 / 0.349。2026-12-23 ユーザー指示)
FLOORS = {"F1": 17.0, "F2": 34.0}  # 階の Z(1 階 = F 管、2 階 = B♭ 管)
BELL_CENTER = (5.0, -50.0, 48.0)  # ベルの曲げ内側の円の中心。Y は −60 → −50(2026-12-23 ユーザー指示)。X・Z は仮で model202611 と同じ


@memo("k_bell_matrix")
def bell_matrix():
    """ベルの、設計の座標 → ワールドの 4×4 行列(list)。"""
    import bell_place as BP

    x, b, c = BELL_CENTER
    m, _, _ = BP.tilt_about_top_tangent(BP.placed_manual(b, c, x)[2], BP.TILT_DEG)
    return m.tolist()


def bell():
    """[(名前, 形)]: ベル、1番管、1番管と第 4 の継ぎ目の桂。"""
    import bell_place as BP
    import k_branch1 as B1
    import numpy as np
    from shape_cache import cached

    info = cached("bell03_walls", BP.WALL, ROOT / "cad/bell03/ocp/bell03_surface.py", BP.build_bell)
    return [("bell03_bell_wall", BP.apply(info["bell"], np.array(bell_matrix()))), ("branch1_wall", B1.branch1()), ("branch1_ferrule", B1.end_ferrule())]


def side_knuckle():
    """±X を向く 30° の枝管(局所の座標: 1 本目が +X、+Y 側へ折れる)。角から先は 6.34 で、knuckle の角の球(R 6.4)が端面から
    飛び出すので、先を 10 で作ってから端面で切る。"""
    from build123d import Align, Box, Pos, Rot
    from knuckle import knuckle

    l2 = V4_SIDE_EXIT_X - V4_SIDE_D1 * math.cos(math.radians(30))
    beyond = Pos(V4_SIDE_D1, 0, 0) * Rot(0, 0, 30) * Pos(l2, 0, 0) * Box(20, 20, 20, align=(Align.MIN, Align.CENTER, Align.CENTER))
    return knuckle(30.0, d1=V4_SIDE_D1, l2=10.0) - beyond


@part("k_valve4")
def valve4():
    """{名前: 形}: 第 4 のケースと、枝管 6 本(30°・150° は ±X を向く枝管、−Y は +Z 側へ曲がる枝管)。"""
    import bore_cut
    from build123d import Plane, Pos, Rot
    from knuckle import knuckle
    from valve_case import valve_case
    from valve_row import Z_TOP

    # ケースは反転して置く(valve_row と同じ): ワールドの角度 φ・高さ z はケースの 180° − φ・47 − z
    case = valve_case(openings={Z_TOP - z: [(180.0 - a) % 360.0 for a in V4_ANGLES] for z in FLOORS.values()})
    out = {"valve4_case": Pos(V4_X, V4_Y, Z_TOP) * Rot(0, 180, 0) * case}
    for f, z in FLOORS.items():
        for a in V4_ANGLES:
            if a == 270.0:  # 局所の +X → −Y、+Y(曲がる側)→ +Z
                name = f"valve4_knuckle_{f}_270_{V4_BEND[f]:.0f}deg_up"
                tube = Plane(origin=(V4_X, 0, z), x_dir=(0, -1, 0), z_dir=(-1, 0, 0)) * knuckle(V4_BEND[f], d1=V4_BEND_D1[f])
            else:
                name = f"valve4_knuckle_{f}_{a:.0f}_{'plusx' if a < 90 else 'minusx'}"
                k = side_knuckle()
                tube = Pos(V4_X, 0, z) * Rot(0, 0, a) * (k.mirror(Plane.XZ) if a < 90 else k)
            out[name] = Pos(0, V4_Y, 0) * bore_cut.cut([tube], V4_X)[0]
    return out


@part("k_valve3_f1_knuckle")
def valve3_f1_knuckle():
    """第 3 の 1 階の外側の枝管: 135° から 45° 折れて −X を向く。"""
    import bore_cut
    from build123d import Pos, Rot
    from knuckle import knuckle

    return bore_cut.cut([Pos(-35.0, 0, FLOORS["F1"]) * Rot(0, 0, 135.0) * knuckle(45.0)], -35.0)[0]


@part("k_valve1_f2_knuckle")
def valve1_f2_knuckle():
    """第 1 の 2 階の外側の枝管: 45° から 45° 折れて +X を向く(2026-12-23 ユーザー指示。202611 はまっすぐな管)。"""
    import bore_cut
    from build123d import Plane, Pos, Rot
    from knuckle import knuckle

    return bore_cut.cut([Pos(35.0, 0, FLOORS["F2"]) * Rot(0, 0, 45.0) * knuckle(45.0).mirror(Plane.XZ)], 35.0)[0]


@part("k_v34_ferrules")
def v34_ferrules():
    """{名前: 形}: 第 3・第 4 の枝管の継ぎ目の桂(L8、cad/tubes の ferrule)。幅の中央を突き合わせ面(x = −52.5)に合わせる(2026-12-23 ユーザー指示)。"""
    from build123d import Pos, Rot
    from ferrule import ferrule

    x = V4_X + V4_SIDE_EXIT_X
    return {f"ferrule_v3_v4_{f}": Pos(x - 4.0, 10.0, z) * Rot(0, 90, 0) * ferrule(8) for f, z in FLOORS.items()}


def valves():
    """[(名前, 形)]: 第 1〜4 のケースと枝管。"""
    from valve_row import build_row_cached

    out = []
    for v, (case, ks, names) in build_row_cached().items():
        if v != "valve4":  # valve_row の第 4 は model202611 のもの(x = +70)
            out += [(f"{v}_case", case), *zip(names, ks)]
    swap = {"valve3_tube_F1_135": ("valve3_knuckle_F1_135_minusx", valve3_f1_knuckle), "valve1_tube_F2_45": ("valve1_knuckle_F2_45_plusx", valve1_f2_knuckle)}
    out = [(swap[n][0], swap[n][1]()) if n in swap else (n, sh) for n, sh in out]
    return out + list(valve4().items()) + list(v34_ferrules().items())


def rotor4(f=False):
    """[(名前, 形)]: 第 4 ローター。既定は基本姿勢(B♭ 管)、f: F 管の状態。"""
    from build123d import Pos, Rot
    from k_rotor4 import F_ROT
    from k_rotor4 import rotor4 as make

    return [("valve4_rotor", Pos(V4_X, V4_Y, 0) * Rot(0, 0, F_ROT if f else 0.0) * make())]


def v4_y_exit(floor):
    """第 4 の −Y の枝管の出口: (端面の中心, 外向きの軸)。floor: "F1" / "F2"。"""
    from knuckle import L2

    t, d = math.radians(V4_BEND[floor]), V4_BEND_D1[floor]
    return (V4_X, V4_Y - d - L2 * math.cos(t), FLOORS[floor] + L2 * math.sin(t)), (0.0, -math.cos(t), math.sin(t))


@part("k_bb3_slide")
def bb3_slide():
    """{名前: 形}: B♭ 第 3 抜差(model202611 のまま)。表示は左(−X 側)の外管だけ(2026-12-23 ユーザー指示)。1番管の道を決めるときは全部を相手にする。"""
    import valve3_bb3_slide as B3

    return dict(B3.build()[0])


@part("k_f3_slide")
def f3_slide():
    """{名前: 形}: F 第 3 抜差(model202611 のまま)。1番管の道を見るときの相手。表示はまだしない。"""
    import valve3_f3_slide as F3

    return dict(F3.build()[0])


def tubes():
    """[(名前, 形)]: 植込まわりの管。"""
    import k_tubes as T

    return [("bb_u1", T.bb_u1()), ("bb_s1", T.bb_s1()), ("bb_l1", T.bb_l1()), ("bb3_outer_tube_L", bb3_slide()["outer_tube_L"])]


def main():
    from ocp_vscode import Camera

    from claude_cad.viewer import show

    items = valves() + rotor4("--f" in sys.argv) + tubes() + ([] if "--valves" in sys.argv else bell())
    show(*[s for _, s in items], names=[n for n, _ in items],
         colors=["#4080d0" if n == "valve4_rotor" else "#d8b860" for n, _ in items],
         reset_camera=Camera.KEEP)


if __name__ == "__main__":  # モジュール名をそろえる(shape_cache の依存の名前が変わらないように)
    import model_k

    model_k.main()
