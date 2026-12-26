"""model_milano の F 管の 2 つめの抜差(第 1 と V4 の間。−Y へ抜く U 字。2026-12-26 ユーザー指示)。

- 第 1 の F の階の口(+X 向き)→ f2_tube_v1: R_IN の 4 分の 1 円で −Y へ → 脚 1 → 頭(ピッチ 30 の U)→ 脚 2 → f2_tube_v4: 1番管の下をくぐって上がり、
  V4 の F の口(右上、+X 向き)へ。脚と頭は第 1 の F の階と同じ高さ(Z)の平面の中。
- 桂・外管は m_slides と同じ組み方: 桂 L10(頭側 4)、外管は管の端に 4 差し込み、中管の開いた端と管の端の隙間 1。
- f2_tube_v4 は、周りの部品との外面どうしの距離を GAP 以上にして解く(m_route.tube)。  # GAP_CHECK_REQUESTED
  結果は solved/f_slide2.json。つながりの位置・1番管・定数を変えたら `uv run python cad/model_milano/ocp/m_f_slide2.py` で解き直す。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (ROOT / "src", ROOT / "cad/valves/ocp", ROOT / "cad/tubes/ocp", ROOT / "cad/bows/ocp", ROOT / "cad/bell03/tools", ROOT / "cad/bell03/ocp", HERE):
    if str(p) not in sys.path:
        sys.path.append(str(p))

from shape_cache import part  # noqa: E402

SOLVED = HERE / "solved/f_slide2.json"
BORE, WALL, GAP = 12.0, 0.4, 1.4
Z = 17.0  # 第 1 の F の階
START = (52.5, 10.0, Z)  # 第 1 の F の階の、右の枝管の端面
LEG_X = (72.0, 102.0)  # 脚 1・2 の芯の x
R_IN = 16.0
END_Y = -10.0  # 脚につながる管の端の y(両方)
INNER = 22.0  # 中管の長さ
SLIDE_GAP, OUTER_INSERT, FERRULE_L, FERRULE_ON_BOW = 1.0, 4.0, 10, 4.0
LEGS, RMIN = (3.0, 4.0), 17.0  # f2_tube_v4 の両端のまっすぐな部分、曲げ半径の下限
VIA = [(88, 44, 31), (98, 33, 22), (102, 15, 18)]  # 解き始めの折れ線


def ends():
    """f2_tube_v4 の (V4 の口, 外向き, 脚 2 の管の端, 抜差へ入る向き)。"""
    import model_milano as M
    import wing_valve as W

    x, y = M.WING_XY["valve4"]
    return (x + 17.5, y + 10.0, W.Z), (1.0, 0.0, 0.0), (LEG_X[1], END_Y, Z), (0.0, -1.0, 0.0)


def head_y():
    """中管の頭側の端の y。"""
    return END_Y - SLIDE_GAP - INNER


def inputs():
    import m_branch1

    return {"ends": [list(p) for p in ends()], "branch1": m_branch1.inputs(), "leg1": m_branch1.LEG, "const": [GAP, *LEGS, RMIN, *VIA]}


def solve():
    import m_route
    import model_milano as M
    import numpy as np

    pts = np.vstack([m_route.cloud(s) for n, s in M.base().items() if n != "valve4_knuckle_f" and s.bounding_box().max.X > 45])
    return m_route.tube(*ends(), LEGS, VIA, pts, lambda p, t: np.zeros(1), r=BORE / 2 + WALL, gap=GAP, rmin=RMIN, n=14)


def route():
    d = json.loads(SOLVED.read_text(encoding="utf-8"))
    if d["inputs"] != json.loads(json.dumps(inputs())):
        raise ValueError("F 管の 2 つめの抜差: 解いたときから、つながりの位置・1番管・定数のどれかが変わっている。uv run python cad/model_milano/ocp/m_f_slide2.py で解き直す")
    return d["value"]


def wires():
    """{名前: 芯線}。弁の口 → 抜差の管の端。"""
    from build123d import Edge, Line, RadiusArc, Vector, Wire

    x, y, z = START
    a, b = Vector(LEG_X[0] - R_IN, y, z), Vector(LEG_X[0], y - R_IN, z)
    p0, d0, p1, d1 = (Vector(*v) for v in ends())
    pts = [Vector(*p) for p in route()["points"]]
    return {"f2_tube_v1": Wire([Line(Vector(x, y, z), a), RadiusArc(a, b, R_IN), Line(b, Vector(LEG_X[0], END_Y, z))]),
            "f2_tube_v4": Wire([Line(p0, pts[0]), Edge.make_spline(pts, tangents=[d0, d1], scale=False), Line(pts[-1], p1)])}


@part("milano_f_slide2")
def parts():
    """{名前: 形}: 管 2 本と、抜差の中管・桂・外管・頭。"""
    import numpy as np
    from build123d import Location, Plane
    from claude_cad.vss import variable_pipe_wall
    from ferrule import ferrule
    from inner_tube import inner_tube
    from outer_tube import outer_tube
    from ubows import u_bow

    out = {}
    for n, w in wires().items():
        s = np.linspace(0, w.length, 81)
        out[n] = variable_pipe_wall(w, s, np.full(len(s), BORE), WALL, method="sweep", binormal="discrete")[0]
    h, on = head_y(), FERRULE_L - FERRULE_ON_BOW
    for i, x in enumerate(LEG_X, start=1):
        out[f"f2_slide_inner_tube_{i}"] = Plane(origin=(x, h + INNER, Z), z_dir=(0, -1, 0)) * inner_tube(INNER)
        out[f"f2_slide_ferrule_{i}"] = Plane(origin=(x, h - FERRULE_ON_BOW, Z), z_dir=(0, 1, 0)) * ferrule(FERRULE_L)
        out[f"f2_slide_outer_tube_{i}"] = Plane(origin=(x, h + on, Z), z_dir=(0, 1, 0)) * outer_tube(INNER + SLIDE_GAP + OUTER_INSERT - on)
    w = np.array([-1.0, 0.0, 0.0])
    bow, _ = u_bow(LEG_X[1] - LEG_X[0])
    out["f2_slide_bow"] = Location(Plane(origin=(sum(LEG_X) / 2, h, Z), x_dir=tuple(w), z_dir=tuple(np.cross(w, [0.0, -1.0, 0.0])))) * bow
    return out


if __name__ == "__main__":
    import m_f_slide2 as F

    value = F.solve()
    SOLVED.parent.mkdir(exist_ok=True)
    SOLVED.write_text(json.dumps({"inputs": F.inputs(), "value": value}, ensure_ascii=False) + "\n", encoding="utf-8")
    for key, v in value["info"].items():
        print(key, v)
