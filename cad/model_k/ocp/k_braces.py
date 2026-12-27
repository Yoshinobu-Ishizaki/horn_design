"""管どうしの支柱(2026-12-26 ユーザー指示)。座と芯は model202611 の f_slide_braces の作り方を使う。形は引数で受ける(k_fittings と同じ理由)。

- brace_j1_bb1: F 管 1 の J 字管 1・2 の継ぎ目の桂(x 25)と、真下の B♭ 第 1 抜差の左の外管。
- brace_bb_u1_bb1: B♭ の戻りの U 字管の桂 ferrule_bb_u1_s1(x 45)と B♭ 第 1 抜差の右の外管の背合わせ(芯なし)。
- brace_main_aux_bb: 主管補助管(中管 1 の手前の直線)と、B♭ の戻りの直管 bb_s1。x 35。
- brace_f_slide_j1: F 管抜差の外管 1 と、その下の J 字管 1 の直管。x 35。
- brace_mouthpipe_f_slide: 吹込管と F 管抜差の外管 1。x 25。
- brace_f_slide_branch1: F 管抜差の外管 2 と 1番管。x は、平面 x の中の芯(上から見て Y と平行)が 1番管の軸にも直交する所(f_slide_branch1_x)。
- brace_f_tube_1_branch1: F 管 1 がベル平面の中で 1番管に沿う所と 1番管の背合わせ(芯なし)。x −5。
F 管 1・2 とベルの支柱は k_fittings、抜差の中の支柱は k_slide_fittings。
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
import k_ferrules  # noqa: E402, F401  model202611 のフォルダを import のパスの後ろに足す

for _p in (ROOT / "cad/braces/ocp", ROOT / "cad/tubes/ocp"):
    if str(_p) not in sys.path:
        sys.path.append(str(_p))
from shape_cache import memo, part  # noqa: E402

R_OUTER = 6.8  # 外管の外半径(管の部分)
R_TUBE = 6.4
AUX_X, MOUTHPIPE_X, F1_BRANCH1_X, F_SLIDE_J1_X = 35.0, 25.0, -5.0, 35.0


def report(i):
    import numpy as np

    u, ta, tb = (np.array(i[k]) for k in ("u", "ta", "tb"))
    a = [float(np.degrees(np.arccos(min(1.0, abs(u @ t))))) for t in (ta, tb)]
    print(f"{i['name']}: A {np.round(i['A'], 2).tolist()}, B {np.round(i['B'], 2).tolist()}, r {i['ra']:.2f} / {i['rb']:.2f}, core {i['core_len']:.3f}, "
          f"{a[0]:.2f} / {a[1]:.2f} deg to the tube axes")


@part("k_brace_j1_bb1")
def j1_bb1():
    """J 字管 1・2 の継ぎ目の桂(軸 X)と外管(軸 Y)。軸の共通垂線の上。"""
    import bb_slide as S
    import f_slide_braces as FB
    import k_body as KB
    import numpy as np
    from ferrule import OD

    b = np.array(KB.f1_joints()[1])
    ps, i = FB.brace_between("brace_j1_bb1", np.array([*b[:2], S.Z_B]), np.array([0.0, 1.0, 0.0]), R_OUTER, b, np.array([1.0, 0.0, 0.0]), OD / 2, FB.T_SEAT, b[0])
    report(i)
    return dict(ps)


@part("k_brace_main_aux_bb")
def main_aux_bb():
    """主管補助管と bb_s1(どちらも軸 X)。"""
    import f_slide_braces as FB
    import k_slides as KS
    import k_tubes as KT
    import numpy as np

    x = np.array([1.0, 0.0, 0.0])
    a, b = ((AUX_X, *p[1:]) for p in (KS.tube_end("main_slide", 1)[0], KT.bb_u1_end()))
    ps, i = FB.brace_between("brace_main_aux_bb", np.array(a), x, R_TUBE, np.array(b), x, R_TUBE, FB.T_SEAT, AUX_X)
    report(i)
    return dict(ps)


@part("k_brace_f_slide_j1")
def f_slide_j1():
    """F 管抜差の外管 1 と、その下を通る J 字管 1 の直管(どちらも軸 X)。"""
    import f_slide_braces as FB
    import k_body as KB
    import k_slides as KS
    import numpy as np

    x = np.array([1.0, 0.0, 0.0])
    a, b = ((F_SLIDE_J1_X, *p[1:]) for p in (KS.tube_end("f_slide", 1)[0], KB.f1_joints()[0]))
    ps, i = FB.brace_between("brace_f_slide_j1", np.array(a), x, R_OUTER, np.array(b), x, R_TUBE, FB.T_SEAT, F_SLIDE_J1_X)
    report(i)
    return dict(ps)


@part("k_brace_bb_u1_bb1")
def bb_u1_bb1(ferrule, outer):
    import f_slide_braces as FB
    from ferrule import OD

    ps, i = FB.back_to_back_cyl("brace_bb_u1_bb1", ferrule, OD / 2, outer, R_OUTER)
    print(f"{i['name']}: Pa {[round(v, 2) for v in i['Pa']]}, Pb {[round(v, 2) for v in i['Pb']]}, gap {i['gap']:.3f}")
    return dict(ps)


@memo("k_f_slide_branch1_x")
def f_slide_branch1_x():
    """外管 2 の軸の点 (x, y, z) と、1番管の芯線の同じ x の点を結ぶ線が、1番管の接線に直交する x。"""
    import k_branch1 as B1
    import k_slides as KS
    import numpy as np
    from scipy.optimize import brentq

    w, (_, y, z) = B1.wire(), KS.tube_end("f_slide", 2)[0]

    def dot(s):
        p, t = w.position_at(s), w.tangent_at(s)
        return (p.Y - y) * t.Y + (p.Z - z) * t.Z

    u = np.linspace(0.2, 0.5, 31)
    v = [dot(s) for s in u]
    i = next(i for i in range(30) if v[i] * v[i + 1] < 0)
    return round(float(w.position_at(brentq(dot, u[i], u[i + 1])).X), 3)


@part("k_brace_plane_x")
def plane_x(name, outer, tube, x):
    """外管 outer(軸 X)と管 tube の、平面 x の中の支柱。"""
    import f_slide_braces as FB

    ps, i = FB.brace(name, outer, tube, x, ra=R_OUTER)
    report(i)
    return dict(ps)


@part("k_brace_f1_branch1")
def f1_branch1(branch, pts):
    """F 管 1 と 1番管の背合わせの座。pts: F 管 1 の芯線の、F1_BRANCH1_X の前後の点。"""
    import f_slide_braces as FB
    from build123d import Edge, Vector, Wire

    ps, i = FB.parallel_b2b("brace_f_tube_1_branch1", Wire([Edge.make_spline([Vector(*p) for p in pts])]), 0, F1_BRANCH1_X, R_TUBE, branch)
    print(f"{i['name']}: C {[round(v, 2) for v in i['C']]}, B {[round(v, 2) for v in i['B']]}, r {i['rb']:.2f}, gap {i['gap']:.3f}")
    return dict(ps)


def parts(shapes):
    """[(名前, 形)]。shapes: 組立の {名前: 形}。"""
    import k_body as KB

    pts = [[round(float(v), 6) for v in p] for p in KB.f1_along() if abs(p[0] - F1_BRANCH1_X) < 15]
    out = [j1_bb1(), main_aux_bb(), f_slide_j1(), bb_u1_bb1(shapes["ferrule_bb_u1_s1"], shapes["bb1_outer_tube_R"]),
           plane_x("brace_mouthpipe_f_slide", shapes["f_slide_outer_tube_1"], shapes["mouthpipe"], MOUTHPIPE_X),
           plane_x("brace_f_slide_branch1", shapes["f_slide_outer_tube_2"], shapes["branch1_wall"], f_slide_branch1_x()), f1_branch1(shapes["branch1_wall"], pts)]
    return [x for d in out for x in d.items()]
