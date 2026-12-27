"""Pine の F 管のループの、第 4 から第 1 まで(2026-12-27 ユーザー指示)。

第 4 の 2 階右下の枝管から +X に出る → L 字で −Y へ → U 字の抜差(頭は −Y)→ 右の脚を +Y へ戻る → 左へ 135° 回りながら Z を 34 から 17 へ下げる
→ 第 1 の 1 階右上の、斜め 45° を向く枝管へ入る。
- 左の脚の x は L 字の曲げ半径 R_L で決まり、右の脚の x は、ベルの内円の内側に入る値(仮)。
- 135° の曲線は、平面図で曲率の変化がいちばん少ない形を m_route.loop で解く。ベルの内円の内側(LIMIT)に収める。解いた結果は solved/f_loop_v1.json。
  条件を変えたら `uv run python cad/model202701/ocp/p_f_loop.py` で解き直す(古いままだとエラーで止まる)。
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import model202701  # noqa: F401  (import のパスを足す)
from shape_cache import part

SOLVED = Path(__file__).resolve().parent / "solved/f_loop_v1.json"
BORE, WALL = 12.0, 0.4
Z_V4, Z_V1 = 34.0, 17.0
START = (87.5, -10.0)  # 第 4 の 2 階右下の枝管の端面(+X 向き)
R_L, ST_L = 17.0, 3.0  # L 字の曲げ半径、枝管の側の直線
X_A, X_B = START[0] + ST_L + R_L, 132.0  # 抜差の左右の脚の x
Y_A, Y_B = START[1] - R_L - 5.0, -45.0  # 左右の脚の、つながる管の端の y(そこから −Y が抜差)
Y_HEAD = -88.0  # 中管と頭の継ぎ目の y(奥まで差し込んだ位置)
GAP, OUTER_INSERT, FERRULE_L, FERRULE_ON_BOW = 1.0, 4.0, 10, 4.0  # 抜差の組み方は m_slides と同じ
ST_B, ST_V1 = 5.0, 5.0  # 135° の曲線の前後の直線
D45 = math.sqrt(0.5)
V1_PORT = (35.0 + 17.5 * D45, 17.5 * D45)  # 第 1 の 1 階右上の枝管の端面(外向きは (1, 1))
LIMIT = 137.5 - 1.4 - 6.4  # ベルの内円の中心から管の芯までの上限
LENGTH, RMIN = 134.0, 26.0  # 135° の曲線の長さ(平面図)と曲げ半径の下限


def inputs():
    return {"const": [X_B, Y_B, ST_B, ST_V1, *V1_PORT, LIMIT, LENGTH, RMIN], "bell": list(model202701.BELL_CENTER)}


def solve(length=LENGTH, rmin=RMIN):
    import m_route
    import numpy as np

    c = np.array(model202701.BELL_CENTER[:2])
    end = np.array(V1_PORT) + ST_V1 * D45
    s, xy, k = m_route.loop((X_B, Y_B + ST_B), (0.0, 1.0), 0.0, end, (-D45, -D45), length, rmin, lambda p, _: (LIMIT - np.linalg.norm(p - c, axis=1)) / 10)
    u = s / s[-1]
    z = Z_V4 + (Z_V1 - Z_V4) * (10 * u**3 - 15 * u**4 + 6 * u**5)
    return {"points": np.c_[xy, z][::8].round(6).tolist(), "info": {"rmin": float(1 / k.max()), "top_y": float(xy[:, 1].max()), "change": float(np.abs(np.diff(k)).sum())}}


def curve():
    d = json.loads(SOLVED.read_text(encoding="utf-8"))
    if d["inputs"] != json.loads(json.dumps(inputs())):
        raise ValueError("F 管のループ: 条件が変わっている。uv run python cad/model202701/ocp/p_f_loop.py で解き直す")
    return d["value"]


def wires():
    """芯線。{部品名: Wire}(管だけ。抜差は slide)"""
    from build123d import Edge, Line, RadiusArc, Vector, Wire

    x, y = START
    a, b = Vector(x + ST_L, y, Z_V4), Vector(X_A, y - R_L, Z_V4)
    pts = [Vector(*p) for p in curve()["points"]]
    t0, t1 = Vector(0, 1, 0), Vector(-D45, -D45, 0)
    return {"f_loop_tube_v4": Wire([Line((x, y, Z_V4), a), RadiusArc(a, b, R_L), Line(b, (X_A, Y_A, Z_V4))]),
            "f_loop_tube_v1": Wire([Line((X_B, Y_B, Z_V4), pts[0]), Edge.make_spline(pts, tangents=[t0, t1], scale=False), Line(pts[-1], (*V1_PORT, Z_V1))])}


def slide():
    """{名前: 形}: 抜差の中管・桂・外管・頭。"""
    import numpy as np
    from build123d import Location, Plane
    from ferrule import ferrule
    from inner_tube import inner_tube
    from outer_tube import outer_tube
    from ubows import u_bow

    out, on_inner = {}, FERRULE_L - FERRULE_ON_BOW
    for i, (x, y) in enumerate(((X_A, Y_A), (X_B, Y_B)), start=1):
        ln = y - GAP - Y_HEAD
        out[f"f_loop_inner_tube_{i}"] = Plane(origin=(x, Y_HEAD, Z_V4), z_dir=(0, 1, 0)) * inner_tube(ln)
        out[f"f_loop_ferrule_{i}"] = Plane(origin=(x, Y_HEAD - FERRULE_ON_BOW, Z_V4), z_dir=(0, 1, 0)) * ferrule(FERRULE_L)
        out[f"f_loop_outer_tube_{i}"] = Plane(origin=(x, Y_HEAD + on_inner, Z_V4), z_dir=(0, 1, 0)) * outer_tube(ln + GAP + OUTER_INSERT - on_inner)
    w, d = np.array([1.0, 0.0, 0.0]), np.array([0.0, -1.0, 0.0])
    out["f_loop_bow"] = Location(Plane(origin=((X_A + X_B) / 2, Y_HEAD, Z_V4), x_dir=tuple(w), z_dir=tuple(np.cross(w, d)))) * u_bow(X_B - X_A)[0]
    return out


@part("pine_f_loop")
def parts():
    import numpy as np
    from claude_cad.vss import variable_pipe_wall

    out = {}
    for n, w in wires().items():
        s = np.linspace(0, w.length, 101)
        out[n] = variable_pipe_wall(w, s, np.full(len(s), BORE), WALL, method="sweep", binormal="discrete")[0]
    return out | slide()


def length():
    """第 4 の枝管の端面から第 1 の枝管の端面までの芯線の長さ(抜差は奥まで差し込んだ姿)。"""
    from ubows import LEG, u_bow

    return sum(w.length for w in wires().values()) + (Y_A - Y_HEAD) + (Y_B - Y_HEAD) + u_bow(X_B - X_A, with_solid=False)[1]["curve_len"] + 2 * LEG


if __name__ == "__main__":
    import p_f_loop as F

    SOLVED.write_text(json.dumps({"inputs": F.inputs(), "value": F.solve()}, ensure_ascii=False) + "\n", encoding="utf-8")
    print(F.curve()["info"], "長さ", F.length())
