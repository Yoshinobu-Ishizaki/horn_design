"""管どうし・管とベルの支柱(2026-12-27 ユーザー指示。位置は、管が近くて並んでいる所から選んだ仮のもの)。

座と芯は model202611 の f_slide_braces の作り方を使う。相手の形は引数で受ける(キーは形の指紋)。
- brace_bb3l_ferrule12: 1番管と 2番管の継ぎ目の桂から、真下(−Z)の Bb 第 3 の左の外管へ(2026-12-27 ユーザー指示)。座と芯。
- brace_branch2_bell: 2番管の U 字の外側とベル。一番近い所(間 3.6。U_GAP で支柱のために空けてあった所)。座と芯。
- brace_main_slide_branch2: 主管抜差の外管 2 と、その下の 2番管の S 字。x 85(管がほぼ平行な所)。座と芯。
- brace_mouthpipe_f_slide: 吹込管と F 管抜差の外管 1。x 25。座と芯。
- brace_main_aux_bb1r: 主管補助管の主管の側の直線から、真下(−Z)の Bb 第 1 の右の外管へ。x 45。座と芯(2026-12-27 ユーザー指示。2番管への支柱はやめた)。
- brace_f_slide_branch1: F 管抜差の外管 2 から 1番管の下の円弧へ。x は、1番管に一番まっすぐ当たる所(f_branch1_x)。座と芯(同上)。
- brace_mouthpipe_bell: 吹込管とベルの、間が一番狭い所の背合わせ(芯なし)。
- brace_f_tube_v5_bell: V5 からの F 管とベルの背合わせ(芯なし)。y 2.5(間が 1.4 で、標準の座 0.7 が 2 枚で埋まる所)。
- brace_f_tubes: F 管 2 本の最近接点の背合わせ(芯なし。同上)。
第 1〜3 抜差の支柱は m_slide_fittings、ベルの支柱座・吹込管の支柱は m_fittings。
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
import m_ferrules  # noqa: E402, F401  model202611 のフォルダを import のパスの後ろに足す

for _p in (ROOT / "cad/braces/ocp", ROOT / "cad/tubes/ocp"):
    if str(_p) not in sys.path:
        sys.path.append(str(_p))
from shape_cache import memo, part  # noqa: E402

R_OUTER, R_TUBE = 6.8, 6.4  # 外管(管の部分)・管の外半径
MAIN_BRANCH1_X, MOUTHPIPE_F_X = 85.0, 25.0
MP_BELL_X = -12.2
MP_SEAT_LEN = 12.0  # 吹込管側の座の長さ。標準のブランク(楕円 18 × 6)を相似に縮めて、補強板の縁をよける(a103・model_k と同じ)
F_BELL_Y = 2.5


@part("milano_brace_branch2_bell")
def branch2_bell(bell):
    import f_slide_braces as FB
    import m_branch1 as B
    from build123d import Wire

    return dict(FB.tube_bell_brace("brace_branch2_bell", Wire([B.wire().edges()[2]]), R_TUBE, bell, edges="all")[0])


@part("milano_brace_plane_x")
def plane_x(name, tube_a, ra, tube_b, x):
    """管 a・b の、平面 x の中の支柱(座と芯)。"""
    import f_slide_braces as FB

    return dict(FB.brace(name, tube_a, tube_b, x, ra=ra)[0])


@part("milano_brace_ferrule12")
def joint_brace(ferrule, outer):  # noqa: ARG001  (桂はキャッシュの鍵)
    """継ぎ目の桂(軸 X)と、真下の外管(軸 Y)の支柱。2 本の軸は同じ x・y で直角に交差する。"""
    import f_slide_braces as FB
    import ferrule_branch12 as F12
    import m_branch1 as B
    import numpy as np

    c, ax, _ = B.joint()
    p, d = FB.cylinder_axis(outer, R_OUTER, c)
    a = np.array(c)
    b = p + ((a - p) @ d) * d
    assert np.linalg.norm((b - a)[:2]) < 1e-6, "継ぎ目が外管の軸の真上にない"
    return dict(FB.brace_between("brace_bb3l_ferrule12", a, np.array(ax), F12.OD / 2, b, d, R_OUTER, FB.T_SEAT, c[0])[0])


@part("milano_brace_main_aux_bb1r")
def main_aux_bb1r(outer):
    """主管補助管(軸 X)と、真下の Bb 第 1 の右の外管(軸 Y)の支柱。2 本の軸は直角に交差する。"""
    import f_slide_braces as FB
    import m_main_aux as MA
    import numpy as np

    _, _, end, ax = (np.array(v, float) for v in MA.ends())
    p, d = FB.cylinder_axis(outer, R_OUTER, end)
    a = end + (p[0] - end[0]) * ax
    assert 3.0 < end[0] - a[0] < MA.curve()["straight"] - 3.0, "主管補助管の直線から外れる"
    b = p + ((a - p) @ d) * d
    return dict(FB.brace_between("brace_main_aux_bb1r", a, ax, R_TUBE, b, d, R_OUTER, FB.T_SEAT, a[0])[0])


@memo("milano_f_branch1_x")
def f_branch1_x():
    """F 管抜差の外管 2 の軸に垂直な平面(x 一定)の中の支柱が、1番管の芯線とも直交する x。"""
    import m_branch1 as B
    import m_slides as MS
    import numpy as np
    from scipy.optimize import brentq

    low = B.wire().edges()[0]
    y = MS.legs("f_slide")[1]
    a = np.array([0.0, y, MS.z_at(y)])

    def off(u):  # 軸から芯線への向きと、芯線の接線の内積
        q, t = np.array(tuple(low.position_at(u))), np.array(tuple(low.tangent_at(u)))
        return float((q - a)[1:] @ t[1:])

    us = np.linspace(0.05, 0.6, 111)
    f = [off(u) for u in us]
    x = [low.position_at(brentq(off, us[i], us[i + 1])).X for i in range(110) if f[i] * f[i + 1] < 0]
    lo, hi = MS.HEAD_X["f_slide"] - MS.LENGTHS["f_slide"][1] + 5, MS.HEAD_X["f_slide"] - 15  # 外管の中
    x = [v for v in x if lo < v < hi]
    assert len(x) == 1, x
    return float(x[0])


@memo("milano_brace_common_normal")
def f_tubes_nearest():
    """F 管 2 本の芯線が一番近い所: [A, A の接線, B, B の接線](A は V5 の側の管。A → B は両方の芯線に直交する)。"""
    import m_f_tubes as FT
    import numpy as np
    from scipy.interpolate import CubicSpline
    from scipy.optimize import minimize

    u = np.linspace(0, 1, 1500)
    f, g = (CubicSpline(u, np.array([list(w.position_at(v)) for v in u])) for w in (FT.wire("f_tube_v5"), FT.wire("f_tube_v3")))
    d = np.linalg.norm(f(u)[:, None] - g(u)[None], axis=2)
    i, j = np.unravel_index(d.argmin(), d.shape)
    s = [u[i], u[j]]
    r = minimize(lambda v: float(np.sum((f(v[0]) - g(v[1])) ** 2)), s, method="Nelder-Mead",
                 options={"xatol": 1e-10, "fatol": 1e-12, "initial_simplex": [s, [s[0] + 0.01, s[1]], [s[0], s[1] + 0.01]]})
    return [[float(k) for k in v] for h, x in zip((f, g), r.x) for v in (h(x), h(x, 1) / np.linalg.norm(h(x, 1)))]


@part("milano_brace_f_tubes")
def f_tubes():
    """背合わせの座 2 枚。標準の厚さで間がちょうど埋まる(m_f_tubes.SHIFT で合わせてある)。"""
    import f_slide_braces as FB
    import numpy as np
    from brace_plate_wrap import seat_on_cylinder
    from build123d import Plane

    a, ta, b, tb = (np.array(v) for v in f_tubes_nearest())
    d = float(np.linalg.norm(b - a))
    assert abs(d - 2 * (R_TUBE + FB.T_SEAT)) < 0.01, f"F 管どうしの間 {d - 2 * R_TUBE:.3f} が座 2 枚に合わない(m_f_tubes.SHIFT)"
    seat = seat_on_cylinder(R_TUBE, 0.0, 0.0, FB.T_SEAT)[0]
    return {f"brace_f_tubes_seat_{k}": Plane(origin=tuple(o), x_dir=tuple(s * (b - a) / d), z_dir=tuple(t)) * seat for k, o, s, t in (("a", a, 1, ta), ("b", b, -1, tb))}


@part("milano_brace_f_tube_v5_bell")
def f_tube_bell(bell):
    import f_slide_braces as FB
    import m_f_tubes as FT

    return dict(FB.back_to_back("brace_f_tube_v5_bell", FT.wire("f_tube_v5"), R_TUBE, bell, F_BELL_Y)[0])


@part("milano_brace_mouthpipe_bell")
def mouthpipe_bell(bell, tube):
    import f_slide_braces as FB
    import m_mouthpipe as MM
    import numpy as np
    from brace_plate_blank import CHORD, WIDTH, blank_face
    from brace_plate_wrap import seat_on_cylinder
    from build123d import Plane

    ps, i = FB.back_to_back("brace_mouthpipe_bell", MM.wire(), None, bell, ("x", MP_BELL_X), tube=tube)
    t, n = np.array(i["T"]), np.array(i["n"])
    small = blank_face(chord=MP_SEAT_LEN, width=WIDTH * MP_SEAT_LEN / CHORD)
    ps[0] = (ps[0][0], Plane(origin=tuple(i["C"]), x_dir=tuple(n - (n @ t) * t), z_dir=tuple(t)) * seat_on_cylinder(i["tube_r"], 0.0, 0.0, i["t"], outline=small)[0])
    return dict(ps)


def parts(shapes):
    """{名前: 形}。shapes: 組立の {名前: 形}(吹込管は、水抜きの孔をあける前の形)。"""
    s = shapes
    bell, b2, mp = s["bell03_bell_wall"], s["branch2_wall"], s["mouthpipe"]
    return (branch2_bell(bell) | joint_brace(s["ferrule_branch12"], s["Bb3_outer_tube_L"])
            | plane_x("brace_main_slide_branch2", s["main_slide_outer_tube_2"], R_OUTER, b2, MAIN_BRANCH1_X)
            | plane_x("brace_mouthpipe_f_slide", s["f_slide_outer_tube_1"], R_OUTER, mp, MOUTHPIPE_F_X)
            | main_aux_bb1r(s["Bb1_outer_tube_R"]) | plane_x("brace_f_slide_branch1", s["f_slide_outer_tube_2"], R_OUTER, s["branch1_wall"], f_branch1_x())
            | mouthpipe_bell(bell, mp) | f_tube_bell(bell) | f_tubes())
