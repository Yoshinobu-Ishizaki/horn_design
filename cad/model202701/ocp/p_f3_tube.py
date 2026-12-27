"""Pine の F 管 3: 第 3 の 1 階左上の枝管から、F 管抜差の中管 1 まで。回し方は Dahlia の F 管 3(f_route)と同じ(2026-12-27 ユーザー指示)。

枝管の向き(斜め 45°)へ出て左へ回り、ベルの内側を −Y へ進みながら Z を上げ、+X を向いて中管 1 に入る。
平面図は、曲率の変化がいちばん少ない形を m_route.loop で解く(p_f_loop と同じ)。Z は、両端をなだらかにした一定の傾きで上げる。
まわりの部品との隙間は計算していない(平面図でベルの内円の内側 LIMIT に収めるだけ)。解いた結果は solved/f3_tube.json。
条件を変えたら `uv run python cad/model202701/ocp/p_f3_tube.py` で解き直す(古いままだとエラーで止まる)。
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import model202701
import p_slides
from shape_cache import part

SOLVED = Path(__file__).resolve().parent / "solved/f3_tube.json"
BORE, WALL = 12.0, 0.4
D45 = math.sqrt(0.5)
PORT, OUT = (-35.0 - 17.5 * D45, 17.5 * D45, 17.0), (-D45, D45, 0.0)  # 第 3 の 1 階左上の枝管の端面と外向き
LEGS = (6.0, 20.0)  # 両端の直線(第 3 の側は Dahlia と同じ)
LIMIT = 137.5 - 1.4 - 6.4  # ベルの内円の中心から管の芯までの上限
LENGTH, RMIN = 240.0, 30.0  # 曲線の平面図での長さ、曲げ半径の下限
EASE = 0.3  # Z の傾きをなだらかに変える部分の割合(両端)


def inputs():
    return {"bell": list(model202701.BELL_CENTER), "ends": [*PORT, *OUT, *p_slides.tube_end("f_slide", 1)[0]], "const": [*LEGS, LIMIT, LENGTH, RMIN, EASE]}


def solve(length=LENGTH, rmin=RMIN):
    import m_route
    import numpy as np

    c = np.array(model202701.BELL_CENTER[:2])
    a = np.array(PORT[:2]) + LEGS[0] * np.array(OUT[:2])
    x, y, z1 = p_slides.tube_end("f_slide", 1)[0]
    s, xy, k = m_route.loop(a, OUT[:2], 0.0, (x - LEGS[1], y), (1.0, 0.0), length, rmin, lambda p, _: (LIMIT - np.linalg.norm(p - c, axis=1)) / 10, n=18)
    u = s / s[-1]
    f = np.clip(np.minimum(u, 1 - u) / EASE, 0, 1)
    rate = f * f * (3 - 2 * f)
    h = np.r_[0, np.cumsum((rate[1:] + rate[:-1]) / 2)]
    z = PORT[2] + (z1 - PORT[2]) * h / h[-1]
    return {"points": np.c_[xy, z][::8].round(6).tolist(),
            "info": {"rmin": float(1 / k.max()), "xmin": float(xy[:, 0].min()), "top_y": float(xy[:, 1].max()), "steepest_deg": float(np.degrees(np.arctan(np.gradient(z, s).max())))}}


def wire():
    """芯線。第 3 の枝管 → F 管抜差。"""
    from build123d import Edge, Line, Vector, Wire

    d = json.loads(SOLVED.read_text(encoding="utf-8"))
    if d["inputs"] != json.loads(json.dumps(inputs())):
        raise ValueError("F 管 3: 条件が変わっている。uv run python cad/model202701/ocp/p_f3_tube.py で解き直す")
    pts = [Vector(*p) for p in d["value"]["points"]]
    return Wire([Line(PORT, pts[0]), Edge.make_spline(pts, tangents=[Vector(*OUT), Vector(1, 0, 0)], scale=False), Line(pts[-1], p_slides.tube_end("f_slide", 1)[0])])


@part("pine_f3_tube")
def parts():
    import numpy as np
    from claude_cad.vss import variable_pipe_wall

    w = wire()
    s = np.linspace(0, w.length, 101)
    return {"f3_tube": variable_pipe_wall(w, s, np.full(len(s), BORE), WALL, method="sweep", binormal="discrete")[0]}


if __name__ == "__main__":
    import p_f3_tube as F

    SOLVED.write_text(json.dumps({"inputs": F.inputs(), "value": F.solve()}, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.loads(SOLVED.read_text(encoding="utf-8"))["value"]["info"], "長さ", F.wire().length)
