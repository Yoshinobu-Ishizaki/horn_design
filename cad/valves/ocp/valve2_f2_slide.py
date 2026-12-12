"""第 2 植込の F 階(z=17)に、F 第 2 抜差を配置する。Open F に対して 100 セント下げる。
頭と中管をつなぐ桂 L8(両側飾り)、中管の途中にストッパの桂 L10(d=0 で中管の先端と枝管の出口が 1 mm)。
2026-12-03: 外管の長さを Bb 第 2 抜差の外管と同じにした(bb2_outer_len。Bb 第 2 の中管の長さから決まる、今は 39。2026-12-12 に中管 36 → 40 で 35 → 39)。
抜き量はちょうど D_NOMINAL = 10: 中管 L は 0.5 mm 単位に丸め、余りは頭管(f2bow と同じ R10 の半円)の直管の長さ s で吸収する
(ΔL = DETOUR + 2(G + d + L) + π·10 + 2s)。s は頭と中管の桂(頭管側 4)より長いこと。
  python3 cad/valves/ocp/warm.py run cad/valves/ocp/valve2_f2_slide.py [--check]
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import f_slide as F  # noqa: E402
import bb_slide as S  # noqa: E402
import valve2_bb2_slide as V2  # noqa: E402

CENTS = 100.0
D_NOMINAL = 10.0
VALVE = "valve2"


BOW_R = 10.0  # 頭管の半円の半径(f2bow と同じ)
BOW_ON = F.JOINT_FERRULE_L / 2  # 頭と中管の桂の、頭管側にかかる長さ


def bb2_outer_len():
    """Bb 第 2 抜差の外管の長さ(bb_slide.slide_parts と同じ式: S_IN + G + L - 桂の中管側)。"""
    _, _, L, _ = V2.design()
    return S.S_IN + S.G_GAP + L - (V2.FERRULE_L - S.FERRULE_ON_BOW)


def design():
    """(ΔL、中管 L、抜き量 d = D_NOMINAL、頭管の直管 s、頭管の芯線の長さ)。L は f2bow のままで d = D_NOMINAL を満たす値を 0.5 mm 単位に丸める。"""
    import math

    dl, _, L, _ = F.solve(CENTS, D_NOMINAL, V2.BOW_LEN)
    bow_len = dl - S.DETOUR_FIXED - 2 * (S.G_GAP + D_NOMINAL + L)
    s = (bow_len - math.pi * BOW_R) / 2
    if s < BOW_ON:
        raise ValueError(f"bow straight {s:.3f} < ferrule on the bow {BOW_ON:g}")
    return dl, L, D_NOMINAL, s, bow_len


def bow_slide(s):
    """スライド座標の頭管(継ぎ目 y=0、本体 -Y、直管の軸 x=±10)。f2bow の直管を s にしたもの。"""
    import bows
    from build123d import Rot, Vector, sweep

    wire, _, _ = bows.centerline((-BOW_R, 0.0), 90.0, [("L", s), ("A", BOW_R, -180.0), ("L", s)])  # f2bow と同じ始点・向き(+Y)
    prof = bows._annulus(Vector(-BOW_R, 0, 0), Vector(0, 1, 0))
    return Rot(0, 0, 180) * sweep(prof, path=wire)


def build():
    from valve_row import VALVES

    dl, L, d, s, bow_len = design()
    parts, info = F.slide_parts(VALVES[VALVE], bow_slide(s), L, d, outer_len=bb2_outer_len())
    return parts, info, (dl, s, L, d)


def main():
    from ocp_vscode import Camera

    from bope_claude_cad.viewer import show
    from valve_row import build_row_cached

    parts, info, (dl, s, L, d) = build()
    bow_len = __import__("math").pi * BOW_R + 2 * s
    print(f"Open F 全長 {F.F_LENGTH:g} mm の {CENTS:g} セント: ΔL = {dl:.3f} mm。中管 L = {L:.1f}、抜き量 d = {d:g}、頭管の直管 s = {s:.4f}(芯線 {bow_len:.4f})")
    print(f"  迂回で増える長さ = {S.DETOUR_FIXED:.3f} + 2·({S.G_GAP:g} + {d:g} + {L:.1f}) + {bow_len:.4f} = {S.extra(L, d, bow_len):.4f} (= ΔL {dl:.4f})")
    print(f"外管 {info['outer_len']:g}(Bb 第 2 と同じ。つば y={info['y_c']:.2f})、中管 {L:g}、継ぎ目 y={info['y_j']:.3f}、ストッパ y=[{info['y_c'] - F.STOPPER_L - d:.2f},{info['y_c'] - d:.2f}]")
    row = build_row_cached()
    case, ks, names = row[VALVE]
    bb2 = V2.build()[0]
    show(case, *ks, *parts.values(), *bb2.values(),
         names=[f"{VALVE}_case"] + names + [f"fslide2_{k}" for k in parts] + [f"slide2_{k}" for k in bb2], reset_camera=Camera.KEEP)
    if "--check" in sys.argv:
        check(parts, info, row, bb2, d)


def check(parts, info, row, bb2, d):
    case, ks, names = row[VALVE]
    stubs = {"L": next(k for k, n in zip(ks, names) if n.endswith("L2_315")), "R": next(k for k, n in zip(ks, names) if n.endswith("L2_225"))}
    print("--- 確認")
    for nm in "LR":
        pairs = [("外管", parts[f"outer_tube_{nm}"], "枝管", stubs[nm]), ("外管", parts[f"outer_tube_{nm}"], "中管", parts[f"inner_tube_{nm}"]),
                 ("外管", parts[f"outer_tube_{nm}"], "ケース", case), ("桂", parts[f"ferrule_{nm}"], "頭管", parts["bow"]),
                 ("桂", parts[f"ferrule_{nm}"], "中管", parts[f"inner_tube_{nm}"]), ("ストッパ", parts[f"stopper_{nm}"], "中管", parts[f"inner_tube_{nm}"]),
                 ("ストッパ", parts[f"stopper_{nm}"], "外管", parts[f"outer_tube_{nm}"]), ("桂", parts[f"ferrule_{nm}"], "ストッパ", parts[f"stopper_{nm}"])]
        for an, a, bn, b in pairs:
            print(f"{an}{nm} ↔ {bn}: 距離 {a.distance_to(b):.4f} 重なり {S.overlap(a, b):.6f}")
    ib = parts["inner_tube_L"].bounding_box()
    print(f"中管の先端 y={ib.max.Y:.3f} と枝管の出口 y={S.Y_STUB}: 離れ {S.Y_STUB - ib.max.Y:.3f}(d=0 なら 1、今 G+d = {S.G_GAP + d:.3f})")
    allp = list(parts.values())
    print("Bb 第 2 抜差との最小距離: %.3f" % min(a.distance_to(b) for a in allp for b in bb2.values()))
    print("ケースとの最小距離: %.3f" % min(a.distance_to(case) for a in allp))
    print("他の枝管との最小距離: %.3f(%s)" % min((min(a.distance_to(k) for a in allp), n) for k, n in zip(ks, names) if not n.endswith(("L2_225", "L2_315"))))


if __name__ == "__main__":
    main()
