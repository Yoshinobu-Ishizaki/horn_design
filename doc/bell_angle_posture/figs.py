"""bell_angle_posture.md の図を作る。

入力: output/manikin/bell_angle/sweep_<名前>.json(cad/manikin/ocp/bell_angle_study.py sweep の結果)
出力: doc/bell_angle_posture/fig/*.png

    uv run python doc/bell_angle_posture/figs.py
"""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from mpl_toolkits.mplot3d.art3d import Poly3DCollection  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "cad" / "manikin" / "ocp"))
sys.path.insert(0, str(ROOT / "cad" / "bell03" / "tools"))

import bell_angle_study as BA  # noqa: E402
import manikin as MK  # noqa: E402
import with_dahlia as WD  # noqa: E402

FIG = HERE / "fig"
plt.rcParams["font.family"] = ["Noto Sans CJK JP", "DejaVu Sans"]
COLORS = {5.0: "#1f77b4", 15.0: "#2ca02c", 30.0: "#d62728"}
SEXES = {"male": ("体格 A(男性の平均)", MK.MALE, "-"), "female": ("体格 B(女性の平均)", MK.FEMALE, "--")}


def load() -> dict:
    """{体格: {回転角: sweep の結果}}"""
    out = {}
    for sex, (_, body, _) in SEXES.items():
        d = {}
        for ang in BA.ANGLES:
            p = BA.out_dir(body) / f"sweep_{BA.NAMES[ang]}.json"
            if p.is_file():
                d[ang] = json.loads(p.read_text())
        if d:
            out[sex] = d
    return out


def best_row(d: dict) -> dict:
    return min(d["rows"], key=lambda r: r["cost"])


def curves(data: dict) -> None:
    """胴の回旋に対する、点数・肘・手首(実線 = 体格 A、破線 = 体格 B)。"""
    panels = [("cost", "負担の点数(★ = 最小)", None), ("elbow_r", "右肘の内角 [°](楽なのは 90)", 90),
              ("elbow_l", "左肘の内角 [°](楽なのは 90)", 90), ("shoulder_flex_r", "右肩の屈曲 [°](負 = 後ろへ引く)", 0),
              ("pro_l", "左前腕の回内 [°](負 = 回外)", 0), ("shoulder_abd_l", "左肩の外転 [°]", 0),
              ("wrist_dev_l", "左手首の尺屈 [°]", 0), ("wrist_flex_l", "左手首の屈曲 [°](負 = 背屈)", 0)]
    fig, axs = plt.subplots(2, 4, figsize=(19, 8))
    for sex, d in data.items():
        lab0, _, ls = SEXES[sex]
        for ang, dd in d.items():
            rows = sorted(dd["rows"], key=lambda r: r["twist"])
            t = [r["twist"] for r in rows]
            c = COLORS[ang]
            for ax, (k, _, _) in zip(axs.flat, panels):
                v = [r["cost"] if k == "cost" else r["angles"][k] for r in rows]
                ax.plot(t, v, "o" + ls, color=c, ms=4, label=f"ベル {ang:.0f}°・{lab0}")
            b = best_row(dd)
            axs[0, 0].plot(b["twist"], b["cost"], "*", color=c, ms=15, mec="k" if sex == "female" else c)
    for ax, (_, ttl, ref) in zip(axs.flat, panels):
        ax.set_title(ttl)
        ax.set_xlabel("胴の回旋 [°](左肩が前、右肩が後ろ)")
        ax.grid(alpha=0.3)
        if ref is not None:
            ax.axhline(ref, color="k", lw=0.8, ls=":")
    axs[0, 0].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(FIG / "curves.png", dpi=100)
    plt.close(fig)


def breakdown(data: dict) -> None:
    """選んだ姿勢の、点数の内訳(積み上げ棒)。"""
    groups = {
        "右肩": ["shoulder_flex_r", "shoulder_abd_r", "shoulder_rot_r"],
        "右肘・前腕": ["elbow_r", "pro_r"],
        "右手首": ["wrist_flex_r", "wrist_dev_r"],
        "左肩": ["shoulder_flex_l", "shoulder_abd_l", "shoulder_rot_l"],
        "左肘・前腕": ["elbow_l", "pro_l"],
        "左手首": ["wrist_flex_l", "wrist_dev_l"],
        "胴・首": ["twist", "side_bend", "neck_twist", "neck_bend"],
    }
    fig, ax = plt.subplots(figsize=(9, 4.5))
    labels, rows = [], []
    for sex, d in data.items():
        for ang, dd in d.items():
            b = best_row(dd)
            labels.append(f"{'A' if sex == 'male' else 'B'}・{ang:.0f}°\n回旋 {b['twist']:.0f}°")
            rows.append(b)
    bottom = np.zeros(len(rows))
    cmap = plt.get_cmap("tab10")
    for i, (g, keys) in enumerate(groups.items()):
        v = np.array([sum(r["parts"][k] for k in keys) for r in rows])
        ax.bar(labels, v, bottom=bottom, color=cmap(i), label=g)
        bottom += v
    ax.set_ylabel("負担の点数")
    ax.set_title("体格・ベルの回転角ごとの、選んだ姿勢の点数の内訳")
    ax.legend(bbox_to_anchor=(1.02, 1), loc="upper left")
    fig.tight_layout()
    fig.savefig(FIG / "breakdown.png", dpi=100)
    plt.close(fig)


def _tris(shape, tol=2.0):
    v, t = shape.tessellate(tol, 0.5)
    v = np.array([[q.X, q.Y, q.Z] for q in v])
    return v[np.array(t)] if len(t) else np.zeros((0, 3, 3))


def scene(ang: float, row: dict, body):
    """回転角と sweep の 1 行から、マネキンと楽器の三角形の列 (三角形, 色, pose)。"""
    from build123d import Compound

    S = BA.Setup(ang, body)
    pose = replace(S.pose0, twist=row["twist"], side_bend=row["side_bend"], arm_l=BA._arm_from(row["arm_l"], S.pose0.arm_l),
                   arm_r=BA._arm_from(row["arm_r"], S.pose0.arm_r))
    parts = MK.build_manikin(pose, body)
    loc = WD._location(np.array(row["M"]), np.array(row["T"]))
    horn = {n: Compound([S.files[f] for f in fs]).moved(loc) for n, fs in WD.HORN_PARTS.items()}
    T, C = [], []
    for n, s in parts.items():
        tr = _tris(s)
        T.append(tr)
        C += [(0.91, 0.77, 0.63)] * len(tr)
    for n, s in horn.items():
        tr = _tris(s)
        T.append(tr)
        C += [(0.75, 0.75, 0.78) if n.startswith(("valve", "lever")) else (0.85, 0.65, 0.2)] * len(tr)
    return np.concatenate(T), np.array(C), pose


def views(data: dict) -> None:
    """選んだ姿勢を上(+Z)と前(+Y)から。行 = 体格 × 向き、列 = 回転角。"""
    angs = list(BA.ANGLES)
    nrow = 2 * len(data)
    fig = plt.figure(figsize=(4.2 * len(angs), 4.2 * nrow))
    light = np.array([0.3, -0.5, 0.8]) / np.linalg.norm([0.3, -0.5, 0.8])
    for si, (sex, d) in enumerate(data.items()):
        lab0, body, _ = SEXES[sex]
        for j, ang in enumerate(angs):
            if ang not in d:
                continue
            row = best_row(d[ang])
            T, C, pose = scene(ang, row, body)
            n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
            n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9
            sh = 0.4 + 0.6 * np.abs(n @ light)
            keep = T[:, :, 2].max(axis=1) > 450  # 脚は省く
            for i, (ttl, el, az) in enumerate((("上から", 90, -90), ("前から", 0, 90))):
                ax = fig.add_subplot(nrow, len(angs), (2 * si + i) * len(angs) + j + 1, projection="3d", proj_type="ortho")
                ax.add_collection3d(Poly3DCollection(T[keep], facecolors=C[keep] * sh[keep, None], edgecolor="none"))
                cx, cy, cz, R = 0.0, 150.0, 1000.0, 420
                ax.set_xlim(cx - R, cx + R)
                ax.set_ylim(cy - R, cy + R)
                ax.set_zlim(cz - R, cz + R)
                ax.set_box_aspect((1, 1, 1))
                ax.view_init(el, az)
                ax.set_axis_off()
                a = row["angles"]
                ax.set_title(f"{lab0}・ベル {ang:.0f}°・胴の回旋 {row['twist']:.0f}°({ttl})\n"
                             f"右肘 {a['elbow_r']:.0f}°、左肘 {a['elbow_l']:.0f}°、左手首の尺屈 {a['wrist_dev_l']:+.0f}°", fontsize=9)
    fig.tight_layout()
    fig.savefig(FIG / "views.png", dpi=70)
    plt.close(fig)


def table(data: dict) -> str:
    lines = ["| 体格 | ベル | 胴の回旋 | 点数 | 右肩 屈曲 / 外転 | 右肘 | 右手首 屈曲 / 尺屈 | 左肩 屈曲 / 外転 | 左肘 | 左前腕 回内 | 左手首 屈曲 / 尺屈 |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for sex, d in data.items():
        for ang, dd in d.items():
            b = best_row(dd)
            for r in sorted(dd["rows"], key=lambda q: q["twist"]):
                a = r["angles"]
                mark = " ★" if r is b else ""
                lines.append(f"| {'A' if sex == 'male' else 'B'} | {ang:.0f}° | {r['twist']:.0f}°{mark} | {r['cost']:.2f} | "
                             f"{a['shoulder_flex_r']:+.0f} / {a['shoulder_abd_r']:.0f} | {a['elbow_r']:.0f}° | {a['wrist_flex_r']:+.0f} / "
                             f"{a['wrist_dev_r']:+.0f} | {a['shoulder_flex_l']:+.0f} / {a['shoulder_abd_l']:.0f} | {a['elbow_l']:.0f}° | "
                             f"{a['pro_l']:+.0f} | {a['wrist_flex_l']:+.0f} / {a['wrist_dev_l']:+.0f} |")
    return "\n".join(lines)


def contact_table(data: dict) -> str:
    """選んだ姿勢の左手の当たり方(left_grip の確認の文から)。"""
    import re

    lines = ["| 体格・ベル・回旋 | 点数の幅 | ヒレ–吹込管 | ヒレ–ベル | 親指の基節–吹込管 | 指先の長手 | 握りの残差 |", "|---|---|---|---|---|---|---|"]
    for sex, d in data.items():
        for ang, dd in d.items():
            b = best_row(dd)
            info = "\n".join(b["info"])

            def num(pat):
                m = re.search(pat, info)
                return m.group(1) if m else "?"

            sp = b.get("spread")
            lines.append(f"| {'A' if sex == 'male' else 'B'}・{ang:.0f}°・{b['twist']:.0f}° | "
                         f"{'' if not sp else f'{sp[0]:.2f}〜{sp[1]:.2f}'} | {num(r'ヒレと吹込管の表面: 最も近い所 ([+-][0-9.]+)')} | "
                         f"{num(r'ヒレとベルの管体の表面: 最も近い所 ([+-][0-9.]+)')} | {num(r'親指の基節.*?表面: ([+-][0-9.]+)')} | "
                         f"{num(r'index: 先と指板のねらい [0-9.]+ mm\(長手 ([+-][0-9.]+)')} | {b['grip_cost']:.0f} |")
    return "\n".join(lines)


def _mp_axis(sh) -> np.ndarray:
    """マウスピースの軸(組立の座標)。リム(太い端)から吹込管の側への向き。with_dahlia.horn_features と同じ求め方。"""
    mp = WD._verts(sh["mp_D176L28T45"])
    c = mp.mean(0)
    ax = np.linalg.svd(mp - c)[2][0]
    t = (mp - c) @ ax
    radial = np.linalg.norm((mp - c) - np.outer(t, ax), axis=1)
    if radial[t < t.min() + 3].max() < radial[t > t.max() - 3].max():
        ax = -ax
    return ax


def instrument() -> None:
    """モデル楽器の、ベルの回転角 5・15・30° の違い。-Z の側から見て(組立の座標の XY 面へ投影)、吹込管の軸を横(マウスピースを左)に
    そろえる。吹込管とベルは 3 つで同じ形に見え、バルブ部とレバーが回る。
    補助線: バルブ部に固定の基準の向き(回転角 0° のときのベルの直管部の向き)と、ベルの直管部の向き、回転の中心。"""
    from matplotlib.collections import PolyCollection
    from matplotlib.patches import Arc

    from make_centerline import geometry

    cdes = np.asarray(geometry()["c"], float)  # 設計の座標での回転の中心(ベルの曲がりの内側の円の中心)
    fixed = ["valve1_case", "valve2_case", "valve3_case", "lever1", "lever2", "lever3",
             "lever1_finger_plate", "lever2_finger_plate", "lever3_finger_plate"]
    moving = ["bell03_bell_wall", "bell03_branch1_wall", "mouthpipe_wall", "mp_D176L28T45"]

    def proj(v):  # -Z の側から見る: 画面の横 = -X、縦 = Y
        return np.stack([-v[..., 0], v[..., 1]], axis=-1)

    fig, axs = plt.subplots(1, len(BA.ANGLES), figsize=(5.4 * len(BA.ANGLES), 5.8))
    for ax, ang in zip(axs, BA.ANGLES):
        sh = WD.load_shapes(ang)
        M = WD.bell_matrix(ang)
        P = proj((M @ np.array([cdes[0], cdes[1], 0.0, 1.0]))[:3])  # 回転の中心
        a2 = proj(_mp_axis(sh))
        phi = -np.arctan2(a2[1], a2[0])  # 吹込管の軸を画面の +横へ
        Rm = np.array([[np.cos(phi), -np.sin(phi)], [np.sin(phi), np.cos(phi)]])

        def rot(q, Rm=Rm, P=P):  # 回転の中心まわりに回し、回転の中心を原点に
            return (np.asarray(q) - P) @ Rm.T

        for names, fc in ((moving, (0.85, 0.65, 0.2)), (fixed, (0.40, 0.40, 0.48))):
            for n in names:
                tr = _tris(sh[n], 1.0)
                ax.add_collection(PolyCollection(rot(proj(tr)), facecolors=[fc], edgecolors="none", alpha=0.4))
        d = M[:3, :3] @ np.array([0.0, 1.0, 0.0])  # ベルの直管部の向き(リムから奥へ)
        rim = rot(proj(WD._verts(sh["bell_rim_wire"]).mean(0)))
        ref = Rm @ np.array([0.0, 1.0])  # 回転角 0° のときの直管部の向き(バルブ部に固定。バルブ部と一緒に回って見える)
        bd = Rm @ proj(d)
        bd = bd / np.linalg.norm(bd)
        # 基準の向きの線は第 2 レバーの中央を通す(2026-12-21 ユーザー指示)。ベルの直管部の向きを第 2 レバーへ平行に移し、そこに角度の弧
        lv2 = np.concatenate([WD._verts(sh["lever2"]), WD._verts(sh["lever2_finger_plate"])])
        c2 = rot(proj(0.5 * (lv2.min(0) + lv2.max(0))))
        ax.plot(*np.array([c2 - ref * 330, c2 + ref * 110]).T, "--", color="0.25", lw=1.2)
        ax.plot(*np.array([rim - bd * 60, rim + bd * 330]).T, "-", color="#b03020", lw=1.6)
        ax.plot(*np.array([c2 - bd * 330, c2 + bd * 110]).T, ":", color="#b03020", lw=1.2)  # ベルの直管部の向きを第 2 レバーへ平行に移したもの
        ax.plot(*rim, "o", color="#b03020", ms=5)
        ax.plot(*c2, "o", color="0.25", ms=4)
        ax.plot(0, 0, "ko", ms=4)
        t0 = np.degrees(np.arctan2(-ref[1], -ref[0]))
        t1 = np.degrees(np.arctan2(-bd[1], -bd[0]))
        lo, hi = min(t0, t1), max(t0, t1)
        R = 230.0
        ax.add_patch(Arc(c2, 2 * R, 2 * R, theta1=lo, theta2=hi, color="#b03020", lw=1.5))
        mid = np.radians((lo + hi) / 2)
        ax.text(*(c2 + (R + 26) * np.array([np.cos(mid), np.sin(mid)])), f"{ang:.0f}°", color="#b03020", fontsize=14,
                ha="center", va="center")
        ax.text(*(c2 + np.array([10, 6])), "第 2 レバー", fontsize=8, color="0.25")
        ax.text(6, 8, "回転の中心", fontsize=8)
        ax.text(*(rim + np.array([10, -22])), "リムの中心", fontsize=8, color="#b03020")
        ax.set_title(f"ベルの回転角 {ang:.0f}°", fontsize=12)
        ax.set_aspect("equal")
        ax.set_xlim(-330, 330)
        ax.set_ylim(-420, 280)
        ax.set_xticks([])
        ax.set_yticks([])
    fig.text(0.5, 0.01, "-Z の側から見た図。吹込管の軸を横(マウスピースを左)にそろえた。黄: ベル・吹込管・マウスピース(3 つで同じ)。"
             "\n灰色: バルブ部とレバー。灰色の破線: 第 2 レバーの中央を通る、バルブ部に固定した基準の向き(回転角 0° の直管部の向き)。赤の線: ベルの直管部の向き(点線はそれを第 2 レバーへ平行に移したもの)。",
             ha="center", fontsize=9)
    fig.tight_layout(rect=(0, 0.06, 1, 0.97))
    fig.savefig(FIG / "bell_angles.png", dpi=90)
    plt.close(fig)


def joints() -> None:
    """負担の点数の各項が、人体モデルのどの動きかを示す図。灰色 = 0°(楽な角度の基準)、肌色 = 正の向き、青 = 負の向き。"""
    A = MK.Arm
    base = MK.STANDING
    elb90 = dict(elbow=90.0)

    def arm(**kw):
        return replace(base, arm_r=A(**{**dict(flex=0.0, abd=5.0, rot=0.0, elbow=5.0, pro=0.0), **kw}))

    def hand(flex=0.0, dev=0.0, **kw):
        p = arm(**kw)
        return replace(p, arm_r=replace(p.arm_r, hand=replace(p.arm_r.hand, flex=flex, dev=dev)))

    side, front, top = (0, 0), (0, 90), (90, -90)
    sh = np.array([179.0, 0.0, 1345.0])  # 立ち姿勢の右肩
    wr = np.array([204.0, 238.0, 1062.0])  # 肘 90° のときの右手首
    panels = [
        ("肩の屈曲", "正: 腕を前へ上げる / 負: 後ろへ引く。横から", arm(), arm(flex=60), arm(flex=-30), side, sh + [0, 100, -220], 380, False),
        ("肩の外転", "正: 腕を横へ上げる。前から", arm(abd=5), arm(abd=60), None, front, sh + [120, 0, -220], 380, False),
        ("肩の回旋", "正: 内旋(前腕が体の前を内側へ) / 負: 外旋。肘 90° で上から", arm(**elb90), arm(rot=45, **elb90), arm(rot=-35, **elb90), top,
         np.array([120.0, 120.0, 1062.0]), 300, False),
        ("肘の内角", "上腕と前腕のなす角。90° が楽(直角)。横から", arm(), arm(elbow=90), None, side, np.array([190.0, 100.0, 1130.0]), 330, False),
        ("前腕の回内・回外", "正: 回内(手のひらが下へ) / 負: 回外(上へ)。肘 90° で前から(手の先の側)", arm(**elb90), arm(pro=60, **elb90),
         arm(pro=-60, **elb90), (12, 90), wr + [0, 40, 0], 190, "spread"),
        ("手首の屈曲・背屈", "正: 屈曲(手のひらの側へ) / 負: 背屈(甲の側へ)。肘 90° で上から", hand(**elb90), hand(flex=50, **elb90),
         hand(flex=-50, **elb90), top, wr + [-20, 60, 0], 150, "arm"),
        ("手首の尺屈・橈屈", "正: 尺屈(小指の側へ) / 負: 橈屈(親指の側へ)。肘 90° で横から", hand(**elb90), hand(dev=25, **elb90),
         hand(dev=-20, **elb90), side, wr + [0, 60, -10], 150, "arm"),
        ("胴の回旋・首の回旋", "正: 左肩が前、右肩が後ろ。頭は首で打ち消して前向き。上から", base, replace(base, twist=30), None, top,
         np.array([0.0, 0.0, 1300.0]), 230, "whole"),
    ]
    light = np.array([0.3, -0.5, 0.8]) / np.linalg.norm([0.3, -0.5, 0.8])
    fig = plt.figure(figsize=(16, 8.8))
    for k, (ttl, sub, p0, p1, p2, (el, az), c, R, whole) in enumerate(panels):
        ax = fig.add_subplot(2, 4, k + 1, projection="3d", proj_type="ortho")
        for pose, col, alpha in ((p0, (0.75, 0.75, 0.75), 0.35), (p2, (0.45, 0.6, 0.9), 0.75), (p1, (0.91, 0.72, 0.55), 0.95)):
            if pose is None:
                continue
            parts = MK.build_manikin(pose)
            if whole == "whole":
                keys = [n for n in parts if not n.startswith(("leg", "pelvis"))]
            elif whole == "spread":
                keys = ["forearm_r", "hand_r"]
            elif whole == "arm" or pose is not p1:
                keys = ["upper_arm_r", "forearm_r", "hand_r"]
            else:
                keys = ["torso", "neck", "head", "upper_arm_r", "forearm_r", "hand_r"]
            T = np.concatenate([_tris(parts[n], 3.0) for n in keys])
            if whole == "spread":  # 前腕の回内・回外: 3 つを横に並べる(前から見て重ならないように)
                off = {id(p0): 0.0, id(p1): -120.0, id(p2): 120.0}[id(pose)]
                T = T + np.array([off, 0.0, 0.0])
                lab = {id(p0): "0°", id(p1): "回内 +60°", id(p2): "回外 -60°"}[id(pose)]
                ax.text(wr[0] + off, wr[1] + 200, wr[2] - 90, lab, fontsize=8, ha="center")
            if whole == "whole":  # 胴の回旋: 両肩を結ぶ線
                a, b = MK.arm_marks_np(pose, 1)["shoulder"], MK.arm_marks_np(pose, -1)["shoulder"]
                ax.plot([a[0], b[0]], [a[1], b[1]], [1560, 1560], "-", color=np.array(col) * 0.6, lw=3, zorder=10)
            n_ = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
            n_ /= np.linalg.norm(n_, axis=1)[:, None] + 1e-9
            shd = 0.45 + 0.55 * np.abs(n_ @ light)
            ax.add_collection3d(Poly3DCollection(T, facecolors=np.array(col)[None, :] * shd[:, None], edgecolor="none", alpha=alpha))
        ax.set_xlim(c[0] - R, c[0] + R)
        ax.set_ylim(c[1] - R, c[1] + R)
        ax.set_zlim(c[2] - R, c[2] + R)
        ax.set_box_aspect((1, 1, 1))
        ax.view_init(el, az)
        ax.set_axis_off()
        ax.set_title(f"{ttl}\n{sub}", fontsize=9)
    fig.text(0.5, 0.01, "右腕で示す。灰色: 0°(基準)、肌色: 正の向き、青: 負の向き。体は +Y を向き、右手側が +X。", ha="center", fontsize=10)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(FIG / "joints.png", dpi=80)
    plt.close(fig)


LEFT_KEYS = ("pro_l", "wrist_flex_l", "wrist_dev_l")  # 左の前腕と手首(回転角の影響が出る所)


def left_sub(r: dict) -> float:
    """左の前腕・手首の点数(負担の点数のうち LEFT_KEYS の和)。"""
    return sum(r["parts"][k] for k in LEFT_KEYS)


def forearm_wrist(data: dict) -> None:
    """左前腕の回内(横)と左手首の尺屈(縦)。点の数字は胴の回旋。"""
    fig, axs = plt.subplots(1, len(data), figsize=(6.5 * len(data), 5.5), squeeze=False)
    for ax, (sex, d) in zip(axs[0], data.items()):
        lab0, _, _ = SEXES[sex]
        ax.add_patch(plt.Rectangle((-25, -10), 50, 20, color="0.9", zorder=0))
        for ang, dd in d.items():
            rows = sorted(dd["rows"], key=lambda r: r["twist"])
            x = [r["angles"]["pro_l"] for r in rows]
            y = [r["angles"]["wrist_dev_l"] for r in rows]
            ax.plot(x, y, "o-", color=COLORS[ang], label=f"ベル {ang:.0f}°")
            for r, xi, yi in zip(rows, x, y):
                ax.annotate(f"{r['twist']:.0f}", (xi, yi), textcoords="offset points", xytext=(4, 4), fontsize=8, color=COLORS[ang])
        ax.axhline(0, color="k", lw=0.6)
        ax.axvline(0, color="k", lw=0.6)
        ax.set_xlabel("左前腕の回内 [°](負 = 回外: 手のひらが上を向く向き)")
        ax.set_ylabel("左手首の尺屈 [°](正 = 小指の側へ曲げる)")
        ax.set_title(f"{lab0}: 左前腕と左手首(点の数字は胴の回旋 [°])", fontsize=10)
        ax.grid(alpha=0.3)
        ax.legend()
    fig.tight_layout()
    fig.savefig(FIG / "forearm_wrist.png", dpi=100)
    plt.close(fig)


def left_table(data: dict) -> str:
    """胴の回旋ごとの、左の前腕・手首の点数。"""
    ts = sorted({r["twist"] for d in data.values() for dd in d.values() for r in dd["rows"]})
    lines = ["| 体格 | ベル | " + " | ".join(f"回旋 {t:.0f}°" for t in ts) + " |", "|---|---|" + "---|" * len(ts)]
    for sex, d in data.items():
        for ang, dd in d.items():
            rows = {r["twist"]: r for r in dd["rows"]}
            lines.append(f"| {'A' if sex == 'male' else 'B'} | {ang:.0f}° | " + " | ".join(f"{left_sub(rows[t]):.2f}" if t in rows else "" for t in ts) + " |")
    return "\n".join(lines)


def main() -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    data = load()
    curves(data)
    breakdown(data)
    print(table(data))
    print()
    print(contact_table(data))
    print()
    print(left_table(data))
    forearm_wrist(data)
    if "--no-views" not in sys.argv:
        views(data)
    instrument()
    joints()


if __name__ == "__main__":
    main()
