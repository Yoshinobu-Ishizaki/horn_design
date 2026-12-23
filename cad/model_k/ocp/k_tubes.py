"""model_k の植込まわりの管(外径 12.8 / 内径 12.0)。

一般原則: U 字管は、両端に長さ U_STRAIGHT(5)の直線を入れる(2026-12-23 ユーザー指示)。新しい U 字管も u_tube で作る。

- bb_u1: 第 1 の 2 階(B♭ 管の階)右の枝管の出口から出る U 字管(2026-12-23 ユーザー指示)。
  ピッチ(脚の芯の間隔)は BB_U1_PITCH。もう一方の脚が Z = 34 + 15 になるよう、X 軸(枝管の出口の軸)まわりに回す。脚は −Y 側へ置く
  (指示は Z だけ。参考にした写真では、この管は抜差の側を回る)。
  −Y 側の直線は x = BB_U1_X_END(45)まで延ばす(同日の指示)。
- bb_s1: bb_u1 の −Y 側の出口から −X へ、bb_u2 の始まりまでの直管(2026-12-23 ユーザー指示)。
- bb_u2: bb_s1 の先から、第 4 の 1 階 −X の枝管の出口へ戻る U 字管(2026-12-24 ユーザー指示)。両端の x は枝管の出口(−87.5)にそろえ、
  両端の直線は U_STRAIGHT。ピッチは直管と枝管の芯の間隔で決まり、57.44。
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT / "cad/valves/ocp") not in sys.path:
    sys.path.append(str(ROOT / "cad/valves/ocp"))

from shape_cache import part  # noqa: E402

U_STRAIGHT = 5.0  # U 字管の両端の直線(一般原則)

BB_U1_START = (52.5, 10.0, 34.0)  # 第 1 の 2 階右の枝管の出口の端面の中心(+X 向き)
BB_U1_PITCH = 50.0  # 暫定。1番管をまっすぐ入れるため 36.5 まで詰めたが、第 4 の 2 階 −Y に入る主管補助管が厳しくなるので戻した(2026-12-24 ユーザー指示)
BB_U1_DZ = 15.0  # もう一方の脚の Z の上がり
BB_U1_SIDE = -1.0  # もう一方の脚を置く側(−1 = −Y)
BB_U1_X_END = 45.0  # bb_u1 の −Y 側の直線の終わりの x

def bb_u1_end():
    """もう一方の脚の端の中心(−X 向きに出る)。"""
    _, y, z = BB_U1_START
    return BB_U1_X_END, y + BB_U1_SIDE * math.sqrt(BB_U1_PITCH**2 - BB_U1_DZ**2), z + BB_U1_DZ


def u_tube(start, end, direction):
    """U 字管の壁: start から direction(単位ベクトル)へ直線、180° の円弧、戻りの直線で end へ。
    直線は、短い方が U_STRAIGHT、もう一方はそれに端のずれ(direction の向きの start と end の差)を足した長さ。
    ピッチは start → end の、direction に垂直な成分の長さ。"""
    from build123d import Circle, Line, Plane, ThreePointArc, Vector, Wire, sweep
    from knuckle import ID, OD

    a, b, d = Vector(*start), Vector(*end), Vector(*direction)
    top = max(a.dot(d), b.dot(d)) + U_STRAIGHT  # 円弧の始まり・終わりの、direction の向きの位置
    a1, b1 = a + d * (top - a.dot(d)), b + d * (top - b.dot(d))
    path = Wire([Line(a, a1), ThreePointArc(a1, (a1 + b1) / 2 + d * ((b1 - a1).length / 2), b1), Line(b1, b)])
    return sweep(Plane(origin=a, z_dir=d) * (Circle(OD / 2) - Circle(ID / 2)), path)


@part("k_bb_u1")
def bb_u1():
    return u_tube(BB_U1_START, bb_u1_end(), (1.0, 0.0, 0.0))


@part("k_bb_s1")
def bb_s1():
    from build123d import Pos, Rot
    from knuckle import straight_tube

    x, y, z = bb_u1_end()
    return Pos(x, y, z) * Rot(0, 0, 180) * straight_tube(0.0, x - bb_u2_ends()[0][0])


def bb_u2_ends():
    """(bb_s1 の側の端, 第 4 の 1 階 −X の枝管の出口)。どちらも、管は端から −X へ出る。"""
    from model_k import FLOORS, V4_TUBE_END, V4_X, V4_Y

    x = V4_X - V4_TUBE_END
    _, y, z = bb_u1_end()
    return (x, y, z), (x, V4_Y, FLOORS["F1"])


@part("k_bb_u2")
def bb_u2():
    return u_tube(*bb_u2_ends(), (-1.0, 0.0, 0.0))


def bb_u2_axis(step=0.5):
    """bb_s1 と bb_u2 の芯線の点列(1番管がくぐる相手)。"""
    import numpy as np

    a, b = (np.array(v) for v in bb_u2_ends())
    d, c, r = np.array([-1.0, 0.0, 0.0]), (a + b) / 2, np.linalg.norm(b - a) / 2
    q = np.linspace(0, math.pi, int(math.pi * r / step) + 1)[:, None]
    run = np.arange(-60.0, U_STRAIGHT, step)[:, None]  # 直管は口から 60 の範囲だけ
    return np.r_[a + run * d, c + U_STRAIGHT * d + r * (np.cos(q) * (a - c) / r + np.sin(q) * d), b + np.arange(U_STRAIGHT, -step / 2, -step)[:, None] * d]
