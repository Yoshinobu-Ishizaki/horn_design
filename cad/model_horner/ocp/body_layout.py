"""model_horner の管体組立(body、2026-12-20 開始)。

ベル(bell03: ベル + 1番管)の置き方:
- Z 軸まわりの回転 BELL_ROT_Z = 30°(リム中心まわり、設計の座標から。+Z から見て反時計回り)。README の方針 3。
  model202611 は 15°(make_centerline.ASSEMBLY_ROT_Z)、model_a103 は 5°。
- 曲げ内側の円(直径 275)の中心は、一旦 model_a103 と同じ (10, −35, 48.5)(a103 の valve_layout: BELL_X, BELL_B, bell_place.BELL_C + BELL_DZ)。
- そのあと、ベル芯線の +Y の最高点の接線まわりに bell_place.TILT_DEG(4.5°)傾ける(model202611・a103 と同じ)。
- 1番管(2026-12-20 ユーザー指示で形を変えた): make_centerline.geometry と同じ作り方(渦巻き → 円弧 BRANCH_ARC_R → +X を向く直線)で、
  - ベルに沿う区間: 1番管の外面がベルの外面から BRANCH_GAP(3.4)内側を通る芯線(circle_rho)。ベルの芯線が直線から渦巻きに移る所の
    角度の点 A から始まる。ベルの細端(1番管の始め)から A までは、両端で G2 の、ほぼ 1 つの円弧の曲線(g2_connector)。
  - 直線は、ワールドの Y を第 4 の 1 階左上の管の先の「への字」の管(1番管補助管)の出口の Y(valve_layout.he_tube_path: 60.173。R 10 のときは 55.780)にそろえる(end_dy をそれから解く)。
  - 直線は「への字」の管の出口の端面(x = 31.412。R 10 のときは 42.019)まで。メンズールの終わり(⌀12 の先 D12_EXTRA)から先は ⌀12。
  - 直線のワールドの Z を第 4 の 1 階の Z(34)にそろえる。y = 0(DROP_START_Y)から x = −35(DROP_END_X、3 次元でまっすぐな直線の始め)
    までで、ワールドの −Z へ滑らかに下げる。下げ方は正規化 RMS 曲率 K2 を最小にした形(DROP_COEF、optimize_drop)。

    uv run python cad/model_horner/ocp/body_layout.py      # 植込とベルを出す
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (HERE, ROOT / "cad/valves/ocp", ROOT / "cad/bell03/tools", ROOT / "cad/bell03/ocp", ROOT / "src"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

BELL_ROT_Z = 30.0  # 方針 3(2026-12-20)
BELL_X, BELL_B = 10.0, -35.0  # 曲げ内側の円の中心の X・Y(model_a103 と同じ。2026-12-20 ユーザー指示「一旦 a103 と同様」)
BELL_DZ = 0.5  # 中心の Z = bell_place.BELL_C(48)+ BELL_DZ = 48.5(model_a103 と同じ)


def bell_matrix(rot_z=None):
    """ベル - 1番管の、設計の座標 → ワールドの 4×4 行列(model_a103 の valve_layout.bell_matrix と同じ作り方)。
    rot_z: Z 軸まわりの回転(度)。None = BELL_ROT_Z。model_a103 の 5° を与えると a103 のベルの置き方になる(吹込管の移し替えに使う)。
    1 回の表示で 90 回ほど呼ばれ、そのたびに bell03 の芯線の作図(make_centerline.geometry、0.14 秒)を解いていた(計 13 秒)ので、
    shape_cache.memo_value で覚える(依存はそのまま外側のキャッシュに伝わる。2026-12-21)。"""
    from functools import partial

    from shape_cache import memo_value

    return memo_value("horner_bell_matrix", [rot_z], __file__, partial(_bell_matrix, rot_z)).copy()


def _bell_matrix(rot_z):
    import numpy as np

    import bell_place as BP
    from make_centerline import geometry

    a = math.radians(BELL_ROT_Z if rot_z is None else rot_z)
    c = geometry()["c"]
    cx, cy = c[0] * math.cos(a) - c[1] * math.sin(a), c[0] * math.sin(a) + c[1] * math.cos(a)
    M = np.array([[math.cos(a), -math.sin(a), 0, BELL_X - cx], [math.sin(a), math.cos(a), 0, BELL_B - cy], [0, 0, 1, BP.BELL_C + BELL_DZ], [0, 0, 0, 1]])
    if BP.TILT_DEG:
        M, _, _ = BP.tilt_about_top_tangent(M, BP.TILT_DEG)
    return M


BRANCH_GAP = 3.4  # 1番管の外面とベルの外面の距離(ベルに沿う区間)。2026-12-20 ユーザー指示。それまでは「ベル内円(RI)から 1番管の外面まで」で、
# ベルの板厚の分だけ外面どうしは 3.0、ベル太端の近くでは 1.31 だった


def circle_rho(L):
    """ベルに沿う区間の芯線の半径(円板の中心から): ベルの外面(RI − 板厚)から BRANCH_GAP 内側を 1番管の外面(内径/2 + 板厚)が通る。"""
    import bell_place as BP
    from make_centerline import RI, _profile

    D, _ = _profile()
    return RI - BP.WALL - BRANCH_GAP - (D(L) / 2 + BP.WALL)


def _g2_connector():
    """ベルの細端(1番管の始め、L = TOTAL)から点 A までの G2 の曲線(設計の座標、平面)。2026-12-20 ユーザー指示「考え方を変えよう」:
    ベルに沿う区間(circle_rho)は、ベルの芯線が直線から渦巻きに移る所(q1)の角度 φ_A の点 A で止め、そこからベルの細端側へは、
    両端の位置・向き・曲率がそろい、ほぼ 1 つの円弧になる曲線でつなぐ。
    曲率を弧長 s の 3 次式 κ(u) = κ0 + (κA − κ0)u + u(1 − u)(a + b·u)(u = s/S)にし、長さ S と a・b を、A の位置(2)と向き(1)から解く。
    戻り値: dict(L, rho(円板の中心からの距離), S, a, b, kappa)。"""
    import numpy as np
    from scipy.integrate import cumulative_trapezoid
    from scipy.optimize import fsolve

    import make_centerline as MC

    g = MC.geometry()
    c = np.array(g["c"])
    Lf, Pf, Tf = g["L_fine"], g["fine"], g["tan_fine"]
    i0 = int(np.searchsorted(Lf, MC.TOTAL))
    p0 = Pf[i0]
    th0 = math.atan2(Tf[i0][1], Tf[i0][0])
    k0 = float(np.gradient(np.unwrap(np.arctan2(Tf[:, 1], Tf[:, 0])), Lf)[i0 - 3])  # ベルの端の曲率(符号付き、時計回りは負)
    q = g["q1"]
    phi_a = math.atan2(q[1] - c[1], q[0] - c[0])

    def a_state(la):
        r = float(circle_rho(la))
        h = 1e-3
        dr = float((circle_rho(la + h) - circle_rho(la - h)) / (2 * h))
        er, ep = np.array([math.cos(phi_a), math.sin(phi_a)]), np.array([-math.sin(phi_a), math.cos(phi_a)])
        t = dr * er - math.sqrt(1 - dr**2) * ep
        return c + r * er, math.atan2(t[1], t[0]), -1.0 / r

    def curve(S, a, b, n=4001):
        s = np.linspace(0.0, S, n)
        u = s / S
        k = k0 + (a_state(MC.TOTAL + S)[2] - k0) * u + u * (1 - u) * (a + b * u)
        th = th0 + cumulative_trapezoid(k, s, initial=0)
        P = p0 + np.column_stack([cumulative_trapezoid(np.cos(th), s, initial=0), cumulative_trapezoid(np.sin(th), s, initial=0)])
        return s, P, th, k

    def res(v):
        s, P, th, _ = curve(*v)
        pa, tha, _ = a_state(MC.TOTAL + v[0])
        return [P[-1, 0] - pa[0], P[-1, 1] - pa[1], 100 * ((th[-1] - tha + math.pi) % (2 * math.pi) - math.pi)]

    s0 = ((math.atan2(p0[1] - c[1], p0[0] - c[0]) - phi_a) % (2 * math.pi)) * 135.0
    S, a, b = fsolve(res, [s0, 0.0, 0.0], xtol=1e-12)
    s, P, _, k = curve(S, a, b)
    return dict(L=MC.TOTAL + s, rho=np.linalg.norm(P - c, axis=1), S=float(S), a=float(a), b=float(b), kappa=k)


def g2_connector():
    from shape_cache import memo_value

    return memo_value("horner_g2_connector", [BRANCH_GAP], __file__, _g2_connector)


def _ri_patched(orig):
    """make_centerline.ri_of の代わり: 1番管の芯線の半径を、L ≤ L_A は G2 の曲線(g2_connector)、その先は circle_rho にする。"""
    import numpy as np

    from make_centerline import RI, TOTAL, _profile

    D, _ = _profile()
    gc = g2_connector()
    la = gc["L"][-1]

    def ri_of(ls, ri=RI, dri=None, l_branch_end=None):
        ls = np.asarray(ls, dtype=float)
        rho = np.where(ls <= la, np.interp(ls, gc["L"], gc["rho"]), circle_rho(ls))
        return np.where(ls <= TOTAL, orig(ls, ri, dri, l_branch_end), rho - D(ls) / 2)

    return ri_of


def branch1_geometry(end_dy):
    """make_centerline.geometry(rot_z = BELL_ROT_Z)を、1番管の内側の円の半径だけ _ri_patched に替えて解く(memo_value で覚える)。"""
    from functools import partial

    from shape_cache import memo_value

    return memo_value("horner_branch1_geometry", [end_dy], __file__, partial(_branch1_geometry, end_dy))


def _branch1_geometry(end_dy):
    import make_centerline as MC

    orig = MC.ri_of
    MC.ri_of = _ri_patched(orig)
    try:
        return MC.geometry(rot_z=BELL_ROT_Z, end_dy=end_dy)
    finally:
        MC.ri_of = orig


def branch1_target():
    """1番管の芯線の終わり(ワールド): 第 4 の 1 階左上のまっすぐな管の先の「への字」の管の出口(valve_layout.he_tube_path)。"""
    import valve_layout as VL

    return VL.he_tube_path()[0][3]


def _end_solve():
    """_end_solve_raw を memo_value で覚える(1 回の表示で十数回呼ばれ、そのたびに bell03 の芯線の作図を解いていた。2026-12-21)。"""
    from shape_cache import memo_value

    return tuple(memo_value("horner_branch1_end_solve", [], __file__, _end_solve_raw))


def _end_solve_raw():
    """(end_dy, 下げ量): 平面の直線を設計の座標の −Z(ベルの平面の法線)へ下げ量だけ動かしたとき、ワールドの Y が「への字」の管の出口の Y、
    Z が第 4 の 1 階の Z(34)になる値。どちらも 1 次式なので 2 元の連立で解く。
    (下げる向きを平面の法線にするのは、平面の中の位置(ベルとの距離)を変えないため。ワールドの −Z へ下げると、ベルが 4.5° 傾いている分だけ
    平面の中でも動き、ベルとの距離が 3.388 になった。2026-12-20)"""
    import numpy as np

    import valve_layout as VL
    from make_centerline import geometry

    M = bell_matrix()
    R = M[:3, :3]
    a = math.radians(BELL_ROT_Z)
    c = np.array([*geometry()["c"], 0.0])
    n = np.array([math.sin(a), math.cos(a), 0.0])  # 組立姿勢の +Y(設計の座標で、+X 向きの直線 (cos(−a), sin(−a)) を +90°)
    p0 = R @ c + M[:3, 3]
    v = R @ n
    nw = R @ np.array([0.0, 0.0, 1.0])
    t = branch1_target()
    A = np.array([[v[1], nw[1]], [v[2], nw[2]]])
    e, d = np.linalg.solve(A, [t[1] - p0[1], (17.0 + VL.V4_DZ) - p0[2]])
    return float(e), float(d)


def branch1_end_dy():
    return _end_solve()[0]


BRANCH_SWEEP_MODE = "discrete"  # 1番管の掃引のフレーム(vss.variable_pipe_law の binormal)
DROP_START_Y = 0.0  # Z を下げ始める所: −X 側を上る芯線がワールドの y = この値になる所(drop_start_l)。2026-12-20 ユーザー指示「Y=0 以上の範囲に
# 限定した上で K2 最小」: 下げ始めを y ≥ 0 で K2 最小に探すと y = 0 の端になる(区間が長いほど K2 は下がるので、範囲を縛らないと収束しない)。
# それまで: L 1137.7(下げ始めも K2 最小、L 1050〜1300)、その前 L 1280(y ≈ 0)


def drop_start_l():
    """下げ始めの L(1番管の中の長さ): 平面の芯線(Z を下げる前)の −X 側で、ワールドの y が DROP_START_Y を越える所。"""
    import numpy as np

    w, g = branch1_wire_planar()
    M = bell_matrix()
    n = w.length
    ls = np.linspace(0.0, n, 4001)
    P = np.array([M[:3, :3] @ np.array(list(w.position_at(x / n))) + M[:3, 3] for x in ls])
    j = int(np.where((P[:, 1] >= DROP_START_Y) & (P[:, 0] < 0))[0][0])
    return float(np.interp(DROP_START_Y, P[j - 1:j + 1, 1], ls[j - 1:j + 1]))




def branch1_wire_planar():
    """1番管の芯線(設計の座標、平面): 渦巻き(スプライン)→ 円弧 → 直線(メンズールの終わりまで)。"""
    from build123d import Line, Spline, ThreePointArc, Wire
    from make_centerline import _v

    g = branch1_geometry(branch1_end_dy())
    t0, t1 = g["branch_tan"]
    a0, am, a1 = g["arc"]
    l0, l1 = g["line"]
    return Wire([Spline(*[_v(p) for p in g["branch"]], tangents=(_v(t0), _v(t1)), tangent_scalars=(1.0, 1.0)),
                 ThreePointArc(_v(a0), _v(am), _v(a1)), Line(_v(l0), _v(l1))]), g


def branch1_wire():
    """1番管の芯線(設計の座標)。平面の芯線を、drop_start_l()(y = DROP_START_Y)から x = DROP_END_X までで、ワールドの Z へ滑らかに
    (5 次の smoothstep。傾き・曲率が両端で 0)下げ、直線のワールドの Z を第 4 の 1 階左上の出口の Z(34)にそろえる(2026-12-20 ユーザー指示)。
    下げる向きは設計の座標の −Z(ベルの平面の法線、_end_solve)なので、ベルの平面の中の位置は平面の芯線のまま。"""
    import numpy as np
    from build123d import Line, Spline, Vector, Wire

    w, g = branch1_wire_planar()
    M = bell_matrix()
    R = M[:3, :3]
    zdir = np.array([0.0, 0.0, 1.0])  # ベルの平面の法線(設計の座標)
    drop = _end_solve()[1]  # 直線のワールドの Z が第 4 の 1 階の Z(34)になる量(負 = 下げる)
    la = drop_start_l()  # 1番管の中の長さ
    n = w.length

    lb = _l_at_world_x(w, M, g, DROP_END_X)  # 直線(3 次元でもまっすぐ)の始め: ワールドの x = DROP_END_X(平面の芯線の直線の上)

    def dz(l):
        return drop * drop_profile((l - la) / (lb - la), DROP_COEF)

    ls = np.concatenate([np.linspace(0.0, la, int(la // 2) + 2, endpoint=False), np.linspace(la, lb, int((lb - la) // 2) + 2)])  # 約 2 mm 間隔(粗いとスプラインが平面の芯線からずれる)
    pts = [np.array(list(w.position_at(l / n))) + dz(l) * zdir for l in ls]
    t0 = w.tangent_at(0.0)
    tl = np.array(list(w.tangent_at(lb / n)))
    sp = Spline(*[Vector(*p) for p in pts], tangents=(t0, Vector(*tl)), tangent_scalars=(1.0, 1.0))
    # 直線は第 4 の 1 階左上の枝管の出口の端面まで延ばす(2026-12-20 ユーザー指示)。直線はワールドの +X を向くので、x がそろうまで
    xdir = R.T @ np.array([1.0, 0.0, 0.0])
    end = np.array(list(w.position_at(1.0))) + drop * zdir
    end = end + (branch1_target()[0] - (R @ end + M[:3, 3])[0]) * xdir
    return Wire([sp, Line(Vector(*pts[-1]), Vector(*end))])


DROP_END_X = -35.0  # Z を下げ終える所 = 3 次元でまっすぐな直線の始めのワールドの x(2026-12-20 ユーザー指示「直線部を x=-35 まで」)
# 下げ方の係数(drop_profile)。正規化 RMS 曲率 K2(doc/eval_curvature)を 1番管の芯線全体で最小にした値(optimize_drop、2026-12-20)。
# G2 の曲線 + ベルの外面から 3.4、直線 Y 55.78、下げ始め y = 0、下げる向きはベルの平面の法線、の形で K2 5.518
# (そのときの値 (-1.4602690488634962, -6.523484829422605, 0.4328756616777171, -14.730883200573746))。
# 1番管補助管(への字の管)の R 10 → 25 で直線 Y 60.173 にしたので求め直した(2026-12-20): K2 5.427、芯線 608.95。
# 2026-12-21 ユーザー指示「1 番管の +Y 側の直線につながる円弧が直線より +Y 側に一度上がっている。決して +Y に余計に上がってまた下がる形にしてはならない。
# 一貫して Y 方向に上がるようにする」: 上の係数では x −53.9 で直線の y より 0.098 上に出て戻っていた(下げる向き = ベルの平面の法線は +Y の成分
# 0.0785 を持つので、下げ終わりへ向けて y が引き下げられる)。y > 0 の範囲でワールドの y が戻る量の 2 乗に罰則を付けて K2 最小(scratch drop_mono.py):
# K2 5.427 → 5.568、戻る量 0.0001。前は (-2.1495822232518873, -7.483620988576444, 0.5628943772099241, -14.523143304150457)
DROP_COEF = (8.571554744541533, 2.331855629343883, 19.169213735074646, -5.768029658555106)


def drop_profile(t, coef=DROP_COEF):
    """0〜1 の t で 0 → 1 に下げる形。5 次の smoothstep に t³(1−t)³·Σ c_k (2t−1)^k を足す(両端の値・傾き・2 階微分は smoothstep と同じ)。"""
    import numpy as np

    t = np.clip(t, 0.0, 1.0)
    u = 2 * t - 1
    return 10 * t**3 - 15 * t**4 + 6 * t**5 + t**3 * (1 - t) ** 3 * sum(c * u**k for k, c in enumerate(coef))


def _l_at_world_x(w, M, g, x):
    """平面の芯線の直線の上で、ワールドの x になる 1番管の中の長さ。"""
    import numpy as np

    from make_centerline import TOTAL

    ls = g["l_exit"] + C_ARC_LEN(g) - TOTAL
    xs = (M[:3, :3] @ np.array(list(w.position_at(ls / w.length))) + M[:3, 3])[0]
    return ls + (x - xs)


def _planar_world(step=1.0):
    """平面の芯線(Z を下げる前)のワールドの点列と、1番管の中の長さ L(への字の管の出口の x まで)、下げ終わりの L、下げる量(ワールドのベクトル)。"""
    import numpy as np

    w, g = branch1_wire_planar()
    M = bell_matrix()
    R = M[:3, :3]
    n = w.length
    xe = branch1_target()[0]
    lb = _l_at_world_x(w, M, g, DROP_END_X)
    le = _l_at_world_x(w, M, g, xe)  # への字の管の出口の x になる L(直線の上。芯線の長さより長ければ延長)
    L = np.append(np.arange(0.0, le, step), le)
    P = np.array([R @ np.array(list(w.position_at(min(x, n) / n))) + M[:3, 3] for x in L])
    over = L > n
    P[over, 0] += L[over] - n  # 芯線の長さの先は +X(ワールド)へまっすぐ延長
    drop = _end_solve()[1] * (R @ np.array([0.0, 0.0, 1.0]))  # ベルの平面の法線の向きに下げる
    return L, P, lb, drop


def branch1_world_points(coef=DROP_COEF, la=None, step=1.0, planar=None):
    """1番管の芯線のワールドの点列(1 mm 間隔、への字の管の出口まで)。K2 の評価用。"""

    L, P, lb, drop = _planar_world(step) if planar is None else planar
    la = drop_start_l() if la is None else la
    Q = P.copy()
    Q += drop_profile((L - la) / (lb - la), coef)[:, None] * drop[None, :]
    return Q


def optimize_drop(ncoef=4, free_start=True):
    """K2² = L∫κ²ds を最小にする下げ方を求める。戻り値 (下げ始めの L(ベルの始めから), DROP_COEF, curvature_measures)。
    free_start: 下げ始めも変数にする(False なら drop_start_l() のまま)。下げ終わりは DROP_END_X。"""
    import numpy as np
    from scipy.optimize import minimize

    from make_centerline import TOTAL

    sys.path.insert(0, str(ROOT / "doc/eval_curvature"))
    from eval_curvature import curvature_measures, k2_squared

    pl = _planar_world()
    la0 = drop_start_l()
    if free_start:
        f = lambda v: k2_squared(branch1_world_points(v[1:], v[0], planar=pl))  # noqa: E731
        r = minimize(f, np.concatenate([[la0 - 100.0], np.zeros(ncoef)]), method="Nelder-Mead", options=dict(maxiter=20000, xatol=1e-4, fatol=1e-9))
        r = minimize(f, r.x, method="BFGS")
        la, coef = r.x[0], r.x[1:]
    else:
        r = minimize(lambda c: k2_squared(branch1_world_points(c, la0, planar=pl)), np.zeros(ncoef), method="BFGS")
        la, coef = la0, r.x
    return la + TOTAL, tuple(float(c) for c in coef), curvature_measures(branch1_world_points(coef, la, planar=pl))


def C_ARC_LEN(g):
    """1番管の円弧の長さ(半径 × 角)。"""
    from make_centerline import BRANCH_ARC_R

    return BRANCH_ARC_R * g["arc_sweep"]


def branch1_wall():
    """1番管の壁(設計の座標)。bell_place.build_bell の 1番管と同じ作り方で、芯線は branch1_wire()。"""
    import bell03_surface as BS
    import numpy as np
    from claude_cad.vss import variable_pipe_wall
    from make_mensur import X_END, diameter

    import bell_place as BP

    cl = BS.centerline()
    bcl = branch1_wire()
    l0b = cl.length
    Lb = np.linspace(l0b, l0b + bcl.length, 401)
    Db = diameter(np.minimum(Lb, X_END))
    # 掃引のフレームは離散的なフレーム(2026-12-20: 既定の補正フレネでは、Z を下げる区間で断面円の開始位置(継ぎ目)が
    # 90° → 112° → 73.6° と振れて面の境界が波打った。離散的なフレームでは 90° → 85° → 70.3° と一方向に回るだけ。直径の誤差は同じ 0.00015。
    # 副法線を +Z に固定すると継ぎ目は 90° のままだが、傾いた所で断面が芯線に垂直でなくなり直径の誤差が 0.63。フレネは 90 → 109 → 90 と振れる)
    bwall, _ = variable_pipe_wall(bcl, Lb - l0b, Db, BP.WALL, method="sweep", binormal=BRANCH_SWEEP_MODE)
    return bwall


def bell_parts():
    """[(名前, 形)]: ベル、1番管。"""
    import bell_place as BP
    from shape_cache import cached

    info = cached("bell03_walls", BP.WALL, ROOT / "cad/bell03/ocp/bell03_surface.py", BP.build_bell)
    branch = cached("horner_branch1_wall", [BELL_ROT_Z, BP.WALL, BRANCH_GAP, "g2", round(branch1_end_dy(), 9), DROP_START_Y, DROP_END_X, list(DROP_COEF), list(branch1_target()), BRANCH_SWEEP_MODE], __file__, branch1_wall)
    M = bell_matrix()
    return [("bell03_bell_wall", BP.apply(info["bell"], M)), ("bell03_branch1_wall", BP.apply(branch, M))]


def bell_rim():
    """{名前: 形}: ベルのフチ巻(2026-12-23 ユーザー指示「ベルにはフチ巻も追加」)。202611 の bell_rim.placed_parts と同じ: フチ巻き部・フチ輪と、リムを切ったベル。"""
    import m202611

    with m202611.borrowed():
        import bell_rim as BR

        return {n: s for n, s, _ in BR.placed_parts(bell_matrix())}


def build():
    """植込組立と管体組立の (形のリスト, 名前のリスト)。"""
    import horner_mouthpipe as MP
    import slides as SL
    import tubes as TB
    import valve_layout as VL

    parts, names = VL.build()
    import fittings as FT

    for n, s in bell_parts() + FT.parts() + SL.inner_tubes() + SL.bows() + SL.outer_ferrules() + TB.body_tubes() + MP.parts():
        parts.append(s)
        names.append(n)
    # 表示だけ差し替える・足す(支柱・補強板などの計算は、元のベル・孔のない吹込管のまま)
    import horner_water_key as WK

    for n, s in {**bell_rim(), **WK.water_key()}.items():
        if n in names:
            parts[names.index(n)] = s
        else:
            parts.append(s)
            names.append(n)
    return parts, names


def main():
    from ocp_vscode import Camera

    from claude_cad.viewer import show

    parts, names = build()
    show(*parts, names=names, reset_camera=Camera.KEEP)


if __name__ == "__main__":
    main()
