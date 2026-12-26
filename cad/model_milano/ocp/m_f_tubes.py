"""model_milano の F 管 2 本(2026-12-26 ユーザー指示)。

- f_tube_v5(外側): V5 の F の口(左上、−X 向き)から左へ出て、ベルに沿って −Y へ進み、1番管のすぐ上(ベルの平面に垂直に +Z 側)を通って、F 管抜差の中管 2 へ。
- f_tube_v3(内側): 第 3 の F の階の口(−X 向き)から左へ出て、吹込管の左側(f_tube_v5 との間)を Z を上げながら通り、中管 1(+Y 側)へ。
芯線はどちらも、両端の直線と 4 次の B スプライン 1 本(m_route.tube)。周りの部品との外面どうしの距離を GAP 以上にして解く。  # GAP_CHECK_REQUESTED
解いた結果は solved/f_tubes.json。周りの部品・つながりの位置・定数を変えたら `uv run python cad/model_milano/ocp/m_f_tubes.py` で解き直す
(つながりの位置・1番管・吹込管・定数が古いままだとエラーで止まる)。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (ROOT / "src", ROOT / "cad/valves/ocp", ROOT / "cad/bell03/tools", ROOT / "cad/bell03/ocp", HERE):
    if str(p) not in sys.path:
        sys.path.append(str(p))

from shape_cache import part  # noqa: E402

SOLVED = HERE / "solved/f_tubes.json"
BORE, WALL = 12.0, 0.4
GAP = 1.4  # 仮
LEGS = {"f_tube_v5": (5.0, 10.0), "f_tube_v3": (3.0, 10.0)}  # 両端のまっすぐな部分
RMIN = {"f_tube_v5": 25.0, "f_tube_v3": 25.0}
BELL_Y = (10.0, -20.0)  # f_tube_v5: この y の間はベルに GAP で沿わせる(両側 15 で弱める)
OVER_Y, OVER_X = -90.0, -100.0  # f_tube_v5: y がこれより −Y で、x がこれより −X の間は、1番管の真上に置く(両側 15 で弱める)
W_ALONG = 0.1
W_TURN = 100.0  # 逆向きに曲がらない条件の重み
VIA = {"f_tube_v5": [(-105, 35, 42), (-117, 5, 58), (-118, -45, 72), (-112, -90, 80), (-85, -135, 84), (-50, -158, 86)],
       "f_tube_v3": [(-85, 8, 20), (-104, -5, 38), (-107, -30, 64), (-103, -60, 80), (-75, -98, 83), (-35, -110, 83)]}  # 解き始めの折れ線


def ends(name):
    """(始まり, 外向き, 抜差の管の端, 中管へ入る向き)。"""
    import m_slides
    import model_milano as M
    import wing_valve as W

    if name == "f_tube_v5":
        x, y = M.WING_XY["valve5"]
        return ((x - 17.5, y + 10.0, W.Z), (-1.0, 0.0, 0.0), *m_slides.tube_end("f_slide", 2))
    return ((-35.0 - 17.5, 10.0, 17.0), (-1.0, 0.0, 0.0), *m_slides.tube_end("f_slide", 1))


def inputs():
    import m_branch1
    import m_mouthpipe

    return {"ends": [[round(float(v), 6) for p in ends(n) for v in p] for n in LEGS], "branch1": m_branch1.inputs(), "mouthpipe": m_mouthpipe.inputs(),
            "const": [GAP, *LEGS.values(), *RMIN.values(), BELL_Y, OVER_Y, OVER_X, W_ALONG, W_TURN, *VIA.values()]}


def solve():
    import m_branch1 as B
    import m_route
    import model_milano as M
    import numpy as np
    from make_centerline import TOTAL
    from make_mensur import X_END, diameter
    from scipy.interpolate import splev, splprep
    from scipy.spatial import cKDTree

    pts = {n: m_route.cloud(s) for n, s in M.base().items()}
    r = BORE / 2 + WALL

    def others(i):  # つながる抜差の外管・中管は除く
        return np.vstack([p for n, p in pts.items() if n not in (f"f_slide_outer_tube_{i}", f"f_slide_inner_tube_{i}")])

    # 1番管の真上の線
    w = B.wire()
    u = np.linspace(0, 1, 600)
    u = u[u * w.length < 440]
    m = np.array(M.bell_matrix())
    up = m[:3, 2] * np.sign(m[2, 2])
    q = np.array([list(w.position_at(v)) for v in u])
    over = q + up * (diameter(np.minimum(TOTAL + u * w.length, X_END)) / 2 + WALL + r + GAP + 0.05)[:, None]
    t_over, t_bell = cKDTree(over), cKDTree(pts["bell03_bell_wall"])

    def ramp(v):
        return np.clip(v / 15, 0, 1)

    def along(p, t):
        x, y = p[:, 0], p[:, 1]
        near_bell = ramp(BELL_Y[0] + 15 - y) * ramp(y - BELL_Y[1] + 15)
        near_b1 = ramp(OVER_Y + 15 - y) * ramp(OVER_X + 15 - x)
        return np.r_[((p - over[t_over.query(p)[1]]) * near_b1[:, None]).ravel() * W_ALONG, (t_bell.query(p)[0] - r - GAP - 0.05) * near_bell * W_ALONG, shape(p, t)]

    def shape(p, t):  # 下がらない。+Z から見て、逆向き(時計回り)に曲がらない
        turn = t[:-1, 0] * t[1:, 1] - t[:-1, 1] * t[1:, 0]
        return np.r_[np.maximum(-t[:, 2], 0) * 2, np.maximum(-turn, 0) * W_TURN]

    out = {}
    n = "f_tube_v5"
    out[n] = m_route.tube(*ends(n), LEGS[n], VIA[n], others(2), along, r=r, gap=GAP, rmin=RMIN[n])
    s, d, e, _ = (np.array(v) for v in ends(n))
    tck, _ = splprep(np.vstack([s, out[n]["points"], e]).T, s=0)
    pts[n] = m_route.ring(np.array(splev(np.linspace(0, 1, 400), tck)).T, r)
    n = "f_tube_v3"
    out[n] = m_route.tube(*ends(n), LEGS[n], VIA[n], others(1), shape, r=r, gap=GAP, rmin=RMIN[n])
    return out


def routes():
    d = json.loads(SOLVED.read_text(encoding="utf-8"))
    if d["inputs"] != json.loads(json.dumps(inputs())):
        raise ValueError("F 管: 解いたときから、つながりの位置・1番管・吹込管・定数のどれかが変わっている。uv run python cad/model_milano/ocp/m_f_tubes.py で解き直す")
    return d["value"]


def wire(name):
    """芯線(ワールド)。弁の口 → 抜差の管の端。"""
    from build123d import Edge, Line, Vector, Wire

    p0, d0, p1, d1 = (Vector(*v) for v in ends(name))
    pts = [Vector(*p) for p in routes()[name]["points"]]
    return Wire([Line(p0, pts[0]), Edge.make_spline(pts, tangents=[d0, d1], scale=False), Line(pts[-1], p1)])


@part("milano_f_tubes")
def f_tubes():
    """{名前: 形}: F 管 2 本(内径 12、板厚 0.4)。"""
    import numpy as np
    from claude_cad.vss import variable_pipe_wall

    out = {}
    for n in LEGS:
        w = wire(n)
        s = np.linspace(0, w.length, 101)
        out[n] = variable_pipe_wall(w, s, np.full(len(s), BORE), WALL, method="sweep", binormal="discrete")[0]
    return out


if __name__ == "__main__":
    import m_f_tubes as F

    value = F.solve()
    SOLVED.parent.mkdir(exist_ok=True)
    SOLVED.write_text(json.dumps({"inputs": F.inputs(), "value": value}, ensure_ascii=False) + "\n", encoding="utf-8")
    for name, v in value.items():
        print(name, *(f"\n  {k} {x}" for k, x in v["info"].items()))
