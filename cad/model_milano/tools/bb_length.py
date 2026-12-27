"""model_milano の B♭ 管(切替は B♭ の状態)の全長を、部品ごとの芯線の長さで足して cad/model_milano/bb_lengths.csv に書く。

流路(ベルのリム → マウスピース): ベル → 1番管 → V4 → 第 1 → 第 2 → 第 3(B♭ の階)→ V5 → 主管補助管 → 主管抜差(隙間 + 中管 1 + 主管頭 + 中管 2)
→ 隙間 → 吹込管 → マウスピースの飛び出し。
数え方は model_k の tools/bb_length.py と同じ: 枝管は中心 → 端面の芯線、ローターの通過 = (a − 6.4√2) + 12.8 + (b − 6.4√2)
(どの弁も、つながる 2 つの口は 90° 離れている)。抜差は差し込んだ姿。

    PYTHONDONTWRITEBYTECODE=1 uv run python cad/model_milano/tools/bb_length.py
"""

import csv
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "cad/model_milano/ocp"))
import model_milano  # noqa: E402, F401  (import のパスを足す)

import knuckle as KN  # noqa: E402
import m_branch1 as B1  # noqa: E402
import m_main_aux as MA  # noqa: E402
import m_slides as MS  # noqa: E402
import ubows  # noqa: E402
import valve4_knuckle as V4K  # noqa: E402
from make_centerline import build_wire  # noqa: E402

BB_TARGET = 2754.041  # B♭ 管の全長の目標(model_k と同じ)
OUT = ROOT / "cad/model_milano/bb_lengths.csv"
MOUTHPIECE_OUT = 46.0  # model202611 と同じ
PORT_IN, PORT_LEN = 6.4 * math.sqrt(2), 12.8


def through(a, b):
    return (a - PORT_IN) + PORT_LEN + (b - PORT_IN)


def parts():
    """[(id, 名前, 長さ, 注)]: 吹込管とマウスピースを除く。"""
    k = KN.D1 + KN.L2  # 45° の枝管の中心 → 端面
    kc = k + V4K.PULL_OUT  # V4・V5 の持ち上がる枝管
    _, im = ubows.u_bow(MS.PITCHES[0], with_solid=False)
    n1, n2 = MS.LENGTHS["main_slide"]
    b1 = B1.joint()[2]
    return [
        ("bell", "ベル(リム → 曲げ終わり)", build_wire().length, "make_centerline.build_wire"),
        ("branch1", "1番管(ベル → 継ぎ目)", b1, "m_branch1.joint"),
        ("branch2", "2番管(継ぎ目 → V4 の枝管)", B1.wire().length - b1, "m_branch1.wire"),
        ("v4", "V4: 右下の枝管 + ポート + 左下の枝管", through(kc, k), f"{kc:.3f}・{k:.3f}"),
        ("valves123", "第 1 → 第 2 → 第 3 ローター通過(B♭ の階)", 3 * through(k, k), f"枝管はどれも {k:.3f}"),
        ("v5", "V5: 右下の枝管 + ポート + 左下の枝管", through(k, kc), f"{k:.3f}・{kc:.3f}"),
        ("main_aux", "主管補助管", MA.wire().length, "m_main_aux.wire"),
        ("main_slide_gap", "主管抜差: 補助管の口から中管 1 までの隙間", MS.GAP, "m_slides.GAP"),
        ("main_slide_inner", "主管抜差: 中管 1", n1, "m_slides.LENGTHS"),
        ("main_bow", "主管頭 U(直管 5×2 込み)", im["curve_len"] + 2 * ubows.LEG, f"u_bow({MS.PITCHES[0]:g})"),
        ("main_slide_inner2", "主管抜差: 中管 2", n2, "m_slides.LENGTHS"),
        ("mouthpipe_gap", "吹込管: 中管 2 の端から吹込管の太い端までの隙間", MS.GAP, "m_slides.GAP"),
    ]


def mouthpipe_target():
    """全長を BB_TARGET に合わせるための吹込管の芯線の長さ。"""
    return BB_TARGET - MOUTHPIECE_OUT - sum(p[2] for p in parts())


def main():
    import m_mouthpipe as MP

    t, rows = 0.0, parts()
    target = mouthpipe_target()
    rows += [("mouthpipe", "吹込管(太い端 → 入口の端面)", MP.wire().length, "m_mouthpipe.wire"), ("mouthpiece_out", "マウスピースの飛び出し", MOUTHPIECE_OUT, "model202611 と同じ")]
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "name", "length_mm", "cumulative_mm", "note"])
        for i, n, v, note in rows:
            t += v
            w.writerow([i, n, f"{v:.3f}", f"{t:.3f}", note])
            print(f"{i:18s} {v:9.3f} {t:9.3f}  {n}")
    print(f"全長 {t:.3f}(目標 {BB_TARGET:.3f}、差 {t - BB_TARGET:+.3f})、吹込管の目標 {target:.3f}")


if __name__ == "__main__":
    main()
