"""model_a103 の吹込管組立(2026-12-15 ユーザー指示)。
吹込管(a103 の芯線に沿った管、../../ocp/mouthpipe.py)を、芯線の平面が z = 0 になる姿勢で単独に置く。
姿勢: 芯線の平面の法線(+Z 側を向く向き)を +Z へ最小の回転で合わせ(回転の中心は太い端 T0)、太い端の z を 0 に下げる。
太い端の x・y は組立のまま。
続けて、細端の直線(入口の直線、芯線の最後の辺)が、細端へ向かって +X から ENTRY_TILT 度(+Z から見て右上)を向くように、
太い端のまわりに Z 軸で回す(2026-12-15 ユーザー指示)。
実行: PYTHONDONTWRITEBYTECODE=1 uv run python cad/model_a103/mouthpipe_assy/ocp/mouthpipe_assy.py
"""

import sys
from pathlib import Path

import numpy as np

A103_OCP = Path(__file__).resolve().parents[2] / "ocp"
sys.path.insert(0, str(A103_OCP))

import mouthpipe  # noqa: E402
import valve_layout as VL  # noqa: E402  (キャッシュ a103_mouthpipe_* を組立の表示と共有する)


ENTRY_TILT = 10.0  # 細端の直線の向き(+Z から見て +X から反時計回りの角度、度)


def to_plane_xy(w):
    """芯線 w の平面を z = 0 に移す Location と、元の平面の法線・傾き(度)・太い端。"""
    from build123d import Location

    P = np.array([tuple(w.position_at(u)) for u in np.linspace(0, 1, 201)])
    n = np.linalg.svd(P - P.mean(0))[2][2]
    n = -n if n[2] < 0 else n
    T0 = np.array(tuple(w.position_at(0)))
    ax = np.cross(n, [0.0, 0.0, 1.0])
    s = float(np.linalg.norm(ax))
    ang = float(np.degrees(np.arctan2(s, n[2])))
    rot = Location((0, 0, 0), tuple(ax / s), ang) if s > 1e-12 else Location()
    return Location((T0[0], T0[1], 0.0)) * rot * Location(tuple(-T0)), n, ang, T0


# ほかの管に同じ水抜きを付けるとき(2026-12-19、model202611 の吹込管・bb34 の U): assembly_on() が設定する。
# w・t: 組立の芯線と壁、outer_d(s): 芯線の始めから s での外径、key_s: 水抜きの位置(芯線の長さ)、seat_surface: 台座を巻く面、
# pose: 組立 → 単独の姿勢(None なら吹込管と同じ決め方)、lever_tube_dx: LEVER_TUBE_DX の代わり
_SRC = None


def build():
    """[(部品名, 形)]。z = 0 の姿勢。"""
    from build123d import Location

    if _SRC is not None:
        w, t = _SRC["w"], _SRC["t"]
    else:
        src = [f for f in (mouthpipe.SRC / "mouthpipe_a103_centerline.brep", mouthpipe.SRC / "mouthpipe202611_centerline.brep") if f.exists()]
        key = [(f.name, f.stat().st_mtime_ns) for f in src]
        w = VL._cached("mouthpipe_centerline", VL._b_mouthpipe_centerline, key)
        t = VL._cached("mouthpipe_wall", VL._b_mouthpipe_tube, key)
    global POSE
    if _SRC is not None and _SRC.get("pose") is not None:
        POSE = _SRC["pose"]
        return [("mouthpipe_wall", POSE * t), ("mouthpipe_centerline", POSE * w)]

    L, n, ang, T0 = to_plane_xy(w)
    e = (L * w).edges()[-1]
    d = e.position_at(1) - e.position_at(0)
    rz = ENTRY_TILT - float(np.degrees(np.arctan2(d.Y, d.X)))
    L = Location((T0[0], T0[1], 0.0)) * Location((0, 0, 0), (0, 0, 1), rz) * Location((-T0[0], -T0[1], 0.0)) * L
    print(f"centerline plane normal {n.round(5).tolist()}, tilt {ang:.3f} deg; thick end {T0.round(3).tolist()} -> z 0; centerline {w.length:.3f}")
    print(f"thin-end straight {e.length:.3f}: {ENTRY_TILT - rz:.3f} -> {ENTRY_TILT:g} deg from +X (rotated {rz:+.3f} deg about Z at the thick end)")
    POSE = L  # 組立 → この姿勢(z = 0)の Location。組立へ戻すのは POSE.inverse()(2026-12-17)
    return [("mouthpipe_wall", L * t), ("mouthpipe_centerline", L * w)]


POSE = None


def point_p(w):
    """点 P(2026-12-15 ユーザー指示): 太い端側で芯線の接線が水平(X 軸に平行)になる点。z = 0 の姿勢の芯線 w で、
    太い端から順に辺を見て、接線の Y が最初に符号を変える所。V は P を通る垂直線(x = P.X、Y に平行)。
    返り値: (P, 太い端からの芯線の長さ)。作図用なので表示しない。"""
    from scipy.optimize import brentq

    if _SRC is not None and _SRC.get("key_s") is not None:
        from build123d import PositionMode

        return w.position_at(_SRC["key_s"], position_mode=PositionMode.LENGTH), _SRC["key_s"]

    s0 = 0.0
    for e in w.edges():
        L = e.length
        ss = np.linspace(0.0, L, 4001)
        ty = np.array([e.tangent_at(s / L).Y for s in ss])
        k = np.where(np.sign(ty[:-1]) != np.sign(ty[1:]))[0]
        if len(k):
            s = brentq(lambda x: e.tangent_at(x / L).Y, ss[k[0]], ss[k[0] + 1], xtol=1e-12)
            return e.position_at(s / L), s0 + s
        s0 += L
    raise ValueError("no horizontal tangent")


V_CYL_D = 8.0  # V を軸とする円筒の直径(2026-12-15 ユーザー指示)
V_CYL_DROP = 1.0  # 円筒の底面を、P の所の吹込管の下の表面から下げる量
V_HOLE_D = 4.0  # V を軸とする孔(段の下端から吹込管の芯線 = P.Y まで。円筒と吹込管の壁を貫く、2026-12-15 ユーザー指示)
V_BOSS_D, V_BOSS_H = 6.0, 1.0  # 円筒の底面から V に沿ってさらに下へ出す段(2026-12-15 ユーザー指示)。高さ 0.5 → 1(同日)


def outer_d(w, s):
    """芯線の始め(吹込管は太い端)から s での管の外径。"""
    if _SRC is not None and _SRC.get("outer_d") is not None:
        return float(_SRC["outer_d"](s))
    import mouthpipe_try as MT

    return float(MT.bore(w.length - s)) + 2 * MT.WALL_MP


def water_key_nipple(w, tube):
    """水抜き臼(water key nipple、2026-12-15 ユーザー命名): V を軸とする直径 V_CYL_D の円筒(2026-12-15 ユーザー指示)。底面は P の所の吹込管の下の表面(P.Y − 外径/2)から V_CYL_DROP 下、
    上は吹込管の外面で切る(P.Y までの円筒から管を引き、底面を含む塊を残す)。返り値: (形, 底面の y, P の所の外径)。"""
    from build123d import Cylinder, Location

    P, sp = point_p(w)
    d_out = outer_d(w, sp)
    yb = P.Y - d_out / 2 - V_CYL_DROP
    h = P.Y - yb
    c = Location((P.X, yb + h / 2, 0.0)) * Cylinder(V_CYL_D / 2, h, rotation=(-90, 0, 0))
    pieces = (c - tube).solids()
    piece = min(pieces, key=lambda x: x.bounding_box().min.Y)
    assert abs(piece.bounding_box().min.Y - yb) < 1e-6  # 底面を含む塊
    boss = Location((P.X, yb - V_BOSS_H / 2, 0.0)) * Cylinder(V_BOSS_D / 2, V_BOSS_H, rotation=(-90, 0, 0))
    piece = piece.fuse(boss).clean()
    y0 = yb - V_BOSS_H
    hole = Location((P.X, 0.5 * (y0 + P.Y), 0.0)) * Cylinder(V_HOLE_D / 2, P.Y - y0 + 1e-3, rotation=(-90, 0, 0))
    return piece - hole, hole, yb, d_out


CORK_D, CORK_T = 8.0, 3.0  # 水抜きコルク(2026-12-15 ユーザー指示): V を軸に、上面を臼の ⌀6 の下端に当てて下に置く


def water_key_cork(w, y_top):
    """水抜きコルク(water key cork): V を軸とする ⌀CORK_D × CORK_T の円板。上面 y = y_top(臼の ⌀6 の下端)、−Y 側へ厚み。"""
    from build123d import Cylinder, Location

    P, _ = point_p(w)
    return Location((P.X, y_top - cork_t() / 2, 0.0)) * Cylinder(CORK_D / 2, cork_t(), rotation=(-90, 0, 0))


def cork_t():
    """コルクの厚さ。_SRC の cork_t で変えられる(2026-12-19、model202611 の水抜き: 1 mm 厚くして台の高さを稼ぐ)。"""
    return CORK_T if _SRC is None or _SRC.get("cork_t") is None else float(_SRC["cork_t"])


def cup_gap():
    """臼の下端と皿の上面の間。コルクを厚くした分だけ広げ、皿を下げる(コルクの入る深さ CORK_T − CUP_GAP は同じ)。"""
    return CUP_GAP + cork_t() - CORK_T


CUP_D, CUP_T, CUP_GAP = 10.0, 2.0, 1.0  # 水抜きレバーのコルクの皿(2026-12-15 ユーザー指示): 臼の下面(⌀6 の下端)から CUP_GAP 離して厚み CUP_T。厚み 3 → 2(同日)
CUP_CONE_ANGLE = 120.0  # 皿の底面に付ける円錐の頂角(度、底面の直径は CUP_D、2026-12-15 ユーザー指示)


def water_key_cup(w, y_nipple, cork):
    """水抜きレバーの皿(water key cup): V を軸とする ⌀CUP_D の円筒、上面 y = y_nipple − CUP_GAP、−Y へ厚み CUP_T。
    底面に頂角 CUP_CONE_ANGLE の円錐(底面の直径 CUP_D)を付ける。
    コルクの入っている所(コルクの形)を引いて、コルクを嵌め込む凹みにする。"""
    from build123d import Cylinder, Location

    P, _ = point_p(w)
    from build123d import Cone

    y0 = y_nipple - cup_gap()
    cup = Location((P.X, y0 - CUP_T / 2, 0.0)) * Cylinder(CUP_D / 2, CUP_T, rotation=(-90, 0, 0))
    hc = CUP_D / 2 / np.tan(np.radians(CUP_CONE_ANGLE / 2))  # 円錐の高さ
    cone = Location((P.X, y0 - CUP_T - hc / 2, 0.0)) * Cone(0.0, CUP_D / 2, hc, rotation=(-90, 0, 0))  # 底面を皿の底面に、頂点は −Y
    return cup.fuse(cone).clean() - cork


LEVER_R, LEVER_LEN = 100.0, 50.0  # レバーの腕の軸(2026-12-15 ユーザー指示): 円弧の半径と長さ。
# 最初は R 57・長さ 40(P から −X へ 40 の吹込管の下の外形線に当てはめた最良 56.659 を丸めた)。同日、長さ 50、半径を約 1.5 倍で切りよく R 80 に、さらに R 100 に


def lever_axis(w, y_apex, length=None):
    """水抜きレバーの腕の軸(water key lever axis): 皿の円錐の頂点 (P.X, y_apex) から始まる、z = 0 の平面の円弧。
    中心は V の上(P.X, y_apex + LEVER_R)、始点の接線は水平で −X へ、長さ LEVER_LEN(length を渡せばその長さ)。"""
    from build123d import CenterArc

    P, _ = point_p(w)
    L = LEVER_LEN if length is None else length
    return CenterArc((P.X, y_apex + LEVER_R, 0.0), LEVER_R, -90.0, -np.degrees(L / LEVER_R)).edge()


def lever_len():
    """形にするレバーの長さ(軸の円弧の長さ)。_SRC の lever_len で短くできる(2026-12-19、model202611:「水抜きレバーの長さを概ね40mmにする」
    「レバー長さは幅3mmのところで調整するのよ」)。上の円弧・レバー管・台の高さは LEVER_LEN の形で決め、幅 3 の腕の先だけを短くする。"""
    return LEVER_LEN if _SRC is None or _SRC.get("lever_len") is None else float(_SRC["lever_len"])


def lever_shorten(w, ax, up, cu, ru):
    """腕を幅 3 の所で短くする: 軸の円弧を lever_len() の長さに、上の円弧を、軸の円弧の新しい終点を通る半径の線(端面)までに切る。
    返り値: (軸の円弧, 上の円弧)。lever_len() が LEVER_LEN なら、そのまま返す。"""
    from build123d import ThreePointArc, Vector

    if lever_len() == LEVER_LEN:
        return ax, up
    a0 = ax.position_at(0)
    ax2 = lever_axis(w, a0.Y, lever_len())
    E = np.array(tuple(ax2.position_at(1)))[:2]
    c1 = np.array([a0.X, a0.Y + LEVER_R])
    d = (E - c1) / np.linalg.norm(E - c1)
    # c1 + k d が円 (cu, ru) の上: |c1 + k d − cu|² = ru²。2 つの解のうち、軸の円弧の少し内側(k ≈ LEVER_R − LEVER_TIP_T)に近い方
    q = c1 - np.asarray(cu)
    bq, cq = 2 * d @ q, q @ q - ru**2
    ks = [(-bq + sg * np.sqrt(bq * bq - 4 * cq)) / 2 for sg in (1, -1)]
    k = min(ks, key=lambda v: abs(v - (LEVER_R - LEVER_TIP_T)))
    E1 = c1 + k * d
    S = np.array(tuple(up.position_at(0)))[:2]
    a_s, a_e = np.arctan2(*(S - cu)[::-1]), np.arctan2(*(E1 - cu)[::-1])
    m = np.asarray(cu) + ru * np.array([np.cos(0.5 * (a_s + a_e)), np.sin(0.5 * (a_s + a_e))])
    up2 = ThreePointArc(Vector(*S, 0), Vector(*m, 0), Vector(*E1, 0)).edge()
    print(f"lever shortened at the 3 mm wide arm: axis {ax.length:.3f} -> {ax2.length:.3f}, upper arc {up.length:.3f} -> {up2.length:.3f}, "
          f"end face {np.linalg.norm(E1 - E):.3f} wide (was {LEVER_TIP_T:g})")
    return ax2, up2


LEVER_TIP_T = 1.0  # 腕の左の端面での 2 本の円弧の距離(2026-12-15 ユーザー指示)


def lever_upper_arc(w, axis, y_cup_top):
    """腕の上の円弧(2026-12-15 ユーザー指示): 皿の ⌀10 の −X 側の角(上の縁、(P.X − CUP_D/2, y_cup_top))から −X へ出す円弧。
    中心は軸の円弧と同じく V の上。終点は、腕の左の端面(軸の円弧の終点を通る半径の線)の上で、軸の円弧の終点から中心側へ LEVER_TIP_T。
    返り値: (円弧, 半径, 中心)。"""
    from build123d import ThreePointArc, Vector

    P, _ = point_p(w)
    E = np.array(tuple(axis.position_at(1)))[:2]
    c1 = np.array([P.X, axis.position_at(0).Y + LEVER_R])
    E1 = E + LEVER_TIP_T * (c1 - E) / np.linalg.norm(c1 - E)
    S = np.array([P.X - CUP_D / 2, y_cup_top])
    yc = ((E1 @ E1 - S @ S) - 2 * P.X * (E1[0] - S[0])) / (2 * (E1[1] - S[1]))  # |S − c| = |E1 − c|、c = (P.X, yc)
    c = np.array([P.X, yc])
    r = float(np.linalg.norm(S - c))
    a0, a1 = np.arctan2(*(S - c)[::-1]), np.arctan2(*(E1 - c)[::-1])
    m = c + r * np.array([np.cos(0.5 * (a0 + a1)), np.sin(0.5 * (a0 + a1))])
    arc = ThreePointArc(Vector(*S, 0), Vector(*m, 0), Vector(*E1, 0)).edge()
    return arc, r, c


LEVER_TUBE_DX, LEVER_TUBE_OD, LEVER_TUBE_ID, LEVER_TUBE_L = 20.0, 4.0, 2.0, 8.0  # 水抜きレバー管(2026-12-15 ユーザー指示)
BASE_AXIS_HOLE_D = 2.0  # 水抜きの台(ホルダ)の管軸用の Z の貫通孔(2026-12-19 ユーザー指示「吹込み管の水抜きホルダに管軸用のφ2の貫通孔つける」。レバー管の内径と同じ)
LEVER_TUBE_LIFT = 1.5  # レバー管の軸を、腕の上の円弧の上の点から吹込管の外面の垂線 H の向きに離す量(水抜き軸ホルダ(台)の高さを上げる、2026-12-18 ユーザー指示)


def lever_tube(w, cu, ru):
    """水抜きレバー管(water key lever tube): V から −X へ水平に LEVER_TUBE_DX 離れた線(x = P.X − DX)と腕の上の円弧
    (中心 cu、半径 ru)の交点から、吹込管と反対の向きに LEVER_TUBE_LIFT 離れた点を中心に、⌀OD × ⌀ID の管を Z 方向に長さ L(xy 平面の両側に L/2 ずつ)。返り値: (形, 中心)。"""
    from build123d import Cylinder, Location

    P, _ = point_p(w)
    x = P.X - (LEVER_TUBE_DX if _SRC is None or _SRC.get("lever_tube_dx") is None else _SRC["lever_tube_dx"])
    y = cu[1] - np.sqrt(ru**2 - (x - cu[0]) ** 2)  # 円弧は中心の下側
    if LEVER_TUBE_LIFT:  # 吹込管から垂線 H の向きに離す(台が背高になる。腕の外形・皿はそのまま、2026-12-18 ユーザー指示)
        _, F, _, _ = perp_h(w, (x, y))
        d = np.array([x - F.X, y - F.Y])
        x, y = np.array([x, y]) + LEVER_TUBE_LIFT * d / np.linalg.norm(d)
        x, y = float(x), float(y)
    loc = Location((x, y, 0.0))
    return loc * (Cylinder(LEVER_TUBE_OD / 2, LEVER_TUBE_L) - Cylinder(LEVER_TUBE_ID / 2, LEVER_TUBE_L)), (x, y)


LEVER_ARM_T = 3.0  # 腕の厚み(Z、xy 平面の両側に半分ずつ、2026-12-15 ユーザー指示)


def lever_arm(axis, upper, y_cup_bottom, half=None):
    """水抜きレバーの腕(water key lever arm): 軸の円弧(下)と上の円弧で囲み、細端は左の端面(2 本の円弧の終点を結ぶ線)で、
    右は皿の外形(上の円弧の始点 = ⌀10 の −X 側の上の縁 → 下の縁 → 円錐の母線 → 頂点 = 軸の円弧の始点)で閉じた面に、厚み LEVER_ARM_T。"""
    from build123d import Face, Line, Wire, extrude

    a0, a1 = axis.position_at(0), axis.position_at(1)
    u0, u1 = upper.position_at(0), upper.position_at(1)
    c = (u0.X, y_cup_bottom, 0.0)  # ⌀10 の −X 側の下の縁
    wire = Wire([axis, Line(a1, u1).edge(), upper.reversed(), Line(u0, c).edge(), Line(c, a0).edge()])
    return extrude(Face(wire), amount=LEVER_ARM_T / 2 if half is None else half, both=True)


PAD_FILLET = 10.0  # 指当て(楕円)の側面と腕(幅 3)の面をつなぐ R(2026-12-15 ユーザー指示)。R5 → R10(同日)。辺のフィレットから断面で作る形に
PAD_LEN, PAD_W = 16.0, 8.0  # 腕の手前面の接平面に書く楕円(長さ = 腕に沿う向き、幅 = Z、2026-12-15 ユーザー指示)


def lever_pad_ellipse(axis):
    """腕の手前面(軸の円弧の面 = 下の面、−Y 側)の、細端での接平面に書く楕円(線)。
    接平面: 軸の円弧の終点 E を通り、円弧の法線に直交。楕円の長軸 PAD_LEN は円弧の接線の向き、短軸 PAD_W は Z。
    端面をそろえる: 楕円の左端(細端側)を E(端面の線の上)に置き、根元側へ伸ばす。"""
    from build123d import Edge, Plane, Vector

    E, t = axis.position_at(1), axis.tangent_at(1)  # t: 細端へ向かう向き
    n = Vector(t.Y, -t.X, 0)  # 円弧の内向き(中心の側、腕の奥行きの向き。axis は時計回り)
    c = E - t * (PAD_LEN / 2)
    return Edge.make_ellipse(PAD_LEN / 2, PAD_W / 2, Plane(origin=c, x_dir=-t, z_dir=n))


def lever_pad(axis, arm, plan):
    """腕の指当て(2026-12-15 ユーザー指示)。
    断面(楕円の中心の接平面、局所 x = −t(根元向き)、y = Z)で、楕円 ∪ 腕の帯(|y| ≤ 幅 3 の半分、楕円の中心から根元側)∪
    楕円の側面と帯の面の両方に接する R PAD_FILLET の埋め、を 1 枚の面にし、奥行き n に押し出して、
    手前は軸の円弧の面(中心 c1・R LEVER_R の円の内側)、向こう側は上の円弧の面(中心 cu・半径 ru の円の外側)で切る。
    腕はこの区間(細端 〜 帯の根元側の端 x_end)を除いて、これと一体にする(細端側で楕円からはみ出す角はこれで消える)。
    楕円の筒・帯の面・埋めの円筒はどれも n に平行なので、断面で作れば向こう側でもすぼまない
    (辺のフィレットは向こう側で点にすぼみ、三角形の面になった)。返り値: (指当てと一体にした腕, 指当ての区間の形)。"""
    from scipy.optimize import brentq

    from build123d import Circle, Face, Plane, Pos, Rectangle, Wire, extrude

    E, t = axis.position_at(1), axis.tangent_at(1)
    n = Vector_(t.Y, -t.X, 0)
    el = lever_pad_ellipse(axis)
    pl = Plane(origin=E - t * (PAD_LEN / 2), x_dir=-t, z_dir=n)

    a, b, h, R = PAD_LEN / 2, PAD_W / 2, LEVER_ARM_T / 2, PAD_FILLET
    th = np.linspace(0, np.pi / 2, 20001)

    def gap(xc):  # 中心 (xc, h + R) と楕円の距離 − R
        return float(np.min(np.hypot(a * np.cos(th) - xc, b * np.sin(th) - (h + R)))) - R

    xc = brentq(gap, a * np.sqrt(1 - (h / b) ** 2), a + 2 * R)  # 帯の面との接点の x
    k = np.argmin(np.hypot(a * np.cos(th) - xc, b * np.sin(th) - (h + R)))
    xt, zt = a * np.cos(th[k]), b * np.sin(th[k])  # 楕円との接点
    x_end = xc + 2.0  # 帯の根元側の端(ここで腕とつなぐ)
    sec = Face(Wire([el]))
    sec = sec.fuse(pl * Pos(0.5 * x_end, 0) * Rectangle(x_end, 2 * h))
    for sz in (1, -1):
        fill = pl * Pos(0.5 * (xt + xc), sz * 0.5 * (h + zt)) * Rectangle(xc - xt, zt - h)
        sec = sec.fuse(fill - pl * Pos(xc, sz * (h + R)) * Circle(R))
    sec = sec.clean()
    secf = sec.faces()
    print(f"  pad fillet R {R:g}: touches the band at local x {xc:.3f}, the ellipse at ({xt:.3f}, {zt:.3f}); section {len(secf)} face(s), area {sum(f.area for f in secf):.3f}")
    pad = extrude(secf[0], amount=30.0, both=True) & plan
    keep = extrude(pl * Pos(x_end + 50.0, 0) * Rectangle(100.0, 4 * PAD_W), amount=30.0, both=True)  # x > x_end の腕だけ残す
    arm2 = (arm & keep).fuse(pad).clean()
    return arm2, pad


def lever_root_v_cut(w):
    """腕の根元で皿の円錐面に乗っている所(x が P.X − CUP_D/2 〜 P.X、円錐の母線の下)を、V の向き(Y)に見て V 字に切り、
    円錐の頂点で尖らせる(2026-12-15 ユーザー指示)。V 字: 円錐の底の縁(x = P.X − CUP_D/2)で幅 LEVER_ARM_T、頂点(V 上)で 0。
    返り値: 腕から引く形(Y に長い柱)。"""
    from build123d import Box, Location, Plane, Polyline, extrude, make_face

    P, _ = point_p(w)
    r, h, d = CUP_D / 2, LEVER_ARM_T / 2, 0.5  # d: 円錐の縁より外へ少し延ばす(縁に薄皮を残さない)
    box = Location((P.X - r / 2 + 1.0, P.Y - 20.0, 0.0)) * Box(r + 2.0, 40.0, 4 * PAD_W)  # x: P.X − r 〜 P.X + 2
    # Plane.XZ: 局所 x = X、局所 y = Z、法線 −Y
    tri = Plane.XZ * make_face(Polyline((P.X - r - d, -h * (1 + d / r)), (P.X, 0.0), (P.X - r - d, h * (1 + d / r)), close=True))
    vee = extrude(tri, amount=300.0, both=True)  # 三角形は y = 0 にあるので、腕の y(−110 前後)まで届く長さ
    return box - vee


def perp_h(w, q):
    """垂線 H(2026-12-15 ユーザー指示): レバー管の軸(点 q を通る Z 向き)から吹込管の外面へ下ろした垂線。
    芯線と軸はどちらも z = 0 の平面に直交・含まれるので、z = 0 の平面の中で、q に最も近い芯線の点 C を求め、
    外面の点 F = C + (外径/2)·(q − C)/|q − C|。返り値: (H の線, F, C, 太い端からの芯線の長さ)。"""
    from build123d import Line, PositionMode, Vector
    from scipy.optimize import minimize_scalar

    q = Vector(q[0], q[1], 0.0)
    ss = np.linspace(0.0, w.length, 4001)
    d2 = [(w.position_at(s, position_mode=PositionMode.LENGTH) - q).length for s in ss]
    k = int(np.argmin(d2))
    r = minimize_scalar(lambda s: (w.position_at(s, position_mode=PositionMode.LENGTH) - q).length,
                        bounds=(ss[max(k - 1, 0)], ss[min(k + 1, len(ss) - 1)]), method="bounded", options={"xatol": 1e-10})
    C = w.position_at(r.x, position_mode=PositionMode.LENGTH)
    ro = outer_d(w, r.x) / 2
    F = C + (q - C).normalized() * ro
    return Line(q, F).edge(), F, C, float(r.x)


BASE_W, BASE_R = 6.0, 3.0  # 水抜き台の U 字(2026-12-15 ユーザー指示): H に平行な 2 本の線の間隔、レバー管の軸まわりの円弧の半径


def base_u(q, F):
    """水抜き台の U 字(線): H に平行な間隔 BASE_W の 2 本の線と、F(吹込管の足)を通り H に直交する線のコの字を、
    レバー管の軸 q を中心とする半径 BASE_R の円弧(q の F と反対側を回る半円)で閉じる。z = 0 の平面。"""
    from build123d import Line, ThreePointArc, Vector, Wire

    q = Vector(q[0], q[1], 0.0)
    u = (F - q).normalized()  # q → F
    e = Vector(-u.Y, u.X, 0.0)
    hw = BASE_W / 2
    A1, A2, B1, B2 = F + e * hw, F - e * hw, q + e * hw, q - e * hw
    return Wire([Line(A2, A1).edge(), Line(A1, B1).edge(), ThreePointArc(B1, q - u * BASE_R, B2).edge(), Line(B2, A2).edge()])


BASE_H, BASE_T = 12.0, 2.0  # 水抜き台: Z の幅、肉厚


def tube_outer_local(w, s_mid, half, extra_d=0.0):
    """芯線の太い端から s_mid の前後 half の区間の、吹込管の外面(+ extra_d)の中身の詰まった形(可変断面の掃引)。"""
    from build123d import PositionMode, Wire

    from claude_cad.vss import variable_pipe_law

    s0 = 0.0
    for e in w.edges():
        if s0 <= s_mid <= s0 + e.length:
            break
        s0 += e.length
    # 区間は s_mid を含む辺の中に収める(辺の継ぎ目をまたぐ掃引はしない)。台座の幅(SEAT_W)より短くなるときは止める(2026-12-19、model202611 の吹込管)
    half = min(half, s_mid - s0, s0 + e.length - s_mid)
    if half < SEAT_W / 2 + 1.0:
        raise ValueError(f"the seat range crosses an edge joint (half {half:.3f})")
    pa = w.position_at(s_mid - half, position_mode=PositionMode.LENGTH)
    pb = w.position_at(s_mid + half, position_mode=PositionMode.LENGTH)
    seg = e.trim(pa, pb)
    ss = np.linspace(0.0, seg.length, 21)
    dd = np.array([outer_d(w, s_mid - half + x) for x in ss]) + extra_d
    sol, _ = variable_pipe_law(Wire([seg]), ss, dd, solid=True, binormal=(0.0, 0.0, 1.0))
    return sol


def water_key_base(w, q, F, sH):
    """水抜き台(water key base、2026-12-15 ユーザー指示): U 字(base_u)を Z に幅 BASE_H(xy 平面の両側に半分ずつ)押し出す。
    吹込管に接する面は U の F 側の線(F での外形の接線)を押し出した平らな面(横から見て平ら。吹込管とは F を通る Z 向きの線で接する)。
    レバー管の長さ(LEVER_TUBE_L)の分の内側(|z| < L/2)は、その平らな面から BASE_T を残して取り除く
    (耳 2 枚(|z| = L/2 〜 BASE_H/2)と厚さ BASE_T の平らな板。横から見てどこも厚さ BASE_T)。
    最初は外面に沿う座にした(解釈違い、同日直した)。w・sH は使わない(呼び出しをそろえるため残す)。"""
    from build123d import Box, Face, Line, Location, ThreePointArc, Vector, Wire, extrude

    q = Vector(q[0], q[1], 0.0)
    u = (F - q).normalized()
    e = Vector(-u.Y, u.X, 0.0)
    hw = BASE_W / 2

    def prof(top):  # q → F の向きに、F から top だけ手前で切った U 字の面
        G = F - u * top
        A1, A2, B1, B2 = G + e * hw, G - e * hw, q + e * hw, q - e * hw
        return Face(Wire([Line(A2, A1).edge(), Line(A1, B1).edge(), ThreePointArc(B1, q - u * BASE_R, B2).edge(), Line(B2, A2).edge()]))

    body = extrude(prof(0.0), amount=BASE_H / 2, both=True)
    inner = extrude(prof(BASE_T), amount=LEVER_TUBE_L / 2, both=True)
    slot = Location((q.X, q.Y, 0)) * Box(100.0, 100.0, LEVER_TUBE_L)
    return body - (inner & slot)


SEAT_LEN, SEAT_W = 18.0, 6.0  # 水抜き台座のブランク: 支柱座の標準ブランク(cad/braces/ocp/brace_plate_blank.py の楕円 18 × 6)と同じ


def seat_blank_outline(q, F):
    """水抜き台座のブランクの楕円(線、2026-12-15 ユーザー指示): 台の底面(F を通り、法線 u = q → F の平面)の上、中心 F。
    縦長: 長さ SEAT_LEN をレバー管の軸の向き(Z、吹込管に巻き付ける向き)、幅 SEAT_W を横(底面の中の水平、吹込管の軸の向き)。"""
    from build123d import Edge, Plane, Vector

    q = Vector(q[0], q[1], 0.0)
    u = (F - q).normalized()
    return Edge.make_ellipse(SEAT_LEN / 2, SEAT_W / 2, Plane(origin=F, x_dir=(0, 0, 1), z_dir=u))


SEAT_T = 0.4  # 台座の板厚(支柱座の標準 0.4、cad/braces の THICKNESSES の薄い方)


def water_key_seat(w, F, sH):
    """水抜き台座(water key seat、2026-12-15 ユーザー指示): 楕円ブランク SEAT_LEN × SEAT_W を、足 F を基準点に
    吹込管の外面へ wrap(claude_cad.surface_map、section: 長手と幅の長さを保つ)で巻き付け、外向きに SEAT_T。
    長手(18)は Z(吹込管の周の向き)、幅(6)は吹込管の軸の向き。外面は F の前後 20 の局所の面(tube_outer_local)。
    返り値: (形, 検査結果)。"""
    from build123d import Ellipse

    from claude_cad.surface_map import SeatParams, make_seat

    if _SRC is not None and _SRC.get("seat_surface") is not None:
        surf = _SRC["seat_surface"](w, F, sH)
    else:
        surf = max(tube_outer_local(w, sH, 20.0).faces(), key=lambda f: f.area)  # 側面(端の円板を除く)
    outline = Ellipse(SEAT_LEN / 2, SEAT_W / 2).face()
    prm = SeatParams(point=(F.X, F.Y, F.Z), x_dir=(0.0, 0.0, 1.0), thickness=SEAT_T, mode="wrap", outward=True)
    return make_seat(surf, outline, prm)


def lever_open_angle(arm, tube, q, tol=1e-3):
    """レバーを押して水抜きを開く角度(2026-12-16 ユーザー指示): 腕・皿・コルクをレバー管の軸(q を通る Z)まわりに回し、
    腕の指当て側の端が吹込管(壁)に触れる角度を二分法で求める(距離の計算。ユーザーの指示「接触するまで」による)。
    指当ては軸より −X 側にあり、押すと吹込管へ近づく向き = 時計回り(負の角度)。返り値: 角度(度、負)。"""
    from build123d import Axis

    ax = Axis((q[0], q[1], 0.0), (0, 0, 1))

    def gap(a):
        return arm.rotate(ax, a).distance_to(tube)

    lo, hi = 0.0, -1.0
    while gap(hi) > tol:  # 触れる角度を越えるまで 1° ずつ
        lo, hi = hi, hi - 1.0
        if hi < -60:
            raise ValueError("no contact within 60 deg")
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if gap(mid) > tol else (lo, mid)
    return lo


def Vector_(*a):
    from build123d import Vector

    return Vector(*a)


def main():
    from ocp_vscode import Camera

    from claude_cad.viewer import show

    parts, col = assembly("--open" in sys.argv)
    show(*[s for _, s in parts], names=[n for n, _ in parts], colors=[col[n] for n, _ in parts], reset_camera=Camera.KEEP)


def assembly(open_=False):
    """吹込管組立の [(部品名, 形)](z = 0 の姿勢。組立へは POSE.inverse() を掛ける)と色。open_: 水抜きのレバーを開いた状態。"""
    parts = build()
    d = dict(parts)
    cyl, hole, yb, d_out = water_key_nipple(d["mouthpipe_centerline"], d["mouthpipe_wall"])
    v0 = d["mouthpipe_wall"].volume
    parts[0] = ("mouthpipe_wall", d["mouthpipe_wall"] - hole)
    print(f"V hole d {V_HOLE_D:g}: tube wall volume {v0:.3f} -> {parts[0][1].volume:.3f}, valid {parts[0][1].is_valid}")
    bb = cyl.bounding_box()
    print(f"water key nipple: d {V_CYL_D:g}, tube outer d at P {d_out:.3f}, bottom y {yb:.3f}, boss d {V_BOSS_D:g} to y {bb.min.Y:.3f}, saddle top up to y {bb.max.Y:.3f}, volume {cyl.volume:.3f}, valid {cyl.is_valid}")
    parts.append(("water_key_nipple", cyl))
    cork = water_key_cork(d["mouthpipe_centerline"], bb.min.Y)
    cb = cork.bounding_box()
    print(f"water key cork: d {CORK_D:g} x {cork_t():g}, y {cb.min.Y:.3f}..{cb.max.Y:.3f}")
    parts.append(("water_key_cork", cork))
    cup = water_key_cup(d["mouthpipe_centerline"], bb.min.Y, cork)
    ub = cup.bounding_box()
    print(f"water key cup: d {CUP_D:g} x {CUP_T:g}, y {ub.min.Y:.3f}..{ub.max.Y:.3f}, cork pocket depth {ub.max.Y - cb.min.Y:.3f}, volume {cup.volume:.3f}, valid {cup.is_valid}")
    parts.append(("water_key_cup", cup))
    ax = lever_axis(d["mouthpipe_centerline"], ub.min.Y)
    a0, a1 = ax.position_at(0), ax.position_at(1)
    print(f"lever axis: arc R {LEVER_R:g}, length {ax.length:.3f}, {np.degrees(LEVER_LEN / LEVER_R):.3f} deg; "
          f"start ({a0.X:.3f}, {a0.Y:.3f}) tangent {tuple(round(v, 4) for v in ax.tangent_at(0))[:2]}, end ({a1.X:.3f}, {a1.Y:.3f})")
    parts.append(("water_key_lever_axis", ax))
    up, ru, cu = lever_upper_arc(d["mouthpipe_centerline"], ax, ub.max.Y)
    ax, up = lever_shorten(d["mouthpipe_centerline"], ax, up, cu, ru)  # 幅 3 の腕の先だけ短くする(レバー管・台の高さは変えない)
    parts = [(k, ax if k == "water_key_lever_axis" else v) for k, v in parts]
    u0, u1 = up.position_at(0), up.position_at(1)
    print(f"lever upper arc: R {ru:.3f}, centre ({cu[0]:.3f}, {cu[1]:.3f}), length {up.length:.3f}, start ({u0.X:.3f}, {u0.Y:.3f}), end ({u1.X:.3f}, {u1.Y:.3f}), "
          f"tip gap {(u1 - ax.position_at(1)).length:.3f}, start tangent {tuple(round(v, 4) for v in up.tangent_at(0))[:2]}")
    parts.append(("water_key_lever_upper_arc", up))
    lt, (tx, ty) = lever_tube(d["mouthpipe_centerline"], cu, ru)
    print(f"lever tube: centre ({tx:.3f}, {ty:.3f}, 0), d {LEVER_TUBE_OD:g} x {LEVER_TUBE_ID:g}, z ±{LEVER_TUBE_L / 2:g}, volume {lt.volume:.3f}, valid {lt.is_valid}")
    parts.append(("water_key_lever_tube", lt))
    H, F, C, sH = perp_h(d["mouthpipe_centerline"], (tx, ty))
    tH = d["mouthpipe_centerline"].tangent_at(sH, position_mode=__import__("build123d").PositionMode.LENGTH)
    print(f"perpendicular H: from the lever tube axis ({tx:.3f}, {ty:.3f}) to the mouthpipe surface F ({F.X:.3f}, {F.Y:.3f}), length {H.length:.3f}; "
          f"centerline point C ({C.X:.3f}, {C.Y:.3f}) at {sH:.3f} from the thick end; H . tangent {(F - C).normalized().dot(tH):.1e}")
    parts.append(("water_key_h", H))
    U = base_u((tx, ty), F)
    print(f"base U: width {BASE_W:g}, arc R {BASE_R:g} about the lever tube axis; {len(U.edges())} edges, closed {U.is_closed}, length {U.length:.3f}")
    parts.append(("water_key_base_u", U))
    base = water_key_base(d["mouthpipe_centerline"], (tx, ty), F, sH)
    bb_ = base.bounding_box()
    if BASE_AXIS_HOLE_D:  # 管軸の貫通孔(Z、レバー管の軸)
        from build123d import Align, Cylinder, Location
        hz = bb_.size.Z + 2.0
        base = base - Location((tx, ty, bb_.min.Z - 1.0)) * Cylinder(BASE_AXIS_HOLE_D / 2, hz, align=(Align.CENTER, Align.CENTER, Align.MIN))
        print(f"water key base: axis hole d {BASE_AXIS_HOLE_D:g} through Z at ({tx:.3f}, {ty:.3f})")
    print(f"water key base: {BASE_W:g} wide, {BASE_H:g} in Z, slot {LEVER_TUBE_L:g}, wall {BASE_T:g}; volume {base.volume:.3f}, {len(base.solids())} solid(s), valid {base.is_valid}, z {bb_.min.Z:.3f}..{bb_.max.Z:.3f}")
    parts.append(("water_key_base", base))
    sb = seat_blank_outline((tx, ty), F)
    sbb = sb.bounding_box()
    print(f"seat blank ellipse {SEAT_LEN:g} (Z) x {SEAT_W:g}: centre F, z {sbb.min.Z:.3f}..{sbb.max.Z:.3f}")
    parts.append(("water_key_seat_blank", sb))
    seat, rep = water_key_seat(d["mouthpipe_centerline"], F, sH)
    print(f"water key seat: wrap {SEAT_LEN:g} x {SEAT_W:g}, t {SEAT_T:g}; volume {seat.volume:.3f} (flat {np.pi * SEAT_LEN * SEAT_W / 4 * SEAT_T:.3f}), valid {seat.is_valid}")
    print("  report:", {k: (round(v, 4) if isinstance(v, float) else v) for k, v in rep.items() if k not in ("edge_ratios",)})
    parts.append(("water_key_seat", seat))
    vb = base.volume
    base = base - seat  # 台は座で切り取られる(2026-12-15 ユーザー指示)
    bs = sorted(base.solids(), key=lambda x: -x.volume)
    print(f"  base pieces after the cut: {[round(x.volume, 4) for x in bs]} (keep the largest; the small ones are left between the seat's inner face and the tube)")
    base = bs[0]
    print(f"water key base cut by the seat: volume {vb:.3f} -> {base.volume:.3f}, {len(base.solids())} solid(s), valid {base.is_valid}")
    parts = [(k, base if k == "water_key_base" else v) for k, v in parts]
    arm = lever_arm(ax, up, ub.max.Y - CUP_T)
    from build123d import Cylinder, Location

    v_arm = arm.volume
    arm = arm - Location((tx, ty, 0.0)) * Cylinder(LEVER_TUBE_OD / 2, LEVER_TUBE_L)  # レバー管の外面で切る(管の中に腕を残さない、2026-12-15 ユーザー指示)
    print(f"lever arm cut by the lever tube's outer surface: volume {v_arm:.3f} -> {arm.volume:.3f}, {len(arm.solids())} solid(s)")
    print(f"lever arm: t {LEVER_ARM_T:g}, volume {arm.volume:.3f}, valid {arm.is_valid}, bbox x {arm.bounding_box().min.X:.3f}..{arm.bounding_box().max.X:.3f}")
    parts.append(("water_key_lever_arm", arm))
    el = lever_pad_ellipse(ax)
    eb = el.bounding_box()
    print(f"pad ellipse {PAD_LEN:g} x {PAD_W:g}: ends {tuple(round(v, 3) for v in el.position_at(0.5))} (tip, on the end face) .. {tuple(round(v, 3) for v in el.position_at(0))}, z {eb.min.Z:.3f}..{eb.max.Z:.3f}")
    parts.append(("water_key_lever_pad_ellipse", el))
    va = arm.volume
    arm, pad = lever_pad(ax, arm, lever_arm(ax, up, ub.max.Y - CUP_T, half=2 * PAD_W))
    va2 = arm.volume
    arm = arm - lever_root_v_cut(d["mouthpipe_centerline"])
    print(f"lever root V cut: arm {va2:.3f} -> {arm.volume:.3f}, {len(arm.solids())} solid(s), valid {arm.is_valid}")
    parts = [(k, arm if k == "water_key_lever_arm" else v) for k, v in parts]
    print(f"lever pad: volume {pad.volume:.3f}, valid {pad.is_valid}; arm + pad {va:.3f} -> {arm.volume:.3f}, {len(arm.solids())} solid(s), valid {arm.is_valid}")
    # 作図用の線は表示しない(2026-12-15 ユーザー指示)。吹込管の芯線は残す
    if open_:  # レバーを押して開いた状態(腕・皿・コルクをレバー管の軸まわりに回す)
        from build123d import Axis

        dd = dict(parts)
        ang = lever_open_angle(dd["water_key_lever_arm"], dd["mouthpipe_wall"], (tx, ty))
        axz = Axis((tx, ty, 0.0), (0, 0, 1))
        mv = {"water_key_lever_arm", "water_key_cup", "water_key_cork"}
        parts = [(k, v.rotate(axz, ang) if k in mv else v) for k, v in parts]
        print(f"lever open: rotated {ang:.3f} deg about the lever tube axis until the pad end touches the mouthpipe")
    construction = {"water_key_h", "water_key_base_u", "water_key_seat_blank", "water_key_lever_axis", "water_key_lever_upper_arc", "water_key_lever_pad_ellipse"}
    parts = [(k, v) for k, v in parts if k not in construction]
    col = {"water_key_seat": "#c0c0c8", "water_key_seat_blank": "#ff4040", "water_key_base": "#d8b860", "water_key_base_u": "#ff4040", "water_key_h": "#ff4040", "water_key_lever_pad_ellipse": "#ff4040", "water_key_lever_arm": "#d8b860", "water_key_lever_tube": "#d8b860", "water_key_lever_upper_arc": "#ff4040", "water_key_lever_axis": "#ff4040", "water_key_cup": "#d8b860", "water_key_cork": "#b08050", "mouthpipe_wall": "#e0a020", "mouthpipe_centerline": "#00c0ff", "water_key_nipple": "#c0c0c8"}
    return parts, col


def base_height(w=None, t=None, **src):
    """水抜き台の高さ = 垂線 H の長さ(レバー管の軸から管の外面まで)。形の演算なしで、assembly と同じ寸法の決め方で求める。
    w・t を渡せば assembly_on と同じく、その管について(2026-12-19、台の高さを吹込管とそろえるため)。"""
    global _SRC
    if w is not None:
        _SRC = dict(w=w, t=t, **src)
    try:
        d = dict(build())
        wl = d["mouthpipe_centerline"]
        P, sp = point_p(wl)
        y_nip = P.Y - outer_d(wl, sp) / 2 - V_CYL_DROP - V_BOSS_H  # 臼の ⌀6 の下端
        y0 = y_nip - cup_gap()  # 皿の上面
        hc = CUP_D / 2 / np.tan(np.radians(CUP_CONE_ANGLE / 2))
        ax = lever_axis(wl, y0 - CUP_T - hc)
        _, ru, cu = lever_upper_arc(wl, ax, y0)
        _, q = lever_tube(wl, cu, ru)
        H, _, _, sH = perp_h(wl, q)
        return H.length, sH
    finally:
        _SRC = None


def assembly_on(w, t, prefix="", **src):
    """吹込管と同じ水抜きを、ほかの管(組立の芯線 w・壁 t)に付ける(2026-12-19 ユーザー指示: model202611 の吹込管、bb34 の U)。
    src: _SRC のほかの項目(outer_d・key_s・seat_surface・pose・lever_tube_dx)。返り値: {部品名: 組立の形}(壁は穴をあけたもの、
    名前は "wall"、水抜きの部品は prefix + 名前)。"""
    global _SRC
    _SRC = dict(w=w, t=t, **src)
    try:
        parts, _ = assembly()
        back = POSE.inverse()
    finally:
        _SRC = None
    out = {}
    for k, v in parts:
        if k == "mouthpipe_centerline":
            continue
        out["wall" if k == "mouthpipe_wall" else prefix + k] = back * v
    return out


if __name__ == "__main__":
    main()
