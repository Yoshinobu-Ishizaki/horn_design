"""F 第 3 抜差の頭管。平面 Z = 17、G2。

共通の部品。第 1〜3 抜差は、特殊な例を除いて全モデルで同じ物を使う(2026-12-27 ユーザー指示)。model_k で作り(2026-12-24 ユーザー指示)、
model_milano が使っていた形(コミット 812ed40。以下の経過は model_k のもの)。抜差の組み立ては cad/valves/ocp/bb_slide.bow_axis から使う。

1. 土台(BASE): bow_spline の f3bow(前の共通の形)と同じ作り(cad/bows の bow_spline。直線と弧の曲率の階段をなめらかにつなぐ)で、
   桂から桂までの芯線の長さを f3bow と同じ 540.587 に保ち、−X への張り出しと +Y への登りを抑えて 1番管の下を通る形に解いた値。
2. 微修正(fair): 外側のふくらみは、曲げ半径 45 → 74 → 32 の境目(弧長 85・234)で曲率が急に変わり、(−127, −57) の辺りで
   いったん緩んでまた締まって見えた。弧長 FAIR の区間だけ、曲率を 3 次 B スプラインで表し、制御点を動かしてなだらかにする。
   位置は土台からできるだけ離さず、曲率は土台の範囲(K_MIN〜K_MAX)に収める。区間の外の曲率と、管の長さ・両端は変えない。
   あわせて、外側の底(接線が X 方向)の X を内側の弧の底にそろえ、自分どうしが一番近い所をそこにする(支柱が Y 方向に立つ。
   2026-12-24 ユーザー指示。内側の弧は動かさない。そろえる前は支柱が Y から 5.1° 傾いた)。
   (谷がまったくない形も作ったが、円に近い別の形になり、不採用)
座標は f3bow と同じ局所(入口の脚 x = 0、出口の脚 x = 20、脚は −Y へ、継ぎ目 y = 0)。ワールドは x_w = −25 − x、y_w = Y_JOINT + y。
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for p in (ROOT / "src", ROOT / "cad/valves/ocp", ROOT / "cad/bows/ocp"):
    if str(p) not in sys.path:
        sys.path.append(str(p))

from shape_cache import memo, part  # noqa: E402

Y_JOINT = -86.5  # 奥まで差し込んだときの、中管と頭管の継ぎ目の y(桂 −92.5〜−80.5 の中央)
Z_BOW = 17.0
W = 6.0  # 土台の曲率の遷移の幅(bow_spline.W_DEFAULT)
LEGS = (34.40397527943785, 36.371331611788825)  # 継ぎ目から曲がり始めまでの直線(入口、出口)
BASE = [2.7469289724871975, 81.82029942504641, 149.44520662857914, 108.74275281936895, 16.530910491485404, 110.52605399292796, 0.02197238204562279, 0.013464402657078422, 0.030820525720941887, -0.03738520962696875]  # 直線・弧の長さ 6 つ、弧の曲率 4 つ
FAIR = (25.0, 338.0)  # 曲率をなだらかにする区間(曲がり始めからの弧長)
N_CTRL = 18  # 区間の制御点の数
K_MIN, K_MAX = 1 / 75.0, 1 / 32.0
W_POS, W_SMOOTH = 0.05, 300.0  # 土台からのずれ、曲率の変化の重み


def config():
    """f3bow の並び(先頭に直線の区間を足した物)で、脚の長さを LEGS にした Cfg。"""
    from dataclasses import replace

    import bow_spline as BS
    import numpy as np

    a, b = LEGS
    return replace(BS.config("f3bow"), start=np.array([0.0, 0.0]), p0=np.array([0.0, -a]), p1=np.array([20.0, -b]), end=np.array([20.0, 0.0]), l_in=a, l_out=b)


@memo("f3bow_slide_fair")
def curve():
    """dict: s・k・xy(曲線部の弧長・曲率・点)、base(土台の点)。"""
    import bow_spline as BS
    import numpy as np
    from scipy.interpolate import BSpline
    from scipy.optimize import least_squares

    cfg = config()
    s, k0, th0, p0 = BS.integrate(cfg, np.array(BASE), W)
    ds = s[1]

    def cum(f):
        return np.r_[0.0, np.cumsum((f[1:] + f[:-1]) / 2 * ds)]

    def shape(k):
        th = th0[0] + cum(k)
        return th, p0[0] + np.column_stack([cum(np.cos(th)), cum(np.sin(th))])

    s0, s1 = FAIR
    m = (s >= s0) & (s <= s1)
    knots = np.r_[[s0] * 3, np.linspace(s0, s1, N_CTRL - 2), [s1] * 3]
    basis = BSpline.design_matrix(np.clip(s[m], s0, s1 - 1e-9), knots, 3).toarray()
    ka, kb = np.interp(FAIR, s, k0)  # 両端は 2 点ずつ固定(曲率の値と傾きがつながる)

    def bottom(p, th, a, b):
        """点 a〜b の間で、接線が X 方向になる所の x(sin θ の符号が変わる所)。"""
        q = np.sin(th[a:b])
        i = a + int(np.flatnonzero(q[:-1] * q[1:] <= 0)[0])
        t = np.sin(th[i]) / (np.sin(th[i]) - np.sin(th[i + 1]))
        return p[i, 0] + t * (p[i + 1, 0] - p[i, 0])

    i_out, i_in = int(np.searchsorted(s, s1 / 2)), int(np.searchsorted(s, s1 + 30))
    x_in = bottom(p0, th0, i_in, len(s) - 5)  # 内側の弧は動かないので、土台の値

    def kappa(c):
        k = k0.copy()
        k[m] = basis @ np.r_[ka, ka, c, kb, kb]
        return k

    def resid(c):
        k = kappa(c)
        th, p = shape(k)
        km = k[m][::5]
        return np.r_[(th[-1] - cfg.th1) * 1e5, (p[-1] - cfg.p1) * 1e4, (bottom(p, th, 5, i_out) - x_in) * 1e3, (p[::10] - p0[::10]).ravel() * W_POS, np.diff(km) * W_SMOOTH,
                     np.maximum(K_MIN - km, 0) * 1e4, np.maximum(km - k_max, 0) * 1e4]

    k_max = np.where(s[m][::5] < s[-1] / 3, k0[m][0], K_MAX)  # 手前の弧の側では、元の弧(半径 45.5)より急にしない
    r = least_squares(resid, np.linalg.lstsq(basis, k0[m], rcond=None)[0][2:-2], x_scale=0.005, max_nfev=200)
    k = kappa(r.x)
    return {"s": s, "k": k, "xy": shape(k)[1], "base": p0, "k_base": k0}


def edge(xy):
    """曲線部の点列を通る B スプラインの辺(bow_spline.spline_edge と同じ作り)。"""
    import numpy as np
    from build123d import Edge
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge
    from OCP.collections import Array1_gp_Pnt
    from OCP.GeomAbs import GeomAbs_Shape
    from OCP.GeomAPI import GeomAPI_PointsToBSpline
    from OCP.gp import gp_Pnt

    pts = xy[np.linspace(0, len(xy) - 1, 1001).astype(int)]
    arr = Array1_gp_Pnt(1, len(pts))
    for i, (x, y) in enumerate(pts, start=1):
        arr.SetValue(i, gp_Pnt(float(x), float(y), 0.0))
    return Edge(BRepBuilderAPI_MakeEdge(GeomAPI_PointsToBSpline(arr, 3, 6, GeomAbs_Shape.GeomAbs_C2, 1e-5).Curve()).Edge())


@part("f3bow_slide")
def bow():
    """頭管(ワールド、奥まで差し込んだ位置)。"""
    import bow_spline as BS
    from build123d import Edge, Plane, Pos, Vector, Wire, mirror

    a, b = LEGS
    e1, e3 = Edge.make_line((0, 0, 0), (0, -a, 0)), Edge.make_line((20, -b, 0), (20, 0, 0))
    xy = curve()["xy"].copy()
    xy[0], xy[-1] = (0.0, -a), (20.0, -b)
    tube = BS.planar_tube(Wire([e1, edge(xy), e3]), Vector(0, 0, 0), Vector(0, -1, 0))
    return Pos(-25.0, Y_JOINT, Z_BOW) * mirror(tube, Plane.YZ)
