"""model_milano の F 管(切替は F の状態)の全長を、部品ごとの芯線の長さで足して cad/model_milano/f_lengths.csv に書く。数え方は bb_length.py と同じ。

流路(ベルのリム → マウスピース): ベル → 1番管 → V4 → 2 つめの抜差(m_f_slide2)→ 第 1 → 第 2 → 第 3(F の階)→ F 管(第 3 の側)→ F 管抜差 → F 管(V5 の側)→ V5
→ 主管補助管 → 主管抜差 → 吹込管 → マウスピースの飛び出し。

    PYTHONDONTWRITEBYTECODE=1 uv run python cad/model_milano/tools/f_length.py
"""

import csv

import bb_length as BB
import m_f_slide2 as F2
import m_f_tubes as FT
import m_mouthpipe as MP
import m_slides as MS
import ubows

F_TARGET = 3695.109  # F 管の全長の目標(model_k と同じ)
OUT = BB.ROOT / "cad/model_milano/f_lengths.csv"


def bow(pitch):
    return ubows.u_bow(pitch, with_solid=False)[1]["curve_len"] + 2 * ubows.LEG


def parts():
    p = {r[0]: r for r in BB.parts()}
    w = F2.wires()
    n1, n2 = MS.LENGTHS["f_slide"]
    return [
        p["bell"], p["branch1"],
        ("v4", "V4: 右下の枝管 + ポート + 右上の枝管", p["v4"][2], p["v4"][3]),
        ("f2_tube_v4", "V4 → 2 つめの抜差の脚 2", w["f2_tube_v4"].length, "m_f_slide2.wires"),
        ("f2_slide", "2 つめの抜差: 隙間 2・中管 2・頭", 2 * (F2.SLIDE_GAP + F2.INNER) + bow(F2.LEG_X[1] - F2.LEG_X[0]), f"中管 {F2.INNER:g}"),
        ("f2_tube_v1", "2 つめの抜差の脚 1 → 第 1", w["f2_tube_v1"].length, "m_f_slide2.wires"),
        ("valves123", "第 1 → 第 2 → 第 3 ローター通過(F の階)", *p["valves123"][2:]),
        ("f_tube_v3", "F 管(第 3 → 中管 1)", FT.wire("f_tube_v3").length, "m_f_tubes.wire"),
        ("f_slide", "F 管抜差: 隙間 2・中管 1・頭・中管 2", 2 * MS.GAP + n1 + n2 + bow(MS.PITCHES[2]), f"中管 {n1:g}・{n2:g}"),
        ("f_tube_v5", "F 管(V5 → 中管 2)", FT.wire("f_tube_v5").length, "m_f_tubes.wire"),
        ("v5", "V5: 左上の枝管 + ポート + 左下の枝管", *p["v5"][2:]),
        *(p[k] for k in ("main_aux", "main_slide_gap", "main_slide_inner", "main_bow", "main_slide_inner2", "mouthpipe_gap")),
        ("mouthpipe", "吹込管(太い端 → 入口の端面)", MP.wire().length, "m_mouthpipe.wire"),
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
    print(f"全長 {t:.3f}(目標 {F_TARGET:.3f}、差 {t - F_TARGET:+.3f})")


if __name__ == "__main__":
    main()
