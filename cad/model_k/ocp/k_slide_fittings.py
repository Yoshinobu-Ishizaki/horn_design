"""第 1〜3 の B♭・F 抜差の支柱と、第 2 抜差の引手環(座・棒・リング)(2026-12-26 ユーザー指示)。

作り方と表は model202611 の f_slide_braces(BACK_TO_BACK_CYL・BOW_SELF)と bb2_finger_hook をそのまま使い、位置はこのモデルの抜差
(model_k.slides12・bb3_slide・f3_slide、奥まで差し込んだ位置)から取る。model202611 の bb34 の桂につなぐ brace_st_l34_bb1 は無い。
- 外管どうし(動かない): 第 2 と隣の第 1・第 3(芯なし)、B♭ と F の第 1 の右どうし・第 3 の左どうし(芯あり)。
- 抜差と一緒に動く: 第 1・第 3 の 2 つの桂の間、第 3 の頭管の中(内側の U の底と外側の間)、第 2 の引手環。
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
import k_ferrules  # noqa: E402, F401  model202611 のフォルダを import のパスの後ろに足す

for _p in (ROOT / "cad/braces/ocp", ROOT / "cad/tubes/ocp"):
    if str(_p) not in sys.path:
        sys.path.append(str(_p))
from shape_cache import part  # noqa: E402


def slides():
    """{"Bb1_outer_tube_L" など model202611 の呼び名: 形}。"""
    import model_k as K

    s = {**K.slides12(), "bb3": K.bb3_slide(), "f3": K.f3_slide()}
    return {f"{k.replace('bb', 'Bb').replace('f', 'F')}_{n}": sh for k, parts in s.items() for n, sh in parts.items()}


@part("k_slide_braces")
def braces():
    """{抜差("" は外管どうし): {名前: 形}}: 円筒どうしの支柱。"""
    import f_slide_braces as FB

    shapes = slides()
    out = {}
    for name, (a, b, *pl) in FB.BACK_TO_BACK_CYL.items():
        if name == "brace_st_l34_bb1":
            continue
        kind, dist = pl[0]
        bb = shapes[a].bounding_box()
        y = float(bb.min.Y + dist) if kind == "ring" else float(bb.max.Y - dist)
        ps, _ = FB.back_to_back_cyl(name, shapes[a], FB.radius_of(a), shapes[b], FB.radius_of(b), y, "core" in pl)
        out.setdefault(a.split("_")[0].lower() if kind == "tube_end" else "", {}).update(dict(ps))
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


@part("k_slide_bow_braces")
def bow_braces():
    """{抜差: {名前: 形}}: 第 3 の頭管の中の支柱。内側の U の底に立てる(2026-12-26 ユーザー指示)。"""
    import f_slide_braces as FB
    import b3bow_slide
    import f3bow_slide

    out = {}
    for k, m in (("bb3", b3bow_slide), ("f3", f3bow_slide)):
        a, ta, b, tb = bow_bottoms(m)
        ps, i = FB.brace_between(f"brace_{k}_bow", a, ta, FB.BOW_R, b, tb, FB.BOW_R, FB.T_SEAT, a[0])
        print(f"brace_{k}_bow: A {a.round(3).tolist()}, B {b.round(3).tolist()}, axis {[round(v, 4) for v in i['u']]}, core {i['core_len']:.3f}")
        out[k] = dict(ps)
    return out


@part("k_finger_rings")
def finger_rings():
    """{抜差: {名前: 形}}: F・B♭ 第 2 の引手環(座の板・B♭ の棒・リング)。"""
    import bb2_finger_hook as BFH

    s = slides()
    out = {"f2": {}, "bb2": {}}
    for n, sh in BFH.finger_parts({k: s[k] for k in ("F2_bow", "Bb2_bow")}):
        out["f2" if n.startswith("F2") else "bb2"][n.partition("_")[2]] = sh
    return out


def fixed():
    """[(名前, 形)]: 外管どうしの支柱(抜いても動かない)。"""
    return list(braces()[""].items())


def moving(slide):
    """[(名前, 形)]: 抜差 slide("bb1" など)と一緒に動くもの。"""
    return [x for g in (braces(), bow_braces(), finger_rings()) for x in g.get(slide, {}).items()]
