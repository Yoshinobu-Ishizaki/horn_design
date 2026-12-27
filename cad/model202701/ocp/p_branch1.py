"""Pine の 1番管と 2番管: ベルの細い端 → 下を回る円弧 → 左の大きな C → 直線(+X へ)→ L 字 → 第 4 の 2 階右下の枝管。

取り回しは Dahlia と同じ型。ベルの Y が +10 動いたので描き直した:
- 左の C までは、model_milano と同じ解き方(m_branch1.solve。曲率を 1 本の 3 次 B スプラインにして、どこでも曲率を連続にする。Dahlia は渦巻き + 円弧)。
  ベルの配置は model_milano と同じで、違うのは直線の y(約 13 低い)。
  そのぶん C が早く始まるので、ベルに沿う範囲を短くし、曲げ半径の下限を少し緩めた(同じ条件では間隔が 1.07〜2.27 にばらついた)。
- 直線は、第 4 の枝管の出口の軸とベルの平面の交点 Q を通る。Q で L 字に曲げて枝管へ入る(Dahlia の branch1_l と同じ)。
- 解いた結果は solved/branch1.json。ベルや第 4 を動かしたら `uv run python cad/model202701/ocp/p_branch1.py` で解き直す(古いままだとエラーで止まる)。
内径は bell03 の分布の続き(φ12 から先は φ12)、板厚はベルと同じ。直線の上の x = JOINT_X で 1番管と 2番管に分ける。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.append(str(HERE))

import model202701  # noqa: E402  (import のパスを足す)
from shape_cache import memo, part  # noqa: E402

sys.path.append(str(model202701.ROOT / "cad/model202611/body_assy/branch2/ocp"))
sys.path.append(str(model202701.ROOT / "cad/model202611/valve_assy/bb34/ocp"))

SOLVED = HERE / "solved/branch1.json"
ALONG = (216.0, 210.0)  # ベルに沿う範囲(度。ベルの内円の中心から見た角度、組立の +X から)。model_milano は (214, 204)
RMIN = 36.0  # 曲げ半径の下限。model_milano は 38
JOINT_X = 25.0  # 1番管と 2番管の継ぎ目(Dahlia と同じ)
CORNER_LEG = 28.0  # Q から曲がりの始まり・終わりまで(Dahlia と同じ。Dahlia では主管補助管を避けるためにこの値にした)
ST = 2.0  # 曲がりの手前の、L 字の側に含める直線(g2_l.wire が長さ 0 を受けないため)


@memo("pine_v4_corner")
def corner():
    """dict: 枝管の出口 P と外向きの軸 a、角 Q(出口の軸とベルの平面の交点)、P から Q までの長さ。"""
    import branch1_l as BL
    import numpy as np

    p, a = BL.knuckle_exit()
    q, leg = BL.corner(np.array(model202701.bell_matrix()))
    return {"P": p.tolist(), "a": a.tolist(), "Q": q.tolist(), "leg": float(leg)}


def inputs():
    return {"bell": [round(v, 6) for r in model202701.bell_matrix() for v in r], "line_y": round(corner()["Q"][1], 6), "along": list(ALONG), "rmin": RMIN}


def solve():
    import m_branch1 as MB

    MB.LINE_Y, MB.ALONG, MB.RMIN = corner()["Q"][1], ALONG, RMIN
    return MB.solve()


def centerline():
    d = json.loads(SOLVED.read_text(encoding="utf-8"))
    if d["inputs"] != json.loads(json.dumps(inputs())):
        raise ValueError("1番管: 解いたときから、ベルか第 4 の位置が変わっている。uv run python cad/model202701/ocp/p_branch1.py で解き直す")
    return d["value"]


def wire():
    """芯線(ワールド)。ベルの細い端 → 第 4 の枝管の出口。"""
    import branch1_l as BL
    import g2_l as GL
    import numpy as np
    from build123d import Edge, Line, Vector, Wire

    c, k = centerline(), corner()
    q, a, p = (np.array(k[n]) for n in ("Q", "a", "P"))
    pts = [Vector(*v) for v in c["points"]]
    e, ex = q - [CORNER_LEG + ST, 0, 0], np.array([1.0, 0.0, 0.0])
    en = k["leg"] - CORNER_LEG
    bend, _, _, _ = GL.wire(e, ex, p, -a, (ST, en, *BL.solve_shape(e, ex, p, -a, ST, en)))
    return Wire([Edge.make_spline(pts, tangents=[Vector(*c["t0"]), Vector(1, 0, 0)], scale=False), Line(pts[-1], Vector(*e)), *bend.edges()])


@part("pine_branch12_wall")
def branches():
    """{名前: 形}: 1番管・2番管の壁。"""
    import bell_place as BP
    import numpy as np
    from build123d import Keep, Plane, split
    from claude_cad.vss import variable_pipe_wall
    from make_centerline import TOTAL
    from make_mensur import X_END, diameter

    path = wire()
    s = np.linspace(0, path.length, 401)
    wall = variable_pipe_wall(path, s, diameter(np.minimum(TOTAL + s, X_END)), BP.WALL, method="sweep", binormal="discrete")[0]
    ps = split(wall, bisect_by=Plane(origin=(JOINT_X, 0, 0), z_dir=(1, 0, 0)), keep=Keep.TOP).solids()  # 下の円弧も平面を横切る
    b2 = max(ps, key=lambda v: v.bounding_box().max.Y)
    return {"branch1_wall": (wall - b2).solids()[0], "branch2_wall": b2}


if __name__ == "__main__":
    import p_branch1 as B

    SOLVED.parent.mkdir(exist_ok=True)
    SOLVED.write_text(json.dumps({"inputs": B.inputs(), "value": B.solve()}, ensure_ascii=False) + "\n", encoding="utf-8")
    print(B.corner())
    for key, v in B.centerline()["info"].items():
        print(key, v)
    print("ベルの細い端から第 4 まで", B.wire().length)
