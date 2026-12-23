"""model_k の植込まわりの管(外径 12.8 / 内径 12.0)。

一般原則: U 字管は、両端に長さ U_STRAIGHT(5)の直線を入れる(2026-12-23 ユーザー指示)。新しい U 字管も u_tube で作る。

- bb_u1: 第 1 の 2 階(B♭ 管の階)右の枝管の出口から出る U 字管(2026-12-23 ユーザー指示)。
  ピッチ(脚の芯の間隔)は 50(暫定)。もう一方の脚が Z = 34 + 15 になるよう、X 軸(枝管の出口の軸)まわりに回す。脚は −Y 側へ置く
  (指示は Z だけ。参考にした写真では、この管は抜差の側を回る)。
  −Y 側の直線は x = BB_U1_X_END(45)まで延ばす(同日の指示)。
- bb_s1: bb_u1 の −Y 側の出口から −X へ、x = BB_S1_X_END までの直管(2026-12-23 ユーザー指示)。
- bb_l1: bb_s1 の先から、第 4 の 1 階 −Y の枝管の出口へ L 字に下がる管(2026-12-23 ユーザー指示)。直線は bb_s1 の側が 20、第 4 の側が 5。
  2 つの軸は交わらない(同じ平面に載らない)ので、間は 3 次元の 5 次ベジェ。両端で曲率 0(G2)、最小曲げ半径 BB_L1_RMIN 以上で
  K2(曲率の 2 乗の積分 × 長さ)が最小の形。
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT / "cad/valves/ocp") not in sys.path:
    sys.path.append(str(ROOT / "cad/valves/ocp"))

from shape_cache import memo, part  # noqa: E402

U_STRAIGHT = 5.0  # U 字管の両端の直線(一般原則)

BB_U1_START = (52.5, 10.0, 34.0)  # 第 1 の 2 階右の枝管の出口の端面の中心(+X 向き)
BB_U1_PITCH = 50.0  # 暫定
BB_U1_DZ = 15.0  # もう一方の脚の Z の上がり
BB_U1_SIDE = -1.0  # もう一方の脚を置く側(−1 = −Y)
BB_U1_X_END = 45.0  # bb_u1 の −Y 側の直線の終わりの x
BB_S1_X_END = -25.0  # bb_s1 の終わり(bb_l1 との継ぎ目)の x。bb_l1 の直線をここまで伸ばす(2026-12-23 ユーザー指示)
BB_L1_X_BEND = -45.0  # bb_l1 の曲がり始めの x。継ぎ目が −25 になる前は、継ぎ目 = 曲がり始め + 5 だった: 継ぎ目 −45 → −40(2026-12-23 ユーザー指示「L 字が外管と 2 程度になるまで右へ詰める、0.5 刻み」)。
# 第 3 の B♭ の左の外管との距離は、−40 までは直管の高さで決まる 1.80 のまま、−39.5 で 1.78、−39 で 1.72、−38 で 1.55 と縮む
BB_L1_RMIN = 16.0  # bb_l1 の芯線の最小曲げ半径。条件なしの K2 最小では 13.0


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
    return Pos(x, y, z) * Rot(0, 0, 180) * straight_tube(0.0, x - BB_S1_X_END)


@memo("k_bb_l1_points")
def bb_l1_points():
    """bb_l1 のベジェの制御点 6 つ(両端の直線の先どうしの間)。始めと終わりの 3 点ずつが一直線なので、端の曲率は 0。"""
    import numpy as np
    from model_k import v4_y_exit
    from scipy.optimize import minimize

    _, y, z = bb_u1_end()
    end, out = v4_y_exit("F1")
    u, w = np.array([-1.0, 0.0, 0.0]), -np.array(out)  # 始めと終わりの進む向き
    p0, p5 = np.array([BB_L1_X_BEND, y, z]), np.array(end) - U_STRAIGHT * w
    t = np.linspace(0, 1, 801)[:, None]

    def points(x):
        a1, a2, b1, b2 = np.abs(x)
        return np.array([p0, p0 + a1 * u, p0 + (a1 + a2) * u, p5 - (b1 + b2) * w, p5 - b1 * w, p5])

    def curvature(p):
        d1, d2 = 5 * np.diff(p, axis=0), 20 * np.diff(p, n=2, axis=0)
        v = sum(math.comb(4, i) * t**i * (1 - t) ** (4 - i) * d1[i] for i in range(5))
        a = sum(math.comb(3, i) * t**i * (1 - t) ** (3 - i) * d2[i] for i in range(4))
        speed = np.linalg.norm(v, axis=1)
        return np.linalg.norm(np.cross(v, a), axis=1) / speed**3, speed

    def cost(x):
        k, speed = curvature(points(x))
        return np.mean(k**2 * speed) * np.mean(speed) + 1e4 * max(0.0, k.max() * BB_L1_RMIN - 1) ** 2 + 1e3 * sum(max(0.0, 1 - abs(v)) ** 2 for v in x)

    best = min((minimize(cost, g, method="Nelder-Mead", options={"maxfev": 1500, "xatol": 1e-5, "fatol": 1e-8}) for g in ((2, 17, 4, 13), (3, 22, 7, 3))), key=lambda q: q.fun)
    k, speed = curvature(points(best.x))
    print(f"bb_l1: 最小曲げ半径 {1 / k.max():.3f}、芯線 {np.mean(speed) + BB_S1_X_END - BB_L1_X_BEND + U_STRAIGHT:.3f}、|x| {np.abs(best.x).round(3).tolist()}")
    return points(best.x).round(6).tolist()


@part("k_bb_l1")
def bb_l1():
    from build123d import Circle, Edge, Line, Plane, Vector, Wire, sweep
    from knuckle import ID, OD
    from model_k import v4_y_exit

    _, y, z = bb_u1_end()
    p = [Vector(*q) for q in bb_l1_points()]
    a, b = Vector(BB_S1_X_END, y, z), Vector(*v4_y_exit("F1")[0])
    path = Wire([Line(a, p[0]), Edge.make_bezier(*p).to_splines(), Line(p[-1], b)])  # ベジェのままでは掃引できない
    return sweep(Plane(origin=a, z_dir=(-1, 0, 0)) * (Circle(OD / 2) - Circle(ID / 2)), path)
