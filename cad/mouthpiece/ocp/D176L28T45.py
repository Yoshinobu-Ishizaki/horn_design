"""マウスピース D176L28T45: 内径と外径の断面(閉じている)を軸まわりに回したソリッド。

名前は 入口の径(⌀Rc 17.6)・カップの深さ(Lc 28)・スロートの径(⌀Rt 4.5)。
パラメータは impedance/mouthpiece の比較の振り幅の真ん中(base。impedance/model202611/model_imp.py の MOUTHPIECE と同じ):

| パラメータ | 値 | 意味 |
|---|---|---|
| Lc | 28.0 | カップの深さ(リムの端面 x = 0 からスロートの始まりまで) |
| ⌀2Rc | 17.6 | カップ関数の x = 0 での径(リムを丸める前の仮想の角) |
| ⌀2Rt | 4.5 | スロートの径 |
| ang0 | −3° | カップ関数の始まりの傾き |
| β | 0.52 | カップ関数の変曲点の位置(Lc に対する比) |
| R | 2.0 | リムの丸めの半径(円は x = 0 とカップ関数に接する) |
| s_bb | 0 | バックボアの log 型の形(0 は単純なテーパー) |

内径の組み方(cup.mp_rows と同じ。x はリムの端面から、全長 64、出口 ⌀6.5):
リムの円弧(x 0〜xt) → カップ関数 r = a·atan(b·(x − β·Lc)) + c(xt〜Lc) → スロートの円筒 ⌀4.5(Lc〜34)
→ バックボア ⌀4.5 → ⌀6.5(34〜64)。カップ関数は impedance/mouthpiece/cup.py で解く。

外径(作りかけ):
- 末端: 出口(z = 64)の xy 平面の円環、⌀6.5 → ⌀TIP_D_OUT(7.5、肉厚 0.5)。
- シャンク: 末端の外径から −Z へ SHANK_L(36)、テーパ SHANK_TAPER(0.05、直径で (D − d)/L)の円錐面。
  z = 28 で ⌀7.5 + 0.05·36 = ⌀9.3。
  吹込管(mouthpipe_try: 入口 ⌀8.4、テーパ 0.05)に INSERT_L(18)差し込んで、入口の面(z = 46)で外径が ⌀8.4 に一致する
  ように先端径を決める(TIP_D_OUT = 8.4 − 0.05·18 = 7.5。2026-11-29、テーパは両側とも 0.03 → 0.05)。
- シャンクの段: z = 28 の xy 平面の円環、外径を直径で SHANK_STEP_DD(−0.6)、⌀9.3 → ⌀8.7。
- 飾り線溝: シャンクの円錐面の z = GROOVE_Z(30)に V 溝。幅 GROOVE_W(0.8、軸方向、面の上で)、頂角 GROOVE_ANGLE(120°)、
  深さ (W/2)/tan(頂角/2) = 0.231(半径方向)。溝の 2 つの斜面は半径方向に対称(円錐の傾き 0.86° は無視)。
  三角形を回したソリッドで切り取る。
- カップの外側: リムの段の内側の縁(z = 4、⌀rim_D)とシャンクの段の内側の縁(z = 28、⌀8.7)を結ぶ S 字。
  両端の接線は +Z から CUP_OUT_TILT(10°)軸側に倒す(+Z へ進むと半径が小さくなる向き。dr/dz = −tan 10°)。
  カップ関数に似せる: 傾き g'(u) = k·(w(u) − (w(0)(1 − u) + w(1)u)) + σ、w = 1/(1 + (B(u − β))²)、u = (z − 4)/24。
  B = b·Lc(カップ関数の b、5.995)、β はカップと同じ 0.52。σ は両端の傾き、k は g(1) = 1 から。
  積分すると atan + 2 次式 + 1 次式(cup_outer_r)。
  これで断面が閉じる。
リムの厚み(z 方向)は RIM_DZ + RIM_BACK_R = 3。
- リムの外側: 内径のリムの円弧の始まり (r, z) = (rim_D/2, 0) から、z = RIM_DZ(1.5)で半径が rim_D/2 + RIM_DR(2)、
  接線が +Z になる回転面。断面は 5 次ベジェ。両端で G2(z = 0 で内側のリムの円弧と曲率 1/R、z = 1.5 で背の円弧と
  曲率 1/RIM_BACK_R)。残りの自由度は曲率の変化(∫(dκ/ds)² ds)が最小になるように決める。
- リムの背: そこから +Z 側へ、半径 RIM_BACK_R(1.5)の円弧を 90° 分、半径が小さくなる向きに。
  中心 (rim_D/2 + 0.5, 1.5)、(rim_D/2 + 0.5, 3) で終わる(接線は −r 向き)。
- 首: そこから +Z へ RIM_NECK_L(1)、同じ径(⌀rim_D + 1)の円筒面。背の円弧の終わり(接線 −r)とは角でつながる。
- 段: 首の終わり(z = 4)から、直径で RIM_STEP_DD(−1)の位置(⌀rim_D)まで、xy 平面に平行な円環。

座標: 軸は Z、リムの端面が z = 0、出口が z = +64。

    uv run python cad/mouthpiece/ocp/D176L28T45.py [--show]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from build123d import Axis, Edge, Face, Line, Shell, Solid, ThreePointArc, Vector, Wire

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "impedance/mouthpiece"))
import cup as C  # noqa: E402

PARAMS = dict(Lc=28.0, Rc=17.6 / 2, Rt=4.5 / 2, ang0=-3.0, beta=0.52, R=2.0, s_bb=0.0)
NAME = "mp_D176L28T45"
RIM_DZ = 1.5  # リムの外側の終わりの z
RIM_DR = 2.0  # そこでの半径の増え(リムの内径の半径から)
RIM_BACK_R = 1.5  # リムの背の円弧の半径(+Z 側へ 90°、半径が小さくなる向き)
RIM_NECK_L = 1.0  # リムの背の後ろの円筒面の長さ(同じ径)
RECEIVER_D = 8.4  # 吹込管の入口の内径(mouthpipe_try.SHANK_IN)
INSERT_L = 18.0  # 吹込管への差込長さ(mouthpipe_try.SHANK_LEN、メンズールの前提)
SHANK_L = 36.0  # シャンクの円錐面の軸方向の長さ(末端から −Z へ)
SHANK_TAPER = 0.05  # シャンクのテーパ(直径で (D − d)/L)。吹込管の入口側と同じ
TIP_D_OUT = RECEIVER_D - SHANK_TAPER * INSERT_L  # 末端(出口)の外径 7.5(肉厚 0.5)
SHANK_STEP_DD = -0.6  # シャンクの根元の円環の外径の変化(直径で)
CUP_OUT_TILT = 10.0  # カップの外側の両端の接線を +Z から軸側に倒す角度(度)
GROOVE_Z = 30.0  # 飾り線溝の位置
GROOVE_W = 0.8  # 飾り線溝の幅(軸方向)
GROOVE_ANGLE = 120.0  # 飾り線溝の V の頂角(度)
RIM_STEP_DD = -1.0  # 首の終わりの円環の内側の径の変化(直径で)
N_SPLINE = 113  # カップ関数のスプラインの点の数


def P(r: float, x: float) -> Vector:
    """断面(XZ 平面)の点。半径 r は +X、軸方向 x は +Z。"""
    return Vector(r, 0, x)


def profile(c: C.Cup) -> tuple[Wire, dict]:
    abc = C.solve(c)
    xt, yc = C.fillet(c, abc)
    rt_xt = float(C.radius(c, xt, abc))
    # リム: 中心 (x, r) = (R, yc)、半径 R。(0, yc) から接点 (xt, r(xt)) まで
    phi_t = np.arctan2(rt_xt - yc, xt - c.R)
    phi_m = (np.pi + (phi_t + 2 * np.pi if phi_t < 0 else phi_t)) / 2
    rim = ThreePointArc(P(yc, 0.0), P(yc + c.R * np.sin(phi_m), c.R + c.R * np.cos(phi_m)), P(rt_xt, xt))
    # リムの外側: (yc + RIM_DR, RIM_DZ)、接線 +Z → (yc, 0)。両端 G2 の 5 次ベジェ
    cps = rim_outer_cps(c.R, RIM_DR, RIM_DZ, RIM_BACK_R)
    rim_out = Edge.make_bezier(*[P(yc + u, v) for u, v in cps[::-1]])
    # リムの背: (yc + RIM_DR, RIM_DZ) から接線 +Z、中心 (yc + RIM_DR − RIM_BACK_R, RIM_DZ) で 90° → 接線 −r
    cb = (yc + RIM_DR - RIM_BACK_R, RIM_DZ)
    q = np.pi / 4
    rim_back = ThreePointArc(P(cb[0], cb[1] + RIM_BACK_R),
                             P(cb[0] + RIM_BACK_R * np.cos(q), cb[1] + RIM_BACK_R * np.sin(q)),
                             P(yc + RIM_DR, RIM_DZ))
    # 首: 背の終わり (cb[0], cb[1] + RIM_BACK_R) から +Z へ同じ径の円筒
    zb = cb[1] + RIM_BACK_R
    zn = zb + RIM_NECK_L
    neck = Line(P(cb[0], zn), P(cb[0], zb))
    # 段: z = zn の円環、半径 cb[0] + RIM_STEP_DD/2 → cb[0]
    step = Line(P(cb[0] + RIM_STEP_DD / 2, zn), P(cb[0], zn))
    # カップ: スプライン。端の接線は関数の傾き
    xs = np.linspace(xt, c.Lc, N_SPLINE)
    rs = C.radius(c, xs, abc)
    s0, s1 = (float(C.slope(c, x, abc)) for x in (xt, c.Lc))
    cupe = Edge.make_spline([P(float(r), float(x)) for r, x in zip(rs, xs)],
                            tangents=[Vector(s0, 0, 1).normalized(), Vector(s1, 0, 1).normalized()])
    throat = Line(P(c.Rt, c.Lc), P(c.Rt, C.X_BB))
    if abs(c.s_bb) > 1e-12:
        xb = np.linspace(C.X_BB, C.MP_LEN, 61)
        bb = Edge.make_spline([P(float(d) / 2, float(x)) for d, x in zip(C.backbore(c, xb), xb)])
    else:
        bb = Line(P(c.Rt, C.X_BB), P(C.D_EXIT / 2, C.MP_LEN))
    tip = Line(P(C.D_EXIT / 2, C.MP_LEN), P(TIP_D_OUT / 2, C.MP_LEN))
    z_sh = C.MP_LEN - SHANK_L
    shank = Line(P(TIP_D_OUT / 2, C.MP_LEN), P((TIP_D_OUT + SHANK_TAPER * SHANK_L) / 2, z_sh))
    d_sh = TIP_D_OUT + SHANK_TAPER * SHANK_L
    sh_step = Line(P(d_sh / 2, z_sh), P((d_sh + SHANK_STEP_DD) / 2, z_sh))
    # カップの外側: (d_sh + SHANK_STEP_DD)/2 @ z_sh → yc @ zn。両端の接線 +Z
    zo = np.linspace(z_sh, zn, 161)
    ro = cup_outer_r(zo, zn, yc, z_sh, (d_sh + SHANK_STEP_DD) / 2, abc[1] * c.Lc, c.beta, CUP_OUT_TILT)
    tl = np.deg2rad(CUP_OUT_TILT)
    tg = Vector(np.sin(tl), 0, -np.cos(tl))  # エッジの向き(z 28 → 4)
    cup_out = Edge.make_spline([P(float(r), float(z)) for r, z in zip(ro, zo)], tangents=[tg, tg])
    info = dict(cup_out=cup_out, sh_step=sh_step, shank=shank, tip=tip, xt=xt, rim_D=2 * yc, abc=abc, cup_edge=cupe, rim_out=rim_out, rim_back=rim_back, neck=neck, step=step,
                inner=Wire([rim, cupe, throat, bb]))
    return Wire([step, neck, rim_back, rim_out, rim, cupe, throat, bb, tip, shank, sh_step, cup_out]), info


def _bez(cp: np.ndarray, t: np.ndarray):
    from math import comb

    n = len(cp) - 1
    B = np.array([comb(n, i) * t**i * (1 - t) ** (n - i) for i in range(n + 1)]).T
    return B @ cp


def rim_outer_cps(R: float, dr: float, dz: float, rb: float) -> np.ndarray:
    """リムの外側の 5 次ベジェの制御点 (u, v) = (r − rim_D/2, z)。(0, 0) で接線 +u・曲率 1/R(+v 側へ曲がる)、
    (dr, dz) で接線 +v・曲率 1/rb。両端の曲率の式 κ = (4/5)·(P1−P0)×(P2−P1)/|P1−P0|³ から P2・P3 の片方の成分が決まり、
    残り 4 つ(P1 の長さ a、P2 の u のずれ d、P4 の長さ e、P3 の v のずれ g)を、曲率の変化が最小になるように選ぶ。"""
    from scipy.optimize import minimize

    def cps(x):
        a, d, e, g = x
        p0, p1 = np.array([0.0, 0.0]), np.array([a, 0.0])
        p2 = p1 + [d, 1.25 * a * a / R]  # κ0 = 0.8·c/a² = 1/R
        p5, p4 = np.array([dr, dz]), np.array([dr, dz - e])
        p3 = p4 - [1.25 * e * e / rb, g]  # κ1 = 0.8·f/e² = 1/rb
        return np.array([p0, p1, p2, p3, p4, p5])

    t = np.linspace(0, 1, 401)

    def curv(cp):
        n = 5
        d1 = _bez(n * np.diff(cp, axis=0), t)
        d2 = _bez(n * (n - 1) * np.diff(cp, 2, axis=0), t)
        sp = np.hypot(*d1.T)
        return (d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / sp**3, sp

    def cost(x):
        k, sp = curv(cps(x))
        if np.any(k <= 0) or np.any(np.asarray(x[:3]) <= 0):
            return 1e6
        ds = sp / (len(t) - 1)
        dk = np.diff(k) / ds[:-1]
        return float(np.sum(dk**2 * ds[:-1]))

    best = min((minimize(cost, x0, method="Nelder-Mead", options=dict(xatol=1e-10, fatol=1e-12, maxiter=20000))
                for x0 in ([0.6, 0.2, 0.4, 0.2], [0.8, 0.0, 0.6, 0.0], [0.4, 0.3, 0.3, 0.3])), key=lambda r: r.fun)
    if best.fun >= 1e6:
        raise ValueError("rim outer: no convex G2 Bezier found")
    return cps(best.x)


def cup_outer_r(z, z0: float, r0: float, z1: float, r1: float, B: float, beta: float, tilt_deg: float = 0.0):
    """カップの外側の半径。u = (z − z0)/(z1 − z0)、r = r0 + (r1 − r0)·g(u)。
    g' = k·(w(u) − (w(0)(1 − u) + w(1)u)) + σ、w = 1/(1 + (B(u − β))²)。g(0) = 0、g(1) = 1。
    両端の傾き dr/dz = −tan(tilt)(r1 < r0 のとき、+Z へ進むと軸に寄る向き)から σ。"""
    u = (np.asarray(z, float) - z0) / (z1 - z0)
    w0, w1 = 1 / (1 + (B * beta) ** 2), 1 / (1 + (B * (1 - beta)) ** 2)
    sigma = -np.tan(np.deg2rad(tilt_deg)) * (z1 - z0) / (r1 - r0)

    def F(u):
        return np.arctan(B * (u - beta)) / B - w0 * (u - u * u / 2) - w1 * u * u / 2

    k = (1 - sigma) / (F(1) - F(0))
    if k <= 0:
        raise ValueError(f"cup outer: tilt {tilt_deg} too large (sigma {sigma:.3f})")
    return r0 + (r1 - r0) * (k * (F(u) - F(0)) + sigma * u)


def wall(c: C.Cup, info: dict) -> tuple[float, float]:
    """カップの外側と内径の最短距離(肉厚)の最小値と、その z。"""
    from scipy.spatial import cKDTree

    xs, ds = C.profile_xy(C.mp_rows(c))
    zi = np.linspace(0, C.MP_LEN, 20001)
    tree = cKDTree(np.c_[np.interp(zi, xs, ds / 2), zi])
    pts = np.array([[p.X, p.Z] for p in (info["cup_out"].position_at(u) for u in np.linspace(0, 1, 1201))])
    d, _ = tree.query(pts)
    return float(d.min()), float(pts[d.argmin(), 1])


def groove(solid: Solid) -> tuple[Solid, dict]:
    """シャンクの円錐面に V 溝を切る。"""
    from build123d import Polyline, make_face, revolve

    r_s = (TIP_D_OUT + SHANK_TAPER * (C.MP_LEN - GROOVE_Z)) / 2  # z = GROOVE_Z での外半径
    half = np.deg2rad(GROOVE_ANGLE / 2)
    depth = GROOVE_W / 2 / np.tan(half)
    r_a = r_s - depth
    ext = 0.5  # 面の外まで斜面を伸ばして切る
    dz = (depth + ext) * np.tan(half)
    tri = Polyline(P(r_a, GROOVE_Z), P(r_s + ext, GROOVE_Z + dz), P(r_s + ext, GROOVE_Z - dz), close=True)
    cutter = revolve(make_face(tri), axis=Axis.Z)
    out = solid - cutter
    out = out if isinstance(out, Solid) else out.solids()[0]
    return out, dict(depth=depth, r_s=r_s, r_a=r_a)


def check(c: C.Cup, info: dict) -> float:
    """カップのスプラインと関数の径の差の最大値 (mm)。"""
    e, abc = info["cup_edge"], info["abc"]
    err = 0.0
    for u in np.linspace(0, 1, 2001):
        p = e.position_at(u)
        err = max(err, abs(p.X - float(C.radius(c, p.Z, abc))))
    return err


def _curv(e: Edge, u: float) -> float:
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.BRepLProp import BRepLProp_CLProps

    ad = BRepAdaptor_Curve(e.wrapped)
    t = ad.FirstParameter() + u * (ad.LastParameter() - ad.FirstParameter())
    return BRepLProp_CLProps(ad, t, 2, 1e-9).Curvature()


def build(verbose: bool = False):
    """(ソリッド, 断面のワイヤ, info, 溝を切る前のシェル, 溝の info)。座標は軸 Z、リムの端面 z = 0、出口 z = MP_LEN。"""
    c = C.Cup(**PARAMS)
    w, info = profile(c)
    shell = Shell([Face.revolve(e, 360, Axis.Z) for e in w.edges()])
    solid = Solid(shell)  # 断面が閉じているので、閉じたシェルからソリッドにする
    if solid.volume <= 0:
        raise ValueError(f"solid volume {solid.volume}: faces are inside out")
    if verbose:
        print(f"solid: volume {solid.volume:.1f} mm3 valid {solid.is_valid} faces {len(solid.faces())}")
    solid, gi = groove(solid)
    return solid, w, info, shell, gi


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--show", action="store_true", help="OCP Viewer に表示(ほかの形は消える)")
    a = ap.parse_args()

    c = C.Cup(**PARAMS)
    solid, w, info, shell, gi = build(verbose=True)
    print(f"groove: z {GROOVE_Z}, width {GROOVE_W}, angle {GROOVE_ANGLE} deg, depth {gi['depth']:.4f}, surface D "
          f"{2 * gi['r_s']:.3f} -> bottom D {2 * gi['r_a']:.3f}; solid volume {solid.volume:.1f} mm3 valid {solid.is_valid} "
          f"faces {len(solid.faces())}")
    e = info["rim_out"]
    ks = [_curv(e, u) for u in np.linspace(0, 1, 201)]
    print(f"rim outer: ({e.start_point().X:.3f}, z {e.start_point().Z:.3f}) tangent {tuple(round(v, 6) for v in e.tangent_at(0))} "
          f"-> ({e.end_point().X:.3f}, z {e.end_point().Z:.3f}) tangent {tuple(round(v, 6) for v in e.tangent_at(1))}; "
          f"curvature {ks[0]:.4f} (back arc {_curv(info['rim_back'], 1.0):.4f}) -> {ks[-1]:.4f} (inner rim "
          f"{_curv(info['inner'].edges()[0], 0.0):.4f}), min {min(ks):.4f} max {max(ks):.4f}")
    e = info["rim_back"]
    print(f"rim back: ({e.start_point().X:.3f}, z {e.start_point().Z:.3f}) tangent "
          f"{tuple(round(v, 6) for v in e.tangent_at(0))} -> ({e.end_point().X:.3f}, z {e.end_point().Z:.3f}) "
          f"tangent {tuple(round(v, 6) for v in e.tangent_at(1))}, curvature {_curv(e, 0.5):.4f}")
    e = info["neck"]
    print(f"neck: cylinder D {2 * e.start_point().X:.3f}, z {e.end_point().Z:.3f} -> {e.start_point().Z:.3f}")
    e = info["tip"]
    print(f"tip: annulus z {e.start_point().Z:.3f}, D {2 * e.start_point().X:.3f} -> {2 * e.end_point().X:.3f}")
    e = info["shank"]
    print(f"shank: cone z {e.start_point().Z:.3f} -> {e.end_point().Z:.3f}, D {2 * e.start_point().X:.3f} -> "
          f"{2 * e.end_point().X:.3f} (taper {2 * (e.end_point().X - e.start_point().X) / SHANK_L:.4f})")
    e = info["sh_step"]
    print(f"shank step: annulus z {e.start_point().Z:.3f}, D {2 * e.start_point().X:.3f} -> {2 * e.end_point().X:.3f}")
    e = info["cup_out"]
    wmin, wz = wall(c, info)
    print(f"cup outer: ({e.start_point().X:.3f}, z {e.start_point().Z:.3f}) tangent {tuple(round(v, 6) for v in e.tangent_at(0))} "
          f"-> ({e.end_point().X:.3f}, z {e.end_point().Z:.3f}) tangent {tuple(round(v, 6) for v in e.tangent_at(1))}; "
          f"wall min {wmin:.3f} at z {wz:.2f}")
    e = info["step"]
    print(f"step: annulus z {e.start_point().Z:.3f}, D {2 * e.end_point().X:.3f} -> {2 * e.start_point().X:.3f}")
    vol = C.volume(C.mp_rows(c), 0.0, C.X_BB)
    print(f"{NAME}: rim D {info['rim_D']:.3f} (xt {info['xt']:.3f}), length {C.MP_LEN}, exit D {C.D_EXIT}, "
          f"cup + throat volume {vol / 1000:.3f} cm3")
    print(f"surface: faces {len(shell.faces())} valid {shell.is_valid} area {shell.area:.1f} mm2, "
          f"cup spline err max {check(c, info):.2e} mm")

    if a.show:
        from ocp_vscode import Camera

        from bope_claude_cad.viewer import show

        show(solid, w, names=[NAME, f"{NAME}_profile"], colors=["#d4b060", "#e02020"],
             reset_camera=Camera.KEEP, metalness=0.3, roughness=0.65, ambient_intensity=1.0, direct_intensity=1.1)


if __name__ == "__main__":
    main()
