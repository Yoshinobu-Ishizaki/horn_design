"""Pine の吹込管。芯線は 1 つの平面の中(主管抜差の中管 2 の軸と入口の点を含む面)。

- 入口は、ベルに対して Dahlia と同じ位置(ベルと同じく +Y へ 10)。主管抜差も同じだけ動かしてあるので、平面とベルの位置関係も Dahlia と同じ。
- 入口からオフセット曲線に沿う所までは Dahlia と同じ作図(mouthpipe_try.construct)。その先は、中管 2 の軸の上の直線 THICK_STRAIGHT まで 1 方向に曲がる(m_route.loop)。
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
OFFSET, FOLLOW_X = 6.0, -20.0  # OFFSET は Dahlia の OFFSET_OUT。ベルの内円に沿うのは x = FOLLOW_X まで(2026-12-27 ユーザー指示「上はもっとベルに沿って」。前は Dahlia と同じ 17.5)
LENGTH = 575.966  # B♭ 管の戻りの U 字を詰めた分だけ長くした(2026-12-29 ユーザー指示。前は 564.944)
THICK_STRAIGHT = 44.3  # 中管 2 の側の直線。model_k と同じ x 22 から、大きな 1 つの曲げにする(2026-12-29 ユーザー指示。前は 90)
LEFT_X = -120.0  # 芯線の左端の x の限度
RMIN = 30.0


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
    """平面の 2 次元で解く。dict: follow(接点 → 沿う区間の終わり)・join(→ 直線の始まり)、info。"""
    import m_route
    import mouthpipe_try as MT
    import numpy as np

    t0, _, _, nrm = frame()
    c = MT.construct(np.array(model202701.bell_matrix()), t0, np.array(ENTRY), nrm, FOLLOW_X, 0.0, OFFSET)
    oe, ft, sgn, fe = c["oe"], c["ft"], c["sgn"], c["fe"]
    fol = oe.pos(np.linspace(ft, fe, 401))
    ln = [float(np.linalg.norm(c["M2"] - fol[0])), float(np.linalg.norm(np.diff(fol, axis=0), axis=1).sum())]
    s, join, k = m_route.loop(fol[-1], sgn * oe.tan(fe)[0], abs(float(oe.kappa(fe)[0])), np.array([-THICK_STRAIGHT, 0.0]), (1.0, 0.0),
                              total - sum(ln) - THICK_STRAIGHT, RMIN, lambda q, _: (q[::8, 0] + t0[0] - LEFT_X) / 10)
    ln += [float(s[-1]), THICK_STRAIGHT]
    xy = to3(join)
    info = {"lengths": ln, "length": sum(ln), "rmin": float(1 / k.max()), "rmin_at": xy[int(k.argmax())].round(1).tolist(), "xmin": xy[int(xy[:, 0].argmin())].round(1).tolist()}
    return {"follow": fol[::4].round(6).tolist(), "join": join[::5].round(6).tolist(), "info": info}


def inputs():
    import p_slides

    return {"bell": [round(v, 6) for r in model202701.bell_matrix() for v in r], "main2": [round(v, 6) for p in p_slides.tube_end("main_slide", 2) for v in p],
            "const": [*ENTRY, OFFSET, FOLLOW_X, LENGTH, THICK_STRAIGHT, LEFT_X, RMIN]}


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
