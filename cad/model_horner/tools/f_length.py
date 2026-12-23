"""model_horner の F 管(第 4 を押した状態)の全長を、部品ごとの芯線の長さで足して cad/model_horner/f_lengths.csv に書く
(2026-12-21 ユーザー指示「Z の低い側を選択したとして F 管の全長を確認して、F 管 2 の C 字の曲率を決めたい」)。
流路(ベルのリム → マウスピース): ベル → 1番管 → 1番管補助管 → 第 4 の 1 階(左上のまっすぐな管 ↔ 右上の +X 向き 45° 枝管)→ F 管抜差 2(隙間、中管 1、頭、中管 2、隙間)
→ F 管 1(直線 5、S 字、桂の右の直線)→ F 管 2(桂の左の直線、C 字、直線 5)→ 第 3 → 第 2 → 第 1 の F の階(1 階)→ F 管 3(F3_ROUTE)
→ F 管抜差(隙間、中管 1、頭、中管 2、隙間)→ F 管 4 → 第 4 の 2 階(左上の C 字の枝管 ↔ 左下のねじった枝管)→ 主管補助管 → 主管抜差 → 吹込管 → マウスピース。
数え方は bb_length.py(model202611 の make_lengths.py)と同じ。F 管抜差の頭はまだ形がないので u_bow(F_PITCH) で数える。
比べる相手: Dahlia(model202611)の F 管 3695.109(README: B♭ 2754.041 + F 迂回路 941.067。第 4 の中の通り道の違いは入れない数え方)。
実行: PYTHONDONTWRITEBYTECODE=1 uv run python cad/model_horner/tools/f_length.py
"""

import csv
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bb_length as BB  # noqa: E402  (ocp のパスも足す)

import horner_mouthpipe as MP  # noqa: E402
import slides as SL  # noqa: E402
import tubes as TB  # noqa: E402
import valve_layout as VL  # noqa: E402
import ubows  # noqa: E402
import valve4_knuckle as V4K  # noqa: E402
import knuckle as KN  # noqa: E402
from build123d import Bezier  # noqa: E402
from make_centerline import build_wire  # noqa: E402

DAHLIA_F = 3695.109
K, through = BB.K, BB.through


def bez_len(Q):
    return Bezier(*[tuple(float(v) for v in q) for q in Q]).length


def f2_c_len():
    """F 管 2 の C 字(第 3 の出口の直線の先 → 桂の左の直線の左端)。"""
    p, d = (np.array(v) for v in VL.v3_f1_135_exit())
    s0 = p + VL.F2_V3_STRAIGHT * d
    y = float(SL.f2_axes()[1][0][1])
    e, de = np.array([VL.F_DETOUR_STRAIGHT_X[0], y, VL.F_DETOUR_FERRULE_Z]), np.array([1.0, 0.0, 0.0])
    a, b, p3, p4 = VL.F2_CURVE
    return bez_len([s0, s0 + a * d, s0 + 2 * a * d, np.array(p3), np.array(p4), e - 2 * b * de, e - b * de, e])


def f1_s_len():
    p2, _ = SL.f2_axes()[1]
    y = float(SL.f2_axes()[1][0][1])
    x1 = float(p2[0]) - VL.F1_SLIDE_GAP
    pa, pb = np.array([VL.F_DETOUR_STRAIGHT_X[1], y, VL.F_DETOUR_FERRULE_Z]), np.array([x1 - VL.F1_SLIDE_STRAIGHT, float(p2[1]), float(p2[2])])
    a_, b_, (p3x, p3z), (p4x, p4z) = VL.F1_S_CTRL7
    return bez_len([pa, pa + [a_, 0, 0], pa + [2 * a_, 0, 0], [p3x, y, p3z], [p4x, y, p4z], pb - [2 * b_, 0, 0], pb - [b_, 0, 0], pb])


def parts():
    bb = {i: (n, v, note) for i, n, v, note in BB.parts()}
    kt = V4K.PULL_OUT_2F + KN.D1 + KN.L2
    cc = VL.C_D1 + VL.C_ARC_R * math.radians(VL.C_ARC_TURN) + VL.C_TAIL
    leg = lambda p: ubows.u_bow(p, with_solid=False)[1]["curve_len"] + 2 * ubows.LEG  # noqa: E731
    (q1, l1), (q2, l2) = SL.f2_axes()
    f2_pitch = float(np.linalg.norm((q2 + [l2, 0, 0]) - (q1 + [l1, 0, 0])))
    f2_bow = ubows.u_bow(f2_pitch, h=SL.F2_BOW_H, rmin=SL.F2_BOW_RMIN, with_solid=False)[1]["curve_len"] + 2 * ubows.LEG
    xl, xr = VL.F_DETOUR_STRAIGHT_X
    rows = [
        ("bell",) + bb["bell"], ("branch1",) + bb["branch1"], ("he_tube",) + bb["he_tube"],
        ("v4_1f_F", "第 4 1 階(F): 左上のまっすぐな管 + ポート + 右上の 45° 枝管", through(VL.V4_F1_135_TUBE_END, K), f"{VL.V4_F1_135_TUBE_END:g}・K {K:.3f}"),
        ("f2_slide", "F 管抜差 2(隙間 2 + 中管 1・2 + 頭)", SL.F2_GAP + l1 + f2_bow + l2 + VL.F1_SLIDE_GAP,
         f"隙間 {SL.F2_GAP:g}・{VL.F1_SLIDE_GAP:g}、中管 {l1:g}・{l2:g}、u_bow({f2_pitch:.3f}, h {SL.F2_BOW_H:g}, rmin {SL.F2_BOW_RMIN:g}) {f2_bow:.3f}"),
        ("f_tube_1", "F 管 1(直線 5 + S 字 + 桂の右の直線)", VL.F1_SLIDE_STRAIGHT + f1_s_len() + (xr - VL.F_DETOUR_FERRULE_X), "valve_layout F1_*"),
        ("f_tube_2", "F 管 2(桂の左の直線 + C 字 + 直線 5)", (VL.F_DETOUR_FERRULE_X - xl) + f2_c_len() + VL.F2_V3_STRAIGHT, f"C 字 {f2_c_len():.3f}(valve_layout F2_CURVE)"),
        ("valves321_F", "第 3 → 第 2 → 第 1 の F の階(1 階)", through(17.5, K) + through(K, K) + through(K, K), "第 3 の左上はまっすぐな管 17.5、ほか K"),
        ("f_tube_3", f"F 管 3({TB.F3_ROUTE})", TB.f3_centerline().length, "tubes.f3_centerline"),
        ("f_slide", "F 管抜差(隙間 2 + 中管 1・2 + 頭)", 1.0 + SL.inner_len("f_slide", 1) + leg(SL.F_PITCH) + SL.inner_len("f_slide", 2) + TB.F4_GAP,
         f"中管 {SL.inner_len('f_slide', 1):g}・{SL.inner_len('f_slide', 2):g}、頭は u_bow({SL.F_PITCH:g})(まだ形なし)"),
        ("f_tube_4", "F 管 4", TB.f4_centerline().length, "tubes.f4_centerline"),
        ("v4_2f_F", "第 4 2 階(F): 左上の C 字の枝管 + ポート + 左下のねじった枝管", through(cc, kt), f"C {cc:.3f}・Kt {kt:.3f}"),
    ]
    for k in ("main_aux", "main_slide_gap", "main_slide_inner", "main_bow", "main_slide_inner2", "mouthpipe_gap", "mouthpipe", "mouthpiece_out"):
        rows.append((k,) + bb[k])
    return rows


def main():
    t = 0.0
    out = HERE.parent / "f_lengths.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "name", "length_mm", "cumulative_mm", "note"])
        for i, n, v, note in parts():
            t += v
            w.writerow([i, n, f"{v:.3f}", f"{t:.3f}", note])
            print(f"{i:18s} {v:9.3f} {t:9.3f}  {n}")
    print(f"total {t:.3f}  (Dahlia F {DAHLIA_F:.3f}, diff {t - DAHLIA_F:+.3f})  -> {out}")


if __name__ == "__main__":
    main()
