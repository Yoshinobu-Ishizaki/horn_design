"""Pine の管どうし・管とベルの支柱(2026-12-27 ユーザー指示。位置は、管が近くて並んでいる所から選んだ仮のもの)。

座と芯は model202611 の f_slide_braces の作り方を使う。相手の形は引数で受ける(キーは形の指紋)。
座と芯:
- brace_mouthpipe_ferrule12: 1番管と 2番管の桂(x 25)と、その上の吹込管の直線(Dahlia と同じ)。
- brace_mouthpipe_f_slide: 吹込管と F 管抜差の外管 1。
- brace_f_slide_branch1: F 管抜差の外管 2 と 1番管の下の円弧。x は、1番管にも直角に当たる所。
- brace_ms1_f_return: 主管抜差の外管 1 から、斜めに下の F 管の戻りへ(Dahlia の brace_ms1_f1 と同じ作り)。
- brace_f_loop_bell: 短い抜差から第 1 へ上がる F 管と、その上のベル(2026-12-28 ユーザー指示。前は外管と F 管の戻りの間 brace_f_loop_f_return)。
- brace_bb_return_branch1: B♭ 管の戻りと 1番管の、並んだ直線。
背合わせ(芯なし。座の厚さは間の半分):
- brace_f_return_f_slide: F 管の戻りの直線と F 管抜差の外管 1。
- brace_bb_return_bb3l: B♭ 管の戻りと、その下の Bb 第 3 の左の外管。
- brace_f3_bell・brace_f_return_bell・brace_mouthpipe_bell: ベルの内側の円に沿う管とベル。
第 1〜3 抜差の支柱は m_slide_fittings、ベルの支柱座・吹込管の支柱は p_fittings。
"""

from __future__ import annotations

import sys

import model202701
import p_ferrules  # noqa: F401  model202611 のフォルダを import のパスの後ろに足す
from shape_cache import memo, part

for _p in ("cad/braces/ocp", "cad/tubes/ocp"):
    if str(model202701.ROOT / _p) not in sys.path:
        sys.path.append(str(model202701.ROOT / _p))

R_OUTER, R_TUBE = 6.8, 6.4  # 外管(管の部分)・管の外半径
MOUTHPIPE_F_X, F_RETURN_X, BB_BRANCH_X = 8.0, 25.0, 5.0
F_LOOP_Y = 2.0  # ユーザーが図で指した所
F3_BELL_Y = 2.0  # 第 3 の側の F 管とベルの支柱。F_LOOP_Y とそろえる(2026-12-28 ユーザー指示。前は −50)
F_RETURN_BELL_Y = -50.0  # F 管の戻りとベルの支柱。ベルの内側の円の中心の高さ
MP_BELL_X = -12.2
MP_SEAT_LEN = 12.0  # 吹込管側の座の長さ。補強板の縁をよける(model_milano と同じ)


def _nearest(points, axis, value, z=None):
    """芯線の点の並びの、座標 axis が value になる所の点と向き(numpy)。z を渡すと、その高さに近い方。"""
    import numpy as np
    from scipy.interpolate import CubicSpline

    p = np.array(points)
    f = CubicSpline(np.arange(len(p)), p)
    us = CubicSpline(np.arange(len(p)), p[:, axis] - value).roots(extrapolate=False)
    u = us[0] if z is None else min(us, key=lambda v: abs(f(v)[2] - z))
    return f(u), f(u, 1) / np.linalg.norm(f(u, 1))


def _back_to_back(name, a, ta, ra, b, tb, rb):
    """2 本の管の芯の点 a・b を結ぶ線の上の、背合わせの座 2 枚。"""
    import numpy as np
    from brace_plate_wrap import seat_on_cylinder
    from build123d import Plane

    n = (b - a) / np.linalg.norm(b - a)
    t = (float(np.linalg.norm(b - a)) - ra - rb) / 2
    out = {}
    for k, o, ax, r, d in (("a", a, ta, ra, n), ("b", b, tb, rb, -n)):
        x = d - (d @ ax) * ax
        out[f"{name}_seat_{k}"] = Plane(origin=tuple(map(float, o)), x_dir=tuple(map(float, x)), z_dir=tuple(map(float, ax))) * seat_on_cylinder(r, 0.0, 0.0, t)[0]
    return out


@part("pine_brace_plane_x")
def plane_x(name, tube_a, ra, tube_b, x):
    """管 a・b の、平面 x の中の支柱(座と芯)。"""
    import f_slide_braces as FB

    return dict(FB.brace(name, tube_a, tube_b, x, ra=ra)[0])


@memo("pine_f_branch1_x")
def f_branch1_x():
    """F 管抜差の外管 2 の軸に垂直な平面(x 一定)の中の支柱が、1番管の芯線とも直交する x。"""
    import p_branch1 as B
    import p_slides as S
    from scipy.optimize import brentq

    w, (_, y, z) = B.wire(), S.tube_end("f_slide", 2)[0]

    def off(u):
        p, t = w.position_at(u), w.tangent_at(u)
        return (p.Y - y) * t.Y + (p.Z - z) * t.Z

    return float(w.position_at(brentq(off, 0.25, 0.34)).X)


@part("pine_brace_parallel")
def parallel():
    """{名前: 形}: 芯線だけで決まる支柱(B♭ 管の戻りと 1番管、F 管の戻りと F 管抜差、B♭ 管の戻りと Bb 第 3)。"""
    import bb_slide
    import f_slide_braces as FB
    import numpy as np
    import p_branch1 as B
    import p_returns as R
    import p_slides as S

    x, y = np.array([1.0, 0.0, 0.0]), np.array([0.0, 1.0, 0.0])
    fr, bb = R.f_return()["points"], R.bb_return()["points"]
    branch = [tuple(B.wire().position_at(u)) for u in np.linspace(0.72, 0.84, 41)]
    out = {}
    a, ta = _nearest(bb, 0, BB_BRANCH_X, R.BB_Z)
    b, tb = _nearest(branch, 0, BB_BRANCH_X)
    out |= dict(FB.brace_between("brace_bb_return_branch1", a, ta, R_TUBE, b, tb, branch_r(b), FB.T_SEAT, BB_BRANCH_X)[0])
    a, _ = _nearest(fr, 0, F_RETURN_X, R.Z_LOW)
    out |= _back_to_back("brace_f_return_f_slide", a, x, R_TUBE, np.array([a[0], *S.tube_end("f_slide", 1)[0][1:]]), x, R_OUTER)
    x3 = -35.0 - bb_slide.PITCH / 2
    a, _ = _nearest(bb, 0, x3, R.BB_Z)
    return out | _back_to_back("brace_bb_return_bb3l", a, x, R_TUBE, np.array([x3, a[1], bb_slide.Z_B]), y, R_OUTER)


def branch_r(p):
    """1番管の、芯線の点 p の外半径。"""
    import bell_place as BP
    import p_branch1 as B
    from make_centerline import TOTAL
    from make_mensur import X_END, diameter

    w = B.wire()
    return float(diameter(min(TOTAL + w.param_at_point(tuple(p)) * w.length, X_END))) / 2 + BP.WALL


@part("pine_brace_ms1_f_return")
def ms1_f_return():
    import f_slide_braces as FB
    import p_returns as R
    import p_slides as S

    n, x = "main_slide", S.HEAD_X["main_slide"]
    e = (x - (S.FERRULE_L - S.FERRULE_ON_BOW), *S.legs(n)[0])  # 外管 1 のつばの端面
    length = S.LENGTHS[n][0] + S.GAP + S.OUTER_INSERT - (S.FERRULE_L - S.FERRULE_ON_BOW)
    return dict(FB.ms1_f1_brace("brace_ms1_f_return", R.R.wire(R.f_return(), R.TAIL_F), e, (-1.0, 0.0, 0.0), length)[0])


@part("pine_brace_tubes_bell")
def tubes_bell(bell):
    """{名前: 形}: 左右の F 管とベルの背合わせ。"""
    import f_slide_braces as FB
    import p_f3_tube as F
    import p_returns as R

    out = {}
    for n, w, y in (("brace_f3_bell", F.wire(), F3_BELL_Y), ("brace_f_return_bell", R.R.wire(R.f_return(), R.TAIL_F), F_RETURN_BELL_Y)):
        out |= dict(FB.back_to_back(n, w, R_TUBE, bell, y)[0])
    return out


@part("pine_brace_f_loop_bell")
def f_loop_bell(bell):
    """{名前: 形}: 短い抜差の右の管(外管の上)とベルの、芯のある支柱。"""
    import f_slide_braces as FB
    import p_f_loop as L

    ps, i = FB.tube_bell_brace("brace_f_loop_bell", L.wires()["f_loop_tube_v1"], R_TUBE, bell, at=("normal_y", 1, F_LOOP_Y))
    print("brace_f_loop_bell", {k: i[k] for k in ("C", "Q", "core_len", "perp", "warnings")}, flush=True)
    return dict(ps)


@part("pine_brace_mouthpipe_bell")
def mouthpipe_bell(bell, tube):
    import f_slide_braces as FB
    import numpy as np
    import p_mouthpipe as M
    from brace_plate_blank import CHORD, WIDTH, blank_face
    from brace_plate_wrap import seat_on_cylinder
    from build123d import Plane

    ps, i = FB.back_to_back("brace_mouthpipe_bell", M.wire(), None, bell, ("x", MP_BELL_X), tube=tube)
    t, n = np.array(i["T"]), np.array(i["n"])
    small = blank_face(chord=MP_SEAT_LEN, width=WIDTH * MP_SEAT_LEN / CHORD)
    ps[0] = (ps[0][0], Plane(origin=tuple(i["C"]), x_dir=tuple(n - (n @ t) * t), z_dir=tuple(t)) * seat_on_cylinder(i["tube_r"], 0.0, 0.0, i["t"], outline=small)[0])
    return dict(ps)


def parts(shapes):
    """{名前: 形}。shapes: 組立の {名前: 形}(吹込管は、水抜きの孔をあける前の形)。"""
    import ferrule_branch12 as F12

    s = shapes
    bell, mp = s["bell03_bell_wall"], s["mouthpipe_wall"]
    return (plane_x("brace_mouthpipe_ferrule12", s["ferrule_branch12"], F12.OD / 2, mp, F12.JOINT_X)
            | plane_x("brace_mouthpipe_f_slide", s["f_slide_outer_tube_1"], R_OUTER, mp, MOUTHPIPE_F_X)
            | plane_x("brace_f_slide_branch1", s["f_slide_outer_tube_2"], R_OUTER, s["branch1_wall"], f_branch1_x())
            | ms1_f_return() | parallel() | tubes_bell(bell) | f_loop_bell(bell) | mouthpipe_bell(bell, mp))
