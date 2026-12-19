"""指掛け(finger_hook.py)を管体組立(植込組立 + ベル + 1番管 + ベルスクリュー)に置いて表示する。

点 P(2026-12-06 ユーザー指示): 平面 x = LINE_X とベル芯線の交点(断面円の中心)で、ベル平面の法線(-Z 側)を、
接線まわり(断面の面の中)に LINE_TILT_DEG 回して +Y 側へ倒した向きの線と、ベルの外面(-Z 側)の交点。
P でのベルの外面の法線(外向き)を置き方に使う(線は表示しない。2026-12-06)。

置き方(2026-12-06 ユーザー指示):
- 台の軸(球の中心を通り、台の平面に垂直な線 = 部品の Y 軸)を、P の法線に重ねる。部品の +Y = 外向きの法線
  (台が部品の -Y 側にあるので、台がベルの側になる)。
- 棒の軸(部品の X)を、交点でのベル芯線の接線の向きに合わせる(法線に直交するように射影。向きはそれまでの置き方と
  同じく組立の -X 側)。
- 法線の上の位置(暫定): 台の底面の中心(球の中心から部品の -Y へ BASE_OFFSET + BASE_T)を P に置く。

台座のブランク(finger_hook.seat_sketch の楕円、幅 SEAT_W・長さ SEAT_L)を、ベルの外面のコピーに wrap(surface_map の
section。縦横の長さを保つ)で巻き付ける。基準点 P、ブランクの +x(幅)= 部品の +X(棒の軸)。
台座 = その面に外向き(ベルから離れる側)へ SEAT_T の厚み。台と台座の干渉は、台座の表面(外側の面)で台を切ってなくす:
台座の面を内側へ SEAT_CUT_DEPTH まで延ばした切り取り用の形(台座の表面から内側)を台から引く。

ベル胴の補強板(cad/model202611/bell_assy/ocp/bell_body_plate.py)も一緒に出す(同じキャッシュから読む)。

    python3 cad/valves/ocp/warm.py run cad/basic_parts/ocp/finger_hook_on_assy.py [--bell-section [--bell-section-x X]]
    (warm を使わないなら uv run python cad/basic_parts/ocp/finger_hook_on_assy.py)
    --whole: 全モデル(cad/model202611/body_assy/main_slide/ocp/main_slide_fit.py の hook の連鎖)に指掛けを足して出す
             (ベル胴の補強板はその連鎖に入っているので、こちらでは足さない)。
    --bell-section: 台の φ3 のボルト孔の中心の X を通る平面(x 一定)とベル芯線の交点、そこでの接線、
                    接線に垂直な断面で切ったベルの外径を出す。--bell-section-x X で平面の x を指定する。
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (HERE, ROOT / "cad/bellscrew/ocp", ROOT / "cad/valves/ocp", ROOT / "cad/model202611/bell_assy/ocp"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))




LINE_X = -70.0  # 傾けた線の平面 x(台座の取り付け位置の起点。-80 → -70 2026-12-06)
LINE_TILT_DEG = 15.0  # 法線を +Y 側へ倒す角度(接線まわり)
LINE_LEN = 40.0
SEAT_T = 0.4  # 台座の厚さ(外向き)
SEAT_CUT_DEPTH = 5.0  # 台を切る形の、ベルの外面から内側への深さ
SEAT_LOCAL = 50.0  # 台座を貼る局所のベルの面を切り出す立方体の一辺
P_NORMAL_LEN = 10.0  # 点 P でのベルの外面の法線の長さ(報告の終点だけに使う)


def bell_point(M, xh):
    """平面 x = xh とベル芯線(組立に置いたもの)の交点の並び [(u, 点, 接線, 芯線)]。"""
    import sys as _sys

    import numpy as np

    import bell_place as BP

    _sys.path.insert(0, str(ROOT / "cad/bell03/ocp"))
    import bell03_surface as BS

    cl = BP.apply(BS.centerline(), M)
    n = 4001
    us = np.linspace(0, 1, n)
    xs = np.array([cl.position_at(u).X for u in us])
    out = []
    for i in range(n - 1):
        if (xs[i] - xh) * (xs[i + 1] - xh) <= 0 and xs[i] != xs[i + 1]:
            a, b = us[i], us[i + 1]
            for _ in range(60):
                m = (a + b) / 2
                if (cl.position_at(a).X - xh) * (cl.position_at(m).X - xh) <= 0:
                    b = m
                else:
                    a = m
            u = (a + b) / 2
            out.append((u, cl.position_at(u), cl.tangent_at(u), cl))
    return out


def tilted_line(M, quiet=False):
    """交点(断面円の中心)と、ベル平面の法線(-Z 側)を接線まわりに LINE_TILT_DEG 回して +Y 側へ倒した単位ベクトル。"""
    import math

    import numpy as np

    _, n = bell_plane(M)
    (u, p, t, cl), = bell_point(M, LINE_X)
    t = np.array(list(t))
    b = np.cross(n, t)  # 断面の面の中で n に直交する向き
    if b[1] < 0:
        b = -b  # +Y 側へ倒す
    a = math.radians(LINE_TILT_DEG)
    v = math.cos(a) * n + math.sin(a) * b
    q = np.array(list(p)) + LINE_LEN * v
    if not quiet:
        _tilted_line_report(p, u, cl, n, v, q, t)
    return p, v, t


def point_p(M, bell, quiet=False):
    """点 P、P でのベルの外面の外向きの単位法線、交点でのベル芯線の単位接線(どちらも numpy)。"""
    import math

    import numpy as np
    from build123d import Axis, Vector

    p, v, t = tilted_line(M, quiet)
    hits = [(q, nm) for q, nm in bell.find_intersection_points(Axis(tuple(p), tuple(v)))
            if 0 < (q - p).dot(Vector(*v)) <= LINE_LEN]
    for q, nm in hits if not quiet else []:
        print(f"  line x bell wall: ({q.X:.4f}, {q.Y:.4f}, {q.Z:.4f}), {(q - p).length:.4f} from the centre")
    q, nm = max(hits, key=lambda h: (h[0] - p).length)  # 外面 = 中心から遠い方
    nv = np.array(list(nm))
    if nv @ v < 0:
        nv = -nv  # 外向き
    e = np.array(list(q)) + P_NORMAL_LEN * nv
    if not quiet:
        print(f"point P ({q.X:.4f}, {q.Y:.4f}, {q.Z:.4f}), {(q - p).length:.4f} from the section centre; outward normal "
              f"({nv[0]:.5f}, {nv[1]:.5f}, {nv[2]:.5f}) ({math.degrees(math.acos(np.clip(nv @ v, -1, 1))):.3f} deg from the tilted line), "
              f"end ({e[0]:.4f}, {e[1]:.4f}, {e[2]:.4f})")
    return q, nv, t


def _tilted_line_report(p, u, cl, n, v, q, t):
    import math

    print(f"tilted line: start ({p.X:.3f}, {p.Y:.3f}, {p.Z:.3f}) (L {u * cl.length:.3f}), normal ({n[0]:.5f}, {n[1]:.5f}, {n[2]:.5f}), "
          f"tilted {LINE_TILT_DEG:g} deg about the tangent -> ({v[0]:.5f}, {v[1]:.5f}, {v[2]:.5f}) "
          f"(to the tangent {math.degrees(math.acos(abs(v @ t))):.3f} deg, to the normal {math.degrees(math.acos(v @ n)):.3f} deg), "
          f"end ({q[0]:.3f}, {q[1]:.3f}, {q[2]:.3f})")


def bell_plane(M):
    """ベル芯線の平面: (原点, 単位法線)。法線は組立の Z が負の側。"""
    import numpy as np

    n = M[:3, :3] @ np.array([0.0, 0.0, 1.0])
    n = n / np.linalg.norm(n)
    if n[2] > 0:
        n = -n
    return M[:3, 3].copy(), n


def placement_on_normal(M, bell):
    """台の軸 = P の法線、棒の軸 = ベル芯線の接線(法線に直交させる)、台の底面の中心 = P の Location。"""
    import math

    import numpy as np
    from build123d import Location, Plane

    import finger_hook as FH

    P, nv, t = point_p(M, bell)
    xa = -(t - (t @ nv) * nv)  # 接線を法線に直交させる。向きは組立の -X 側
    xa /= np.linalg.norm(xa)
    za = np.cross(xa, nv)  # 部品の Y = nv になるように(y = z × x)
    yc = -FH.PATH_R + (FH.ARC_R - FH.THICK - FH.ROD_D / 2)
    bottom = np.array([FH.ball_x(), yc - FH.BASE_OFFSET - FH.BASE_T, 0.0])  # 台の底面の中心(部品の座標)
    origin = np.array(list(P)) - (bottom[0] * xa + bottom[1] * nv + bottom[2] * za)
    loc = Location(Plane(origin=tuple(origin), x_dir=tuple(xa), z_dir=tuple(za)))
    ball = (loc * Location((FH.ball_x(), yc, 0))).position
    print(f"placement: part +Y = normal at P ({nv[0]:.5f}, {nv[1]:.5f}, {nv[2]:.5f}); part +X ({xa[0]:.5f}, {xa[1]:.5f}, {xa[2]:.5f}) "
          f"(tangent to the normal {math.degrees(math.acos(min(1.0, abs(t @ nv)))):.3f} deg, so +X is {math.degrees(math.acos(min(1.0, abs(xa @ t)))):.3f} deg "
          f"off the tangent); origin ({origin[0]:.3f}, {origin[1]:.3f}, {origin[2]:.3f}); ball centre ({ball.X:.3f}, {ball.Y:.3f}, {ball.Z:.3f}), "
          f"{(ball - P).length:.4f} from P along the normal")
    return loc


def hook_whole(M, branch, others):
    """--whole: 全モデルの hook の連鎖のあとに指掛けを足す。"""
    import importlib

    sys.path.insert(0, str(ROOT / "cad/model202611"))
    model_paths = importlib.import_module("model_paths")
    model_paths.add()
    import main_slide_fit as MSF

    branch, p0, n0, c0 = MSF.hook(M, branch, others)
    _, p1, n1, c1 = hook(M, branch, others, plate=False)
    # ベルのリムのフチ巻き(2026-12-12、cad/model202611/bell_assy/ocp/bell_rim.py)。表示のベルはリムを切ったものに差し替わる
    sys.path.insert(0, str(ROOT / "cad/model202611/bell_assy/ocp"))
    import bell_rim as BR

    rim = BR.placed_parts(M)
    p0, n0, c0 = p0 + p1 + [s for _, s, _ in rim], n0 + n1 + [n for n, _, _ in rim], c0 + c1 + [c for _, _, c in rim]
    # model_a103 の部品への差し替え(2026-12-19、cad/model202611/valve_assy/a103_parts/ocp/a103_parts.py)。同じ名前の部品は表示のときに差し替わる
    sys.path.insert(0, str(ROOT / "cad/model202611/valve_assy/a103_parts/ocp"))
    import a103_parts as AP

    ap = AP.parts(list(others) + list(zip(n0, p0)))
    return branch, p0 + [s for _, s, _ in ap], n0 + [n for n, _, _ in ap], c0 + [c for _, _, c in ap]


def hook(M, branch, others, plate=True):
    import finger_hook as FH

    bell = dict(others)["bell03_bell_wall"]
    loc = placement_on_normal(M, bell)
    ps = FH.parts()
    shapes, names, colors = [loc * s for _, s, _ in ps], [n for n, _, _ in ps], [c for _, _, c in ps]
    q0, _, _ = point_p(M, bell, quiet=True)
    sb = FH.seat_sketch().bounding_box()
    from build123d import Location

    yc = -FH.PATH_R + (FH.ARC_R - FH.THICK - FH.ROD_D / 2)
    c = (loc * Location((FH.ball_x(), yc - FH.BASE_OFFSET - FH.BASE_T, 0))).position  # 楕円の中心(GProp の重心は楕円で不正確)
    print(f"seat sketch: part x {sb.min.X:.3f}..{sb.max.X:.3f} y {sb.min.Y:.3f}..{sb.max.Y:.3f} z {sb.min.Z:.3f}..{sb.max.Z:.3f}; "
          f"assembly centre ({c.X:.4f}, {c.Y:.4f}, {c.Z:.4f}), "
          f"to P {(c - q0).length:.1e}")
    sf = seat_face(M, bell)
    _, nv, _ = point_p(M, bell, quiet=True)
    seat, cutter = seat_solids(sf, nv)
    sb = seat.bounding_box()
    print(f"seat: valid {seat.is_valid}, volume {seat.volume:.4f} (face area x t {sf.area * SEAT_T:.4f}), "
          f"bbox x {sb.min.X:.3f}..{sb.max.X:.3f} y {sb.min.Y:.3f}..{sb.max.Y:.3f} z {sb.min.Z:.3f}..{sb.max.Z:.3f}; "
          f"cutter valid {cutter.is_valid}")
    i = names.index("finger_hook_base")
    before = shapes[i].volume
    shapes[i] = (shapes[i] - cutter).clean()
    print(f"base cut by the seat surface: volume {before:.4f} -> {shapes[i].volume:.4f} (removed {before - shapes[i].volume:.4f}), "
          f"valid {shapes[i].is_valid}, solids {len(shapes[i].solids())}")
    shapes.append(seat)
    names.append("finger_hook_seat")
    colors.append("#e0a0a0")
    if "--bell-section" in sys.argv:
        bell_section_report(M, bell, loc)
    if plate:
        shapes.append(body_plate(M, bell))
        names.append("bell_body_plate")
        colors.append("#c8a050")
    return branch, shapes, names, colors


def bell_section_report(M, bell, loc):
    """--bell-section: 台の φ3 のボルト孔の中心の X の平面とベル芯線の交点・接線、その断面のベルの外径。"""
    import math
    import sys as _sys

    import numpy as np
    from build123d import Face, Plane, Pos

    import bell_place as BP
    import finger_hook as FH

    _sys.path.insert(0, str(ROOT / "cad/bell03/ocp"))
    import bell03_surface as BS

    yc = -FH.PATH_R + (FH.ARC_R - FH.THICK - FH.ROD_D / 2)
    holes = [(loc * Pos(FH.ball_x(), yc, z)).position for z in (FH.BOLT_Z, -FH.BOLT_Z)]
    xh = holes[0].X
    if "--bell-section-x" in _sys.argv:
        xh = float(_sys.argv[_sys.argv.index("--bell-section-x") + 1])
    print(f"bell section: base bolt holes (phi {FH.BOLT_BASE_D:g}) centres " + ", ".join(
        f"({h.X:.3f}, {h.Y:.3f}, {h.Z:.3f})" for h in holes) + f"; plane x = {xh:.4f}")
    cl_d = BS.centerline()
    cl = BP.apply(cl_d, M)
    n = 4001
    us = np.linspace(0, 1, n)
    xs = np.array([cl.position_at(u).X for u in us])
    roots = []
    for i in range(n - 1):
        if (xs[i] - xh) * (xs[i + 1] - xh) <= 0 and xs[i] != xs[i + 1]:
            a, b = us[i], us[i + 1]
            for _ in range(60):
                m = (a + b) / 2
                if (cl.position_at(a).X - xh) * (cl.position_at(m).X - xh) <= 0:
                    b = m
                else:
                    a = m
            roots.append((a + b) / 2)
    L_tab, D_tab = BS.read_ld(BS.LD_CSV)
    for u in roots:
        p, t = cl.position_at(u), cl.tangent_at(u)
        L = u * cl.length  # 芯線の始め(リム)からの長さ
        sec = bell & Face.make_rect(400, 400, Plane(origin=p, z_dir=t))
        faces = sorted(sec.faces(), key=lambda f: f.distance_to(p)) if sec.faces() else []
        if not faces:
            print(f"  u {u:.6f}: no section")
            continue
        f = faces[0]
        pts = [w.position_at(k / 360) for w in [f.outer_wire()] for k in range(360)]
        r = np.array([(q - p).length for q in pts])
        ri = None
        if f.inner_wires():
            ri = np.array([(f.inner_wires()[0].position_at(k / 360) - p).length for k in range(360)])
        d_in = float(np.interp(L, L_tab, D_tab))
        print(f"  intersection ({p.X:.3f}, {p.Y:.3f}, {p.Z:.3f}), L {L:.3f} from the rim (of {cl.length:.3f}); "
              f"tangent ({t.X:.5f}, {t.Y:.5f}, {t.Z:.5f}) ({math.degrees(math.acos(min(1.0, abs(t.X)))):.2f} deg from X)")
        print(f"    section normal to the tangent: outer diameter {2 * r.mean():.4f} (min {2 * r.min():.4f}, max {2 * r.max():.4f})"
              + (f", inner {2 * ri.mean():.4f}" if ri is not None else "")
              + f"; table D(L) {d_in:.4f} + 2 x wall {BP.WALL:g} = {d_in + 2 * BP.WALL:.4f}")


def seat_face(M, bell):
    """台座のブランクの楕円をベルの外面に wrap した面(厚さなし)と、検査結果。"""
    import numpy as np
    from build123d import Box, Ellipse, Pos

    import finger_hook as FH
    from claude_cad.surface_map import SeatParams, check_mapping, map_outline
    from shape_cache import cached

    P, nv, t = point_p(M, bell, quiet=True)
    xa = -(t - (t @ nv) * nv)
    xa /= np.linalg.norm(xa)
    # P を含むベルの外面(外向きの法線が nv の面)。ベル全体の大きな面のままだと平面との交線が取れないことがあるので、
    # P のまわりの立方体(一辺 SEAT_LOCAL)で切り出した局所の面に貼る
    whole = min(bell.faces(), key=lambda f: f.distance_to(P))
    fn = np.array(list(whole.normal_at(P)))
    cut = whole & Pos(*P) * Box(SEAT_LOCAL, SEAT_LOCAL, SEAT_LOCAL)
    face = min(cut.faces(), key=lambda f: f.distance_to(P))
    print(f"  local bell face: {len(cut.faces())} face(s), area {face.area:.3f}, P on it {face.distance_to(P):.1e}")
    outline = Ellipse(FH.SEAT_W / 2, FH.SEAT_L / 2).face()  # XY 平面、中心が原点(= 基準点)、x 方向が幅
    params = SeatParams(point=tuple(P), x_dir=tuple(map(float, xa)), thickness=0.4, mode="wrap", wrap_method="section")
    rep = {}

    def build():
        faces = map_outline(face, outline, params)
        rep.update(check_mapping(outline, faces, params))
        rep["long_axis"] = params.extra.get("long_axis")
        return faces[0]

    key = [np.round(list(P), 6).tolist(), np.round(xa, 6).tolist(), FH.SEAT_W, FH.SEAT_L, SEAT_LOCAL, "wrap section local"]
    f = cached("finger_hook_seat_face", key, __file__, build)
    b = f.bounding_box()
    print(f"seat face: base face normal at P {np.round(fn, 5).tolist()} (dot nv {fn @ nv:.6f}), "
          f"valid {f.is_valid}, area {f.area:.4f} (blank {outline.area:.4f}, ratio {f.area / outline.area:.4f}), "
          f"P on the face {f.distance_to(P):.1e}, bbox x {b.min.X:.3f}..{b.max.X:.3f} y {b.min.Y:.3f}..{b.max.Y:.3f} "
          f"z {b.min.Z:.3f}..{b.max.Z:.3f}")
    if rep:
        print(f"  wrap report: long axis {rep.get('long_axis')}, width worst {rep.get('width_worst', 0):.4f}, "
              f"widths {rep.get('widths')}, warnings {rep.get('warnings')}")
    return f


def seat_solids(face, nv):
    """台座(外向きに SEAT_T)と、台を切る形(台座の表面から内側へ SEAT_T + SEAT_CUT_DEPTH)。"""
    import numpy as np
    from build123d import Solid

    sign = 1.0 if np.array(list(face.normal_at(face.center()))) @ nv >= 0 else -1.0
    seat = Solid.thicken(face, sign * SEAT_T)
    inner = Solid.thicken(face, -sign * SEAT_CUT_DEPTH)
    cutter = (seat + inner).clean()
    return seat, cutter


def body_plate(M, bell):
    """ベル胴の補強板(bell_body_plate.hook と同じキャッシュ。入力が同じなら読むだけ)。"""
    import numpy as np

    import bell_body_plate as BBP
    from shape_cache import cached, fingerprint

    built = []
    plate = cached("bell_body_plate_step", [np.round(np.asarray(M, float), 9).tolist(), fingerprint(bell)], BBP.__file__,
                   lambda: built.append(1) or BBP.build_plate(M, bell))
    print(f"body plate: {'built' if built else 'from the cache'}; valid {plate.is_valid}, volume {plate.volume:.3f}")
    return plate


def main() -> None:
    import assy_with_valves as AW

    AW.main(hook=hook_whole if "--whole" in sys.argv else hook)


if __name__ == "__main__":
    main()
