"""model_k の B♭ 第 3 抜差の頭管(2026-12-24 ユーザー指示)。平面 Z = 34、G2。

model202611 の b3bow は、奥まで差し込むと左肩が 1番管に 6.1 食い込む。桂から桂までの芯線の長さを同じ 349.506 に保ち、
F 第 3 の頭管 k_f3bow を縮小したような形にした(2026-12-24 ユーザー指示。先に作った、曲線部を下げて張り出しを細くした形は不採用)。
曲率は、曲線部の弧長の 3 次 B スプライン 1 本で表す(両端の制御点は 0。直線と曲率までつながる)。制御点 CTRL は次の条件で解いた値:
曲率 × 長さの分布を k_f3bow に近づける、内側の管を第 3 の −X 側の外管へ寄せる(隙間 4〜5。k_f3bow は約 5)、
1番管・ベル・ベルスクリューに当たらない(抜き量 0〜62 の全部。中管を 10 短くしてムダ管を入れる前提)、自分どうし 3.55、
曲率の変化はなだらかに。
続けて(どちらも 2026-12-24 ユーザー指示)、−X への張り出しを約 4 増やして一番張り出す所の曲げ半径を 73 → 55 に丸め、
−X 側の直線に続く最初の曲げ(内側の U)を R17.5(b3bow と同じ)→ R15 に小さくした。空いた長さを、桂に刺さる直線部(14.5・14.5。b3bow は 7・14)と、
外管への近さに回した。
自分どうしが一番近い所は、内側の U の底(接線が X 方向)にそろえた。外側の曲線の底も同じ X にあり、支柱は Y 方向にまっすぐ立つ。
1番管かベルの位置を変えたら、解き直しが要るかを確かめる。
座標は b3bow と同じ局所(入口の脚 x = 0、出口の脚 x = 20、脚は −Y へ、継ぎ目 y = 0)。ワールドは x_w = −25 − x、y_w = Y_JOINT + y。
"""

from __future__ import annotations

import math

from k_f3bow import Y_JOINT, edge  # noqa: F401  (パスの追加も k_f3bow が行う)
from shape_cache import memo, part

Z_BOW = 34.0
PITCH = 20.0
LENGTH = 349.50550016685213  # 桂から桂までの芯線の長さ(model202611 の trimmed_bow("b3bow") と同じ)
LEGS = (14.47418708, 14.46844359)  # 継ぎ目から曲がり始めまでの直線(入口、出口)
CTRL = [0.01199916, 0.03254415, 0.03300751, 0.02356494, 0.02330775, 0.02114515, 0.01808409, 0.01810572, 0.01878593, 0.02206058, 0.02917074, 0.04456603, 0.05399971, 0.05649185, 0.02348068, -0.03884171, -0.06788738, -0.06649749, -0.06202275, -0.02054015]  # 曲率の制御点(両端の 0 を除く)
N = 2001


@memo("k_bb3bow_curve")
def curve():
    """dict: s・k・xy(曲線部の弧長・曲率・点)。CTRL の丸めの分は、制御点を最小の量だけ動かして両端の位置と向きに合わせる。"""
    import numpy as np
    from scipy.interpolate import BSpline

    a, b = LEGS
    n = len(CTRL) + 2
    s = np.linspace(0.0, LENGTH - a - b, N)
    knots = np.r_[[0.0] * 3, np.linspace(0, 1, n - 2), [1.0] * 3]
    basis = BSpline.design_matrix(np.clip(np.linspace(0, 1, N), 0, 1 - 1e-12), knots, 3).toarray()[:, 1:-1]

    def cum(f):
        return np.r_[0.0, np.cumsum((f[1:] + f[:-1]) / 2 * s[1])]

    def shape(c):
        th = -math.pi / 2 + cum(basis @ c)
        return th, np.column_stack([cum(np.cos(th)), -a + cum(np.sin(th))])

    def miss(c):
        th, p = shape(c)
        return np.r_[(th[-1] - math.pi / 2) * 100, p[-1] - [PITCH, -b]]

    c = np.array(CTRL)
    for _ in range(8):
        jac = np.column_stack([(miss(c + 1e-6 * e) - miss(c - 1e-6 * e)) / 2e-6 for e in np.eye(len(c))])
        c = c - np.linalg.lstsq(jac, miss(c), rcond=None)[0]
    return {"s": s, "k": basis @ c, "xy": shape(c)[1], "miss": miss(c)}


@part("k_bb3bow")
def bow():
    """頭管(ワールド、奥まで差し込んだ位置)。"""
    import bow_spline as BS
    from build123d import Edge, Plane, Pos, Vector, Wire, mirror

    a, b = LEGS
    xy = curve()["xy"].copy()
    xy[0], xy[-1] = (0.0, -a), (PITCH, -b)
    e1, e3 = Edge.make_line((0, 0, 0), (0, -a, 0)), Edge.make_line((PITCH, -b, 0), (PITCH, 0, 0))
    tube = BS.planar_tube(Wire([e1, edge(xy), e3]), Vector(0, 0, 0), Vector(0, -1, 0))
    return Pos(-25.0, Y_JOINT, Z_BOW) * mirror(tube, Plane.YZ)
