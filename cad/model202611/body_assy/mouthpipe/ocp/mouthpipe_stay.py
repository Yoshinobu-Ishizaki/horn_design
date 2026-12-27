"""吹込管の補強管とベルの間の支柱(2026-11-29、作り始め)。まず芯線から。形は V 字に似た形(予定)。

1. ベルの壁 bell03_bell_wall の faces_4 と、ベル芯線の平面(ベルの設計の座標の z = 0 を、組立の変換 M で動かした平面)の交線の
   うち、+X 側のもの。faces_4 はベルの曲げ(ループ)の面で、交線はループの内側と外側の 2 本になる。補強管のある所
   (補強管の中心の y、x > 0)で x が大きい方(= ループの外側)を選ぶ。補強管の x の範囲と y ≥ BELL_Y_MIN(−10)だけにトリムする。
2. 補強管を細い端(入口)の側から見て(見る向きは管の奥へ、−t)、吹込管平面を補強管の軸まわりに反時計回りに SLEEVE_ROT(45°)
   回した平面(見る人へ向く軸 t まわりに +45°)。その平面と補強管の外面(円錐)の交線は軸の両側の 2 本の母線で、−Y 側の 1 本を使う。
   吹込桂の太い端の端面(入口の面から RCV_L = 12)から STAY_FERRULE_GAP(10、5 → 15 → 10 2026-11-29)離れた所(入口の面から軸方向に 22)で切り、
   そこから補強管の太い端までを残す。

3. U 字の中間曲線: 仮想点 P1 = シアンの線(補強管側)の +X 側の端から P1_FROM_END(30)、P2 = マゼンタの線(ベル側)の −Y 側の端(y = BELL_Y_MIN)
   から道のりで P2_FROM_END(30)。P1・P2 を両端 G2 でつなぐ 7 次ベジェで、V の先(2 本が近づく側)へ回り込む U。
   P1 では線の向き(V の先へ)・曲率 0、P2 ではベル側の線の向き(V の先から離れる向き)・曲率ベクトル。
   P1 と P2 を直接結ぶ直線を張り出したような最短の曲線(2 つの接線に直交する平面へ投影すると円弧に近く見える)。
   条件: 最大曲率 ≤ 1/U_RMIN(1/14)、中の点が補強管・吹込管・ベルの外。目的: 長さ L/L0 + U_SHAPE_W·L³∫(dκ/ds)² ds
   (L0 = |P1 − P2|、滑らかさの項は小さく)。端の制御点の長さ 4 つ、中の制御点 2 つ = 10 変数、SLSQP。
   (#31 の V の先を回る形は、長さ 163.5 と大回りだった。)
   2026-11-29 採用の形: SLSQP は収束しない(Positive directional derivative)まま止まり、最大曲率 1/8.865 で条件 1/14 を
   満たさない。長さ 38.609(|P1 P2| 28.699)。ユーザーがこの形で良いとした(R 14 の指定は不適切だった)。
   memo_value で覚えるので、同じ条件なら同じ形になる(SLSQP は決定的)。
   ベル側の線は断面の計算で 1 次(折れ線)なので、点を通る 3 次のスプラインに置き換えてから曲率を取る。
4. 支柱(2026-11-29): シアンの線(+X 側の端 → P1)・中間曲線(P1 → P2)・マゼンタの線(P2 → −Y 側の端)をつないだ芯線
   (つなぎは G2)に沿って、直径 STAY_D(4)の円を掃引する。芯線は補強管・ベルの表面の上にあるので、表面より内側の部分
   (補強管・吹込管・ベルの壁で切ったときに、中間曲線の中点を含まないかけら)を捨てる。
5. 両端の斜めカット(2026-11-29): 芯線の始点(stay_centerline の vertices_0、シアンの +X 側の端)と終点(ベル側の端)で、
   表面からの厚さが TIP_T(0.5)になるように、脚の向きに対して TIP_DEG(20°、30 → 20)の平面で切る。平面は、端から表面の
   外向きの法線(補強管は軸から、ベルは faces_4 の点群の法線)へ TIP_T 進んだ点を通り、横の向き(脚の向き × 法線)を含む。
   支柱の頂(表面から 2)には端から (2 − 0.5)/tan 20° ≈ 4.12 で届く。

- 全体(吹込補強板 mouthpipe_plate まで)を出したうえで足す。

    uv run python cad/model202611/body_assy/mouthpipe/ocp/mouthpipe_stay.py [--check]
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "model202611")))
import model_paths  # noqa: E402

ROOT = model_paths.add()

BELL_FACE = 4  # bell03_bell_wall の faces_N(ビューアの ID)
SLEEVE_ROT = 45.0  # 吹込管平面を補強管の軸まわりに回す角度(細い端から見て反時計回り)
STAY_D = 4.0  # 支柱の直径
TIP_T = 0.5  # 両端の先端の厚さ(補強管・ベルの表面から)
TIP_DEG = 20.0  # 両端の斜めカットの角度(脚の向きに対して。30 → 20 2026-11-29)
U_RMIN = 14.0  # U 字の中間曲線の最小の曲率半径(最大曲率 1/14)
U_SHAPE_W = 0.001  # 目的の滑らかさの項 L³∫(dκ/ds)² ds の重み(長さ L/L0 に足す)
BELL_Y_MIN = -10.0  # マゼンタの線を y = BELL_Y_MIN でトリム(0 → −10 2026-11-29)
BELL_END_EXT = 5.0  # 支柱のベル側の端を、マゼンタの −Y 側の端から交線に沿って伸ばす長さ(P2 は変えない。2026-11-29)
P1_FROM_END = 30.0  # P1: シアンの線の +X 側の端から(30 → 25 → 30 2026-11-29。端を 5 動かしたので、P1 は 25 のときと同じ位置)
P2_FROM_END = 30.0  # P2: マゼンタの線の −Y 側の端から(道のり)
STAY_FERRULE_GAP = 10.0  # 補強管側のラインの始まりを、吹込桂の太い端の端面から離す距離(軸方向)


def checks_enabled():
    """確認(距離・断面の途切れ)をするか: --check、または OCP_CHECK=1 のとき(branch2_l.checks_enabled と同じ)。"""
    import branch2_l as B2

    return B2.checks_enabled()


def section_edges(face, origin, normal) -> list:
    """面と平面の交線のエッジ。"""
    from build123d import Edge
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
    from OCP.gp import gp_Dir, gp_Pln, gp_Pnt
    from OCP.TopAbs import TopAbs_EDGE
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS

    sec = BRepAlgoAPI_Section(face.wrapped, gp_Pln(gp_Pnt(*map(float, origin)), gp_Dir(*map(float, normal))))
    sec.Build()
    out, ex = [], TopExp_Explorer(sec.Shape(), TopAbs_EDGE)
    while ex.More():
        out.append(Edge(TopoDS.Edge(ex.Current())))
        ex.Next()
    return out


DEG_U = 7  # U 字の中間曲線のベジェの次数


def bez(cp, t, d=0):
    from math import comb

    n, c = len(cp) - 1, np.asarray(cp, float)
    for _ in range(d):
        c, n = n * np.diff(c, axis=0), n - 1
    B = np.array([comb(n, i) * t**i * (1 - t) ** (n - i) for i in range(n + 1)]).T
    return B @ c


def bez_curv(cp, t):
    d1, d2 = bez(cp, t, 1), bez(cp, t, 2)
    sp = np.linalg.norm(d1, axis=1)
    return np.linalg.norm(np.cross(d1, d2), axis=1) / sp**3, sp


def sample_points(e, n, oriented=True):
    """[e.position_at(t) for t in np.linspace(0, 1, n)] と同じ点(差は 1e-12 mm 程度)を、1 回の走査で(GCPnts_UniformAbscissa、2026-12-08)。
    position_at は 1 点ごとに曲線の全長と始点からの弧長を積分し直すので、数千点では数十秒かかっていた。
    oriented=False: 辺の向きによらず曲線の始点から(edge_frame と同じ並び)。"""
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.GCPnts import GCPnts_UniformAbscissa
    from OCP.TopAbs import TopAbs_REVERSED

    ad = BRepAdaptor_Curve(e.wrapped)
    ua = GCPnts_UniformAbscissa(ad, int(n), 1e-9)
    if not ua.IsDone() or ua.NbPoints() != n:
        P = np.array([list(e.position_at(t)) for t in np.linspace(0, 1, n)])
        return P[::-1].copy() if not oriented and e.wrapped.Orientation() == TopAbs_REVERSED else P
    P = np.array([[q.X(), q.Y(), q.Z()] for q in (ad.Value(ua.Parameter(i)) for i in range(1, n + 1))])
    return P[::-1].copy() if oriented and e.wrapped.Orientation() == TopAbs_REVERSED else P


def edge_frame(e, s):
    """エッジの始点からの長さ s での (点, 単位接線, 曲率, 主法線)。"""
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.BRepLProp import BRepLProp_CLProps
    from OCP.GCPnts import GCPnts_AbscissaPoint
    from OCP.gp import gp_Dir

    ad = BRepAdaptor_Curve(e.wrapped)
    u = GCPnts_AbscissaPoint(ad, float(s), ad.FirstParameter()).Parameter()
    pr = BRepLProp_CLProps(ad, u, 2, 1e-9)
    p = pr.Value()
    d = gp_Dir()
    pr.Tangent(d)
    k = pr.Curvature()
    nv = np.zeros(3)
    if k > 1e-12:
        nd = gp_Dir()
        pr.Normal(nd)
        nv = np.array([nd.X(), nd.Y(), nd.Z()])
    return np.array([p.X(), p.Y(), p.Z()]), np.array([d.X(), d.Y(), d.Z()]), float(k), nv


def u_curve(sl_tip, sl_dir, sl_len, bl, bl_from_tip: bool, kmax: float, clear=None, x0=None, s_fix=None):
    """U 字の中間曲線の制御点と情報。補強管側の線は tip(V の先の端)から sl_dir の逆へ sl_len。ベル側の線 bl は、
    bl_from_tip なら始点が V の先。clear(points) -> 各点の符号付きの距離(管の外が正)を渡すと、中の点(t 0.03〜0.97)が
    管の外にある条件を足す。"""
    from scipy.optimize import minimize

    L2 = bl.length
    t = np.linspace(0, 1, 801)

    def F1(s):  # 補強管側: V の先から s 戻った点、U へ進む向き(V の先へ)
        return sl_tip - s * sl_dir, sl_dir

    def F2(s):  # ベル側: V の先から s の点、U から出る向き(V の先から離れる)
        p, T, k, nv = edge_frame(bl, s if bl_from_tip else L2 - s)
        return p, (T if bl_from_tip else -T), k, nv

    def cps(x):
        s1, s2, a0, b0, a1, b1 = x[:6]
        p0, T0 = F1(s1)
        p7, T7, k7, N7 = F2(s2)
        n = DEG_U
        P1 = p0 + a0 * T0
        P2 = P1 + b0 * T0  # 曲率 0
        P6 = p7 - a1 * T7
        P5 = P6 - b1 * T7 + n / (n - 1) * k7 * a1 * a1 * N7  # 曲率ベクトル k7·N7
        return np.array([p0, P1, P2, x[6:9], x[9:12], P5, P6, p7])

    def metrics(cp):
        k, sp = bez_curv(cp, t)
        ds = sp / (len(t) - 1)
        dm = 0.5 * (ds[1:] + ds[:-1])
        L = float(dm.sum())
        return k, L, float(np.sum((np.diff(k) / dm) ** 2 * dm))

    p1f, _ = F1(s_fix[0] if s_fix is not None else 20.0)
    p2f = F2(s_fix[1] if s_fix is not None else 0.0)[0]
    L0 = float(np.linalg.norm(p1f - p2f))

    def obj(x):
        _, L, J = metrics(cps(x))
        return L / L0 + U_SHAPE_W * J * L**3

    p0, _ = F1(20.0 if s_fix is None else s_fix[0])
    p7, _, _, _ = F2(0.0 if s_fix is None else s_fix[1])
    mid = 0.5 * (sl_tip + F2(0.0)[0])
    out = mid - 0.5 * (p0 + p7)
    out = mid + 8.0 * out / np.linalg.norm(out)
    if x0 is None:  # P1・P2 を直接結ぶ直線を、それぞれの接線の向きへ張り出した形から
        _, T0g = F1(0.0)
        T7g = F2(s_fix[1] if s_fix is not None else 0.0)[1]
        g = 0.4 * np.linalg.norm(p7 - p0)
        x0 = np.r_[20.0, 0.0, g / 3, g / 3, g / 3, g / 3, p0 + g * T0g + 0.3 * (p7 - p0), p7 - g * T7g + 0.3 * (p0 - p7)]
    x0 = np.asarray(x0, float)
    tc = np.linspace(0.03, 0.97, 95)
    cons = [{"type": "ineq", "fun": lambda x: 1.0 - metrics(cps(x))[0] / kmax}]
    if clear is not None:
        cons.append({"type": "ineq", "fun": lambda x: clear(bez(cps(x), tc))})
    bnds = [(0, sl_len), (0, L2), (0.5, 60), (0.5, 60), (0.5, 60), (0.5, 60)] + [(None, None)] * 6
    if s_fix is not None:  # P1・P2 を V の先からの長さで固定
        bnds[0], bnds[1] = (s_fix[0], s_fix[0]), (s_fix[1], s_fix[1])
        x0[0], x0[1] = s_fix
    r = minimize(obj, x0, method="SLSQP", bounds=bnds, options=dict(maxiter=1000, ftol=1e-12),
                 constraints=cons)
    cp = cps(r.x)
    k, L, J = metrics(cp)
    return cp, dict(ok=bool(r.success), msg=str(r.message), s1=float(r.x[0]), s2=float(r.x[1]), kmax=float(k.max()),
                    L=L, J=J * L**3, L0=L0, k0=float(k[0]), k1=float(k[-1]), k_bell=F2(r.x[1])[2], tk=float(t[k.argmax()]),
                    clear_min=float(clear(bez(cp, tc)).min()) if clear is not None else None, x=r.x.tolist())


def bell_plane(M):
    """ベル芯線の平面(組立の座標): (点, 単位法線)。設計の座標の z = 0 を M で動かす。"""
    M = np.asarray(M, float)
    n = M[:3, :3] @ np.array([0.0, 0.0, 1.0])
    return M[:3, 3].copy(), n / np.linalg.norm(n)


STAY_INPUTS = ["mouthpipe_sleeve", "mouthpipe_receiver_ferrule", "mouthpipe_wall", "mouthpipe_centerline"]


def hook(M, branch, others):
    """支柱と芯線を足す。M・ベル・吹込管の形(指紋)とソースが同じなら、計算も検証もせずにキャッシュから読む(2026-12-02)。"""
    import mouthpipe_plate as MPL
    from shape_cache import cached, fingerprint

    branch, p0, n0, c0 = MPL.hook(M, branch, others)
    bell = dict(others)["bell03_bell_wall"]
    d = {k: x for k, x in zip(n0, p0) if k in STAY_INPUTS}  # ラムダが閉じ込める値もキーに入るので、使う部品だけにする(F の経路を変えても作り直さない。2026-12-25)
    key = [np.round(np.asarray(M, float), 9).tolist()] + [fingerprint(x) for x in [bell] + [d[k] for k in STAY_INPUTS]] + [checks_enabled()]
    built = []
    stay, path = cached("mouthpipe_stay_step", key, __file__, lambda: built.append(1) or build(M, d, bell))
    if not built:
        print(f"mouthpipe stay: from the cache (inputs unchanged); valid {stay.is_valid}, volume {stay.volume:.2f}, centerline {path.length:.3f}")
    return (branch, p0 + [stay, path], n0 + ["mouthpipe_stay", "stay_centerline"], c0 + ["#d4b060", "#ffff00"])


def build(M, d, bell):
    """支柱(手順 1〜5)と芯線。d は上流の部品の {名前: 形}。断面の検査もここで(作り直すときだけ)。"""
    face = bell.faces()[BELL_FACE]
    bb = face.bounding_box()
    o, n = bell_plane(M)
    edges = section_edges(face, o, n)
    print(f"bell face {BELL_FACE}: area {face.area:.1f}, bbox X {bb.min.X:.2f}..{bb.max.X:.2f} Y {bb.min.Y:.2f}..{bb.max.Y:.2f} "
          f"Z {bb.min.Z:.2f}..{bb.max.Z:.2f}; bell centerline plane through {np.round(o, 3).tolist()} normal {np.round(n, 5).tolist()}")
    for i, e in enumerate(edges):
        c = e.center()
        print(f"  section edge {i}: {e.geom_type.name} len {e.length:.3f}, centre ({c.X:.2f}, {c.Y:.2f}, {c.Z:.2f}), "
              f"start {np.round(list(e.start_point()), 2).tolist()} end {np.round(list(e.end_point()), 2).tolist()}")
    if not edges:
        raise ValueError("bell face does not meet the bell centerline plane")
    ys = d["mouthpipe_sleeve"].bounding_box().center().Y

    def x_at(e):
        pts = sample_points(e, 4001)
        pts = pts[pts[:, 0] > 0]
        return float(pts[np.argmin(np.abs(pts[:, 1] - ys)), 0]) if len(pts) else -np.inf

    xs = [x_at(e) for e in edges]
    print(f"  at the sleeve y {ys:.2f} (x > 0): x = " + ", ".join(f"{x:.2f}" for x in xs))
    full = edges[int(np.argmax(xs))]
    # 断面の交線は 1 次の B スプライン(折れ線)なので、曲率が出るように点を通る 3 次のスプラインに置き換える(弦の誤差 ~3e-4)
    from build123d import Edge as _E

    full = _E.make_spline([full.position_at(t) for t in np.linspace(0, 1, 401)])
    # 補強管の x の範囲と y ≥ 0 でトリム(補強管の中心の y に最も近い点を含む連続した区間)
    sb = d["mouthpipe_sleeve"].bounding_box()
    u = np.linspace(0, 1, 20001)
    pp = sample_points(full, len(u))  # 範囲の端の決め方(下の brentq)は元の position_at のまま
    px, py = pp[:, 0], pp[:, 1]
    inside = (px >= sb.min.X) & (px <= sb.max.X) & (py >= BELL_Y_MIN)
    if not inside.any():
        raise ValueError("bell section line does not reach the sleeve x range")
    k = int(np.argmin(np.where(inside, np.abs(py - ys), np.inf)))
    i0, i1 = k, k
    while i0 > 0 and inside[i0 - 1]:
        i0 -= 1
    while i1 < len(u) - 1 and inside[i1 + 1]:
        i1 += 1
    from scipy.optimize import brentq

    def y_root(ua, ub):  # 区間の端が y = BELL_Y_MIN の近くなら、その点まで詰める
        return brentq(lambda t: full.position_at(t).Y - BELL_Y_MIN, ua, ub, xtol=1e-12)

    ua, ub = u[i0], u[i1]
    if i0 > 0 and py[i0 - 1] < BELL_Y_MIN <= py[i0]:
        ua = y_root(u[i0 - 1], u[i0])
    if i1 < len(u) - 1 and py[i1 + 1] < BELL_Y_MIN <= py[i1]:
        ub = y_root(u[i1], u[i1 + 1])
    line = full.trim(full.position_at(ua), full.position_at(ub))
    print(f"  trimmed to the sleeve x {sb.min.X:.3f}..{sb.max.X:.3f} and y >= {BELL_Y_MIN:g}: y {line.start_point().Y:.3f} -> {line.end_point().Y:.3f}")
    print(f"stay step 1: +X section line of bell face {BELL_FACE}: edge {int(np.argmax(xs))}, length {line.length:.3f}, "
          f"{np.round(list(line.start_point()), 3).tolist()} -> {np.round(list(line.end_point()), 3).tolist()}")
    # 2. 補強管の外面と、吹込管平面を軸まわりに回した平面の交線
    w = d["mouthpipe_centerline"]
    q, tv = w.position_at(1.0), w.tangent_at(1.0)
    t = np.array([tv.X, tv.Y, tv.Z]) / tv.length  # 補強管の軸、管の外へ(見る人へ)向く
    P = np.array([[v.X, v.Y, v.Z] for v in w.vertices()])
    nrm = np.linalg.svd(P - P.mean(axis=0))[2][2]
    nrm = nrm if nrm[2] > 0 else -nrm
    nrm = nrm - (nrm @ t) * t
    nrm /= np.linalg.norm(nrm)
    a = np.deg2rad(SLEEVE_ROT)
    n2 = np.cos(a) * nrm + np.sin(a) * np.cross(t, nrm)  # t まわりに +a(ロドリゲス、nrm ⟂ t)
    sleeve = d["mouthpipe_sleeve"]
    outer = max(sleeve.faces(), key=lambda f: f.area)  # 外面の円錐
    gens = section_edges(outer, [q.X, q.Y, q.Z], n2)
    e = min(gens, key=lambda e: e.center().Y)  # −Y 側の母線
    import mouthpipe_sleeve as MS
    from build123d import Edge, Vector

    ax = lambda v: float((np.array(list(v)) - [q.X, q.Y, q.Z]) @ (-t))  # noqa: E731  入口の面からの軸方向の距離
    pa, pb = (e.start_point(), e.end_point()) if ax(e.start_point()) < ax(e.end_point()) else (e.end_point(), e.start_point())
    z0 = MS.RCV_L + STAY_FERRULE_GAP
    ps = Vector(pa) + (Vector(pb) - Vector(pa)) * ((z0 - ax(pa)) / (ax(pb) - ax(pa)))
    e = Edge.make_line(ps, pb)
    side = float((np.array(list(e.center())) - [q.X, q.Y, q.Z]) @ nrm)
    print(f"stay step 2: sleeve outer x plane rotated {SLEEVE_ROT:g} deg (normal {np.round(n2, 5).tolist()}): -Y line of {len(gens)}, "
          f"{e.geom_type.name} len {e.length:.3f}, {np.round(list(e.start_point()), 3).tolist()} -> {np.round(list(e.end_point()), 3).tolist()}, "
          f"{'+' if side > 0 else '-'}Z side of the mouthpipe plane ({side:+.3f}), to the bell line {e.distance_to(line):.3f}; "
          f"starts {ax(e.start_point()):.3f} from the entry plane (receiver ferrule end {MS.RCV_L:g} + {STAY_FERRULE_GAP:g}), ends {ax(e.end_point()):.3f}")
    # 3. U 字の中間曲線。V の先 = 2 本の端のうち互いに近い端
    from claude_cad.solved import solved
    from shape_cache import memo_value

    sa, sb_ = np.array(list(e.start_point())), np.array(list(e.end_point()))
    ba, bb_ = np.array(list(line.start_point())), np.array(list(line.end_point()))
    dmin = min(((np.linalg.norm(x - y), i, j) for i, x in enumerate((sa, sb_)) for j, y in enumerate((ba, bb_))))
    tip = (sa, sb_)[dmin[1]]
    other = (sb_, sa)[dmin[1]]
    sdir = (tip - other) / np.linalg.norm(tip - other)
    # 管の外の条件: 補強管・吹込管は入口の軸まわりの回転体(軸方向 z で外半径)、ベルは faces_4 の点群と外向きの法線
    import mouthpipe_try as MT
    from scipy.spatial import cKDTree

    qa = np.array([q.X, q.Y, q.Z])
    d0s, d1s, _, _ = MS.sleeve_dims()

    def r_out(z):
        zs = np.clip(z, 0.0, None)
        sl = (d0s + (d1s - d0s) * np.clip(zs, 0, MS.SLEEVE_L) / MS.SLEEVE_L) / 2 + MS.SLEEVE_WALL
        return np.where(zs <= MS.SLEEVE_L, sl, MT.bore(zs) / 2 + MT.WALL_MP)

    ub, vb = np.meshgrid(np.linspace(0, 1, 900), np.linspace(0, 1, 90))
    cloud, normals = [], []
    for uu, vv in zip(ub.ravel(), vb.ravel()):
        pp = face.position_at(uu, vv)
        if 90 < pp.X < 200 and -30 < pp.Y < 90:
            nn = face.normal_at(uu, vv)
            cloud.append([pp.X, pp.Y, pp.Z])
            normals.append([nn.X, nn.Y, nn.Z])
    cloud, normals = np.array(cloud), np.array(normals)
    tree = cKDTree(cloud)
    _, j = tree.query(tip)
    if (tip - cloud[j]) @ normals[j] < 0:  # 補強管の上の点はベルの外
        normals = -normals

    def clear(pts):
        z = (pts - qa) @ (-t)
        rad = np.linalg.norm((pts - qa) - np.outer(z, -t), axis=1)
        c1 = rad - r_out(z)
        _, jj = tree.query(pts)
        c2 = np.einsum("ij,ij->i", pts - cloud[jj], normals[jj])
        return np.minimum(c1, c2)

    sl_len = float(np.linalg.norm(tip - other))
    if other[0] < tip[0]:
        raise ValueError("cyan line: the +X end is not the far end from the V tip")
    bl_tip_end = (ba, bb_)[dmin[2]]
    if bl_tip_end[1] < (bb_, ba)[dmin[2]][1]:
        raise ValueError("magenta line: the -Y end is not the far end from the V tip")
    s_fix = (sl_len - P1_FROM_END, line.length - P2_FROM_END)  # V の先からの長さ
    key = [np.round(np.r_[sa, sb_, ba, bb_], 9).tolist(), U_RMIN, DEG_U, dmin[2], "clear", len(cloud), s_fix, U_SHAPE_W, "short"]

    def solve():
        c, i = u_curve(tip, sdir, sl_len, line, dmin[2] == 0, 1.0 / U_RMIN, clear, s_fix=s_fix)
        return [c.tolist(), i]

    # 答えは git の solved/stay_u_curve.json から(計算機による差をなくす。2026-12-27)。点群の数は計算機で変わりうるので条件に入れない
    inputs = [*key[:5], *key[6:]]
    cp, ui = memo_value("stay_u_curve", key, __file__, lambda: solved(Path(__file__).resolve().parent / "solved/stay_u_curve.json", inputs, solve))
    cp = np.array(cp)
    ucurve = Edge.make_bezier(*[Vector(*p) for p in cp])
    P1, P2 = cp[0], cp[-1]
    print(f"stay step 3: U curve deg-{DEG_U} Bezier, {'ok' if ui['ok'] else 'NOT CONVERGED: ' + ui['msg']}; P1 {np.round(P1, 3).tolist()} "
          f"({sl_len - ui['s1']:.3f} from the +X end of the cyan line), P2 {np.round(P2, 3).tolist()} ({line.length - ui['s2']:.3f} from the -Y end of the magenta line); "
          f"length {ui['L']:.3f} (|P1 P2| {ui['L0']:.3f}), max curvature {ui['kmax']:.6f} (R {1 / ui['kmax']:.3f}) at t {ui['tk']:.3f}, end curvature "
          f"{ui['k0']:.2e} / {ui['k1']:.6f} (bell line {ui['k_bell']:.6f}), L^3 int(dk/ds)^2 ds {ui['J']:.3f}, "
          f"min signed clearance (model) {ui['clear_min']:.4f}")
    from build123d import Vertex

    ti = np.linspace(0.02, 0.98, 49)
    pts = bez(cp, ti)
    for nm, sh in ((("sleeve", d["mouthpipe_sleeve"]), ("receiver ferrule", d["mouthpipe_receiver_ferrule"]),
                    ("mouthpipe", d["mouthpipe_wall"]), ("bell", bell)) if checks_enabled() else ()):  # 確認は --check のときだけ(2026-12-08)
        dd = np.array([sh.distance_to(Vertex(*q)) for q in pts])
        ins = [bool(sh.is_inside(Vector(*q))) for q in pts]
        print(f"  U curve (t 0.02..0.98) to {nm}: min {dd.min():.3f} at t {ti[dd.argmin()]:.2f}, points inside {sum(ins)}")
    # 4. 支柱: 3 本をつないだ芯線に沿って直径 STAY_D の円を掃引し、表面より内側を捨てる
    from build123d import Circle, Plane, PositionMode, Solid, Wire
    from shape_cache import cached

    xe = (sa, sb_)[1 - dmin[1]]  # シアンの +X 側の端
    seg1 = Edge.make_line(Vector(*xe), Vector(*P1))
    ye0 = (ba, bb_)[1 - dmin[2]]  # マゼンタの −Y 側の端
    # 支柱のベル側の端: マゼンタの端から、もとの交線(full)に沿って BELL_END_EXT 先へ(y が小さくなる向き)
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.GCPnts import GCPnts_AbscissaPoint

    adf = BRepAdaptor_Curve(full.wrapped)
    u_e = full.param_at_point(Vector(*ye0))
    u_e = adf.FirstParameter() + u_e * (adf.LastParameter() - adf.FirstParameter())
    probe = adf.Value(min(u_e + 1e-4, adf.LastParameter()))
    sgn = 1.0 if probe.Y() < ye0[1] else -1.0
    u_x = GCPnts_AbscissaPoint(adf, sgn * BELL_END_EXT, u_e).Parameter()
    px = adf.Value(u_x)
    ye = np.array([px.X(), px.Y(), px.Z()])
    seg3 = full.trim(Vector(*P2), Vector(*ye)) if sgn > 0 else full.trim(Vector(*ye), Vector(*P2)).reversed()
    print(f"  stay bell end: magenta -Y end {np.round(ye0, 3).tolist()} + {BELL_END_EXT:g} along the section -> {np.round(ye, 3).tolist()}; "
          f"bell leg {seg3.length:.3f} (P2 unchanged)")
    path = Wire([seg1, ucurve, seg3])
    um = Vector(*bez(cp, np.array([0.5]))[0])
    cutters = [d["mouthpipe_sleeve"], d["mouthpipe_wall"], bell]

    def build_stay():
        # BRepOffsetAPI_MakePipe(DiscreteTrihedron)で 3 本の辺のまま掃引する。build123d の sweep(補正フレネル・Frenet)は
        # 中間曲線で失敗したり、切り取りのあと P1 の先で断面が途切れたりした。1 本のスプラインにまとめると MakeSolid に失敗した
        from OCP.BRepOffsetAPI import BRepOffsetAPI_MakePipe
        from OCP.GeomFill import GeomFill_Trihedron

        sec = (Plane(origin=path.start_point(), z_dir=path.tangent_at(0.0)) * Circle(STAY_D / 2)).face()
        mp = BRepOffsetAPI_MakePipe(path.wrapped, sec.wrapped, GeomFill_Trihedron.GeomFill_IsDiscreteTrihedron, False)
        mp.Build()
        rod = Solid(mp.Shape()) if not isinstance(Solid.cast(mp.Shape()), Solid) else Solid.cast(mp.Shape())
        out = rod
        for c in cutters:
            out = out - c
        keep = [x for x in out.solids() if x.is_inside(um)]
        print(f"  stay rod: swept volume {rod.volume:.2f} (pi r^2 L {np.pi * STAY_D**2 / 4 * path.length:.2f}, valid {rod.is_valid}), "
              f"{len(out.solids())} pieces after the cuts, {len(keep)} with the U-curve midpoint")
        if len(keep) != 1:
            raise ValueError("stay: the outer piece is not unique")
        out = keep[0]
        if not out.is_valid:
            fixed = out.fix()
            print(f"  stay rod: outer piece valid False -> fix() valid {fixed.is_valid}, volume {out.volume:.3f} -> {fixed.volume:.3f}")
            out = fixed
        return out

    key = [np.round(cp, 9).tolist(), np.round(np.r_[xe, ye], 9).tolist(), STAY_D, [round(c.volume, 6) for c in cutters], "MakePipe discrete"]
    stay = cached("mouthpipe_stay_rod", key, __file__, build_stay)
    # 5. 両端の斜めカット(補強管側: 始点、ベル側: 終点)
    from build123d import Polyline, extrude, make_face

    th = np.deg2rad(TIP_DEG)

    def tip_cut(shape, A0, tl, nout, label):
        """端 A0(脚の奥へ向く tl、表面の外向きの法線 nout)で、表面から TIP_T の点を通り tl に対して TIP_DEG の平面より
        上を切る。先端の近くだけの楔で引く(無限の平面で切ると、遠くの脚まで切れた)。"""
        nout = nout - (nout @ tl) * tl
        nout = nout / np.linalg.norm(nout)
        side = np.cross(tl, nout)
        u1 = (STAY_D / 2 - TIP_T) / np.tan(th) + 2.0
        to3 = lambda uu, hh: Vector(*(A0 + uu * tl + hh * nout - 5.0 * side))  # noqa: E731
        poly = Polyline(to3(-2.0, TIP_T - 2.0 * np.tan(th)), to3(u1, TIP_T + u1 * np.tan(th)), to3(u1, 6.0), to3(-2.0, 6.0), close=True)
        v0 = shape.volume
        out = shape - extrude(make_face(poly), amount=10.0, dir=Vector(*side))
        out = out if isinstance(out, Solid) else max(out.solids(), key=lambda x: x.volume)
        print(f"stay step 5 ({label}): tip cut {TIP_DEG:g} deg to the leg through {np.round(A0 + TIP_T * nout, 3).tolist()} ({TIP_T:g} above "
              f"the surface at the centerline end), reaches the rod top {(STAY_D / 2 - TIP_T) / np.tan(th):.3f} from the end; "
              f"volume {v0:.2f} -> {out.volume:.2f}, valid {out.is_valid}")
        return out

    A0 = np.array(list(path.start_point()))
    rr = (A0 - qa) - ((A0 - qa) @ t) * t  # 補強管の軸から外向き
    stay = tip_cut(stay, A0, np.array(list(path.tangent_at(0.0))), rr, "sleeve side")
    A1 = np.array(list(path.end_point()))
    _, jb = tree.query(A1)  # ベルの外向きの法線(faces_4 の点群)
    stay = tip_cut(stay, A1, -np.array(list(path.tangent_at(1.0))), normals[jb], "bell side")
    # 芯線に垂直な断面が途切れていないか(全長を 0.5 mm ごと)。--check のときだけ(2026-12-08、約 2 分かかるため)
    if checks_enabled():
        gaps = []
        for x in np.arange(0.25, path.length, 0.5):
            pq, tq = path.position_at(x, position_mode=PositionMode.LENGTH), path.tangent_at(x, position_mode=PositionMode.LENGTH)
            if not section_edges(stay, list(pq), list(tq)):
                gaps.append(round(float(x), 2))
        print(f"  stay cross-sections every 0.5 along the centerline: {len(gaps)} empty" + (f" at {gaps[:20]}" if gaps else ""))
    print(f"stay step 4: centerline {seg1.length:.3f} + {ucurve.length:.3f} + {seg3.length:.3f} = {path.length:.3f}, "
          f"D {STAY_D:g}, cut by the sleeve, the mouthpipe and the bell walls; outer piece valid {stay.is_valid}, volume {stay.volume:.2f}")
    return stay, path


def main() -> None:
    import assy_with_valves as AW

    AW.main(hook=hook)
    __import__("shape_cache").phase("show done")


if __name__ == "__main__":
    main()
