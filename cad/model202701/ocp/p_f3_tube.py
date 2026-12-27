"""Pine の F 管 3: 第 3 の 1 階左上の枝管から、ベルの内円に沿って下り、F 管抜差の中管 1 まで(2026-12-27 ユーザー指示)。

枝管の向き(斜め 45°)へ出て左へ回り、ベルの内円と同心の円(半径 RING)に沿って −Y へ進みながら Z を上げ、+X を向いて中管 1 に入る。
平面図は p_route.hug(どこも反時計回りで、曲率はなだらかに変わる)。
"""

from __future__ import annotations

import math

import model202701
import p_route as R
import p_slides
from shape_cache import memo, part

D45 = math.sqrt(0.5)
PORT = (-35.0 - 17.5 * D45, 17.5 * D45, 17.0)  # 第 3 の 1 階左上の枝管の端面(向きは 135°)
RING = 129.4  # 沿う円の半径。ベルとの外面どうしの隙間が 1.4 になる値(2026-12-27 ユーザー指示)
S0, R_OUT = 6.0, 40.0  # 枝管の側の直線、内円から離れる曲げの半径


@memo("pine_f3_curve")
def curve():
    import numpy as np

    x1, y1, z1 = p_slides.tube_end("f_slide", 1)[0]
    h = R.hug(PORT[:2], 135.0, S0, 1, model202701.BELL_CENTER[:2], RING, R_OUT, y1, 360.0)
    st = x1 - float(h[0][-1, 0])
    xy, s, th = R.join(h, [st])
    left = np.where(xy[:, 0] < -60)[0]  # 左の側だけで、y の位置を引く
    at = lambda y: float(s[left[len(left) // 4:]][np.argmin(np.abs(xy[left[len(left) // 4:], 1] - y))])  # noqa: E731
    r = R.spatial(xy, s, th, [(0, PORT[2]), (at(18.0), 20.0), (at(-20.0), 36.0), (at(-50.0), 52.0), (at(-85.0), 74.0), (s[-1] - st + 10, z1), (s[-1], z1)], 0.0, 0.0)
    return r | {"solution": [float(v) for v in h[3]], "straight": st, "xmin": float(xy[:, 0].min()), "top": float(xy[:, 1].max())}


def wire():
    """芯線。第 3 の枝管 → F 管抜差。"""
    return R.wire(curve())


@part("pine_f3_tube")
def parts():
    return {"f3_tube": R.tube(wire())}


if __name__ == "__main__":
    import p_f3_tube as F

    print({k: v for k, v in F.curve().items() if k != "points"}, "最小 R", R.rmin(F.wire()))
