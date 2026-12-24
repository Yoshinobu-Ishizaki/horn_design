"""model_k の F 管(第 4 を F 管の状態にしたとき)の全長を、部品ごとの芯線の長さで足して cad/model_k/f_lengths.csv に書く(2026-12-24)。

流路(ベルのリム → マウスピース): ベル → 1番管 → 第 4 の 1 階(−Y の枝管 ↔ +X の管)→ 第 3 → 第 2 → 第 1(F の階)→ F 管 1
→ F 管抜差(隙間、中管 1、頭、中管 2、隙間)→ F 管 2 → 第 4 の 2 階(−X の管 ↔ −Y の枝管)→ 主管補助管 → 主管抜差 → 吹込管 → マウスピース。
数え方は bb_length.py と同じ。F のときに通らない B♭ 側の管は入れない。
目標 3695.109 は model_horner(実際の流路で数えて 3695.110)と同じ。もとは model202611(Dahlia)の値だが、Dahlia の値は F のときに通らない
B♭ 側の管(U 字・B♭ 戻り・bb34、計 327.069)も含んでいて、実際の流路では約 3368(2026-12-24 に確認)。

    PYTHONDONTWRITEBYTECODE=1 uv run python cad/model_k/tools/f_length.py
"""

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bb_length as BB  # noqa: E402  (ocp のパスも足す)

import k_body as KB  # noqa: E402
import k_mouthpipe as MP  # noqa: E402
import k_slides as KS  # noqa: E402
import knuckle as KN  # noqa: E402
import ubows  # noqa: E402

TARGET_F = 3695.109
OUT = BB.ROOT / "cad/model_k/f_lengths.csv"


def polyline(p):
    import numpy as np

    return float(np.linalg.norm(np.diff(np.array(p), axis=0), axis=1).sum())


def parts():
    bb = {r[0]: r for r in BB.parts()}
    k = KN.D1 + KN.L2
    n1, n2 = KS.LENGTHS["f_slide"]
    bow = ubows.u_bow(KS.PITCH["f_slide"], with_solid=False)[1]["curve_len"] + 2 * ubows.LEG
    f1 = KB.f1_head()["length"] + polyline(KB.f1_guide()) + KB.f1_tail()["length"]
    f2 = KB.f2_route()["length"] + KB.f2_tail()["length"]
    v4_1, v4_2 = bb["v4_1f"], bb["v4_2f"]
    return [
        bb["bell"], bb["branch1"],
        ("v4_1f_F", "第 4 1 階(F): −Y の枝管 + ポート + +X の管", v4_1[2], v4_1[3]),
        ("valves321_F", "第 3 → 第 2 → 第 1 ローター通過(F の階)", 3 * BB.through(k, k), f"枝管はどれも {k:.3f}"),
        ("f_tube_1", "F 管 1(途中まで。y = −90 の直線の先は未定)", f1, "k_body.f1_head・f1_guide・f1_tail"),
        ("f_slide", "F 管抜差(隙間 2 + 中管 1・2 + 頭)", 2 * KS.GAP + n1 + bow + n2, f"中管 {n1:g}・{n2:g}、u_bow({KS.PITCH['f_slide']:g}) {bow:.3f}"),
        ("f_tube_2", "F 管 2", f2, "k_body.f2_route・f2_tail"),
        ("v4_2f_F", "第 4 2 階(F): −X の管 + ポート + −Y の枝管", v4_2[2], v4_2[3]),
        *(bb[i] for i in ("main_aux", "main_slide_gap", "main_slide_inner", "main_bow", "main_slide_inner2", "mouthpipe_gap")),
        ("mouthpipe", "吹込管(太い端 → 入口の端面)", MP.wire().length, "k_mouthpipe.wire"),
        ("mouthpiece_out", "マウスピースの飛び出し", BB.MOUTHPIECE_OUT, "model202611 と同じ"),
    ]


def main():
    t = 0.0
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "name", "length_mm", "cumulative_mm", "note"])
        for i, n, v, note in parts():
            t += v
            w.writerow([i, n, f"{v:.3f}", f"{t:.3f}", note])
            print(f"{i:18s} {v:9.3f} {t:9.3f}  {n}")
    b = sum(r[2] for r in BB.parts()) + MP.wire().length + BB.MOUTHPIECE_OUT
    print(f"F 管 {t:.3f}(目標 {TARGET_F:.3f}、差 {t - TARGET_F:+.3f})、B♭ 管 {b:.3f}、F − B♭ {t - b:.3f}、F / B♭ {t / b:.4f}(4/3 は {b * 4 / 3:.1f})")


if __name__ == "__main__":
    main()
