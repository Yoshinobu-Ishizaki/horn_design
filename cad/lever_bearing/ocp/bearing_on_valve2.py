"""レバーベアリングを第 2 植込の回転子の上に乗せる(2026-12-06)。第 1・3 植込も同じ(2026-12-06、レバーは lever_assy.LEVERS)。

- 球(φ5)の中心の x・y = 回転子の足の中心 (f, f)(f = FOOT_DIST / √2 = 7.0711、第 2 植込は x = 0)。
- 向き: ベアリングの単品の座標のまま(軸 rod は +Y、植込組立の Y と同じ)。
- 高さ: 球のカットの -Z の面(単品で z = -BALL_H = -2)を、回転子の腕の先の円筒のボスの上の面(Z1 + PIN_RAISE = 69.5、2026-12-12。前は Z1 = 69)に合わせる → 球の中心 Z = 71.5。
2レバーの先端の突起(φ5 の円柱、lever2 の faces_16)にも 1 つ(2026-12-06):
- 球の中心は突起の軸の上。球のカットの -Z の面を突起の端面(faces_17)に合わせる(単品の +Z = 突起の外向き)。
- 軸(単品の +Y)は組立の -Y へ向ける。
2 つの軸をつなぐ φ3 のロッド(2026-12-06):
- 外輪+軸は、φ5 の玉に対して球の中心のまわりに回れる。2 つの外輪+軸を、それぞれ球の中心のまわりに(いちばん小さい回転で)回し、
  2 つの軸を、2 つの球の中心を結ぶ直線の上に乗せる(玉は動かさない)。
- その間(2 つの軸の先端の面の間)を φ3(LINK_D)のロッドでつなぐ(同じ直線の上)。

    uv run python cad/lever_bearing/ocp/bearing_on_valve2.py
表示は第 2 植込(ケース・枝管・抜差・指掛け)と、ローター・回転子など、レバー周り(レバーベース・レバーホルダ・2レバーの組)と一緒。
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "cad") / "rotor" / "ocp"))
import valve2_assy  # noqa: E402,F401  (import パスを整える)


def location(valve="valve2"):
    """単品の座標 → 植込組立の座標(平行移動だけ)。"""
    from build123d import Pos

    import bearing as B
    import revolver as RV
    import valve_row as VR

    import rotor_assy as RA

    f = RV.FOOT_DIST / 2**0.5
    sx = -1 if valve in RA.MIRRORED else 1  # 回転子を YZ 平面に対して反転した植込(第 1)は足が -X 側
    return Pos(VR.VALVES[valve] + sx * f, f, RV.Z1 + RV.PIN_RAISE + B.BALL_H)  # 腕の先の円筒のボスの上(2026-12-12 +0.5)


def lever_location(name="lever2"):
    """レバー name の突起の端面に置く Location(単品の +Z = 突起の外向き、単品の +Y = 組立の -Y)。"""
    from build123d import Location, Plane, Vector

    import bearing as B
    import lever2 as L
    import lever_assy as LA
    import valve12_ferrules as VF

    slot, _, h, side = LA.LEVERS[name]
    h = L.BOSS_H if h is None else h
    hloc, _ = VF.holder_location()
    lloc = LA.lever_location(hloc, slot)
    m = L.tip_centre()
    end = L.THICK + h if side > 0 else -h  # 突起の端面(レバーの単品の z)
    c = lloc * Location((m.X, m.Y, end + side * B.BALL_H))
    o = lloc * Location((m.X, m.Y, end))
    p, n = c.position, (c.position - o.position).normalized()
    y = Vector(0, -1, 0)
    assert abs(n.dot(y)) < 1e-9, f"突起の軸 {n} が Y に垂直でない"
    return Location(Plane(origin=p, x_dir=y.cross(n), z_dir=n))


LINK_D = 3.0  # 2 つの軸をつなぐロッドの径


def _turned(loc, new_y):
    """loc(単品 → 組立)を、原点(球の中心)のまわりに、単品の +Y の向きが new_y になるよう、いちばん小さい回転で回した Location。"""
    import numpy as np
    from build123d import Location, Plane, Vector

    y0 = np.array(list(loc.y_axis.direction))
    z0 = np.array(list(loc.z_axis.direction))
    y1 = np.array(new_y, float) / np.linalg.norm(new_y)
    ax = np.cross(y0, y1)
    s, c = np.linalg.norm(ax), float(y0 @ y1)
    if s > 1e-15:
        k = ax / s
        K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
        R = np.eye(3) + s * K + (1 - c) * K @ K
    else:
        R = np.eye(3)
    z1 = R @ z0
    return Location(Plane(origin=loc.position, x_dir=Vector(*np.cross(y1, z1)), z_dir=Vector(*z1)))


def link(name="lever2"):
    """(回転子側の外輪+軸の Location, レバー側の Location, 2 つの球の中心, 結ぶロッドの両端)。"""
    import numpy as np

    import bearing as B
    import lever_assy as LA

    la, lb = location(LA.LEVERS[name][1]), lever_location(name)
    a, b = np.array(list(la.position)), np.array(list(lb.position))
    u = (b - a) / np.linalg.norm(b - a)
    ta, tb = _turned(la, u), _turned(lb, -u)
    return ta, tb, a, b, (a + B.ROD_END * u, b - B.ROD_END * u)


def parts():
    """第 1〜3 植込の、回転子側とレバー側のベアリング(玉・外輪+軸)と連絡棒。"""
    import numpy as np
    from build123d import Align, Cylinder, Location, Plane, Vector

    import bearing as B
    import lever_assy as LA

    out = []
    for name, (_, valve, _, _) in LA.LEVERS.items():
        ta, tb, a, b, (p, q) = link(name)
        d = q - p
        rod = Location(Plane(origin=Vector(*p), z_dir=Vector(*d))) * Cylinder(LINK_D / 2, float(np.linalg.norm(d)), align=(Align.CENTER, Align.CENTER, Align.MIN))
        out += [(f"{valve}_lever_bearing_ball", location(valve) * B.bearing()), (f"{valve}_lever_bearing_outer", ta * B.outer()),
                (f"{name}_bearing_ball", lever_location(name) * B.bearing()), (f"{name}_bearing_outer", tb * B.outer()), (f"{name}_link_rod", rod)]
    return out


def valve4_aux(rod_dir=(0.0, 1.0, 0.0)):
    """補助(2026-12-06): 第 4 の回転子の腕の先の円筒(φ6)の軸に球の中心をそろえ、球の -Z のカットの面を回転子の上面(Z1)に載せた
    ベアリング(玉・外輪+軸)。腕の先の円筒は回転子の上面より PIN_RAISE 高い(2026-12-12)。軸(円筒部)は単品のまま +Y。第 4 は回転子を -90° 回しているので、円筒の軸は植込の軸から (+PIN_C_y, -PIN_C_x)。"""
    from build123d import Pos, Rot

    import bearing as B
    import revolver as RV
    import valve_row as VR

    import math

    c = (VR.VALVES["valve4"] + RV.PIN_C[1], -RV.PIN_C[0], RV.Z1 + RV.PIN_RAISE + B.BALL_H)  # 腕の先の円筒の上の面(ボス、2026-12-12 +0.5)
    loc = Pos(*c) * Rot(0, 0, math.degrees(math.atan2(-rod_dir[0], rod_dir[1])))  # 軸を +Y から rod_dir へ(2026-12-06)
    return [("valve4_lever_bearing_ball", loc * B.bearing()), ("valve4_lever_bearing_outer", loc * B.outer())], c


def bb_return_parts():
    """第 1 の 2 階(valve1_tube_F2_45)から出ている補助管(Bb の戻り、bb_return.hook)と、その両端の桂 {名前: 形}(2026-12-06)。
    全体モデルの hook の前までを組んで(assy_with_valves.setup、表示しない)作る。shape_cache で覚える。"""
    from shape_cache import cached

    def build():
        import numpy as np

        import assy_with_valves as AW
        import valve12_ferrules as VF

        sys.path.insert(0, str(VF.ROOT / "cad/model202611/valve_assy/bb_return/ocp"))
        import bb_return as BR

        M, bell, branch, screw, ps, ns = AW.setup()
        _, p0, n0, _ = BR.hook(M, branch, list(zip(ns, ps)) + [("bell03_bell_wall", bell), ("bellscrew", screw)])
        d = dict(zip(n0, p0))
        js = {}
        for k, (line, at, pr) in VF.ON_LINES.items():
            if line == "bb_return_centerline":
                q, t = d[line].position_at(at), d[line].tangent_at(at)
                js[k] = (np.array([q.X, q.Y, q.Z]), np.array([t.X, t.Y, t.Z]) / t.length, pr)
        return {"bb_return_wall": d["bb_return_wall"], "bb_return_centerline": d["bb_return_centerline"], **dict(VF.ferrules(js)),
                "bell03_bell_wall": bell}  # ベル(2026-12-06)

    return cached("lever_view_bb_return", 0, Path(__file__), build)


def _solve_angle(g, lim=60.0):
    """g(角度) = 0 の、0 にいちばん近い根(度)。"""
    import numpy as np
    from scipy.optimize import brentq

    xs = np.arange(-lim, lim + 1e-9, 0.05)
    v = [g(x) for x in xs]
    roots = [brentq(g, xs[k], xs[k + 1]) for k in range(len(xs) - 1) if v[k] * v[k + 1] <= 0]
    return min(roots, key=abs)


def _link_shapes(la, lb):
    """回転子側の Location la・レバー側の Location lb(原点 = 球の中心)から、2 つの外輪+軸と連絡棒(軸をつなぐ向きへ回したもの)。"""
    import numpy as np
    from build123d import Align, Cylinder, Location, Plane, Vector

    import bearing as B

    a, b = np.array(list(la.position)), np.array(list(lb.position))
    u = (b - a) / np.linalg.norm(b - a)
    p, q = a + B.ROD_END * u, b - B.ROD_END * u
    rod = Location(Plane(origin=Vector(*p), z_dir=Vector(*(q - p)))) * Cylinder(LINK_D / 2, float(np.linalg.norm(q - p)), align=(Align.CENTER, Align.CENTER, Align.MIN))
    return _turned(la, u) * B.outer(), _turned(lb, -u) * B.outer(), rod


LINK4_INNER = 123.0  # 第 4 の連絡棒のくの字の内角(2026-12-06。150 → 135 → 130 → 123: 曲げを対称に置き、静止のとき回転子と 0.1 以上)
LINK4_BEND_R = 5.0  # 連絡棒の曲げの芯線の R(下限、2026-12-06)


def _link4_shapes(la, lb):
    """第 4 の連絡棒(くの字、2026-12-06): 2 つのベアリングに対して対称。2 本の直線の交点 V は AB の垂直二等分線の上、
    三角形 A V B の V の角が LINK4_INNER(A・B での AB からの振れは (180 - 内角)/2 ずつ)。V は A → B の向きから時計回りの側
    (静止のとき +X 側: 回転子側のベアリングが +X 側へ倒れる)。2 つの外輪+軸は V に向け、軸の端面から直線、V のところを
    芯線 R LINK4_BEND_R の円弧で曲げ、直線でもう一方の端面へ(φ LINK_D)。戻り値: (回転子側の外輪+軸, レバー側の外輪+軸, 連絡棒, A での振れ(度))。"""
    import math

    import numpy as np
    from build123d import Circle, Line, Plane, ThreePointArc, Vector, Wire, sweep

    import bearing as B

    a, b = np.array(list(la.position)), np.array(list(lb.position))
    L = float(np.linalg.norm(b - a))
    u = (b - a) / L
    n = np.array([u[1], -u[0], 0.0])  # A → B から時計回り(水平)
    ta = (math.pi - math.radians(LINK4_INNER)) / 2  # A・B での振れ
    v = (a + b) / 2 + L / 2 * math.tan(ta) * n
    u1, u2 = (v - a) / np.linalg.norm(v - a), (v - b) / np.linalg.norm(v - b)
    t = LINK4_BEND_R * math.tan(ta)  # 交点から円弧の端まで(曲げ角 = 2·ta)
    e1, e2 = a + B.ROD_END * u1, b + B.ROD_END * u2
    t1, t2 = v - t * u1, v - t * u2
    if np.linalg.norm(t1 - a) < B.ROD_END:
        raise ValueError("bend starts inside the bearing rod")
    bis = (-u1 - u2) / np.linalg.norm(-u1 - u2)
    mid = v + (LINK4_BEND_R / math.cos(ta) - LINK4_BEND_R) * bis
    P = lambda q: Vector(*map(float, q))  # noqa: E731
    path = Wire([Line(P(e1), P(t1)), ThreePointArc(P(t1), P(mid), P(t2)), Line(P(t2), P(e2))])
    rod = sweep(Plane(origin=P(e1), z_dir=P(u1)) * Circle(LINK_D / 2), path=path)
    return _turned(la, u1) * B.outer(), _turned(lb, u2) * B.outer(), rod, math.degrees(ta)


PRESS_TURN = 90.0  # 押し切ったときの回転子の回転(ストッパーゴムからゴムまで)


def lever4_sweep(d, piv4, a4, b4, other="bell03_bell_wall", step=22.5, with_rotor=False):
    """第 4 レバーの動く範囲(回転子 0〜90°、レバーはそれに合わせて回る)で、動く部品(レバー・指板・レバー側の玉・2 つの外輪+軸・連絡棒)と
    other の最小距離の変化(回転子の角度 step 刻み)。距離 0 の部品は重なりの体積も。d: {名前: 形}(静止の状態)。
    戻り値: [(回転子の角度, レバーの角度, 距離, いちばん近い部品, {部品: 重なりの体積})]。"""
    import numpy as np
    from build123d import Pos, Rot

    import valve_row as VR

    x4 = VR.VALVES["valve4"]
    L4 = float(np.linalg.norm(np.array(b4) - np.array(a4)))
    lev4 = lambda t: Pos(piv4[0], piv4[1], 0) * Rot(0, 0, t) * Pos(-piv4[0], -piv4[1], 0)  # noqa: E731
    def at(ph):
        rot4 = Pos(x4, 0, 0) * Rot(0, 0, ph) * Pos(-x4, 0, 0)
        ob = rot4 * d[other] if with_rotor else d[other]  # with_rotor: other は回転子と一緒に回る(第 4 の回転子)
        la4 = rot4 * Pos(*a4)
        a1 = np.array(list(la4.position))
        th = _solve_angle(lambda t: float(np.linalg.norm(a1 - np.array(list((lev4(t) * Pos(*b4)).position)))) - L4)
        R4 = lev4(th)
        oa, ob_, rod, _ = _link4_shapes(la4, R4 * Pos(*b4))
        ps = {"lever4": R4 * d["lever4"], "lever4_finger_plate": R4 * d["lever4_finger_plate"], "lever4_bearing_ball": R4 * d["lever4_bearing_ball"],
              "lever4_bearing_outer": ob_, "valve4_lever_bearing_outer": oa, "lever4_link_rod": rod}
        ds = sorted((s.distance_to(ob), k) for k, s in ps.items())
        ov = {}
        for dd, k in ds:
            if dd < 1e-6:
                x = ps[k] & ob
                ov[k] = x.volume if x is not None else 0.0
        return ph, th, ds[0][0], ds[0][1], ov

    rows = [at(float(ph)) for ph in np.arange(0, PRESS_TURN + 1e-9, step)]
    return rows, min(rows, key=lambda r: r[2])


def pressed(names, shapes, piv4, a4, b4):
    """第 1・第 4 レバーを押し切った状態の形(names に対応する list)。回転子は 90° 回る(第 1 は反時計回り = 第 2 の時計回りの鏡像、
    第 4 は -y 側のゴムから +y 側のゴムへ反時計回り)。レバーは連絡棒の長さが変わらない角度(0 に近い根)だけ鍵管の軸のまわりに回る。
    連絡棒・外輪+軸は 2 つの球の中心を結ぶ向きに置き直す。お互いの距離(第 1 の組と第 4 の組)を出す。"""
    import math

    import numpy as np
    from build123d import Location, Pos, Rot

    import lever_assy as LA
    import valve12_ferrules as VF
    import valve_row as VR

    d = dict(zip(names, shapes))
    # 第 1: レバーの軸は X に平行(鍵管)、回転子は第 1 の植込の軸(Z)のまわり
    hloc, _ = VF.holder_location()
    piv1 = (LA.lever_location(hloc, LA.LEVERS["lever1"][0]) * Location((0, 0, 0))).position
    x1 = VR.VALVES["valve1"]
    rot1 = Pos(x1, 0, 0) * Rot(0, 0, PRESS_TURN) * Pos(-x1, 0, 0)
    la0, lb0 = location("valve1"), lever_location("lever1")
    a1 = np.array(list((rot1 * la0).position))
    L1 = float(np.linalg.norm(np.array(list(la0.position)) - np.array(list(lb0.position))))
    lev1 = lambda phi: Pos(0, piv1.Y, piv1.Z) * Rot(phi, 0, 0) * Pos(0, -piv1.Y, -piv1.Z)  # noqa: E731
    phi1 = _solve_angle(lambda f: float(np.linalg.norm(a1 - np.array(list((lev1(f) * lb0).position)))) - L1)
    R1 = lev1(phi1)
    # 第 4: レバーの軸は Z(鍵管)、回転子は第 4 の植込の軸(Z)のまわり
    x4 = VR.VALVES["valve4"]
    rot4 = Pos(x4, 0, 0) * Rot(0, 0, PRESS_TURN) * Pos(-x4, 0, 0)
    la4 = rot4 * Pos(*a4)
    a41 = np.array(list(la4.position))
    L4 = float(np.linalg.norm(np.array(b4) - np.array(a4)))
    lev4 = lambda t: Pos(piv4[0], piv4[1], 0) * Rot(0, 0, t) * Pos(-piv4[0], -piv4[1], 0)  # noqa: E731
    th4 = _solve_angle(lambda t: float(np.linalg.norm(a41 - np.array(list((lev4(t) * Pos(*b4)).position)))) - L4)
    R4 = lev4(th4)
    moves = {"valve1_rotor": rot1, "valve1_revolver": rot1, "valve1_lever_bearing_ball": rot1,
             "lever1": R1, "lever1_finger_plate": R1, "lever1_key_tube": R1, "lever1_bearing_ball": R1,
             "valve4_rotor": rot4, "valve4_revolver": rot4, "valve4_lever_bearing_ball": rot4,
             "lever4": R4, "lever4_finger_plate": R4, "lever4_bearing_ball": R4, "lever4_centerline": R4, "lever4_centerline_to_bearing": R4}
    for n, m in moves.items():
        d[n] = m * d[n]
    d["valve1_lever_bearing_outer"], d["lever1_bearing_outer"], d["lever1_link_rod"] = _link_shapes(rot1 * la0, R1 * lb0)
    d["valve4_lever_bearing_outer"], d["lever4_bearing_outer"], d["lever4_link_rod"], _ = _link4_shapes(la4, R4 * Pos(*b4))
    ln = d["lever4_centerline"].edges()[0]
    for tag, e in (("rest", R4.inverse() * ln), ("pressed", ln)):
        t = -e.tangent_at(1)  # 直線の先端(+Y 側)へ
        print(f"lever 4 +Y line {tag}: {math.degrees(math.atan2(t.X, t.Y)):+.4f} deg from +Y, {math.degrees(math.atan2(t.Y, t.X)):.4f} deg from +X")
    print(f"pressed: rotor 1 and rotor 4 turn {PRESS_TURN:g} deg; lever 1 turns {phi1:+.4f} deg about its key tube (X), "
          f"lever 4 turns {th4:+.4f} deg about its key tube (Z)")
    g1 = ["lever1", "lever1_finger_plate", "lever1_key_tube", "lever1_bearing_ball", "lever1_bearing_outer", "lever1_link_rod",
          "valve1_lever_bearing_ball", "valve1_lever_bearing_outer", "valve1_revolver"]
    g4 = ["lever4", "lever4_finger_plate", "lever4_bearing_ball", "lever4_bearing_outer", "lever4_link_rod", "lever4_holder", "lever4_key_tube",
          "valve4_lever_bearing_ball", "valve4_lever_bearing_outer", "valve4_revolver"]
    res = []
    for n1 in g1:
        for n4 in g4:
            dist = d[n1].distance_to(d[n4])
            ov = 0.0
            if dist < 1e-6:
                x = d[n1] & d[n4]
                ov = x.volume if x is not None else 0.0
            res.append((dist, ov, n1, n4))
    res.sort()
    print("lever 1 group vs lever 4 group (pressed), nearest pairs: " + "; ".join(f"{n1}–{n4} {dist:.4f}" + (f" overlap {ov:.4f}" if ov > 1e-9 else "")
                                                                         for dist, ov, n1, n4 in res[:6]))
    return [d[n] for n in names]


def lever4_parts(cl4, bbr=None):
    """第 4 レバーの組(2026-12-06): 回転子のベアリング A —くの字の連絡棒— レバー側のベアリング B、レバー(芯線は G2 のスプライン + B の下の
    Z に平行な直線)、指板。cl4: 第 4 レバーの芯線(直線 + 円弧、valve12_ferrules.lever_parts の lever4_centerline)。
    戻り値: ([(名前, 形)], 鍵管の軸の点, A, B)。全体の表示(main_slide_fit)でも使う。"""
    import numpy as np

    import valve12_ferrules as VF
    import valve_row as VR

    import bearing as B
    import lever4 as L4
    import lever4_holder as L4H

    from build123d import Pos

    if bbr is None:  # 全体モデル(main_slide_fit)からは、組立に既にある補助管を渡す(作り直さない、2026-12-08)
        bbr = bb_return_parts()
    piv4 = L4H.pivot(*VF.bbr_v1_joint())
    _, c4 = valve4_aux()
    r4, mi = L4.rod_direction(piv4, c4, (VR.VALVES["valve4"], 0.0))  # 押し切ったとき B の x が植込の軸の x(2026-12-06)
    aux4, c4 = valve4_aux(r4)
    b4 = np.array(c4) + L4.link_len() * r4  # レバー側のベアリングの球の中心
    print(f"valve4 bearing (aux): ball centre A {[round(v, 4) for v in c4]}; lever-side ball centre B {np.round(b4, 4).tolist()}; "
          f"link A->B {np.round(r4, 6).tolist()} ({mi['deg']:+.4f} deg from +Y), A-B {L4.link_len():g}; "
          f"B x when pressed {mi['b_end_x']:.4f}; link angle from +Y at rotor 0/45/90 deg {np.round(mi['psi_ends'], 4).tolist()}, "
          f"range {np.round(mi['psi_range'], 4).tolist()}, mean {mi['psi_mean']:+.4f}; "
          f"lever 4 turns {mi['lever_turn']:.4f} deg (range {np.round(mi['lever_range'], 4).tolist()})")

    oa4, ob4, link4, ta4 = _link4_shapes(Pos(*c4), Pos(*b4))  # くの字の連絡棒(2026-12-06)
    print(f"lever 4 link: symmetric bend, centreline R {LINK4_BEND_R:g}, inner {LINK4_INNER:g} deg; each rod {ta4:.4f} deg off A-B "
          f"({mi['deg'] + ta4:+.4f} deg from +Y at rest); valid {link4.is_valid}, volume {link4.volume:.4f}")
    aux4 = [(n, oa4 if n == "valve4_lever_bearing_outer" else sh) for n, sh in aux4]
    aux4 += [("lever4_bearing_ball", Pos(*b4) * B.bearing()), ("lever4_bearing_outer", ob4), ("lever4_link_rod", link4)]
    end4 = L4.lever_end(b4)
    w4, inf = L4.to_bearing(cl4, piv4, end4, (bbr["bb_return_centerline"], 6.4))
    print(f"lever4 → lever-side bearing: spline from the arc end {[round(float(v), 4) for v in inf['start']]} to {[round(float(v), 4) for v in inf['end']]}: "
          f"{inf['spline_len']:.4f} (chord {inf['chord']:.4f}; a, b, s1, s2 {np.round(inf['x'], 4).tolist()}), min R {inf['min_R']:.3f}, "
          f"curvature at the ends {inf['kap_ends'][0]:.5f} / {inf['kap_ends'][1]:.1e}, bending energy {inf['energy']:.5f}; "
          f"clearance to bb_return outer (centreline - 6.4) {inf['clear']:.4f}, OCC {w4.edges()[0].distance_to(bbr['bb_return_wall']):.4f}; "
          f"line {L4.END_LINE:g} up (+Z) to the phi 4 end {np.round(end4, 4).tolist()} (ball's -Z cut face)")
    aux4.append(("lever4_centerline_to_bearing", w4))
    lever4 = L4.lever_solid(cl4, w4, L4H.pivot(*VF.bbr_v1_joint()))  # φ4 の丸棒、鍵管の外面で切る(2026-12-06)
    print(f"lever4 solid: valid {lever4.is_valid}, solids {len(lever4.solids())}, volume {lever4.volume:.4f}")
    aux4.append(("lever4", lever4))
    fp4, fpf = L4.finger_plate(cl4)  # 第 4 指板(2026-12-06)
    fb = fp4.bounding_box()
    print(f"lever4 finger plate: valid {fp4.is_valid}, solids {len(fp4.solids())}, volume {fp4.volume:.4f}, inner face area {fpf.area:.4f}; "
          f"bbox x {fb.min.X:.3f}..{fb.max.X:.3f}, y {fb.min.Y:.3f}..{fb.max.Y:.3f}, z {fb.min.Z:.3f}..{fb.max.Z:.3f}")
    aux4.append(("lever4_finger_plate", fp4))
    return aux4, piv4, c4, b4


def main():
    import math

    import numpy as np
    from ocp_vscode import Camera

    import all_slides as A
    import lever_assy as LA
    import rotor_assy as RA
    import valve12_ferrules as VF
    import valve_row as VR
    from claude_cad.viewer import show

    base = valve2_assy.build()
    row = VR.build_row_cached()
    for v in ("valve1", "valve3"):
        case, ks, kn = row[v]
        base += [(f"{v}_case", case)] + list(zip(kn, ks))
    case4, _, _ = VR.place_unit(VR.VALVES["valve4"], knuckles=False)  # 第 4 植込の周辺(2026-12-06)
    base += [("valve4_case", case4)] + list(zip(A.V4_NAMES, A.valve4_knuckles()))
    base += [(n, s) for n, s in bb_return_parts().items() if not n.endswith("centerline")]  # 第 1 の 2 階から出ている補助管と桂(2026-12-06)
    rot = RA.parts(["valve1", "valve2", "valve3", "valve4"])
    lv = VF.lever_parts()  # レバー周り(桂の位置は固定の値から)
    lb = parts()
    aux4, piv4, c4, b4 = lever4_parts(dict(lv)["lever4_centerline"])
    names = [n for n, _ in base] + [n for n, _, _ in rot] + [n for n, _ in lv] + [n for n, _ in lb] + [n for n, _ in aux4]
    shapes = [s for _, s in base] + [s for _, s, _ in rot] + [s for _, s in lv] + [s for _, s in lb] + [s for _, s in aux4]
    colors = (["#c8a040" if n.startswith("valve") else "#d8b860" for n, _ in base] + [c for _, _, c in rot] + [VF.COLOR] * len(lv)
              + (["#c8c8c8", "#e0e0e0"] * 2 + ["#a0a0a0"]) * len(LA.LEVERS) + ["#c8c8c8", "#e0e0e0", "#c8c8c8", "#e0e0e0", "#a0a0a0", "#ff2020", "#c8c8c8", "#c8c8c8"])
    if "--bell-sweep" in sys.argv:  # 第 4 レバーの動く範囲でのベルとの距離(2026-12-06)
        rows, mn = lever4_sweep(dict(zip(names, shapes)), piv4, c4, b4)
        print("lever 4 group vs bell over the stroke (rotor deg, lever deg, min distance, nearest part): "
              + "; ".join(f"{ph:.1f}/{th:.3f}: {dd:.4f} {k}" + "".join(f" (overlap {n_} {v:.4f})" for n_, v in ov.items()) for ph, th, dd, k, ov in rows))
        print(f"lever 4 group vs bell: minimum over the stroke {mn[2]:.4f} at rotor {mn[0]:.3f} deg (lever {mn[1]:.4f} deg), {mn[3]}")
    if "--rotor-sweep" in sys.argv:  # 第 4 レバーの動く範囲での第 4 の回転子との距離(2026-12-06)
        rows, mn = lever4_sweep(dict(zip(names, shapes)), piv4, c4, b4, other="valve4_revolver", with_rotor=True)
        print("lever 4 group vs valve 4 revolver over the stroke (rotor deg, lever deg, min distance, nearest part): "
              + "; ".join(f"{ph:.1f}/{th:.3f}: {dd:.4f} {k}" + "".join(f" (overlap {n_} {v:.4f})" for n_, v in ov.items()) for ph, th, dd, k, ov in rows))
    if "--pressed" in sys.argv:  # 第 1・第 4 レバーを押し切った状態(2026-12-06)
        shapes = pressed(names, shapes, piv4, c4, b4)
    for name, (_, valve, _, _) in LA.LEVERS.items():
        ta, tb, a, b, (p0, p1) = link(name)
        q = lever_location(name)
        ang = math.degrees(math.acos(min(1.0, float(np.dot(list(ta.y_axis.direction), (0, 1, 0))))))
        print(f"{name} ↔ {valve}: 回転子側の球の中心 {np.round(a, 4).tolist()}、突起の球の中心 {np.round(b, 4).tolist()}"
              f"(突起の外向き {tuple(round(v, 4) for v in q.z_axis.direction)})、x の差 {b[0] - a[0]:+.2e}、外輪+軸の回し {ang:.4f}°、"
              f"連絡棒 φ{LINK_D:g} 長さ {np.linalg.norm(p1 - p0):.4f}")
    show(*shapes, names=names, colors=colors, reset_camera=Camera.KEEP)


if __name__ == "__main__":
    main()
