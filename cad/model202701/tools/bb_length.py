"""Pine の B♭ 管(切替は B♭ の状態)の全長を、部品ごとの芯線の長さで足して cad/model202701/bb_lengths.csv に書く。

流路(ベルのリム → マウスピース): ベル → 1番管・2番管 → 第 4 の 1 階(右下 → 左下)→ B♭ 管の戻り → 第 3 → 第 2 → 第 1(2 階)→ 第 4 の 2 階(左上 → 左下)
→ 主管補助管 → 主管抜差 → 吹込管 → マウスピースの飛び出し。
数え方は model_milano の tools/bb_length.py と同じ(枝管は中心 → 端面、ローターの通過 = (a − 6.4√2) + 12.8 + (b − 6.4√2)、抜差は差し込んだ姿)。

    PYTHONDONTWRITEBYTECODE=1 uv run python cad/model202701/tools/bb_length.py
"""

import csv
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "cad/model202701/ocp"))
import model202701  # noqa: E402, F401  (import のパスを足す)

import knuckle as KN  # noqa: E402
import p_branch1  # noqa: E402
import p_main_aux  # noqa: E402
import p_mouthpipe  # noqa: E402
import p_returns  # noqa: E402
import p_slides as S  # noqa: E402
import p_valve4  # noqa: E402
import ubows  # noqa: E402
import valve4_knuckle as V4K  # noqa: E402
from make_centerline import build_wire  # noqa: E402

BB_TARGET = 2754.041  # B♭ 管の全長の目標(model_k・model_milano と同じ)
MOUTHPIECE_OUT = 46.0  # マウスピースの飛び出し(model202611 と同じ)


def through(a, b):
    return a + b - 2 * 6.4 * math.sqrt(2) + 12.8


def parts():
    """[(名前, 長さ)]: 吹込管を除く。"""
    k = KN.D1 + KN.L2  # 45° の枝管の中心 → 端面
    kt2 = k + V4K.PULL_OUT_2F  # 第 4 の 2 階左下の、斜め上げの枝管
    n1, n2 = S.LENGTHS["main_slide"]
    bow = ubows.u_bow(S.PITCHES[0], with_solid=False)[1]["curve_len"] + 2 * ubows.LEG
    return [("ベル", build_wire().length), ("1番管・2番管", p_branch1.wire().length), ("第 4 の 1 階(右下 → 左下)", through(k + p_valve4.PULL, k + p_valve4.PULL)), ("B♭ 管の戻り", p_returns.bb_return()["length"]),
            ("第 3 → 第 2 → 第 1", 3 * through(k, k)), ("第 4 の 2 階(左上 → 左下)", through(k, kt2)), ("主管補助管", p_main_aux.wire().length),
            ("主管抜差(隙間 + 中管 1 + 頭 + 中管 2 + 隙間)", 2 * S.GAP + n1 + bow + n2), ("マウスピースの飛び出し", MOUTHPIECE_OUT)]


def main():
    rows = parts()
    target = BB_TARGET - sum(v for _, v in rows)
    print(f"吹込管の目標 {target:.3f}")
    rows.insert(-1, ("吹込管", p_mouthpipe.wire().length))
    t = 0.0
    with open(ROOT / "cad/model202701/bb_lengths.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["name", "length_mm", "cumulative_mm"])
        for n, v in rows:
            t += v
            w.writerow([n, f"{v:.3f}", f"{t:.3f}"])
            print(f"{v:9.3f} {t:9.3f}  {n}")
    print(f"全長 {t:.3f}(目標 {BB_TARGET:.3f}、差 {t - BB_TARGET:+.3f})")


if __name__ == "__main__":
    main()
