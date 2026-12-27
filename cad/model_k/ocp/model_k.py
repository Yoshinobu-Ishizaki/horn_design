"""model_k の組立を OCP Viewer に出す入口。

- 第 1〜3 植込: cad/valves の valve_row をそのまま置く(X = +35 / 0 / −35)。枝管は model202611 のもので、仮。
  第 3 の 1 階の外側(135°)だけは、第 4 へつなぐため −X を向く 45° 枝管に替える(202611 はまっすぐな管)。
  第 1 の 2 階の外側(45°)も、+X を向く 45° 枝管に替える(2026-12-23 ユーザー指示)。
- 第 4 植込(90° 回転、ケースは第 1〜3 と同じ大きさ): 一度 120° 回転にしたが、90° 回転に戻した(2026-12-23 ユーザー指示)。軸は (−70, 10)、Z は第 1〜3 と同じ。
  孔は 2 階とも 0°・180°・270°(−Y)の 6 つ(+Y は止める)。±X はまっすぐな管で、+X は第 3 の枝管の出口(x = −52.5、y = 10)に突き合わせる。
  2 階の −Y は、−Y へ出てから +Z 側へ 45° 持ち上がる枝管(吹込管の側)。1 階の −Y(1番管)は、Z から見て 45° 曲がって (−1, −1) を向き、
  斜め上へ 18.9° 跳ね上がる枝管(model202611 の第 4 の valve4_knuckle.twisted_knuckle と同じ作りで、上げ量を緩めた。2026-12-24 ユーザー指示)。
  ローターは k_rotor4(通路の向きを上下の階で 90° ずらす)。1 階の −X は第 1 の B♭ からの戻り(k_tubes の bb_u2)。ストッパーの穴の向きは第 1〜3 と同じまま(仮)。
- ベル: bell03。Z 軸まわりの回転は 15°(make_centerline.ASSEMBLY_ROT_Z)。
  曲げ内側の円の中心は BELL_CENTER、傾き(TILT_DEG)は model202611 と同じ値で仮。1番管は k_branch1。
- 管の継ぎ目の桂: k_ferrules。
- 第 1〜3 レバー(支持台・ホルダ・ローターまわり・連絡棒も): k_levers。第 4 レバーと第 4 の回転子まわり: k_lever4。
- 第 1〜3 抜差の支柱と第 2 の引手環: k_slide_fittings。
- ベルの補強板・支柱座と 1番管への支柱・小指掛け、吹込管の補強管・吹込桂・補強座・ベルとの支柱: k_fittings。
- マウスピース: k_mouthpiece。
- 管どうしの支柱: k_braces。吹込管と bb_u2 の水抜き: k_water_key。
- 1番管・F 管 1・2・主管補助管・吹込管の芯線は、解いた値を solved/ から読む(k_solved。解き直しは tools/resolve.py)。
- 管体組立の管: 主管抜差・F 管抜差は k_slides、吹込管は k_mouthpipe、主管補助管と F 管 1・2 は k_body(芯線は k_route で解く)。

    uv run python cad/model_k/ocp/model_k.py           # 植込組立と管体組立
    uv run python cad/model_k/ocp/model_k.py --f       # 第 4 レバーを押し切った F 管の状態で(既定は基本姿勢 = B♭ 管の状態)
    uv run python cad/model_k/ocp/model_k.py --open-f  # 第 4 の連絡棒を反対側の腕につなぐ(静止が F 管)。押し切りは --press4 も付ける
    uv run python cad/model_k/ocp/model_k.py --f3-pull # F 第 3 抜差を抜き取った位置で(--f3-pull=30 で 30 抜いた位置)。--bb3-pull、--bb1-pull なども同じ
    uv run python cad/model_k/ocp/model_k.py --valves  # 植込まわりだけ
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (ROOT / "src", ROOT / "cad/valves/ocp", ROOT / "cad/bell03/tools", ROOT / "cad/bell03/ocp", ROOT / "cad/tubes/ocp", ROOT / "cad/bellscrew/ocp", HERE):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from shape_cache import memo, part  # noqa: E402

V4_ANGLES = (0.0, 180.0, 270.0)  # 第 4 の孔の向き(ワールド、2 階とも)。止めるのは 90°
V4_X, V4_Y = -70.0, 10.0  # 第 4 の軸。±X の枝管の y が、第 3 の 45° 枝管の出口の y(10)にそろう
V4_TUBE_END = 17.5  # ±X のまっすぐな管の端面の、軸からの距離(第 1〜3 の枝管の出口と同じ)
V4_UP, V4_UP_D1 = 45.0, 16.0  # 2 階の −Y の枝管が +Z 側へ曲がる角度と、軸から角まで(曲がった部分がケースの胴 R 13 にかからない長さ)
V4_BELL_BEND = 48.0  # 1 階の −Y の枝管の折れ角。孔の軸まわりに ψ(cosψ = cot48°、25.8°)ひねり、XY 投影をちょうど 45° 曲がった (−1, −1) に合わせる。
# 出口は 18.9° 上向き(2026-12-24 ユーザー指示「上げ量を緩和」。前は model202611 と同じ 52°・29.5° 上向き)。まっすぐ伸ばした 1番管が、上の bb_u2 と
# 下の F 第 3 の頭管の間を抜ける角度: 47.5° で bb_u2 2.3・頭管 −0.5、48° で 0.8・0.6、48.5° で −0.5・1.6
V4_BELL_PULL = math.sqrt(2)  # 同じ枝管を孔の軸に沿って外へ抜く量(曲げの内側がケースの胴にかからない。model202611 の値)
FLOORS = {"F1": 17.0, "F2": 34.0}  # 階の Z(1 階 = F 管、2 階 = B♭ 管)
BELL_CENTER = (5.0, -50.0, 48.0)  # ベルの曲げ内側の円の中心。Y は −60 → −50(2026-12-23 ユーザー指示)。X・Z は仮で model202611 と同じ


@memo("k_bell_matrix")
def bell_matrix():
    """ベルの、設計の座標 → ワールドの 4×4 行列(list)。"""
    import bell_place as BP

    x, b, c = BELL_CENTER
    m, _, _ = BP.tilt_about_top_tangent(BP.placed_manual(b, c, x)[2], BP.TILT_DEG)
    return m.tolist()


@part("k_bellscrew")
def bellscrew():
    """ベルスクリュー(cad/bellscrew の外形だけ)をベルと同じ姿勢で置く。"""
    import bell_place as BP
    import bellscrew_thread as BT
    import numpy as np

    return BP.apply(BT.build(detail=False)[0], np.array(bell_matrix()))


def bell():
    """[(名前, 形)]: ベル、ベルスクリュー、1番管、1番管と第 4 の継ぎ目の桂。"""
    import bell_place as BP
    import k_branch1 as B1
    import numpy as np
    from shape_cache import cached

    info = cached("bell03_walls", BP.WALL, ROOT / "cad/bell03/ocp/bell03_surface.py", BP.build_bell)
    return [("bell03_bell_wall", BP.apply(info["bell"], np.array(bell_matrix()))), ("bellscrew", bellscrew()), ("branch1_wall", B1.branch1()), ("branch1_ferrule", B1.end_ferrule())]


@part("k_valve4")
def valve4():
    """{名前: 形}: 第 4 のケースと、枝管 6 本(±X はまっすぐ、−Y は 2 階が +Z 側へ、1 階が (−1, −1) へ曲がる枝管)。"""
    import bore_cut
    from build123d import Plane, Pos, Rot
    from knuckle import S_START, knuckle, straight_tube
    from valve_case import valve_case
    from valve_row import Z_TOP

    # ケースは反転して置く(valve_row と同じ): ワールドの角度 φ・高さ z はケースの 180° − φ・47 − z
    case = valve_case(openings={Z_TOP - z: [(180.0 - a) % 360.0 for a in V4_ANGLES] for z in FLOORS.values()})
    out = {"valve4_case": Pos(V4_X, V4_Y, Z_TOP) * Rot(0, 180, 0) * case}
    for f, z in FLOORS.items():
        for a in V4_ANGLES:
            if a != 270.0:
                name, tube = f"valve4_tube_{f}_{a:.0f}", Pos(V4_X, 0, z) * Rot(0, 0, a) * straight_tube(S_START, V4_TUBE_END)
            elif f == "F2":  # 局所の +X → −Y、+Y(曲がる側)→ +Z
                name = f"valve4_knuckle_F2_270_{V4_UP:.0f}deg_up"
                tube = Plane(origin=(V4_X, 0, z), x_dir=(0, -1, 0), z_dir=(-1, 0, 0)) * knuckle(V4_UP, d1=V4_UP_D1)
            else:
                name = "valve4_knuckle_F1_270_bell"
                psi = math.degrees(math.acos(1 / math.tan(math.radians(V4_BELL_BEND))))
                tube = Pos(V4_X, 0, z) * Rot(0, 0, 270) * (Pos(V4_BELL_PULL, 0, 0) * Rot(psi, 0, 0) * knuckle(V4_BELL_BEND)).mirror(Plane.XZ)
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

    x = V4_X + V4_TUBE_END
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


V4_ROTOR_BASE = 90.0  # 基本姿勢: k_rotor4 の向き(F 管の状態)から反時計回り(+Z から見て)に 90° = B♭ 管の状態(2026-12-23 ユーザー指示)


def rotor4(angle=0.0):
    """[(名前, 形)]: 第 4 ローター。既定は基本姿勢(B♭ 管)。angle: そこから回す角度(−90 で F 管)。"""
    from build123d import Pos, Rot
    from k_rotor4 import rotor4 as make

    return [("valve4_rotor", Pos(V4_X, V4_Y, 0) * Rot(0, 0, V4_ROTOR_BASE + angle) * make())]


def v4_y_exit(floor):
    """第 4 の −Y の枝管の出口: (端面の中心, 外向きの軸)。floor: "F1"(1番管へ、(−1, −1) の斜め上向き)/ "F2"(吹込管の側、+Z 側へ持ち上がる)。"""
    from knuckle import D1, L2

    if floor == "F2":
        t, d1 = math.radians(V4_UP), V4_UP_D1
        d = (0.0, -math.cos(t), math.sin(t))
    else:
        t, d1 = math.radians(V4_BELL_BEND), D1 + V4_BELL_PULL
        d = (-math.cos(t), -math.cos(t), math.sqrt(1 - 2 * math.cos(t) ** 2))  # sinθ·cosψ = cosθ なので、X と Y が等しい
    return (V4_X + L2 * d[0], V4_Y - d1 + L2 * d[1], FLOORS[floor] + L2 * d[2]), d


BB3_INNER_SHORT = 10.0  # B♭ 第 3 の中管を短くする量。その長さのムダ管(中管と同じ径)を外管の奥に入れる(model_a103 と同じ。2026-12-24 ユーザー指示)


@part("k_bb3_slide")
def bb3_slide():
    """{名前: 形}: B♭ 第 3 抜差。外管・桂は model202611 の形で、抜かずに奥まで差し込んだ位置(継ぎ目 y = −86.5)に置く。
    中管は 10 短く、ムダ管 10 を外管の奥(枝管の端面に突き当て)に入れる。頭管は 1番管に当たらない形に引き直した b3bow_slide。"""
    import bb_slide as S
    import b3bow_slide
    import valve3_bb3_slide as B3
    from build123d import Pos, Rot
    from inner_tube import inner_tube

    parts, info = B3.build()[:2]
    y = b3bow_slide.Y_JOINT
    out = {n: sh if n.startswith("outer") else Pos(0, y - info["y_b"], 0) * sh for n, sh in parts.items() if n != "bow" and not n.startswith("inner")}
    for n, x in (("L", -35 - S.PITCH / 2), ("R", -35 + S.PITCH / 2)):
        out[f"inner_tube_{n}"] = Pos(x, y, S.Z_B) * Rot(-90, 0, 0) * inner_tube(B3.L_TUBE - BB3_INNER_SHORT)
        out[f"dummy_tube_{n}"] = Pos(x, S.Y_STUB - BB3_INNER_SHORT, S.Z_B) * Rot(-90, 0, 0) * inner_tube(BB3_INNER_SHORT)
    return {**out, "bow": b3bow_slide.bow()}


@part("k_f3_slide")
def f3_slide():
    """{名前: 形}: F 第 3 抜差(2026-12-24 ユーザー指示)。外管・中管・桂は model202611 の形を、抜かずに奥まで差し込んだ位置
    (外管のほかを抜き量 d = 9.986 だけ +Y へ)に置く。頭管は、1番管の下を通る形に解き直した f3bow_slide(芯線の長さは model202611 と同じ)。"""
    import f3bow_slide
    import valve3_f3_slide as F3
    from build123d import Pos

    parts, _, cfg = F3.build()
    out = {n: sh if n.startswith("outer") else Pos(0, cfg["d"], 0) * sh for n, sh in parts.items() if n != "bow"}
    return {**out, "bow": f3bow_slide.bow()}


@part("k_slides12")
def slides12():
    """{抜差: {名前: 形}}: 第 1・第 2 の B♭・F 抜差。形は model202611 のまま、抜かずに奥まで差し込んだ位置(外管のほかを抜き量だけ +Y へ。第 3 と同じ)。"""
    import valve1_bb1_slide as B1
    import valve1_f1_slide as F1
    import valve2_bb2_slide as B2
    import valve2_f2_slide as F2
    from build123d import Pos

    b1, b2, f1 = B1.build(), B2.build(), F1.build()
    d = {"bb1": (b1[0], b1[4]), "bb2": (b2[0], B2.D_TUNED), "f1": (f1[0], f1[2]["d"]), "f2": (F2.build()[0], F2.D_NOMINAL)}
    return {k: {n: sh if n.startswith("outer") else Pos(0, y, 0) * sh for n, sh in parts.items()} for k, (parts, y) in d.items()}


PULL_OUT_12 = {"bb1": 72.0, "f1": 72.0, "bb2": 44.0, "f2": 44.0}  # 抜き取る量(中管の先端が外管の端から 10 離れるまで)

F3_PULL_OUT = 72.0  # 奥まで差し込んだ位置から、中管の先端が外管の端から 10 離れるまで(y −18.5 → −90.5。外管の端は −80.5)


BB3_PULL_OUT = F3_PULL_OUT - BB3_INNER_SHORT  # B♭ 第 3 は中管が短い分だけ少なくてよい


def pull(name, full):
    """--f3-pull[=量]・--bb3-pull[=量]: 抜差を抜いて表示する量(外管とムダ管のほかを −Y へ)。量を省くと抜き取った位置(full)。"""
    a = [v for v in sys.argv if v.startswith(f"--{name}-pull")]
    return 0.0 if not a else float(a[0].partition("=")[2] or full)


def tubes():
    """[(名前, 形)]: 植込まわりの管と、第 1〜3 抜差(支柱・引手環も)。"""
    import k_slide_fittings as SF
    import k_tubes as T
    from build123d import Pos

    out = [("bb_u1", T.bb_u1()), ("bb_s1", T.bb_s1()), ("bb_u2", T.bb_u2())]
    for name, parts, full in (("bb3", bb3_slide(), BB3_PULL_OUT), ("f3", f3_slide(), F3_PULL_OUT), *((k, v, PULL_OUT_12[k]) for k, v in slides12().items())):
        d = pull(name, full)
        out += [(f"{name}_{n}", sh if n.startswith(("outer", "dummy")) else Pos(0, -d, 0) * sh) for n, sh in parts.items()]
        out += [(n if n.startswith("brace") else f"{name}_{n}", Pos(0, -d, 0) * sh) for n, sh in SF.moving(name)]
    return out + SF.fixed()


def main():
    from ocp_vscode import Camera

    from claude_cad.viewer import show

    import k_body
    import k_braces
    import k_ferrules as KF
    import k_fittings
    import k_lever4
    import k_levers
    import k_mouthpiece
    import k_mouthpipe
    import k_water_key

    open_f, press4 = "--open-f" in sys.argv, 1.0 if {"--f", "--press4"} & set(sys.argv) else 0.0
    items = valves() + rotor4(k_lever4.rotor_angle(press4, open_f)) + tubes() + list(KF.valve_ferrules().items()) + k_levers.parts() + k_lever4.parts(press4, open_f)
    if "--valves" not in sys.argv:
        items += bell() + k_body.body() + [("mouthpipe", k_mouthpipe.mouthpipe()), *KF.body_ferrules().items(), *KF.bell_ferrule().items()]
        shapes = dict(items)
        items += k_fittings.parts(shapes) + k_braces.parts(shapes)
        keys = k_water_key.parts(shapes)  # 孔をあけた吹込管・bb_u2 を含む
        items = [(n, keys.pop(n, v)) for n, v in items] + list(keys.items()) + k_mouthpiece.mouthpiece()
    show(*[s for _, s in items], names=[n for n, _ in items],
         colors=["#4080d0" if n.endswith("_rotor") else "#c8c8d0" if "ferrule" in n else "#d8b860" for n, _ in items],
         reset_camera=Camera.KEEP)


if __name__ == "__main__":  # モジュール名をそろえる(shape_cache の依存の名前が変わらないように)
    import model_k

    model_k.main()
