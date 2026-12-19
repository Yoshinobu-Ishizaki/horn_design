"""model_a103 の第 4 植込(F/B♭ の切り替え)とローター。Gebr. Alexander の Model 103 の構造を学ぶためのモデル(2026-12-13〜)。

Model 103 の切り替えバルブ(1909 年の特許)の特徴: ローターを 1 階層で使い、6 本の枝管がすべて同じ高さで入る。回転角は 60°
(第 1〜3 は 2 階建て・8 本・90°)。

座標: ケースとローターの軸が Z。枝管の口の平面が z = 0。蓋(開口)の側が +Z、レバー側の軸(ネック)が -Z。

- 枝管の口(PORTS): 60° おき、z = 0、内径 12.0 / 外径 12.8。共通の入口(吹込管)と共通の出口(ベル)は 180° 対向
  (2026-12-13 ユーザー指示)。それぞれの両隣に、迂回路(B♭ 管・F 管)への出口と、迂回路からの入口:
  B♭ 入口(第 3 の B♭ へ)30°、吹込管 90°、F 入口(第 1 の F へ)150°、B♭ 出口(第 1 の B♭ から)210°、ベル 270°、F 出口(第 3 の F から)330°。
  息は Geyer 式に B♭ は 3→2→1、F は 1→2→3 と流れる(diefesbrass の解説)。
- 通路: ローターの中に 2 本(2026-12-13 ユーザー指示。それまでは 3 本で、使わない側の管も輪につないでいた)。
  通路 A は吹込管と、その隣の B♭ 入口 / F 入口を、通路 B はベルと、その隣の B♭ 出口 / F 出口をつなぎ、60° 回すと切り替わる:
  B♭ の位置(回転 0°): 吹込管–B♭ 入口、B♭ 出口–ベル。F の位置(+60°): 吹込管–F 入口、ベル–F 出口。
  形は第 1〜3 のローター(cad/rotor/ocp/rotor.py)と同じ作り方: 口から中心へ向かう 2 本の直線を、二等分線に垂直な直線(弦)でつなぐ
  (角はとがったまま、Transition.RIGHT)。弦の芯線はローターの外面から PASS_DEPTH = 5 の所(中心から PASS_H = R_P − 5 = 9)を通る
  (2026-12-13 ユーザー指示。それまでは半径 7 の円弧)。通路の半径 5.5 > 5 なので、弦の部分はローターの外面を 0.5 突き抜ける:
  エンドミルで削るには、正面(二等分線の向き)から見て孔が外面に出ていないとならない。内径 PASS_D = 11(⌀12 より細くてよい、ユーザー指示)。
  2 本は向かい合い、中心の肉は 2·(PASS_H − PASS_D/2) = 7。
- 大きさ: 6 本の管(外径 12.8)が 60° おきに中心へ向かうので、隣の管どうしは中心から 12.8 の所まで交わる。
  ケースの内面の半径 R_P = 14(z = 0、ローターの直径 28)で、隣の管の間の肉はケースの内面で 1.2。
  (経緯: 3.7 倍で ⌀46 → 写真の比 1.38 倍で ⌀38.6 → 2026-12-13「まだ大きい」で、通路 2 本・管の間の肉で決まる最小に近い今の大きさ)
- ローター: ケースの内面のテーパ(TAPER_DEG、model202611 と同じ 1.73°、+Z へ太くなる)に沿う円錐台。z = Z0 = -9 〜 Z1 = 9。
  レバー側(-Z)の軸はネックの穴に沿うテーパ、蓋の側(+Z)は短い軸。
- ケース: 外径 2·R_OUT = 32(肉 2。2026-12-13 ユーザー指示)。ネック・フランジ・内側のボス・上端のねじの段は model202611 の
  valve_case と同じ作り方。
- 蓋: 外径 CAP_OD = 34(ケースの外径 + 2、model202611 と同じ)。ねじは仮想の円筒面。外側に、ローターの軸を逃がすボス
  (⌀13、高さ 4.5、角 R3)と穴(⌀11、深さ 5)。形は model202611 の蓋(cad/rotor/ocp/valve_cap.py)と同じ。

    uv run python cad/model_a103/ocp/valve4.py          # B♭ の位置
    uv run python cad/model_a103/ocp/valve4.py --pos F  # F の位置(ローターを +60°)
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

TAPER_DEG = 1.73
R_P = 14.0  # 口の平面(z = 0)での、ケースの内面(= ローターの外面)の半径(17 → 20 → 16.5 → 14、2026-12-13: 隣の管の間の肉 1.2)
R_OUT = 16.0  # ケースの胴の外半径(18.8 → 22 → 18.3 → 15.6 → 16、2026-12-13 ユーザー指示: 外径 32。肉 2)
THREAD_STEP = 0.35  # 上端のねじの段(半径を減らす量)
Z0, Z1 = -9.0, 9.0  # ローターの端面(±12 → ±9、2026-12-13)
Z_TOP = Z1 + 5.0  # ケースの上端(開口)
Z_BOSS = Z0  # 内側の底のボスの上面(ローターの -Z の端面が当たる)
Z_BORE_END = Z_BOSS - 1.5  # 内面のテーパの下端
R_BOSS = 5.5  # ボス・ネックの外半径
R_FLANGE = R_OUT + 1.7  # フランジ
R_NECK_HOLE = 3.75  # ネックの穴の半径(ボスの上面で)
NECK_LEN = 7.5  # フランジの下面からネック(-Z 側のボス)の端まで。10.5 → 7.5(2026-12-18 ユーザー指示: V1 などのケース(cad/valves/ocp/valve_case.py、z −3.5 〜 −11)と同じ)

PORT_OD, PORT_ID = 12.8, 12.0
PORTS = {"bb_in": 30.0, "mouthpipe": 90.0, "f_in": 150.0, "bb_out": 210.0, "bell": 270.0, "f_out": 330.0}  # 吹込管とベルが 180° 対向
PAIRS_BB = (("bb_in", "mouthpipe"), ("bb_out", "bell"))  # 回転 0° のときに通路でつながる口(通路 2 本)
ROT_F = 60.0  # F の位置の回転角

RELIEF_OD, RELIEF_ID = 26.0, 11.0  # ローター本体の両端面の同心円の溝(深さは cad/rotor の RELIEF_DEPTH と同じ)
PASS_D = 11.0  # 通路の内径
PASS_DEPTH = 5.0  # 弦の芯線の、ローターの外面(z = 0)からの深さ(2026-12-13。それまでは半径 7 の円弧)
PASS_H = R_P - PASS_DEPTH  # 弦の芯線の、中心からの距離(9)
STUB_LEN = 4.5  # 表示用の枝管の、ケースの外面(R_OUT)から先の長さ(14 → 4 → 4.5、2026-12-13: 桂を 4 差し込み、桂の端面とケースの間に 0.5。いちばん短いのは上下 z = ±6.4 の線)

SHAFT_LEN = 22.5  # レバー側の軸: ボスの上面(ローターの端面)から先の長さ
NOTCH_DIST, NOTCH_LEN = 2.5, 10.0  # レバー側の軸のかまぼこ型の切り欠き(2026-12-18 ユーザー指示): 平らな面の中心からの距離、軸の先端からの長さ
REVOLVER_OVER = 3.0  # 回転子が軸の先端より外へ出る長さ(202611: 先端 68.5、回転子の端 69 の 0.5 → 2.5: 2026-12-18 ユーザー指示「回転子の高さを2mm増やします」→ 同日「あと0.5足します」で 3.0)
REVOLVER_FOOT_EXTRA = 0.0  # 足の長さを 202611(FOOT_L 7)より長くする量(2026-12-18「足の長さも同じく増やします」で 2 → 12-19「回転子のφ4の長さは7mmにします」で 0、足は 7)
REVOLVER_CBORE_D, REVOLVER_CBORE_DEPTH = 8.0, 2.5  # 中央の円筒の、軸の先端の側の端面からのザグリ(同日。深さ 2 → 2.5)
NOTCH_DIR = 180.0  # かまぼこの円弧の向き(単品の座標、回転 0° で +X からの角度)。組立(V4_ROT 150°)で +X から −30°(valve_layout.V4_NOTCH_DIR_WORLD)
SHAFT2_L, SHAFT2_D_MIN = 11.0, 6.8  # 蓋の側の軸: 長さ(先端 z 20。蓋のボスの穴に入る。一時 6 にしたが、蓋にボスを付けて 11 に戻した 2026-12-13)、先端の径

CAP_OD = 34.0  # 38.6 → 46 → 38.6 → 33.2 → 34(2026-12-13。ケースの外径 + 2)
CAP_DISC_T = 2.0
CAP_BOSS_D, CAP_BOSS_H, CAP_BOSS_FILLET = 13.0, 4.5, 3.0  # 蓋の外側のボス(軸を逃がす): 径、円板の外面からの高さ、角の R(model202611 の蓋と同じ)
CAP_HOLE_D, CAP_HOLE_DEPTH = 11.0, 5.0  # ボスの穴: 径、円板の裏からの深さ(軸の先端 z 20 との隙間 0.5)


def tan_t() -> float:
    return math.tan(math.radians(TAPER_DEG))


def bore_r(z: float) -> float:
    """z でのケースの内面(= ローターの外面)の半径。+Z へ太くなる。"""
    return R_P + z * tan_t()


def u(deg: float):
    a = math.radians(deg)
    return math.cos(a), math.sin(a)


def case():
    from build123d import Align, Axis, BuildLine, BuildSketch, Cylinder, Line, Plane, Rot, make_face, revolve

    t = tan_t()
    z_fl0 = Z_BORE_END - 3.0  # フランジの下面
    z_fl1 = Z_BORE_END - 0.5  # フランジの上面
    z_neck = z_fl0 - NECK_LEN
    r_neck_top = R_NECK_HOLE + (Z_BOSS - Z_BOSS) * t
    pts = [
        (R_BOSS, z_neck),
        (R_BOSS, z_fl0),
        (R_FLANGE, z_fl0),
        (R_FLANGE, z_fl1),
        (R_OUT, z_fl1),
        (R_OUT, Z_TOP - 4.5),
        (R_OUT - THREAD_STEP, Z_TOP - 4.5),
        (R_OUT - THREAD_STEP, Z_TOP),
        (bore_r(Z_TOP), Z_TOP),
        (bore_r(Z_BORE_END), Z_BORE_END),
        (R_BOSS, Z_BORE_END),
        (R_BOSS, Z_BOSS),
        (r_neck_top, Z_BOSS),
        (R_NECK_HOLE - (Z_BOSS - z_neck) * t, z_neck),
    ]
    with BuildSketch(Plane.XZ) as sk:
        with BuildLine():
            for a, b in zip(pts, pts[1:] + pts[:1]):
                Line(a, b)
        make_face()
    body = revolve(sk.sketch, Axis.Z)
    for ang in PORTS.values():
        body = body - Rot(0, 0, ang) * Rot(0, 90, 0) * Cylinder(PORT_OD / 2, R_OUT + 5, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return body, z_neck


def passage_points(beta: float, r_end: float):
    """二等分線の向き beta の通路の芯線の点(口の外 r_end → 弦の両端 → 隣の口の外 r_end)。弦は二等分線に垂直で、中心から PASS_H。"""
    a1, a2 = beta - 30.0, beta + 30.0
    rc = PASS_H / math.cos(math.radians(30.0))  # 口の向きの線と弦の交点の、中心からの距離
    return [tuple(r * c for c in u(a)) + (0.0,) for r, a in ((r_end, a1), (rc, a1), (rc, a2), (r_end, a2))]


def passage_betas(rot: float = 0.0) -> list[float]:
    return [(PORTS[a] + PORTS[b]) / 2 + (180.0 if abs(PORTS[a] - PORTS[b]) > 180 else 0.0) + rot for a, b in PAIRS_BB]


def passages(rot: float = 0.0):
    """通路の孔: 直径 PASS_D の球が芯線(折れ線)に沿って動いた軌跡(2026-12-19 ユーザー指示: 折れる所の曲がりの外側は球面の一部)。
    = 区間ごとの円筒と、折れる点の球の和(それまでは円の掃引 Transition.RIGHT で、円筒と円筒の境界で折れていた)。"""
    import numpy as np
    from build123d import Align, Cylinder, Location, Plane, Pos, Sphere

    out = []
    for beta in passage_betas(rot):
        pts = [np.array(q) for q in passage_points(beta, R_P + 3.0)]
        hole = None
        for a, b in zip(pts[:-1], pts[1:]):
            d = b - a
            c = Location(Plane(origin=tuple(a), z_dir=tuple(d / np.linalg.norm(d)))) * Cylinder(PASS_D / 2, float(np.linalg.norm(d)), align=(Align.CENTER, Align.CENTER, Align.MIN))
            hole = c if hole is None else hole + c
        for q in pts[1:-1]:
            hole = hole + Pos(*q) * Sphere(PASS_D / 2)
        out.append(hole.solids()[0] if len(hole.solids()) == 1 else hole)
    return out


def rotor(rot: float = 0.0, notch_dir: float | None = None):
    """notch_dir: レバー側の軸の切り欠きの、円弧の向き(単品の座標、回転 0° で)。既定は NOTCH_DIR。ローターと一緒に rot だけ回る。"""
    from build123d import Align, Box, Cone, Pos, Rot

    al = (Align.CENTER, Align.CENTER, Align.MIN)
    t = tan_t()
    body = Pos(0, 0, Z0) * Cone(bore_r(Z0), bore_r(Z1), Z1 - Z0, align=al)
    r_root = R_NECK_HOLE
    body = body + Pos(0, 0, Z0 - SHAFT_LEN) * Cone(r_root - SHAFT_LEN * t, r_root, SHAFT_LEN, align=al)  # レバー側の軸
    rb = SHAFT2_D_MIN / 2
    body = body + Pos(0, 0, Z1) * Cone(rb + SHAFT2_L * t, rb, SHAFT2_L, align=al)  # 蓋の側の軸
    # レバー側の軸のかまぼこ型の切り欠き(2026-12-18): 円弧の向きと反対の側を、中心から NOTCH_DIST の平面の外側で、先端から NOTCH_LEN の範囲を切り落とす
    a = (NOTCH_DIR if notch_dir is None else notch_dir) + rot
    w = 2 * R_NECK_HOLE + 2
    z_tip = Z0 - SHAFT_LEN
    # さらに直交方向の二面(円弧の向きから ±90° を法線とする両側、同じ距離・長さ。2026-12-18 ユーザー指示。第 1〜3 の軸の 3 面のカットと同じ作り)
    for da in (180.0, 90.0, -90.0):
        body = body - Pos(0, 0, z_tip - 1) * Rot(0, 0, a + da) * Pos(NOTCH_DIST + w / 2, 0, 0) * Box(w, 2 * w, NOTCH_LEN + 1, align=(Align.CENTER, Align.CENTER, Align.MIN))
    for p in passages(rot):
        body = body - p
    # 両端面の同心円の溝(肉の逃し、2026-12-19 ユーザー指示「ローター1-3と同様に同心円の溝を掘る。φ26/φ11。深さはrotor1-3と同じ」)
    import sys
    from pathlib import Path

    from build123d import Cylinder

    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "cad/rotor/ocp"))
    import rotor as RO

    dep = RO.RELIEF_DEPTH
    ring = Cylinder(RELIEF_OD / 2, dep, align=al) - Cylinder(RELIEF_ID / 2, dep, align=al)
    body = body - Pos(0, 0, Z0) * ring - Pos(0, 0, Z1 - dep) * ring
    return body.solids()[0] if len(body.solids()) == 1 else body


def revolver(rot: float = 0.0, notch_dir: float | None = None):
    """第 4 の回転子(2026-12-18 ユーザー指示「第4の回転子を組み込む」)。形は model202611 の第 4 の回転子(cad/rotor/ocp/revolver.py の
    revolver(opposite=True))と同じ寸法: 中央の円筒 ⌀OD 11、腕の先の円筒 ⌀6(軸から 9)とブリッジ(幅 6)を円弧の向きとその反対に、
    足(⌀4、長さ 7)は円弧の向きの腕の下で軸から 10、腕の先の円筒は外側の面を 0.5 高く(ボス)。
    向きは -Z 側の軸に合わせて 202611(+Z 側の軸)を Z で反転: 回転子は切り欠きの範囲(先端から NOTCH_LEN)と先端の外 0.5、
    足はローターの側(+Z)へ、ボスは先端の側(-Z)へ。腕は切り欠きの円弧(丸い部分)の向き(202611 と同じ関係)。
    中の穴はローターの軸と同じ形(テーパを先端の外へ延長、3 面のカットも同じ面)。ローターと一緒に rot だけ回る。"""
    from build123d import Align, Box, Cone, Cylinder, Pos, Rot

    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "cad/rotor/ocp"))
    import revolver as RV

    a = (NOTCH_DIR if notch_dir is None else notch_dir) + rot
    t = tan_t()
    z_tip = Z0 - SHAFT_LEN
    z_lo, z_hi = z_tip - REVOLVER_OVER, z_tip + NOTCH_LEN
    h = z_hi - z_lo
    al = (Align.CENTER, Align.CENTER, Align.MIN)
    out = Pos(0, 0, z_lo) * Cylinder(RV.OD / 2, h, align=al)
    for da in (0.0, 180.0):
        out = out + Pos(0, 0, z_lo) * Rot(0, 0, a + da) * Box(RV.PIN_DIST, RV.BRIDGE_W, h, align=(Align.MIN, Align.CENTER, Align.MIN))
        out = out + Pos(0, 0, z_lo - RV.PIN_RAISE) * Rot(0, 0, a + da) * Pos(RV.PIN_DIST, 0, 0) * Cylinder(RV.PIN_R, h + RV.PIN_RAISE, align=al)
    # 中の穴: 軸のテーパを先端の外へ延ばした円錐から、軸の 3 面のカットを除いた形
    r_root = R_NECK_HOLE
    r_at = lambda z: r_root - (Z0 - z) * t  # noqa: E731
    hole = Pos(0, 0, z_lo - 2) * Cone(r_at(z_lo - 2), r_at(z_hi + 2), z_hi - z_lo + 4, align=al)
    w = 2 * R_NECK_HOLE + 2
    for da in (180.0, 90.0, -90.0):
        hole = hole - Pos(0, 0, z_lo - 3) * Rot(0, 0, a + da) * Pos(NOTCH_DIST + w / 2, 0, 0) * Box(w, 2 * w, h + 6, align=al)
    out = out - hole
    out = out - Pos(0, 0, z_lo - 1) * Cylinder(REVOLVER_CBORE_D / 2, REVOLVER_CBORE_DEPTH + 1, align=al)  # ザグリ(先端の側の端面から)
    out = out + Pos(0, 0, z_hi) * Rot(0, 0, a) * Pos(RV.FOOT_DIST, 0, 0) * Cylinder(RV.FOOT_D / 2, RV.FOOT_L + REVOLVER_FOOT_EXTRA, align=al)  # 足(+Z、ローターの側へ)
    return out.solids()[0] if len(out.solids()) == 1 else out


def stopper4(notch_dir: float | None = None):
    """第 4 専用のストッパー(60° 用、2026-12-19 ユーザー指示「V4にストッパを追加。60度用の専用第4ストッパです」)。単品の座標、ローターと一緒には回らない。
    model202611 のストッパー(cad/rotor/ocp/stopper.py・stopper_rubber.py: ゴム ⌀5 × 6、ホルダーの筒 ⌀6.5・足の側の V 字のカット 150°、
    2 つをつなぐ C 型の部分(厚さ 2、ゴムの中心の円に内外で接する)、⌀3.5 の穴 2 つ)を、回転 90° → ROT_F(60°)に合わせて作り直したもの:
    - 足(⌀4、軸から FOOT_DIST 10)は回転 0° で切り欠きの円弧の向き、ROT_F で +60°。その二等分の向きを基準に、ゴムの中心は ±(30° + 28.96°)
      (足に接する: 中心どうし 2 + 2.5)。−側のゴムが回転 0°(B♭)、+側が ROT_F(F)の止め。
    - C 型の部分は足の動く範囲と反対の側を回る。穴は二等分の向きから ±135°、軸から 9(202611 と同じ関係)。
    - 高さ: ケースのフランジの下面(z_fl0)に載せ、−Z へゴムの高さ 6(202611 と同じ関係を上下反転)。C 型の部分はフランジの面から −Z へ 2。
    返り値: {名前: 形}(stopper_rubber_1(B♭ の止め)、stopper_rubber_2(F の止め)、stopper)。"""
    from build123d import Align, Cylinder, Polygon, Pos, Rot, extrude

    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "cad/rotor/ocp"))
    import revolver as RV
    import stopper as ST
    import stopper_rubber as SR

    bis = (NOTCH_DIR if notch_dir is None else notch_dir) + ROT_F / 2  # 足の動く範囲の二等分の向き(単品)
    half = ROT_F / 2
    r = RV.FOOT_DIST
    ang = half + math.degrees(2 * math.asin((RV.FOOT_D / 2 + SR.D / 2) / (2 * r)))
    z_fl0 = Z_BORE_END - 3.0  # フランジの下面
    z_r = z_fl0 - SR.H
    al = (Align.CENTER, Align.CENTER, Align.MIN)
    P = lambda a: (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))  # noqa: E731
    rub = {}
    hold = None
    for name, sg in (("stopper_rubber_1", -1), ("stopper_rubber_2", 1)):
        cx, cy = P(sg * ang)
        fx, fy = P(sg * half)  # 止まったときの足の中心
        rb = Pos(cx, cy, z_r) * Cylinder(SR.D / 2, SR.H, align=al)
        a = math.atan2(fy - cy, fx - cx)
        h, L = math.radians(ST.V_ANGLE / 2), 20.0
        v = Pos(0, 0, z_r - 1) * extrude(Polygon((cx, cy), (cx + L * math.cos(a - h), cy + L * math.sin(a - h)),
                                                  (cx + L * math.cos(a + h), cy + L * math.sin(a + h)), align=None), SR.H + 2)
        tube = Pos(cx, cy, z_r) * Cylinder(ST.OD / 2, SR.H, align=al) - rb - v
        hold = tube if hold is None else hold + tube
        rub[name] = rb
    ring = Pos(0, 0, z_fl0 - ST.C_T) * (Cylinder(r + ST.OD / 2, ST.C_T, align=al) - Cylinder(r - ST.OD / 2, ST.C_T, align=al))
    big = 3 * r
    wedge = Pos(0, 0, z_fl0 - ST.C_T - 1) * extrude(Polygon((0, 0), *[(big * math.cos(math.radians(t)), big * math.sin(math.radians(t)))
                                                                      for t in (-ang, -ang / 2, 0, ang / 2, ang)], align=None), ST.C_T + 2)
    hold = hold + (ring - wedge) - rub["stopper_rubber_1"] - rub["stopper_rubber_2"]
    for t in (135.0, -135.0):
        hold = hold - Pos(ST.HOLE_R * math.cos(math.radians(t)), ST.HOLE_R * math.sin(math.radians(t)), z_r - 1) * Cylinder(ST.HOLE_D / 2, SR.H + 2, align=al)
    hold = hold.solids()[0] if len(hold.solids()) == 1 else hold
    out = {k: Rot(0, 0, bis) * v for k, v in rub.items()}
    out["stopper"] = Rot(0, 0, bis) * hold
    return out


def cap():
    from build123d import Align, Axis, Cylinder, Pos, fillet

    al = (Align.CENTER, Align.CENTER, Align.MIN)
    r_th = R_OUT - THREAD_STEP
    z_a, z_b = Z_TOP - 4.0, Z_TOP + 1.5
    ring = Pos(0, 0, z_a) * (Cylinder(CAP_OD / 2, z_b - z_a, align=al) - Cylinder(r_th, z_b - z_a, align=al))
    disc = Pos(0, 0, z_b) * Cylinder(CAP_OD / 2 + 1.0, CAP_DISC_T, align=al)
    z_c = z_b + CAP_DISC_T  # 円板の外面
    boss = Pos(0, 0, z_c) * Cylinder(CAP_BOSS_D / 2, CAP_BOSS_H, align=al)
    boss = fillet(boss.edges().sort_by(Axis.Z)[-1], CAP_BOSS_FILLET)  # 先の外周の辺
    hole = Pos(0, 0, z_b) * Cylinder(CAP_HOLE_D / 2, CAP_HOLE_DEPTH, align=al)
    out = ring + disc + boss - hole
    return out.solids()[0] if len(out.solids()) == 1 else out


def inner_cap():
    """内ブタ(2026-12-19 ユーザー指示「V4に内ブタをつける。V1-3を参照。直径が違うだけ」): cad/rotor/ocp/inner_cap.py と同じ作りを、
    開口が +Z(Z_TOP)の向きに置く。ケースの開口の端面 Z_TOP からの深さで、V1〜3 の Z(開口の端面 0、内側 +)を読み替える。
    - 円板: Z_TOP〜Z_TOP + T(蓋の円板の下面 Z_TOP + 1.5 に接する)。外径はケースのねじの面(R_OUT − THREAD_STEP)の 0.15 内側(V1〜3 の 25 と R12.65 と同じ)。
    - 突起: 開口から PLUG_Z の深さまで、ケースの内面(テーパ)に接する円錐台。
    - 内側のボス(φ IN_BOSS_D): 突起の先からローターの端面 Z1 まで。外側のボス(φ BOSS_D): 円板の外面から開口の外へ −BOSS_Z(6)まで。
    - ローター(蓋の側の軸)と重なる部分を抜く。"""
    import sys
    from pathlib import Path

    from build123d import Align, Cone, Cylinder, Pos

    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "cad/rotor/ocp"))
    import inner_cap as IC

    al = (Align.CENTER, Align.CENTER, Align.MIN)
    od = 2 * (R_OUT - THREAD_STEP) - (2 * 12.65 - IC.OD)
    disc = Pos(0, 0, Z_TOP) * Cylinder(od / 2, IC.T, align=al)
    zp = Z_TOP - IC.PLUG_Z
    plug = Pos(0, 0, zp) * Cone(bore_r(zp), bore_r(Z_TOP), IC.PLUG_Z, align=al)
    boss = Pos(0, 0, Z_TOP + IC.T) * Cylinder(IC.BOSS_D / 2, -IC.BOSS_Z - IC.T, align=al)
    in_boss = Pos(0, 0, Z1) * Cylinder(IC.IN_BOSS_D / 2, zp - Z1, align=al)
    out = disc + plug + boss + in_boss - rotor(0.0)
    return out.solids()[0] if len(out.solids()) == 1 else out


def stubs():
    """表示用の枝管(口から半径方向のまっすぐな管)。名前 → 形。"""
    from build123d import Align, Cylinder, Plane

    out = {}
    s0, s1 = R_P + 0.6, R_OUT + STUB_LEN
    for name, ang in PORTS.items():
        d = u(ang) + (0.0,)
        pl = Plane(origin=tuple(s0 * c for c in d), z_dir=d)
        al = (Align.CENTER, Align.CENTER, Align.MIN)
        out[name] = pl * (Cylinder(PORT_OD / 2, s1 - s0, align=al) - Cylinder(PORT_ID / 2, s1 - s0, align=al))
    return out


KNUCKLE_BEND = 45.0  # 曲がった枝管の曲げ角
KNUCKLE_CORNER = 18.41  # 軸から角までの距離(22.9 → 18.41、2026-12-13 ユーザー指示: 曲げの内側の稜線がケースの外面に当たるまで差し込む。重なりが出始めるのが 18.401(二分法)、+0.01)


def bent_knuckle(port: str, toward_deg: float, up: bool = True, ferrule_l: float = 0.0, ferrule_insert: float = 4.0,
                 bend: float = KNUCKLE_BEND, corner: float = KNUCKLE_CORNER, l2: float | None = None):
    """口 port から出る、曲げ角 KNUCKLE_BEND の枝管(model202611 の knuckle と同じ形、外径 12.8 / 内径 12.0)。
    曲げの面を 1 本目の軸まわりにねじって、2 本目(管の入口・出口の軸)の水平成分が toward_deg(valve4 の座標、+X から反時計回り)を向くようにする。
    水平の向きを 1 本目から δ 回すには、ねじる角 φ が tan δ = tan(bend)·cos φ を満たす。up: 2 本目が +Z 側へ上がる。
    ferrule_l を与えると、枝管の代わりに、その先に差し込む桂(長さ ferrule_l、差し込み ferrule_insert)を返す。"""
    import sys
    from pathlib import Path

    from build123d import Rot

    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "cad/valves/ocp"))
    from knuckle import knuckle

    a = PORTS[port]
    delta = (toward_deg - a + 180.0) % 360.0 - 180.0
    turn = 1 if delta >= 0 else -1
    c = min(1.0, math.tan(math.radians(abs(delta))) / math.tan(math.radians(bend))) if bend < 90 else 0.0
    assert c <= 1.0, f"{port}: 水平に {delta:g}° 回すには曲げ角が足りない"
    phi = math.degrees(math.acos(c))
    twist = (phi if up else -phi) * turn
    from knuckle import L2 as L2_STD

    l2 = L2_STD if l2 is None else l2
    k = knuckle(bend, d1=corner, l2=l2, s_start=R_P + 0.6)
    if ferrule_l:  # 桂(cad/tubes の ferrule)を 2 本目の先に ferrule_insert 差し込む
        from build123d import Plane

        sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "cad/tubes/ocp"))
        from ferrule import ferrule
        u2 = (math.cos(math.radians(bend)), math.sin(math.radians(bend)), 0.0)
        o = tuple(corner * (i == 0) + (l2 - ferrule_insert) * c for i, c in enumerate(u2))
        k = Plane(origin=o, z_dir=u2) * ferrule(int(ferrule_l))
    if turn < 0:
        from build123d import Plane

        k = k.mirror(Plane.XZ)
    return Rot(0, 0, a) * Rot(twist, 0, 0) * k, phi


def check(rot: float) -> None:
    """通路どうしの肉と、つながっていない口とのすき間(ローターの外面の上)。"""
    from build123d import Align, Cone, Cylinder, Plane, Pos, Vector

    al = (Align.CENTER, Align.CENTER, Align.MIN)
    cone = Pos(0, 0, Z0) * Cone(bore_r(Z0), bore_r(Z1), Z1 - Z0, align=al)
    ps = [p & cone for p in passages(rot)]
    wall = min(ps[i].distance_to(ps[j]) for i in range(len(ps)) for j in range(i + 1, len(ps)))
    hits, seal = {}, []
    for n, a in PORTS.items():
        d = u(a) + (0.0,)
        hole = Plane(origin=tuple((R_P - 0.5) * c for c in d), z_dir=d) * Cylinder(PORT_ID / 2, R_OUT - R_P + 0.5, align=al)
        on = [i for i, p in enumerate(ps) if p.is_inside(Vector(*((R_P - 1.0) * c for c in d)))]
        hits.setdefault(tuple(on), []).append(n)
        seal += [p.distance_to(hole) for i, p in enumerate(ps) if i not in on]
    print(f"passages (rot {rot:g}): betas {[round(b, 3) for b in passage_betas(rot)]}; ports by passage {hits}; "
          f"wall between passages {wall:.3f}; min gap from a passage to a port it does not serve {min(seal):.3f}")


def main():
    from ocp_vscode import Camera

    from claude_cad.viewer import show

    ap = argparse.ArgumentParser()
    ap.add_argument("--pos", choices=("Bb", "F"), default="Bb")
    a = ap.parse_args()
    rot = ROT_F if a.pos == "F" else 0.0
    c, z_neck = case()
    r = rotor(rot)
    k = cap()
    st = stubs()
    check(rot)
    x = r & c
    print(f"case: valid {c.is_valid}, volume {c.volume:.2f}, z {z_neck:g}..{Z_TOP:g}, OD {2 * R_OUT:g}; "
          f"rotor: valid {r.is_valid}, solids {len(r.solids())}, D {2 * bore_r(Z0):.3f}..{2 * bore_r(Z1):.3f} (z {Z0:g}..{Z1:g}), "
          f"overlap with the case {x.volume if x is not None else 0:.2e}; cap OD {CAP_OD:g}; "
          f"rotor shaft tip z {Z1 + SHAFT2_L:g}, rotor to cap {r.distance_to(k):.3f}, overlap {(r & k).volume if (r & k) is not None else 0:.2e}")
    names = ["valve4_case", "valve4_rotor", "valve4_cap"] + [f"valve4_port_{n}" for n in st]
    shapes = [c, r, k] + list(st.values())
    colors = ["#c8a040", "#4080d0", "#c0c0c8"] + ["#d8b860"] * len(st)
    show(*shapes, names=names, colors=colors, reset_camera=Camera.KEEP)


if __name__ == "__main__":
    main()
