"""簡易マネキン(のっぺらぼう、手指つき)。

寸法は AIST 人体寸法データベース 1991-92 の青年層(18-29 歳)の男女の平均値(`cad/manikin/data/aist_1991-92_young.csv`)から
`body_from_aist` で決める(`MALE`・`FEMALE`)。
部位はカプセル(両端が球の円すい台)・楕円体・角を丸めた箱でできている。和(fuse)はとらず、部位ごとの Compound。

座標: Z が上、人は +Y を向く。右手側が +X。単位は mm。
姿勢は `Pose` の関節角度(度)で決める。根元は骨盤(左右の股関節の中点)。座るときは `Pose.seat_h`(座面の高さ)を与える。

角度の向き(正の値):
- 体幹 lean: 前に倒す。neck・head: 前に曲げる(うつむく)。
- 股関節 flex: 太ももを前へ。abd: 外へ開く。rot: 外旋(つま先が外へ)。
- 膝 flex: 曲げる(すねが後ろへ)。足首 flex: つま先を上げる。
- 肩 flex: 腕を前へ上げる。abd: 横へ上げる。rot: 内旋(前腕が体の前を内側へ)。
- 肘 flex: 曲げる。前腕 pro: 回内(手のひらが下・後ろを向く向き)。
- 手首 flex: 手のひら側へ曲げる。dev: 小指側へ曲げる(尺屈)。
- 指 flex: 手のひら側へ曲げる(MCP・PIP・DIP)。spread: 開く。
- 親指 abd: 手のひらの面の中で人差し指から離す。palmar: 手のひらの前へ離す。rot: 長軸まわりに回す(対立の向き)。
  flex: 曲げる(手のひらを横切って小指の付け根の方へ)。

使い方::

    from manikin import build_manikin, HORN_SEATED, FEMALE
    parts = build_manikin(HORN_SEATED, FEMALE)   # {部位名: Compound}

    uv run python cad/manikin/ocp/manikin.py [--pose horn|seated|standing] [--sex male|female] [--check]
    (表示はポート 3941 のビューア。表示の記録は output/viewer_registry_3941/)
"""

from __future__ import annotations

import argparse
import math
import os
import sys
from dataclasses import dataclass, field, replace
from functools import lru_cache
from pathlib import Path

import numpy as np
from build123d import (
    Axis,
    Plane,
    Vector,
    Box,
    Compound,
    Edge,
    Face,
    Location,
    Pos,
    Rot,
    Solid,
    ThreePointArc,
    Wire,
    fillet,
    revolve,
)
from OCP.BRepBuilderAPI import BRepBuilderAPI_GTransform
from OCP.gp import gp_GTrsf, gp_Mat, gp_XYZ

DATA = Path(__file__).resolve().parents[1] / "data" / "aist_1991-92_young.csv"


def aist(sex: str) -> dict[str, float]:
    """AIST 人体寸法データベース 1991-92 の青年層の平均値(項目 ID → mm)。sex: "male" / "female"。"""
    rows = [r for r in DATA.read_text(encoding="utf-8").splitlines() if r and not r.startswith("#")]
    head = rows[0].split(",")
    col = head.index(sex)
    return {c[0]: float(c[col]) for c in (r.split(",") for r in rows[1:])}


@dataclass(frozen=True)
class Body:
    """体の寸法(mm)。各部の枠と形の大きさ。`body_from_aist` で人体寸法の平均値から作る。"""

    sex: str
    stature: float
    hip_z: float  # 立ったときの股関節の高さ
    hip_half: float  # 股関節の左右の間隔の半分
    lumbar_z: float  # 腰(体幹が曲がる点)の、股関節からの高さ
    pelvis_c: tuple
    pelvis_r: tuple
    chest_c: tuple  # 胸の枠(原点は腰)
    chest_r: tuple
    shoulder: tuple  # 肩関節(右、胸の枠)
    shoulder_root: tuple  # 肩の肉のカプセルの付け根(胸の枠)
    shoulder_r: tuple  # 付け根, 肩関節の側の半径
    neck_base: tuple  # 首の芯の始まり(胸の枠)
    neck_l: float
    neck_r: float
    head_c: tuple  # 頭の楕円体の中心(首の枠)
    head_r: tuple
    mouth_dz: float  # 口の高さ(頭の楕円体の中心から)
    thigh: tuple  # 長さ, 根元の半径, 先の半径
    shank: tuple
    ankle_h: float  # 足首の高さ(足の裏から)
    foot: tuple  # 長さ, 幅, 厚さ
    heel: float  # 足首から踵の後ろまで
    upper_arm: tuple
    forearm: tuple
    hand_len: float  # 手の大きさの倍率(長さ・幅)。指の表(FINGERS など)は手長 190・手幅 82 のとき
    hand_w: float
    seat_dz: float  # 座ったとき、座面から股関節まで


def body_from_aist(sex: str = "male") -> Body:
    """AIST の平均値から体の寸法を決める(2026-12-20)。立ったときの高さが各項目の平均になるように、関節の位置を置く:
    股関節 = 転子高 - 5、膝 = 脛骨上縁高 + 5、足首 = 外果端高 + 18、肩関節 = 肩峰高 - 35、肘 = 橈骨点高 - 5、手首 = 橈骨茎突高、
    胸の上端 = 胸骨上縁高、頭頂 = 身長、あご = 身長 - 全頭高、口 = あご + 0.65 × 鼻下・オトガイ高。
    太さは周囲長 / 2π(首・上腕・前腕・大腿・下腿)、胸は胸部横径・矢状径、肩は肩峰幅・肩幅、頭は頭幅・頭長・全頭高。
    データにない所(骨盤の奥行き・足の厚さなど)は身長の比で決める。"""
    a = aist(sex)
    H = a["B1"]
    k = H / 1714.0
    tau = 2.0 * math.pi
    hip = a["B15"] - 5.0
    knee = a["B25"] + 5.0
    ankle = a["M5"] + 18.0
    lumbar = 100.0 * k
    base = hip + lumbar  # 胸の枠の原点の高さ
    sh_z = a["B19"] - 35.0
    elbow = a["B20"] - 5.0
    wrist = a["B21"]
    sh_x = a["D7"] / 2.0 - 20.0
    ua_r1 = a["D2"] / 2.0 - sh_x
    chest_rz = (a["B4"] - base - 10.0 * k) / 2.0
    neck_base = sh_z - base + 30.0 * k
    head_r = (a["A2"] / 2.0, a["A1"] / 2.0, a["A36"] / 2.0)
    head_center = H - head_r[2]
    head_cz = 0.6 * head_r[2]
    mouth = H - a["A36"] + 0.65 * a["A17"]
    thigh_r = a["F17"] / tau
    calf_r = a["F20"] / tau
    fore_r = a["F26"] / tau
    return Body(
        sex=sex,
        stature=H,
        hip_z=hip,
        hip_half=90.0 * a["D9"] / 272.2,
        lumbar_z=lumbar,
        pelvis_c=(0.0, -15.0 * k, 50.0 * k),
        pelvis_r=(a["D9"] / 2.0 + 35.0 * k, 105.0 * k, 125.0 * k),
        chest_c=(0.0, 0.0, 10.0 * k + chest_rz),
        chest_r=(a["D4"] / 2.0, a["E1"] / 2.0, chest_rz),
        shoulder=(sh_x, 0.0, sh_z - base),
        shoulder_root=(0.0, -15.0 * k, sh_z - base + 30.0 * k),
        shoulder_r=(62.0 * k * a["D4"] / 288.7, ua_r1),
        neck_base=(0.0, -15.0 * k, neck_base),
        neck_l=head_center - head_cz - (base + neck_base),
        neck_r=a["F1"] / tau,
        head_c=(0.0, 0.1 * head_r[1], head_cz),
        head_r=head_r,
        mouth_dz=mouth - head_center,
        thigh=(hip - knee, thigh_r, 0.62 * thigh_r),
        shank=(knee - ankle, calf_r, 0.6 * calf_r),
        ankle_h=ankle,
        foot=(a["M18"], a["M25"], 65.0 * k),
        heel=55.0 * k,
        upper_arm=(sh_z - elbow, ua_r1, 0.85 * a["F25"] / tau),
        forearm=(elbow - wrist, fore_r, 0.68 * fore_r),
        hand_len=a["C9"] / 190.0,
        hand_w=a["L10"] / 82.0,
        seat_dz=85.0 * k,
    )


# 手(手首の枠: 指は -Z、手のひらは体の内側、親指は前 +Y を向く)。手長 190・手幅 82 のときの値で、Body の倍率を掛ける
PALM = (28.0, 82.0, 92.0)  # 厚さ(X), 幅(Y), 長さ(Z)
PALM_Z0 = -3.0  # 手のひらの上端(手首から)
# 指: (MCP の Y, MCP の Z, [基節, 中節, 末節の長さ], 半径)
FINGERS = {
    "index": (29.0, -92.0, (40.0, 23.0, 17.0), 9.5),
    "middle": (9.5, -95.0, (43.0, 25.0, 18.0), 10.0),
    "ring": (-9.5, -92.0, (41.0, 24.0, 17.0), 9.5),
    "little": (-28.0, -86.0, (32.0, 19.0, 16.0), 8.5),
}
THUMB_BASE = (8.0, 24.0, -12.0)  # CMC(X は手のひら側を正とした量。side で向きを決める)
THUMB = ((45.0, 31.0, 25.0), (13.0, 11.0, 10.0, 9.0))  # 中手骨, 基節, 末節 / 半径

# 親指と人差し指の間の水かき(ヒレ、第 1 指間)。厚みのある 1 枚の面(2026-12-21 ユーザー指示: 棒ではなく面で。ヒレがベルと
# 吹込管に当たって支える)。付け根側の縁(手のひらの親指側の縁 → 親指の CMC)と、自由縁の円弧(人差し指の MCP → 親指の MCP。
# 手首の側へへこむ: 自分の視線から見て親指と人差し指が C 字になる)の間を、直線でつないだ面。
WEB_SAG = 0.1  # 自由縁の円弧のへこみ(弦の長さに対する割合。2026-12-21: 0.3 → 0.1)
WEB_THUMB_AT = 0.5  # 自由縁の親指の側の端: 親指の基節のこの割合の所(0 = MCP)。2026-12-21 ユーザー指示: ヒレは短くない
WEB_HALF = 4.0  # 厚さの半分(手の幅 82 のとき)
WEB_EDGE_U = (0.1, 0.23, 0.36, 0.5, 0.64, 0.77, 0.9)  # 自由縁の目印(人差し指の側 0 → 親指の側 1)
WEB_MID_U = (0.1, 0.3, 0.5, 0.7, 0.9)  # 面の中ほど(付け根と自由縁の間 v = 0.5)の目印
WEB_GRID = (11, 5)  # 面を作る点の数(縁に沿って, 付け根 → 自由縁)

SKIN = "#e8c4a0"


# ---------------------------------------------------------------- 姿勢
@dataclass(frozen=True)
class Finger:
    flex: tuple[float, float, float] = (0.0, 0.0, 0.0)  # MCP, PIP, DIP
    spread: float = 0.0


@dataclass(frozen=True)
class Thumb:
    """親指(2026-12-20 作り直し: 人の親指の付き方に合わせる)。付け根(CMC)は手首寄りの手のひら側で、中手骨は
    abd(手のひらの面の中で親指側へ開く)・palmar(手のひらの前へ開く)・rot(長軸まわりの回転。爪が横を向く向き)で向ける。
    flex は CMC・MCP・IP の曲げで、rot があるので手のひらを横切って小指の付け根の方へ曲がる。"""

    abd: float = 25.0
    palmar: float = 25.0
    rot: float = 70.0
    flex: tuple[float, float, float] = (0.0, 10.0, 10.0)  # CMC, MCP, IP


@dataclass(frozen=True)
class Hand:
    flex: float = 0.0
    dev: float = 0.0
    fingers: dict[str, Finger] = field(
        default_factory=lambda: {
            "index": Finger(spread=4.0),
            "middle": Finger(),
            "ring": Finger(spread=-3.0),
            "little": Finger(spread=-7.0),
        }
    )
    thumb: Thumb = Thumb()


@dataclass(frozen=True)
class Arm:
    flex: float = 0.0
    abd: float = 5.0
    rot: float = 0.0
    elbow: float = 5.0
    pro: float = 0.0
    hand: Hand = Hand()


@dataclass(frozen=True)
class Leg:
    flex: float = 0.0
    abd: float = 3.0
    rot: float = 0.0
    knee: float = 0.0
    ankle: float = 0.0


@dataclass(frozen=True)
class Pose:
    seat_h: float | str | None = None  # 座面の高さ。None: 立ち姿勢で足の裏が z=0。SEAT_KNEE: 膝から下を真っ直ぐ下ろして足の裏が床に着く高さ。骨盤は x = y = 0
    lean: float = 0.0
    twist: float = 0.0  # 胴(腰から上)の回し。+ は上(+Z)から見て時計回り = 左肩が前(+Y)、右肩が後ろ(2026-12-20)
    side_bend: float = 0.0  # 胴の横への曲げ。+ は右肩が下がる向き(2026-12-20)
    neck: float = 0.0
    head: float = 0.0
    arm_r: Arm = Arm()
    arm_l: Arm = Arm()
    leg_r: Leg = Leg()
    leg_l: Leg = Leg()


def curled(mcp: float, pip: float, dip: float, spread: float = 0.0) -> Finger:
    return Finger((mcp, pip, dip), spread)


STANDING = Pose()

SEAT_H = 430.0  # 座面の高さ
SEAT_KNEE = "knee"  # 座面の高さ: 膝から下を真っ直ぐ床へ下ろせる高さ(seat_height。2026-12-20 ユーザー指示)
SEATED = Pose(
    seat_h=SEAT_H,
    leg_r=Leg(flex=90.0, abd=8.0, knee=90.0),
    leg_l=Leg(flex=90.0, abd=8.0, knee=90.0),
    arm_r=Arm(flex=25.0, abd=10.0, rot=20.0, elbow=60.0, pro=60.0),
    arm_l=Arm(flex=25.0, abd=10.0, rot=20.0, elbow=60.0, pro=60.0),
)

# ホルンを構えた座位(目安)。左手はレバー、右手はベルの中、楽器は右の太ももに置く想定。
HORN_SEATED = replace(
    SEATED,
    lean=3.0,
    neck=-3.0,
    head=5.0,
    # 座面を膝裏の高さにして、膝から下を床へ真っ直ぐ下ろす(2026-12-20 ユーザー指示)。flex・rot・knee は legs_down が
    # 体格ごとに解き直す(すねが鉛直、足の裏が床)。ここの値は初めの値
    seat_h=SEAT_KNEE,
    leg_r=Leg(flex=90.0, abd=15.0, rot=-15.0, knee=90.0),
    leg_l=Leg(flex=90.0, abd=10.0, rot=-10.0, knee=90.0),
    # 左手: 胸の前、左寄り。指を軽く曲げてレバーに掛け、親指は下の親指レバー。
    arm_l=Arm(
        flex=30.0,
        abd=25.0,
        rot=15.0,
        elbow=115.0,
        pro=30.0,
        hand=Hand(
            flex=10.0,
            dev=0.0,
            fingers={
                "index": curled(35.0, 45.0, 15.0, 3.0),
                "middle": curled(40.0, 45.0, 15.0),
                "ring": curled(45.0, 45.0, 15.0, -3.0),
                "little": curled(55.0, 50.0, 20.0, -6.0),
            },
            thumb=Thumb(abd=30.0, palmar=40.0, rot=80.0, flex=(5.0, 15.0, 10.0)),
        ),
    ),
    # 右手: 指をそろえて軽く丸め(カップ)、ベルの中。
    arm_r=Arm(
        flex=15.0,
        abd=35.0,
        rot=10.0,
        elbow=70.0,
        pro=10.0,
        hand=Hand(
            flex=10.0,
            dev=0.0,
            fingers={
                "index": curled(15.0, 15.0, 5.0, 0.0),
                "middle": curled(15.0, 15.0, 5.0),
                "ring": curled(15.0, 15.0, 5.0),
                "little": curled(15.0, 15.0, 5.0, 0.0),
            },
            thumb=Thumb(abd=10.0, palmar=5.0, rot=70.0, flex=(0.0, 0.0, 0.0)),
        ),
    ),
)

# ホルンを構えるときの手の基本姿勢(2026-12-20 ユーザー承認。Dahlia を持たせて逆算した指の形)。手首の角度は含まない。
# 左手: 1〜3 指は先(指の腹)をレバーの指板の表に乗せ、付け根近くの手のひらでベルの管を受ける。小指は付け根で曲げて管に添える。
#       親指はパーから少し曲げた形: 付け根(CMC)を開いて人差し指より手前(-Y)へ出し、第 2 関節は楽な角度、第 1 関節を少し曲げて管の内側に立てる。
# 右手: 指 4 本はほぼ真っ直ぐで閉じ、親指は人差し指にそろえる(ベルの内面の上側を内側から支える)。
# 2026-12-21 ユーザーが「とても良くなった。改めてこの形をしっかり覚えておいて」と認めた左手(ホルンを構える基本姿勢)。
# 親指を開き(abd 40)、第 1・第 2 関節の間を吹込管に当て、親指と人差し指の間のヒレをベルの管体と吹込管に当てて支える。
# 1〜3 指は C 字に丸め、DIP を曲げて指先を指板に、小指は MCP を曲げてベルに上からかける。管の軸まわりの手の回転 θ ≈ 90°。
HORN_HAND_L = Hand(
    fingers={
        "index": curled(30.1, 28.6, 60.0, 1.9),
        "middle": curled(29.5, 41.8, 60.0, 0.6),
        "ring": curled(29.2, 32.7, 60.0, -2.6),
        "little": curled(57.1, 30.0, 18.0, -4.0),
    },
    thumb=Thumb(abd=40.0, palmar=36.5, rot=89.3, flex=(0.0, 10.0, 15.0)),
)
# 2026-12-20 に覚えた前の左手(親指を閉じ、ヒレなし)
HORN_HAND_L_20261220 = Hand(
    fingers={
        "index": curled(31.3, 35.0, 15.3, 2.3),
        "middle": curled(25.0, 45.1, 37.8, 0.3),
        "ring": curled(29.4, 35.0, 26.4, -2.3),
        "little": curled(35.5, 30.0, 18.0, -4.0),
    },
    thumb=Thumb(abd=0.0, palmar=26.2, rot=110.0, flex=(-26.9, 10.0, 35.6)),
)
HORN_HAND_R = Hand(
    fingers={f: curled(5.0, 5.0, 2.0, 0.0) for f in ("index", "middle", "ring", "little")},
    thumb=Thumb(abd=5.0, palmar=5.0, rot=70.0, flex=(0.0, 5.0, 0.0)),
)

POSES = {"horn": HORN_SEATED, "seated": SEATED, "standing": STANDING}


# ---------------------------------------------------------------- 形の部品
def _r(x: float) -> float:
    return round(x, 3)


@lru_cache(maxsize=None)
def _capsule(length: float, r1: float, r2: float) -> Solid:
    """原点(半径 r1)から -Z へ length の点(半径 r2)まで。両端は球。"""
    s = (r1 - r2) / length
    a = math.asin(max(-1.0, min(1.0, s)))  # 側面の線の傾き

    def p(r: float, ang: float, z0: float) -> tuple[float, float, float]:
        return (r * math.cos(ang), 0.0, z0 + r * math.sin(ang))

    # 輪郭は XZ 面(下向きに伸びる: z を反転して作る)
    top_start = (0.0, 0.0, r1)
    e1 = ThreePointArc(top_start, p(r1, (math.pi / 2 - a) / 2, 0.0), p(r1, -a, 0.0))
    e2 = Edge.make_line(p(r1, -a, 0.0), p(r2, -a, -length))
    e3 = ThreePointArc(p(r2, -a, -length), p(r2, (-a - math.pi / 2) / 2, -length), (0.0, 0.0, -length - r2))
    e4 = Edge.make_line((0.0, 0.0, -length - r2), top_start)
    face = Face(Wire([e1, e2, e3, e4]))
    return revolve(face, Axis.Z, 360.0).solid()


def capsule(length: float, r1: float, r2: float) -> Solid:
    return _capsule(_r(length), _r(r1), _r(r2))


def capsule_between(p1, p2, r1: float, r2: float) -> Solid:
    """p1(半径 r1)から p2(半径 r2)へのカプセル。"""
    a, b = Vector(*p1), Vector(*p2)
    d = a - b
    return capsule(d.length, r1, r2).moved(Location(Plane(origin=a, z_dir=d)))


@lru_cache(maxsize=None)
def _ellipsoid(rx: float, ry: float, rz: float) -> Solid:
    sph = Solid.make_sphere(1.0)
    g = gp_GTrsf()
    g.SetVectorialPart(gp_Mat(gp_XYZ(rx, 0, 0), gp_XYZ(0, ry, 0), gp_XYZ(0, 0, rz)))
    return Solid(BRepBuilderAPI_GTransform(sph.wrapped, g, True).Shape())


def ellipsoid(center, radii) -> Solid:
    return _ellipsoid(*(_r(v) for v in radii)).moved(Location(center))


@lru_cache(maxsize=None)
def _rbox(x: float, y: float, z: float, r: float) -> Solid:
    b = Box(x, y, z)
    return fillet(b.edges(), r).solid()


def rbox(size, center, r) -> Solid:
    return _rbox(*(_r(v) for v in size), _r(r)).moved(Location(center))


# ---------------------------------------------------------------- 組み立て
MALE = body_from_aist("male")
FEMALE = body_from_aist("female")
BODIES = {"male": MALE, "female": FEMALE}


def _arc3(p0, pm, p1, n: int) -> np.ndarray:
    """p0・pm・p1 を通る円弧の点 n 個(p0 から p1 へ)。"""
    a, b = p0 - pm, p1 - pm
    w = np.cross(a, b)
    c = pm + (np.dot(a, a) * np.cross(b, w) + np.dot(b, b) * np.cross(w, a)) / (2.0 * np.dot(w, w))
    e1 = (p0 - c) / np.linalg.norm(p0 - c)
    e2 = np.cross(w / np.linalg.norm(w), e1)
    r = np.linalg.norm(p0 - c)

    def ang(q):
        return np.arctan2((q - c) @ e2, (q - c) @ e1)

    t1 = ang(p1) % (2 * np.pi)
    tm = ang(pm) % (2 * np.pi)
    if tm > t1:  # pm を通る向きに回る
        t1 -= 2 * np.pi
    t = np.linspace(0.0, t1, n)
    return c + r * (np.outer(np.cos(t), e1) + np.outer(np.sin(t), e2))


def _web(b: Body, side: int, cmc, j1) -> tuple[np.ndarray, dict]:
    """水かきの面の中央の点の格子(WEB_GRID、手首の枠)と目印 {名前: 位置}。cmc: 親指の CMC、j1: 自由縁の親指の側の端
    (親指の基節の WEB_THUMB_AT の所)。"""
    kl, kw = b.hand_len, b.hand_w
    y_i, z_i, _, r_i = FINGERS["index"]
    z0 = PALM_Z0 * kl
    a0 = np.array([0.0, (PALM[1] / 2 - 4.0) * kw, z0 - 0.25 * PALM[2] * kl])  # 手のひらの親指側の縁(手首寄り)
    a1 = np.array([0.0, (y_i + 0.6 * r_i) * kw, z_i * kl])  # 人差し指の MCP の親指側
    cmc, j1 = np.asarray(cmc, float), np.asarray(j1, float)
    root_mid = 0.5 * (a0 + cmc)
    chord = 0.5 * (a1 + j1)
    to_root = root_mid - chord
    to_root /= np.linalg.norm(to_root)
    pm = chord + WEB_SAG * np.linalg.norm(j1 - a1) * to_root

    def surf(us, vs):
        edge = _arc3(a1, pm, j1, 401)
        out = []
        for u in us:
            e = edge[int(round(u * 400))]
            r = a0 + u * (cmc - a0)
            out.append([r + v * (e - r) for v in vs])
        return np.array(out)

    nu, nv = WEB_GRID
    grid = surf(np.linspace(0, 1, nu), np.linspace(0, 1, nv))
    mk = {f"web_e{k}": q for k, q in enumerate(surf(WEB_EDGE_U, [1.0])[:, 0])}
    mk.update({f"web_m{k}": q for k, q in enumerate(surf(WEB_MID_U, [0.5])[:, 0])})
    return grid, mk


def web_solid(b: Body, grid: np.ndarray):
    """水かきの形: 格子の面を両側へ WEB_HALF ずつ厚くする。"""
    from build123d import Face, thicken

    f = Face.make_surface_from_array_of_points([[Vector(*q) for q in row] for row in grid])
    return thicken(f, WEB_HALF * b.hand_w, both=True)


def _v3(v) -> np.ndarray:
    return np.array([v.X, v.Y, v.Z])


def _hand(b: Body, side: int, h: Hand, marks: dict | None = None, make: bool = True) -> list[Solid]:
    """手首の枠での手。side: 右 +1, 左 -1。手のひらは -side*X(体の内側)を向く。

    marks を渡すと、目印の位置(手首の枠の Location)を入れる: palm(手のひらの中心)、palm_n(palm から手のひらの向きへ 30)、
    palm_c<0-7>(手のひらの箱の角)、<指>_mcp・<指>_j1・<指>_j2(関節)、<指>_m0〜m2(骨の中点)、<指>_tip(指先の球の中心)、
    thumb_cmc・thumb_j1・thumb_j2・thumb_m0〜m2・thumb_tip(親指)。
    make=False なら形は作らない(目印だけ。腕の角度の逆算に使う)。
    """
    kl, kw = b.hand_len, b.hand_w
    out: list[Solid] = []
    t, w, ln = PALM[0] * kw, PALM[1] * kw, PALM[2] * kl
    z0 = PALM_Z0 * kl
    if marks is not None:
        marks["palm"] = Location((0, 0, z0 - ln / 2))
        marks["palm_n"] = Location((-side * 30.0, 0, z0 - ln / 2))  # 手のひらの面の向き(palm → palm_n)
        for i, (a, c, d) in enumerate((a, c, d) for a in (-1, 1) for c in (-1, 1) for d in (0, 1)):
            marks[f"palm_c{i}"] = Location((a * t / 2, c * w / 2, z0 - d * ln))
    if make:
        out.append(rbox((t, w, ln), (0, 0, z0 - ln / 2), min(t * 0.45, 12 * kw)))
        out.append(ellipsoid((0, 0, 0), (t * 0.75, w * 0.42, 18 * kl)))  # 手首のつなぎ

    def flex(a: float) -> Location:
        return Rot(Y=side * a)

    for name, (y, z, lens, rad) in FINGERS.items():
        f = h.fingers.get(name, Finger())
        loc = Pos(0, y * kw, z * kl) * Rot(X=f.spread) * flex(f.flex[0])
        if marks is not None:
            marks[f"{name}_mcp"] = loc
        r = rad * kw
        for i, seg in enumerate(lens):
            if i:
                loc = loc * flex(f.flex[i])
                if marks is not None:
                    marks[f"{name}_j{i}"] = loc
            r2 = r * 0.9
            if make:
                out.append(capsule(seg * kl, r, r2).moved(loc))
            if marks is not None:
                marks[f"{name}_m{i}"] = loc * Pos(0, 0, -seg * kl / 2)  # 骨の中点
            loc = loc * Pos(0, 0, -seg * kl)
            r = r2
        if marks is not None:
            marks[f"{name}_tip"] = loc

    bx, by, bz = THUMB_BASE
    lens, rads = THUMB
    th = h.thumb
    # 手のひら側は -side·X。abd は手のひらの面の中で +Y(親指側)へ、palmar は手のひら側へ、rot は長軸まわり
    loc = Pos(-side * bx * kw, by * kw, bz * kl) * Rot(X=th.abd) * flex(th.palmar) * Rot(Z=side * th.rot) * flex(th.flex[0])
    if marks is not None:
        marks["thumb_cmc"] = loc
    for i, seg in enumerate(lens):
        if i:
            loc = loc * flex(th.flex[i])
            if marks is not None:
                marks[f"thumb_j{i}"] = loc
        if make:
            out.append(capsule(seg * kl, rads[i] * kw, rads[i + 1] * kw).moved(loc))
        if marks is not None:
            marks[f"thumb_m{i}"] = loc * Pos(0, 0, -seg * kl / 2)
        loc = loc * Pos(0, 0, -seg * kl)
    if marks is not None:
        marks["thumb_tip"] = loc
    # 水かき(ヒレ)
    cmc = Pos(-side * bx * kw, by * kw, bz * kl) * Rot(X=th.abd) * Rot(Y=side * th.palmar)
    j1 = cmc * Rot(Z=side * th.rot) * Rot(Y=side * th.flex[0]) * Pos(0, 0, -lens[0] * kl)
    tp = j1 * Rot(Y=side * th.flex[1]) * Pos(0, 0, -WEB_THUMB_AT * lens[1] * kl)
    grid, wm = _web(b, side, _v3(cmc.position), _v3(tp.position))
    if make:
        out.append(web_solid(b, grid))
    if marks is not None:
        marks.update({n: Location(tuple(float(v) for v in q)) for n, q in wm.items()})
    return out


def _arm(b: Body, side: int, a: Arm, chest: Location, marks: dict | None = None, make: bool = True) -> dict[str, list[Solid]]:
    sx, sy, sz = b.shoulder
    sh = chest * Pos(side * sx, sy, sz)
    # 外転(Y)→屈曲(X)→内旋(Z)
    up = sh * Rot(Y=-side * a.abd) * Rot(X=a.flex) * Rot(Z=side * a.rot)
    L1, r1, r2 = b.upper_arm
    upper = [capsule(L1, r1, r2).moved(up)] if make else []
    elbow = up * Pos(0, 0, -L1) * Rot(X=a.elbow) * Rot(Z=side * a.pro)
    L2, q1, q2 = b.forearm
    fore = [capsule(L2, q1, q2).moved(elbow)] if make else []
    wrist = elbow * Pos(0, 0, -L2) * Rot(Y=side * a.hand.flex) * Rot(X=-a.hand.dev)
    local: dict = {}
    hand = [s.moved(wrist) for s in _hand(b, side, a.hand, local, make)]
    if marks is not None:
        marks.update({n: (wrist * loc).position for n, loc in local.items()})
        marks["wrist"] = wrist.position
        marks["elbow"] = (up * Pos(0, 0, -L1)).position
    return {"upper_arm": upper, "forearm": fore, "hand": hand}


def _leg(b: Body, side: int, g: Leg, pelvis: Location) -> list[Solid]:
    hip = pelvis * Pos(side * b.hip_half, 0, 0) * Rot(Y=-side * g.abd) * Rot(X=g.flex) * Rot(Z=side * g.rot)
    L1, a1, a2 = b.thigh
    out = [capsule(L1, a1, a2).moved(hip)]
    knee = hip * Pos(0, 0, -L1) * Rot(X=-g.knee)
    L2, b1, b2 = b.shank
    out.append(capsule(L2, b1, b2).moved(knee))
    ankle = knee * Pos(0, 0, -L2) * Rot(X=-g.ankle)
    fl, fw, ft = b.foot
    out.append(rbox((fw, fl, ft), (0, fl / 2 - b.heel, -(b.ankle_h - ft / 2)), 25 * b.stature / 1714.0).moved(ankle))
    return out


def seat_height(pose: Pose, b: Body = MALE) -> float | None:
    """座面の高さ。SEAT_KNEE なら、太ももが水平・すねが鉛直のとき足の裏が床(z = 0)に着く高さ(体格で変わる)。"""
    if pose.seat_h == SEAT_KNEE:
        return b.shank[0] + b.ankle_h - 5.0 * b.stature / 1714.0  # 膝裏の高さ(AIST B25。膝の関節は B25 + 5 に置いている)
    return pose.seat_h


def legs_down(pose: Pose, b: Body = MALE) -> Pose:
    """座面が SEAT_KNEE のとき、すねを鉛直にして足の裏を床に着ける脚の角度(flex・rot・knee。abd はそのまま)に置き換える。"""
    if pose.seat_h != SEAT_KNEE:
        return pose
    from scipy.optimize import least_squares

    pl = _loc_np(pelvis_location(pose, b))

    def solve(side, g):
        def res(x):
            fl, ro, kn = x
            hip = pl @ _tm(side * b.hip_half, 0, 0) @ _rm(1, -side * g.abd) @ _rm(0, fl) @ _rm(2, side * ro)
            knee = hip @ _tm(0, 0, -b.thigh[0]) @ _rm(0, -kn)
            ank = knee @ _tm(0, 0, -b.shank[0])
            return [ank[0, 3] - knee[0, 3], ank[1, 3] - knee[1, 3], ank[2, 3] - b.ankle_h]
        x = least_squares(res, [g.flex, g.rot, g.knee]).x
        return replace(g, flex=float(x[0]), rot=float(x[1]), knee=float(x[2]))

    return replace(pose, leg_r=solve(1, pose.leg_r), leg_l=solve(-1, pose.leg_l))


def pelvis_location(pose: Pose, b: Body = MALE) -> Location:
    sh = seat_height(pose, b)
    z = b.hip_z if sh is None else sh + b.seat_dz
    return Location((0.0, 0.0, z))


def chest_location(pose: Pose = HORN_SEATED, b: Body = MALE) -> Location:
    """胸の枠。腰(lumbar)で 回し(Z)→ 横の曲げ(Y)→ 前傾(X)の順。"""
    return pelvis_location(pose, b) * Pos(0, 0, b.lumbar_z) * Rot(Z=-pose.twist) * Rot(Y=pose.side_bend) * Rot(X=-pose.lean)


def neck_location(pose: Pose = HORN_SEATED, b: Body = MALE) -> Location:
    """首の枠。胴の回しと横の曲げは首で打ち消す(頭は前を向き、傾かない。2026-12-20)。"""
    undo = Rot(X=pose.lean) * Rot(Y=-pose.side_bend) * Rot(Z=pose.twist) * Rot(X=-pose.lean)
    return chest_location(pose, b) * Pos(*b.neck_base) * undo * Rot(X=-pose.neck)


def head_location(pose: Pose = HORN_SEATED, b: Body = MALE) -> Location:
    """頭の枠(build_manikin と同じ連鎖)。"""
    return neck_location(pose, b) * Pos(0, 0, b.neck_l) * Rot(X=-pose.head)


def build_manikin(pose: Pose = HORN_SEATED, b: Body = MALE) -> dict[str, Compound]:
    """部位名 → Compound。名前は head, neck, torso, pelvis, upper_arm_r, forearm_r, hand_r, leg_r(左は _l)。"""
    pelvis = pelvis_location(pose, b)
    chest = chest_location(pose, b)
    neck = neck_location(pose, b)
    head = head_location(pose, b)
    sx, sy, sz = b.shoulder
    parts: dict[str, list[Solid]] = {
        "pelvis": [ellipsoid(b.pelvis_c, b.pelvis_r).moved(pelvis)],
        "torso": [ellipsoid(b.chest_c, b.chest_r).moved(chest)]
        + [capsule_between(b.shoulder_root, (side * sx, sy, sz), *b.shoulder_r).moved(chest) for side in (1, -1)],
        "neck": [capsule(b.neck_l, b.neck_r, b.neck_r * 0.9).moved(neck * Rot(X=180))],
        "head": [ellipsoid(b.head_c, b.head_r).moved(head)],
    }
    pose = legs_down(pose, b)
    for side, tag, arm, leg in ((1, "r", pose.arm_r, pose.leg_r), (-1, "l", pose.arm_l, pose.leg_l)):
        for name, solids in _arm(b, side, arm, chest).items():
            parts[f"{name}_{tag}"] = solids
        parts[f"leg_{tag}"] = _leg(b, side, leg, pelvis)
    return {n: Compound(s) for n, s in parts.items()}


# ---- 目印だけの速い計算(NumPy の 4×4 行列)。形は作らない。腕・指の角度の逆算に使う(2026-12-20) ----
# build123d の Location の掛け算は 1 回ごとに OCP のオブジェクトを作るので遅い。中身は同じ変換を行列で計算する。


def _tm(x: float, y: float, z: float) -> np.ndarray:
    m = np.eye(4)
    m[:3, 3] = (x, y, z)
    return m


def _rm(axis: int, deg: float) -> np.ndarray:
    a = math.radians(deg)
    c, s_ = math.cos(a), math.sin(a)
    m = np.eye(4)
    i, j = [(1, 2), (2, 0), (0, 1)][axis]
    m[i, i], m[i, j], m[j, i], m[j, j] = c, -s_, s_, c
    return m


def hand_marks_np(b: Body, side: int, h: Hand) -> dict[str, np.ndarray]:
    """_hand の目印(手首の枠の 4×4 行列)。名前は _hand の marks と同じ。"""
    kl, kw = b.hand_len, b.hand_w
    t, w, ln = PALM[0] * kw, PALM[1] * kw, PALM[2] * kl
    z0 = PALM_Z0 * kl
    mk = {"palm": _tm(0, 0, z0 - ln / 2), "palm_n": _tm(-side * 30.0, 0, z0 - ln / 2)}
    for i, (a, c, d) in enumerate((a, c, d) for a in (-1, 1) for c in (-1, 1) for d in (0, 1)):
        mk[f"palm_c{i}"] = _tm(a * t / 2, c * w / 2, z0 - d * ln)
    for name, (y, z, lens, _) in FINGERS.items():
        f = h.fingers.get(name, Finger())
        loc = _tm(0, y * kw, z * kl) @ _rm(0, f.spread) @ _rm(1, side * f.flex[0])
        mk[f"{name}_mcp"] = loc
        for i, seg in enumerate(lens):
            if i:
                loc = loc @ _rm(1, side * f.flex[i])
                mk[f"{name}_j{i}"] = loc
            mk[f"{name}_m{i}"] = loc @ _tm(0, 0, -seg * kl / 2)
            loc = loc @ _tm(0, 0, -seg * kl)
        mk[f"{name}_tip"] = loc
    bx, by, bz = THUMB_BASE
    lens, _ = THUMB
    th = h.thumb
    loc = _tm(-side * bx * kw, by * kw, bz * kl) @ _rm(0, th.abd) @ _rm(1, side * th.palmar) @ _rm(2, side * th.rot) @ _rm(1, side * th.flex[0])
    mk["thumb_cmc"] = loc
    for i, seg in enumerate(lens):
        if i:
            loc = loc @ _rm(1, side * th.flex[i])
            mk[f"thumb_j{i}"] = loc
        mk[f"thumb_m{i}"] = loc @ _tm(0, 0, -seg * kl / 2)
        loc = loc @ _tm(0, 0, -seg * kl)
    mk["thumb_tip"] = loc
    tp = mk["thumb_j1"] @ _tm(0, 0, -WEB_THUMB_AT * THUMB[0][1] * b.hand_len)
    _, wm = _web(b, side, mk["thumb_cmc"][:3, 3], tp[:3, 3])
    for n, q in wm.items():
        mk[n] = _tm(*q)
    return mk


def _loc_np(loc: Location) -> np.ndarray:
    t = loc.wrapped.Transformation()
    return np.array([[t.Value(i, j) for j in range(1, 5)] for i in range(1, 4)] + [[0.0, 0.0, 0.0, 1.0]])


_CHEST: dict = {}
_HAND: dict = {}


def _hand_pts(b: Body, side: int, h: Hand):
    """手の目印の位置(手首の枠)の (名前, N×3)。指と親指が同じなら覚えたものを使う(手首の角度は含まないので、腕の逆算では
    同じ手の形が何度も来る)。"""
    key = (id(h.fingers), id(h.thumb), side, id(b))
    hit = _HAND.get(key)
    if hit is not None and hit[0] is h.fingers and hit[1] is h.thumb:
        return hit[2], hit[3]
    mk = hand_marks_np(b, side, h)
    names = list(mk)
    local = np.array([mk[n][:3, 3] for n in names])
    if len(_HAND) > 64:
        _HAND.clear()
    _HAND[key] = (h.fingers, h.thumb, names, local)
    return names, local


def _chest_np(seat_h, lean, twist, side_bend, b: Body) -> np.ndarray:
    """胸の枠の 4×4(chest_location と同じ。胴の姿勢ごとに覚える。腕の逆算で何度も使うので)。"""
    key = (seat_h, lean, twist, side_bend, id(b))
    if key not in _CHEST:
        if len(_CHEST) > 256:
            _CHEST.clear()
        _CHEST[key] = _loc_np(chest_location(Pose(seat_h=seat_h, lean=lean, twist=twist, side_bend=side_bend), b))
    return _CHEST[key]


def arm_marks_np(pose: Pose, side: int, b: Body = MALE) -> dict[str, np.ndarray]:
    """arm_marks と同じ目印のワールド位置(NumPy の 3 成分)。"""
    a = pose.arm_r if side > 0 else pose.arm_l
    sx, sy, sz = b.shoulder
    sh = _chest_np(pose.seat_h, pose.lean, pose.twist, pose.side_bend, b) @ _tm(side * sx, sy, sz)
    up = sh @ _rm(1, -side * a.abd) @ _rm(0, a.flex) @ _rm(2, side * a.rot)
    L1 = b.upper_arm[0]
    L2 = b.forearm[0]
    el = up @ _tm(0, 0, -L1)
    wrist = el @ _rm(0, a.elbow) @ _rm(2, side * a.pro) @ _tm(0, 0, -L2) @ _rm(1, side * a.hand.flex) @ _rm(0, -a.hand.dev)
    names, local = _hand_pts(b, side, a.hand)
    pts = local @ wrist[:3, :3].T + wrist[:3, 3]
    out = dict(zip(names, pts))
    out["wrist"] = wrist[:3, 3]
    out["elbow"] = el[:3, 3]
    out["shoulder"] = sh[:3, 3]
    return out


def arm_marks(pose: Pose, side: int, b: Body = MALE) -> dict[str, Vector]:
    """腕の目印のワールド位置(wrist, elbow, palm, <指>_tip, thumb_tip など)。形は作らない。side: 右 +1, 左 -1。"""
    marks: dict = {}
    _arm(b, side, pose.arm_r if side > 0 else pose.arm_l, chest_location(pose, b), marks, make=False)
    return marks


def lips_point(pose: Pose = HORN_SEATED, b: Body = MALE) -> Vector:
    """唇の位置(頭の楕円体の前の面、中心から mouth_dz の高さ)。"""
    cx, cy, cz = b.head_c
    rx, ry, rz = b.head_r
    y = ry * math.sqrt(1.0 - (b.mouth_dz / rz) ** 2)
    return (head_location(pose, b) * Location((cx, cy + y, cz + b.mouth_dz))).position


def landmarks(b: Body = MALE) -> dict[str, float]:
    """立ち姿勢での高さ(確認用): 頭頂・あご・口・肩の肉の上端・肘・手首・中指の先・股関節・膝。"""
    parts = build_manikin(STANDING, b)
    mk = arm_marks(STANDING, 1, b)
    return {
        "頭頂": parts["head"].bounding_box().max.Z,
        "あご": parts["head"].bounding_box().min.Z,
        "口": lips_point(STANDING, b).Z,
        "肩の上端": parts["torso"].bounding_box().max.Z,
        "肘": mk["elbow"].Z,
        "手首": mk["wrist"].Z,
        "中指の先": mk["middle_tip"].Z - b.hand_w * 9.0,
        "股関節": b.hip_z,
        "膝": b.hip_z - b.thigh[0],
        "座高": build_manikin(SEATED, b)["head"].bounding_box().max.Z - SEAT_H,
    }


# ---------------------------------------------------------------- 実行
def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--pose", choices=sorted(POSES), default="horn")
    ap.add_argument("--sex", choices=sorted(BODIES), default="male")
    ap.add_argument("--port", type=int, default=3941)
    ap.add_argument("--check", action="store_true", help="立ち姿勢の高さを AIST の平均と並べて出す")
    ap.add_argument("--no-show", action="store_true")
    args = ap.parse_args(argv)

    b = BODIES[args.sex]
    if args.check:
        a = aist(args.sex)
        ref = {"頭頂": a["B1"], "あご": a["B1"] - a["A36"], "肩の上端": a["B8"], "肘": a["B20"], "手首": a["B21"], "中指の先": a["B22"],
               "股関節": a["B15"], "膝": a["B25"], "座高": a["I1"]}
        for n, v in landmarks(b).items():
            print(f"{n:6s} モデル {v:7.1f}" + (f"  AIST {ref[n]:7.1f}  差 {v - ref[n]:+6.1f}" if n in ref else ""))
    parts = build_manikin(POSES[args.pose], b)
    names = list(parts)
    if not args.no_show:
        os.environ.setdefault("OCP_VIEWER_REGISTRY", str(Path(__file__).resolve().parents[3] / f"output/viewer_registry_{args.port}"))
        from ocp_vscode import Camera

        from claude_cad.viewer import show

        show(*parts.values(), names=names, colors=[SKIN] * len(names), port=args.port, reset_camera=Camera.KEEP)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import manikin

    manikin.main()
