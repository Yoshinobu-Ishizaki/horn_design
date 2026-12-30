"""Pine の管の継ぎ目の桂(2026-12-27 ユーザー指示)。

- cad/tubes の ferrule(8)(飾り線は両側)の幅の中央を継ぎ目に合わせる(ほかのモデルと同じ)。継ぎ目の位置は、つなぐ部品の関数から取る。
- 2番管と第 4 の継ぎ目だけは、2番管の端が太い(まだ φ12 に細くなりきっていない)ので、内径をその外径に広げる(Dahlia と同じ)。
- 長い管は、直線の所に継ぎ目を置く: F 管の戻りは −X へ進む直線の両端の近く、B♭ 管の戻りは +X へ進む直線の両端の近く(どちらも Claude の案)。
- ベルと 1番管は Dahlia の L14 のテーパーの桂、1番管と 2番管(p_branch1.JOINT_X)は Dahlia の L10・外径 14.3 の桂。
- 第 1〜3 の間の桂は m_levers、抜差の桂は p_slides・第 1〜3 抜差の中。中管の手前の管の端は外管が 4 かぶるので、桂は付けない。
"""

from __future__ import annotations

import sys

import model202701

sys.path.append(str(model202701.ROOT / "cad/model202611"))
import model_paths  # noqa: E402

sys.path += [str(p) for p in model_paths.dirs() if str(p) not in sys.path]

from shape_cache import part  # noqa: E402

L = 8
F_RETURN_X, BB_RETURN_X = (78.0, -26.62), (-52.5, 25.0)  # 戻りの管の直線の中の継ぎ目の x。B♭ 管は、第 3 の枝管の桂と同じ x と、25(2026-12-29 ユーザー指示。前は −64・30)。F 管の −26.62 は、折り返しの U 字のもう一方の脚の端(F 管抜差の中管 2 の手前)と同じ x(同。前は −16)


def joints():
    """{名前: (継ぎ目の中心, 管軸)}。"""
    import p_f3_tube
    import p_f_loop
    import p_returns
    import p_valve4

    d = p_f_loop.D45
    x, port = (1.0, 0.0, 0.0), p_valve4.port
    ends = {f"v4_{n}": tuple(tuple(float(c) for c in v) for v in port(k)) for n, k in (("bb_return", "F1_225"), ("main_aux", "F2_225"), ("branch2", "F1_315"), ("f_return", "F1_45"))}
    bb, f = p_returns.bb_return(), p_returns.f_return()
    line = lambda r, x0: (x0, *min(r["points"], key=lambda p: abs(p[0] - x0) + abs(p[2] - r["line_z"]) * 10)[1:])  # noqa: E731
    out = {"v4_v1_B": ((52.5, 10.0, 34.0), x), **ends, "v4_f_loop": ((*p_f_loop.START, p_f_loop.Z_V4), x), "v1_f_loop": ((*p_f_loop.V1_PORT, p_f_loop.Z_V1), (d, d, 0.0)),
           "v3_f3": (p_f3_tube.PORT, (-d, d, 0.0)), "v3_bb_return": (p_returns.V3_BB, x)}
    for n, r, z, xs in (("bb_return", bb, p_returns.BB_Z, BB_RETURN_X), ("f_return", f, p_returns.Z_LOW, F_RETURN_X)):
        out |= {f"{n}_{i}": (line(r | {"line_z": z}, x0), x) for i, x0 in enumerate(xs, 1)}
    return out


@part("pine_ferrules")
def ferrules():
    import bell_place as BP
    import p_branch1
    from build123d import Cylinder, Plane, Pos
    from ferrule import ferrule
    from make_centerline import TOTAL
    from make_mensur import X_END, diameter

    f = Pos(0, 0, -L / 2) * ferrule(L)
    wide = f - Cylinder(float(diameter(min(TOTAL + p_branch1.wire().length, X_END))) / 2 + BP.WALL, 2 * L)
    return {f"ferrule_{n}": Plane(origin=p, z_dir=t) * (wide if n == "v4_branch2" else f) for n, (p, t) in joints().items()}


@part("pine_ferrule_bell_branch1")
def bell_ferrule():
    import ferrule_bell_branch1 as FB
    import numpy as np

    return dict(FB.parts(np.array(model202701.bell_matrix()))[0])


def branch_joint():
    """1番管と 2番管の継ぎ目: (中心, 管軸, ベルの細い端からの長さ)。"""
    import p_branch1 as B
    from scipy.optimize import brentq

    w = B.wire()
    u = brentq(lambda t: w.position_at(t).X - B.JOINT_X, 0.75, 0.85, xtol=1e-10)  # +X へ進む直線の中
    return tuple(w.position_at(u)), tuple(w.tangent_at(u)), u * w.length


@part("pine_ferrule_branch12")
def branch12_ferrule():
    import bell_place as BP
    import ferrule_branch12 as F12
    import numpy as np
    from build123d import Plane, Pos
    from make_centerline import TOTAL
    from make_mensur import X_END, diameter

    c, ax, s = branch_joint()
    a, b = (float(diameter(np.minimum(TOTAL + s + d, X_END))) + 2 * BP.WALL for d in (-F12.L / 2, F12.L / 2))
    return {"ferrule_branch12": Plane(origin=c, z_dir=ax) * Pos(0, 0, -F12.L / 2) * F12.ferrule_branch12(a, b)}


def parts():
    return ferrules() | bell_ferrule() | branch12_ferrule()
