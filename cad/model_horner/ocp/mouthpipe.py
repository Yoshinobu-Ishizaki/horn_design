"""model_horner の吹込管(2026-12-20 ユーザー指示「吹込み管を配置。a103 の吹込み管をベルと一緒に回転させて角度 30 度にした状態とする。
後で主管側の直線の方向を変更する」)。

model_a103 の吹込管の芯線(output/model_a103/mouthpipe_a103_centerline.brep、a103 の tools/mouthpipe_a103_curve.py の出力)を、
a103 のベルの置き方(Z 軸まわり 5°)から horner のベルの置き方(30°)へ移す剛体変換 T = M_horner · M_a103⁻¹ で動かす
(ベルの曲げ内側の円の中心 (10, −35)・高さ 48.5・傾きは両モデルで同じなので、T はベルのリム中心の軸まわりの 25° の回転)。
管は model202611 の mouthpipe_try.mouthpipe_tube(シャンク + log 型の内径、板厚)で掃引する(a103 と同じ)。
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
A103_ROT_Z = 5.0  # model_a103 の valve_layout.BELL_ROT_Z
SRC = ROOT / "output/model_a103/mouthpipe_a103_centerline.brep"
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
JOIN = (128.8236, 22.9428, 57.7149, 10.2678, 42.0565)  # 2026-12-20 ユーザー指示「face8 部(このつなぎ)の芯線を、曲率を上げて 12mm 稼ぐ」: 長さ 126.959 → 138.939(+11.980)で K2 最小(scratch mp_gain2.py)、K2 2.028 → 2.251、最小曲げ半径 55.61 → 37.19(7 次でも K2 2.242・40.56 で差は小さいので 5 次のまま)。前は (128.8236, 7.7914, 46.1569, 9.9987, 39.4944)。 FOLLOW_Y 30: つなぎの K2 2.028。直線は中管 2 を +4 ずらしたとき(同日)に 124.8236 → 128.8236(つなぎは同じ形)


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
    P = np.array([tuple(w.position_at(t)) for t in np.linspace(0, 1, 400)])
    cen = P.mean(0)
    nrm = np.linalg.svd(P - cen)[2][2]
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
    return O[idx], w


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
        Q = join_ctrl(JOIN, t0, ax, F[0], de, ke, ne)
        T = lambda v: tuple(float(x) for x in v)  # noqa: E731
        sub = F[:: max(1, len(F) // 80)]
        sub = np.vstack([sub[:-1] if np.linalg.norm(sub[-1] - F[-1]) < 0.5 else sub, np.array(tuple(es[3].position_at(0)))])  # 終わりは入口の直線の始まりに合わせる(曲線の点とは 0.02 ずれる)
        d_end = np.array(tuple(es[3].tangent_at(0)))
        fol = Spline(*[T(q) for q in sub], tangents=(T(de), T(d_end)))
        return Wire([Line(T(t0), T(Q[0])), Bezier(*[T(q) for q in Q]), fol, es[3]])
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
    """model202611 の mouthpipe_try.mouthpipe_tube で掃引(202611 のモジュールは掃引の間だけ import のパスに入れ、horner の同じ名前のモジュールと混ぜない)。"""
    saved_path, saved_mods = list(sys.path), set(sys.modules)
    try:
        sys.path.insert(0, str(ROOT / "cad/model202611"))
        import model_paths

        model_paths.add()
        import mouthpipe_try as MT

        return MT.mouthpipe_tube(centerline())
    finally:
        sys.path[:] = saved_path
        for k in set(sys.modules) - saved_mods:
            del sys.modules[k]


def parts():
    """[(名前, 形)]: 吹込管の芯線と管。"""
    import numpy as np
    from shape_cache import cached

    key = [SRC.stat().st_mtime_ns, np.round(transform(), 9).tolist(), GAP, STRAIGHT, CTRL_A, list(main2_end()[0]), FOLLOW_OFF, FOLLOW_Y, JOIN]
    return [("mouthpipe_centerline", centerline()), ("mouthpipe_wall", cached("horner_mouthpipe_wall", key, __file__, _tube))]
