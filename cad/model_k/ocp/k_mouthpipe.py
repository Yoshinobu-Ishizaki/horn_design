"""model_k の吹込管(2026-12-24 ユーザー指示)。

- 細い端(入口)は、ベルに対して model202611(Dahlia)と同じ位置。model_k のベルは +Y へ 10 動いているので、その分ずらす。
- 芯線は 1 つの平面の中(強い制約)。平面は、主管抜差の中管 2 の軸(+X)と入口の点を含む面。
- 形(入口から逆向きに): 直線 → ベルの内円を平面へ投影して外側へ OFFSET ずらした曲線に接し、それに沿って +Y 側を回る(ここまで Dahlia と同じ作図)
  → x = follow_x から、全長が合う道のりで、曲がりの変化をいちばん少なく、逆向きに曲げずに中管 2 の軸へ(k_route.ease)→ 直線。
- 長さは、B♭ 管の全長を 2754.041 に合わせる値(tools/bb_length.py の mouthpipe_target)。
- 管の内径は model202611 の mouthpipe_try.bore(シャンク + log 型)。
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT / "cad/model202611") not in sys.path:
    sys.path.append(str(ROOT / "cad/model202611"))
import model_paths  # noqa: E402

for _p in model_paths.dirs():
    if str(_p) not in sys.path:
        sys.path.append(str(_p))

import k_route as R  # noqa: E402
import k_slides as KS  # noqa: E402
from k_solved import solved  # noqa: E402
from shape_cache import part  # noqa: E402

ENTRY = (211.51767083058004, 26.307147240479907 + 10.0 - 0.0065, 71.96452607738142 - 0.0794)  # −0.08 はベルとの最小の隙間を 1.4 にする分(k_fittings.mouthpipe_bell_brace、2026-12-26)。 Dahlia の入口(tools/export_mouthpipe202611.py の書き出し。芯線 508.029 の形)+ ベルの移動
OFFSET = 6.0  # Dahlia の OFFSET_OUT
LENGTH = 562.470  # 芯線の長さ。上流(主管補助管・主管抜差など)を変えたら tools/bb_length.py の「吹込管の目標」に合わせ直す
FOLLOW_X = 17.5  # オフセット曲線に沿う区間の終わりの x(Dahlia の FOLLOW_X_END と同じ)
THICK_STRAIGHT = 25.0  # 中管 2 の側の直線。曲がりの始まりは x = 22(形を決めたときは直線 40。そこから中管 2 を 15 伸ばした分だけ短くした、2026-12-24 ユーザー指示)


def frame():
    """平面: (原点 = 太い端, e1 = +X, e2 = 平面の中で +Y の側, 法線)。"""
    import numpy as np

    t0, ax = (np.array(v) for v in KS.tube_end("main_slide", 2))
    m = np.array(ENTRY) - t0
    e2 = m - (m @ ax) * ax
    e2 /= np.linalg.norm(e2)
    return t0, ax, e2, np.cross(ax, e2)


def solve(follow_x=FOLLOW_X, straight=THICK_STRAIGHT, total=LENGTH, offset=OFFSET):
    """平面の 2 次元で解く。dict: entry(入口・接点)・follow(接点 → 沿う区間の終わり)・join(→ 直線の始まり)・thick(直線の始まり・太い端)、長さなど。"""
    import model_k as K
    import mouthpipe_try as MT
    import numpy as np

    t0, e1, e2, nrm = frame()
    c = MT.construct(np.array(K.bell_matrix()), t0, np.array(ENTRY), nrm, follow_x, 0.0, offset)
    oe, ft, sgn, fe = c["oe"], c["ft"], c["sgn"], c["fe"]
    f = np.linspace(ft, fe, 401)
    fol = oe.pos(f)
    a, t, kap = fol[-1], sgn * oe.tan(fe)[0], abs(float(oe.kappa(fe)[0]))
    b = np.array([-straight, 0.0])
    ln = [float(np.linalg.norm(c["M2"] - fol[0])), float(np.linalg.norm(np.diff(fol, axis=0), axis=1).sum())]
    s, join, kj = R.ease(a, t, 1 / kap, b, (1.0, 0.0), length=total - sum(ln) - straight)
    ln += [float(s[-1]), float(straight)]
    return {"M": c["M2"].tolist(), "follow": fol.tolist(), "join": join[::5].tolist(), "k_join": kj[::5].tolist(), "k_follow": kap, "lengths": ln, "length": sum(ln)}


def inputs():
    import model_k as K

    return {"ベルの置き方": K.bell_matrix(), "主管抜差の中管 2": KS.tube_end("main_slide", 2), "ENTRY": ENTRY, "OFFSET": OFFSET, "LENGTH": LENGTH, "FOLLOW_X": FOLLOW_X,
            "THICK_STRAIGHT": THICK_STRAIGHT}


@solved("mouthpipe_route", inputs)
def route():
    return solve()


def wire():
    """芯線(太い端 → 入口): 直線・スプライン 1 本・直線。"""
    import numpy as np
    from build123d import Edge, Line, Vector, Wire

    r = route()
    f, j = np.array(r["follow"]), np.array(r["join"])
    q = [Vector(*v) for v in to3(np.vstack([f[:-1:80], j[::4]])[::-1])]
    t0, e1, _, _ = frame()
    m = Vector(*ENTRY)
    e = Edge.make_spline(q, tangents=[Vector(*-e1), (m - q[-1]).normalized()], scale=False)
    return Wire([Line(Vector(*t0), q[0]), e, Line(q[-1], m)])


@part("k_mouthpipe")
def mouthpipe():
    """吹込管(板厚 0.4、シャンクを含む)。"""
    import mouthpipe_try as MT

    return MT.mouthpipe_tube(wire())


def to3(q):
    """平面の 2 次元の点 → ワールド。"""
    import numpy as np

    t0, e1, e2, _ = frame()
    q = np.asarray(q)
    return t0 + q[..., 0, None] * e1 + q[..., 1, None] * e2


def points(r):
    """芯線の点(入口 → 太い端、約 2 mm おき)と、入口からの長さ。"""
    import numpy as np

    f, j = np.array(r["follow"]), np.array(r["join"])
    a = [np.linspace(r["M"], f[0], 80)[:-1], f[::3], j[1:], np.linspace(j[-1], [0.0, 0.0], 40)[1:]]
    p = to3(np.vstack(a))
    return p, np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]


def gaps(r):
    """周りの管との隙間(芯線の点での計算): {名前: (隙間, 場所)}。"""
    import k_body as KB
    import mouthpipe_try as MT
    import numpy as np

    p, s = points(r)
    rad = MT.bore(s) / 2 + MT.WALL_MP
    bp, br = KB.bell_points(2.0)
    f1 = np.array(KB.f1_head()["pts"] + KB.f1_guide() + KB.f1_tail()["pts"])
    f2 = np.array(KB.f2_route()["pts"] + KB.f2_tail()["pts"])
    v4, v13 = KB.valve_points([-70.0]), KB.valve_points([-35.0, 0.0, 35.0])
    fs = KS.axes("f_slide")
    ms = KS.axes("main_slide")
    ms = ms[ms[:, 1] > KS.legs("main_slide")[1] + 5]
    obs = {"bell": (bp, br), "f_tube_1": (f1, 6.4), "f_tube_2": (f2, 6.4), "main_aux": (R.points(KB.main_aux_route()), 6.4), "bb": (KB.bb_points(), 6.4),
           "v4_axis": (v4, 0.0), "v13_axis": (v13, 0.0), "f_slide": (fs, KB.R_OUT), "main_slide": (ms, KB.R_OUT)}
    out = {}
    for n, (q, rq) in obs.items():
        d = (np.linalg.norm(p[:, None] - q[None], axis=2) - np.broadcast_to(rq, len(q))).min(1) - rad
        out[n] = (float(d.min()), p[int(d.argmin())].round(1).tolist())
    return out
