"""朝顔1番管組立: ベルのリムのフチ巻き(2026-12-12)。設計の座標(リム中心が原点、直管部は +Y)で作る。

断面(XY 平面の +X 側。リムの近くはベルの芯線が Y 軸の上にあるので、Y 軸まわりの回転体として扱う):
1. 円の中心 C: ベルの内面の線を外面の側へ R_OUT(1.5)ずらした線と、x = X_C(150、断面円の中心の直径 300)の交点。
2. 外の円(半径 R_OUT)は内面に T_in で接し、内の円(半径 R_IN = R_OUT − WALL、1.1)は外面に T_out で接する。T_in・T_out は
   C を通る内面の法線の上にある。ベルはこの法線の線で切り、リムの側(太い側)を取り除く。
3. 外の円と外面の交点のうち、ベルの胴の側(リムから離れる側)を X_out。X_out を C の向きに内の円へ投影した点を P。
4. フチ巻き部の断面: T_in → 外の円の弧(リムの側を回る)→ X_out → 直線 → P → 内の円の弧(戻る)→ T_out → 直線 → T_in。
   これを Y 軸まわりに 360° 回す(中空のトーラスのような形。ベルの板の先がフチ輪を巻いている)。
5. フチ輪: 内の円(半径 R_IN)を断面とするトーラス(線材 ⌀2.2)。

全体のモデルでは、cad/basic_parts/ocp/finger_hook_on_assy.py --whole の hook で placed_parts(M) を足す(表示のベルを差し替え。
支柱の座などの上流の計算は元のベルのまま。リムから離れているので変わらない)。

    uv run python cad/model202611/bell_assy/ocp/bell_rim.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "model202611")))
import model_paths  # noqa: E402

ROOT = model_paths.add()
for p in ("cad/valves/ocp", "cad/bell03/ocp", "cad/bell03/tools"):
    sys.path.insert(0, str(ROOT / p))

R_OUT = 1.5  # 外の円の半径(フチ巻きの外径 ⌀3)
WALL = 0.4  # ベルの板厚(bell_place.WALL)
R_IN = R_OUT - WALL  # 内の円の半径(フチ輪の断面)
X_C = 150.0  # 断面円の中心の x(直径 300)
Y_NEAR = 30.0  # 断面の線を取るリムからの範囲


def bell_design():
    """設計の座標のベル(壁のソリッド)。bell_place.placed_manual と同じキャッシュ。"""
    import bell_place as BP
    from shape_cache import cached

    return cached("bell03_walls", BP.WALL, BP.ROOT / "cad" / "bell03" / "ocp" / "bell03_surface.py", BP.build_bell)["bell"]


def profile_lines(bell):
    """XY 平面(z = 0)の +X 側、リムの近く(y < Y_NEAR)の内面・外面の線の点列 (N, 2)(y の小さい順)。内面 = x の小さい方。"""
    from build123d import Plane

    sec = bell.intersect(Plane.XY)
    eds = sec.edges() if hasattr(sec, "edges") else [e for s in sec for e in s.edges()]
    lines = []
    for e in eds:
        pts = np.array([tuple(e @ t)[:2] for t in np.linspace(0, 1, 4001)])
        pts = pts[(pts[:, 0] > 100) & (pts[:, 1] < Y_NEAR)]
        if len(pts) > 100 and np.ptp(pts[:, 1]) > 5.0:  # リムの端面の短い線(y 0〜0.38)は除く
            lines.append(pts[np.argsort(pts[:, 1])])
    assert len(lines) >= 2, f"内面・外面の線が見つからない({len(lines)})"
    lines.sort(key=lambda L: np.interp(Y_NEAR / 2, L[:, 1], L[:, 0]))
    return lines[0], lines[-1]


def closest(L, q):
    """折れ線 L の上で q に一番近い点と距離。"""
    a, b = L[:-1], L[1:]
    ab = b - a
    t = np.clip(((q - a) * ab).sum(1) / (ab * ab).sum(1), 0, 1)
    pts = a + t[:, None] * ab
    d = np.linalg.norm(pts - q, axis=1)
    i = int(np.argmin(d))
    return pts[i], float(d[i])


def design():
    from scipy.optimize import brentq

    bell = bell_design()
    inner, outer = profile_lines(bell)

    def f(y):  # x = X_C の上の点の、内面からの距離 − R_OUT(外面の側だけ)
        q = np.array([X_C, y])
        return closest(inner, q)[1] - R_OUT

    # 外面の側 = 内面の線より y の大きい側(リムの近くでは面は半径の向きに寝ていて、外面は +Y の側)
    y_in = float(np.interp(X_C, inner[:, 0], inner[:, 1])) if inner[:, 0].min() <= X_C <= inner[:, 0].max() else None
    y0 = y_in if y_in is not None else float(inner[np.argmin(np.abs(inner[:, 0] - X_C)), 1])
    yc = brentq(f, y0 + 1e-3, y0 + 10 * R_OUT, xtol=1e-12)
    C = np.array([X_C, yc])
    T_in, _ = closest(inner, C)
    n = (C - T_in) / np.linalg.norm(C - T_in)  # 内面 → 中心(外面の側)
    T_out, d_out = closest(outer, C)
    # 外の円と外面の交点: 外面の折れ線の各線分と円
    hits = []
    for a, b in zip(outer[:-1], outer[1:]):
        d = b - a
        A, B, Cq = d @ d, 2 * d @ (a - C), (a - C) @ (a - C) - R_OUT**2
        disc = B * B - 4 * A * Cq
        if disc < 0:
            continue
        for s in ((-B - math.sqrt(disc)) / (2 * A), (-B + math.sqrt(disc)) / (2 * A)):
            if 0 <= s <= 1:
                hits.append(a + s * d)
    t_rim = np.array([n[1], -n[0]])  # 法線に直交する向きのうち、リムの側(x の大きい側)
    if t_rim[0] < 0:
        t_rim = -t_rim
    body = [h for h in hits if (h - C) @ t_rim < 0]
    assert body, "外の円と外面の交点(胴の側)がない"
    X_out = min(body, key=lambda h: (h - C) @ t_rim)
    P = C + R_IN * (X_out - C) / np.linalg.norm(X_out - C)
    return dict(bell=bell, inner=inner, outer=outer, C=C, T_in=T_in, T_out=T_out, d_out=d_out, n=n, t_rim=t_rim, X_out=X_out, P=P, hits=hits)


def arc_pts(C, r, a0, a1, sgn):
    """中心 C・半径 r、角 a0 から sgn の向きに a1 まで回る弧の始点・中点・終点。"""
    sweep = (sgn * (a1 - a0)) % (2 * math.pi)
    am = a0 + sgn * sweep / 2
    return [C + r * np.array([math.cos(a), math.sin(a)]) for a in (a0, am, a0 + sgn * sweep)], sweep


def build(d):
    from build123d import Axis, Line, ThreePointArc, Vector, Wire, make_face, revolve

    C, T_in, T_out, X_out, P, n, t_rim = (d[k] for k in ("C", "T_in", "T_out", "X_out", "P", "n", "t_rim"))
    ang = lambda q: math.atan2(q[1] - C[1], q[0] - C[0])  # noqa: E731
    a0, a1 = ang(T_in), ang(X_out)
    # 回る向き: T_in から少し回ったときにリムの側(t_rim)へ進む向き
    tang = np.array([-math.sin(a0), math.cos(a0)])
    sgn = 1.0 if tang @ t_rim > 0 else -1.0
    po, sweep = arc_pts(C, R_OUT, a0, a1, sgn)
    pi_, _ = arc_pts(C, R_IN, a1, a0, -sgn)
    v = lambda q: Vector(float(q[0]), float(q[1]), 0.0)  # noqa: E731
    po[0], po[2], pi_[0], pi_[2] = T_in, X_out, P, T_out
    w = Wire([ThreePointArc(*map(v, po)), Line(v(X_out), v(P)), ThreePointArc(*map(v, pi_)), Line(v(T_out), v(T_in))])
    roll = revolve(make_face(w), Axis.Y, 360)
    # フチ輪(内の円のトーラス)
    from build123d import Circle, Location

    wire = revolve(Location((float(C[0]), float(C[1]), 0.0)) * make_face(Circle(R_IN).wire()), Axis.Y, 360)
    # ベルの切り取り: 法線の線(T_in − T_out)よりリムの側を、回転体で取り除く
    e = 3.0
    q1, q2 = T_in - e * n, T_out + e * n
    poly = [q1, q2, q2 + 10 * t_rim, q1 + 10 * t_rim]
    cut = revolve(make_face(Wire.make_polygon([v(q) for q in poly], close=True)), Axis.Y, 360)
    bell = d["bell"] - cut
    bell = bell.solids()[0] if len(bell.solids()) == 1 else bell
    return bell, roll, wire, dict(sweep=math.degrees(sweep))


def placed_parts(M):
    """組立の姿勢(M: 設計の座標 → 組立、bell_place.apply)の [(名前, 形, 色)]。ベルはリムを切ったものを "bell03_bell_wall" の名前で
    (assy_with_valves.main が表示のベルを差し替える)。キャッシュ付き。"""
    import bell_place as BP
    from shape_cache import cached

    def make():
        bell, roll, wire, _ = build(design())
        return [bell, roll, wire]

    bell, roll, wire = cached("bell_rim", [R_OUT, WALL, X_C, Y_NEAR], Path(__file__), make)
    return [("bell03_bell_wall", BP.apply(bell, M), None), ("bell_rim_roll", BP.apply(roll, M), None), ("bell_rim_wire", BP.apply(wire, M), "#c0c0c0")]


def main() -> None:
    from ocp_vscode import Camera

    from bope_claude_cad.viewer import show

    d = design()
    f = lambda q: "(" + ", ".join(f"{x:.4f}" for x in q) + ")"  # noqa: E731
    print(f"centre C {f(d['C'])}; T_in {f(d['T_in'])} (inner, |C T_in| {np.linalg.norm(d['C'] - d['T_in']):.4f}); "
          f"T_out {f(d['T_out'])} (outer, |C T_out| {d['d_out']:.4f}, expected {R_IN}); normal {f(d['n'])}")
    print(f"outer circle R {R_OUT} x outer surface: {[f(h) for h in d['hits']]} -> X_out {f(d['X_out'])}, P {f(d['P'])}")
    print(f"T_out off the C-T_in normal: {abs(d['n'][0] * (d['T_out'] - d['C'])[1] - d['n'][1] * (d['T_out'] - d['C'])[0]):.5f}")
    bell, roll, wire, info = build(d)
    print(f"roll wraps {info['sweep']:.2f} deg; valid: bell {bell.is_valid}, roll {roll.is_valid}, wire {wire.is_valid}; "
          f"volumes: roll {roll.volume:.3f}, wire {wire.volume:.3f} (2 pi^2 R r^2 = {2 * math.pi**2 * d['C'][0] * R_IN**2:.3f})")
    show(bell, roll, wire, names=["bell03_bell_rimmed", "bell_rim_roll", "bell_rim_wire"], colors=["#d4b060", "#e0a020", "#c0c0c0"],
         reset_camera=Camera.KEEP)


if __name__ == "__main__":
    main()
