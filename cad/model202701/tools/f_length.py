"""Pine の F 管(切替は F の状態)の全長を、部品ごとの芯線の長さで足して cad/model202701/f_lengths.csv に書く。数え方は bb_length.py と同じ。

流路(ベルのリム → マウスピース): ベル → 1番管・2番管 → 第 4 の 1 階(右下 → 右上)→ F 管の戻り → F 管抜差 → F 管 3 → 第 3 → 第 2 → 第 1(1 階)→ 短い抜差のループ
→ 第 4 の 2 階(右下 → 左下)→ 主管補助管 → 主管抜差 → 吹込管 → マウスピースの飛び出し。

    PYTHONDONTWRITEBYTECODE=1 uv run python cad/model202701/tools/f_length.py
"""

import csv

import bb_length as BB
import p_f3_tube
import p_f_loop
import p_mouthpipe
import p_returns
import p_slides as S
import p_valve4
import ubows

F_TARGET = 3695.109  # F 管の全長の目標(model_k・model_milano と同じ)
STRAIGHT = 17.5  # 第 1 の 1 階右上・第 3 の 1 階左上の、まっすぐな枝管(中心 → 端面)


def parts():
    p = dict(BB.parts())
    k = BB.KN.D1 + BB.KN.L2
    n1, n2 = S.LENGTHS["f_slide"]
    bow = ubows.u_bow(S.PITCHES[2], with_solid=False)[1]["curve_len"] + 2 * ubows.LEG
    same = lambda *names: [(n, p[n]) for n in names]  # noqa: E731
    return [*same("ベル", "1番管・2番管"), ("第 4 の 1 階(右下 → 右上)", BB.through(k + p_valve4.PULL, k + p_valve4.F_IN[1])), ("F 管の戻り", p_returns.f_return()["length"]),
            ("F 管抜差(隙間 + 中管 2 + 頭 + 中管 1 + 隙間)", 2 * S.GAP + n1 + bow + n2), ("F 管 3", p_f3_tube.wire().length),
            ("第 3 → 第 2 → 第 1", 3 * BB.through(k, k) - 2 * (k - STRAIGHT)), ("第 1 → 第 4 のループ(短い抜差)", p_f_loop.length()),
            ("第 4 の 2 階(右下 → 左下)", BB.through(k, k + p_valve4.MAIN_PULL)), *same("主管補助管", "主管抜差(隙間 + 中管 1 + 頭 + 中管 2 + 隙間)"),
            ("吹込管", p_mouthpipe.wire().length), *same("マウスピースの飛び出し")]


def main():
    t = 0.0
    with open(BB.ROOT / "cad/model202701/f_lengths.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["name", "length_mm", "cumulative_mm"])
        for n, v in parts():
            t += v
            w.writerow([n, f"{v:.3f}", f"{t:.3f}"])
            print(f"{v:9.3f} {t:9.3f}  {n}")
    print(f"全長 {t:.3f}(目標 {F_TARGET:.3f}、差 {t - F_TARGET:+.3f})")


if __name__ == "__main__":
    main()
