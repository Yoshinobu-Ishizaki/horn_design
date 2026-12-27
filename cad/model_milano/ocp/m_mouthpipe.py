"""model_milano の吹込管(入口の側の作図は model_k の k_mouthpipe の写し)。

- 細い端(入口)は、ベルに対して model202611(Dahlia)と同じ位置(2026-12-26 ユーザー指示)。ベルが +Y へ 10 動いているので、その分ずらす。
- 芯線は 1 つの平面の中。平面は、主管抜差の中管 2 の軸(+X)と入口の点を含む面。
- 形(入口から逆向きに): 直線 → ベルの内円を平面へ投影して外側へ OFFSET ずらした曲線に接し、それに沿って +Y 側を回る(ここまで Dahlia と同じ作図)
  → x = FOLLOW_X で沿うのをやめ、主管の側の直線をなるべく残さず大きな半径で回って中管 2 の軸へ → 直線。−X 側でベルに沿わせない(F 管のループを置く場所を空ける。
  2026-12-26 ユーザー指示)。全長が合う道のりで、逆向きに曲げず、曲げ半径を RMIN 以上にして、曲がりの変化をいちばん少なくする(m_route.loop)。
- 長さは、B♭ 管の全長が 2754.041 になるように、1番管の LENGTH と合わせて決める(tools/bb_length.py)。
- 管の内径は model202611 の mouthpipe_try.bore(シャンク + log 型)。
解いた結果は solved/mouthpipe.json。主管・ベル・定数を変えたら `uv run python cad/model_milano/ocp/m_mouthpipe.py` で解き直す(古いままだとエラーで止まる)。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
if str(ROOT / "cad/model202611") not in sys.path:
    sys.path.append(str(ROOT / "cad/model202611"))
import model_paths  # noqa: E402

for _p in (*model_paths.dirs(), HERE):
    if str(_p) not in sys.path:
        sys.path.append(str(_p))

import m_slides as MS  # noqa: E402
from shape_cache import part  # noqa: E402

SOLVED = HERE / "solved/mouthpipe.json"
ENTRY = (211.51767083058004, 26.307147240479907 + 10.0 - 0.0065, 71.96452607738142 - 0.0794)  # model_k の値(Dahlia の入口 + ベルの移動。−0.08 はベルとの最小の隙間を 1.4 にする分)
OFFSET = 6.0  # Dahlia の OFFSET_OUT
LENGTH = 544.0  # 芯線の長さ。1番管・主管補助管・主管抜差を変えたら tools/bb_length.py の「吹込管の目標」に合わせ直す
FOLLOW_X = 7.5  # オフセット曲線に沿う区間の終わりの x(Dahlia は 17.5)。ベルとの一番狭い所を、標準の座 0.7 が 2 枚の背合わせに合う 1.4 にする(2026-12-27)
THICK_STRAIGHT = 5.0  # 中管 2 の側の直線
LEFT_X = -90.0  # 芯線の左端の x の限度(いまの長さでは効かない)。左端を押さえると、主管の側に直線が残って左下の角がきつくなり、水抜きのまわりで外へ張り出す。押さえずに、主管からすぐ緩く曲げて内側を通す(2026-12-27 ユーザー指示。前は −84)
RMIN = 60.0
GAP = 1.4  # つなぎの部分の、ベルとの外面どうしの距離の下限(Dahlia の作図と同じ条件)


def frame():
    """平面: (原点 = 太い端, e1 = +X, e2 = 平面の中で +Y の側, 法線)。"""
    import numpy as np

    t0, ax = (np.array(v) for v in MS.tube_end("main_slide", 2))
    m = np.array(ENTRY) - t0
    e2 = m - (m @ ax) * ax
    e2 /= np.linalg.norm(e2)
    return t0, ax, e2, np.cross(ax, e2)


def bell_points():
    """ベルの芯線の点(ワールド)と外半径。"""
    import bell03_surface as BS
    import bell_place as BP
    import model_milano as M
    import numpy as np

    t = np.array(M.bell_matrix())
    cl = BS.centerline()
    ld, dd = BS.read_ld(BS.LD_CSV)
    u = np.linspace(0, 1, 900)
    return np.array([list(cl.position_at(v)) for v in u]) @ t[:3, :3].T + t[:3, 3], np.interp(u * cl.length, ld, dd) / 2 + BP.WALL


def solve(follow_x=None, straight=None, total=None):
    """平面の 2 次元で解く。dict: M(入口)・follow(接点 → 沿う区間の終わり)・join(→ 直線の始まり)、長さなど。"""
    import m_route
    import model_milano as M
    import mouthpipe_try as MT
    import numpy as np

    follow_x, straight, total = (d if v is None else v for v, d in ((follow_x, FOLLOW_X), (straight, THICK_STRAIGHT), (total, LENGTH)))
    t0, _, _, nrm = frame()
    c = MT.construct(np.array(M.bell_matrix()), t0, np.array(ENTRY), nrm, follow_x, 0.0, OFFSET)
    oe, ft, sgn, fe = c["oe"], c["ft"], c["sgn"], c["fe"]
    fol = oe.pos(np.linspace(ft, fe, 401))
    kap = abs(float(oe.kappa(fe)[0]))
    ln = [float(np.linalg.norm(c["M2"] - fol[0])), float(np.linalg.norm(np.diff(fol, axis=0), axis=1).sum())]
    bp, br = bell_points()

    def keep(q, along):
        """0 以上に保つ量: 左端の x、ベルとの距離。"""
        p = to3(q[::8])
        g = (np.linalg.norm(p[:, None] - bp[None], axis=2) - br).min(1) - MT.bore(sum(ln) + along[::8]) / 2 - MT.WALL_MP
        return np.r_[(p[:, 0] - LEFT_X) / 10, (g - GAP - 0.005) / 5]

    s, join, kj = m_route.loop(fol[-1], sgn * oe.tan(fe)[0], kap, np.array([-straight, 0.0]), (1.0, 0.0), total - sum(ln) - straight, RMIN, keep)
    ln += [float(s[-1]), float(straight)]
    xy = to3(join)
    info = {"lengths": ln, "length": sum(ln), "r_follow": 1 / kap, "rmin": float(1 / np.abs(kj).max()), "rmin_at": xy[int(np.abs(kj).argmax())].round(1).tolist(),
            "xmin": xy[int(xy[:, 0].argmin())].round(1).tolist(), "ymin": xy[int(xy[:, 1].argmin())].round(1).tolist()}
    return {"M": c["M2"].tolist(), "follow": fol[::4].round(6).tolist(), "join": join[::5].round(6).tolist(), "info": info}


def inputs():
    import model_milano as M

    return {"bell": [round(v, 6) for r in M.bell_matrix() for v in r], "main2": [round(v, 6) for p in MS.tube_end("main_slide", 2) for v in p],
            "const": [*ENTRY, OFFSET, LENGTH, FOLLOW_X, THICK_STRAIGHT, LEFT_X, RMIN, GAP]}


def route():
    d = json.loads(SOLVED.read_text(encoding="utf-8"))
    if d["inputs"] != json.loads(json.dumps(inputs())):
        raise ValueError("吹込管: 解いたときから、ベル・主管・定数のどれかが変わっている。uv run python cad/model_milano/ocp/m_mouthpipe.py で解き直す")
    return d["value"]


def to3(q):
    """平面の 2 次元の点 → ワールド。"""
    import numpy as np

    t0, e1, e2, _ = frame()
    q = np.asarray(q)
    return t0 + q[..., 0, None] * e1 + q[..., 1, None] * e2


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


@part("milano_mouthpipe")
def mouthpipe():
    """吹込管(板厚 0.4、シャンクを含む)。"""
    import mouthpipe_try as MT

    return MT.mouthpipe_tube(wire())


if __name__ == "__main__":
    import m_mouthpipe as P

    value = P.solve()
    SOLVED.parent.mkdir(exist_ok=True)
    SOLVED.write_text(json.dumps({"inputs": P.inputs(), "value": value}, ensure_ascii=False) + "\n", encoding="utf-8")
    for key, v in value["info"].items():
        print(key, v)
