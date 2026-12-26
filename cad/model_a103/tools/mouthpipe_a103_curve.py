"""model_a103 の吹込管の芯線(2026-12-14 ユーザー指示): model202611 の吹込管(mouthpipe_try)と同じ作図で、
+Y の最大の所とその周辺(入口の直線の接点から x = FOLLOW_X_END まで)を、a103 のベルの内側の円を吹込管平面へ投影して
外側へ OFFSET_OUT ずらした曲線に沿わせる。
  太い端 T0: 主管の中管 2 の −X 端から 1(ocp/mouthpipe.py の target())。
  吹込管平面の向き: model202611 の値(暫定)。
  入口側の直線(2026-12-14 ユーザー指示): 長さは model202611 と同じで、オフセット曲線に接したまま傾きを変え、
  入口 M とベルの縁(リム)の近接点を結ぶ直線の長さを model202611 と同じにする。
  ガイドの円弧・つなぎ 1・2: model202611 と同じ決め方(つなぎは a103 用に解き直す)。
入力: output/model_a103/mouthpipe202611.json(tools/export_mouthpipe202611.py)・bell_circle_a103.json(ocp/mouthpipe.py の実行)。
出力: output/model_a103/mouthpipe_a103_centerline.brep。model202611 の import パスで動かすので、a103 とは別のプロセスにする。
実行: PYTHONDONTWRITEBYTECODE=1 uv run python cad/model_a103/tools/mouthpipe_a103_curve.py
"""

import json
import math
import sys
import types
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "cad/model202611"))
import model_paths  # noqa: E402

model_paths.add()
import mouthpipe_try as MT  # noqa: E402

OUT = ROOT / "output/model_a103"
OFFSET_OUT = MT.arg("--offset-out", 6.0)  # ベルの内側の円の投影を外側へずらす量(model202611 の MT.OFFSET_OUT と同じ 6)
TILT_X = MT.arg("--tilt-x", -0.57)  # 近接距離 1.4(芯線とベルの距離 − 5.706 で 1.406。−0.55 で 1.506、−0.6 で 1.258 だが当てはめの解が変わり芯線 524.2)。吹込管平面を、太い端 T0 を通る X 軸まわりに model202611 の向きから回す角度(度、右ねじ。2026-12-19 ユーザー指示「吹込み管平面をベル側に傾けたい」)
OUT_BREP = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else None  # 試し用の出力先
THICK_X = MT.arg("--thick-x", 10.0)  # 太い端の直線(−Y 側)の左端の x。model202611 は 0。2026-12-14 ユーザー指示で 15(全長を縮める)→ 10(2026-12-16 ユーザー指示)
FOLLOW_X = MT.arg("--follow-x", 20.0)  # 沿う区間(edge4)の左端の x。model202611 は 17.5。2026-12-14 ユーザー指示で −X へ伸ばす(沿う範囲を広げる)。左の張り出しを −60 にして −40 → −20 → 0(下の直線とのつなぎの位置 THICK_X_END = 0 にそろえる。2026-12-14 ユーザー指示)→ 20(同日、全長を縮める)
# ガイドの円弧(model202611 と同じ、--guide)を使わず、太い端の直線から沿う区間へ 1 本の G2 のつなぎ(一方向の曲がり)。2026-12-14 ユーザー指示: うねりをなくす
GUIDE = "--guide" in sys.argv
# 上から(Z 方向から)見て、吹込管がかぶらないように左へ離す点(2026-12-14 ユーザー指示: 第 3 のねじ穴)と、芯線の XY の距離の下限
# = 吹込管の外半径 6.4(太い側、内径 12 + 板厚 0.4×2)+ 穴の中心から管の外面まで 2(穴の大きさは不明。M3 の穴の半径 1.5 + 0.5 のつもり)
KEEP_CLEAR = [((-40.0840, -7.1461), 6.4 + 2.0)]
NO_KEEP = MT.arg("--no-keep", 0.0)  # 1 でねじ穴との逃げを当てはめから外す(2026-12-16 ユーザー指示: 距離の計算は省く)
FLAT_W = MT.arg("--flat-w", 0.0)  # 中間部(0.25〜0.75)の曲率をそろえる重み(曲率の分散 / 平均²。2026-12-16 ユーザー指示: 中間部の曲率をもっと一定に)
HEAD_K = MT.arg("--head-k", 0.0)  # つなぎの始まり(太い端の直線側、長さの 30%)の曲率の上限。0 で使わない。2026-12-16 ユーザー指示: face4 の芯線の曲がりの曲率を少し下げる
V_MID_SHIFT = MT.arg("--v-mid-shift", 0.0)  # 左へ最も出る点の y を、芯線の y の最大と最小の中間からずらす量(+ で +Y)。2026-12-16 face4 の曲率を下げる試し
HEAD_W = MT.arg("--head-w", 1e4)  # HEAD_K の重み
FREE = "--constrained" not in sys.argv  # 既定。--constrained で左端の位置・ねじ穴の条件を戻す。 両端の G2 と左の張り出し X_MIN だけで結ぶ(左端の位置・ねじ穴の条件を外す)。2026-12-16 ユーザー指示: 中間部の定義を一旦消し、切れた両端を G2 のスプラインで結ぶ(条件なしでは左端 −73.3)→ 張り出しを −60 に、−Y 側の直線の左端を x = 10 に
JOIN_DEG = int(MT.arg("--join-deg", 5))  # つなぎのベジェの次数(7 なら中の自由な点が 2 つ、5 なら 0)。2026-12-14 ユーザー指示(y 43 あたりで折れて見える、制御点を減らす): 7 → 5(曲率の山が 3 → 2)
X_MIN = MT.arg("--x-min", -60.0)  # つなぎの芯線の x の下限(左の張り出し)。2026-12-14 ユーザー指示: −60 ぐらいに抑える → 中ほどで曲率が 0 になり折れて見えたので緩和して −75(−65 は 0、−70 は R 667、−75 は R 238)→ −55(2026-12-14 ユーザー指示: 両端のつなぎの位置を +X へ 15・20 動かしたのに合わせ、中間部を +X へ 20) → −60(2026-12-16 ユーザー指示: 第 3 のねじ穴を避けて締まった −Y 側の曲がり(最小 R 34.3)を、左へ出して緩める。R 65.5) → −65(2026-12-16 ユーザー指示: 中間部の曲率をもっと一定に。左へ 5 程度張り出す)→ −60(2026-12-16 ユーザー指示: 中間部の定義を消して両端を G2 で結び直し、張り出しを −60 に)


def join_ctrl_m(x, j, m=None):
    """m 次ベジェの G2 のつなぎ(MT.join_ctrl を次数 m に一般化)。x = (a1, a2, b1, b2, 中の自由な点 (m − 5) 個の C からの相対 u, v)。"""
    m = JOIN_DEG if m is None else m
    S, ds, ns, ks, E, de, ne, ke = j
    a1, a2, b1, b2 = x[:4]
    h0, h1 = ks * m * a1 * a1 / (m - 1), ke * m * b1 * b1 / (m - 1)
    P1, Pm1 = S + a1 * ds, E - b1 * de
    C = 0.5 * (S + E)
    mid = [C + x[4 + 2 * i: 6 + 2 * i] for i in range(m - 5)]
    return np.array([S, P1, P1 + a2 * ds + h0 * ns, *mid, Pm1 - b2 * de + h1 * ne, Pm1, E])


def fit_join_xmin(j, xmin, v_mid=None, to_xy=None):
    """MT.fit_join と同じ費用(曲率の変化と最大、一方向の曲がり)に、芯線の x(平面の座標)が xmin を下回らない条件を足す。
    v_mid があれば、x が最小になる点の v(平面の座標、ワールドの y と同じ向き)をそこへ寄せる(2026-12-14 ユーザー指示:
    −X に最も出る位置を、芯線の y の最大と最小のちょうど中間に)。出発点は条件なしの解(MT.fit_join)。"""
    from scipy.optimize import minimize

    x7 = MT.fit_join("a103_join", *j)
    if JOIN_DEG == 7:
        x0 = x7
    else:  # 7 次の解の中の 2 点を、次数に合わせて間引く/補う
        mids = x7[4:].reshape(2, 2)
        n = JOIN_DEG - 5
        x0 = np.r_[x7[:4], (np.array([mids[0] + (mids[1] - mids[0]) * (i + 1) / (n + 1) for i in range(n)]).ravel() if n else [])]

    def cost(x):
        cp = join_ctrl_m(x, j)
        s, k = MT.MP.curv2(cp, 300)
        dk = np.diff(k) / np.maximum(np.diff(s), 1e-9)
        c = 100 * np.abs(k).max() + 30 * float(np.sum(dk**2 * np.diff(s)))
        B = MT.MP.bez(cp, np.linspace(0, 1, 400))
        i = int(np.argmin(B[:, 0]))
        over = max(0.0, xmin - float(B[i, 0]))
        mid = 0.0 if v_mid is None else float(B[i, 1]) - v_mid
        keep = 0.0
        if to_xy is not None:  # KEEP_CLEAR の点から、上から見た芯線の距離を下限以上に
            Q = to_xy(B)
            for (px, py), dmin in KEEP_CLEAR:
                keep += max(0.0, dmin - float(np.hypot(Q[:, 0] - px, Q[:, 1] - py).min())) ** 2
                i0 = int(np.argmax(Q[:, 1] >= py))  # 太い端の側から最初に y = py を横切る所: 点の左(−X)を通る
                keep += max(0.0, float(Q[i0, 0]) - (px - dmin)) ** 2
        flat = 0.0
        if FLAT_W:
            km = np.abs(k[int(0.25 * len(k)):int(0.75 * len(k))])
            flat = float(km.var() / km.mean() ** 2)
        head = 0.0
        if HEAD_K:
            kh = float(np.abs(k[s <= 0.3 * s[-1]]).max())
            head = max(0.0, kh / HEAD_K - 1.0) ** 2
        return c + 1e6 * max(float(k.max()), 0.0) + 1e3 * over**2 + 10.0 * mid**2 + 1e4 * keep + FLAT_W * flat + HEAD_W * head

    best = x0
    for _ in range(4):  # Nelder-Mead を出発点を更新しながら数回
        best = minimize(cost, best, method="Nelder-Mead", options=dict(maxiter=40000, xatol=1e-8, fatol=1e-12)).x
    def mixed(x):  # 曲がりの向きが混じったか(反時計回りの曲率が出たか)
        return float(MT.MP.curv2(join_ctrl_m(x, j), 300)[1].max()) > 0.0

    if len(best) == 4:  # 5 次(既定): 差分進化で全体から探し直す(4 秒)。Nelder-Mead だけでは局所解に止まり、環境で解が変わった
        # (費用 1.681・最小 R 60.11・全長 521.811 など)。これなら乱数の種によらず 1.482・67.66・520.380 に着く(2026-12-26)
        from scipy.optimize import differential_evolution

        H = float(np.linalg.norm(j[4] - j[0]))
        de = differential_evolution(cost, [(0.005 * H, 0.9 * H)] * 4, seed=0, popsize=15, maxiter=250, tol=1e-10, polish=False, init="sobol").x
        best = min(best, de, key=cost)
    if mixed(best) or (not HEAD_K and cost(best) > 1e3):  # 曲がりの向きが混じった: 差分進化で探し直す(つなぎの端の距離に比べた範囲は MT.fit_join と同じ)
        from scipy.optimize import differential_evolution

        S, E = j[0], j[4]
        H = float(np.linalg.norm(E - S))
        bounds = [(0.02 * H, 0.6 * H)] * 4 + [(-0.8 * H, 0.8 * H)] * (2 * (JOIN_DEG - 5))
        best = differential_evolution(cost, bounds, seed=0, popsize=30, maxiter=1500, tol=1e-10, polish=True, init="sobol",
                                      x0=np.clip(best, [b[0] for b in bounds], [b[1] for b in bounds])).x
        for _ in range(3):
            best = minimize(cost, best, method="Nelder-Mead", options=dict(maxiter=40000, xatol=1e-8, fatol=1e-12)).x
    return best


def construct(M, T0, Mp, nrm):
    """MT.construct を、ベルの円を a103 の円(M の列)にして呼ぶ(make_centerline.geometry をその間だけ差し替える)。"""
    real = sys.modules.get("make_centerline")
    sys.modules["make_centerline"] = types.SimpleNamespace(geometry=lambda: {"c": (0.0, 0.0), "ri": 1.0})
    try:
        return MT.construct(M, T0, Mp, nrm, FOLLOW_X, THICK_X, OFFSET_OUT)
    finally:
        if real is None:
            del sys.modules["make_centerline"]
        else:
            sys.modules["make_centerline"] = real


def rim_point(P, rim, ax, r):
    """点 P に最も近い、ベルの縁(中心 rim・軸 ax・半径 r の円)の点。"""
    ax = ax / np.linalg.norm(ax)
    q = P - rim
    q_in = q - (q @ ax) * ax
    return rim + r * q_in / np.linalg.norm(q_in)


def rim_dist(P, rim, ax, r):
    """点 P と、ベルの縁の近接点との距離。"""
    return float(np.linalg.norm(P - rim_point(P, rim, ax, r)))


def main():
    from build123d import Edge, Vector, Wire, export_brep

    src = json.loads((OUT / "mouthpipe202611.json").read_text())
    bc = json.loads((OUT / "bell_circle_a103.json").read_text())
    T0 = np.array(bc["target"])
    Mp = np.array(src["Mp"]) + (T0 - np.array(src["T0"]))
    nrm = np.array(src["nrm"])
    if TILT_X:  # X 軸(T0 を通る)まわりに平面を回す: 法線と入口 M を回す(太い端の直線 ±X は平面に残る)
        a = math.radians(TILT_X)
        Rx = np.array([[1.0, 0.0, 0.0], [0.0, math.cos(a), -math.sin(a)], [0.0, math.sin(a), math.cos(a)]])
        nrm, Mp = Rx @ nrm, T0 + Rx @ (Mp - T0)
        print(f"mouthpipe plane tilted {TILT_X:+g} deg about X through T0: normal {np.round(nrm, 5).tolist()}")
    # construct() はベルの円を make_centerline.geometry() と M から作る。a103 の円(中心 c3、軸 a3・b3)をそのまま渡す
    a3, b3, c3 = (np.array(bc[k]) for k in ("a3", "b3", "c3"))
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = a3, b3, np.cross(a3, b3) / np.linalg.norm(np.cross(a3, b3)), c3
    c = construct(M, T0, Mp, nrm)
    # 入口側の直線: 長さ L_in(model202611 と同じ)、接点 φ を動かして |M − R(M)| を model202611 と同じに
    from build123d import import_brep
    from scipy.optimize import brentq

    import bell03_surface as BS

    to3_ = lambda q: T0 + q[0] * c["e1"] + q[1] * c["e2"]  # noqa: E731
    L_in = import_brep(str(OUT / "mouthpipe202611_centerline.brep")).edges()[-1].length
    r0 = src["rim"]
    d0 = rim_dist(np.array(src["Mp"]), np.array(r0["rim"]), np.array(r0["ax"]), r0["rim_r"])
    Ma = np.array(bc["M"])
    cl = BS.centerline()
    p0, t0 = cl.position_at(0), cl.tangent_at(0)
    rim = Ma[:3, :3] @ np.array([p0.X, p0.Y, p0.Z]) + Ma[:3, 3]
    ax = Ma[:3, :3] @ np.array([t0.X, t0.Y, t0.Z])
    oe, sg = c["oe"], c["sgn"]
    entry_of = lambda f: to3_(oe.pos(f)[0] - sg * L_in * oe.tan(f)[0])  # noqa: E731
    gap = lambda f: rim_dist(entry_of(f), rim, ax, r0["rim_r"]) - d0  # noqa: E731
    fs = c["ft"] + np.linspace(-0.6, 0.6, 1201)
    v = np.array([gap(f) for f in fs])
    ks = np.where(np.sign(v[:-1]) != np.sign(v[1:]))[0]
    if not len(ks):
        raise ValueError(f"no entry angle gives |M - R| = {d0:.3f} (range {v.min():.3f}..{v.max():.3f} from it)")
    k = min(ks, key=lambda k: abs(fs[k] - c["ft"]))
    f_new = brentq(gap, fs[k], fs[k + 1], xtol=1e-14)
    Mp_old, Mp = Mp, entry_of(f_new)
    c = construct(M, T0, Mp, nrm)
    print(f"entry straight {L_in:.3f} (model202611); |M - R| model202611 {d0:.3f} -> a103 {rim_dist(Mp, rim, ax, r0['rim_r']):.3f}; "
          f"entry M {np.round(Mp_old, 3).tolist()} -> {np.round(Mp, 3).tolist()}; tangent point moved {math.degrees(f_new - fs[600]):+.3f} deg on the offset curve")
    to3 = lambda q: T0 + np.asarray(q)[..., 0, None] * c["e1"] + np.asarray(q)[..., 1, None] * c["e2"]  # noqa: E731
    t3 = lambda t: t[0] * c["e1"] + t[1] * c["e2"]  # noqa: E731
    g = MT.guide(c, T0)
    thA, thB, A2, B2, cpt = g["thA"], g["thB"], g["A2"], g["B2"], g["cpt"]
    if GUIDE:
        cp1 = MT.join_ctrl(MT.fit_join("a103_join_lo", *g["j1"]), *g["j1"])  # model202611 のキャッシュ(join_lo・join_hi)を上書きしない名前
        cp2 = MT.join_ctrl(MT.fit_join("a103_join_hi", *g["j2"]), *g["j2"])
    else:
        j = (c["S2"], np.array([-1.0, 0.0]), np.array([0.0, 1.0]), 0.0, c["E2"], c["de"], c["ne"], c["kap"])
        v_lo, v_hi = 0.0, float(c["oe"].pos(np.linspace(c["fe"], c["ft"], 2001))[:, 1].max())  # 芯線の v の最小(太い端の直線)と最大(沿う区間)
        to_xy = lambda B: np.c_[T0[0] + B[:, 0] * c["e1"][0] + B[:, 1] * c["e2"][0], T0[1] + B[:, 0] * c["e1"][1] + B[:, 1] * c["e2"][1]]  # noqa: E731
        cp1 = cp2 = join_ctrl_m(fit_join_xmin(j, X_MIN - T0[0], None if FREE else 0.5 * (v_lo + v_hi) + V_MID_SHIFT,
                                                None if FREE or NO_KEEP else to_xy), j)
        Q = to_xy(MT.MP.bez(cp1, np.linspace(0, 1, 4001)))
        for (px, py), dmin in ([] if NO_KEEP or FREE else KEEP_CLEAR):
            k = int(np.argmin(np.hypot(Q[:, 0] - px, Q[:, 1] - py)))
            print(f"seen from Z: centerline to ({px:g}, {py:g}) {np.hypot(Q[k, 0] - px, Q[k, 1] - py):.3f} (limit {dmin:g}) at {np.round(Q[k], 2).tolist()}")
    oe = c["oe"]
    fseg = np.linspace(c["fe"], c["ft"], max(40, int(abs(c["ft"] - c["fe"]) * 140 / (2 * math.pi) * 20)))
    Q = to3(oe.pos(fseg))
    tq = oe.tan(fseg) * (-c["sgn"])
    edges = [Edge.make_line(Vector(*T0), Vector(*to3(c["S2"]))), Edge.make_bezier(*[Vector(*q) for q in to3(cp1)])]
    if GUIDE:
        edges += [Edge.make_three_point_arc(Vector(*to3(A2)), Vector(*to3(cpt(0.5 * (thA + thB)))), Vector(*to3(B2))),
                  Edge.make_bezier(*[Vector(*q) for q in to3(cp2)])]
    edges += [Edge.make_spline([Vector(*q) for q in Q], tangents=[Vector(*t3(tq[0])), Vector(*t3(tq[-1]))], scale=False),
              Edge.make_line(Vector(*Q[-1]), Vector(*Mp))]
    w = Wire(edges)
    if not GUIDE:
        B = to3(MT.MP.bez(cp1, np.linspace(0, 1, 2001)))
        i = int(np.argmin(B[:, 0]))
        ys = np.array([tuple(w.position_at(t)) for t in np.linspace(0, 1, 4001)])[:, 1]
        print(f"left-most point of the join {np.round(B[i], 2).tolist()}; centerline y {ys.min():.2f} .. {ys.max():.2f}, middle {0.5 * (ys.min() + ys.max()):.2f}")
    old = import_brep(str(OUT / "mouthpipe202611_centerline.brep")).edges()[-1]
    for nm, e in (("model202611", old), ("a103", edges[-1])):
        t = e.tangent_at(1)
        print(f"entry straight direction ({nm}): XY {math.degrees(math.atan2(t.Y, t.X)):.2f} deg from +X, Z slope {math.degrees(math.asin(t.Z)):.2f} deg")
    for nm, cp in (("join 1", cp1), ("join 2", cp2))[: 2 if GUIDE else 1]:
        _, kj = MT.MP.curv2(cp)
        print(f"{nm}: min R {1 / np.abs(kj).max():.2f}, {'one sign (cw)' if (kj <= 1e-6).all() else 'MIXED SIGN'} "
              f"(largest ccw curvature {kj.max():.2e} at {np.argmax(kj) / (len(kj) - 1):.3f} of the join); "
              f"curvature peaks {int(((kj[1:-1] < kj[:-2]) & (kj[1:-1] < kj[2:])).sum())} (cw is negative); "
              f"middle (0.3..0.7) curvature min {np.abs(kj)[int(0.3 * len(kj)):int(0.7 * len(kj))].min():.4f} vs max {np.abs(kj).max():.4f}")
    print(f"offset {OFFSET_OUT:g} of the a103 bell inner circle: follows x {MT.FOLLOW_X_END:g} {to3(c['E2']).round(2).tolist()} -> "
          f"tangent {to3(c['Pt']).round(2).tolist()}, R {1 / oe.kappa(c['fe'])[0]:.2f} .. {1 / oe.kappa(c['ft'])[0]:.2f}")
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.BRepLProp import BRepLProp_CLProps

    ks = []
    for e in edges:
        cv = BRepAdaptor_Curve(e.wrapped)
        for u in np.linspace(cv.FirstParameter(), cv.LastParameter(), 200):
            ks.append(BRepLProp_CLProps(cv, u, 2, 1e-9).Curvature())
    ks = np.array(ks)
    dk = np.sign(np.diff(ks[np.abs(np.diff(ks, append=ks[-1])) > 1e-7]))
    print("curvature: per edge max " + ", ".join(f"{ks[i * 200:(i + 1) * 200].max():.4f}" for i in range(len(edges)))
          + f"; curvature extrema {int((dk[1:] != dk[:-1]).sum())}")
    print("centerline: " + " + ".join(f"{e.length:.3f}" for e in edges) + f" = {w.length:.3f} (model202611 {src['length']:.3f})")
    export_brep(w, OUT_BREP or str(OUT / "mouthpipe_a103_centerline.brep"))
    # 補助線(2026-12-14 ユーザー指示で表示): 入口 M とベルの縁の近接点 R を結ぶ直線
    R = rim_point(Mp, rim, ax, r0["rim_r"])
    (OUT / "mouthpipe_a103.json").write_text(json.dumps(dict(M=Mp.tolist(), R=R.tolist()), indent=1))


if __name__ == "__main__":
    main()
