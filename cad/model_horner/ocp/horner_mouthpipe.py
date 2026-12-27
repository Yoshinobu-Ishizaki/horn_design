"""model_horner の吹込管(2026-12-20 ユーザー指示「吹込み管を配置。a103 の吹込み管をベルと一緒に回転させて角度 30 度にした状態とする。
後で主管側の直線の方向を変更する」)。

model_a103 の吹込管の芯線(output/model_a103/mouthpipe_a103_centerline.brep、a103 の tools/mouthpipe_a103_curve.py の出力)を、
a103 のベルの置き方(Z 軸まわり 5°)から horner のベルの置き方(30°)へ移す剛体変換 T = M_horner · M_a103⁻¹ で動かす
(ベルの曲げ内側の円の中心 (10, −35)・高さ 48.5・傾きは両モデルで同じなので、T はベルのリム中心の軸まわりの 25° の回転)。
管は model202611 の mouthpipe_try.mouthpipe_tube(シャンク + log 型の内径、板厚)で掃引する(a103 と同じ)。
"""

from __future__ import annotations

from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
import sys  # noqa: E402

if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import m202611  # noqa: E402  202611 のフォルダを import のパスの後ろに足したままにする(_tube のキャッシュの判定で引けるように)
A103_ROT_Z = 5.0  # model_a103 の valve_layout.BELL_ROT_Z
SRC = ROOT / "output/model_a103/mouthpipe_a103_centerline.brep"
if not SRC.exists():  # output/ は git 管理外。clone した直後は a103 のスクリプトから作る(2026-12-26)
    import runpy

    runpy.run_path(str(ROOT / "cad/model_a103/tools/make_mouthpipe.py"))["ensure"]()
# 太い端の直線を主管抜差の中管 2 の軸に一致させる(2026-12-20 ユーザー指示「吹込管の太い端の直線を主管抜差の中管 2 に向ける。直線部は伸ばして
# 端面から 1mm に」「軸がぴったり一致するか確認すること」): 直線は中管 2 の −X の端面から GAP 離れた軸上の点から −X へ STRAIGHT。
# 続く 5 次ベジェは、入口側の制御点 3 つ(P3〜P5、a103 から移したもの)はそのまま、直線側の 3 つを J, J − a·X, J − 2a·X(両端 G2)。
# STRAIGHT と a はベジェの K2 最小(scratch mp_axis.py)。主管のピッチ 72 のとき 59.955・48.517(K2 2.849)、60 にして(同日)選び直した
GAP = 1.0
STRAIGHT, CTRL_A = 65.9797, 43.0430  # FOLLOW_Y = None のときだけ使う
# Y > 0 をベルの内円に沿わせる(2026-12-20 ユーザー指示「Y>0 の領域で、もう少しその形がベル内円に沿うように」「中管側の直線の長さを長くして
# −X 側に伸ばしても良い」「face12 の範囲を −X 側に伸ばすのも良い」「試しに y=30 まで沿わせる」): 沿う区間(a103 と同じく、ベルの内側の円を
# 吹込管平面へ投影して外側へ FOLLOW_OFF ずらした曲線。a103 から移した区間はこの曲線に 0.02 で乗る)を、y = FOLLOW_Y まで −X 側の下へ伸ばす。
# 太い端の直線(中管 2 の軸上)を JOIN[0] に伸ばし、その端から沿う区間の始まりまで 5 次ベジェで G2 につなぐ(両端の曲率: 直線 0、沿う区間の曲率)。
# JOIN = (直線の長さ, a1, a2, b1, b2)、つなぎの K2 最小(scratch mp_follow2.py)
FOLLOW_OFF = 6.0
FOLLOW_Y = 30.0
# ベルとの間隔を 1.4 以上に(2026-12-20 ユーザー指示「その部分ちょっとベルに接触しそう。1.4 以上は間隔を空けたい」→ 案 1「沿う区間のずらし量を場所で変える」):
# 表面の点の概算で沿う区間の隙間は y 30: 0.56、48: 0.65、64: 0.79、79: 1.12、90: 1.28、100: 1.49(吹込管の外半径 6.1〜6.4 がずらし量 6 より大きい)。
# (足す量, 戻し終える長さの割合)。負 = 円の中心の側へ(ベルから離れる。外側へ 1 ずらすと隙間は約 0.5 減った)。None = 足さない。
# a103 から移した平面のとき −2.4・0.9 で沿う区間の隙間(概算)は最小 1.46(始まり)、−2.0: 1.27、−1.8: 1.18。
# 中管 2 の軸を含む平面(PLANE_FROM_AXIS)にして選び直した: 足さないと 0.68、−2.0: 1.42、−2.2: 1.52(どれも始まりで最小)。
# 戻し終える割合 0.9 / 0.6 / 0.45 で最小は同じ 1.52 → 0.6(u 0.25 で 2.08)。
# −2.2 では、つなぎが沿う区間の始まりの近くで隙間の下限に当たり、終わりの直前で曲率が 0.03 へ跳ねたので −3.0 に(始まりの隙間 1.85、つなぎの曲率がほぼ一定)
# 2026-12-21 ユーザー指示「吹込管とベルの最小の間隔を 1.4 に」(−3.0 では最小 1.81、つなぎの終わりの近く): −2.0 で沿う区間の最小 1.419、つなぎ(下の JOIN7)を
# 隙間 ≥ 1.4 で解き直して 1.39。−1.8 では沿う区間が 1.324 に下がる。前は (−3.0, 0.6)
FOLLOW_EXTRA = (-2.0, 0.6)
# 吹込管平面を、主管抜差の中管 2 の軸を含み、入口の直線(a103 から移したもの)に最も合う平面にする(2026-12-20 ユーザー指示「吹込管の曲げは平面から
# 逸脱してはならない。強い制約」→ 案 1)。a103 から移した平面とは 1.355° 違い、中管 2 の軸(太い端の直線)はそれまで平面から 3.435 下にあった。
# 入口の直線はこの平面へ投影する(両端が 0.755・0.769 動く)。ベル内円もこの平面へ投影してずらす。
PLANE_FROM_AXIS = True
# 投影した入口の直線の始まりは、ずらした曲線から平面の中で 0.422 外れる(接線の角度の差は 0.061°)。沿う区間の終わりの側で
# ずらし量を FOLLOW_END[0] 足して入口の直線の始まりへ合わせる(長さの割合 FOLLOW_END[1] から終わりまで 7 次 smootherstep で 0 → 1)
FOLLOW_END = (0.422, 0.9)
JOIN = (128.8236, 22.9428, 57.7149, 10.2678, 42.0565)  # 2026-12-20 ユーザー指示「face8 部(このつなぎ)の芯線を、曲率を上げて 12mm 稼ぐ」: 長さ 126.959 → 138.939(+11.980)で K2 最小(scratch mp_gain2.py)、K2 2.028 → 2.251、最小曲げ半径 55.61 → 37.19(7 次でも K2 2.242・40.56 で差は小さいので 5 次のまま)。前は (128.8236, 7.7914, 46.1569, 9.9987, 39.4944)。 FOLLOW_Y 30: つなぎの K2 2.028。直線は中管 2 を +4 ずらしたとき(同日)に 124.8236 → 128.8236(つなぎは同じ形)

# つなぎを 7 次ベジェにする(2026-12-20 ユーザー指示「ちょっと V 字っぽくなっているので K2 で最適化して曲率が一定っぽくできるとなお良い」→ お勧めで):
# 直線の長さも動かし(直線 + つなぎ = 267.75 のまま、全長は変わらない)、K2 最小。制限なしだと直線の終わりで曲率が 0.1 mm で立ち上がる(実質の段差)ので、
# 直線側の最初の制御点の間隔 a を 15 以上にした(scratch mp_gain4.py): K2 2.125、最小曲げ半径 45.10、立ち上がり(最大の 8 割まで)7.8 mm、
# 曲率は 0.02 前後でほぼ一定のあとベル側で緩む。直線 128.824 → 145.581、つなぎ 138.939 → 122.174。
# JOIN7 = (直線の長さ, a, a2, b, b2, P3, P4): P1 = S + a·d、P2 = S + (a + a2)·d、P5 = E − (b + b2)·de + h·ne(h = ke·7·b²/6)、P6 = E − b·de。None なら JOIN(5 次)
# 2026-12-20 ユーザー指示「吹込管とベルの間隔 1.4 以上」「曲げは平面から逸脱してはならない」→ 平面の中で作り直した(scratch mp_plane_join3.py):
# P3・P4 は平面の中、ベルとの隙間(表面の点の概算、外半径込み)≥ 1.5、最小曲げ半径 ≥ 35、a ≥ 15・b ≥ 15 で K2 最小。直線を 130・145・160 で比べ
# (K2 2.06・2.17・2.45、吹込管 590・596・607)、ユーザー指示「1 で」= 直線 130 の緩い曲げ: つなぎ 123.622、K2 2.038、最小曲げ半径 55.56、隙間 1.85、
# 曲率 0.015〜0.018 でほぼ一定。足りない長さは主管抜差を +X へ 9.25 動かして稼ぐ(slides.X_SHIFT)ので、直線はその分長く(つなぎの位置は同じ)。
# 前は (145.5806, 15.0, 43.9957, 0.5, 0.5, (-136.9909, -4.3238, 77.7901), (-136.246, -5.0334, 77.8823))(a103 から移した平面)
# 2026-12-21: FOLLOW_EXTRA −2.0 で、隙間 ≥ 1.4・最小 R ≥ 35・a ≥ 15・b ≥ 5 で K2 最小に解き直した(scratch mp_plane_join4.py): つなぎ 123.333、K2 2.049、
# 最小曲げ半径 35.21、隙間 1.39、吹込管 599.600(前 599.590、+0.010)。前は (130.0 + 9.25, 15.0, 68.9074, 15.0, 17.1846, (-114.7823, 38.8017, 74.0508), (-119.3997, -36.2463, 79.5367))
JOIN7 = (130.0 + 9.25, 15.0, 65.3593, 5.0, 34.394, (-119.3453, 38.5464, 74.0694), (-112.9111, -34.6719, 79.4217))


def plane():
    """吹込管平面 (点, 単位法線)。PLANE_FROM_AXIS なら中管 2 の軸を含み入口の直線に最も合う平面、でなければ a103 から移した芯線の平面。"""
    import numpy as np
    from build123d import Wire, import_brep

    w = import_brep(str(SRC))
    w = _location(transform()) * Wire(w.edges())
    if not PLANE_FROM_AXIS:
        P = np.array([tuple(w.position_at(t)) for t in np.linspace(0, 1, 400)])
        cen = P.mean(0)
        return cen, np.linalg.svd(P - cen, full_matrices=False)[2][2]
    e0, ax = (np.array(v) for v in main2_end())
    t0 = e0 - GAP * ax
    es = w.edges()
    m0, m1 = (np.array(tuple(es[3].position_at(t))) for t in (0, 1))
    u = np.cross(ax, [0.0, 0.0, 1.0])
    u /= np.linalg.norm(u)
    v = np.cross(ax, u)
    D = np.array([[(m - t0) @ u, (m - t0) @ v] for m in np.linspace(m0, m1, 50)])
    c = np.linalg.eigh(D.T @ D)[1][:, 0]
    n = c[0] * u + c[1] * v
    return t0, n * np.sign(n[2])


def project(p, pl=None):
    """点(または点の列)を吹込管平面へ投影する。"""
    import numpy as np

    cen, n = pl if pl is not None else plane()
    p = np.asarray(p, dtype=float)
    return p - np.multiply.outer((p - cen) @ n, n)


def entry_line(w, pl=None):
    """入口の直線(a103 から移したもの)の両端を平面へ投影した (始まり, 終わり)。"""
    import numpy as np

    es = w.edges()
    return tuple(project(np.array(tuple(es[3].position_at(t))), pl) for t in (0, 1))


def transform():
    """a103 → horner の 4×4 行列。"""
    import numpy as np

    import body_layout as BL

    return BL.bell_matrix() @ np.linalg.inv(BL.bell_matrix(A103_ROT_Z))


def _location(T):
    from build123d import Location
    from OCP.gp import gp_Trsf

    t = gp_Trsf()
    t.SetValues(*[float(T[i, j]) for i in range(3) for j in range(4)])
    return Location(t)


def main2_end():
    """主管抜差の中管 2 の −X の端面の中心と軸の向き(+X)。"""
    import bow_plane as BPL
    import slides as SL

    (_, y2), _, _ = SL.SLIDES["main_slide"]
    return (SL.open_x("main_slide", 2), y2, BPL.A * y2 + BPL.B), (1.0, 0.0, 0.0)


def follow_curve(n=20000):
    """ベルの内側の円を吹込管平面(a103 から移した芯線の平面)へ投影し、外側へ FOLLOW_OFF ずらした閉じた曲線の点 (n, 3) と平面の法線。"""
    import numpy as np
    from build123d import Wire, import_brep

    import body_layout as BL  # bell03/tools を import のパスに足す
    from make_centerline import RI, geometry

    M = BL.bell_matrix()
    R3, T3 = M[:3, :3], M[:3, 3]
    c = np.array(geometry(rot_z=BL.BELL_ROT_Z)["c"])
    c3, a3, b3 = R3 @ np.r_[c, 0.0] + T3, R3 @ np.array([RI, 0.0, 0.0]), R3 @ np.array([0.0, RI, 0.0])
    w = import_brep(str(SRC))
    w = _location(transform()) * Wire(w.edges())
    cen, nrm = plane()
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    E = c3 + np.cos(th)[:, None] * a3 + np.sin(th)[:, None] * b3
    E = E - ((E - cen) @ nrm)[:, None] * nrm
    d = np.gradient(E, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    out = np.cross(d, nrm)
    out *= np.sign(((E - E.mean(0)) * out).sum(1))[:, None]
    return E + FOLLOW_OFF * out, w


def follow_section(y_s):
    """沿う区間の点(進む向き: y = y_s の左の枝の点 → a103 から移した沿う区間の終わり)と、a103 から移した芯線。"""
    import numpy as np

    O, w = follow_curve()
    es = w.edges()
    b0, b1 = (np.array(tuple(es[2].position_at(t))) for t in (0, 1))
    i0, i1 = (int(np.argmin(np.linalg.norm(O - b, axis=1))) for b in (b0, b1))
    N = len(O)
    step = 1 if ((i1 - i0) % N) < N / 2 else -1
    k = i0
    while O[(k - step) % N, 1] >= y_s:
        k = (k - step) % N
    idx = [k]
    while idx[-1] != i1:
        idx.append((idx[-1] + step) % N)
    F = O[idx]
    if FOLLOW_EXTRA:
        # ずらし量を始めの側で FOLLOW_EXTRA[0] 増やし、沿う区間の長さの割合 FOLLOW_EXTRA[1] までに 7 次 smootherstep で 0 へ戻す(終わりは入口の直線の始まりのまま)
        dlt, u1 = FOLLOW_EXTRA
        c0 = O.mean(0)
        nrm = np.linalg.svd(O - c0, full_matrices=False)[2][2]
        d = np.gradient(F, axis=0)
        d /= np.linalg.norm(d, axis=1)[:, None]
        out = np.cross(d, nrm)
        out *= np.sign(((F - c0) * out).sum(1))[:, None]
        u = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(F, axis=0), axis=1))]
        t = np.clip(u / u[-1] / u1, 0.0, 1.0)
        g = 1.0 - t**4 * (35 - 84 * t + 70 * t**2 - 20 * t**3)
        F = F + (dlt * g)[:, None] * out
    if FOLLOW_END and PLANE_FROM_AXIS:
        de_, u2 = FOLLOW_END
        c0 = O.mean(0)
        nrm = np.linalg.svd(O - c0, full_matrices=False)[2][2]
        d = np.gradient(F, axis=0)
        d /= np.linalg.norm(d, axis=1)[:, None]
        out = np.cross(d, nrm)
        out *= np.sign(((F - c0) * out).sum(1))[:, None]
        u = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(F, axis=0), axis=1))]
        t = np.clip((u / u[-1] - u2) / (1.0 - u2), 0.0, 1.0)
        g = t**4 * (35 - 84 * t + 70 * t**2 - 20 * t**3)
        F = F + (de_ * g)[:, None] * out
    return F, w


def start_frame(F):
    """沿う区間の始まりの (向き, 曲率, 曲がる向きの単位ベクトル)。"""
    import numpy as np

    d = F[1] - F[0]
    d /= np.linalg.norm(d)
    p0, p1, p2 = F[0], F[20], F[40]
    a, b = p1 - p0, p2 - p1
    cr = np.cross(a, b)
    k = 2 * np.linalg.norm(cr) / (np.linalg.norm(a) * np.linalg.norm(b) * np.linalg.norm(p2 - p0))
    return d, k, np.cross(cr / np.linalg.norm(cr), d)


def join_ctrl7(x, t0, ax, E, de, ke, ne):
    """太い端の直線の端 S から沿う区間の始まり E への 7 次ベジェの制御点(両端 G2)。x = JOIN7。"""
    import numpy as np

    ls, a, a2, b, b2, p3, p4 = x
    S, ds = t0 - ls * ax, -ax
    h = ke * 7 * b * b / 6
    return np.array([S, S + a * ds, S + (a + a2) * ds, np.array(p3), np.array(p4), E - (b + b2) * de + h * ne, E - b * de, E])


def join_ctrl(x, t0, ax, E, de, ke, ne):
    """太い端の直線の端 S から沿う区間の始まり E への 5 次ベジェの制御点(両端 G2)。"""
    import numpy as np

    ls, a1, a2, b1, b2 = x
    S, ds = t0 - ls * ax, -ax
    h1 = ke * 5 * b1 * b1 / 4
    return np.array([S, S + a1 * ds, S + (a1 + a2) * ds, E - (b1 + b2) * de + h1 * ne, E - b1 * de, E])


def centerline():
    """吹込管の芯線(horner の位置、太い端 → 入口)。a103 の芯線を移したものの、太い端の直線とその先のベジェを中管 2 の軸に合わせて作り直す。"""
    import numpy as np
    from build123d import Bezier, Line, Wire, import_brep
    from OCP.BRepAdaptor import BRepAdaptor_Curve

    if FOLLOW_Y is not None:
        from build123d import Spline

        F, w = follow_section(FOLLOW_Y)
        es = w.edges()
        e0, ax = (np.array(v) for v in main2_end())
        t0 = e0 - GAP * ax
        de, ke, ne = start_frame(F)
        Q = join_ctrl7(JOIN7, t0, ax, F[0], de, ke, ne) if JOIN7 else join_ctrl(JOIN, t0, ax, F[0], de, ke, ne)
        T = lambda v: tuple(float(x) for x in v)  # noqa: E731
        sub = F[:: max(1, len(F) // 80)]
        q0, q1 = entry_line(w)
        sub = np.vstack([sub[:-1] if np.linalg.norm(sub[-1] - F[-1]) < 0.5 else sub, q0])  # 終わりは入口の直線の始まりに合わせる(曲線の点とは少しずれる)
        d_end = (q1 - q0) / np.linalg.norm(q1 - q0)
        fol = Spline(*[T(q) for q in sub], tangents=(T(de), T(d_end)))
        return Wire([Line(T(t0), T(Q[0])), Bezier(*[T(q) for q in Q]), fol, Line(T(q0), T(q1)) if PLANE_FROM_AXIS else es[3]])
    w = import_brep(str(SRC))
    w = _location(transform()) * (Wire(w.edges()) if not isinstance(w, Wire) else w)
    es = w.edges()
    c = BRepAdaptor_Curve(es[1].wrapped).Bezier()
    P = [np.array([c.Pole(i).X(), c.Pole(i).Y(), c.Pole(i).Z()]) for i in range(1, c.NbPoles() + 1)]
    e0, ax = (np.array(v) for v in main2_end())
    t0 = e0 - GAP * ax  # 太い端
    j = t0 - STRAIGHT * ax
    T = lambda v: tuple(float(x) for x in v)  # noqa: E731
    bz = Bezier(*[T(q) for q in (j, j - CTRL_A * ax, j - 2 * CTRL_A * ax, P[3], P[4], P[5])])
    return Wire([Line(T(t0), T(j)), bz, *es[2:]])


def _tube():
    """model202611 の mouthpipe_try.mouthpipe_tube で掃引(202611 のモジュールは m202611.borrowed で借りる)。"""
    with m202611.borrowed():
        import mouthpipe_try as MT

        return MT.mouthpipe_tube(centerline())


def parts():
    """[(名前, 形)]: 吹込管の芯線と管。"""
    import numpy as np
    from shape_cache import cached

    key = [SRC.stat().st_mtime_ns, np.round(transform(), 9).tolist(), GAP, STRAIGHT, CTRL_A, list(main2_end()[0]), FOLLOW_OFF, FOLLOW_Y, FOLLOW_EXTRA, PLANE_FROM_AXIS, FOLLOW_END, JOIN, JOIN7]
    return [("mouthpipe_centerline", centerline()), ("mouthpipe_wall", cached("horner_mouthpipe_wall", key, __file__, _tube))]
