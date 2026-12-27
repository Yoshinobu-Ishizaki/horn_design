"""第 1〜3 の B♭・F 抜差の支柱と、第 2 抜差の引手環(座・棒・リング)(2026-12-27 ユーザー指示。model_k の k_slide_fittings の写し)。

作り方と表は model202611 の f_slide_braces(BACK_TO_BACK_CYL)と bb2_finger_hook をそのまま使い、位置は抜差の形(引数)から取る。
- 外管どうし(動かない): 第 2 と隣の第 1・第 3(芯なし)、B♭ と F の第 1 の右どうし・第 3 の左どうし(芯あり)。
- 抜差と一緒に動く: 第 1・第 3 の 2 つの桂の間、第 3 の頭管の中(内側の U の底と外側の間)、第 2 の引手環。
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
import m_ferrules  # noqa: E402, F401  model202611 のフォルダを import のパスの後ろに足す

for _p in (ROOT / "cad/braces/ocp", ROOT / "cad/tubes/ocp"):
    if str(_p) not in sys.path:
        sys.path.append(str(_p))
from shape_cache import part  # noqa: E402

SKIP = ("brace_st_l34_bb1",)  # model202611 の bb34 の桂につなぐ支柱。このモデルには相手が無い


@part("milano_slide_braces")
def braces(shapes):
    """{名前: 形}: 円筒どうしの支柱。shapes: 第 1〜3 抜差の {名前: 形}。"""
    import f_slide_braces as FB

    out = {}
    for name, (a, b, *pl) in FB.BACK_TO_BACK_CYL.items():
        if name in SKIP:
            continue
        kind, dist = pl[0]
        bb = shapes[a].bounding_box()
        y = float(bb.min.Y + dist) if kind == "ring" else float(bb.max.Y - dist)
        out.update(dict(FB.back_to_back_cyl(name, shapes[a], FB.radius_of(a), shapes[b], FB.radius_of(b), y, "core" in pl)[0]))
    return out


def bow_bottoms(m):
    """頭管 m(b3bow_slide・f3bow_slide)の内側の U の底(接線が X 方向)A と、外側の曲線の一番近い点 B: (A, A の接線, B, B の接線)、ワールド。"""
    import numpy as np
    from scipy.interpolate import CubicSpline
    from scipy.optimize import brentq, minimize_scalar

    xy = np.asarray(m.curve()["xy"])
    p = np.c_[-25.0 - xy[:, 0], m.Y_JOINT + xy[:, 1], np.full(len(xy), m.Z_BOW)]
    n = len(p)
    f = CubicSpline(np.arange(n), p)
    i = int(n * 0.6) + int(np.argmin(p[int(n * 0.6):, 1]))
    a = brentq(lambda u: f(u, 1)[1], i - 3, i + 3)
    j = int(np.argmin(np.linalg.norm(p[:n // 2] - f(a), axis=1)))
    b = minimize_scalar(lambda u: float(np.linalg.norm(f(u) - f(a))), bounds=(j - 3, j + 3), method="bounded", options={"xatol": 1e-9}).x
    return [v for u in (a, b) for v in (f(u), f(u, 1) / np.linalg.norm(f(u, 1)))]


@part("milano_slide_bow_braces")
def bow_braces():
    """{名前: 形}: 第 3 の頭管の中の支柱。内側の U の底に立てる。"""
    import f_slide_braces as FB
    import b3bow_slide
    import f3bow_slide

    out = {}
    for k, m in (("bb3", b3bow_slide), ("f3", f3bow_slide)):
        a, ta, b, tb = bow_bottoms(m)
        out |= dict(FB.brace_between(f"brace_{k}_bow", a, ta, FB.BOW_R, b, tb, FB.BOW_R, FB.T_SEAT, a[0])[0])
    return out


@part("milano_finger_rings")
def finger_rings(bows):
    """{名前: 形}: F・B♭ 第 2 の引手環(座の板・B♭ の棒・リング)。"""
    import bb2_finger_hook as BFH

    return dict(BFH.finger_parts(bows))


def parts(shapes):
    s = {n: v for n, v in shapes.items() if n.startswith(("Bb1_", "Bb2_", "Bb3_", "F1_", "F2_", "F3_"))}
    return braces(s) | bow_braces() | finger_rings({k: s[k] for k in ("F2_bow", "Bb2_bow")})
