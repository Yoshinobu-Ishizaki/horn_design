"""植込に対するベルの回転角と、ホルンを構える姿勢の人間工学(2026-12-20 ユーザー指示)。

仮説: 上(+Z)から見て胴を回して右肩を下げ、左肩を前に出すと、右手を肩だけで後ろに引く無理な姿勢が緩む(右の肘がほぼ
直角になるのが目標)。植込に対するベルの回転角(a103 = 5°、Dahlia = 15°、horner = 30°)が違うと、この胴の回し方が変わり、
その結果としての姿勢の全体の良し悪しが変わる。

模型:
- 楽器は Dahlia(model202611)の形。回転角を変えるときは、ベル・1番管・吹込管・マウスピースを、組立の座標で
  bell_matrix(角度)· bell_matrix(15)⁻¹ で動かす(植込・レバーは動かさない。with_dahlia.load_shapes)。
- 持ち方: マウスピースは唇の前、吹込管の向きはワールドに固定(+Y、25° 下げ、ROLL 225)。吹込管はベルと一緒に回るので、
  ベルのワールドでの位置は回転角によらず、植込と指板が動く。左手はそれを追って置き直す(2026-12-20 ユーザー回答)。
- 手の形は基本姿勢(manikin.HORN_HAND_L・HORN_HAND_R)から。左手の指は回転角ごとに left_grip で指板と管に合わせ直す。
- 胴: 回し twist(左肩が前)と横の曲げ side_bend(右肩が下)。首で打ち消し、頭は前向き。
- 格子(twist × side_bend)ごとに左右の腕を解き、右肘の角度(上腕と前腕の間の角)と負担の点数を求める。右肘 90° の
  等高線の上で点数が最小の所を、その回転角の姿勢とする。

    uv run python cad/manikin/ocp/bell_angle_study.py sweep [--angles 5,15,30] [--twist 0,5,...] [--bend 0,4,...]
    uv run python cad/manikin/ocp/bell_angle_study.py show --angle 15 --twist 20 --bend 5 [--port 3941]
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))

import manikin as MK  # noqa: E402
import with_dahlia as WD  # noqa: E402

OUT = ROOT / "output" / "manikin" / "bell_angle"
ANGLES = (5.0, 15.0, 30.0)
NAMES = {5.0: "a103", 15.0: "Dahlia", 30.0: "horner"}

# 負担の点数: 関節の角度の、楽な角度からのずれを動かせる範囲で割った値の 2 乗の和(連続な値。RULA は段階なので選ぶのには使わない)
#   (名前, 楽な角度, 範囲)
COST_TERMS = {
    "shoulder_flex": (0.0, 180.0),
    "shoulder_abd": (0.0, 180.0),
    "shoulder_rot": (0.0, 90.0),
    "elbow": (90.0, 90.0),  # 上腕と前腕の間の角(180 が伸びた腕)。楽なのは 90°
    "pro": (0.0, 90.0),
    "wrist_flex": (0.0, 70.0),
    "wrist_dev": (0.0, 30.0),
}
TRUNK_TERMS = {"twist": (0.0, 45.0), "side_bend": (0.0, 30.0), "neck_twist": (0.0, 80.0), "neck_bend": (0.0, 45.0)}


def elbow_angle(mk: dict) -> float:
    """上腕と前腕の間の角(度)。肩 → 肘と、手首 → 肘のなす角。180 が伸びた腕、90 が直角。"""
    a = mk["shoulder"] - mk["elbow"]
    b = mk["wrist"] - mk["elbow"]
    return float(np.degrees(np.arccos(np.clip(a @ b / np.linalg.norm(a) / np.linalg.norm(b), -1.0, 1.0))))


def joint_angles(pose, body) -> dict:
    out = {}
    for side, tag, a in ((1, "r", pose.arm_r), (-1, "l", pose.arm_l)):
        mk = MK.arm_marks_np(pose, side, body)
        out[f"shoulder_flex_{tag}"] = a.flex
        out[f"shoulder_abd_{tag}"] = a.abd
        out[f"shoulder_rot_{tag}"] = a.rot
        out[f"elbow_{tag}"] = elbow_angle(mk)
        out[f"pro_{tag}"] = a.pro
        out[f"wrist_flex_{tag}"] = a.hand.flex
        out[f"wrist_dev_{tag}"] = a.hand.dev
    out["twist"] = pose.twist
    out["side_bend"] = pose.side_bend
    out["neck_twist"] = pose.twist  # 首で打ち消す
    out["neck_bend"] = pose.side_bend
    return out


def cost(ang: dict) -> tuple[float, dict]:
    """負担の点数と、その内訳(項 → 値)。"""
    parts = {}
    for k, (n0, rng) in COST_TERMS.items():
        for tag in ("r", "l"):
            parts[f"{k}_{tag}"] = ((ang[f"{k}_{tag}"] - n0) / rng) ** 2
    for k, (n0, rng) in TRUNK_TERMS.items():
        parts[k] = ((ang[k] - n0) / rng) ** 2
    return float(sum(parts.values())), parts


class Setup:
    """ベルの回転角ごとの、楽器の形・目印と、左手の形(植込の座標。胴の姿勢によらない)。"""

    def __init__(self, angle: float, body=None, verbose=False):
        self.angle = angle
        self.body = body or MK.MALE
        self.files = WD.load_shapes(angle)
        self.feat = WD.horn_features(self.files)
        # 左手の形と置き方(植込の座標)は、ワールドの上・-Y の向きにだけ胴の姿勢が入る。胴の姿勢で口の位置は少し動くが、
        # 楽器の向きはワールドに固定なので、M は胴の姿勢によらない
        pose = replace(MK.HORN_SEATED, arm_l=replace(MK.HORN_SEATED.arm_l, hand=MK.HORN_HAND_L),
                       arm_r=replace(MK.HORN_SEATED.arm_r, hand=MK.HORN_HAND_R))
        M, _ = WD.horn_transform(self.feat, WD._v(MK.lips_point(pose, self.body)))
        up_h = M.T @ np.array([0.0, 0.0, 1.0])
        up_h = np.array([0.0, up_h[1], up_h[2]]) / np.hypot(up_h[1], up_h[2])
        open_h = M.T @ np.array([0.0, -1.0, 0.0])
        self.hand_l, self.R_h, self.O_h, self.grip_info, self.xg = WD.left_grip(self.feat, self.body, MK.HORN_HAND_L, up_h, None, open_h)
        if verbose:
            for line in self.grip_info:
                print("  " + line)
        self.pose0 = replace(pose, arm_l=replace(pose.arm_l, hand=self.hand_l))

    def solve(self, twist: float, side_bend: float, start=None):
        """胴の姿勢を与えて左右の腕を解く。start: 前の格子の点の pose(腕の角度の初めの値)。"""
        body = self.body
        pose = replace(start or self.pose0, twist=twist, side_bend=side_bend)
        lips = WD._v(MK.lips_point(pose, body))
        M, T = WD.horn_transform(self.feat, lips)
        loc = {n: m[:3, 3] for n, m in MK.hand_marks_np(body, -1, self.hand_l).items()}
        want = {"wrist": self.O_h}
        for n in ("palm", "middle_mcp", "index_mcp"):
            want[n] = self.O_h + self.R_h @ loc[n]
        left = {n: (M @ p + T, 3.0) for n, p in want.items()}
        pose, xl, el = WD.solve_arm(pose, -1, left, body=body)
        torso = WD._v(MK.chest_location(pose, body).position) + np.array([0.0, 0.0, 250.0])
        right, cond = WD.right_hand_bell(self.feat, M, T, torso)
        starts = list(WD.RIGHT_STARTS)
        if start is not None:
            a = start.arm_r
            starts.append((a.flex, a.abd, a.rot, a.elbow, a.pro, a.hand.flex, a.hand.dev))
        pose, xr, er = WD.solve_arm(pose, 1, right, cond, body=body, extra_starts=starts)
        mk = MK.arm_marks_np(pose, 1, body)
        out_r = float(np.max(np.abs(cond(mk)[: 3 * 0 + len(cond(mk)) - 0])))  # 参考
        ang = joint_angles(pose, body)
        c, parts = cost(ang)
        return pose, dict(twist=twist, side_bend=side_bend, cost=c, parts=parts, angles=ang, err_l=el["cost"], err_r=er["cost"],
                          cond_max=out_r, M=M.tolist(), T=T.tolist())


def sweep(angles, twists, bends, body=None):
    OUT.mkdir(parents=True, exist_ok=True)
    for ang in angles:
        S = Setup(ang, body, verbose=True)
        rows = []
        prev_row = None
        for i, b in enumerate(bends):
            start = prev_row
            row_poses = []
            for t in twists:
                pose, r = S.solve(t, b, start)
                start = pose
                row_poses.append(pose)
                rows.append(r)
                a = r["angles"]
                print(f"{ang:4.0f}° twist {t:5.1f} bend {b:5.1f}: 右肘 {a['elbow_r']:5.1f}° 左肘 {a['elbow_l']:5.1f}° 点数 {r['cost']:.3f} "
                      f"残差 左 {r['err_l']:.1f} 右 {r['err_r']:.1f}", flush=True)
            prev_row = row_poses[0]
        (OUT / f"sweep_{NAMES[ang]}.json").write_text(json.dumps(dict(angle=ang, twists=list(twists), bends=list(bends), rows=rows), ensure_ascii=False))


def show(angle, twist, bend, port=3941, body=None):
    from build123d import Compound

    S = Setup(angle, body, verbose=True)
    pose, r = S.solve(twist, bend)
    a = r["angles"]
    print(f"右肘 {a['elbow_r']:.1f}° 左肘 {a['elbow_l']:.1f}° 点数 {r['cost']:.3f}")
    M, T = np.array(r["M"]), np.array(r["T"])
    loc = WD._location(M, T)
    horn = {n: Compound([S.files[f] for f in fs]).moved(loc) for n, fs in WD.HORN_PARTS.items()}
    parts = MK.build_manikin(pose, S.body)
    out, depth = WD.bell_outside(parts["hand_r"], S.feat, M, T)
    print(f"右手の表面がベルの内面より外へ出ている量: 最大 {out:.1f} mm(深さ {depth:.0f} mm)")
    os.environ.setdefault("OCP_VIEWER_REGISTRY", str(ROOT / f"output/viewer_registry_{port}"))
    from ocp_vscode import Camera

    from claude_cad.viewer import show as vshow

    names = list(parts) + list(horn)
    colors = [MK.SKIN] * len(parts) + [WD.NICKEL if n.startswith(("valve", "lever")) else WD.BRASS for n in horn]
    vshow(*parts.values(), *horn.values(), names=names, colors=colors, port=port, reset_camera=Camera.KEEP)


def _floats(s):
    return [float(v) for v in s.split(",") if v]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("sweep")
    a.add_argument("--angles", default="5,15,30")
    a.add_argument("--twist", default="0,5,10,15,20,25,30")
    a.add_argument("--bend", default="0,4,8,12,16")
    a.add_argument("--sex", choices=["male", "female"], default="male")
    b = sub.add_parser("show")
    b.add_argument("--angle", type=float, default=15.0)
    b.add_argument("--twist", type=float, default=0.0)
    b.add_argument("--bend", type=float, default=0.0)
    b.add_argument("--port", type=int, default=3941)
    b.add_argument("--sex", choices=["male", "female"], default="male")
    args = ap.parse_args(argv)
    body = MK.BODIES[args.sex]
    if args.cmd == "sweep":
        sweep(_floats(args.angles), _floats(args.twist), _floats(args.bend), body)
    else:
        show(args.angle, args.twist, args.bend, args.port, body)


if __name__ == "__main__":
    main()
