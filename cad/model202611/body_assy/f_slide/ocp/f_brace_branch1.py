"""F管抜差の外管 2 と 1番管の間の支柱(2026-12-12、管体組立のレベル)。

- 位置: 平面 x = XB(ベルの曲げ内側の円の中心の x、bell_place.BELL_X = 5)。
- 支柱の軸: その平面の中で、外管 2 の断面の中心 A と 1番管の断面の中心 B を結ぶ線(どちらの管も、ここでは軸がほぼ X 向き)。
  P1 = 外管 2 の外面と軸の交点、P2 = 1番管の外面と軸の交点。
- 座: 標準の支柱座のブランク(cad/braces/ocp/brace_plate_blank.blank_face、楕円 18 × 6)を、長手を管の周方向にして、
  円筒(軸 X、半径 = 断面の外面の半径)に厳密に巻き付け(brace_plate_wrap.seat_on_cylinder)、外側へ T_SEAT の厚み。
  1番管はテーパーだが、座の軸方向の幅 6 の中では円筒とみなす。(surface_map の wrap は、長さ 18 を半径 7 前後に巻くと
  面が 0.15〜0.23 浮いたのでやめた。)
- 芯: cad/braces/ocp/brace_core(菱形断面の回転体、両端 φ3.5・中央 φ5)。長さ = |P1 P2| − 2·T_SEAT、
  両端の平らな面が座の外面の頂点(P1・P2 から外へ T_SEAT)に接する。

    uv run python cad/model202611/body_assy/f_slide/ocp/f_brace_branch1.py   (ビューアの記録 output/viewer_registry の外管 2・1番管で単独に作って出す)
    全体の表示は main_slide_fit の hook に入っている。
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "model202611")))
import model_paths  # noqa: E402

ROOT = model_paths.add()
sys.path.insert(0, str(ROOT / "cad/braces/ocp"))
sys.path.insert(0, str(ROOT / "cad/tubes/ocp"))

T_SEAT = 0.7  # 座の厚さ(cad/braces の支柱組立の例と同じ)
COLOR_SEAT, COLOR_CORE = "#d4b060", "#c8c8c8"
NAMES = ("f_brace_branch1_seat_tube", "f_brace_branch1_seat_branch1", "f_brace_branch1_core")


def xb():
    import bell_place as BP

    return float(BP.BELL_X)


def section_loops(shape, x):
    """shape と平面 x の交線を、閉じた輪ごとの点列 [(N, 3)] にする。"""
    from build123d import Plane, Wire

    sec = shape.intersect(Plane(origin=(x, 0, 0), z_dir=(1, 0, 0)))
    edges = sec.edges() if sec is not None else []
    loops = []
    for w in Wire.combine(edges):
        loops.append(np.array([tuple(w.position_at(t)) for t in np.linspace(0, 1, 721)]))
    return loops


def outer_loop_near(shape, x, ref):
    """平面 x の断面のうち、中心が ref に一番近い管の外面の輪(点列)。"""
    loops = sorted(((np.linalg.norm(L.mean(axis=0) - ref), L) for L in section_loops(shape, x)), key=lambda t: t[0])
    near = [L for d, L in loops if d < loops[0][0] + 5.0]  # 同じ管の外面と内面
    return max(near, key=lambda L: np.linalg.norm(L - L.mean(axis=0), axis=1).mean())


def axis_and_contacts(tube, branch, x, dx=3.0):
    """支柱の軸と、2 つの管の局所の円筒(中心・軸・半径)と、外面との交点。
    外管 2: 軸 X、半径 outer_tube.OD / 2、中心は断面 x の外面の輪の中心。
    1番管: x ± dx の断面の外面の輪の中心を結んだ線を局所の軸 t に、軸から外面の輪の点までの最小距離を半径に。"""
    from outer_tube import OD

    A = outer_loop_near(tube, x, np.zeros(3) + [x, 0, 0]).mean(axis=0)  # 断面に外管 2 しかない
    r1 = OD / 2
    c0 = outer_loop_near(branch, x, A).mean(axis=0)
    ca, cb = (outer_loop_near(branch, x + s, c0).mean(axis=0) for s in (-dx, dx))
    t = (cb - ca) / np.linalg.norm(cb - ca)
    Lb = outer_loop_near(branch, x, c0)
    r2 = float(np.min(np.linalg.norm(np.cross(Lb - ca, t), axis=1)))
    # 支柱の軸: 平面 x の中で、外管 2 の中心 A から 1番管の局所の軸へ(平面 x と軸の交点 B)
    B = ca + ((x - ca[0]) / t[0]) * t
    u = (B - A) / np.linalg.norm(B - A)
    P1 = A + r1 * u
    # 線 A + s·u と 1番管の円筒(軸 ca + w·t、半径 r2)の交点のうち A に近い方
    w0, w1 = A - ca - ((A - ca) @ t) * t, u - (u @ t) * t
    a, b, c = w1 @ w1, 2 * (w0 @ w1), w0 @ w0 - r2 * r2
    s_hit = (-b - np.sqrt(b * b - 4 * a * c)) / (2 * a)
    P2 = A + s_hit * u
    return A, B, u, t, P1, P2, r1, r2


def build(tube, branch, x=None, t=T_SEAT):
    """[(名前, 形)] と情報。tube = 外管 2、branch = 1番管の壁。"""
    from brace_core import brace_core
    from brace_plate_wrap import seat_on_cylinder
    from build123d import Location, Plane

    x = xb() if x is None else x
    A, B, u, tb, P1, P2, r1, r2 = axis_and_contacts(tube, branch, x)
    seats = []
    # 円筒に厳密に巻き付ける。局所の座標: 原点 = 軸の上の点、x = 支柱の向き(軸に垂直な成分)、z = 管軸
    cb = B + ((P2 - B) @ tb) * tb  # P2 の真下の軸の点
    for c, d, ax, r in ((A, u, np.array([1.0, 0.0, 0.0]), r1), (cb, -u, tb, r2)):
        xd = d - (d @ ax) * ax
        seat, _ = seat_on_cylinder(r, 0.0, 0.0, t)
        seats.append(Location(Plane(origin=tuple(c), x_dir=tuple(xd / np.linalg.norm(xd)), z_dir=tuple(ax))) * seat)
    L = float(np.linalg.norm(P2 - P1) - 2 * t)
    pl = Plane(origin=tuple(P1 + t * u), x_dir=(1.0, 0.0, 0.0), z_dir=tuple(u))
    core = Location(pl) * brace_core(L)
    lst = lambda v: [float(q) for q in v]  # noqa: E731  (キャッシュに numpy の配列は書けない)
    info = dict(x=x, A=lst(A), B=lst(B), u=lst(u), tb=lst(tb), P1=lst(P1), P2=lst(P2), r1=float(r1), r2=float(r2), core_len=L)
    return list(zip(NAMES, (*seats, core))), info


def parts(tube, branch):
    """キャッシュ付きの build。戻り値 ([(名前, 形)], 情報)。"""
    import shape_cache as SC

    x = xb()
    return SC.cached("f_brace_branch1", [x, T_SEAT], Path(__file__), lambda: build(tube, branch, x, T_SEAT))


def report(ps, info):
    f = lambda v: "(" + ", ".join(f"{q:.3f}" for q in v) + ")"  # noqa: E731
    print(f"F brace (outer tube 2 - branch 1) at x = {info['x']:g}: tube centre {f(info['A'])} r {info['r1']:.3f}, branch 1 centre {f(info['B'])} r {info['r2']:.3f} axis ({', '.join(f'{q:.4f}' for q in info['tb'])}), "
          f"axis {f(info['u'])}; surfaces P1 {f(info['P1'])} -> P2 {f(info['P2'])} ({np.linalg.norm(np.subtract(info['P2'], info['P1'])):.3f}), "
          f"core length {info['core_len']:.3f} (seats t {T_SEAT})")
    for n, sh in ps:
        print(f"  {n}: valid {sh.is_valid}, volume {sh.volume:.3f}")


def main() -> None:
    from build123d import import_brep
    from ocp_vscode import Camera

    from bope_claude_cad.viewer import show

    reg = ROOT / "output/viewer_registry"
    tube = import_brep(str(reg / "f_slide_outer_tube2.brep"))
    branch = import_brep(str(reg / "bell03_branch1_wall.brep"))
    ps, info = parts(tube, branch)
    report(ps, info)
    show(tube, branch, *[s for _, s in ps], names=["f_slide_outer_tube2", "bell03_branch1_wall", *[n for n, _ in ps]],
         colors=["#c8c8c8", "#e0a020", COLOR_SEAT, COLOR_SEAT, COLOR_CORE], reset_camera=Camera.KEEP)


if __name__ == "__main__":
    main()
