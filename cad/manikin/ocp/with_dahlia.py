"""マネキンに Dahlia(model202611)を持たせて表示する(2026-12-20 ユーザー指示)。

ホルンは簡素化する: マウスピース、吹込管、第 1〜3 植込(ケース)、第 1〜3 レバー、ベル(ベル + 1番管)だけ。
形は `cad/model202611/render/export_meshes.py` が書き出したメッシュ(output/render/model202611/meshes/*.stl、管体組立の
ワールド座標)を読む。メッシュが古いときは、組立を表示し直してから export_meshes.py を実行し直す。

置き方:
- マウスピースのリム(太い端)を唇の少し前に置く。マウスピース・吹込管の軸(リム → 楽器)は +Y の向きで、X 方向から
  見て 20° 下がる(YAW = 0、PITCH = 20。2026-12-20 ユーザー指示)。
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

# 吹込管(マウスピース)の軸は +Y の向きで、X 方向から見て 20° 下がる(楽器が口から下へ。2026-12-20 ユーザー指示)。
# ROLL は軸まわりの回転
YAW, PITCH, ROLL = 0.0, 20.0, 225.0
LIP_GAP = 8.0  # 唇からリムまで(前へ)
PAD_Z = -7.0  # 指当ての面(植込の座標の z)から指先の球の中心まで
PAD_Y = 72.0  # 指当ての上の、指先を置く位置(植込の座標の y)
PAD_SIDE = 1  # 指先を乗せる指当ての面: -1 は植込のキャップ側(z の小さい側)、+1 はその反対
THUMB_IN = 10.0  # 右の親指の付け根(CMC)をリムからこれより奥へ
FINGER_R, CORNER_GAP = 10.0, 2.0  # 内面の条件: 指の関節の目印は内面から FINGER_R、手のひらの角は CORNER_GAP 内側に


MCP_GAP = 12.0  # 左の指の付け根の関節の中心から管の表面まで


def _hands():
    import manikin as MK

    # 右手: 指 4 本はほぼ真っ直ぐで閉じ、親指は人差し指にそろえる
    right = MK.Hand(
        fingers={f: MK.curled(5.0, 5.0, 2.0, 0.0) for f in ("index", "middle", "ring", "little")},
        thumb=MK.Thumb(abd=5.0, opp=0.0, flex=(0.0, 5.0, 0.0)),
    )
    # 左手: 小指も丸める(3 本の曲げと親指は逆算)。指全体で C 字に管を囲む
    left = MK.Hand(
        fingers={"index": MK.curled(40, 50, 18, 2.0), "middle": MK.curled(40, 50, 18), "ring": MK.curled(40, 50, 18, -2.0), "little": MK.curled(60, 60, 25, -4.0)},
        thumb=MK.Thumb(abd=45.0, opp=40.0, flex=(5.0, 10.0, 10.0)),
    )
    return left, right


# ---------------------------------------------------------------- ホルン
def _stl(name: str):
    from build123d import import_stl

    path = MESHES / f"{name}.stl"
    if not path.is_file():
        sys.exit(f"{path} がありません。cad/model202611/render/export_meshes.py で書き出してください")
    return import_stl(str(path))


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
    rimw = _verts(_stl("bell_rim_wire"))
    bc = rimw.mean(0)
    bn = np.linalg.svd(rimw - bc)[2][2]
    tube = _verts(shapes["bell03_branch1_wall"]).mean(0)
    if (tube - bc) @ bn < 0:  # 奥(1番管の側)向きに
        bn = -bn
    plates = {i: _verts(_stl(f"lever{i}_finger_plate")) for i in (1, 2, 3, 4)}
    face = plates[1][:, 2].min() + PAD_Z if PAD_SIDE < 0 else plates[1][:, 2].max() - PAD_Z
    pads = {i: np.array([plates[i][:, 0].mean(), PAD_Y, face]) for i in (1, 2, 3)}
    thumb = plates[4].mean(0) + np.array([0.0, 0.0, 9.0])
    # 左手で握るベルの管: 第 1〜3 の指当ての先(y ≈ 80)のすぐ外側を x の向きに横切る所(|x| < 15)
    bw = _verts(shapes["bell03_bell_wall"])
    sel = bw[(np.abs(bw[:, 0]) < 15) & (bw[:, 1] > 70) & (bw[:, 1] < 115) & (bw[:, 2] > 25) & (bw[:, 2] < 75)]
    grip_c = np.array([0.0, (sel[:, 1].min() + sel[:, 1].max()) / 2, (sel[:, 2].min() + sel[:, 2].max()) / 2])
    grip_r = (sel[:, 2].max() - sel[:, 2].min()) / 2
    # ベルの内径(深さごとの最小の半径)。1番管へ分かれる所より奥は使わない
    bv = _verts(shapes["bell03_bell_wall"])
    s = (bv - bc) @ bn
    r = np.linalg.norm((bv - bc) - np.outer(s, bn), axis=1)
    depth = np.array([d for d in np.arange(0.0, 161.0, 2.0) if (np.abs(s - d) < 1.5).any()])  # 頂点のない深さは飛ばす
    rin = np.array([r[np.abs(s - d) < 1.5].min() for d in depth])
    return {"rim": rim, "axis": ax, "bell_c": bc, "bell_n": bn, "pads": pads, "thumb": thumb, "bell_depth": depth, "bell_rin": rin, "grip_c": grip_c, "grip_r": grip_r}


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
LO = np.array([-40, -20, -60, 0, -30, -60, -30], float)
HI = np.array([150, 120, 100, 150, 160, 70, 40], float)


def _v(v) -> np.ndarray:
    return np.array([v.X, v.Y, v.Z])


def _with(arm, x):
    hand = replace(arm.hand, **dict(zip(HAND_KEYS, x[5:])))
    return replace(arm, **dict(zip(ARM_KEYS, x[:5])), hand=hand)


FINGER_LO, FINGER_HI = np.array([25.0, 35.0]), np.array([95.0, 110.0])  # 逆算する指の曲げ(MCP, PIP)の範囲。下限は軽く握る形(C 字)
DIP_RATIO = 0.6  # 逆算する指の DIP = PIP × これ
THUMB_LO, THUMB_HI = np.array([0.0, -10.0, 0.0]), np.array([80.0, 90.0, 70.0])  # 逆算する親指の外転・対立・曲げの範囲


def solve_arm(pose, side: int, targets: dict[str, tuple[np.ndarray, float]], penalty=None, body=None, fingers: tuple = (), thumb: bool = False):
    """targets: 目印の名前 → (ワールドの位置, 重み)。腕・手首の 7 つの角度を最小二乗で決める。
    penalty: 目印(名前 → ワールドの位置)から、0 にしたい残差の配列を返す関数(ベルの内面の条件など)。
    fingers: 曲げも逆算する指の名前。その指の MCP・PIP を共通の 2 つの値にし(DIP = PIP × DIP_RATIO)、角度と一緒に決める。
    thumb: 親指の外転・対立・曲げ(CMC = 曲げ × 0.3、MCP = 曲げ、IP = 曲げ × 0.8)も決める。"""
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
        x0 = np.concatenate([x0, [t0.abd, t0.opp, t0.flex[1]]])
        lo, hi = np.concatenate([lo, THUMB_LO]), np.concatenate([hi, THUMB_HI])

    def pose_of(x):
        a = _with(arm0, x[:7])
        if fingers:
            fs = dict(a.hand.fingers)
            for f in fingers:
                fs[f] = replace(fs[f], flex=(x[7], x[8], DIP_RATIO * x[8]))
            a = replace(a, hand=replace(a.hand, fingers=fs))
        if thumb:
            ab, op, fl = x[nf : nf + 3]
            a = replace(a, hand=replace(a.hand, thumb=replace(a.hand.thumb, abd=ab, opp=op, flex=(0.3 * fl, fl, 0.8 * fl))))
        return replace(pose, arm_r=a) if side > 0 else replace(pose, arm_l=a)

    def res(x):
        mk = MK.arm_marks(pose_of(x), side, body)
        r = [w * (_v(mk[n]) - p) for n, (p, w) in targets.items()]
        if penalty is not None:
            r.append(penalty({n: _v(v) for n, v in mk.items()}))
        return np.concatenate(r + [0.05 * (x - x0)])  # 初めの姿勢から離れすぎない

    # 初めの値を何通りか試し、残差の一番小さい解をとる(局所解に落ちないように)
    d0 = [(0, 30, 0, 0, 0, 0, 0), (-10, 40, -20, 20, 60, 0, 0)]
    starts = [x0] + [x0 + np.array(list(d) + [0.0] * (len(x0) - 7)) for d in d0]
    sol = min((least_squares(res, np.clip(x, lo, hi), bounds=(lo, hi), diff_step=1e-3) for x in starts), key=lambda r: r.cost)
    mk = MK.arm_marks(pose_of(sol.x), side, body)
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

    def cond(mk):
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

    return {}, cond


# ---------------------------------------------------------------- 実行
def build_scene(verbose: bool = True, roll: float = ROLL, body=None) -> tuple[dict, dict]:
    """(マネキンの部位, ホルンの部品)。どちらも 名前 → 形。"""
    import manikin as MK
    from build123d import Compound

    files = {f: _stl(f) for fs in HORN_PARTS.values() for f in fs}
    feat = horn_features(files)
    body = body or MK.MALE
    pose = MK.HORN_SEATED
    lips = _v(MK.lips_point(pose, body))
    M, T = horn_transform(feat, lips, roll=roll)

    def w(p):
        return M @ p + T

    pads = {i: w(p) for i, p in feat["pads"].items()}
    # 左手(2026-12-20 ユーザー指示): ベルの管を握り、人差し指・中指・薬指は丸めて先を第 1〜3 の指当てに乗せ、
    # 親指は管の内側に添える。指の付け根(MCP)は管に沿わせ(手首を回す)、3 本の指の曲げる面(関節の並ぶ面)は
    # 対応する指当ての中央線(植込の座標で x 一定の面)に一致させる
    gc, gr = feat["grip_c"], feat["grip_r"]
    left = {f"{f}_tip": (pads[i], 1.0) for i, f in ((1, "index"), (2, "middle"), (3, "ring"))}
    plate_x = {f: feat["pads"][i][0] for i, f in ((1, "index"), (2, "middle"), (3, "ring"))}
    hand_keys = [f"{f}_{j}" for f in ("index", "middle", "ring", "little") for j in ("mcp", "m0", "j1", "m1", "j2", "m2", "tip")]
    thumb_keys = ["thumb_cmc", "thumb_m0", "thumb_j1", "thumb_m1", "thumb_j2", "thumb_m2", "thumb_tip"]

    def tube_dist(h):
        return np.hypot(h[1] - gc[1], h[2] - gc[2])  # 管の軸(x の向き)からの距離

    def left_cond(mk):
        out = []
        for f, x in plate_x.items():
            for j in ("mcp", "j1", "j2", "tip"):
                h = M.T @ (mk[f"{f}_{j}"] - T)  # 植込の座標
                out.append(1.5 * (h[0] - x))  # 指の曲げる面 = 指当ての中央線の面
            out.append(1.5 * (tube_dist(M.T @ (mk[f"{f}_mcp"] - T)) - (gr + MCP_GAP)))  # 付け根を管に沿わせる
        # 指・親指は管に入らない(管の軸から 管の半径 + 指の半径 より外)。管が真っ直ぐとみなせる |x| < 60 だけ
        for n in hand_keys + thumb_keys + [f"palm_c{i}" for i in range(8)]:
            h = M.T @ (mk[n] - T)
            gap = CORNER_GAP if n.startswith("palm") else FINGER_R
            out.append(8.0 * max(0.0, gr + gap - tube_dist(h)) if abs(h[0]) < 60.0 else 0.0)  # 残差の数は一定に
        # 親指は管の内側(-y)に添える: 先と IP 関節を管の表面に接させ、C 字に囲む
        for n, wgt in (("thumb_tip", 1.0), ("thumb_j2", 0.7)):
            h = M.T @ (mk[n] - T)
            out.append(wgt * (tube_dist(h) - (gr + FINGER_R)))
            out.append(0.5 * wgt * max(0.0, h[1] - gc[1]))  # 管の中心より内側(-y)
        return np.array(out)

    left_hand, right_hand = _hands()
    pose = replace(pose, arm_l=replace(pose.arm_l, hand=left_hand), arm_r=replace(pose.arm_r, hand=right_hand))
    pose, xl, el = solve_arm(pose, -1, left, left_cond, body=body, fingers=("index", "middle", "ring"), thumb=True)
    if verbose:
        mk = {n: _v(v) for n, v in MK.arm_marks(pose, -1, body).items()}
        c = left_cond(mk) / 1.5
        th = M.T @ (mk["thumb_tip"] - T)
        hs = [M.T @ (mk[n] - T) for n in hand_keys + thumb_keys]
        inside = max(gr + FINGER_R - tube_dist(h) for h in hs if abs(h[0]) < 60.0)
        print(f"  親指の先: 管の表面から {tube_dist(th) - gr - FINGER_R:+.1f} mm(指の中心から), y = {th[1] - gc[1]:+.1f}。目印の管への入り込み 最大 {max(inside, 0.0):.1f} mm")
        for k, f in enumerate(plate_x):
            dev = c[k * 5 : k * 5 + 4]
            print(f"  {f}: 関節の中央線の面からのずれ [mm] " + " ".join(f"{d:+.1f}" for d in dev) + f"、付け根と管の表面 {c[k * 5 + 4] + MCP_GAP:.1f}")
    torso = _v(MK.chest_location(pose, body).position) + np.array([0.0, 0.0, 250.0])
    right, cond = right_hand_bell(feat, M, T, torso)
    pose, xr, er = solve_arm(pose, 1, right, cond, body=body)
    if verbose:
        mk = {n: _v(v) for n, v in MK.arm_marks(pose, 1, body).items()}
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
    for tag, x, e in (("左", xl, el), ("右", xr, er)):
        ang = ", ".join(f"{k}={v:.0f}" for k, v in zip([*ARM_KEYS, "hand_flex", "hand_dev", "finger_mcp", "finger_pip", "thumb_abd", "thumb_opp", "thumb_flex"], x))
        if verbose:
            print(f"{tag}腕: {ang}")
            print("  目印のずれ [mm]: " + ", ".join(f"{n} {d:.1f}" for n, d in e.items()))

    loc = _location(M, T)
    horn = {n: Compound([files[f] for f in fs]).moved(loc) for n, fs in HORN_PARTS.items()}
    parts = MK.build_manikin(pose, body)
    if verbose:
        out, depth = bell_outside(parts["hand_r"], feat, M, T)
        print(f"  右手の表面がベルの内面より外へ出ている量: 最大 {out:.1f} mm(深さ {depth:.0f} mm)")
    return parts, horn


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
    args = ap.parse_args(argv)

    body, horn = build_scene(body=MK.BODIES[args.sex])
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
