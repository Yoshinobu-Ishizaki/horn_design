"""B♭ 第 3 抜差の頭管。平面 Z = 34、G2。

共通の部品。第 1〜3 抜差は、特殊な例を除いて全モデルで同じ物を使う(2026-12-27 ユーザー指示)。model_k で作り(2026-12-24 ユーザー指示)、
model_milano が使っていた形(コミット 812ed40。以下の経過は model_k のもの)。抜差の組み立ては cad/valves/ocp/bb_slide.bow_axis から使う。

前の共通の形(bow_spline の b3bow)は、奥まで差し込むと左肩が 1番管に 6.1 食い込む。桂から桂までの芯線の長さを同じ 349.506 に保ち、
F 第 3 の頭管 f3bow_slide を縮小したような形にした(2026-12-24 ユーザー指示。先に作った、曲線部を下げて張り出しを細くした形は不採用)。
曲率は、一定の段 4 つを余弦でなだらかにつなぐ(両端は 0。直線と曲率までつながる。2026-12-26 から。前は B スプライン)。形は最初、次の条件で解いた:
曲率 × 長さの分布を f3bow_slide に近づける、内側の管を第 3 の −X 側の外管へ寄せる(隙間 4〜5。f3bow_slide は約 5)、
1番管・ベル・ベルスクリューに当たらない(抜き量 0〜62 の全部。中管を 10 短くしてムダ管を入れる前提)、自分どうし 3.55、
曲率の変化はなだらかに。
続けて(どちらも 2026-12-24 ユーザー指示)、−X への張り出しを約 4 増やして一番張り出す所の曲げ半径を 73 → 55 に丸め、
−X 側の直線に続く最初の曲げ(内側の U)を R17.5(b3bow と同じ)→ R15 に小さくした。空いた長さを、桂に刺さる直線部(14.5・14.5。b3bow は 7・14)と、
外管への近さに回した。
自分どうしが一番近い所は、内側の U の底(接線が X 方向)にそろえた。外側の曲線の底も同じ X にあり、支柱は Y 方向にまっすぐ立つ。
2026-12-26 ユーザー指示「底の y を B♭ 第 1 の頭管とほとんど同じに(F の 1・3 に倣う)」「−X 側外管への膨らみは維持、もっと丸く(F 第 3 と相似に)」「自分どうしの最近接は底に」
「+Y 側をもっと円に、全体の曲率を下げて変動を少なく」: 底の y −143.5(芯線。外面 −149.9 = B♭ 第 1)、直線 14.5 → 19.5、頂点の y −55 → −59、張り出しの x −111 → −114。
曲率の符号が反転する所の移り変わりは 18 → 34 に伸ばした(同日「変化を緩和」)。内側と外側の U の底は同じ X で、間隔 3.6。
1番管かベルの位置を変えたら、解き直しが要るかを確かめる。
座標は b3bow と同じ局所(入口の脚 x = 0、出口の脚 x = 20、脚は −Y へ、継ぎ目 y = 0)。ワールドは x_w = −25 − x、y_w = Y_JOINT + y。
"""

from __future__ import annotations

import math

from f3bow_slide import Y_JOINT, edge  # noqa: F401  (パスの追加も f3bow_slide が行う)
from shape_cache import memo, part

Z_BOW = 34.0
PITCH = 20.0
LENGTH = 349.50550016685213  # 桂から桂までの芯線の長さ(bow_spline の b3bow を桂の位置で切った長さと同じ)
LEGS = (19.47418708, 19.46844359)  # 継ぎ目から曲がり始めまでの直線(入口、出口)。底の y が B♭ 第 1 の頭管とそろう長さ(2026-12-26 ユーザー指示。前は 14.5)
K = (0.0304, 0.0189, 0.0453, -0.0624)  # 曲率の段: 手前の弧、左側、+Y 側の半周(R 22.1)、内側の U(R 16.0)
STEPS = (8.247, 25.6099, 33.931, 66.3951, 53.1479, 36.9653, 33.9656, 10.2663)  # 移り変わりの長さと段の長さを交互に(0 → K1、K1、→ K2、K2、→ K3、K3、→ K4、最後の → 0)
N = 2001


@memo("b3bow_slide_curve")
def curve():
    """dict: s・k・xy(曲線部の弧長・曲率・点)。K・STEPS の丸めの分は、値を最小の量だけ動かして両端の位置と向きに合わせる。"""
    import numpy as np

    a, b = LEGS
    s = np.linspace(0.0, LENGTH - a - b, N)
    scale = np.r_[np.full(4, 0.005), np.full(8, 5.0)]

    def cum(f):
        return np.r_[0.0, np.cumsum((f[1:] + f[:-1]) / 2 * s[1])]

    def step(s0, w):
        return 0.5 - 0.5 * np.cos(math.pi * np.clip((s - s0) / w, 0, 1))

    def kappa(v):
        k = np.r_[0.0, v[:4]]
        w, ln, last = v[4:11:2], np.r_[v[5:11:2], 0.0], v[11]
        s0 = np.r_[0.0, np.cumsum(w + ln)[:-1]]
        return sum((k[i + 1] - k[i]) * step(s0[i], w[i]) for i in range(4)) - k[4] * step(s[-1] - last, last)

    def shape(v):
        th = -math.pi / 2 + cum(kappa(v))
        return th, np.column_stack([cum(np.cos(th)), -a + cum(np.sin(th))])

    def miss(v):
        th, p = shape(v)
        return np.r_[(th[-1] - math.pi / 2) * 100, p[-1] - [PITCH, -b]]

    v = np.r_[K, STEPS]
    for _ in range(8):
        jac = np.column_stack([(miss(v + 1e-4 * e) - miss(v - 1e-4 * e)) / 2e-4 for e in np.diag(scale)])
        v = v - scale * np.linalg.lstsq(jac, miss(v), rcond=None)[0]
    return {"s": s, "k": kappa(v), "xy": shape(v)[1], "miss": miss(v)}


@part("b3bow_slide")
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
