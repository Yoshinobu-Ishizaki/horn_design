"""2レバー(単品、2026-12-03)。

断面(XY 平面。厚さ THICK = 3 は Z に押し出す):
- 横にした U 字(⊂ の形で +X に開く)の中を埋めた形: 左端は R U_R = 4 の半円(中心が原点)、そこから上下の辺がまっすぐ U_STRAIGHT = 6。
  開いた側(右端 x = 6)はまっすぐ閉じる(このあと続きの形をつなぐ)。
- 全体を水平(+X)から TILT = 10° 傾ける(原点まわりに反時計回り)。
- R の中心(原点)に φ HOLE_D = 5 の通し孔(軸 Z)(2026-12-03)。
- 腕(2026-12-03): U の上の辺(傾けたあと、ビューアの edge5。向き 10°)の端の角(edge4、(5.214, 4.981))から、+Y へ ARM_DROP = 60
  下ろす S 字のカーブ(x は始点と同じ)。上の辺に G2 でつなぎ(曲率 0)、下の端では向きが +Y。
  カーブは 5 次ベジェ: 始点側の 3 点を上の辺の延長線上(間隔 ARM_A = 6、曲げを早く始める)、Q3 は自由(始点からの位置 ARM_Q3)、
  Q4 は終点から -Y へ ARM_B。ARM_B・ARM_Q3 は、左へ曲がる山と右へ曲がる山の曲率がそろい(S に見える)、その最大が最小になるよう探した値:
  曲げ半径は左・右とも 17.43、変曲点は始点から y + 40.3、右へのふくらみ 16.88(y + 18.9)、終点の曲率 -0.057。
  (最初は終点も曲率 0 の対称な作り方で a = 19.5・b = 5.5、最小 R 9.80 → 曲げが遅く S に見えにくいので変えた)
  付け根の直線(2026-12-03): 角から t0 の向きに ARM_STRAIGHT = 5 まっすぐ進んでから(腕の下の面が指板の上の面に 5 接する)、S 字が始まる。
  終点は前と同じ(角の x、+Y へ 60)。ARM_B・ARM_Q3(ベジェの始点から)は同じ決め方で探し直した: 曲げ半径は左・右とも 15.97、
  右へのふくらみ 20.68(角から)、終点の曲率 -0.063。(直線なしのときは R 17.43、ふくらみ 16.87)
  腕の幅 ARM_W = 6(3 → 4 → 6): カーブから進む向きの右側(U の内側の側)へ ARM_W ずらした線(OCC のオフセット)との間。
  始点では U の右端の辺の上側 ARM_W につながる。
  終点を +X へ ARM_SHIFT = 10 ずらした(2026-12-06。組立で先端の突起の軸の y を +10): 同じ決め方で探し直し(cad/lever/tools/fit_arm.py)、
  ARM_B 22.1560・ARM_Q3 (37.5675, 21.2804)、曲げ半径は左・右とも 18.89、終点の曲率 -0.053。
  ARM_DROP 60 → 60.3188799(2026-12-06)→ 60.8188799(2026-12-12、回転子の腕の先のボス +0.5 で玉が z 71.5 に。突起の軸 z 69.8 → 70.3。以前の決め方: 組立で突起の軸 z = 69.8: ローターの回転の両端で連絡棒の傾きの平均が 0 になる z を 0.1 刻みに丸めた。
  cad/lever_bearing/tools/link_motion.py)。探し直して ARM_B 22.2650・ARM_Q3 (37.7630, 21.2875)、曲げ半径 18.96。
- 腕の +Y 側の先端(2026-12-03): 幅 6 の端(y = 64.981、向き +Y に垂直)に、半径 TIP_R = 3 の半円を +Y へ足す(中心は端の中点)。
- 第 1・3 植込のレバーも同じ形で、先端の突起の高さと向き(+Z / -Z)だけ変える(lever2(boss_h, boss_side)、lever_assy.LEVERS)。
- 先端の突起(2026-12-03): 半円の中心を軸に、外径 BOSS_D = 5 の円柱を z = THICK の面から +Z へ高さ BOSS_H(2 → 3.5710678、2026-12-06)。

    uv run python cad/lever/ocp/lever2.py
"""

from __future__ import annotations

THICK = 3.0
U_R, U_STRAIGHT = 4.0, 6.0  # R: 3 → 4、直線: 3 → 6(2026-12-03)
TILT = 10.0
HOLE_D = 5.0  # R の中心の孔
ARM_DROP, ARM_W = 60.8188799, 6.0  # 腕: +Y へ下ろす量(60 → 59.924924 → 60.3188799、2026-12-06 → 60.8188799、2026-12-12 回転子のボス +0.5。組立で突起の軸 z = 70.3(前は 69.8): cad/lever_bearing/tools/link_motion.py solve)、幅(3 → 4 → 6)
ARM_SHIFT = 10.0  # 腕の終点の x を、角の x から +X へずらす量(2026-12-06。組立では先端の突起の軸の y が +10)
ARM_STRAIGHT = 5.0  # 腕の付け根の直線(指板と接する長さ、2026-12-03)
ARM_A, ARM_B = 6.0, 22.2650  # ベジェの制御点の間隔(始点側 Q1・Q2、終点側 Q4)。ARM_B・ARM_Q3 は cad/lever/tools/fit_arm.py で探す
ARM_Q3 = (37.7630, 21.2875)  # Q3 の、ベジェの始点からの位置(2026-12-06、終点を +X へ 10 ずらし、ARM_DROP を 60.3188799 にして探し直した。前は 23.5415・(38.4508, 25.8042))
ARM_CTRL7 = None  # 腕のカーブを 7 次ベジェにする (a, b, Q3, Q4)(arm_curve)。None = 5 次(model202611)。model_a103 は上書きする(2026-12-17)
ARM_ARCS = None  # (R1, R2): 腕のカーブをベジェの代わりに 円弧 R1(左)+ 直線 + 円弧 R2(右)にする(arc_line_arc)。None = ベジェ(model202611)。model_a103 は上書きする(2026-12-19)
ARM_MID_LINE = None  # 腕の S 字の中間の直線の長さ。与えると ARM_ARCS の R2 はこの長さになる値に置き換わる(arcs)。None = ARM_ARCS のまま。
# 第 1〜3 レバーの側面の形(2026-12-20、model202611・model_a103 共通)は 10
ARM_TOP_STRAIGHT = 0.0  # 腕の先端の手前の直線(終点から −Y、組立では先端の突起から −Z)。0 = なし(model202611)。model_a103 は上書きする(2026-12-17)
ROOT_SUPPORT = None  # (厚さ, 長さ[, 先端の面取り C]): 腕の付け根の下(指板に接する面)に沿う直線の支え部。指板の端(U の右端の辺 q0)から t0 の向きに長さ、
# 接する面から +n0(腕の側)へ厚さの帯を断面に足す。None = なし(model202611 の元の形・model_a103)。model202611 は (1.5, 25, 1)(2026-12-20。面取りは先端の腕の側(組立の +Z)の角)
ARM_NARROW = 0.0  # 腕の幅を減らす量(2026-12-20、model202611 は 1 → 幅 5): 上の輪郭(組立の −Y 側)を内側へオフセット。付け根の R(ARM_ARCS の R1)は、
# U の上の辺の直線(指板と平行)とオフセットした直線の両方に接する同じ半径の円弧につなぎ直す。先端の円弧 r TIP_R は中心も半径も変えない
# (オフセットした直線とは交わる所で角になる)。0 = なし。ARM_ARCS のときだけ
ROOT_SUPPORT_FILLET = 0.0  # 支え部の上の面と腕の内側(組立の +Y 側)の円弧の間のへこんだ角の R。0 = なし。model202611 は 1(2026-12-20、2 → 1)
ARM_SPLINE7 = None  # (a, b, P3, P4, ye): 腕の上の輪郭(組立の −Y 側)の、付け根の直線の終わり a1(ARM_NARROW の付け根の円弧の始まり)から
# 先端の直線の始まり (x_e, ye) までを 7 次ベジェ 1 本にする(2026-12-20、model_horner・model_a103 共通)。制御点は a1, a1 + a·t0, a1 + 2a·t0, P3, P4,
# e − 2b·(0,1), e − b·(0,1), e(両端 G2)。x_e = 先端の突起の中心の x − 帯の幅の半分(帯は先端の中心に対して左右対称)。P3・P4・ye は単品の XY。
# 内側(組立の +Y 側)は幅 ARM_W − ARM_NARROW のオフセット。ARM_NARROW と ARM_ARCS(a1 を決める)が要る。None = なし
TIP_R = 3.0  # 腕の先端の半円
BOSS_D, BOSS_H = 5.0, 3.5  # 先端の R の中心の突起(+Z 側、2026-12-03)。高さ 2 → 3.5710678 → 3.5(2026-12-06、第 1〜3 のレバーで統一)


# model_horner と model_a103 の第 1〜3 レバーの腕(2026-12-20 ユーザー指示「これで 1-3 レバーは共通化できたでしょう?」)。各モデルの LEVER_ARM に当てる。
# 付け根の直線 1・付け根の円弧 R22(a1 を決める)、腕の幅 5、支え部、先端の突起は ARM_SHIFT 10・ARM_DROP 63.32。2 本の直線の間は 7 次ベジェ(ARM_SPLINE7):
# 先端の突起の中心から −Z へ下ろした直線(帯は中心に対して左右対称)と付け根の直線を、両端 G2 で、K2 最小(3.303)、
# a103 の第 3 レバーと F 管 1・horner の第 1 レバーと 1番管がどちらも押していない〜押し切りで 1.3 以上(概算 1.29・1.31)の条件で決めた
# (cad/model_horner/worklog.md #55、scratch spline_arm.py)。−Y 側の曲率半径は z 13〜25 で 18〜22、z 31〜34 で 9、その上は逆向き 13〜15
ARM_COMMON_123 = {"ARM_SHIFT": 10.0, "ARM_DROP": 60.8188799 + 2.5, "ARM_STRAIGHT": 1.0, "ARM_TOP_STRAIGHT": 2.0, "ARM_ARCS": (22.0, 40.0), "ARM_MID_LINE": None,
                  "ARM_NARROW": 1.0, "ROOT_SUPPORT": (1.5, 25.0, 1.0), "ROOT_SUPPORT_FILLET": 1.0,
                  "ARM_SPLINE7": (12.1459, 1.8067, (33.4222, 52.8804), (18.2572, 16.1139), 43.8541)}


def section():
    """断面の面(傾ける前)。"""
    from build123d import CenterArc, Circle, Face, Line, Wire

    r, s = U_R, U_STRAIGHT
    return Face(Wire([CenterArc((0, 0), r, 90, 180), Line((0, -r), (s, -r)), Line((s, -r), (s, r)), Line((s, r), (0, r))])) - Circle(HOLE_D / 2)


def arm_curve():
    """腕の上の輪郭のカーブ(傾けたあとの座標、XY): 5 次ベジェの制御点の並び。始点は角 p0 から t0 へ ARM_STRAIGHT 進んだ点。"""
    import math

    import numpy as np

    th = math.radians(TILT)
    t0 = np.array([math.cos(th), math.sin(th)])
    p0 = U_STRAIGHT * t0 + U_R * np.array([-math.sin(th), math.cos(th)])  # 上の辺の端の角
    p5 = p0 + np.array([ARM_SHIFT, ARM_DROP - ARM_TOP_STRAIGHT])  # ベジェの終点(x は角 p0 から ARM_SHIFT。その先に直線 ARM_TOP_STRAIGHT)
    t5 = np.array([0.0, 1.0])
    ps = p0 + ARM_STRAIGHT * t0  # 直線の終わり = カーブの始まり
    if ARM_CTRL7 is not None:  # 7 次(2026-12-17、model_a103): 始点側 2 点は付け根の直線の延長(間隔 a)、終点側 2 点は先端の直線の延長(間隔 b)、中の 2 点は始点から
        a, b, q3, q4 = ARM_CTRL7
        return [ps, ps + a * t0, ps + 2 * a * t0, ps + np.array(q3), ps + np.array(q4), p5 - 2 * b * t5, p5 - b * t5, p5]
    return [ps, ps + ARM_A * t0, ps + 2 * ARM_A * t0, ps + np.array(ARM_Q3), p5 - ARM_B * t5, p5]


_ARCS_MEMO = {}


def arcs():
    """(R1, R2): ARM_ARCS。ARM_MID_LINE があれば、R2 は中間の直線(ARM_NARROW のときは幅を減らしたあとの直線)がその長さになる値(2026-12-20)。"""
    if ARM_MID_LINE is None:
        return ARM_ARCS
    key = (ARM_ARCS, ARM_MID_LINE, ARM_NARROW, TILT, U_R, U_STRAIGHT, ARM_STRAIGHT, ARM_SHIFT, ARM_DROP, ARM_TOP_STRAIGHT, ARM_W)
    if key not in _ARCS_MEMO:
        import math

        from build123d import Vector
        from scipy.optimize import brentq

        g = globals()
        saved = (g["ARM_ARCS"], g["ARM_MID_LINE"])
        th = math.radians(TILT)
        tl = (-U_R * math.sin(th), U_R * math.cos(th))

        def mid_len(r2):
            g["ARM_ARCS"] = (saved[0][0], r2)
            try:
                if ARM_NARROW:
                    m = tip_centre()
                    return narrowed_upper(tl, m, m + Vector(TIP_R, 0))[0][2].length
                return arc_line_arc()[1].length
            except (ValueError, RuntimeError):  # S 字が作れない(R2 が大きすぎる)
                return -1.0

        try:
            g["ARM_MID_LINE"] = None
            lo = hi = ARM_W + 1.0  # 内側の円弧の半径 R2 − ARM_W が正
            while mid_len(hi * 1.25) > 0:
                hi *= 1.25
            bad = hi * 1.25  # S 字が作れる R2 の上限を二分法で詰める(上限の近くで直線は 0 に近づく)
            for _ in range(60):
                mid = 0.5 * (hi + bad)
                hi, bad = (mid, bad) if mid_len(mid) > 0 else (hi, mid)
            r2 = brentq(lambda r: mid_len(r) - saved[1], lo, hi, xtol=1e-10)
        finally:
            g["ARM_ARCS"], g["ARM_MID_LINE"] = saved
        _ARCS_MEMO[key] = (saved[0][0], r2)
    return _ARCS_MEMO[key]


def arc_line_arc():
    """ARM_ARCS = (R1, R2) のとき、ベジェ(arm_curve)と同じ始点・始点の向き・終点・終点の向き(+Y)で、
    円弧 R1(左回り)→ 接する直線 → 円弧 R2(右回り)の S 字の edge の並び(2026-12-19、model_a103: OCC のオフセットが円弧と直線になり、面が細かく分かれない)。"""
    import math

    import numpy as np
    from build123d import Line, ThreePointArc

    P = arm_curve()
    ps, pe = np.array(P[0]), np.array(P[-1])
    t0 = (np.array(P[1]) - ps) / np.linalg.norm(np.array(P[1]) - ps)
    t5 = np.array([0.0, 1.0])
    left = lambda t: np.array([-t[1], t[0]])  # noqa: E731
    R1, R2 = arcs()
    r1, r2 = R1, -R2  # 符号つき(+ = 左回り、中心は進む向きの左)
    c1, c2 = ps + r1 * left(t0), pe + r2 * left(t5)
    d = c2 - c1
    dr = r2 - r1
    a = math.sqrt(d @ d - dr * dr)
    th = math.atan2(d[1], d[0]) - math.atan2(dr, a)
    tl = np.array([math.cos(th), math.sin(th)])
    q1, q2 = c1 - r1 * left(tl), c2 - r2 * left(tl)

    def arc(c, r, pa, pb):
        a0, a1 = math.atan2(*(pa - c)[::-1]), math.atan2(*(pb - c)[::-1])
        if r > 0:
            while a1 < a0:
                a1 += 2 * math.pi
        else:
            while a1 > a0:
                a1 -= 2 * math.pi
        am = (a0 + a1) / 2
        return ThreePointArc(tuple(pa), tuple(c + abs(r) * np.array([math.cos(am), math.sin(am)])), tuple(pb))

    return [arc(c1, r1, ps, q1), Line(tuple(q1), tuple(q2)), arc(c2, r2, q2, pe)]


def top_wire():
    """腕の上の輪郭: ベジェ(arm_curve)と、その先の直線 ARM_TOP_STRAIGHT(+Y、0 ならなし)。ARM_ARCS があればベジェの代わりに円弧 + 直線 + 円弧。"""
    from build123d import Bezier, Line, Wire

    if ARM_ARCS is not None:
        es = arc_line_arc()
        if not ARM_TOP_STRAIGHT:
            return Wire(es)
        e = es[-1].position_at(1)
        return Wire(es + [Line(e, (e.X, e.Y + ARM_TOP_STRAIGHT))])
    b = Bezier(*[(x, y) for x, y in arm_curve()])
    if not ARM_TOP_STRAIGHT:
        return Wire([b])
    e = b.position_at(1)
    return Wire([b, Line(e, (e.X, e.Y + ARM_TOP_STRAIGHT))])


def arm_face():
    """腕の断面(XY)。付け根の直線(長さ ARM_STRAIGHT、幅 ARM_W)+ 上の輪郭のベジェと、それを進む向きの右側へ ARM_W ずらした線(OCC のオフセット)の間。"""
    from build123d import Bezier, Face, Line, Side, ThreePointArc, Wire

    import math

    th = math.radians(TILT)
    p0 = (U_STRAIGHT * math.cos(th) - U_R * math.sin(th), U_STRAIGHT * math.sin(th) + U_R * math.cos(th))  # 上の辺の端の角
    q0 = (p0[0] + ARM_W * math.sin(th), p0[1] - ARM_W * math.cos(th))  # その ARM_W 内側(U の右端の辺の上)
    top = top_wire()
    inner = top.offset_2d(ARM_W, side=Side.RIGHT, closed=False)  # 始点側 → 終点側の向き
    a, b = top.position_at(0), top.position_at(1)
    pa, pb = inner.position_at(0), inner.position_at(1)
    m = (b + pb) / 2  # 先端の中点
    t = top.tangent_at(1)  # 先端の向き(+Y)
    tip = ThreePointArc(b, m + TIP_R * t, pb)  # 半径 TIP_R(= 幅の半分)の半円
    edges = [Line(p0, a), *top.edges(), tip] + list(reversed(inner.edges())) + [Line(pa, q0), Line(q0, p0)]
    return Face(Wire(edges))


def tip_centre():
    """腕の先端の半円(R TIP_R)の中心(XY)。"""
    from build123d import Bezier, Side

    top = top_wire()
    inner = top.offset_2d(ARM_W, side=Side.RIGHT, closed=False)
    return (top.position_at(1) + inner.position_at(1)) / 2


def lever_face():
    """U 字と腕を 1 つの輪郭にした断面(XY、傾けたあと、孔あき)。U と腕を別々に押し出して融合すると、融合した形は正しくても、
    動かす(Location を掛ける)と BRepCheck で不正になった(2026-12-05)ので、1 枚の面にして 1 回で押し出す。
    U の上の辺と腕の付け根の直線は同じ直線なので 1 本にする。"""
    import math

    from build123d import Bezier, Circle, Face, Line, Side, ThreePointArc, Vector, Wire

    th = math.radians(TILT)

    def rot(x, y):
        return (x * math.cos(th) - y * math.sin(th), x * math.sin(th) + y * math.cos(th))

    r, s = U_R, U_STRAIGHT
    tl, bl, br, lm = rot(0, r), rot(0, -r), rot(s, -r), rot(-r, 0)
    q0 = rot(s, r - ARM_W)  # 腕の内側の付け根(U の右端の辺の上)
    top = top_wire()
    inner = top.offset_2d(ARM_W, side=Side.RIGHT, closed=False)
    a, b = top.position_at(0), top.position_at(1)
    pa, pb = inner.position_at(0), inner.position_at(1)
    m = (b + pb) / 2
    tip = ThreePointArc(b, m + TIP_R * top.tangent_at(1), pb)
    upper = [Line(tl, a), *top.edges(), tip]
    foot = []
    if ARM_NARROW:  # 内側(組立の +Y 側)も、新しい上の輪郭を幅 ARM_W − ARM_NARROW だけオフセットした線(2026-12-20)
        if ARM_SPLINE7 is not None:
            upper, src = spline_upper(tl, m)
            inner = spline_inner(src, ARM_W - ARM_NARROW)
        else:
            upper, src = narrowed_upper(tl, m, pb)
            inner = src.offset_2d(ARM_W - ARM_NARROW, side=Side.RIGHT, closed=False)
        pa = inner.position_at(0)
        t0v = Vector(math.cos(th), math.sin(th))
        pf = Vector(*q0) + t0v * ((pa - Vector(*q0)).dot(t0v))  # pa から指板に接する線(q0 から t0)へ下ろした足
        if (pa - pf).length > 1e-9:
            foot = [Line(pa, pf)]
            pa = pf
    edges = (upper + list(reversed(inner.edges())) + foot
             + [Line(pa, q0), Line(q0, br), Line(br, bl), ThreePointArc(bl, lm, tl)])
    face = Face(Wire(edges))
    if ROOT_SUPPORT is not None:  # 直線の支え部(2026-12-20): 指板に接する面(q0 から t0)に沿い、+n0 へ厚さ ts、長さ ls の帯
        ts, ls, cc = (*ROOT_SUPPORT, 0.0)[:3]
        t0, n0 = (math.cos(th), math.sin(th)), (-math.sin(th), math.cos(th))
        c = [(q0[0] + u * t0[0] + v * n0[0], q0[1] + u * t0[1] + v * n0[1]) for u, v in ((0, 0), (ls, 0), *(((ls, ts - cc), (ls - cc, ts)) if cc else ((ls, ts),)), (0, ts))]
        band = Face(Wire([Line(c[i], c[(i + 1) % len(c)]) for i in range(len(c))]))
        if band.normal_at().dot(face.normal_at()) < 0:  # 向きをそろえないと、融合しても 1 枚の面にまとまらない
            c = c[::-1]
            band = Face(Wire([Line(c[i], c[(i + 1) % len(c)]) for i in range(len(c))]))
        f = (face + band).clean()
        if len(f.faces()) != 1:
            raise ValueError(f"root support: {len(f.faces())} faces after the fuse")
        face = f.faces()[0]
        if ROOT_SUPPORT_FILLET:  # 支え部の上の面と腕の内側の輪郭の角(へこんだ角)を R(2026-12-20)
            uv = lambda p: ((p.X - q0[0]) * t0[0] + (p.Y - q0[1]) * t0[1], (p.X - q0[0]) * n0[0] + (p.Y - q0[1]) * n0[1])  # noqa: E731
            vs = [v for v in face.vertices() if abs(uv(v)[1] - ts) < 1e-6 and 1e-6 < uv(v)[0] < ls - cc - 1e-6]
            if len(vs) != 1:
                raise ValueError(f"root support fillet: {len(vs)} corners found")
            face = face.fillet_2d(ROOT_SUPPORT_FILLET, vs)
    return face - Circle(HOLE_D / 2)


def narrowed_upper(tl, m, pb):
    """ARM_NARROW のときの (上の輪郭の edge の並び(tl から先端の円弧の内側の端 pb まで), 内側の輪郭のオフセットの元の Wire)。
    tl: U の上の辺の左端、m: 先端の円弧の中心。"""
    import math

    import numpy as np
    from build123d import Line, ThreePointArc, Wire

    if ARM_ARCS is None:
        raise ValueError("ARM_NARROW needs ARM_ARCS")
    d, (r1, R2) = ARM_NARROW, arcs()
    th = math.radians(TILT)
    n0 = np.array([-math.sin(th), math.cos(th)])
    arc1, line, arc2 = arc_line_arc()
    q1, q2 = np.array(tuple(line.position_at(0))[:2]), np.array(tuple(line.position_at(1))[:2])
    tl_ = (q2 - q1) / np.linalg.norm(q2 - q1)
    lft = lambda t: np.array([-t[1], t[0]])  # noqa: E731
    q1d, q2d = q1 - d * lft(tl_), q2 - d * lft(tl_)  # オフセットした直線(進む向きの右へ d)
    p_tl = np.array(tl)
    # 付け根の円弧: 中心 c は U の上の辺の直線(p_tl, t0)の左 r1、オフセットした直線の左 r1
    A = np.array([n0, lft(tl_)])
    c = np.linalg.solve(A, np.array([r1 + n0 @ p_tl, r1 + lft(tl_) @ q1d]))
    a1, b1 = c - r1 * n0, c - r1 * lft(tl_)  # 接点
    am = math.atan2(*(a1 - c)[::-1]), math.atan2(*(b1 - c)[::-1])
    mid1 = c + r1 * np.array([math.cos(sum(am) / 2), math.sin(sum(am) / 2)])
    # 先の円弧(右回り R2): 中心は同じ、半径 R2 - d
    pe = np.array(tuple(arc2.position_at(1))[:2])
    c2 = pe + R2 * np.array([1.0, 0.0])  # 終点の向き +Y の右
    ped = pe + np.array([d, 0.0])
    mid2 = c2 + (R2 - d) * ((q2d + ped) / 2 - c2) / np.linalg.norm((q2d + ped) / 2 - c2)
    # 先端の直線: x = ped.x、先端の円弧(中心 m、r TIP_R)と交わる所まで
    mx, my = float(m.X), float(m.Y)
    yt = my - math.sqrt(TIP_R**2 - (mx - ped[0]) ** 2)
    pt = np.array([ped[0], yt])
    a_s = math.atan2(yt - my, ped[0] - mx) % (2 * math.pi)  # 先端の円弧の始まり(左下)→ 上 → pb(角度 0)へ時計回り
    a_m = a_s / 2
    tipm = (mx + TIP_R * math.cos(a_m), my + TIP_R * math.sin(a_m))
    P = lambda v: (float(v[0]), float(v[1]))  # noqa: E731
    mid = [ThreePointArc(P(a1), P(mid1), P(b1)), Line(P(b1), P(q2d)), ThreePointArc(P(q2d), P(mid2), P(ped))]
    src = Wire(mid + [Line(P(ped), (float(ped[0]), my))])  # 内側のオフセットの元(先端の直線は円弧の中心の高さまで)
    return [Line(tl, P(a1)), *mid, Line(P(ped), P(pt)), ThreePointArc(P(pt), tipm, (float(pb.X), float(pb.Y)))], src


def spline_upper(tl, m):
    """ARM_SPLINE7 のときの (上の輪郭の edge の並び(tl から先端の円弧の内側の端まで), 内側の輪郭のオフセットの元の Wire)。m: 先端の円弧の中心。"""
    import math

    import numpy as np
    from build123d import Bezier, Line, ThreePointArc, Wire

    a, b, p3, p4, ye = ARM_SPLINE7
    a1 = np.array(tuple(narrowed_upper(tl, m, m)[0][0].position_at(1))[:2])  # 付け根の直線の終わり
    th = math.radians(TILT)
    t0 = np.array([math.cos(th), math.sin(th)])
    h = (ARM_W - ARM_NARROW) / 2
    mx, my = float(m.X), float(m.Y)
    e, y = np.array([mx - h, ye]), np.array([0.0, 1.0])
    P = [a1, a1 + a * t0, a1 + 2 * a * t0, np.array(p3), np.array(p4), e - 2 * b * y, e - b * y, e]
    yt = my - math.sqrt(TIP_R**2 - h**2)  # 帯の両側の直線が先端の円弧と交わる高さ
    T = lambda v: (float(v[0]), float(v[1]))  # noqa: E731
    bz = Bezier(*[T(q) for q in P])
    top = Line(T(e), (mx - h, yt))
    tip = ThreePointArc((mx - h, yt), (mx, my + TIP_R), (mx + h, yt))
    return [Line(tl, T(a1)), bz, top, tip], Wire([bz, top])


def spline_inner(src, w, n=120):
    """ARM_SPLINE7 の内側の輪郭: src(ベジェ + 先端の直線)を進む向きの右へ w ずらした点を通るスプライン 1 本 + 直線。
    OCC のオフセットはベジェの所で辺が細かく分かれ、支え部の角の R が付かなかった(2026-12-20)ので、1 本にする。"""
    from build123d import Line, Spline, Vector, Wire

    bz, top = src.edges()
    pts, ts = [], []
    for k in range(n + 1):
        t = k / n
        p, d = bz.position_at(t), bz.tangent_at(t)
        pts.append(p + Vector(d.Y, -d.X) * w)
        ts.append(d)
    sp = Spline(*pts, tangents=(ts[0], ts[-1]))
    e1 = top.position_at(1) + Vector(w, 0)
    return Wire([sp, Line(pts[-1], e1)])


def lever2(boss_h=BOSS_H, boss_side=1):
    """boss_h: 先端の突起の高さ。boss_side: +1 なら z = THICK の面から +Z へ、-1 なら z = 0 の面から -Z へ(2026-12-06、第 1・3 のレバー用)。"""
    from build123d import Align, Cylinder, Pos, extrude

    out = extrude(lever_face(), THICK, dir=(0, 0, 1))
    m = tip_centre()
    if boss_side > 0:
        boss = Pos(m.X, m.Y, THICK) * Cylinder(BOSS_D / 2, boss_h, align=(Align.CENTER, Align.CENTER, Align.MIN))
    else:
        boss = Pos(m.X, m.Y, 0) * Cylinder(BOSS_D / 2, boss_h, align=(Align.CENTER, Align.CENTER, Align.MAX))
    out = out + boss  # 先端の突起
    return out.solids()[0] if len(out.solids()) == 1 else out


def main():
    import math

    from ocp_vscode import Camera

    from claude_cad.viewer import show

    lv = lever2()
    bb = lv.bounding_box()
    import numpy as np
    from build123d import Bezier

    q = arm_curve()
    top = Bezier(*[tuple(p) for p in q])
    us = np.linspace(0, 1, 401)
    from math import comb

    def der(k):
        D = np.array(q)
        for _ in range(k):
            D = (len(D) - 1) * (D[1:] - D[:-1])
        m = len(D) - 1
        return np.array([sum(comb(m, i) * t**i * (1 - t) ** (m - i) * D[i] for i in range(m + 1)) for t in us])

    d1, d2 = der(1), der(2)
    k = (d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / np.linalg.norm(d1, axis=1) ** 3
    print(f"arm: start {np.round(q[0], 4).tolist()}, end {np.round(q[-1], 4).tolist()}, top curve length {top.length:.3f}, "
          f"curvature start {k[0]:.2e} end {k[-1]:.2e}, max |k| {abs(k).max():.5f} (min R {1 / abs(k).max():.3f}), width {ARM_W:g}")
    arm = arm_face()
    expected = (math.pi * U_R**2 / 2 + 2 * U_R * U_STRAIGHT - math.pi * (HOLE_D / 2) ** 2 + arm.area) * THICK + math.pi * (BOSS_D / 2) ** 2 * BOSS_H
    print(f"lever2: U R {U_R:g}, straight {U_STRAIGHT:g}, tilt {TILT:g} deg, thickness {THICK:g}; valid {lv.is_valid}, volume {lv.volume:.4f} (expected {expected:.4f}), "
          f"bbox x {bb.min.X:.3f}..{bb.max.X:.3f}, y {bb.min.Y:.3f}..{bb.max.Y:.3f}, z {bb.min.Z:.3f}..{bb.max.Z:.3f}")
    show(lv, names=["lever2"], colors=["#d4b060"], reset_camera=Camera.KEEP)


if __name__ == "__main__":
    main()
