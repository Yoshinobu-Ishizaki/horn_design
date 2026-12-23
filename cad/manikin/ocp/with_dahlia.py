"""マネキンに Dahlia(model202611)を持たせて表示する(2026-12-20 ユーザー指示)。

ホルンは簡素化する: マウスピース、吹込管、第 1〜3 植込(ケース)、第 1〜3 レバー、ベル(ベル + 1番管)だけ。
形は `cad/model202611/render/export_meshes.py` が書き出したメッシュ(output/render/model202611/meshes/*.stl、管体組立の
ワールド座標)を読む。メッシュが古いときは、組立を表示し直してから export_meshes.py を実行し直す。

置き方:
- マウスピースのリム(太い端)を唇の少し前に置く。マウスピース・吹込管の軸(リム → 楽器)は +Y の向きで、X 方向から
  見て 25° 下がる(YAW = 0、PITCH = 25。2026-12-20 ユーザー指示)。
- 軸まわりの回転 ROLL は、右手がベルの口から入れる向き(ベルが体の右前、開口が右後ろ下)で選んだ(目安)。
- 腕の角度は逆算する(scipy の最小二乗。2026-12-20 ユーザー指示):
  - 左手はベルの管(第 1〜3 の指当ての先のすぐ外側を横切る所)を、人物から見て指全体が C 字になるように囲んで軽く握る。人差し指・中指・薬指は丸めて先を第 1〜3 の
    指当て(植込のキャップ側の面)に乗せる(指の曲げも逆算)。親指は管の内側に接する(角度も逆算)。指・親指は管に
    入らない。指の付け根は管に沿わせ、
    3 本の指の曲げる面は対応する指当ての中央線に一致させる。
  - 右手は手のひらを自分の方へ向け、指 4 本はほぼ真っ直ぐで閉じ、人差し指と親指をそろえた面でベルの内面の上側
    (+Z 側)を内側から支える。手の目印(指の関節・指先・手のひらの角)がベルの内面より外へ出ないことも条件に入れる
    (内径はベルのメッシュから深さごとに求める)。

    uv run python cad/manikin/ocp/with_dahlia.py [--port 3941]

表示先はポート 3941 のビューア(マネキン用。表示の記録は output/viewer_registry_3941/)。
"""

from __future__ import annotations

import argparse
import os
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))

MESHES = ROOT / "output/render/model202611/meshes"
HORN_PARTS = {
    "mouthpiece": ["mp_D176L28T45"],
    "mouthpipe": ["mouthpipe_wall"],
    "valve1": ["valve1_case"],
    "valve2": ["valve2_case"],
    "valve3": ["valve3_case"],
    "lever1": ["lever1", "lever1_finger_plate"],
    "lever2": ["lever2", "lever2_finger_plate"],
    "lever3": ["lever3", "lever3_finger_plate"],
    "bell": ["bell03_bell_wall", "bell03_branch1_wall"],
}
BRASS, NICKEL = "#d4a94f", "#c8c8c8"
# ベルと一緒に動く形(植込に対するベルの回転角を変えるとき。吹込管もベルと一緒に回す: model_horner と同じ考え方)
BELL_SIDE = ("mp_D176L28T45", "mouthpipe_wall", "bell03_bell_wall", "bell03_branch1_wall", "bell_rim_wire")
BELL_ROT_DAHLIA = 15.0  # Dahlia(model202611)の植込に対するベルの回転角(make_centerline.ASSEMBLY_ROT_Z)

# 吹込管(マウスピース)の軸は +Y の向きで、X 方向から見て 25° 下がる(楽器が口から下へ。2026-12-20 ユーザー指示: 20° → さらに 5° 下げる)。
# ROLL は軸まわりの回転
YAW, PITCH, ROLL = 0.0, 25.0, 225.0
LIP_GAP = 8.0  # 唇からリムまで(前へ)
PAD_Z = -7.0  # 指当ての面(植込の座標の z)から指先の球の中心まで
PAD_Y = 72.0  # 指当ての上の、指先を置く位置(植込の座標の y)
PAD_WIDE = (73.0, 3.5)  # 指板の先端の幅の広い所(植込の座標の y の中央, 半分の長さ)。幅 15 mm は y 69〜77
PALM_W = 5.0  # 1〜3 指の基節の腹・付け根の手のひらをベルの管体に接させる条件の重み
PAD_N_W = 20.0  # 指先を板の面に接させる条件の重み
TIP_ANGLE = 45.0  # 末節の腹の向きと板の法線の角(0 = 腹を平らに当てる)
PAD_Y_W = 50.0  # 指先を板の先端の幅の広い所(PAD_WIDE)に置く条件の重み(2026-12-21: 0.5 → 20)
BELLY_W = 10.0  # (旧 30: 腹を平らに)  # 指の腹を指板の面に向ける条件の重み
PAD_SIDE = -1  # 指先を乗せる指当ての面: -1 は植込の z の小さい側(ワールドで上 = 指板の表。2026-12-20 ユーザー指示)、+1 はその反対
THUMB_IN = 10.0  # 右の親指の付け根(CMC)をリムからこれより奥へ
# 右腕の逆算の初めの値に足す角度(flex, abd, rot, elbow, pro, hand_flex, hand_dev)。PITCH 20 のときの解(2026-12-20)。
# ベルが動くと、既定の初めの値からはベルの中へ入る解に届かないことがある(PITCH 25 で起きた)
RIGHT_STARTS = [(-17.0, 47.0, 9.0, 112.0, -26.0, 23.0, -29.0)]
FINGER_R, CORNER_GAP = 10.0, 2.0  # 内面の条件: 指の関節の目印は内面から FINGER_R、手のひらの角は CORNER_GAP 内側に


MCP_GAP = 12.0  # 左の指の付け根の関節の中心から管の表面まで
GRIP_NFEV = 80  # 左手の形の逆算: 1 つの初めの値あたりの反復の上限(傾きを調べる計算は数えない)
LAST_GRIP_COST = 0.0  # left_grip の最後の残差
RIGHT_WARM_OK = 4000.0  # 隣の格子点の解から始めた右腕の残差がこれより小さければ、ほかの初めの値は試さない
RIGHT_OK = 6000.0  # 右手のベルの条件の残差がこれより大きい解は使わない(胴を選ぶとき)
GRIP_FINGER_LO = (15.0, 10.0)  # 左の 1〜3 指の MCP・PIP の下限(2026-12-21: 25・35 から。手をベルに近づけるため指を伸ばせるように)
C_W = 0.3  # 1〜3 指の関節の曲げをそろえる(C 字)条件の、1° あたりの重み
WEB_W = 20.0  # ヒレをベルの管体・吹込管に当てて支える条件の重み(2026-12-21 ユーザー指示: 必ず接触させる)
THUMB_GRIP_W = 5.0  # 左の親指を管の内側に接して握る条件の重み
THUMB_ABD_LO = 40.0  # 左の親指の abd(手のひらの面で人差し指から離す)の下限(2026-12-21 ユーザー指示: 手の甲側から見て開く)
THUMB_ROT_LO = 70.0  # 左の親指の rot(長軸まわり)の下限(基本姿勢は 110。人差し指の側へ倒れ込まないように)
GRIP_OK = 150.0  # 前の解から始めた残差がこれより小さければ、ほかの初めの値は試さない
THUMB_CMC_LO, THUMB_CMC_HI = -45.0, 0.0  # 左の親指の付け根(CMC)の曲げの範囲。負は開く向き
THUMB_CMC_AIM = -30.0  # 左の親指の付け根のねらい(開く。2026-12-20 ユーザー指示)
THUMB_IP_AIM = 15.0  # 左の親指の第 1 関節のねらい(少し開いて指先を立てる)
THUMB_OPEN = 15.0  # 左の親指の MCP と先を、人差し指の付け根よりワールドの -Y の向きにこれ以上出す
THUMB_MCP_REST = 10.0  # 左の親指の第 2 関節(MCP)の角度。手を楽にしたときの自然な曲げ
PALM_GAP = 1.0  # 左の手のひらの面の中心とベルの管体の表面の距離
LITTLE_PIP = (5.0, 30.0)  # 左の小指の PIP の範囲(曲げは付け根で。中の関節は軽く)
LITTLE_R = 8.0  # 左の小指の半径(管に上からかけるときの、表面から指の中心まで)


def _hands():
    """左右の手の形の初めの値。ホルンを構えるときの手の基本姿勢(manikin.HORN_HAND_L・HORN_HAND_R)。
    左手の指の曲げ・開きと親指は left_grip で逆算し直す(この形から始める)。"""
    import manikin as MK

    return MK.HORN_HAND_L, MK.HORN_HAND_R


# ---------------------------------------------------------------- ホルン
def _stl(name: str):
    from build123d import import_stl

    path = MESHES / f"{name}.stl"
    if not path.is_file():
        sys.exit(f"{path} がありません。cad/model202611/render/export_meshes.py で書き出してください")
    return import_stl(str(path))


def bell_matrix(deg: float) -> np.ndarray:
    """Dahlia のベル - 1番管の、設計の座標 → 組立の 4×4 行列(bell_place.placed_manual と同じ作り方 + 4.5° の傾け)。
    deg: 植込に対するベルの回転角(リム中心まわりに Z 軸、+Z から見て反時計回り)。Dahlia は 15°、a103 は 5°、horner は 30°。"""
    import math

    for d in ("cad/valves/ocp", "cad/bell03/tools", "cad/bell03/ocp"):
        if str(ROOT / d) not in sys.path:
            sys.path.insert(0, str(ROOT / d))
    import bell_place as BP
    from make_centerline import geometry

    a = math.radians(deg)
    c = geometry()["c"]
    cx, cy = c[0] * math.cos(a) - c[1] * math.sin(a), c[0] * math.sin(a) + c[1] * math.cos(a)
    m = np.array([[math.cos(a), -math.sin(a), 0, BP.BELL_X - cx], [math.sin(a), math.cos(a), 0, BP.BELL_B - cy], [0, 0, 1, BP.BELL_C], [0, 0, 0, 1]])
    m, _, _ = BP.tilt_about_top_tangent(m, BP.TILT_DEG)
    return np.asarray(m, float)


def load_shapes(bell_rot: float = BELL_ROT_DAHLIA) -> dict:
    """使う形(名前 → 形、組立の座標)。bell_rot が Dahlia の 15° と違うときは、ベルと一緒に動く形(BELL_SIDE)を
    D = bell_matrix(bell_rot) · bell_matrix(15)⁻¹ で動かす。植込・レバーは動かさない。"""
    names = [f for fs in HORN_PARTS.values() for f in fs] + ["bell_rim_wire", "lever4_finger_plate"]
    shapes = {n: _stl(n) for n in names}
    if abs(bell_rot - BELL_ROT_DAHLIA) > 1e-9:
        from build123d import Location
        from OCP.gp import gp_Trsf

        D = bell_matrix(bell_rot) @ np.linalg.inv(bell_matrix(BELL_ROT_DAHLIA))
        tr = gp_Trsf()
        tr.SetValues(*[float(D[i, j]) for i in range(3) for j in range(4)])
        for n in BELL_SIDE:
            shapes[n] = shapes[n].moved(Location(tr))
    return shapes


def _verts(shape) -> np.ndarray:
    v, _ = shape.tessellate(1.0)
    return np.array([[p.X, p.Y, p.Z] for p in v])


def horn_features(shapes: dict) -> dict:
    """植込の座標での目印: リムの中心と軸、ベルのリムの中心と奥向きの法線、指当て。"""
    mp = _verts(shapes["mp_D176L28T45"])
    c = mp.mean(0)
    ax = np.linalg.svd(mp - c)[2][0]
    t = (mp - c) @ ax
    radial = np.linalg.norm((mp - c) - np.outer(t, ax), axis=1)
    lo, hi = t < t.min() + 3, t > t.max() - 3
    if radial[lo].max() < radial[hi].max():  # リム(太い端)を t の小さい側に
        ax, t = -ax, -t
    rim = c + ax * t.min()
    rimw = _verts(shapes["bell_rim_wire"])
    bc = rimw.mean(0)
    bn = np.linalg.svd(rimw - bc)[2][2]
    tube = _verts(shapes["bell03_branch1_wall"]).mean(0)
    if (tube - bc) @ bn < 0:  # 奥(1番管の側)向きに
        bn = -bn
    plates = {i: _verts(shapes[f"lever{i}_finger_plate"]) for i in (1, 2, 3, 4)}
    # 指を乗せる面: 板は y の向きに傾いているので、y ごとの z の最小(PAD_SIDE = -1)か最大を直線 z = a + b·y で当てはめる
    pv = plates[1]
    ys, zs = [], []
    for y0 in np.arange(pv[:, 1].min(), pv[:, 1].max(), 2.0):
        m = np.abs(pv[:, 1] - y0) < 1.5
        if m.any():
            ys.append(pv[m, 1].mean())
            zs.append(pv[m, 2].min() if PAD_SIDE < 0 else pv[m, 2].max())
    b, a = np.polyfit(ys, zs, 1)
    pad_n = np.array([0.0, -b, 1.0]) * (-PAD_SIDE)  # 指から板へ向かう、面の法線
    pad_n /= np.linalg.norm(pad_n)
    face = np.array([0.0, PAD_Y, a + b * PAD_Y])
    pads = {i: np.array([plates[i][:, 0].mean(), 0.0, 0.0]) + face + PAD_Z * pad_n for i in (1, 2, 3)}
    thumb = plates[4].mean(0) + np.array([0.0, 0.0, 9.0])
    # 左手で握るベルの管: 第 1〜3 の指当ての先(y ≈ 80)のすぐ外側を x の向きに横切る所(|x| < 15)
    bw = _verts(shapes["bell03_bell_wall"])
    sel = bw[(np.abs(bw[:, 0]) < 15) & (bw[:, 1] > 70) & (bw[:, 1] < 115) & (bw[:, 2] > 25) & (bw[:, 2] < 75)]
    grip_c = np.array([0.0, (sel[:, 1].min() + sel[:, 1].max()) / 2, (sel[:, 2].min() + sel[:, 2].max()) / 2])
    grip_r = (sel[:, 2].max() - sel[:, 2].min()) / 2
    # 吹込管の表面の点のうち、左手の近く(握る管のまわり)だけ。左手が吹込管に刺さらない条件に使う
    mv = _verts(shapes["mouthpipe_wall"])
    mp_near = mv[(np.abs(mv[:, 0]) < 120) & (mv[:, 1] > -20) & (mv[:, 1] < 180) & (mv[:, 2] > -40) & (mv[:, 2] < 140)]
    _, keep = np.unique(np.round(mp_near / 3.0), axis=0, return_index=True)  # 3 mm の格子に 1 点(速さのため)
    mp_near = mp_near[keep]
    # ベルの管体の表面の点のうち、左手の近くだけ(親指が刺さらない条件。接するのはよい)
    bv = np.concatenate([_verts(shapes["bell03_bell_wall"]), _verts(shapes["bell03_branch1_wall"])])
    bell_near = bv[(np.abs(bv[:, 0]) < 120) & (bv[:, 1] > -20) & (bv[:, 1] < 180) & (bv[:, 2] > -40) & (bv[:, 2] < 140)]
    _, keep = np.unique(np.round(bell_near / 3.0), axis=0, return_index=True)
    bell_near = bell_near[keep]
    # ベルの内径(深さごとの最小の半径)。1番管へ分かれる所より奥は使わない
    bv = _verts(shapes["bell03_bell_wall"])
    s = (bv - bc) @ bn
    r = np.linalg.norm((bv - bc) - np.outer(s, bn), axis=1)
    depth = np.array([d for d in np.arange(0.0, 161.0, 2.0) if (np.abs(s - d) < 1.5).any()])  # 頂点のない深さは飛ばす
    rin = np.array([r[np.abs(s - d) < 1.5].min() for d in depth])
    return {"rim": rim, "axis": ax, "bell_c": bc, "bell_n": bn, "pads": pads, "thumb": thumb, "bell_depth": depth, "bell_rin": rin, "grip_c": grip_c, "grip_r": grip_r, "mp_near": mp_near, "bell_near": bell_near, "pad_n": pad_n}


def _frame(a: np.ndarray) -> np.ndarray:
    a = a / np.linalg.norm(a)
    t = np.array([0, 0, 1.0]) if abs(a[2]) < 0.9 else np.array([1.0, 0, 0])
    b = np.cross(a, t)
    b /= np.linalg.norm(b)
    return np.stack([a, b, np.cross(a, b)], 1)


def horn_transform(feat: dict, lips: np.ndarray, yaw=YAW, pitch=PITCH, roll=ROLL) -> tuple[np.ndarray, np.ndarray]:
    """植込の座標 → ワールド(回転 M, 平行移動 T)。"""
    y, p, r = np.radians([yaw, pitch, roll])
    d = np.array([-np.sin(y) * np.cos(p), np.cos(y) * np.cos(p), -np.sin(p)])
    rx = np.array([[1, 0, 0], [0, np.cos(r), -np.sin(r)], [0, np.sin(r), np.cos(r)]])
    M = _frame(d) @ rx @ _frame(feat["axis"]).T
    T = lips + np.array([0.0, LIP_GAP, 0.0]) - M @ feat["rim"]
    return M, T


def _location(M: np.ndarray, T: np.ndarray):
    from build123d import Location
    from OCP.gp import gp_Trsf

    tr = gp_Trsf()
    tr.SetValues(*M[0], T[0], *M[1], T[1], *M[2], T[2])
    return Location(tr)


# ---------------------------------------------------------------- 腕の逆算
ARM_KEYS = ("flex", "abd", "rot", "elbow", "pro")
HAND_KEYS = ("flex", "dev")
# 前腕 pro の下限: -30 → -80(2026-12-21: 実際の回外の可動域。-30 では 5° のとき左前腕が下限に張り付き、肩の外転と手首の背屈で補っていた)
LO = np.array([-40, -20, -60, 0, -80, -60, -30], float)
HI = np.array([150, 120, 100, 150, 160, 70, 40], float)


def _v(v) -> np.ndarray:
    if isinstance(v, np.ndarray):
        return v
    return np.array([v.X, v.Y, v.Z])


def _with(arm, x):
    hand = replace(arm.hand, **dict(zip(HAND_KEYS, x[5:])))
    return replace(arm, **dict(zip(ARM_KEYS, x[:5])), hand=hand)


FINGER_LO, FINGER_HI = np.array([25.0, 35.0]), np.array([95.0, 110.0])  # 逆算する指の曲げ(MCP, PIP)の範囲。下限は軽く握る形(C 字)
DIP_RATIO = 0.6  # 逆算する指の DIP = PIP × これ
THUMB_LO, THUMB_HI = np.array([0.0, 0.0, 30.0, 0.0]), np.array([60.0, 70.0, 110.0, 70.0])  # 逆算する親指の abd・palmar・rot・曲げの範囲


def solve_arm(pose, side: int, targets: dict[str, tuple[np.ndarray, float]], penalty=None, body=None, fingers: tuple = (), thumb: bool = False, extra_starts=(),
              aims: dict | None = None, first=None, ok_cost: float | None = None):
    """targets: 目印の名前 → (ワールドの位置, 重み)。腕・手首の 7 つの角度を最小二乗で決める。
    penalty: 目印(名前 → ワールドの位置)から、0 にしたい残差の配列を返す関数(ベルの内面の条件など)。
    fingers: 曲げも逆算する指の名前。その指の MCP・PIP を共通の 2 つの値にし(DIP = PIP × DIP_RATIO)、角度と一緒に決める。
    thumb: 親指の abd・palmar・rot・曲げ(CMC = 曲げ × 0.3、MCP = 曲げ、IP = 曲げ × 0.8)も決める。
    first: 最初に試す初めの値(7 つの角度。隣の格子点の解など)。ok_cost: first からの解の残差がこれより小さければ、ほかの
    初めの値は試さない(2026-12-21 高速化)。
    aims: 角度のねらい。変数の番号(0〜6: flex, abd, rot, elbow, pro, hand_flex, hand_dev)→ (ねらいの角度, 1° あたりの重み)。"""
    import manikin as MK
    from scipy.optimize import least_squares

    body = body or MK.MALE
    arm0 = pose.arm_r if side > 0 else pose.arm_l
    x0 = np.array([getattr(arm0, k) for k in ARM_KEYS] + [getattr(arm0.hand, k) for k in HAND_KEYS], float)
    lo, hi = LO, HI
    if fingers:
        f0 = arm0.hand.fingers[fingers[0]].flex
        x0 = np.concatenate([x0, [f0[0], f0[1]]])
        lo, hi = np.concatenate([lo, FINGER_LO]), np.concatenate([hi, FINGER_HI])
    nf = 9 if fingers else 7
    if thumb:
        t0 = arm0.hand.thumb
        x0 = np.concatenate([x0, [t0.abd, t0.palmar, t0.rot, t0.flex[1]]])
        lo, hi = np.concatenate([lo, THUMB_LO]), np.concatenate([hi, THUMB_HI])

    def pose_of(x):
        a = _with(arm0, x[:7])
        if fingers:
            fs = dict(a.hand.fingers)
            for f in fingers:
                fs[f] = replace(fs[f], flex=(x[7], x[8], DIP_RATIO * x[8]))
            a = replace(a, hand=replace(a.hand, fingers=fs))
        if thumb:
            ab, pa, ro, fl = x[nf : nf + 4]
            a = replace(a, hand=replace(a.hand, thumb=replace(a.hand.thumb, abd=ab, palmar=pa, rot=ro, flex=(0.3 * fl, fl, 0.8 * fl))))
        return replace(pose, arm_r=a) if side > 0 else replace(pose, arm_l=a)

    def res(x):
        mk = MK.arm_marks_np(pose_of(x), side, body)
        r = [w * (_v(mk[n]) - p) for n, (p, w) in targets.items()]
        if penalty is not None:
            r.append(penalty({n: _v(v) for n, v in mk.items()}))
        if aims:
            r.append(np.array([w * (x[i] - v) for i, (v, w) in aims.items()]))
        return np.concatenate(r + [0.05 * (x - x0)])  # 初めの姿勢から離れすぎない

    # 初めの値を何通りか試し、残差の一番小さい解をとる(局所解に落ちないように)
    d0 = [(0, 30, 0, 0, 0, 0, 0), (-10, 40, -20, 20, 60, 0, 0)]
    starts = [x0] + [x0 + np.array(list(d) + [0.0] * (len(x0) - 7)) for d in d0]
    starts += [np.concatenate([np.array(x, float), x0[7:]]) for x in extra_starts]
    def run(x):
        return least_squares(res, np.clip(x, lo, hi), bounds=(lo, hi), diff_step=1e-3)

    sol = None
    if first is not None:
        sol = run(np.concatenate([np.array(first, float), x0[7:]]))
    if sol is None or ok_cost is None or sol.cost > ok_cost:
        cands = [run(x) for x in starts] + ([sol] if sol is not None else [])
        sol = min(cands, key=lambda r: r.cost)
    mk = MK.arm_marks_np(pose_of(sol.x), side, body)
    err = {n: float(np.linalg.norm(_v(mk[n]) - p)) for n, (p, _) in targets.items()}
    err["cost"] = float(sol.cost)
    return pose_of(sol.x), sol.x, err


def right_hand_bell(feat: dict, M: np.ndarray, T: np.ndarray, torso: np.ndarray):
    """右手のねらいと条件(2026-12-20 ユーザー指示): 手のひらを自分の方へ向け、ベルの内面の上側(+Z 側)を、
    人差し指と親指をそろえた面で内側から支える。指 4 本はほぼ真っ直ぐで閉じる(指の形は _hands)。
    親指の付け根(CMC)がベルの中に入るくらい奥へ入れ、指はベルの内面に接するだけ(突き破らない)。

    条件(すべて残差):
    - 手の目印(指・親指の関節と骨の中点、指先、手のひらの角)がベルの内面より外へ出ない(重み大)。
      関節の間で骨が壁を横切らないよう、骨の中点も見る。
    - 人差し指と親指の目印は、上側の内面に接する(中心が内面から指の半径の所。横へのずれも小さく)。
    - 親指の付け根がリムから THUMB_IN より奥。
    - 手のひらの向き(palm → palm_n)が体の方を向く。"""
    bn = M @ feat["bell_n"]
    bc = M @ feat["bell_c"] + T
    up = np.array([0.0, 0.0, 1.0]) - bn[2] * bn  # 軸に垂直で、いちばん上を向く向き
    up /= np.linalg.norm(up)
    side = np.cross(bn, up)

    def rin(d):
        return np.interp(min(d, 160.0), feat["bell_depth"], feat["bell_rin"])

    fingers = ("index", "middle", "ring", "little")
    joints = ("mcp", "m0", "j1", "m1", "j2", "m2", "tip")
    thumb = ["thumb_cmc", "thumb_m0", "thumb_j1", "thumb_m1", "thumb_j2", "thumb_m2", "thumb_tip"]
    keys = [f"{f}_{j}" for f in fingers for j in joints] + thumb
    contact = [f"index_{j}" for j in joints] + thumb[2:]
    corners = [f"palm_c{i}" for i in range(8)]

    def local(p):
        q = p - bc
        d = q @ bn
        return d, q - d * bn

    pen_names = keys + corners
    gaps = np.array([CORNER_GAP if n.startswith("palm") else FINGER_R for n in pen_names] + [CORNER_GAP] * 12)
    ts = (0.25, 0.5, 0.75)

    def cond(mk):
        # まとめて計算する(cond_slow と同じ値。2026-12-21 高速化)
        P = np.array([mk[n] for n in pen_names] + [(1.0 - t) * mk[f"palm_c{i}"] + t * mk[f"palm_c{i + 1}"] for i in range(0, 8, 2) for t in ts])
        q = P - bc
        d = q @ bn
        rho = np.linalg.norm(q - np.outer(d, bn), axis=1)
        r = np.interp(np.minimum(d, 160.0), feat["bell_depth"], feat["bell_rin"])
        pen = np.where(d <= 0.0, 0.0, 30.0 * np.maximum(0.0, rho - (r - gaps)))
        C = np.array([mk[n] for n in contact])
        qc = C - bc
        dc = qc @ bn
        qp = qc - np.outer(dc, bn)
        rc = np.interp(np.minimum(np.maximum(dc, 0.0), 160.0), feat["bell_depth"], feat["bell_rin"])
        con = np.stack([1.0 * (qp @ up - (rc - FINGER_R)), 0.5 * (qp @ side)], 1).ravel()
        dcmc = (mk["thumb_cmc"] - bc) @ bn
        n = mk["palm_n"] - mk["palm"]
        to_me = torso - mk["palm"]
        tail = [3.0 * max(0.0, THUMB_IN - dcmc), 80.0 * (1.0 - n @ to_me / (np.linalg.norm(n) * np.linalg.norm(to_me)))]
        return np.concatenate([pen, con, tail])

    def cond_slow(mk):
        out = []
        # 手のひらの長い辺の途中の点(ベルの内面は奥ほど半径の減り方がゆるいので、2 点を結ぶ直線は間で外へ出うる)
        mk = dict(mk)
        for i in range(0, 8, 2):
            for t in (0.25, 0.5, 0.75):
                mk[f"palm_e{i}_{t}"] = (1.0 - t) * mk[f"palm_c{i}"] + t * mk[f"palm_c{i + 1}"]
        edges = [n for n in mk if n.startswith("palm_e")]
        for n in keys + corners + edges:
            d, qp = local(mk[n])
            if d <= 0.0:  # リムより外(手前)は条件なし
                out.append(0.0)
                continue
            gap = CORNER_GAP if n.startswith("palm") else FINGER_R
            out.append(30.0 * max(0.0, np.linalg.norm(qp) - (rin(d) - gap)))
        for n in contact:  # 上側の内面に接する
            d, qp = local(mk[n])
            out.append(1.0 * (qp @ up - (rin(max(d, 0.0)) - FINGER_R)))
            out.append(0.5 * (qp @ side))
        d, _ = local(mk["thumb_cmc"])
        out.append(3.0 * max(0.0, THUMB_IN - d))  # 親指の付け根をベルの中へ
        n = mk["palm_n"] - mk["palm"]
        to_me = torso - mk["palm"]
        out.append(80.0 * (1.0 - n @ to_me / (np.linalg.norm(n) * np.linalg.norm(to_me))))
        return np.array(out)

    cond.slow = cond_slow
    return {}, cond


# ---------------------------------------------------------------- 実行
def left_grip(feat: dict, body, hand0, up_h: np.ndarray, x_prev=None, open_h: np.ndarray | None = None, theta_fix: float | None = None):
    """左手の形と置き方を、植込の座標で決める(2026-12-20 ユーザー指示)。

    - 人差し指・中指・薬指の曲げる面を、第 1〜3 の指板の中央線(x 一定の面)にそろえる: 手の横の軸(指の並ぶ向き、
      手の枠の +Y)を植込の +x に固定する。残る自由は、x 軸まわりの手の回転 θ と手首の位置(y, z)。
    - 3 本の指の先を指板に乗せる(重み大)。開きを少し動かして、指の並びの間隔を指板の間隔に合わせる。
    - 指全体で C 字にベルの管を囲んで軽く握る: 付け根を管に沿わせ、小指は管に上からかけ、親指は管の内側に接する。
    - 指・親指・手のひらは管と吹込管に刺さらない。

    open_h: 親指を開く向き(ワールドの -Y を植込の座標にしたもの)。
    up_h: ワールドの上の向きを植込の座標にして、管の軸(x)に垂直にしたもの(小指を上からかける向き)。
    theta_fix: 管の軸まわりの手の回転 θ(ラジアン)を固定する(x_prev から始める)。
    x_prev: 前に解いた変数。あれば最初の初めの値にし、十分よく解けたら(残差 < GRIP_OK)ほかの初めの値は試さない。
    戻り値: (手の形 Hand, 手の枠の回転 R(列が手の X・Y・Z、植込の座標), 手首の位置 org, 確認の文, 変数)。"""
    import manikin as MK
    from scipy.optimize import least_squares

    gc, gr = feat["grip_c"], feat["grip_r"]
    mp_near = feat["mp_near"]
    pads = feat["pads"]
    pad_n = feat["pad_n"]
    plate_x = {"index": pads[1][0], "middle": pads[2][0], "ring": pads[3][0]}
    kw = body.hand_w
    ox = -(MK.FINGERS["index"][0] + MK.FINGERS["ring"][0]) / 2.0 * kw  # 人差し指と薬指の真ん中を x = 0 に
    fingers = ("index", "middle", "ring", "little")
    keys = [f"{f}_{j}" for f in fingers for j in ("mcp", "m0", "j1", "m1", "j2", "m2", "tip")]
    tkeys = ["thumb_cmc", "thumb_m0", "thumb_j1", "thumb_m1", "thumb_j2", "thumb_m2", "thumb_tip"]
    corners = [f"palm_c{i}" for i in range(8)]

    palm_t = MK.PALM[0] * kw  # 手のひらの厚さ

    def frame(th):
        c, s_ = np.cos(th), np.sin(th)
        Z = np.array([0.0, c, s_])
        Y = np.array([1.0, 0.0, 0.0])
        X = np.cross(Y, Z)
        return np.stack([X, Y, Z], 1)

    # 変数: θ, 手首の y・z, 4 本の指の MCP・PIP(8), 3 本の指の開き(3), 親指の abd・palmar・rot・曲げ(4)
    # 親指の付け根(CMC、第 3 関節)は内側へ曲げず、開く側だけ(2026-12-20 ユーザー指示)
    lo = np.array([-np.inf, -np.inf, -np.inf] + list(GRIP_FINGER_LO) * 3 + [20.0, LITTLE_PIP[0]] + [-8.0] * 3 + [THUMB_ABD_LO, THUMB_LO[1], THUMB_ROT_LO] + [THUMB_CMC_LO, 0.0] + [0.0] * 3)
    hi = np.array([np.inf, np.inf, np.inf] + [95.0, 110.0] * 3 + [95.0, LITTLE_PIP[1]] + [8.0] * 3 + list(THUMB_HI[:3]) + [THUMB_CMC_HI, 80.0] + [60.0] * 3)

    def hand_of(x):
        fs = dict(hand0.fingers)
        for k, f in enumerate(fingers):
            # 1〜3 指の第 1 関節(DIP)は指ごとに解く(手のひらを管に近づけた分を DIP で吸収。2026-12-20)
            dip = x[19 + k] if f != "little" else DIP_RATIO * x[4 + 2 * k]
            fs[f] = replace(fs[f], flex=(x[3 + 2 * k], x[4 + 2 * k], dip))
        for k, f in enumerate(("index", "middle", "ring")):
            fs[f] = replace(fs[f], spread=x[11 + k])
        ab, pa, ro, fl = x[14:18]
        # 第 2 関節(MCP)は手を楽にしたときの角度(THUMB_MCP_REST)。付け根(CMC)は開く側だけ。第 1 関節(IP)を曲げて管を握る(2026-12-20)
        th = replace(hand0.thumb, abd=ab, palmar=pa, rot=ro, flex=(fl, THUMB_MCP_REST, x[18]))
        return replace(hand0, fingers=fs, thumb=th)

    def marks_of(x):
        R = frame(x[0])
        org = np.array([ox, x[1], x[2]])
        mk = MK.hand_marks_np(body, -1, hand_of(x))
        out = {n: org + R @ m[:3, 3] for n, m in mk.items()}
        # 手のひらの面の中心(手のひらの箱の、手のひら側 +X の面)
        out["palm_f"] = org + R @ (mk["palm"][:3, 3] + np.array([palm_t / 2.0, 0.0, 0.0]))
        for f in ("index", "middle", "ring"):  # 1〜3 指の付け根の、手のひら側の面
            out[f"{f}_base_f"] = org + R @ (mk[f"{f}_mcp"][:3, 3] + np.array([palm_t / 2.0, 0.0, 0.0]))
            # 基節(付け根側の骨)の中点の、腹側の面(左手の手のひら側は節の枠の +X)
            m0 = mk[f"{f}_m0"]
            out[f"{f}_m0_belly"] = org + R @ (m0[:3, 3] + m0[:3, 0] * MK.FINGERS[f][3] * kw)
        for f in ("index", "middle", "ring"):  # 末節の腹の向き(左手の手のひら側は手の枠の +X)
            out[f"{f}_belly"] = R @ mk[f"{f}_tip"][:3, 0]
        return R, org, out

    def tube_dist(h):
        return np.hypot(h[1] - gc[1], h[2] - gc[2])

    web_keys = [f"web_m{k}" for k in range(len(MK.WEB_MID_U))] + [f"web_e{k}" for k in range(len(MK.WEB_EDGE_U))]
    web_r = np.full(len(web_keys), MK.WEB_HALF * kw)  # 水かきの厚さの半分
    pen_keys = keys + tkeys + corners + web_keys
    r0 = MK.FINGERS["little"][3] * kw
    little_r = (r0 * 0.77, r0 * 0.73)  # 小指の末節の中点・先の、形の半径(capsule は 1 節ごとに 0.9 倍に細る)
    mp2 = (mp_near * mp_near).sum(1)
    bell_near = feat["bell_near"]
    bn2 = (bell_near * bell_near).sum(1)
    # 刺さらない条件の半径。小指は形の半径(管に接するように)、ほかの指は FINGER_R
    pen_gap = np.array([CORNER_GAP if n.startswith("palm") else little_r[0] if n.startswith("little") else FINGER_R
                        for n in pen_keys[: -len(web_keys)]] + list(web_r))
    pen_gap_mp = np.array([CORNER_GAP if n.startswith("palm") else FINGER_R + 1.0 for n in pen_keys[: -len(web_keys)]] + list(web_r))

    def res(x):
        R, org, mk = marks_of(x)
        out = []
        for i, f in ((1, "index"), (2, "middle"), (3, "ring")):
            # 2026-12-21 ユーザー指示: 1〜3 指を丸めて、指先を指板の先端の幅の広い所に乗せる
            dt = mk[f"{f}_tip"] - pads[i]
            out.append(3.0 * dt[0])  # 板の幅の中央
            out.append(PAD_N_W * (dt @ pad_n))  # 指先が板の面に接する
            out.append(PAD_Y_W * max(0.0, abs(mk[f"{f}_tip"][1] - PAD_WIDE[0]) - PAD_WIDE[1]))  # 長手は幅の広い所の中
            out.append(BELLY_W * (mk[f"{f}_belly"] @ pad_n - np.cos(np.radians(TIP_ANGLE))))  # 末節は板に斜めに立てる
            for j in ("mcp", "j1", "j2", "tip"):
                out.append(3.0 * (mk[f"{f}_{j}"][0] - plate_x[f]))  # 曲げる面 = 中央線の面
        # 小指は付け根(MCP、第 3 関節)で曲げ、指先側(末節と先)を管の表面に接させる。管の上の側から(2026-12-20)
        for n, r in (("little_m2", little_r[0]), ("little_tip", little_r[1])):  # 形の半径で表面に接する
            out.append(4.0 * (tube_dist(mk[n]) - (gr + r)))
        top = gc + up_h * (gr + LITTLE_R)
        out += list(0.5 * (mk["little_tip"] - top)[1:])
        # 1〜3 指は C 字に丸める(2026-12-20 の指示「親指と 1〜3 指で C 字にベルを囲む」): MCP・PIP・DIP を同じくらいずつ曲げる
        for k in range(3):
            mcp, pip, dip = x[3 + 2 * k], x[4 + 2 * k], x[19 + k]
            out += [C_W * (mcp - pip), C_W * (pip - dip)]
        # 親指は第 1・第 2 関節の間(基節、thumb_m1)を吹込管に接して持つ(2026-12-21 ユーザー指示)
        pt = mk["thumb_m1"]
        out.append(THUMB_GRIP_W * (np.sqrt(max(((mp_near - pt) ** 2).sum(axis=1).min(), 0.0)) - FINGER_R))
        # 親指: 付け根を開き(ワールドの -Y の向き)、第 1 関節は少し開いて指先を立てる(2026-12-20 ユーザー指示)
        out.append(1.0 * (x[17] - THUMB_CMC_AIM))
        out.append(1.0 * (x[18] - THUMB_IP_AIM))
        if open_h is not None:  # 親指は人差し指よりワールドの -Y 側(パーから少し曲げた手の形)
            for n in ("thumb_j1", "thumb_tip"):
                out.append(3.0 * max(0.0, THUMB_OPEN - open_h @ (mk[n] - mk["index_mcp"])))
        # 手のひらをベルの管体に接させる(2026-12-20 ユーザー指示)
        # 水かき(ヒレ)をベルの管体と吹込管に当てて支える(2026-12-21 ユーザー指示)。いちばん近い所で接する
        W = np.array([mk[n] for n in web_keys])
        for pts, p2 in ((bell_near, bn2), (mp_near, mp2)):
            d2w = (W * W).sum(1)[:, None] - 2.0 * W @ pts.T + p2[None, :]
            out.append(WEB_W * float(np.min(np.sqrt(np.maximum(d2w.min(axis=1), 0.0)) - web_r)))
        # 1〜3 指の基節の腹をベルの管体に接させる(2026-12-20 ユーザー指示「指の腹がベルに接触するように肘から近づけて」)
        for f in ("index", "middle", "ring"):
            pb = mk[f"{f}_m0_belly"]
            out.append(PALM_W * (np.sqrt(max(((bell_near - pb) ** 2).sum(axis=1).min(), 0.0)) - PALM_GAP))
        # 1〜3 指の付け根近くの手のひらの面を、ベルの管体に接させる(2026-12-20 ユーザー指示)
        for f in ("index", "middle", "ring"):
            pf = mk[f"{f}_base_f"]
            out.append(PALM_W * (np.sqrt(max(((bell_near - pf) ** 2).sum(axis=1).min(), 0.0)) - PALM_GAP))
        # 管・吹込管に刺さらない(目印をまとめて計算)
        P = np.array([mk[n] for n in pen_keys])
        td = np.hypot(P[:, 1] - gc[1], P[:, 2] - gc[2])
        tube = np.where(np.abs(P[:, 0]) < 60.0, 8.0 * np.maximum(0.0, gr + pen_gap - td), 0.0)
        d2 = (P * P).sum(1)[:, None] - 2.0 * P @ mp_near.T + mp2[None, :]
        dmin = np.sqrt(np.maximum(d2.min(axis=1), 0.0))
        mpipe = 8.0 * np.maximum(0.0, pen_gap_mp - dmin)
        d2 = (P * P).sum(1)[:, None] - 2.0 * P @ bell_near.T + bn2[None, :]
        bell = 8.0 * np.maximum(0.0, pen_gap - np.sqrt(np.maximum(d2.min(axis=1), 0.0)))  # ベルの管体には接するまで
        return np.concatenate([np.array(out), tube, mpipe, bell])

    if theta_fix is not None:
        lo[0], hi[0] = theta_fix - 1e-5, theta_fix + 1e-5

    def run(x0):
        return least_squares(res, np.clip(x0, lo + 1e-6, hi - 1e-6), bounds=(lo, hi), diff_step=1e-3, max_nfev=GRIP_NFEV)

    best = None
    if x_prev is not None and len(x_prev) == len(lo):
        best = run(np.asarray(x_prev, float))
    if theta_fix is None and (best is None or best.cost > GRIP_OK):
        for th0 in np.radians(np.arange(0.0, 360.0, 60.0)):
            R = frame(th0)
            mcp_local = np.array([0.0, MK.FINGERS["middle"][0] * kw, MK.FINGERS["middle"][1] * body.hand_len])
            mcp = gc - (gr + MCP_GAP) * R[:, 0]  # 手のひら(+X)が管を向く
            org = mcp - R @ mcp_local
            x0 = np.array([th0, org[1], org[2]] + [40.0, 50.0] * 3 + [60.0, 70.0] + [0.0] * 3 + [30.0, 40.0, 80.0, 0.0, 30.0] + [10.0] * 3)
            sol = run(x0)
            if best is None or sol.cost < best.cost:
                best = sol
    x = best.x
    global LAST_GRIP_COST
    LAST_GRIP_COST = float(best.cost)
    R, org, mk = marks_of(x)
    info = []
    for i, f in ((1, "index"), (2, "middle"), (3, "ring")):
        dev = [mk[f"{f}_{j}"][0] - plate_x[f] for j in ("mcp", "m0", "j1", "m1", "j2", "m2", "tip")]
        info.append(f"{f}: 先と指板のねらい {np.linalg.norm(mk[f + '_tip'] - pads[i]):.1f} mm(長手 {mk[f + '_tip'][1] - pads[i][1]:+.1f})、関節・骨の中点の中央線の面からのずれ "
                    + " ".join(f"{d:+.1f}" for d in dev) + f"、付け根と管の表面 {tube_dist(mk[f + '_mcp']) - gr:.1f}")
    lm = mk["little_m2"]
    info.append(f"小指の末節: 指の表面と管の表面のすき間 {tube_dist(lm) - gr - little_r[0]:+.1f} mm、先 {tube_dist(mk['little_tip']) - gr - little_r[1]:+.1f} mm、管の中心からの向き (y, z) = "
                f"({(lm - gc)[1]:+.0f}, {(lm - gc)[2]:+.0f})")
    if open_h is not None:
        info.append(f"人差し指の付け根から見た親指のワールドの -Y の向きの位置: MCP {open_h @ (mk['thumb_j1'] - mk['index_mcp']):+.1f} mm、"
                    f"先 {open_h @ (mk['thumb_tip'] - mk['index_mcp']):+.1f} mm")
    info.append(f"親指の基節(第 1・第 2 関節の間)と吹込管の表面: {np.sqrt(((mp_near - mk['thumb_m1']) ** 2).sum(axis=1).min()) - FINGER_R:+.1f} mm")
    info.append(f"親指の先: 管の表面から {tube_dist(mk['thumb_tip']) - gr - FINGER_R:+.1f} mm(指の中心から)、y = {mk['thumb_tip'][1] - gc[1]:+.1f}")
    pen_t = max(max(0.0, gr + FINGER_R - tube_dist(mk[n])) for n in keys + tkeys if abs(mk[n][0]) < 60.0)
    pen_b = max(max(0.0, FINGER_R - np.sqrt(((feat["bell_near"] - mk[n]) ** 2).sum(axis=1).min())) for n in keys + tkeys)
    info.append(f"ベルの管体への入り込み(指の半径との差) 最大 {pen_b:.1f} mm、末節の高さと指板のねらい "
                + " ".join(f"{(mk[f + '_m2'] - pads[i]) @ pad_n:+.1f}" for i, f in ((1, "index"), (2, "middle"), (3, "ring"))))
    info.append("指の腹と指板の向きの角度 " + " ".join(
        f"{np.degrees(np.arccos(np.clip(mk[f + '_belly'] @ pad_n, -1, 1))):.0f}°" for f in ("index", "middle", "ring")))
    W = np.array([mk[n] for n in web_keys])
    for lab, pts in (("ベルの管体", feat["bell_near"]), ("吹込管", mp_near)):
        dw = np.sqrt(((W[:, None, :] - pts[None, :, :]) ** 2).sum(axis=2).min(axis=1)) - web_r
        info.append(f"ヒレと{lab}の表面: 最も近い所 {dw.min():+.1f} mm({web_keys[int(dw.argmin())]})")
    info.append("1〜3 指の基節の腹とベルの管体の表面 " + " ".join(
        f"{np.sqrt(((feat['bell_near'] - mk[f + '_m0_belly']) ** 2).sum(axis=1).min()):.1f}" for f in ("index", "middle", "ring")) + " mm")
    info.append("1〜3 指の付け根の手のひらの面とベルの管体の表面 " + " ".join(
        f"{np.sqrt(((feat['bell_near'] - mk[f + '_base_f']) ** 2).sum(axis=1).min()):.1f}" for f in ("index", "middle", "ring")) + " mm")
    pen_m = max(max(0.0, FINGER_R - np.sqrt(((mp_near - mk[n]) ** 2).sum(axis=1).min())) for n in keys + tkeys)
    info.append(f"管への入り込み 最大 {pen_t:.1f} mm、吹込管への入り込み 最大 {pen_m:.1f} mm、手の回転 θ = {np.degrees(x[0]) % 360:.0f}°、残差 {best.cost:.1f}")
    info.append("指の曲げ(MCP, PIP) " + " ".join(f"{f} ({x[3 + 2 * k]:.0f}, {x[4 + 2 * k]:.0f})" for k, f in enumerate(fingers))
                + "、開き " + " ".join(f"{v:+.1f}" for v in x[11:14]) + "、親指 abd・palmar・rot・CMC・IP " + " ".join(f"{v:.0f}" for v in x[14:19]) + "、1〜3 指の DIP " + " ".join(f"{v:.0f}" for v in x[19:22]))
    return hand_of(x), R, org, info, x


def _cache_path(body) -> Path:
    return ROOT / "output" / "manikin" / f"with_dahlia_{body.sex}.pkl"


def build_scene(verbose: bool = True, roll: float = ROLL, body=None, solve: tuple = (), bell_rot: float = BELL_ROT_DAHLIA,
                twist: float | None = 0.0, side_bend: float = 0.0) -> tuple[dict, dict]:
    """(マネキンの部位, ホルンの部品)。どちらも 名前 → 形。

    solve: 解き直す側("left", "right")。それ以外の側は前に解いた結果(output/manikin/ の pickle)を使う。
    twist が None なら、胴の回しと横の曲げは右手の条件で決める(torso_from_right)。その上で左腕を調整する。
    前の結果がないとき、または楽器の置き方(YAW・PITCH・ROLL・ベルの回転角)や胴の回し・横の曲げが違うときは、その側も解く。"""
    import pickle
    import manikin as MK
    from build123d import Compound

    files = load_shapes(bell_rot)
    feat = horn_features(files)
    body = body or MK.MALE
    pose = replace(MK.HORN_SEATED, twist=twist or 0.0, side_bend=side_bend)
    key = (YAW, PITCH, roll, bell_rot, twist, side_bend)
    cp = _cache_path(body)
    cache = pickle.loads(cp.read_bytes()) if cp.is_file() else {}
    if cache.get("key") != key:
        cache = {"key": key, "left_x": cache.get("left_x")}  # 置き方が変わっても、左手の変数は初めの値に使う
    left_hand, right_hand = _hands()
    pose = replace(pose, arm_l=replace(pose.arm_l, hand=left_hand), arm_r=replace(pose.arm_r, hand=right_hand))
    right_done = False
    if twist is None:  # 右手の条件で胴を決める
        if "right" in solve or "torso" not in cache:
            right_done = True
            pose = torso_from_right(pose, feat, body, roll, verbose)
            cache["torso"] = (pose.twist, pose.side_bend)
            cache["right"] = pose.arm_r
        pose = replace(pose, twist=cache["torso"][0], side_bend=cache["torso"][1])
        if verbose:
            print(f"胴: 回し {pose.twist:.0f}°、横の曲げ {pose.side_bend:.0f}°")
    lips = _v(MK.lips_point(pose, body))
    M, T = horn_transform(feat, lips, roll=roll)
    # 右腕を先に解く(左の上腕の外転を右とそろえるため)
    torso = _v(MK.chest_location(pose, body).position) + np.array([0.0, 0.0, 250.0])  # 胸の上(右の手のひらを向ける所)
    if right_done:  # 胴を選ぶときに解いた右腕を使う
        pose = replace(pose, arm_r=cache["right"])
    elif "right" in solve or "right" not in cache:
        pose = _solve_right(pose, feat, body, M, T, torso, verbose)
        cache["right"] = pose.arm_r
    else:
        pose = replace(pose, arm_r=cache["right"])
        if verbose:
            print("右: 前の結果を使う")
    # 左手(2026-12-20 ユーザー指示): 手の形と置き方を植込の座標で決め(left_grip)、腕はその手首に届くように逆算する。
    # 肘を上げて上腕の外転を右腕とそろえ、手首が反らないように手を管の軸まわりに回す(left_raised)
    if "left" in solve or "left" not in cache:
        pose, cache["left_x"], info = left_raised(pose, feat, body, M, T, pose.arm_r.abd, cache.get("left_x"), verbose)
        cache["left"] = pose.arm_l
        if verbose:
            for line in info:
                print("  " + line)
            a = pose.arm_l
            print(f"左腕: flex {a.flex:.0f} abd {a.abd:.0f}(右 {pose.arm_r.abd:.0f}) rot {a.rot:.0f} elbow {a.elbow:.0f} pro {a.pro:.0f} "
                  f"手首の曲げ {a.hand.flex:+.0f} 尺屈 {a.hand.dev:+.0f}")
    else:
        pose = replace(pose, arm_l=cache["left"])
        if verbose:
            print("左: 前の結果を使う")
    cp.parent.mkdir(parents=True, exist_ok=True)
    cp.write_bytes(pickle.dumps(cache))
    loc = _location(M, T)
    horn = {n: Compound([files[f] for f in fs]).moved(loc) for n, fs in HORN_PARTS.items()}
    parts = MK.build_manikin(pose, body)
    if verbose:
        out, depth = bell_outside(parts["hand_r"], feat, M, T)
        print(f"  右手の表面がベルの内面より外へ出ている量: 最大 {out:.1f} mm(深さ {depth:.0f} mm)")
    return parts, horn


def left_raised(pose, feat, body, M, T, abd_aim: float, x_prev, verbose=False):
    """左の肘を上げる(2026-12-20 ユーザー指示): 上腕の外転を右腕と同じくらい(abd_aim)にし、そのぶん手首が反らないように、
    ベルを持つ手を管の軸(ベルの芯線の接線)まわりに回す。θ を振って、手首の反り(hand_flex < 0)・外転のずれ・握りの残差の
    和が最小のものをとる。戻り値: (pose, 握りの変数, 確認の文)。"""
    import manikin as MK

    up_h = M.T @ np.array([0.0, 0.0, 1.0])
    up_h = np.array([0.0, up_h[1], up_h[2]]) / np.hypot(up_h[1], up_h[2])
    open_h = M.T @ np.array([0.0, -1.0, 0.0])
    hand0 = pose.arm_l.hand
    _, _, _, _, x0 = left_grip(feat, body, hand0, up_h, x_prev, open_h)
    th0 = x0[0]

    def trial(th, xs):
        hand_l, R_h, O_h, info, xg = left_grip(feat, body, hand0, up_h, xs, open_h, theta_fix=th)
        gcost = LAST_GRIP_COST
        p = replace(pose, arm_l=replace(pose.arm_l, hand=hand_l))
        loc = {n: m[:3, 3] for n, m in MK.hand_marks_np(body, -1, hand_l).items()}
        want = {"wrist": O_h}
        for n in ("palm", "middle_mcp", "index_mcp"):
            want[n] = O_h + R_h @ loc[n]
        p, xl, el = solve_arm(p, -1, {n: (M @ q + T, 3.0) for n, q in want.items()}, body=body, aims={1: (abd_aim, 1.0)})
        a = p.arm_l
        score = 4.0 * max(0.0, -a.hand.flex) ** 2 + (a.abd - abd_aim) ** 2 + el["cost"] + 0.2 * gcost
        return score, p, xg, info, el, gcost

    best = None
    xs = np.array(x0)
    for sgn in (1.0, -1.0):  # θ0 から両側へ、前の解を初めの値にして
        xs = np.array(x0)
        worse, last = 0, None
        for k in range(0 if sgn > 0 else 1, 13):
            th = th0 + sgn * np.radians(5.0 * k)
            xs[0] = th
            r = trial(th, xs)
            xs = np.array(r[2])
            if best is None or r[0] < best[0]:
                best = (r[0], th) + r[1:]
            worse = worse + 1 if last is not None and r[0] > last else 0
            last = r[0]
            if worse >= 2:  # 2 回続けて悪くなったら、この向きはやめる(2026-12-21 高速化)
                break
            if verbose:
                a = r[1].arm_l
                print(f"    θ {np.degrees(th) % 360:5.1f}°: abd {a.abd:5.1f} 手首の曲げ {a.hand.flex:+6.1f} 尺屈 {a.hand.dev:+6.1f} 握りの残差 {r[5]:7.1f} 腕の目印 {r[4]['cost']:.1f} → {r[0]:.1f}", flush=True)
    _, th, p, xg, info, el, gcost = best
    global LAST_GRIP_COST
    LAST_GRIP_COST = gcost  # 選んだ θ の握りの残差(最後に試した θ のものではなく)
    info = info + [f"管の軸まわりの手の回転 θ {np.degrees(th) % 360:.1f}°(肘を上げる前 {np.degrees(th0) % 360:.1f}°)"]
    return p, xg, info


def _solve_left(pose, feat, body, M, T, verbose, x_prev=None):
    import manikin as MK

    def w(p):
        return M @ p + T

    left_hand = pose.arm_l.hand
    up_h = M.T @ np.array([0.0, 0.0, 1.0])
    up_h = np.array([0.0, up_h[1], up_h[2]]) / np.hypot(up_h[1], up_h[2])
    open_h = M.T @ np.array([0.0, -1.0, 0.0])
    hand_l, R_h, O_h, info, xg = left_grip(feat, body, left_hand, up_h, x_prev, open_h)
    pose = replace(pose, arm_l=replace(pose.arm_l, hand=hand_l))
    loc_marks = {n: m[:3, 3] for n, m in MK.hand_marks_np(body, -1, hand_l).items()}
    want = {"wrist": O_h}
    for n in ("palm", "middle_mcp", "index_mcp"):
        want[n] = O_h + R_h @ loc_marks[n]
    left = {n: (w(p), 3.0) for n, p in want.items()}
    pose, xl, el = solve_arm(pose, -1, left, body=body)
    if verbose:
        for line in info:
            print("  " + line)
    if verbose:
        print("左腕: " + ", ".join(f"{k}={v:.0f}" for k, v in zip([*ARM_KEYS, "hand_flex", "hand_dev"], xl))
              + "、目印のずれ " + ", ".join(f"{n} {d:.1f}" for n, d in el.items()))
    return pose, xg


# 右手の条件で胴を決めるときの負担の点数(楽な角度からのずれ ÷ 範囲 の 2 乗の和)。(楽な角度, 範囲)
RIGHT_TERMS = {"flex": (0.0, 180.0), "abd": (0.0, 180.0), "rot": (0.0, 90.0), "elbow_in": (90.0, 90.0), "pro": (0.0, 90.0),
               "hand_flex": (0.0, 70.0), "hand_dev": (0.0, 30.0)}
TRUNK_TERMS = {"twist": (0.0, 45.0), "side_bend": (0.0, 30.0), "neck_twist": (0.0, 80.0), "neck_bend": (0.0, 45.0)}
# 2026-12-21 ユーザー: 「右肩を下げる」は Z ではなく Y を減らす(右肩を後ろへ)こと。胴の回しで表す。横の曲げは使わない
TORSO_TWISTS = (0.0, 5.0, 10.0, 15.0, 20.0, 25.0, 30.0, 35.0, 40.0, 45.0)
TORSO_BENDS = (0.0,)
# 2026-12-21 ユーザー: 「右肘が 71° でも 90° に近づくならそれは高評価。そのように胴を回して、肩を後ろ(-Y)に引いて」。
# 右肘の内角が 90° にいちばん近い胴を選ぶ(回しの上限は座位の胴の回旋の可動域の目安 45°)
# 2026-12-21 ユーザー: 45° は「やりすぎた。左手の手首が折れ曲がったのはかなりのマイナス評価。20 度に戻して」→ load に戻す(回し 20° を選ぶ)
TORSO_PICK = "load"


def elbow_in(mk: dict) -> float:
    """上腕と前腕の間の角(度。肩 → 肘と手首 → 肘のなす角)。180 が伸びた腕、90 が直角。"""
    a = mk["shoulder"] - mk["elbow"]
    b = mk["wrist"] - mk["elbow"]
    return float(np.degrees(np.arccos(np.clip(a @ b / np.linalg.norm(a) / np.linalg.norm(b), -1.0, 1.0))))


def right_load(pose, body) -> tuple[float, dict]:
    """右腕と胴・首の負担の点数と、角度。"""
    import manikin as MK

    a = pose.arm_r
    ang = {"flex": a.flex, "abd": a.abd, "rot": a.rot, "elbow_in": elbow_in(MK.arm_marks_np(pose, 1, body)), "pro": a.pro,
           "hand_flex": a.hand.flex, "hand_dev": a.hand.dev,
           "twist": pose.twist, "side_bend": pose.side_bend, "neck_twist": pose.twist, "neck_bend": pose.side_bend}
    c = sum(((ang[k] - n0) / r) ** 2 for k, (n0, r) in {**RIGHT_TERMS, **TRUNK_TERMS}.items())
    return float(c), ang


def torso_from_right(pose, feat, body, roll=ROLL, verbose=True):
    """右手の条件で胴を決める(2026-12-20 ユーザー指示「まず右手の条件で胴を回して肩をそれぞれ出し、その上で左腕を調整する」)。
    胴の回し × 横の曲げの格子で右腕だけを解き、TORSO_PICK = "elbow" なら右肘の内角が 90° にいちばん近いもの、"load" なら right_load が最小のものをとる。戻り値: 胴と右腕を入れた pose。"""
    import manikin as MK

    best = None
    start = pose.arm_r
    for b in TORSO_BENDS:
        for t in TORSO_TWISTS:
            p = replace(pose, twist=t, side_bend=b, arm_r=start)
            M, T = horn_transform(feat, _v(MK.lips_point(p, body)), roll=roll)
            torso = _v(MK.chest_location(p, body).position) + np.array([0.0, 0.0, 250.0])
            right, cond = right_hand_bell(feat, M, T, torso)
            a = start
            p, xr, er = solve_arm(p, 1, right, cond, body=body, extra_starts=RIGHT_STARTS,
                                  first=(a.flex, a.abd, a.rot, a.elbow, a.pro, a.hand.flex, a.hand.dev), ok_cost=RIGHT_WARM_OK)
            c, ang = right_load(p, body)
            ok = er["cost"] < RIGHT_OK
            if verbose:
                print(f"  胴の回し {t:4.0f}° 横 {b:4.0f}°: 右肩 flex {ang['flex']:+6.1f} abd {ang['abd']:5.1f} 肘 {ang['elbow_in']:5.1f}° "
                      f"手首 {ang['hand_flex']:+5.1f}/{ang['hand_dev']:+5.1f} 点数 {c:.3f} 残差 {er['cost']:.0f}{'' if ok else '(ベルの条件を満たさない)'}", flush=True)
            key = (abs(ang["elbow_in"] - 90.0), c) if TORSO_PICK == "elbow" else (c,)
            if ok and (best is None or key < best[2]):
                best = (c, p, key)
            start = p.arm_r
        start = pose.arm_r if best is None else best[1].arm_r
    if verbose:
        print(f"右手の条件で選んだ胴: 回し {best[1].twist:.0f}°、横の曲げ {best[1].side_bend:.0f}°(点数 {best[0]:.3f}、選び方 {TORSO_PICK})")
    return best[1]


def _solve_right(pose, feat, body, M, T, torso, verbose):
    import manikin as MK

    right, cond = right_hand_bell(feat, M, T, torso)
    pose, xr, er = solve_arm(pose, 1, right, cond, body=body, extra_starts=RIGHT_STARTS)
    if verbose:
        mk = MK.arm_marks_np(pose, 1, body)
        bn = M @ feat["bell_n"]
        bc = M @ feat["bell_c"] + T
        up = np.array([0.0, 0.0, 1.0]) - bn[2] * bn
        up /= np.linalg.norm(up)
        for n in ("index_mcp", "index_tip", "thumb_cmc", "thumb_j1", "thumb_tip"):
            q = mk[n] - bc
            d = q @ bn
            r = np.interp(min(max(d, 0.0), 160.0), feat["bell_depth"], feat["bell_rin"])
            print(f"  右 {n}: 深さ {d:.0f} mm、上側の内面から {r - (q - d * bn) @ up - FINGER_R:+.1f} mm")
        nrm = mk["palm_n"] - mk["palm"]
        to_me = torso - mk["palm"]
        ang = np.degrees(np.arccos(nrm @ to_me / np.linalg.norm(nrm) / np.linalg.norm(to_me)))
        print(f"  右の手のひらの向きと体の方向の角度 {ang:.0f}°")
    if verbose:
        print("右腕: " + ", ".join(f"{k}={v:.0f}" for k, v in zip([*ARM_KEYS, "hand_flex", "hand_dev"], xr))
              + "、目印のずれ " + ", ".join(f"{n} {d:.1f}" for n, d in er.items()))
    return pose


def bell_outside(shape, feat: dict, M: np.ndarray, T: np.ndarray) -> tuple[float, float]:
    """形の表面の点(三角形分割の頂点)が、ベルの内面より外(軸から遠い側)へ出ている量の最大と、その深さ。
    リムより奥(深さ > 0)の点だけを見る。内面は深さごとの最小の半径(horn_features の bell_rin)。"""
    bn = M @ feat["bell_n"]
    bc = M @ feat["bell_c"] + T
    v = _verts(shape) - bc
    d = v @ bn
    m = (d > 0.0) & (d < 160.0)
    if not m.any():
        return 0.0, 0.0
    rho = np.linalg.norm(v[m] - np.outer(d[m], bn), axis=1)
    ex = rho - np.interp(d[m], feat["bell_depth"], feat["bell_rin"])
    i = int(ex.argmax())
    return float(max(ex[i], 0.0)), float(d[m][i])


def main(argv: list[str] | None = None) -> None:
    import manikin as MK

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--port", type=int, default=3941)
    ap.add_argument("--sex", choices=["male", "female"], default="male")
    ap.add_argument("--no-show", action="store_true")
    ap.add_argument("--twist", default="auto", help="胴の回し(度。+ は左肩が前)。auto: 右手の条件で決める")
    ap.add_argument("--bend", type=float, default=0.0, help="胴の横の曲げ(度。+ は右肩が下)")
    ap.add_argument("--bell-rot", type=float, default=BELL_ROT_DAHLIA, help="植込に対するベルの回転角(度)")
    ap.add_argument("--solve", default="", help="解き直す側をカンマ区切りで(left,right)。ほかの側は前の結果を使う")
    args = ap.parse_args(argv)

    solve = tuple(x for x in args.solve.split(",") if x)
    body, horn = build_scene(body=MK.BODIES[args.sex], solve=solve, twist=None if args.twist == "auto" else float(args.twist), side_bend=args.bend, bell_rot=args.bell_rot)
    if args.no_show:
        return
    os.environ.setdefault("OCP_VIEWER_REGISTRY", str(ROOT / f"output/viewer_registry_{args.port}"))
    from ocp_vscode import Camera

    from claude_cad.viewer import show

    names = list(body) + list(horn)
    colors = [MK.SKIN] * len(body) + [NICKEL if n.startswith(("valve", "lever")) else BRASS for n in horn]
    show(*body.values(), *horn.values(), names=names, colors=colors, port=args.port, reset_camera=Camera.KEEP)


if __name__ == "__main__":
    import with_dahlia

    with_dahlia.main()
