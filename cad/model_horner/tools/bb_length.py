"""model_horner の B♭ 管(ローターを押さない状態)の全長を、部品ごとの芯線の長さで足して cad/model_horner/bb_lengths.csv に書く
(2026-12-20 ユーザー指示「Bb 管側は全長がつながった。全長計算をしてください。全長は dahlia にあわせる」)。
流路(ベルのリム → マウスピース): ベル → 1番管 → 1番管補助管(への字)→ 第 4 の 1 階(左上のまっすぐな管 ↔ 左下の 45° 枝管)→ 第 3 の C 字への直管
→ 第 3(C 字 ↔ 右上)→ 第 2 → 第 1(左上 ↔ 右上の +X 向き 45° 枝管)→ J 字の管 → 第 4 の 2 階(右下の 45° 枝管 ↔ 左下のねじった枝管)
→ 主管補助管 → 主管抜差(隙間 + 中管 1 + 主管頭 + 中管 2)→ 隙間 → 吹込管 → マウスピースの飛び出し。
数え方は model202611 の bb_length/tools/make_lengths.py と同じ: 枝管は中心 → 端面の芯線、ローターの通過 = (a − 6.4√2) + 12.8 + (b − 6.4√2)。
第 4 は model202611 と同じ回転子・枝管(動かしただけ)なので、同じ通過の式。
実行: PYTHONDONTWRITEBYTECODE=1 uv run python cad/model_horner/tools/bb_length.py
"""

import csv
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "ocp"))
import body_layout as BL  # noqa: E402  (bell03 のパスを足す)
import horner_mouthpipe as MP  # noqa: E402
import slides as SL  # noqa: E402
import tubes as TB  # noqa: E402
import valve_layout as VL  # noqa: E402

sys.path.insert(0, str(VL.ROOT / "cad/bows/ocp"))
import knuckle as KN  # noqa: E402
import ubows  # noqa: E402
import valve4_knuckle as V4K  # noqa: E402
from make_centerline import build_wire  # noqa: E402

DAHLIA_CSV = VL.ROOT / "cad/model202611/bb_length/bb_lengths.csv"
MOUTHPIECE_OUT = 46.0  # model202611 と同じ
PORT_IN = 6.4 * math.sqrt(2)
PORT_LEN = 12.8
K = KN.D1 + KN.L2  # 45° の枝管の中心 → 端面


def through(a, b):
    return (a - PORT_IN) + PORT_LEN + (b - PORT_IN)


def dahlia_total():
    with open(DAHLIA_CSV, encoding="utf-8") as f:
        return float(list(csv.DictReader(f))[-1]["cumulative_mm"])


def parts():
    kt = V4K.PULL_OUT_2F + KN.D1 + KN.L2  # 第 4 の 2 階左下のねじった枝管
    cc = VL.C_D1 + VL.C_ARC_R * math.radians(VL.C_ARC_TURN) + VL.C_TAIL  # C 字の枝管
    (p0, p1, p2, p3), _ = VL.he_tube_path()
    he = math.dist(p0, p1) + VL.HE_R * math.radians(VL.HE_TURN) + math.dist(p2, p3)
    a = VL.c_knuckle_exit(-VL.PITCH, 0.0, 34.0)
    b = VL.minusx_knuckle_exit(VL.V4_X, VL.V4_Y, 17.0 + VL.V4_DZ)
    ja = VL.plusx_knuckle_exit(VL.V4_X, VL.V4_Y, 34.0 + VL.V4_DZ, upper=False)
    jb = VL.plusx_knuckle_exit(VL.V1_X, 0.0, 34.0, upper=True)
    j = VL.J_SHORT + math.pi * VL.J_R + (ja[0] + VL.J_SHORT - jb[0])
    _, im = ubows.u_bow(SL.MAIN_PITCH, with_solid=False)
    bow = im["curve_len"] + 2 * ubows.LEG
    return [
        ("bell", "ベル(リム → 曲げ終わり)", build_wire().length, "make_centerline.build_wire"),
        ("branch1", "1番管(1番管補助管の端まで)", BL.branch1_wire().length, "body_layout.branch1_wire"),
        ("he_tube", "1番管補助管(への字)", he, f"直線 {VL.HE_STRAIGHT:g} + R {VL.HE_R:g}・{VL.HE_TURN:g}° + 直線 {VL.HE_STRAIGHT:g}"),
        ("v4_1f", "第 4 1 階: 左上のまっすぐな管 + ポート + 左下の 45° 枝管", through(VL.V4_F1_135_TUBE_END, K), f"{VL.V4_F1_135_TUBE_END:g}・K {K:.3f}"),
        ("v3_v4_straight", "第 4 1 階左下 → 第 3 の C 字の直管", math.dist(a, b), "valve_layout.v3_v4_straight"),
        ("valves321", "第 3 → 第 2 → 第 1 ローター通過(B♭ の階)", through(cc, K) + through(K, K) + through(K, K),
         f"第 3 の C 字 {cc:.3f}(1 本目 {VL.C_D1:.3f} + R {VL.C_ARC_R:g}・{VL.C_ARC_TURN:g}° + {VL.C_TAIL:g})、ほか K"),
        ("j_tube", "J 字の管(第 1 2 階右上 → 第 4 2 階右下)", j, f"直線 {VL.J_SHORT:g} + 半円 R {VL.J_R:g} + 直線"),
        ("v4_2f", "第 4 2 階: 右下の 45° 枝管 + ポート + 左下のねじった枝管", through(K, kt), f"K {K:.3f}・Kt {kt:.3f}"),
        ("main_aux", "主管補助管(直線 + G2 + 直線)", TB.main_aux_tube()[1].length, "tubes.main_aux_tube"),
        ("main_slide_gap", "主管抜差: 補助管の口から中管 1 までの隙間", TB.MAIN_AUX_GAP, "tubes.MAIN_AUX_GAP"),
        ("main_slide_inner", "主管抜差: 中管 1", SL.inner_len("main_slide", 1), "slides.inner_len"),
        ("main_bow", "主管頭 U(直管 5×2 込み)", bow, f"u_bow({SL.MAIN_PITCH:g})"),
        ("main_slide_inner2", "主管抜差: 中管 2", SL.inner_len("main_slide", 2), "slides.inner_len"),
        ("mouthpipe_gap", "吹込管: 中管 2 の端から吹込管の太い端までの隙間", MP.GAP, "mouthpipe.GAP"),
        ("mouthpipe", "吹込管(太い端 → 入口の端面)", MP.centerline().length, "mouthpipe.centerline"),
        ("mouthpiece_out", "マウスピースの飛び出し", MOUTHPIECE_OUT, "model202611 と同じ"),
    ]


def main():
    t = 0.0
    out = HERE.parent / "bb_lengths.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "name", "length_mm", "cumulative_mm", "note"])
        for i, n, v, note in parts():
            t += v
            w.writerow([i, n, f"{v:.3f}", f"{t:.3f}", note])
            print(f"{i:18s} {v:9.3f} {t:9.3f}  {n}")
    d = dahlia_total()
    print(f"total {t:.3f}  (Dahlia {d:.3f}, diff {t - d:+.3f})  -> {out}")


if __name__ == "__main__":
    main()
