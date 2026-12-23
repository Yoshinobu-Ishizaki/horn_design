"""第 1〜3 の F・B♭ 抜差組立(2026-12-23 ユーザー指示「F,Bb1-3には抜差をセット」「抜差に支柱を忘れないで」「第2抜差には引手環も必要だし、そのための座(板)も必要」)。

共通の cad/valves の各抜差は管・桂・頭管だけを返し、支柱と引手環は別のモジュール(202611 の f_slide_braces・bb2_finger_hook)にある。
付け忘れないよう、ここで 1 組にする: valve_slides() が外管のほかの全部(頭管・中管・桂・止め・ムダ管 + 支柱 + 引手環と座・棒)を返す。
外管は吹込管・桂との支柱(fittings)も使うので valve_layout.valve_slide_outers のまま。
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import m202611  # noqa: E402

m202611.install("cad/braces/ocp")
from shape_cache import part  # noqa: E402

BB3_INNER_SHORT = 10.0  # 第 3 の B♭ 抜差の中管を短くする量。その長さのムダ管を外管の奥に入れ、差し込んだ姿(抜き量 0)で置く(model_a103 の _b_v3_bb_slide、model202611 と同じ)
BRACES_SKIP = ("brace_st_l34_bb1",)  # 202611 の bb34 の桂(horner にはない)とつなぐもの


@part("horner_valve_slides_tubes")
def tubes():
    """{名前: 形}: 頭管・中管・桂・F 第 2 の止め・B♭ 第 3 のムダ管。抜き量は 202611・a103 と同じ(B♭ 第 3 は差し込んだ姿)。"""
    import importlib

    import bb_slide as S
    import valve3_bb3_slide as V3
    import valve_layout as VL
    from build123d import Pos, Rot
    from inner_tube import inner_tube
    from valve_row import VALVES

    out = {}
    for tag, mod in VL.VALVE_SLIDE_MODULES.items():
        if tag == "Bb3":
            bow, _, j = S.trimmed_bow("b3bow", True)
            x = VALVES[V3.VALVE]
            parts, info = S.parts6(x, bow, j, V3.L_TUBE, 0.0)
            for nm, dx in (("L", -S.PITCH / 2), ("R", S.PITCH / 2)):
                parts[f"inner_tube_{nm}"] = Pos(x + dx, info["y_b"], S.Z_B) * Rot(-90, 0, 0) * inner_tube(V3.L_TUBE - BB3_INNER_SHORT)
                parts[f"dummy_tube_{nm}"] = Pos(x + dx, S.Y_STUB - BB3_INNER_SHORT, S.Z_B) * Rot(-90, 0, 0) * inner_tube(BB3_INNER_SHORT)
        else:
            parts = importlib.import_module(mod).build()[0]
        out.update({f"{tag}_{k}": v for k, v in parts.items() if not k.startswith("outer_tube")})
    return out


@part("horner_valve_slides_braces")
def braces():
    """{名前: 形}: 外管どうし・2 つの桂の間・第 3 の頭管の中の支柱。表と作りは 202611 の f_slide_braces(a103 の _b_valve_braces と同じ)。"""
    import f_slide_braces as FBR
    import valve_layout as VL
    from build123d import Pos, Wire

    shapes = {**VL.valve_slide_outers(), **tubes()}
    out = {}
    for name, (a, b, *pl) in FBR.BACK_TO_BACK_CYL.items():
        if name in BRACES_SKIP:
            continue
        kind, dist = pl[0]
        bb = shapes[a].bounding_box()
        y = float(bb.min.Y + dist) if kind == "ring" else float(bb.max.Y - dist)
        ps, info = FBR.back_to_back_cyl(name, shapes[a], FBR.radius_of(a), shapes[b], FBR.radius_of(b), y, "core" in pl)
        out.update(dict(ps))
        print(f"{name}: y {y:.3f}, gap {info['gap']:.3f}, seat t {info['t']:g}")
    for name, (bow, mod) in FBR.BOW_SELF.items():
        w = FBR.bow_centerline(mod)
        dv = shapes[bow].bounding_box().center() - w.bounding_box().center()  # B♭ 第 3 は抜き量が違う分
        if dv.length > 1e-3:
            w = Wire((Pos(dv.X, dv.Y, dv.Z) * w).edges())
        out.update(dict(bow_bottom_brace(name, w)))
    return out


def bow_bottom_brace(name, w):
    """頭管の芯線 w の、内側 R の底(接線が X 方向)の支柱。model_a103 の valve_layout.bow_bottom_brace と同じ(同じ名前のモジュールなので import できず、写した):
    芯線に沿って BOW_SEP より離れた 2 点が一番近づく所の 2 本の枝のうち、曲率の大きい方で接線の Y 成分が 0 の点 A と、相手の枝の一番近い点 B の間。
    外側の枝の座は、広がった分だけ管から浮かせる(座の幅の両端が管に接する)。"""
    import f_slide_braces as FBR
    import numpy as np
    from brace_core import L_MIN, brace_core
    from brace_plate_wrap import seat_on_cylinder
    from build123d import Location, Plane
    from scipy.optimize import brentq, minimize_scalar

    r, t = FBR.BOW_R, FBR.T_SEAT
    L = w.length
    v3 = lambda q: np.array(tuple(q))  # noqa: E731
    s = np.linspace(0.0, 1.0, 1601)
    P = np.array([tuple(w @ q) for q in s])
    D = np.linalg.norm(P[:, None, :] - P[None, :, :], axis=2)
    D[np.abs(s[:, None] - s[None, :]) * L < FBR.BOW_SEP] = np.inf
    i, k = np.unravel_index(int(np.argmin(D)), D.shape)
    h = 25.0 / L  # 底を探す範囲(芯線に沿って ±25)

    def curv(q):
        return float(np.linalg.norm(np.cross(v3(w % (q + 1e-4)), v3(w % (q - 1e-4)))) / (2e-4 * L))

    def ty(q):
        return float(v3(w % q)[1])

    ia, ib = (s[i], s[k]) if curv(s[i]) > curv(s[k]) else (s[k], s[i])
    qs = np.linspace(max(0.0, ia - h), min(1.0, ia + h), 401)
    v = [ty(q) for q in qs]
    roots = [brentq(ty, qs[j], qs[j + 1], xtol=1e-14) for j in range(len(qs) - 1) if v[j] * v[j + 1] < 0]
    assert roots, f"{name}: 内側の枝で接線が X 方向の点がない"
    sa = min(roots, key=lambda q: abs(q - ia))
    A = v3(w @ sa)
    sb = minimize_scalar(lambda q: float(np.linalg.norm(v3(w @ q) - A)), bounds=(max(0.0, ib - h), min(1.0, ib + h)), method="bounded", options=dict(xatol=1e-12)).x
    B = v3(w @ sb)
    Ta, Tb = (v3(w % q) / np.linalg.norm(v3(w % q)) for q in (sa, sb))
    n = (B - A) / np.linalg.norm(B - A)
    gap = float(np.linalg.norm(B - A) - 2 * r)
    lift = gap - 2 * t - L_MIN
    assert lift > -0.01, f"{name}: 外面の間 {gap:.4f} で芯が最小 {L_MIN} に足りない"
    lift = max(lift, 0.0)
    seats = []
    for C, T, d, rr in ((A, Ta, n, r), (B, Tb, -n, r + lift)):
        x = d - (d @ T) * T
        seat, _ = seat_on_cylinder(rr, 0.0, 0.0, t)
        seats.append(Location(Plane(origin=tuple(C), x_dir=tuple(x / np.linalg.norm(x)), z_dir=tuple(T))) * seat)
    core = Location(Plane(origin=tuple(A + (r + t) * n), x_dir=tuple(Ta), z_dir=tuple(n))) * brace_core(L_MIN)
    print(f"{name}: A {np.round(A, 3).tolist()}, B {np.round(B, 3).tolist()}, gap {gap:.3f}, B seat lifted {lift:.4f}")
    return [(f"{name}_seat_a", seats[0]), (f"{name}_seat_b", seats[1]), (f"{name}_core", core)]


@part("horner_valve_slides_rings")
def finger_rings():
    """{名前: 形}: F・B♭ 第 2 抜差の引手環(指掛け座の板・B♭ の棒・リング)。202611 の bb2_finger_hook.finger_parts(a103 と共通)。"""
    import bb2_finger_hook as BFH

    t = tubes()
    return dict(BFH.finger_parts({k: t[k] for k in ("F2_bow", "Bb2_bow")}))


def valve_slides():
    """{名前: 形}: 抜差組立の、外管のほかの全部。"""
    return {**tubes(), **braces(), **finger_rings()}
