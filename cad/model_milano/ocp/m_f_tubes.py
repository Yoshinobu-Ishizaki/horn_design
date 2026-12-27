"""model_milano の F 管 2 本(2026-12-26 ユーザー指示)。

- f_tube_v5(外側): V5 の F の口(左上、−X 向き)から左へ出て、ベルに沿って −Y へ進み、1番管の上を越えて、F 管抜差の中管 2 へ。
  +Z から見た形を優先する: ベルの輪郭との隙間を SEEN にそろえ、曲がりの半径がなるべく変わらないようにする。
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
GAP = 1.45  # 仮(解くと 0.02〜0.03 小さめに落ち着くので、1.4 を切らない値)
LEGS = {"f_tube_v5": (5.0, 5.0), "f_tube_v3": (3.0, 5.0)}  # 両端のまっすぐな部分
RMIN = {"f_tube_v5": 28.0, "f_tube_v3": 25.0}
SEEN = 3.0  # f_tube_v5: +Z から見た、ベルの輪郭との隙間(ねらい)
SEEN_Y = (30.0, -80.0)  # f_tube_v5: SEEN にそろえる y の範囲(端は 15 かけて弱める)
ARC_X = -10.0  # f_tube_v5: 曲がりの変化を抑えるのは、SEEN_Y の始まりから、中管 2 の手前のこの x まで。直線へのつながりも含める(−50 では、つながる所の R が 56 に落ちて折れて見えた。2026-12-27 ユーザー指示)
W_SEEN, W_ARC = 0.05, 1500.0
SLOPE = 20.0  # f_tube_v5: +Z へ上がる傾きの上限(度)。V5 を出てすぐ上がり始め、途中だけ急になってうねって見えないようにする(2026-12-26 ユーザー指示)
W_SLOPE, W_DSLOPE = 30.0, 10.0  # 傾きの上限、傾きの変化の重み
EASE, EASE_R, W_EASE = 30.0, 85.0, 200.0  # f_tube_v5: 抜差の側の直線の手前 EASE の間で、曲率を 1/EASE_R から 0 へ少しずつ落とす(つながりが折れて見えないように。2026-12-27 ユーザー指示)
KEY_ROOM, KEY_Y, W_KEY = 36.0, (-100.0, -45.0), 0.02  # f_tube_v3: 吹込管の水抜きのまわり(y の範囲)で、吹込管と芯どうしをこれだけ離すねらいと、弱い重み。空きは主に吹込管を内側へ通して作り、この管の曲がりは崩さない(2026-12-27 ユーザー指示)
W_TURN = 100.0  # 逆向きに曲がらない条件の重み
SHIFT = {"f_tube_v5": 1.5, "f_tube_v3": 0.042}  # 解いた曲線を、形はそのままで −X へ動かす量。両端の直線がその分長くなる(V5 の側はベルとの隙間を詰める(2026-12-26 ユーザー指示)。第 3 の側は、V5 の側の管との最近接点を、標準の座 0.7 が 2 枚の背合わせに合う 1.40 にする)
SOLVE_X = {"f_tube_v5": -8.0, "f_tube_v3": -5.0}  # 解いたときの、抜差の側の端の x。実際の管の端の近くに置き、直線を短くして曲げを緩やかにする
VIA = {"f_tube_v5": [(-88, 43, 34), (-105, 25, 39), (-115, -1, 47), (-121, -34, 59), (-122, -61, 69), (-119, -84, 77), (-105, -117, 84), (-84, -141, 86), (-56, -156, 87), (-34, -161, 87)],
       "f_tube_v3": [(-85, 8, 20), (-104, -5, 38), (-107, -30, 64), (-103, -60, 80), (-80, -95, 83), (-50, -108, 83)]}  # 解き始めの折れ線


def ends(name):
    """解くときの (始まり, 外向き, 抜差の側の端, 中管へ入る向き)。抜差の側の x は SOLVE_X で、実際の管の端(m_slides.tube_end)とは直線の長さだけが違う。"""
    import m_slides
    import model_milano as M
    import wing_valve as W

    def far(i):
        (_, y, z), d = m_slides.tube_end("f_slide", i)
        return (SOLVE_X[name], y, z), d

    if name == "f_tube_v5":
        x, y = M.WING_XY["valve5"]
        return ((x - 17.5, y + 10.0, W.Z), (-1.0, 0.0, 0.0), *far(2))
    return ((-35.0 - 17.5, 10.0, 17.0), (-1.0, 0.0, 0.0), *far(1))


def inputs():
    import m_branch1
    import m_mouthpipe

    return {"ends": [[round(float(v), 6) for p in ends(n) for v in p] for n in LEGS], "branch1": m_branch1.inputs(), "mouthpipe": m_mouthpipe.inputs(),
            "const": [GAP, *SHIFT.values(), *LEGS.values(), *RMIN.values(), SEEN, SEEN_Y, ARC_X, W_SEEN, W_ARC, SLOPE, W_SLOPE, W_DSLOPE, W_TURN, EASE, EASE_R, W_EASE, KEY_ROOM, KEY_Y, W_KEY, *VIA.values()]}


def solve(names=tuple(LEGS), known=None):
    """names の管を解く。f_tube_v3 は f_tube_v5(known か、同時に解いた物)をよける。"""
    import bell03_surface as BS
    import bell_place as BP
    import m_mouthpipe
    import m_route
    import model_milano as M
    import numpy as np
    from scipy.interpolate import splev, splprep

    pts = {n: m_route.cloud(s) for n, s in M.base().items()}
    r = BORE / 2 + WALL

    def others(i):  # つながる抜差の外管・中管は除く
        return np.vstack([p for n, p in pts.items() if n not in (f"f_slide_outer_tube_{i}", f"f_slide_inner_tube_{i}")])

    # ベルの芯線と外半径(+Z から見た輪郭用)
    m = np.array(M.bell_matrix())
    cl = BS.centerline()
    ld, dd = BS.read_ld(BS.LD_CSV)
    u = np.linspace(0, 1, 750)
    bell_xy = (np.array([list(cl.position_at(v)) for v in u]) @ m[:3, :3].T + m[:3, 3])[:, :2]
    bell_r = np.interp(u * cl.length, ld, dd) / 2 + BP.WALL

    def ramp(v):
        return np.clip(v / 15, 0, 1)

    def bend(p):  # +Z から見た曲率
        d = np.diff(p[:, :2], axis=0)
        ln = np.linalg.norm(d, axis=1)
        return (d[:-1, 0] * d[1:, 1] - d[:-1, 1] * d[1:, 0]) / (ln[1:] * ln[:-1]) / ((ln[1:] + ln[:-1]) / 2)

    def along(p, t):
        y = p[:, 1]
        seen = (np.linalg.norm(p[:, None, :2] - bell_xy[None], axis=2) - bell_r).min(1) - r
        on = ramp(SEEN_Y[0] - y) * ramp(ARC_X - p[:, 0])
        ln = np.linalg.norm(np.diff(p, axis=0), axis=1)
        rest = np.cumsum(ln[::-1])[::-1][1:]  # 直線の始まりまでの道のり
        return np.r_[np.maximum(bend(p) - rest / (EASE * EASE_R), 0) * W_EASE, np.diff(bend(p)) * np.minimum(on[1:-2], on[2:-1]) * W_ARC, (seen - SEEN) * on * ramp(y - SEEN_Y[1] + 15) * W_SEEN,
                     np.maximum(SEEN - 0.5 - seen, 0) * on * 0.2,
                     np.maximum(t[:, 2] - np.sin(np.radians(SLOPE)), 0) * W_SLOPE, np.diff(t[:, 2]) * W_DSLOPE, shape(p, t)]

    def shape(p, t):  # 下がらない。+Z から見て、逆向き(時計回り)に曲がらない
        turn = t[:-1, 0] * t[1:, 1] - t[:-1, 1] * t[1:, 0]
        return np.r_[np.maximum(-t[:, 2], 0) * 2, np.maximum(-turn, 0) * W_TURN]

    w = m_mouthpipe.wire()
    mp = np.array([list(w.position_at(v)) for v in np.linspace(0, 0.6, 300)])  # 太い端の側

    def key_room(p, t):
        far = np.linalg.norm(p[:, None] - mp[None], axis=2).min(1)
        return np.r_[np.maximum(KEY_ROOM - far, 0) * ramp(p[:, 1] - KEY_Y[0]) * ramp(KEY_Y[1] - p[:, 1]) * W_KEY, shape(p, t)]

    out = dict(known or {})
    n = "f_tube_v5"
    shift = np.array([SHIFT[n], 0.0, 0.0])  # 解いた後で −X へ動かすので、まわりの部品を逆へずらして解く
    if n in names:
        out[n] = m_route.tube(*ends(n), LEGS[n], VIA[n], others(2) + shift, along, r=r, gap=GAP, rmin=RMIN[n])
    s, d, e, _ = (np.array(v) for v in ends(n))
    tck, _ = splprep(np.vstack([s, out[n]["points"], e]).T, s=0)
    pts[n] = m_route.ring(np.array(splev(np.linspace(0, 1, 400), tck)).T - shift, r)
    n = "f_tube_v3"
    if n in names:
        out[n] = m_route.tube(*ends(n), LEGS[n], VIA[n], others(1), key_room, r=r, gap=GAP, rmin=RMIN[n])
    return out


def routes():
    d = json.loads(SOLVED.read_text(encoding="utf-8"))
    if d["inputs"] != json.loads(json.dumps(inputs())):
        raise ValueError("F 管: 解いたときから、つながりの位置・1番管・吹込管・定数のどれかが変わっている。uv run python cad/model_milano/ocp/m_f_tubes.py で解き直す")
    return d["value"]


def wire(name):
    """芯線(ワールド)。弁の口 → 抜差の管の端。"""
    import m_slides
    from build123d import Edge, Line, Vector, Wire

    p0, d0, _, d1 = (Vector(*v) for v in ends(name))
    p1 = Vector(*m_slides.tube_end("f_slide", 2 if name == "f_tube_v5" else 1)[0])
    pts = [Vector(*p) - Vector(SHIFT[name], 0, 0) for p in routes()[name]["points"]]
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
