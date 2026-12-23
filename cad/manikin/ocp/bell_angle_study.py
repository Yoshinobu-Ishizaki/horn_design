"""植込に対するベルの回転角と、ホルンを構える姿勢の人間工学(2026-12-20 ユーザー指示)。

仮説: 上(+Z)から見て胴を回して右肩を下げ、左肩を前に出すと、右手を肩だけで後ろに引く無理な姿勢が緩む(右の肘がほぼ
直角になるのが目標)。植込に対するベルの回転角(5°・15°・30°)が違うと、この胴の回し方が変わり、
その結果としての姿勢の全体の良し悪しが変わる。

模型:
- 楽器は Dahlia(model202611)の形。回転角を変えるときは、ベル・1番管・吹込管・マウスピースを、組立の座標で
  bell_matrix(角度)· bell_matrix(15)⁻¹ で動かす(植込・レバーは動かさない。with_dahlia.load_shapes)。
- 持ち方: マウスピースは唇の前、吹込管の向きはワールドに固定(+Y、25° 下げ、ROLL 225)。吹込管はベルと一緒に回るので、
  ベルのワールドでの位置は回転角によらず、植込と指板が動く。左手はそれを追って置き直す(2026-12-20 ユーザー回答)。
- 手の形は基本姿勢(manikin.HORN_HAND_L・HORN_HAND_R)から。手順は with_dahlia と同じ: 右腕(右手をベルの中に)を解き、
  左手は left_raised(肘を上げて上腕の外転を右にそろえ、手を管の軸まわりに回して手首を反らせない。ヒレと親指の基節を
  吹込管・ベルの管体に当て、1〜3 指の先を指板に)。左手の握りの初めの値は承認された姿勢(15°・回し 20°)の解。
- 胴: 回し twist(左肩が前、右肩が後ろ = -Y)。横の曲げは使わない(2026-12-21 ユーザー: 右肩を下げる = Y を減らす)。
  首で打ち消し、頭は前向き。
- 回転角ごとに胴の回しを 20° から両側へ解き、左右の腕と胴・首の負担の点数(COST_TERMS・TRUNK_TERMS)が最小の回しを、
  その回転角の姿勢とする(右腕だけで選ぶと左手首が折れる: 2026-12-21 の 45° の試し)。

    uv run python cad/manikin/ocp/bell_angle_study.py sweep [--angles 5,15,30] [--twist 0,10,15,20,25,30]
    uv run python cad/manikin/ocp/bell_angle_study.py show --angle 15 --twist 20 [--port 3941]   # sweep の結果を表示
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
NAMES = {5.0: "bell05", 15.0: "bell15", 30.0: "bell30"}


def out_dir(body=None) -> Path:
    """体格ごとの結果の置き場所。"""
    return OUT / ("female" if (body or MK.MALE) is MK.FEMALE else "male")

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
    """ベルの回転角ごとの、楽器の形・目印。"""

    def __init__(self, angle: float, body=None, verbose=False):
        self.angle = angle
        self.body = body or MK.MALE
        self.files = WD.load_shapes(angle)
        self.feat = WD.horn_features(self.files)
        self.verbose = verbose
        self.pose0 = replace(MK.HORN_SEATED, arm_l=replace(MK.HORN_SEATED.arm_l, hand=MK.HORN_HAND_L),
                             arm_r=replace(MK.HORN_SEATED.arm_r, hand=MK.HORN_HAND_R))
        self.left_x = _approved_left_x(body)  # 左手の握りの変数(初めの値): 承認された姿勢(15°・回し 20°)の解から

    def solve(self, twist: float, side_bend: float = 0.0, start=None):
        """胴の姿勢を与えて、with_dahlia と同じ手順で解く: 右腕(右手をベルの中に)→ 左手(left_raised: 肘を上げて上腕の外転を
        右にそろえ、手を管の軸まわりに回して手首を反らせない。ヒレと親指の基節を吹込管・ベルの管体に当てる)。
        start: 前の格子の点の pose(右腕の角度の初めの値)。"""
        body = self.body
        pose = replace(self.pose0, twist=twist, side_bend=side_bend)
        if start is not None:
            pose = replace(pose, arm_r=start.arm_r)
        M, T = WD.horn_transform(self.feat, WD._v(MK.lips_point(pose, body)))
        torso = WD._v(MK.chest_location(pose, body).position) + np.array([0.0, 0.0, 250.0])
        right, cond = WD.right_hand_bell(self.feat, M, T, torso)
        a = pose.arm_r
        pose, xr, er = WD.solve_arm(pose, 1, right, cond, body=body, extra_starts=WD.RIGHT_STARTS,
                                    first=(a.flex, a.abd, a.rot, a.elbow, a.pro, a.hand.flex, a.hand.dev), ok_cost=WD.RIGHT_WARM_OK)
        pose, self.left_x, info = WD.left_raised(pose, self.feat, body, M, T, pose.arm_r.abd, self.left_x, False)
        ang = joint_angles(pose, body)
        c, parts = cost(ang)
        return pose, dict(twist=twist, side_bend=side_bend, cost=c, parts=parts, angles=ang, err_r=er["cost"],
                          grip_cost=WD.LAST_GRIP_COST, info=info, M=M.tolist(), T=T.tolist(),
                          arm_l=_arm(pose.arm_l), arm_r=_arm(pose.arm_r),
                          left_x=None if self.left_x is None else [float(v) for v in self.left_x])


def _arm(a) -> dict:
    h = a.hand
    return dict(flex=a.flex, abd=a.abd, rot=a.rot, elbow=a.elbow, pro=a.pro, hand_flex=h.flex, hand_dev=h.dev,
                fingers={k: [list(map(float, f.flex)), float(f.spread)] for k, f in h.fingers.items()},
                thumb=[float(h.thumb.abd), float(h.thumb.palmar), float(h.thumb.rot), list(map(float, h.thumb.flex))])


def _arm_from(d, base):
    fingers = {k: MK.Finger(tuple(v[0]), v[1]) for k, v in d["fingers"].items()}
    t = d["thumb"]
    hand = replace(base.hand, flex=d["hand_flex"], dev=d["hand_dev"], fingers=fingers,
                   thumb=MK.Thumb(abd=t[0], palmar=t[1], rot=t[2], flex=tuple(t[3])))
    return replace(base, flex=d["flex"], abd=d["abd"], rot=d["rot"], elbow=d["elbow"], pro=d["pro"], hand=hand)


def _approved_left_x(body):
    """with_dahlia の前の結果(承認された姿勢)の、左手の握りの変数。なければ None。"""
    import pickle

    p = WD._cache_path(body or MK.MALE)
    if not p.is_file():
        return None
    return pickle.loads(p.read_bytes()).get("left_x")


def sweep(angles, twists, bends, body=None, center=20.0):
    """回転角ごとに、胴の回しを center から両側へ順に解く(前の点の解を初めの値にする)。"""
    out_dir(body).mkdir(parents=True, exist_ok=True)
    for ang in angles:
        S = Setup(ang, body)
        rows = []
        for b in bends:
            ts = sorted(twists, key=lambda t: abs(t - center))
            c0 = ts[0]
            seeds = {}
            for t in ts:
                side = 0 if t == c0 else (1 if t > c0 else -1)
                start, S.left_x = seeds.get(side, seeds.get(0, (None, S.left_x)))
                pose, r = S.solve(t, b, start)
                seeds[side] = (pose, S.left_x)
                rows.append(r)
                a = r["angles"]
                print(f"{ang:4.0f}° twist {t:5.1f} bend {b:5.1f}: 右肘 {a['elbow_r']:5.1f}° 左肘 {a['elbow_l']:5.1f}° "
                      f"左手首 {a['wrist_flex_l']:+5.1f}/{a['wrist_dev_l']:+5.1f} 点数 {r['cost']:.3f} 残差 右 {r['err_r']:.0f} 握り {r['grip_cost']:.0f}",
                      flush=True)
                (out_dir(body) / f"sweep_{NAMES[ang]}.json").write_text(json.dumps(dict(angle=ang, twists=list(twists), bends=list(bends), rows=rows),
                                                                         ensure_ascii=False))


WRIST_FLEX_LIMIT = -59.0  # 左手首の曲げがこれより反ったら、解き損ない(θ の探索が別の解に落ちた)とみる


def valid(r: dict) -> bool:
    return r["angles"]["wrist_flex_l"] > WRIST_FLEX_LIMIT and r["err_r"] < WD.RIGHT_OK


def refine(angles, body=None):
    """sweep の結果を確かめ直す(2026-12-21)。解き損ないの点(valid でない)と、点数が最小の回しとその両隣を、別の初めの値
    (隣の回しの右腕・ほかの回転角の同じ回しの右腕 × 承認された左手の握り)から解き直し、点数が最小のものに置き換える。
    初めの値による点数のばらつき(spread)を残す。"""
    data = {a: json.loads((out_dir(body) / f"sweep_{NAMES[a]}.json").read_text()) for a in ANGLES
            if (out_dir(body) / f"sweep_{NAMES[a]}.json").is_file()}
    for ang in angles:
        d = data[ang]
        S = Setup(ang, body)
        rows = {r["twist"]: r for r in d["rows"]}
        ts = sorted(rows)
        good = [t for t in ts if valid(rows[t])]
        best_t = min(good, key=lambda t: rows[t]["cost"])
        i = ts.index(best_t)
        targets = sorted(set([t for t in ts if not valid(rows[t])] + ts[max(0, i - 1): i + 2]))
        for t in targets:
            seeds = []
            for n in ts:
                if n != t and abs(ts.index(n) - ts.index(t)) == 1 and valid(rows[n]):
                    seeds.append((f"回し {n:.0f}° の右腕", rows[n]["arm_r"]))
            for a2, d2 in data.items():
                if a2 != ang:
                    r2 = {r["twist"]: r for r in d2["rows"]}.get(t)
                    if r2 is not None and valid(r2):
                        seeds.append((f"{a2:.0f}° の右腕", r2["arm_r"]))
            costs = [rows[t]["cost"]] if valid(rows[t]) else []
            for lab, arm_r in seeds:
                S.left_x = _approved_left_x(body)
                start = replace(S.pose0, arm_r=_arm_from(arm_r, S.pose0.arm_r))
                pose, r = S.solve(t, rows[t]["side_bend"], start)
                ok = valid(r)
                print(f"{ang:4.0f}° 回し {t:4.0f}°({lab}から): 点数 {r['cost']:.3f} 左手首 {r['angles']['wrist_flex_l']:+.1f}/"
                      f"{r['angles']['wrist_dev_l']:+.1f} 右肘 {r['angles']['elbow_r']:.1f} 残差 右 {r['err_r']:.0f}{'' if ok else ' (解き損ない)'}", flush=True)
                if ok:
                    costs.append(r["cost"])
                    if not valid(rows[t]) or r["cost"] < rows[t]["cost"]:
                        rows[t] = r
            rows[t]["spread"] = [min(costs), max(costs)] if costs else None
            rows[t]["valid"] = valid(rows[t])
        d["rows"] = [rows[t] for t in ts]
        (out_dir(body) / f"sweep_{NAMES[ang]}.json").write_text(json.dumps(d, ensure_ascii=False))


def show(angle, twist, bend, port=3941, body=None):
    """sweep で解いた点(回転角・胴の回し・横の曲げ)を表示する(解き直さない)。"""
    from build123d import Compound

    body = body or MK.MALE
    S = Setup(angle, body)
    data = json.loads((out_dir(body) / f"sweep_{NAMES[angle]}.json").read_text())
    r = min(data["rows"], key=lambda q: abs(q["twist"] - twist) + abs(q["side_bend"] - bend))
    pose = replace(S.pose0, twist=r["twist"], side_bend=r["side_bend"], arm_l=_arm_from(r["arm_l"], S.pose0.arm_l),
                   arm_r=_arm_from(r["arm_r"], S.pose0.arm_r))
    a = r["angles"]
    print(f"{angle:.0f}° 回し {r['twist']:.0f}°: 右肘 {a['elbow_r']:.1f}° 左肘 {a['elbow_l']:.1f}° 点数 {r['cost']:.3f}")
    for line in r["info"]:
        print("  " + line)
    M, T = np.array(r["M"]), np.array(r["T"])
    loc = WD._location(M, T)
    horn = {n: Compound([S.files[f] for f in fs]).moved(loc) for n, fs in WD.HORN_PARTS.items()}
    parts = MK.build_manikin(pose, body)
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
    a.add_argument("--twist", default="0,10,20,30")
    a.add_argument("--bend", default="0")
    a.add_argument("--sex", choices=["male", "female"], default="male")
    c = sub.add_parser("refine")
    c.add_argument("--angles", default="5,15,30")
    c.add_argument("--sex", choices=["male", "female"], default="male")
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
    elif args.cmd == "refine":
        refine(_floats(args.angles), body)
    else:
        show(args.angle, args.twist, args.bend, args.port, body)


if __name__ == "__main__":
    main()
