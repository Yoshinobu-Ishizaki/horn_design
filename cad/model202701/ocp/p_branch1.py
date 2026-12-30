"""Pine の 1番管と 2番管: ベルの細い端 → 下を回る円弧 → 左の C → 直線(+X へ)→ L 字 → 第 4 の 1 階右下の枝管。

取り回しの型は Dahlia と同じで仮(S 字にするかは未定)。
- ベルの細い端から直線の終わりまで、すべてベルの平面の中(2026-12-29 ユーザー指示。前は、左の C の終わりから x 20 までに Z を 7.4 下げていて、うねって見えた)。
- 直線の y は LINE_Y。枝管の出口の軸とベルの平面の交点 Q で L 字に曲げて枝管へ入る(Dahlia の branch1_l と同じ)。
  Q の y が LINE_Y になるように、枝管の仰角を決めてある(p_valve4.out_knuckle)。
- ベルの細い端から ALONG までは Dahlia の 1番管と同じ曲線(make_centerline.ri_of: ベルの曲げの内側の円に沿って始まり、少しずつ円の内側へ離れる)。
  ベルとの支柱を Dahlia と同じ形にするため(2026-12-29 ユーザー指示)。その先は、半径が一定の円弧で左の C を回り、直線につながる。
  前は model_milano の解き方で、下で円から最大 4.3 外へ張り出し、支柱の芯の曲がりがきつかった。円にぴったり沿わせる形も試したが、支柱は Dahlia と同じにならなかった。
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
LINE_Y = -77.35  # 直線の y。B♭ 管の戻り(−56)と F 管抜差の中管 1(−98.7)の真ん中(2026-12-27 ユーザー指示)。前は −92.656、−71
ALONG = 240.0  # Dahlia と同じ曲線を使う長さ。支柱が付く所(215〜235)を過ぎてから離れる。長くすると左の C がきつくなる(250 で R 39.7)
EASE = (40.0, 30.0)  # 曲率が変わる長さ: Dahlia と同じ所 → 円弧、円弧 → 直線
JOINT_X = 25.0  # 1番管と 2番管の継ぎ目(Dahlia と同じ)
CORNER_LEG = 38.0  # Q から曲がりの始まり・終わりまで(仮。Dahlia は 28)
ST = 2.0  # 曲がりの手前の、L 字の側に含める直線(g2_l.wire が長さ 0 を受けないため)


def plane_z(y):
    """ベルの平面の、y での z(平面は X 軸に平行)。"""
    import numpy as np

    m = np.array(model202701.bell_matrix())
    assert abs(m[0, 2]) < 1e-12, "ベルの平面が X 軸に平行でない"
    return float(m[2, 3] - (y - m[1, 3]) * m[1, 2] / m[2, 2])


@memo("pine_v4_corner")
def corner():
    """dict: 枝管の出口 P と外向きの軸 a、角 Q(出口の軸の y = LINE_Y の点)、P から Q までの長さ。"""
    import p_valve4

    p, a = p_valve4.port("F1_315")
    leg = float((LINE_Y - p[1]) / a[1])
    return {"P": p.tolist(), "a": a.tolist(), "Q": (p + leg * a).tolist(), "leg": leg}


def inputs():
    import make_centerline as MC

    return {"bell": [round(v, 6) for r in model202701.bell_matrix() for v in r], "line_y": LINE_Y, "along": ALONG, "ri": [MC.RI, MC.BRANCH_DRI, MC.geometry()["l_branch_end"]], "ease": list(EASE)}


def solve():
    """ベルの細い端 → 直線の始まり(+X 向き)。dict: points(ワールド)、t0(始まりの向き)、info。未知数は、円弧の半径・円弧の長さ。"""
    import math

    import bell_place as BP
    import make_centerline as MC
    import numpy as np
    from make_mensur import X_END, diameter
    from scipy.integrate import cumulative_trapezoid
    from scipy.optimize import least_squares

    m = np.array(model202701.bell_matrix())
    g = MC.geometry()
    c = np.array(g["c"])[:2]  # 内円の中心
    i0 = int(np.searchsorted(g["L_fine"], MC.TOTAL))
    p0, t0 = np.array(g["fine"][i0])[:2], g["tan_fine"][i0]
    outer = lambda s: diameter(np.minimum(MC.TOTAL + s, X_END)) / 2 + BP.WALL  # noqa: E731  1番管の外半径
    integ = lambda y, x: cumulative_trapezoid(y, x, initial=0)  # noqa: E731
    unit = lambda a: np.c_[np.cos(a), np.sin(a)]  # noqa: E731

    # Dahlia と同じ曲線(芯は、内側の円の半径 + その場の外半径。円の半径は 1番管の中で少しずつ減る)
    sf = np.linspace(0, 360, 1801)
    rr, v = MC.ri_of(MC.TOTAL + sf, l_branch_end=g["l_branch_end"]) - BP.WALL + outer(sf), p0 - c
    side = float(np.sign(v[0] * t0[1] - v[1] * t0[0]))
    assert abs(np.hypot(*v) - rr[0]) < 1e-3, "ベルの細い端が内円に沿っていない"
    phi = math.atan2(v[1], v[0]) + side * integ(np.sqrt(1 - np.gradient(rr, sf) ** 2) / rr, sf)
    fol = c + rr[:, None] * unit(phi)
    d = np.gradient(fol, sf, axis=0)
    fth = np.unwrap(np.arctan2(d[:, 1], d[:, 0]))
    fk = np.gradient(fth, sf)
    fk[:3] = fk[3]
    at = lambda x, a: float(np.interp(x, sf, a))  # noqa: E731

    ex = m[:3, :3].T @ np.array([1.0, 0.0, 0.0])
    head = math.atan2(ex[1], ex[0])

    def curve(x):  # x: 円弧の半径、円弧の長さ
        w = np.array([EASE[0], x[1], EASE[1]])
        k = np.array([at(ALONG, fk), side / x[0], side / x[0], 0.0])
        ends = np.r_[0, np.cumsum(w)]
        s = np.linspace(0, ends[-1], 1201)
        i = np.clip(np.searchsorted(ends[1:], s), 0, 2)
        q = np.clip((s - ends[i]) / w[i], 0, 1)
        th = at(ALONG, fth) + integ(k[i] + (k[i + 1] - k[i]) * q * q * (3 - 2 * q), s)
        p = np.array([at(ALONG, fol[:, 0]), at(ALONG, fol[:, 1])]) + np.c_[integ(np.cos(th), s), integ(np.sin(th), s)]
        return s, p, th

    world = lambda q: np.c_[q, np.zeros(len(q))] @ m[:3, :3].T + m[:3, 3]  # noqa: E731

    def miss(x):
        _, p, th = curve(x)
        return [(world(p[-1:])[0, 1] - LINE_Y) / 10, math.remainder(th[-1] - head, 2 * math.pi) * 10]

    sol = least_squares(miss, [43, 65], bounds=([25, 5], [100, 250]), x_scale=[10, 30])
    if sol.cost > 1e-10:
        raise ValueError(f"1番管: 条件を満たす形がない(残り {sol.cost:.2g})")
    s, p, _ = curve(sol.x)
    sa = np.linspace(0, ALONG, 61)
    q = world(np.r_[np.c_[np.interp(sa, sf, fol[:, 0]), np.interp(sa, sf, fol[:, 1])], p[20::20]])
    q[-1, 1] = LINE_Y  # 解の残り
    info = {"length": float(ALONG + s[-1]), "along_to": world(p[:1])[0].round(1).tolist(), "r": float(sol.x[0]), "arc": float(sol.x[1]), "end": q[-1].round(3).tolist(), "xmin": float(q[:, 0].min())}
    return {"points": q.round(6).tolist(), "t0": (m[:3, :3] @ np.r_[t0[0], t0[1], 0.0]).tolist(), "info": info}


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
    xyz = np.array(c["points"])
    assert np.abs(xyz[-1, 1:] - q[1:]).max() < 1e-4, "枝管の軸とベルの平面の交点が、直線の上にない"
    pts = [Vector(*v) for v in xyz]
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
