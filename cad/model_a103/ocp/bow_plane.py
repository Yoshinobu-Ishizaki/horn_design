"""model_a103 の主管抜差・F 管抜差の頭を置く平面(主管頭平面)。作り方は model202611 と同じ
(cad/model202611/body_assy/main_aux_tube/ocp/main_aux.py の P1・P2、2026-12-13 ユーザー指示):
1. 平面 x = X_P1 より +X 側のベルと 1番管の表面を、その平面へ X 方向に投影し、Y ごとの Z の最大(+Z 側の輪郭)を取る。
2. Y が FIT_Y の範囲の輪郭を直線 z = a·y + b で近似する(最小二乗)。
3. その直線を通り X 方向に伸びる(YZ に直交する)平面を、+Z 側へ法線方向に OFFSET ずらしたのが主管頭平面: z = a·y + b + OFFSET·√(1 + a²)。
X_P1・FIT_Y は model202611(87.5、y −175〜60)を、ベルの曲げ内側の円の中心のずれ((5, −60) → (10, −23)、+5・+37)だけずらした値。
作図用の要素(輪郭・近似直線・平面)はモデルに入れない。結果の係数を A・B に書いておく。

    uv run python cad/model_a103/ocp/bow_plane.py    # 求め直して表示(係数を印字)
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

X_P1 = 92.5
FIT_Y = (-138.0, 97.0)
OFFSET = 10.0
BIN = 1.0
A, B = -0.06658, 78.2772 + 1.5  # 主管頭平面 z = A·y + B(ベルを Z へ 1.5 上げた分を足す(valve_layout.BELL_DZ)。2026-12-13、1番管を 10 下げて求め直した値。ずれの最大 2.119・rms 0.375。その前は -0.06611 y + 78.3188:近似直線 z = -0.06611 y + 68.2970、235 区間、ずれの最大 3.248・rms 0.332。model202611 は -0.06624 y + 75.6983)


def upper_profile(shapes, x_p1=X_P1):
    pts = []
    for s in shapes:
        v, _ = s.tessellate(0.05, 0.1)  # model202611 と同じ細かさ
        pts += [(p.X, p.Y, p.Z) for p in v]
    P = np.array(pts)
    P = P[P[:, 0] >= x_p1]
    ys, zs = [], []
    for lo in np.arange(P[:, 1].min(), P[:, 1].max() + BIN, BIN):
        m = (P[:, 1] >= lo) & (P[:, 1] < lo + BIN)
        if m.any():
            i = np.argmax(P[m, 2])
            ys.append(P[m][i, 1])
            zs.append(P[m][i, 2])
    return np.array(ys), np.array(zs)


def solve():
    import valve_layout as L

    d = dict(L.bell_parts())
    ys, zs = upper_profile([d["bell03_bell_wall"], d["bell03_branch1_wall"]])
    m = (ys >= FIT_Y[0]) & (ys <= FIT_Y[1])
    a, b = np.polyfit(ys[m], zs[m], 1)
    res = zs[m] - (a * ys[m] + b)
    return a, b + OFFSET * math.sqrt(1 + a * a), dict(fit_b=b, n=int(m.sum()), y_range=(float(ys.min()), float(ys.max())),
                                                       res_max=float(np.abs(res).max()), res_rms=float(np.sqrt((res**2).mean())))


if __name__ == "__main__":
    a, b2, info = solve()
    print(f"fit z = {a:.5f} y + {info['fit_b']:.4f} (slope {math.degrees(math.atan(a)):.3f} deg), {info['n']} bins, profile y {info['y_range'][0]:.1f}..{info['y_range'][1]:.1f}, "
          f"residual max {info['res_max']:.3f} rms {info['res_rms']:.3f}")
    print(f"main bow plane: z = {a:.5f} y + {b2:.4f}")
