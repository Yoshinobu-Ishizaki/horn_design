"""Pine の吹込管。芯線は 1 つの平面の中(主管抜差の中管 2 の軸と入口の点を含む面)。

- 入口は、ベルに対して Dahlia と同じ位置(ベルと同じく +Y へ 10)。主管抜差も同じだけ動かしてあるので、平面とベルの位置関係も Dahlia と同じ。
- 入口からオフセット曲線に沿う所までは Dahlia と同じ作図(mouthpipe_try.construct)。その先は、半径が一定の 1 つの円弧で回り、中管 2 の軸の上の直線につながる
  (2026-12-29 ユーザー指示。前は m_route.loop で曲がりの変化を最少にしていて、直線の手前が R 180〜290 と緩く、間延びしていた)。円弧の半径・直線の長さ・沿う範囲は、全長と両端から決まる。
- 長さ LENGTH は、B♭ 管の全長が目標になる値(tools/bb_length.py の「吹込管の目標」)。まわりの部品・ベルとの隙間は計算しない。寸法は仮。
解いた結果は solved/mouthpipe.json。主管・ベル・定数を変えたら `uv run python cad/model202701/ocp/p_mouthpipe.py` で解き直す(古いままだとエラーで止まる)。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.append(str(HERE))

import model202701  # noqa: E402  (import のパスを足す)
from shape_cache import part  # noqa: E402

sys.path.append(str(model202701.ROOT / "cad/model202611"))
import model_paths  # noqa: E402

sys.path += [str(p) for p in model_paths.dirs() if str(p) not in sys.path]

SOLVED = HERE / "solved/mouthpipe.json"
ENTRY = (211.51767083058004, 26.307147240479907 + 10.0, 71.96452607738142 + 0.35)  # Dahlia の入口 + ベルの移動。Z は、沿う所を延ばしてもベルとの隙間を 1.4 ほどにするため 0.35 上げた
OFFSET = 6.0  # Dahlia の OFFSET_OUT
FOLLOW_MAX = -60.0  # 沿う所を作図しておく x の限度。実際に沿う所の終わりは解いて決まる(いまは −56.3。ユーザー指示「上はもっとベルに沿って」(2026-12-27)のときは −20)
LENGTH = 598.666  # B♭ 管の全長が 2754.041 になる長さ(tools/bb_length.py の「吹込管の目標」。2026-12-29 に第 4 の x と主管補助管への枝管を変えて 599.343 から)
EASE = (40.0, 5.0)  # 曲率が変わる長さ: 沿う所 → 円弧、円弧 → 直線(直線の際まで一定の曲率に。2026-12-29 ユーザー指示。前は 30)


def frame():
    """平面: (原点 = 太い端, e1 = +X, e2 = 平面の中で +Y の側, 法線)。"""
    import numpy as np
    import p_slides

    t0, ax = (np.array(v) for v in p_slides.tube_end("main_slide", 2))
    m = np.array(ENTRY) - t0
    e2 = m - (m @ ax) * ax
    e2 /= np.linalg.norm(e2)
    return t0, ax, e2, np.cross(ax, e2)


def to3(q):
    """平面の 2 次元の点 → ワールド。"""
    import numpy as np

    t0, e1, e2, _ = frame()
    q = np.asarray(q)
    return t0 + q[..., 0, None] * e1 + q[..., 1, None] * e2


def solve(total=LENGTH):
    """平面の 2 次元で解く。dict: follow(接点 → 沿う区間の終わり)・join(→ 直線の始まり)、info。未知数は、沿う所の終わりの x・円弧の半径・円弧の長さ。"""
    import math

    import mouthpipe_try as MT
    import numpy as np
    from scipy.optimize import least_squares

    t0, _, _, nrm = frame()
    c = MT.construct(np.array(model202701.bell_matrix()), t0, np.array(ENTRY), nrm, FOLLOW_MAX, 0.0, OFFSET)
    fol = np.array(c["oe"].pos(np.linspace(c["ft"], c["fe"], 1601)))  # 限度まで沿わせた点。途中で打ち切って使う
    fs = np.r_[0, np.cumsum(np.linalg.norm(np.diff(fol, axis=0), axis=1))]
    t = np.gradient(fol, fs, axis=0)
    fth = np.unwrap(np.arctan2(t[:, 1], t[:, 0]))
    fth += 2 * math.pi * round((math.pi - fth[-1]) / (2 * math.pi))
    fk = np.gradient(fth, fs)
    fk[:3], fk[-3:] = fk[3], fk[-4]
    first = float(np.linalg.norm(c["M2"] - fol[0]))
    at = lambda v, a: float(np.interp(v, fs, a))  # noqa: E731  沿う道のり v での値

    def curve(x):
        w = np.array([EASE[0], x[2], EASE[1]])
        k = np.array([at(x[0], fk), 1 / x[1], 1 / x[1], 0.0])
        ends = np.r_[0, np.cumsum(w)]
        s = np.linspace(0, ends[-1], 1201)
        i = np.clip(np.searchsorted(ends[1:], s), 0, 2)
        q = np.clip((s - ends[i]) / w[i], 0, 1)
        kap = k[i] + (k[i + 1] - k[i]) * q * q * (3 - 2 * q)
        th = at(x[0], fth) + np.r_[0, np.cumsum((kap[1:] + kap[:-1]) / 2)] * s[1]
        d = np.c_[np.cos(th), np.sin(th)]
        return s, np.array([at(x[0], fol[:, 0]), at(x[0], fol[:, 1])]) + np.r_[[[0, 0]], np.cumsum((d[1:] + d[:-1]) / 2, axis=0) * s[1]], th

    def miss(x):
        s, p, th = curve(x)
        return np.r_[p[-1, 1], (th[-1] - 2 * math.pi) * 100, first + x[0] + s[-1] - p[-1, 0] - total] / 10

    sol = least_squares(miss, [fs[-1] * 0.6, 83, 200], bounds=([5, 40, 50], [fs[-1], 150, 400]), x_scale=[10, 10, 30])
    if sol.cost > 1e-10:
        raise ValueError(f"吹込管: 条件を満たす形がない(残り {sol.cost:.2g})")
    s, join, _ = curve(sol.x)
    join[-1, 1] = 0.0
    v = np.linspace(0, sol.x[0], 101)
    follow = np.c_[np.interp(v, fs, fol[:, 0]), np.interp(v, fs, fol[:, 1])]
    ln = [first, float(sol.x[0]), float(s[-1]), float(-join[-1, 0])]
    xy = to3(join)
    info = {"lengths": ln, "length": sum(ln), "r": float(sol.x[1]), "arc": float(sol.x[2]), "follow_to": xy[0].round(1).tolist(), "straight_from": xy[-1].round(1).tolist(), "xmin": xy[int(xy[:, 0].argmin())].round(1).tolist()}
    return {"follow": follow.round(6).tolist(), "join": join[::5].round(6).tolist(), "info": info}


def inputs():
    import p_slides

    return {"bell": [round(v, 6) for r in model202701.bell_matrix() for v in r], "main2": [round(v, 6) for p in p_slides.tube_end("main_slide", 2) for v in p],
            "const": [*ENTRY, OFFSET, FOLLOW_MAX, LENGTH, *EASE]}


def route():
    d = json.loads(SOLVED.read_text(encoding="utf-8"))
    if d["inputs"] != json.loads(json.dumps(inputs())):
        raise ValueError("吹込管: 解いたときから、ベル・主管・定数のどれかが変わっている。uv run python cad/model202701/ocp/p_mouthpipe.py で解き直す")
    return d["value"]


def wire():
    """芯線(太い端 → 入口): 直線・スプライン 1 本・直線。"""
    import numpy as np
    from build123d import Edge, Line, Vector, Wire

    r = route()
    f, j = np.array(r["follow"]), np.array(r["join"])
    q = [Vector(*v) for v in to3(np.vstack([f[:-1:20], j[::4]])[::-1])]
    t0, e1, _, _ = frame()
    m = Vector(*ENTRY)
    e = Edge.make_spline(q, tangents=[Vector(*-e1), (m - q[-1]).normalized()], scale=False)
    return Wire([Line(Vector(*t0), q[0]), e, Line(q[-1], m)])


@part("pine_mouthpipe")
def parts():
    """吹込管(板厚 0.4、シャンクを含む。内径は Dahlia と同じ)。"""
    import mouthpipe_try as MT

    return {"mouthpipe_wall": MT.mouthpipe_tube(wire())}


if __name__ == "__main__":
    import p_mouthpipe as P

    value = P.solve()
    SOLVED.write_text(json.dumps({"inputs": P.inputs(), "value": value}, ensure_ascii=False) + "\n", encoding="utf-8")
    for key, v in value["info"].items():
        print(key, v)
