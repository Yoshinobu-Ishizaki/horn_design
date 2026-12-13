"""model_a103 の B♭ 管(ローターを押さない状態)の全長を、部品ごとの芯線の長さで足して cad/model_a103/bb_lengths.csv に書く
(2026-12-14 ユーザー指示)。順はベルのリムから入口(マウスピース)へ。model202611 の bb_length/tools/make_lengths.py と同じ数え方:
  - 枝管は芯線を折れ線(口の軸に沿って角まで、そこから 2 本目)で数える。
  - ローターの通過(第 1〜3): 枝管 a の端面 → 口の軸と通路の交点(中心から 6.4√2)+ 通路 12.8 + 交点 → 枝管 b の端面。
  - 第 4 の通過: 枝管の端面 → 口の軸と弦の交点(中心から PASS_H / cos 30°)+ 弦 + 交点 → もう 1 本の枝管の端面。
  - 抜差は d = 0(中管と管の先の隙間を含む)。マウスピースの飛び出し 46(model202611 と同じ)。
実行: PYTHONDONTWRITEBYTECODE=1 uv run python cad/model_a103/tools/bb_length.py
"""

import csv
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "ocp"))
import valve_layout as L  # noqa: E402  (パスを足す)

sys.path.insert(0, str(L.ROOT / "cad/bows/ocp"))

import knuckle as KN  # noqa: E402
import mouthpipe as MPA  # noqa: E402
import slides  # noqa: E402
import tubes  # noqa: E402
import valve4 as V4  # noqa: E402
from make_centerline import build_wire  # noqa: E402
from ubows import u_bow  # noqa: E402

MOUTHPIECE_OUT = 46.0
PORT_IN = 6.4 * math.sqrt(2)  # 第 1〜3: 中心から、口の軸と通路の交点まで
PORT_LEN = 12.8
K = KN.D1 + KN.L2  # 45° の枝管の中心 → 端面


def through(a, b):
    return (a - PORT_IN) + PORT_LEN + (b - PORT_IN)


def main():
    rc = V4.PASS_H / math.cos(math.radians(30.0))  # 第 4: 中心から、口の軸と弦の交点まで
    chord = 2 * rc * math.sin(math.radians(30.0))
    stub = V4.R_OUT + V4.STUB_LEN  # 第 4 のまっすぐな枝管の中心 → 端面
    bend5 = V4.KNUCKLE_CORNER + KN.L2  # 第 4 の 5 番(ねじった 45° の枝管)
    b_, c_, ex_ = L.BENT_PLANAR[2]
    bend2 = c_ + (ex_ - c_ * math.cos(math.radians(b_)))  # 第 4 の 2 番(平面で 60° 曲げた枝管: 角まで + l2)
    _, ib = u_bow(tubes.SLIDE_PITCH, with_solid=False)
    _, im = u_bow(slides.MAIN_PITCH, with_solid=False)
    bb_slide_in = tubes.OUTER_LEN - tubes.OUTER_INSERT - tubes.SLIDE_GAP + (tubes.SLIDE_FERRULE_L - tubes.SLIDE_FERRULE_ON_BOW)
    leg = lambda i: i["curve_len"] + 2 * __import__("ubows").LEG  # noqa: E731
    parts = [
        ("bell", "ベル(リム → 曲げ終わり)", build_wire().length, "make_centerline.build_wire"),
        ("branch1", "1番管(細端まで)", L.branch1_wire().length, "valve_layout.branch1_wire"),
        ("branch2", "2番管", tubes.branch2()[1]["path"].length, "tubes.branch2 の芯線"),
        ("v4_bell", "第 4: 2 番(ベル)の枝管 + 弦 + 1 番の枝管", (bend2 - rc) + chord + (stub - rc),
         f"2 番は平面で {b_:g}° 曲げ(角まで {c_:g}、l2 {ex_ - c_ * math.cos(math.radians(b_)):.3f})、1 番はまっすぐ {stub:g}、交点 {rc:.3f}、弦 {chord:.3f}"),
        ("bb_tube_1", "B♭ 管 1", tubes.bb_tube_1()[1].length, "tubes.bb_tube_1 の芯線"),
        ("bb_slide", "B♭ 抜差(隙間 2 + 中管 2 本 + 抜差頭)", 2 * tubes.SLIDE_GAP + bb_slide_in + tubes.BB_INNER1_LEN + leg(ib),
         f"隙間 {tubes.SLIDE_GAP:g}×2、中管 2 {bb_slide_in:g}・中管 1 {tubes.BB_INNER1_LEN:g}、u_bow({tubes.SLIDE_PITCH:g}) {leg(ib):.3f}"),
        ("bb_tube_2", "B♭ 管 2(L 字)", tubes.v1_bb_out_elbow()[1].length, "tubes.v1_bb_out_elbow の芯線"),
        ("valves123", "第 1 → 第 2 → 第 3 のローターの通過(B♭ の階、3 回)", 3 * through(K, K), f"枝管 {K:.3f} から各 −{PORT_IN:.3f}、通路 {PORT_LEN:g}"),
        ("bb_tube_3", "B♭ 管 3", tubes.v4_to_v3_bb()[1].length, "tubes.v4_to_v3_bb の芯線"),
        ("v4_mouthpipe", "第 4: 4 番の枝管 + 弦 + 5 番(吹込管から)の枝管", (stub - rc) + chord + (bend5 - rc),
         f"4 番はまっすぐ {stub:g}、5 番はねじった 45°(角まで {V4.KNUCKLE_CORNER:g} + {KN.L2:g})"),
        ("main_aux_tube", "主管補助管(中管との隙間を含む)", tubes.main_aux_tube()[1].length + tubes.MAIN_AUX_GAP,
         f"芯線 + 隙間 {tubes.MAIN_AUX_GAP:g}"),
        ("main_slide", "主管抜差(中管 1 + 頭 + 中管 2)", slides.inner_len("main_slide", 1) + leg(im) + slides.inner_len("main_slide", 2),
         f"中管 {slides.inner_len('main_slide', 1):g}・{slides.inner_len('main_slide', 2):g}、u_bow({slides.MAIN_PITCH:g}) {leg(im):.3f}"),
        ("mouthpipe_gap", "中管 2 と吹込管の隙間", MPA.GAP, "ocp/mouthpipe.py GAP"),
        ("mouthpipe", "吹込管(太い端 → 入口の端面)", MPA.centerline()[0].length, "ocp/mouthpipe.centerline(tools/mouthpipe_a103_curve.py)"),
        ("mouthpiece_out", "マウスピースの飛び出し", MOUTHPIECE_OUT, "model202611 と同じ"),
    ]
    t = 0.0
    out = HERE.parent / "bb_lengths.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "name", "length_mm", "cumulative_mm", "note"])
        for i, n, v, note in parts:
            t += v
            w.writerow([i, n, f"{v:.3f}", f"{t:.3f}", note])
            print(f"{i:15s} {v:9.3f} {t:9.3f}  {n}")
    print(f"total {t:.3f}")


if __name__ == "__main__":
    main()
