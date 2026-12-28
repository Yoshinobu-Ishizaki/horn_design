"""F管抜差まわりの支柱(管体組立のレベル)。2 本の管の間に、標準の支柱座 2 枚と支柱芯を立てる。

支柱(BRACES):
- f_brace_mouthpipe(2026-12-12): 外管 1 と吹込管(太い端の直線、φ12.8)の間。平面 x = 外管 1 のつばの端面から管軸に沿って
  MP_FROM_COLLAR(15)の所。
- f_brace_loop_branch1(2026-12-25): 外管 1 の下を通る U2・U3 をつなぐ桂 ferrule_f_loop_3 と 1番管(上の直線)の間。平面 x = 桂の幅の中心。
- f_brace_slide_loop(2026-12-25): 外管 2 と、その下の U1(+X に開く)の底の側(y −182)を留める桂 ferrule_f_loop_1 の間。平面 x = 桂の幅の中心。
- brace_mouthpipe_ferrule12(2026-12-12): 1番管と 2番管の桂(ferrule_branch12)と吹込管(太い端の直線)の間。平面 x = 桂の幅の中心
  (ferrule_branch12.JOINT_X = 25)。桂の半径は ferrule_branch12.OD / 2(飾りの外)。表 LATE_BRACES(main_slide_fit の hook で作る)。
- 2026-12-25: 新しい F ループにあわせて、f_brace_branch1・f_brace_routes・brace_ms2_f1 はやめた(git の履歴)。

F管1 と 1番管の背合わせ支柱(PARALLEL_B2B、parallel_b2b()):
- f_brace_tube1_branch1(2026-12-25): F管1 の底へ入る曲線の x = X_TUBE1_BRANCH1(80)の点 C と 1番管の間。C での F管1 の接線に直交する平面で
  1番管を切った断面の中心へ向かう線の上。外面の間は 1.4(f_loop.BOTTOM_CP で決めた)で、座 0.7 が 2 枚の背合わせ(厚さ = 間 / 2)。

背合わせ支柱(BACK_TO_BACK、座 2 枚を直接張り合わせる。芯なし):
- f_brace_route_r_bell(2026-12-12): f_route_r とベル胴の間。f_route_r がベル平面の中でベルに沿う区間(オフセット曲線、y −10〜−50)の
  平面 y = Y_ROUTE_R_BELL(−30)。芯線と平面の交点 C・接線 T、C からベルの外面への最近点 Q、向き n = (Q − C)/|Q − C|
  (T とほぼ直交)。管の表面とベルの外面の間は 1.400 で、座 0.7 の 2 枚が外面の頂点で接する(厚さ = 間 / 2)。
  管の側: 局所の円筒(軸 C + w·T、半径 6.4)に seat_on_cylinder。ベルの側: surface_map の wrap(長さを保つ)で、基準点 Q、
  長手 = 管の周方向 T × n に写した輪郭で、ベルの外面を管の側へ t 厚くした殻を切り抜く(座の内面 = ベルの外面)。

- f_brace_route_bell(2026-12-12): F管3(f_route)とベル胴の間。平面 y は f_brace_route_r_bell と同じ(−30)。間 1.3997 → 座 0.6998 ずつ。

2 本の円筒の背合わせ支柱(BACK_TO_BACK_CYL、back_to_back_cyl()):
- brace_st_l34_bb1(2026-12-12): 桂 ferrule_st_l34(bb34 の L 字管の始まり、軸 X)と Bb 第 1 抜差の左の外管 Bb1_outer_tube_L
  (軸 Y)の間。2 本の管の外面の円筒面(半径 6.8)の軸の共通垂線の上。胴どうしの間 1.4 → 座 0.7 ずつ。座はそれぞれの管の
  周方向に長く巻く(2 本の軸が直交するので、2 枚は十字に重なって頂点で接する)。桂の飾りとの重なりは問題なし(ユーザー)。
- brace_bb2l_bb3r・brace_bb2r_bb1l・brace_f2l_f3r・brace_f2r_f1l(2026-12-12): 第 2 抜差の外管と隣の第 3・第 1 の外管(Bb・F とも)。
  軸は平行(Y)で間 15、外面の間 1.4 → 座 0.7 ずつ。平面 y = 第 2 の外管のつば(リング)の端面から V2_RING_FROM 10(15 から変更)。
- brace_f1_ferrules・brace_bb1_ferrules・brace_f3_ferrules・brace_bb3_ferrules(2026-12-12): 第 1・第 3 抜差組立(Bb・F)。中管と頭管を
  つなぐ 2 つの桂 *_ferrule_L・R(軸 Y、軸の間 20、胴の外面の間 6.4)。平面 y = 桂の中管側(+Y)の端面から SLIDE_FERRULE_FROM 4。
  座 T_SEAT 0.7 ずつと芯(長さ 5.0)。
- brace_f3_bow(2026-12-12、BOW_SELF、bow_self_brace()): F 第 3 抜差組立。頭管 F3_bow の中で、y が最も小さいあたりで離れた 2 か所が
  近づく所(芯線に沿って BOW_SEP 以上離れた 2 点の距離が最小の所、外面の間 3.4)。芯の軸は 2 点を結ぶ線(両方の接線に直交)、座 0.7 と芯。
- brace_bb1r_f1r・brace_bb3l_f3l(2026-12-12): Bb と F の第 1 の右どうし・第 3 の左どうしを Z の向きに。軸の間 17、外面の間 3.4 →
  座 T_SEAT 0.7 ずつと芯(長さ 2.0)。平面 y = 外管のつば(リング)の端面から V13_RING_FROM 20。

管とベルの芯のある支柱(TUBE_BELL、tube_bell_brace()):
- brace_v4u_bell(2026-12-12): Bb の戻りの U(第 4 の 1 階右下からの U、v4_f1_315_U)とベル胴。芯線の全部とベルの最近接位置
  (U の曲がりの中で、両端の桂から離れている)。芯の軸は U の芯線に直交する平面の中(= ベルの面の法線)。U 側は通常の座、
  ベル側は wrap の座で長手をベルの周方向(流れの向きに直角)に。芯の端面と座の面の多少の傾きは許す。
- brace_f3_bell(2026-12-12): F管3(f_route)のつなぎ 2 とベル胴。brace_v4u_bell に対応させる。芯の軸は F管3 の芯線の点 C から
  ベルの壁への垂線(= ベルの面の法線、F管3 の接線とは直交しない)。C は、上から見た芯の軸の向きが brace_v4u_bell と Y 軸について
  対称になる点(normal_xy_point)。ベル側の芯の端面は座に平ら、F管3 側は円錐を伸ばして座の表面の円筒で斜めに切る。

主管抜差の外管 1 と F管1 の支柱(brace_ms1_f1、2026-12-12、ms1_f1_brace()。main_slide_fit の hook で作る):
- 芯の軸: 外管 1 の軸の上の点 X0 を通り、外管の軸(つばの側 +X)と角 MS1_F1_A(35°)をなして −Z へ倒し、外管の軸のまわりに
  +Y の方へ B 回した線。F管1(f_route_r の芯線)の点 Q と交わり、Q での F管1 の接線と直角になるように X0 と B を決める
  (Q を芯線の上で動かすと、接線に垂直な平面と外管の軸の交点が X0、X0 → Q の向きの A が決まる。A(Q) = 35° を brentq で。
  外管の範囲(つばの端面から 0〜38)に収まる解)。
- F管1 側: 通常の座(局所の円筒、半径 6.4、長手は周方向)。芯の端面が座の頂点に接する。
- 芯: 基準の長さ = F管1 側の座の頂点から、芯の軸と外管側の座の表面(半径 6.8 + 0.7)の交点まで。その長さの菱形断面
  (両端 φ3.5・中央 φ5)で、外管側の円錐は角度を保ったまま座の表面を越えるまでまっすぐ伸ばし、座の表面の円筒で斜めに切る(core_extended)。
- 外管側: 楕円の座(18 × 6)を長手を管軸にそろえて巻き付け(seat_on_cylinder、ブランクを 90° 回す)。周方向は芯の軸の向き、
  管軸の位置は、つばの側の端が芯の端面の一番つば側の点から MS1_SEAT_OUT(1)出るところ(芯の軸と外面の交点を中心にしたら、つばにかぶった)。

作り方(brace()):
- 管ごとの局所の円筒: 平面 x ± DX の断面の外面の輪の中心を結ぶ線を軸、軸から平面 x の外面の輪までの最小距離を半径に
  (寸法がわかっている管は半径を与える: 外管 outer_tube.OD / 2 = 6.8、吹込管の太い側 BORE_OUT / 2 + WALL_MP = 6.4)。
- 支柱の軸: 平面 x の中で、管 a の軸の点 A から管 b の軸の点 B へ。P1・P2 = その線と 2 つの円筒の外面の交点。
- 座: 標準の支柱座のブランク(cad/braces/ocp/brace_plate_blank.blank_face、楕円 18 × 6)を、長手を管の周方向にして
  局所の円筒に厳密に巻き付け(brace_plate_wrap.seat_on_cylinder)、外側へ T_SEAT の厚み。1番管はテーパーだが、座の
  軸方向の幅 6 の中では円筒とみなす。(surface_map の wrap は、長さ 18 を半径 7 前後に巻くと面が 0.15〜0.23 浮いたのでやめた。)
- 芯: cad/braces/ocp/brace_core(菱形断面の回転体、両端 φ3.5・中央 φ5)。長さ = |P1 P2| − 2·T_SEAT、
  両端の平らな面が座の外面の頂点(P1・P2 から外へ T_SEAT)に接する。

    uv run python cad/model202611/body_assy/f_slide/ocp/f_slide_braces.py
    (ビューアの記録 output/viewer_registry の管で作って、支柱と相手の管だけを出す。全体の表示は f_slide_fit の hook に入っている)
"""

from __future__ import annotations

import re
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
DX = 3.0  # 局所の軸を求める断面の間隔(± DX)
MP_FROM_COLLAR = 15.0  # 外管 1 と吹込管の支柱: 外管 1 のつばの端面から管軸に沿って
CUT_T = 2.0  # 背合わせ支柱のベル側の座を切り抜く型の厚さ(面の両側へ)
Y_ROUTE_R_BELL = -30.0  # f_route_r とベル胴の背合わせ支柱の平面の y(2026-12-12 ユーザー指定)
X_TUBE1_BRANCH1 = 80.0  # F管1 と 1番管の背合わせ支柱の、F管1 の芯線の上の点の x(2026-12-25 ユーザー指定「X=80 ぐらい」)
COLOR_SEAT, COLOR_CORE = "#d4b060", "#c8c8c8"
# 支柱: 名前 → (管 a, 管 b)。a は外管(つばの端面と管軸を使う)
BRACES = {
    "f_brace_mouthpipe": ("f_slide_outer_tube1", "mouthpipe_wall"),
    "f_brace_loop_branch1": ("ferrule_f_loop_3", "bell03_branch1_wall"),
    "f_brace_slide_loop": ("f_slide_outer_tube2", "ferrule_f_loop_1"),
}
# 名前 → (管 a の芯線, f_route_r の辺の番号, 管 a, 管 b, x)
PARALLEL_B2B = {"f_brace_tube1_branch1": ("f_route_r_centerline", 3, "f_route_r_wall", "bell03_branch1_wall", X_TUBE1_BRANCH1)}
# 桂(1番管と 2番管の継ぎ目、main_slide_fit の hook で作る)ができてから立てる支柱。main_slide_fit から parts(..., table=LATE_BRACES, b2b={})
LATE_BRACES = {
    "brace_mouthpipe_ferrule12": ("ferrule_branch12", "mouthpipe_wall"),
}


def radius_of(name):
    """寸法がわかっている管の外半径(なければ None で、断面から測る)。"""
    if "outer_tube" in name:  # 外管(F管抜差・主管抜差・Bb/F の抜差)
        from outer_tube import OD

        return OD / 2
    if name.startswith("ferrule_") and name not in ("ferrule_branch12",):  # 共通の桂(cad/tubes/ocp/ferrule.py)の胴
        from ferrule import OD as FOD

        return FOD / 2
    if re.fullmatch(r"(Bb|F)\d_ferrule_[LR]", name):  # 抜差の中管と頭管の継ぎ目の桂(共通の桂の胴)
        from ferrule import OD as FOD

        return FOD / 2
    if name == "ferrule_branch12":
        import ferrule_branch12 as BF

        return BF.OD / 2
    if name in ("f_route_wall", "f_route_r_wall"):  # 内径 12.0・板厚 0.4 の管(branch2_u.const_d_tube)
        return 6.4
    if name == "mouthpipe_wall":
        import mouthpipe_try as MT

        return MT.BORE_OUT / 2 + MT.WALL_MP
    return None


def section_loops(shape, x):
    """shape と平面 x の交線を、閉じた輪ごとの点列 [(N, 3)] にする。"""
    from build123d import Plane, Wire

    sec = shape.intersect(Plane(origin=(x, 0, 0), z_dir=(1, 0, 0)))
    edges = sec.edges() if sec is not None else []
    return [np.array([tuple(w.position_at(t)) for t in np.linspace(0, 1, 721)]) for w in Wire.combine(edges)]


def outer_loop_near(shape, x, ref):
    """平面 x の断面のうち、中心が ref に一番近い管の外面の輪(点列)。"""
    loops = sorted(((np.linalg.norm(L.mean(axis=0) - ref), L) for L in section_loops(shape, x)), key=lambda t: t[0])
    near = [L for d, L in loops if d < loops[0][0] + 5.0]  # 同じ管の外面と内面
    return max(near, key=lambda L: np.linalg.norm(L - L.mean(axis=0), axis=1).mean())


def local_cylinder(shape, x, ref, r=None, dx=DX):
    """(軸と平面 x の交点 C, 軸の向き t(+X 側), 半径)。"""
    c0 = outer_loop_near(shape, x, ref).mean(axis=0)
    ca, cb = (outer_loop_near(shape, x + s, c0).mean(axis=0) for s in (-dx, dx))
    t = (cb - ca) / np.linalg.norm(cb - ca)
    if r is None:
        L = outer_loop_near(shape, x, c0)
        r = float(np.min(np.linalg.norm(np.cross(L - ca, t), axis=1)))
    return ca + ((x - ca[0]) / t[0]) * t, t, float(r)


def line_cylinder(A, u, C, t, r):
    """線 A + s·u と円筒(軸 C + w·t、半径 r)の交点の s(小さい順)。"""
    w0, w1 = A - C - ((A - C) @ t) * t, u - (u @ t) * t
    a, b, c = w1 @ w1, 2 * (w0 @ w1), w0 @ w0 - r * r
    q = np.sqrt(b * b - 4 * a * c)
    return (-b - q) / (2 * a), (-b + q) / (2 * a)


def brace(name, sa, sb, x, ra=None, rb=None, t=T_SEAT, ref=None):
    """管 sa・sb の間、平面 x の支柱。ref: 管 a の断面を選ぶ点(None なら sa の外形の中心)。([(名前, 形)] 3 つ, 情報)。"""
    bb = sa.bounding_box(optimal=False)
    ref = np.array([x, (bb.min.Y + bb.max.Y) / 2, (bb.min.Z + bb.max.Z) / 2]) if ref is None else np.asarray(ref, float)
    A, ta, ra = local_cylinder(sa, x, ref, ra)
    B, tb, rb = local_cylinder(sb, x, A, rb)
    return brace_between(name, A, ta, ra, B, tb, rb, t, x)


def brace_between(name, A, ta, ra, B, tb, rb, t, x):
    """管 a(軸 A + w·ta、半径 ra)の点 A から管 b(軸 B + w·tb、半径 rb)の点 B へ向かう線の上の支柱。brace() と brace_cross() から。"""
    from brace_core import brace_core
    from brace_plate_wrap import seat_on_cylinder
    from build123d import Location, Plane

    u = (B - A) / np.linalg.norm(B - A)
    P1 = A + line_cylinder(A, u, A, ta, ra)[1] * u  # A は管 a の中: 正の側の交点
    P2 = A + line_cylinder(A, u, B, tb, rb)[0] * u  # 管 b の手前の面
    seats = []
    for P, C, ax, r, d in ((P1, A, ta, ra, u), (P2, B, tb, rb, -u)):
        c = C + ((P - C) @ ax) * ax  # P の真下の軸の点
        xd = d - (d @ ax) * ax
        seat, _ = seat_on_cylinder(r, 0.0, 0.0, t)
        seats.append(Location(Plane(origin=tuple(c), x_dir=tuple(xd / np.linalg.norm(xd)), z_dir=tuple(ax))) * seat)
    L = float(np.linalg.norm(P2 - P1) - 2 * t)
    core = Location(Plane(origin=tuple(P1 + t * u), x_dir=(1.0, 0.0, 0.0), z_dir=tuple(u))) * brace_core(L)
    lst = lambda v: [float(q) for q in v]  # noqa: E731  (キャッシュに numpy の配列は書けない)
    info = dict(name=name, x=float(x), A=lst(A), ta=lst(ta), ra=ra, B=lst(B), tb=lst(tb), rb=rb, u=lst(u), P1=lst(P1), P2=lst(P2), core_len=L)
    return list(zip((f"{name}_seat_a", f"{name}_seat_b", f"{name}_core"), (*seats, core))), info


X_MP_BELL = 12.25  # 吹込管とベルの背合わせ支柱の平面 x: 上から見てレバー 1(x 19.5〜26)とレバー 2(x −1.5〜5)の間の中間(2026-12-12)
BACK_TO_BACK = {
    # 名前 → (管の芯線, 管, ベル, 平面の y、または ("x", 平面の x))
    "f_brace_route_r_bell": ("f_route_r_centerline", "f_route_r_wall", "bell03_bell_wall", Y_ROUTE_R_BELL),
    "f_brace_route_bell": ("f_route_centerline", "f_route_wall", "bell03_bell_wall", Y_ROUTE_R_BELL),  # F管3 とベル胴(y は F管1 の背合わせと同じ)
    # 吹込管(受け口の側、X の向きに走る)とベル。吹込管は細くなるので半径はその場の断面から測る(radius_of は太い端の値)
    "brace_mouthpipe_bell": ("mouthpipe_centerline", "mouthpipe_wall", "bell03_bell_wall", ("x", X_MP_BELL)),
}


def local_outer_r(tube, C, T):
    """管 tube の、芯線の点 C(接線 T)で切った断面の外面の半径(C に近い輪の最大半径)。"""
    from build123d import Plane

    sec = tube.intersect(Plane(origin=tuple(C), z_dir=tuple(T)))
    pts = np.array([tuple(e @ k) for e in sec.edges() for k in np.linspace(0, 1, 181)])
    r = np.linalg.norm(pts - C, axis=1)
    return float(r[r < 20].max())


def back_to_back(name, cl, tube_r, bell, y, tube=None):
    """背合わせ支柱。([(名前, 形)] 2 つ, 情報)。cl = 管の芯線、bell = ベルの壁。y = 平面の y、または ("x", 平面の x)。
    tube_r が None なら、管 tube の断面からその場の外半径を測る。"""
    from brace_plate_blank import blank_face
    from brace_plate_wrap import seat_on_cylinder
    from build123d import Location, Plane, Vertex
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape

    from claude_cad.surface_map import SeatParams, make_cutter

    if isinstance(y, (tuple, list)):
        pl = Plane(origin=(y[1], 0, 0), z_dir=(1, 0, 0))
    else:
        pl = Plane(origin=(0, y, 0), z_dir=(0, 1, 0))
    hit = cl.intersect(pl).vertices()
    if isinstance(y, (tuple, list)) and len(hit) > 1:  # 吹込管は平面 x を 2 度通る: ベルに近い方
        hit = [min(hit, key=lambda v: v.distance_to(bell))]
    assert len(hit) == 1, f"{name}: 芯線と平面 {y} の交点が {len(hit)} 個"
    C = np.array(tuple(hit[0]))
    ts = np.linspace(0.0, 1.0, 4001)
    u0 = ts[int(np.argmin([(cl @ t - hit[0].center()).length for t in ts]))]
    u0 = min(np.linspace(max(0.0, u0 - 1 / 4000), min(1.0, u0 + 1 / 4000), 2001), key=lambda t: (cl @ t - hit[0].center()).length)
    T = np.array(tuple(cl.tangent_at(u0)))
    T /= np.linalg.norm(T)
    if tube_r is None:
        tube_r = local_outer_r(tube, C, T)
    d = BRepExtrema_DistShapeShape(Vertex(*C).wrapped, bell.wrapped)
    d.Perform()
    q = d.PointOnShape2(1)
    Q = np.array([q.X(), q.Y(), q.Z()])
    n = (Q - C) / np.linalg.norm(Q - C)
    gap = float(np.linalg.norm(Q - C) - tube_r)
    t = gap / 2
    side = np.cross(T, n)
    side /= np.linalg.norm(side)
    # 管の側
    nx = n - (n @ T) * T
    seat_a, _ = seat_on_cylinder(tube_r, 0.0, 0.0, t)
    seat_a = Location(Plane(origin=tuple(C), x_dir=tuple(nx / np.linalg.norm(nx)), z_dir=tuple(T))) * seat_a
    # ベルの側: ベルの外面そのものを管の側へ t 厚くした殻を、wrap で写した輪郭の型(面の両側へ厚くした形)で切り抜く
    # (wrap の面に直接厚みを付けると、面が 0.07 浮き、厚みの向きもベルの中へ向いた)
    from build123d import Solid

    face = min(bell.faces(), key=lambda f: f.distance_to(Vertex(*Q)))
    prm = SeatParams(point=tuple(Q), x_dir=tuple(side), thickness=CUT_T, mode="wrap", long_axis="x")
    cutter, rep_b = make_cutter(face, blank_face(), prm)
    if rep_b.get("width_worst", 0.0) > 1.0:  # ベルの面全体を切った線を誤ってたどった: 座のまわりの面だけでやり直す(2026-12-29)
        face = local_patch(face, Q)
        cutter, rep_b = make_cutter(face, blank_face(), prm)
        assert rep_b.get("width_worst", 0.0) <= 1.0, f"{name}: ベル側の座の幅が合わない"
    nq = face.normal_at(Vertex(*Q).center())
    sgn = 1.0 if (np.array(tuple(nq)) @ -n) > 0 else -1.0  # 面の法線が管の側(−n)を向くなら +
    shell = Solid.thicken(face, sgn * t)
    sol = shell & cutter
    sol = sol.solids()[0] if len(sol.solids()) == 1 else sol
    lst = lambda v: [float(x) for x in v]  # noqa: E731
    info = dict(name=name, y=list(y) if isinstance(y, (tuple, list)) else float(y), tube_r=float(tube_r), C=lst(C), T=lst(T), Q=lst(Q), n=lst(n), gap=gap, t=t,
                width_worst=float(rep_b.get("width_worst", 0.0)), surface_dev=float(rep_b.get("surface_dev", 0.0)), warnings=list(map(str, rep_b.get("warnings", []))))
    return [(f"{name}_seat_a", seat_a), (f"{name}_seat_b", sol)], info


V13_RING_FROM = 20.0  # Bb と F の第 1 の右どうし・第 3 の左どうしの支柱: 外管のつば(リング)の端面からの距離(2026-12-12 ユーザー指定)
SLIDE_FERRULE_FROM = 4.0  # 第 1・第 3 抜差(Bb・F)の 2 つの桂の支柱: 桂の中管側(+Y)の端面からの距離(2026-12-12 ユーザー指定)
V2_RING_FROM = 10.0  # 第 2 抜差の外管と隣の外管の支柱: 第 2 の外管のつば(リング)の端面からの距離(2026-12-12 ユーザー指定。15 → 10、Bb 第 1 左の外管で brace_st_l34_bb1 の座と重なった)
BACK_TO_BACK_CYL = {
    # 名前 → (管 a, 管 b[, 平面])。平面を渡さなければ 2 本の軸の共通垂線の上。軸が平行なときは平面 ("ring", 距離) を渡す:
    # 管 a(第 2 の外管、軸 Y、つばが −Y の端)のつばの端面から +Y へ距離の平面 y の上で、管 a の軸の点から管 b の軸へ垂直に
    "brace_st_l34_bb1": ("ferrule_st_l34", "Bb1_outer_tube_L"),
    # 第 2 抜差の外管と隣の第 1・第 3 の外管(軸の間 15、外面の間 1.4。2026-12-12)
    "brace_bb2l_bb3r": ("Bb2_outer_tube_L", "Bb3_outer_tube_R", ("ring", V2_RING_FROM)),
    "brace_bb2r_bb1l": ("Bb2_outer_tube_R", "Bb1_outer_tube_L", ("ring", V2_RING_FROM)),
    "brace_f2l_f3r": ("F2_outer_tube_L", "F3_outer_tube_R", ("ring", V2_RING_FROM)),
    "brace_f2r_f1l": ("F2_outer_tube_R", "F1_outer_tube_L", ("ring", V2_RING_FROM)),
    # Bb と F の第 1 の右どうし・第 3 の左どうしを Z の向きに(軸の間 17、外面の間 3.4 → 座 T_SEAT と芯。2026-12-12)
    "brace_bb1r_f1r": ("Bb1_outer_tube_R", "F1_outer_tube_R", ("ring", V13_RING_FROM), "core"),
    "brace_bb3l_f3l": ("Bb3_outer_tube_L", "F3_outer_tube_L", ("ring", V13_RING_FROM), "core"),
    # 第 1・第 3 抜差組立(Bb・F): 中管と頭管をつなぐ 2 つの桂(軸 Y、軸の間 20、胴の外面の間 6.4 → 座 T_SEAT と芯 5.0。2026-12-12)
    "brace_f1_ferrules": ("F1_ferrule_L", "F1_ferrule_R", ("tube_end", SLIDE_FERRULE_FROM), "core"),
    "brace_bb1_ferrules": ("Bb1_ferrule_L", "Bb1_ferrule_R", ("tube_end", SLIDE_FERRULE_FROM), "core"),
    "brace_f3_ferrules": ("F3_ferrule_L", "F3_ferrule_R", ("tube_end", SLIDE_FERRULE_FROM), "core"),
    "brace_bb3_ferrules": ("Bb3_ferrule_L", "Bb3_ferrule_R", ("tube_end", SLIDE_FERRULE_FROM), "core"),
}


def cylinder_axis(shape, r, near):
    """shape の半径 r の円筒面のうち near に一番近いものの軸 (点, 単位ベクトル)。"""
    from build123d import GeomType, Vertex
    from OCP.BRepAdaptor import BRepAdaptor_Surface

    fs = [f for f in shape.faces() if f.geom_type == GeomType.CYLINDER and abs(BRepAdaptor_Surface(f.wrapped).Cylinder().Radius() - r) < 1e-6]
    assert fs, f"半径 {r} の円筒面がない"
    f = min(fs, key=lambda f: f.distance_to(Vertex(*near)))
    ax = BRepAdaptor_Surface(f.wrapped).Cylinder().Axis()
    p, d = ax.Location(), ax.Direction()
    return np.array([p.X(), p.Y(), p.Z()]), np.array([d.X(), d.Y(), d.Z()])


def back_to_back_cyl(name, sa, ra, sb, rb, y=None, core=False, t_seat=T_SEAT):
    """2 本の円筒の背合わせ支柱。y: 平面 y(軸が平行な 2 本、BACK_TO_BACK_CYL の ("ring", 距離) から)。([(名前, 形)] 2 つ, 情報)。"""
    from brace_plate_wrap import seat_on_cylinder
    from build123d import Location, Plane

    ca = np.array(tuple(sa.bounding_box().center()))
    cb = np.array(tuple(sb.bounding_box().center()))
    pa, da = cylinder_axis(sa, ra, cb)
    pb, db = cylinder_axis(sb, rb, ca)
    if y is None:  # 共通垂線: pa + s·da と pb + w·db の最近点
        w0 = pa - pb
        a, b, c, d, e = da @ da, da @ db, db @ db, da @ w0, db @ w0
        den = a * c - b * b
        s_, w_ = (b * e - c * d) / den, (a * e - b * d) / den
        Pa, Pb = pa + s_ * da, pb + w_ * db
    else:  # 平面 y の上の管 a の軸の点から、管 b の軸へ垂直に(軸が平行)
        Pa = pa + ((y - pa[1]) / da[1]) * da
        Pb = pb + ((Pa - pb) @ db) * db
    n = (Pb - Pa) / np.linalg.norm(Pb - Pa)
    gap = float(np.linalg.norm(Pb - Pa) - ra - rb)
    t = t_seat if core else gap / 2  # 芯ありは座 T_SEAT と芯(長さ gap − 2t)、なしは間を 2 枚の座で埋める
    seats = []
    for P, ax, r, x in ((Pa, da, ra, n), (Pb, db, rb, -n)):
        seat, _ = seat_on_cylinder(r, 0.0, 0.0, t)
        seats.append(Location(Plane(origin=tuple(P), x_dir=tuple(x), z_dir=tuple(ax))) * seat)
    lst = lambda v: [float(q) for q in v]  # noqa: E731
    info = dict(name=name, cyl=True, Pa=lst(Pa), da=lst(da), ra=float(ra), Pb=lst(Pb), db=lst(db), rb=float(rb), n=lst(n), gap=gap, t=t, y=None if y is None else float(y))
    out = [(f"{name}_seat_a", seats[0]), (f"{name}_seat_b", seats[1])]
    if core:
        from brace_core import brace_core

        L = gap - 2 * t
        info["core_len"] = float(L)
        out.append((f"{name}_core", Location(Plane(origin=tuple(Pa + (ra + t) * n), x_dir=tuple(da), z_dir=tuple(n))) * brace_core(L)))
    return out, info


TUBE_BELL = {
    # 名前 → (管の芯線, ベルの壁, 管の外半径, 辺)。辺 "u_min_x": 芯線のうち U(x が最も小さい点を含む辺と前後の辺)、
    # "all": 芯線の全部。その辺とベルの最近接位置
    # Bb の戻りの U(第 4 の 1 階右下 → 中管、v4_f1_315_U、内径 12.0・板厚 0.4)とベル。最近接は U の曲がりの中(2026-12-12)
    "brace_v4u_bell": ("v4_f1_315_U_centerline", "bell03_bell_wall", 6.4, "all"),
    # F管3(f_route)のつなぎ 2 とベル。brace_v4u_bell に対応させて、y 30 の手前で間が同じ 9.253 になる点。芯の軸は F管3 の接線に直交(2026-12-12)
    # 芯の軸はベルの面の法線(C からベルへの垂線)で、F管3 の側の芯の端は座の表面で斜めに切る(2026-12-12 ユーザー指定。C は前のまま)
    # 位置は、上から見た芯の軸の向きが brace_v4u_bell と Y 軸について対称(+X からの角度が 180° − brace_v4u_bell の角度)になる点(2026-12-12 ユーザー指定)
    "brace_f3_bell": ("f_route_centerline", "bell03_bell_wall", 6.4, ("normal_xy", 3, ("mirror", "brace_v4u_bell"))),
}


# 軸が X と交わる外管(Bb 第 3 の左の外管は軸 Y)と、X に沿う管の支柱: 名前 → (外管, 管 b, 平面 x)。
# 外管の円筒の軸の上の点 A は、管 b の平面 x の断面の中心 B の真横(A → B が外管の軸と直角)
CROSS_BRACES = {
    "brace_bb3l_branch1": ("Bb3_outer_tube_L", "bell03_branch1_wall", -45.0),  # Bb 第 3 の左の外管と 1番管(2026-12-12 ユーザー指定 x = −45)
}


def brace_cross(name, sa, ra, sb, x, t=T_SEAT):
    """CROSS_BRACES の支柱。管 b の断面は、2 つの形の最短距離の点の近くの輪を使う。"""
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape

    d = BRepExtrema_DistShapeShape(sa.wrapped, sb.wrapped)
    d.Perform()
    q = d.PointOnShape2(1)
    B, tb, rb = local_cylinder(sb, x, np.array([x, q.Y(), q.Z()]))
    Pa, da = cylinder_axis(sa, ra, B)
    A = Pa + ((B - Pa) @ da) * da
    return brace_between(name, A, da, ra, B, tb, rb, t, x)


# 頭管の中で、離れた 2 か所が近づく所の支柱(2026-12-12): 名前 → (頭管の部品名, 抜差のモジュール)
BOW_SELF = {
    "brace_f3_bow": ("F3_bow", "valve3_f3_slide"),  # F 第 3 の頭管の、y が最も小さいあたりで 2 か所が近づく所(外面の間 3.4055)
    "brace_bb3_bow": ("Bb3_bow", "valve3_bb3_slide"),  # Bb 第 3 の頭管で 2 か所が一番近づく所(2026-12-12)
}
BOW_R = 6.4  # 頭管の外半径(外径 12.8)
BOW_SEP = 40.0  # 芯線に沿ってこれより離れた 2 点どうしの距離で探す


def bow_centerline(mod_name):
    """抜差のモジュール(valve3_f3_slide など、f_slide.build_free の頭管)の頭管の芯線(ワールド)。bb_slide._trimmed_bow と同じ置き方。"""
    import importlib

    import bb_slide as S
    import f_slide as F
    from build123d import Edge, Plane, Pos, Wire, mirror
    from valve_row import VALVES

    m = importlib.import_module(mod_name)
    if hasattr(m, "BOW"):  # F の抜差(f_slide.build_free): (部品, 情報, meta)
        _, info, meta = m.build()
        j, y_j, bow_name, mirror_, z = meta["j"], info["y_j"], m.BOW, m.MIRROR, F.Z_F
    else:  # Bb 第 3(bb_slide.parts6): (部品, 情報, 頭管の長さ, j, d, need)、頭管 b3bow を反転
        _, info, _, j, _, _ = m.build()
        y_j, bow_name, mirror_, z = info["y_b"], "b3bow", True, S.Z_B
    e2, _, (p_in, q_in, q_out, p_out), _ = S.bow_axis(bow_name)
    e1 = Edge.make_line((p_in[0], p_in[1] - j, 0), (*q_in, 0))
    e3 = Edge.make_line((*q_out, 0), (p_out[0], p_out[1] - j, 0))
    w = Pos(-S.PITCH / 2, 0, 0) * Wire([e1, e2, e3])
    if mirror_:
        w = Wire(mirror(w, Plane.YZ).edges())
    w = Pos(VALVES[m.VALVE], y_j + j, z) * w
    return w if isinstance(w, Wire) else w.wires()[0]


def bow_self_brace(name, w, r=BOW_R, t=T_SEAT):
    """頭管の芯線 w の、芯線に沿って BOW_SEP より離れた 2 点の距離が最も小さくなる所の支柱。([(名前, 形)] 3 つ, 情報)。
    芯の軸は 2 点を結ぶ線(両方の接線に直交)。座は通常の座(局所の円筒、長手は周方向)、芯は座の頂点の間。"""
    from brace_core import brace_core
    from brace_plate_wrap import seat_on_cylinder
    from build123d import Location, Plane
    from scipy.optimize import minimize

    L = w.length
    s = np.linspace(0.0, 1.0, 1601)
    P = np.array([tuple(w @ q) for q in s])
    D = np.linalg.norm(P[:, None, :] - P[None, :, :], axis=2)
    D[np.abs(s[:, None] - s[None, :]) * L < BOW_SEP] = np.inf
    i, k = np.unravel_index(int(np.argmin(D)), D.shape)  # 一番近づく所(F 第 3 では y が最も小さいあたり)
    i, k = int(min(i, k)), int(max(i, k))
    h = 2 * (s[1] - s[0])  # 粗い点の両隣の範囲で詰める(範囲を限らないと 2 点が同じ点に寄る)
    res = minimize(lambda x: float(np.linalg.norm(np.array(tuple(w @ x[0])) - np.array(tuple(w @ x[1])))), [s[i], s[k]],
                   method="L-BFGS-B", bounds=[(s[i] - h, s[i] + h), (s[k] - h, s[k] + h)], options=dict(ftol=1e-15, gtol=1e-12))
    sa, sb = res.x
    A, B_ = np.array(tuple(w @ sa)), np.array(tuple(w @ sb))
    Ta, Tb = (np.array(tuple(w % q)) for q in (sa, sb))
    Ta, Tb = Ta / np.linalg.norm(Ta), Tb / np.linalg.norm(Tb)
    n = (B_ - A) / np.linalg.norm(B_ - A)
    gap = float(np.linalg.norm(B_ - A) - 2 * r)
    from brace_core import L_MIN

    if gap - 2 * t < L_MIN:  # 頭管の外面の間は決まりで 3.4 ちょうど(芯 2.0 = 最小)。足りない分は座を薄くする
        assert gap - 2 * t > L_MIN - 0.01, f"{name}: 外面の間 {gap:.4f} で芯が最小 {L_MIN} に足りない"
        t = (gap - L_MIN) / 2
    seats = []
    for C, T, d in ((A, Ta, n), (B_, Tb, -n)):
        x = d - (d @ T) * T
        seat, _ = seat_on_cylinder(r, 0.0, 0.0, t)
        seats.append(Location(Plane(origin=tuple(C), x_dir=tuple(x / np.linalg.norm(x)), z_dir=tuple(T))) * seat)
    Lc = gap - 2 * t
    core = Location(Plane(origin=tuple(A + (r + t) * n), x_dir=tuple(Ta), z_dir=tuple(n))) * brace_core(Lc)
    lst = lambda v: [float(q) for q in v]  # noqa: E731
    info = dict(name=name, bow=True, A=lst(A), B=lst(B_), Ta=lst(Ta), Tb=lst(Tb), n=lst(n), gap=gap, core_len=float(Lc), t=float(t),
                perp=[float(np.degrees(np.arccos(abs(n @ Ta)))), float(np.degrees(np.arccos(abs(n @ Tb))))], arc=[float(sa * L), float(sb * L)])
    return [(f"{name}_seat_a", seats[0]), (f"{name}_seat_b", seats[1]), (f"{name}_core", core)], info


def u_edges(cl):
    """芯線の U の辺: x が最も小さい点を含む辺(U の曲線)と、その前後の辺(U の両脚の直線)。"""
    E = cl.edges()
    k = min(range(len(E)), key=lambda i: E[i].bounding_box(optimal=False).min.X)
    return E[max(k - 1, 0):k + 2]


def bell_circ_dir(face, Q):
    """ベルの外面の点 Q での周方向(断面の円の接線)。面の 2 本の等パラメータ曲線のうち曲率半径の小さい方。
    座の長手をこれに向けると、長手はベルの流れの向き(もう 1 本の曲線)に直角になる(2026-12-12 ユーザー指定)。"""
    from OCP.BRep import BRep_Tool
    from OCP.GeomAPI import GeomAPI_ProjectPointOnSurf
    from OCP.GeomLProp import GeomLProp_CLProps
    from OCP.gp import gp_Dir, gp_Pnt

    srf = BRep_Tool.Surface_s(face.wrapped)
    u, v = GeomAPI_ProjectPointOnSurf(gp_Pnt(*Q), srf).LowerDistanceParameters()
    res = []
    for iso, par in ((srf.UIso(u), v), (srf.VIso(v), u)):
        cp = GeomLProp_CLProps(iso, par, 2, 1e-9)
        D = gp_Dir()
        cp.Tangent(D)
        res.append((cp.Curvature(), np.array([D.X(), D.Y(), D.Z()])))
    res.sort(key=lambda r: -r[0])
    return res[0][1], 1.0 / res[0][0], res[1][1]  # 周方向, 断面の半径, 流れの向き(もう 1 本の曲線の接線)


def perp_gap_point(e, bell, tube_r, gap):
    """辺 e の上の点 C(e の始まりから y の頂点までの間)で、C での接線 T に直交する平面とベルの壁の交線のうち C に一番近い点 Q までの
    間(|Q − C| − tube_r)が gap になるもの。(C, T, Q)。間は始まり(ベルに近い)から頂点へ増える(2026-12-12、F管3 のつなぎ 2 で確かめた)。"""
    from build123d import Plane, Vertex
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from scipy.optimize import brentq

    def at(s):
        C = np.array(tuple(e @ s))
        T = np.array(tuple(e % s))
        T /= np.linalg.norm(T)
        sec = bell.intersect(Plane(origin=tuple(C), z_dir=tuple(T)))
        eds = sec.edges() if hasattr(sec, "edges") else [x for sh in sec for x in sh.edges()]
        best = None
        for ed in eds:
            d = BRepExtrema_DistShapeShape(Vertex(*C).wrapped, ed.wrapped)
            d.Perform()
            if best is None or d.Value() < best[0]:
                q = d.PointOnShape2(1)
                best = (d.Value(), np.array([q.X(), q.Y(), q.Z()]))
        return C, T, best[1], best[0] - tube_r

    ts = np.linspace(0.0, 1.0, 2001)
    s_top = float(ts[int(np.argmax([(e @ s).Y for s in ts]))])
    s = brentq(lambda s: at(s)[3] - gap, 0.05, s_top, xtol=1e-10)
    return at(s)[:3]


def point_at_y(e, y):
    """辺 e が、始まりから進んで初めて平面 y と交わる点と、そこでの接線。(C, T)"""
    from scipy.optimize import brentq

    ts = np.linspace(0.0, 1.0, 401)
    d = np.array([(e @ s).Y - y for s in ts])
    i = int(np.flatnonzero(d[:-1] * d[1:] <= 0)[0])
    s = brentq(lambda s: (e @ s).Y - y, ts[i], ts[i + 1], xtol=1e-12)
    T = np.array(tuple(e % s))
    return np.array(tuple(e @ s)), T / np.linalg.norm(T)


def foot_on_bell(C, bell):
    """C からベルの壁への垂線の足。"""
    from build123d import Vertex
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape

    d = BRepExtrema_DistShapeShape(Vertex(*C).wrapped, bell.wrapped)
    d.Perform()
    q = d.PointOnShape2(1)
    return np.array([q.X(), q.Y(), q.Z()])


def normal_xy_point(e, bell, target):
    """辺 e の上の点 C(始まりから y の頂点まで)で、C からベルへの垂線(= ベルの面の法線)を上(Z)から見た向きが +X から target 度に
    なるもの。(C, T, Q)。向きは C が頂点へ進むと単調に減る(2026-12-12、F管3 のつなぎ 2 で確かめた)。"""
    from scipy.optimize import brentq

    def at(s):
        C = np.array(tuple(e @ s))
        T = np.array(tuple(e % s))
        T /= np.linalg.norm(T)
        Q = foot_on_bell(C, bell)
        return C, T, Q, float(np.degrees(np.arctan2(Q[1] - C[1], Q[0] - C[0])))

    ts = np.linspace(0.0, 1.0, 2001)
    s_top = float(ts[int(np.argmax([(e @ s).Y for s in ts]))])
    s = brentq(lambda s: at(s)[3] - target, 0.05, s_top, xtol=1e-10)
    return at(s)[:3]


def local_patch(face, Q, size=60.0):
    """面 face の、点 Q を中心とする立方体(1 辺 size)の中の部分のうち、Q を含む 1 枚。ベルの面全体のままだと、座の断面の平面で切った線が
    離れた所まで続いて、正しくたどれない所があった(model202701 の brace_f_loop_bell、y −48。2026-12-29)。"""
    from build123d import Box, Pos

    q = tuple(map(float, Q))
    fs = [f for f in (face & (Pos(*q) * Box(size, size, size))).faces() if f.is_inside(q, 1e-3)]
    if not fs:
        raise ValueError(f"local_patch: 点 {q} を含む面がない")
    return fs[0]


def tube_bell_brace(name, cl, tube_r, bell, t=T_SEAT, edges="u_min_x", at=None):
    """管(芯線 cl の U、外半径 tube_r)とベルの間の、芯のある支柱(2026-12-12)。([(名前, 形)] 3 つ, 情報)。
    最近接位置: U の芯線とベルの壁の最短距離の 2 点 C(芯線)・Q(ベルの外面)。芯の軸 n = (Q − C)/|Q − C| は C での芯線の接線 T に
    直交する平面の中(最短距離の条件)で、Q でのベルの面の法線でもある(ベルの芯線の接線とは、ベルの広がりの分だけ直角からずれる)。
    管の側: 局所の円筒(軸 C + w·T、半径 tube_r)に seat_on_cylinder(長手は管の周方向)。
    ベルの側: wrap(基準点 Q、長手 = ベルの周方向)の輪郭の型で、ベルの外面を管の側へ t 厚くした殻を切り抜く(座の内面 = ベルの外面)。
    芯: brace_core、管の側の座の頂点 C + (tube_r + t)·n から、ベルの側の座の表面 Q − t·n まで。端面と座の面の多少の傾きは許す。"""
    from brace_core import brace_core
    from brace_plate_blank import blank_face
    from brace_plate_wrap import seat_on_cylinder
    from build123d import Location, Plane, Solid, Vertex, Wire
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape

    from claude_cad.surface_map import SeatParams, make_cutter

    if at is not None and at[0] == "normal_xy":  # ("normal_xy", 辺の番号, 角度): 芯の軸はベルの面の法線で、上から見て +X から角度
        C, T, Q = normal_xy_point(cl.edges()[at[1]], bell, at[2])
    elif at is not None and at[0] == "normal_y":  # ("normal_y", 辺の番号, y): 芯線が平面 y と交わる点から、ベルへの垂線(2026-12-28、model202701)
        C, T = point_at_y(cl.edges()[at[1]], at[2])
        Q = foot_on_bell(C, bell)
    elif at is not None:  # ("gap" | "normal", 辺の番号, 間): 芯線の上で、接線に直交する平面の中のベルまでの間が指定の値になる点
        C, T, Q = perp_gap_point(cl.edges()[at[1]], bell, tube_r, at[2])
        if at[0] == "normal":  # 芯の軸はベルの面の法線: C からベルの壁への垂線の足を Q に(2026-12-12)
            Q = foot_on_bell(C, bell)
    else:
        es = u_edges(cl) if edges == "u_min_x" else cl.edges()
        d = BRepExtrema_DistShapeShape(Wire(es).wrapped, bell.wrapped)
        d.Perform()
        p, q = d.PointOnShape1(1), d.PointOnShape2(1)
        C, Q = np.array([p.X(), p.Y(), p.Z()]), np.array([q.X(), q.Y(), q.Z()])
        e = min(es, key=lambda x: x.distance_to(Vertex(*C)))
        ts = np.linspace(0.0, 1.0, 4001)
        s0 = ts[int(np.argmin([(e @ s - Vertex(*C).center()).length for s in ts]))]
        s0 = min(np.linspace(max(0.0, s0 - 1 / 4000), min(1.0, s0 + 1 / 4000), 2001), key=lambda s: (e @ s - Vertex(*C).center()).length)
        T = np.array(tuple(e % s0))
        T /= np.linalg.norm(T)
    n = (Q - C) / np.linalg.norm(Q - C)
    normal = at is not None and at[0] in ("normal", "normal_xy", "normal_y")
    cT = float(n @ T)
    nx = n - cT * T
    sp = float(np.linalg.norm(nx))  # 芯の軸と管の軸のなす角の sin(直交なら 1)
    s_hit = tube_r / sp  # C から芯の軸に沿って管の外面まで
    gap = float(np.linalg.norm(Q - C) - s_hit)  # 芯の軸に沿った、管の外面からベルの外面まで
    # 管の側: 芯の軸と管の外面の交点の真下の管軸の点を中心に、局所の円筒(軸 T)へ巻く
    seat_a, _ = seat_on_cylinder(tube_r, 0.0, 0.0, t)
    seat_a = Location(Plane(origin=tuple(C + s_hit * cT * T), x_dir=tuple(nx / sp), z_dir=tuple(T))) * seat_a
    # ベルの側(back_to_back と同じ作り方。長手はベルの周方向)
    face = min(bell.faces(), key=lambda f: f.distance_to(Vertex(*Q)))
    circ, r_bell, merid = bell_circ_dir(face, Q)
    if at is not None and at[0] == "normal_y":  # 長手は管の接線に直角(背合わせの座と同じ)。周方向だと wrap の断面がベルの離れた所にもかかって、形にならない所があった
        circ = np.cross(T, n)
        face = local_patch(face, Q)
    circ = circ - (circ @ n) * n
    circ /= np.linalg.norm(circ)
    cutter, rep_b = make_cutter(face, blank_face(), SeatParams(point=tuple(Q), x_dir=tuple(circ), thickness=CUT_T, mode="wrap", long_axis="x"))
    nq = np.array(tuple(face.normal_at(Vertex(*Q).center())))
    sgn = 1.0 if (nq @ -n) > 0 else -1.0  # 面の法線が管の側(−n)を向くなら +
    seat_b = Solid.thicken(face, sgn * t) & cutter
    seat_b = seat_b.solids()[0] if len(seat_b.solids()) == 1 else seat_b
    # 芯
    if normal:  # ベル側の端面は座の表面に平ら。管の側は円錐を伸ばして、座の表面(半径 tube_r + t の円筒)で斜めに切る(ms1_f1_brace と同じ)
        from build123d import Cylinder

        Qs = Q - t * n
        Ps = C + ((tube_r + t) / sp) * n
        L = float(np.linalg.norm(Qs - Ps))
        A = float(np.degrees(np.arccos(abs(cT))))  # 芯の軸と管の軸のなす角
        ext = (D_END_CORE / 2) / np.tan(np.radians(A)) + 1.0
        core = Location(Plane(origin=tuple(Qs), x_dir=tuple(nx / sp), z_dir=tuple(-n))) * core_extended(L, ext)
        core = core - Location(Plane(origin=tuple(C - 100 * T), z_dir=tuple(T))) * Cylinder(tube_r + t, 200, align=None)
        core = core.solids()[0] if len(core.solids()) == 1 else core
    else:
        L = gap - 2 * t
        core = Location(Plane(origin=tuple(C + (tube_r + t) * n), x_dir=tuple(T), z_dir=tuple(n))) * brace_core(L)
    lst = lambda v: [float(x) for x in v]  # noqa: E731
    nb = np.array(tuple(face.normal_at(Vertex(*Q).center())))
    info = dict(name=name, tube_bell=True, C=lst(C), T=lst(T), Q=lst(Q), n=lst(n), perp=float(np.degrees(np.arccos(abs(n @ T)))),
                bell_normal_angle=float(np.degrees(np.arccos(min(1.0, abs(n @ nb) / np.linalg.norm(nb))))),
                circ=lst(circ), r_bell=float(r_bell), circ_merid=float(np.degrees(np.arccos(abs(circ @ merid) / np.linalg.norm(merid)))), tube_r=float(tube_r), gap=gap, core_len=float(L),
                width_worst=float(rep_b.get("width_worst", 0.0)), surface_dev=float(rep_b.get("surface_dev", 0.0)), warnings=list(map(str, rep_b.get("warnings", []))))
    return [(f"{name}_seat_a", seat_a), (f"{name}_seat_b", seat_b), (f"{name}_core", core)], info


MS1_F1_A = 34.0  # 主管抜差の外管 1 と F管1 の支柱: 芯の軸と外管の軸(+X)のなす角(2026-12-12 ユーザー指定。35 → 34、外管側の座がつばに近すぎた)
MS1_SEAT_OUT = 1.0  # 外管側の座のつば側の端を、芯の端面のつば側の点からこれだけ出す(2026-12-12 ユーザー指定)


D_END_CORE, D_MID_CORE = 3.5, 5.0  # brace_core と同じ


def core_extended(L, ext):
    """brace_core(L) と同じ菱形断面(軸 Z、z = 0〜L、両端 φ3.5・中央 φ5)で、z = L の側の円錐を角度を保ったまま ext だけ伸ばした回転体。"""
    from build123d import Axis, Plane, Polyline, make_face, revolve

    r0, r1, h = D_END_CORE / 2, D_MID_CORE / 2, L / 2
    r_ext = r0 - (r1 - r0) / h * ext
    assert r_ext > 0, "伸ばした先で半径が 0 以下"
    prof = make_face(Plane.XZ * Polyline((0, 0), (r0, 0), (r1, h), (r0, L), (r_ext, L + ext), (0, L + ext), close=True))
    return revolve(prof, Axis.Z)


def ms1_f1_brace(name, cl, e, ax, ot_len, A=MS1_F1_A, r_t=6.8, r_f=6.4, t=T_SEAT):
    """主管抜差の外管 1(つばの端面 e、管軸 ax = つば → 先、長さ ot_len)と F管1(芯線 cl)の支柱。([(名前, 形)] 3 つ, 情報)。"""
    from brace_plate_blank import blank_face
    from brace_plate_wrap import seat_on_cylinder
    from build123d import Cylinder, Location, Plane, Rot
    from scipy.optimize import brentq

    e, ax = np.asarray(e, float), np.asarray(ax, float) / np.linalg.norm(ax)
    up = -ax  # 外管の軸の +X(つばの側)

    def sol(u):
        Q = np.array(tuple(cl @ u))
        T = np.array(tuple(cl % u))
        T /= np.linalg.norm(T)
        lam = ((Q - e) @ T) / (ax @ T)  # 接線に垂直な平面(Q を通る)と外管の軸の交点 X0 = e + lam·ax
        X0 = e + lam * ax
        v = (Q - X0) / np.linalg.norm(Q - X0)
        return Q, T, X0, v, lam, float(np.degrees(np.arccos(np.clip(v @ up, -1, 1))))

    us = np.linspace(0.0, 0.5, 2001)
    vals = [sol(u) for u in us]
    cand = [(us[k], us[k + 1]) for k in range(len(us) - 1)
            if (vals[k][5] - A) * (vals[k + 1][5] - A) < 0 and 0 <= vals[k][4] <= ot_len and 0 <= vals[k + 1][4] <= ot_len]
    assert len(cand) == 1, f"{name}: A = {A} の解が外管の範囲に {len(cand)} 個"
    u0 = brentq(lambda u: sol(u)[5] - A, *cand[0], xtol=1e-12)
    Q, T, X0, v, lam, Ac = sol(u0)
    w = v - (v @ ax) * ax
    w /= np.linalg.norm(w)
    B = float(np.degrees(np.arctan2(w[1], -w[2])))  # −Z から +Y へ
    sA = np.sin(np.radians(Ac))
    P1 = X0 + (r_t / sA) * v  # 芯の軸と外管の外面の交点
    P2 = Q - r_f * v  # F管1 の外面(v は接線に直角)
    # F管1 側の座(周方向に長い)
    seat_f, _ = seat_on_cylinder(r_f, 0.0, 0.0, t)
    seat_f = Location(Plane(origin=tuple(Q), x_dir=tuple(-v), z_dir=tuple(T))) * seat_f
    # 芯(2026-12-12): 基準の長さ L = F管1 側の座の頂点(P2 − t·v)から、芯の軸と外管側の座の表面(半径 r_t + t)の交点 Ps まで。
    # その長さで菱形断面(両端 φ3.5・中央 φ5)、外管側の円錐は角度を保ったまま座の表面を越えるまでまっすぐ伸ばし、座の表面の円筒で斜めに切る
    tip_f = P2 - t * v
    Ps = X0 + ((r_t + t) / sA) * v
    L = float(np.linalg.norm(tip_f - Ps))
    ext = (D_END_CORE / 2) / np.tan(np.radians(Ac)) + 1.0  # 斜めの切り口が届く分 + 余裕
    core = Location(Plane(origin=tuple(tip_f), x_dir=tuple(ax), z_dir=tuple(-v))) * core_extended(L, ext)
    cyl = Location(Plane(origin=tuple(e - 50 * ax), z_dir=tuple(ax))) * Cylinder(r_t + t, 200, align=None)
    core = core - cyl
    core = core.solids()[0] if len(core.solids()) == 1 else core
    # 外管側の座(長手を管軸に): ブランクを 90° 回す(ブランクの x → 周方向、y → 管軸)。周方向の中心は芯の軸の向き w。
    # 管軸の位置(2026-12-12): つばの側の端が、芯の端面(座の外面で切った面)の一番つば側の点から MS1_SEAT_OUT(1)出るところ
    #(中心に置くとつばにかぶった)
    end_pts = np.array([tuple(q) for f in core.faces() for q in f.vertices()]
                       + [tuple(ed @ k) for f in core.faces() for ed in f.edges() for k in np.linspace(0, 1, 41)])
    rad = np.linalg.norm(np.cross(end_pts - e, ax), axis=1)
    on_end = end_pts[np.abs(rad - (r_t + t)) < 1e-4]
    a_end = float(((on_end - e) @ up).max())  # つばの側(+X)へ一番出ている点の、つばの端面からの位置(負 = 先の側)
    half = blank_face().bounding_box().size.X / 2  # ブランクの長手の半分(9)
    a_c = a_end + MS1_SEAT_OUT - half
    c1 = e + a_c * up
    seat_t, _ = seat_on_cylinder(r_t, 0.0, 0.0, t, outline=Rot(0, 0, 90) * blank_face())
    seat_t = Location(Plane(origin=tuple(c1), x_dir=tuple(w), z_dir=tuple(ax))) * seat_t
    lst = lambda q: [float(x) for x in q]  # noqa: E731
    info = dict(name=name, ms1=True, u=float(u0), Q=lst(Q), T=lst(T), X0=lst(X0), from_collar=float(lam), v=lst(v), A=Ac, B=B, P1=lst(P1), P2=lst(P2),
                perp=float(np.degrees(np.arccos(abs(v @ T)))), core_full=L, core_vol=float(core.volume),
                seat_end=float(-(a_end + MS1_SEAT_OUT)), core_end=float(-a_end))
    return [(f"{name}_seat_tube", seat_t), (f"{name}_seat_f1", seat_f), (f"{name}_core", core)], info


def ms1_f1_parts(cl, e, ax, ot_len):
    import shape_cache as SC

    name = "brace_ms1_f1"
    return SC.cached(name, [MS1_F1_A, T_SEAT, MS1_SEAT_OUT, "core_extended"], Path(__file__), lambda: ms1_f1_brace(name, cl, e, ax, ot_len))


def report_ms1(ps, i):
    f = lambda v: "(" + ", ".join(f"{q:.3f}" for q in v) + ")"  # noqa: E731
    print(f"{i['name']} (main slide outer tube 1 - F tube 1): X0 on the tube axis {f(i['X0'])} ({i['from_collar']:.3f} from the collar face), "
          f"A {i['A']:.3f} deg to the axis (+X), B {i['B']:.3f} deg (-Z toward +Y); meets F tube 1 at {f(i['Q'])} (u {i['u']:.6f}), "
          f"tangent {f(i['T'])}, axis {f(i['v'])} ({i['perp']:.4f} deg to the tangent); tube surface {f(i['P1'])}, F1 surface {f(i['P2'])}, "
          f"core nominal length (F1 seat apex - tube seat surface on the axis) {i['core_full']:.3f}, tube-side cone extended and cut by the seat surface; "
          f"tube seat: core end face reaches {i['core_end']:.3f} from the collar face, seat collar-side end {i['seat_end']:.3f} (+{MS1_SEAT_OUT:g})")
    for n, sh in ps:
        print(f"  {n}: valid {sh.is_valid}, volume {sh.volume:.3f}")


def plane_x(name, shapes, collar=None):
    """支柱の平面の x。collar = 外管のつばの (端面の点, 管軸)(f_slide_fit.outers の情報 e・t)。"""
    if name == "f_brace_mouthpipe":
        e, t = collar
        return float(e[0] + MP_FROM_COLLAR * t[0])
    if name in ("f_brace_loop_branch1", "f_brace_slide_loop"):  # 桂(軸 X)の幅の中心
        fer = next(n for n in BRACES[name] if n.startswith("ferrule_"))
        return round(float(shapes[fer].bounding_box().center().X), 6)
    if name == "brace_mouthpipe_ferrule12":
        import ferrule_branch12 as BF

        return float(BF.JOINT_X)
    raise KeyError(name)


def parallel_b2b(name, cl, edge, x, ra, sb):
    """並んで曲がる 2 本の管の背合わせ支柱(芯なし)。芯線 cl の辺 edge の x の点 C、そこでの接線 T に直交する平面での管 sb の断面の中心 B、
    向き C → B。座は T_SEAT でなく外面の間の半分の厚さ。([(名前, 形)] 2 つ, 情報)。"""
    from brace_plate_wrap import seat_on_cylinder
    from build123d import Location, Plane, Wire
    from scipy.optimize import brentq

    e = cl.edges()[edge]
    s = brentq(lambda s: (e @ s).X - x, 0.0, 1.0, xtol=1e-12)
    C, T = np.array(tuple(e @ s)), np.array(tuple(e % s))
    T /= np.linalg.norm(T)

    def section(o):
        """平面(点 o、法線 T)での sb の外面の輪の (中心, 最小半径)。"""
        sec = sb.intersect(Plane(origin=tuple(o), z_dir=tuple(T)))
        loops = [np.array([tuple(w.position_at(k)) for k in np.linspace(0, 1, 721)[:-1]]) for w in Wire.combine(sec.edges())]
        d = min(np.linalg.norm(L.mean(axis=0) - o) for L in loops)
        near = [L for L in loops if np.linalg.norm(L.mean(axis=0) - o) < d + 5.0]  # 同じ管の外面と内面
        c, r = max(((L.mean(axis=0), np.linalg.norm(L - L.mean(axis=0), axis=1).min()) for L in near), key=lambda v: v[1])
        return c, float(r)

    B, rb = section(C)
    tb = section(C + DX * T)[0] - section(C - DX * T)[0]
    tb /= np.linalg.norm(tb)
    n = (B - C) / np.linalg.norm(B - C)
    gap = float(np.linalg.norm(B - C) - ra - rb)
    t = gap / 2
    seats = []
    for P, ax, r, d in ((C, T, ra, n), (B, tb, rb, -n)):
        xd = d - (d @ ax) * ax
        seat, _ = seat_on_cylinder(r, 0.0, 0.0, t)
        seats.append(Location(Plane(origin=tuple(P), x_dir=tuple(xd / np.linalg.norm(xd)), z_dir=tuple(ax))) * seat)
    lst = lambda v: [float(q) for q in v]  # noqa: E731
    info = dict(name=name, b2b_par=True, C=lst(C), T=lst(T), B=lst(B), tb=lst(tb), rb=rb, n=lst(n), gap=gap, t=t)
    return [(f"{name}_seat_a", seats[0]), (f"{name}_seat_b", seats[1])], info


def _cached(name, fn, *args, **kw):
    """fn(*args, **kw) をキャッシュ付きで。キーは渡した引数だけ(ラムダで shapes を閉じ込めると、全部品の指紋がキーに入り、
    どれか 1 本を変えただけで全部の支柱が作り直しになっていた。2026-12-25)。"""
    import functools

    import shape_cache as SC

    return SC.cached(name, [list(args), sorted(kw.items())], Path(__file__), functools.partial(fn, *args, **kw))


def parts(shapes, collars, table=None, b2b=None, b2b_cyl=None, tube_bell=None, cross=None, bow_self=None, par=None):
    """shapes: 名前 → 形。collars: 外管の名前 → (端面の点, 管軸)。table・b2b: 支柱の表(既定は BRACES・BACK_TO_BACK)。
    ([(名前, 形)], [情報])。キャッシュ付き。"""
    table = BRACES if table is None else table
    b2b = BACK_TO_BACK if b2b is None else b2b
    b2b_cyl = BACK_TO_BACK_CYL if b2b_cyl is None else b2b_cyl
    tube_bell = TUBE_BELL if tube_bell is None else tube_bell
    cross = CROSS_BRACES if cross is None else cross
    bow_self = BOW_SELF if bow_self is None else bow_self
    par = PARALLEL_B2B if par is None else par
    out, infos = [], []
    for name, (a, b) in table.items():
        x = plane_x(name, shapes, collars.get(a))
        ra, rb = radius_of(a), radius_of(b)
        ps, info = _cached(name, brace, name, shapes[a], shapes[b], x, ra, rb, T_SEAT)
        out += ps
        infos.append(info)
    for name, (c, edge, a, b, x) in par.items():
        ps, info = _cached(name, parallel_b2b, name, shapes[c], edge, x, radius_of(a), shapes[b])
        out += ps
        infos.append(info)
    for name, (c, tb, bl, y) in b2b.items():
        r = None if isinstance(y, (tuple, list)) else radius_of(tb)  # 平面 x のもの(吹込管)はその場の断面から
        ps, info = _cached(name, back_to_back, name, shapes[c], r, shapes[bl], y, tube=shapes[tb])
        out += ps
        infos.append(info)
    for name, (a, b, *pl) in b2b_cyl.items():
        ra, rb = radius_of(a), radius_of(b)
        y = None
        if pl:  # ("ring", 距離): 管 a のつば(−Y の端)の端面から +Y へ。("tube_end", 距離): 管 a の中管側(+Y の端)の端面から −Y へ
            kind, dist = pl[0]
            bb = shapes[a].bounding_box()
            y = float(bb.min.Y + dist) if kind == "ring" else float(bb.max.Y - dist)
            assert kind in ("ring", "tube_end")
        core = "core" in pl
        ps, info = _cached(name, back_to_back_cyl, name, shapes[a], ra, shapes[b], rb, y, core)
        out += ps
        infos.append(info)
    done = {}
    for name, (c, bl, r, sel) in tube_bell.items():
        at = list(sel) if isinstance(sel, tuple) else None
        if at and isinstance(at[2], tuple) and at[2][0] == "mirror":  # 先に作った支柱の芯の軸を上から見た向きと Y 軸について対称
            nn = done[at[2][1]]["n"]
            at[2] = float(180.0 - np.degrees(np.arctan2(nn[1], nn[0])))
        ps, info = _cached(name, tube_bell_brace, name, shapes[c], r, shapes[bl], edges=None if at else sel, at=at)
        out += ps
        infos.append(info)
        done[name] = info
    for name, (bow, mod) in bow_self.items():
        if bow not in shapes:
            continue
        w = bow_centerline(mod)
        ps, info = _cached(name, bow_self_brace, name, w)
        out += ps
        infos.append(info)
    for name, (a, b, x) in cross.items():
        ra = radius_of(a)
        ps, info = _cached(name, brace_cross, name, shapes[a], ra, shapes[b], x)
        out += ps
        infos.append(info)
    return out, infos


def colors(ps):
    return [COLOR_CORE if n.endswith("_core") else COLOR_SEAT for n, _ in ps]


def report(ps, infos):
    f = lambda v: "(" + ", ".join(f"{q:.3f}" for q in v) + ")"  # noqa: E731
    d = dict(ps)
    for i in infos:
        if i.get("b2b_par"):
            print(f"{i['name']} (back to back): F tube 1 {f(i['C'])} tangent {f(i['T'])}, branch1 {f(i['B'])} r {i['rb']:.3f} axis {f(i['tb'])}, direction {f(i['n'])}, "
                  f"gap {i['gap']:.4f} -> seats t {i['t']:.4f} each")
            for k in ("seat_a", "seat_b"):
                print(f"  {k}: valid {d[i['name'] + '_' + k].is_valid}, volume {d[i['name'] + '_' + k].volume:.3f}")
            continue
        if i.get("bow"):
            print(f"{i['name']} (inside {BOW_SELF[i['name']][0]}): centreline {f(i['A'])} (arc {i['arc'][0]:.3f}) - {f(i['B'])} (arc {i['arc'][1]:.3f}), "
                  f"axis {f(i['n'])} ({i['perp'][0]:.4f} / {i['perp'][1]:.4f} deg to the tangents), gap {i['gap']:.4f}, core length {i['core_len']:.3f} (seats t {i['t']:.6f})")
            for k in ("seat_a", "seat_b", "core"):
                sh = d[f"{i['name']}_{k}"]
                print(f"  {k}: valid {sh.is_valid}, volume {sh.volume:.3f}")
            continue
        if i.get("tube_bell"):
            print(f"{i['name']} ({TUBE_BELL[i['name']][0]} U - {TUBE_BELL[i['name']][1]}) at the closest position: centreline {f(i['C'])} tangent {f(i['T'])}, "
                  f"bell point {f(i['Q'])}, axis {f(i['n'])} ({i['perp']:.4f} deg to the tangent, {i.get('bell_normal_angle', 0):.4f} deg to the bell normal), gap {i['gap']:.4f}, core length {i['core_len']:.3f} (seats t {T_SEAT}); "
                  f"bell seat long along the bell circumference {f(i['circ'])} (section r {i['r_bell']:.3f}, {i['circ_merid']:.3f} deg to the bell's flow direction), width worst {i['width_worst']:.4f}, "
                  f"surface dev {i['surface_dev']:.4f}, warnings {i['warnings']}")
            for k in ("seat_a", "seat_b", "core"):
                s = d[f"{i['name']}_{k}"]
                print(f"  {k}: valid {s.is_valid}, volume {s.volume:.3f}")
            continue
        if i.get("cyl"):
            a, b = BACK_TO_BACK_CYL[i["name"]][:2]
            print(f"{i['name']} (back to back, {a} - {b}): a axis point {f(i['Pa'])} dir {f(i['da'])} r {i['ra']:.3f}, b axis point {f(i['Pb'])} dir {f(i['db'])} "
                  f"r {i['rb']:.3f}, {'plane y = %.3f, ' % i['y'] if i.get('y') is not None else ''}common normal {f(i['n'])}, gap {i['gap']:.4f} -> seats t {i['t']:.4f} each"
                  + (f", core length {i['core_len']:.3f}" if "core_len" in i else ""))
            for k in ("seat_a", "seat_b") + (("core",) if "core_len" in i else ()):
                sh = d[f"{i['name']}_{k}"]
                print(f"  {k}: valid {sh.is_valid}, volume {sh.volume:.3f}")
            continue
        if i["name"] in BACK_TO_BACK:
            print(f"{i['name']} (back to back, {BACK_TO_BACK[i['name']][1]} - {BACK_TO_BACK[i['name']][2]}) at {('x = %g' % i['y'][1]) if isinstance(i['y'], list) else ('y = %g' % i['y'])} (tube r {i.get('tube_r', 0):.3f}): centreline {f(i['C'])} tangent {f(i['T'])}, "
                  f"bell point {f(i['Q'])}, direction {f(i['n'])} ({np.degrees(np.arccos(abs(np.dot(i['n'], i['T'])))):.3f} deg to the tangent), "
                  f"gap {i['gap']:.4f} -> seats t {i['t']:.4f} each; bell seat width worst {i['width_worst']:.4f}, surface dev {i['surface_dev']:.4f}, warnings {i['warnings']}")
            for k in ("seat_a", "seat_b"):
                s = d[f"{i['name']}_{k}"]
                print(f"  {k}: valid {s.is_valid}, volume {s.volume:.3f}")
            continue
        a, b = {**BRACES, **LATE_BRACES, **{k: v[:2] for k, v in CROSS_BRACES.items()}}[i["name"]]
        print(f"{i['name']} ({a} - {b}) at x = {i['x']:.3f}: a centre {f(i['A'])} r {i['ra']:.3f} axis {f(i['ta'])}, b centre {f(i['B'])} r {i['rb']:.3f} "
              f"axis {f(i['tb'])}; brace axis {f(i['u'])}, surfaces P1 {f(i['P1'])} -> P2 {f(i['P2'])} "
              f"({np.linalg.norm(np.subtract(i['P2'], i['P1'])):.3f}), core length {i['core_len']:.3f} (seats t {T_SEAT})")
        for k in ("seat_a", "seat_b", "core"):
            s = d[f"{i['name']}_{k}"]
            print(f"  {k}: valid {s.is_valid}, volume {s.volume:.3f}")


def main() -> None:
    from build123d import import_brep
    from ocp_vscode import Camera

    from claude_cad.viewer import show

    reg = ROOT / "output/viewer_registry"
    names = sorted({n for ab in BRACES.values() for n in ab} | {n for v in BACK_TO_BACK.values() for n in v[:3]} | {n for v in TUBE_BELL.values() for n in v[:2]} | {n for v in CROSS_BRACES.values() for n in v[:2]}
                   | {v[k] for v in PARALLEL_B2B.values() for k in (0, 2, 3)}
                   | {n for v in BACK_TO_BACK_CYL.values() for n in v[:2]})
    shapes = {n: import_brep(str(reg / f"{n}.brep")) for n in names}
    collars = {"f_slide_outer_tube1": (np.array([49.560, -92.187, 81.805]), np.array([-1.0, 0.0, 0.0]))}  # 単独表示用(全体では outers の情報)
    ps, infos = parts(shapes, collars)
    report(ps, infos)
    show(*shapes.values(), *[s for _, s in ps], names=[*shapes, *[n for n, _ in ps]],
         colors=["#c8c8c8"] * len(shapes) + colors(ps), reset_camera=Camera.KEEP)


if __name__ == "__main__":
    main()
