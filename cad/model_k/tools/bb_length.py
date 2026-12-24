"""model_k の B♭ 管(第 4 が基本姿勢)の全長を、部品ごとの芯線の長さで足して cad/model_k/bb_lengths.csv に書く(2026-12-24)。

流路(ベルのリム → マウスピース): ベル → 1番管 → 第 4 の 1 階(−Y の枝管 ↔ −X の管)→ bb_u2 → bb_s1 → bb_u1 → 第 1 → 第 2 → 第 3(B♭ の階)
→ 第 4 の 2 階(+X の管 ↔ −Y の枝管)→ 主管補助管 → 主管抜差(隙間 + 中管 1 + 主管頭 + 中管 2)→ 隙間 → 吹込管 → マウスピースの飛び出し。
数え方は model202611 の bb_length/tools/make_lengths.py・model_horner の tools/bb_length.py と同じ: 枝管は中心 → 端面の芯線、
ローターの通過 = (a − 6.4√2) + 12.8 + (b − 6.4√2)。抜差は差し込んだ姿。

    PYTHONDONTWRITEBYTECODE=1 uv run python cad/model_k/tools/bb_length.py
"""

import csv
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "cad/model_k/ocp"))
import model_k as K  # noqa: E402  (import のパスを足す)

import k_body as KB  # noqa: E402
import k_branch1 as B1  # noqa: E402
import k_slides as KS  # noqa: E402
import k_tubes as KT  # noqa: E402
import knuckle as KN  # noqa: E402
import ubows  # noqa: E402
from make_centerline import build_wire  # noqa: E402

DAHLIA_CSV = ROOT / "cad/model202611/bb_length/bb_lengths.csv"
OUT = ROOT / "cad/model_k/bb_lengths.csv"
MOUTHPIECE_OUT = 46.0  # model202611 と同じ
PORT_IN, PORT_LEN = 6.4 * math.sqrt(2), 12.8


def through(a, b):
    return (a - PORT_IN) + PORT_LEN + (b - PORT_IN)


def dahlia_total():
    with open(DAHLIA_CSV, encoding="utf-8") as f:
        return float(list(csv.DictReader(f))[-1]["cumulative_mm"])


def u_length(a, b, d):
    """k_tubes.u_tube の芯線の長さ。"""
    pa, pb = (sum(p * q for p, q in zip(v, d)) for v in (a, b))
    top = max(pa, pb) + KT.U_STRAIGHT
    r = math.sqrt(math.dist(a, b) ** 2 - (pa - pb) ** 2) / 2
    return (top - pa) + math.pi * r + (top - pb)


def parts():
    """[(id, 名前, 長さ, 注)]: 吹込管とマウスピースを除く。"""
    k = KN.D1 + KN.L2  # 45° の枝管の中心 → 端面
    kb, ku, t = K.V4_BELL_PULL + k, K.V4_UP_D1 + KN.L2, K.V4_TUBE_END
    u1e = KT.bb_u1_end()
    u2 = KT.bb_u2_ends()
    _, im = ubows.u_bow(KS.PITCH["main_slide"], with_solid=False)
    n1, n2 = KS.LENGTHS["main_slide"]
    return [
        ("bell", "ベル(リム → 曲げ終わり)", build_wire().length, "make_centerline.build_wire"),
        ("branch1", "1番管(第 4 の枝管まで)", B1.wire().length, "k_branch1.wire"),
        ("v4_1f", "第 4 1 階: −Y の枝管 + ポート + −X の管", through(kb, t), f"{kb:.3f}・{t:g}"),
        ("bb_u2", "B♭ の戻りの U(第 4 の側)", u_length(*u2, (-1.0, 0.0, 0.0)), "k_tubes.bb_u2"),
        ("bb_s1", "B♭ の戻りの直管", u1e[0] - u2[0][0], "k_tubes.bb_s1"),
        ("bb_u1", "B♭ の戻りの U(第 1 の側)", u_length(KT.BB_U1_START, u1e, (1.0, 0.0, 0.0)), "k_tubes.bb_u1"),
        ("valves123", "第 1 → 第 2 → 第 3 ローター通過(B♭ の階)", 3 * through(k, k), f"枝管はどれも {k:.3f}"),
        ("v4_2f", "第 4 2 階: +X の管 + ポート + −Y の枝管", through(t, ku), f"{t:g}・{ku:.3f}"),
        ("main_aux", "主管補助管", KB.main_aux_route()["length"], "k_body.main_aux_route"),
        ("main_slide_gap", "主管抜差: 補助管の口から中管 1 までの隙間", KS.GAP, "k_slides.GAP"),
        ("main_slide_inner", "主管抜差: 中管 1", n1, "k_slides.LENGTHS"),
        ("main_bow", "主管頭 U(直管 5×2 込み)", im["curve_len"] + 2 * ubows.LEG, f"u_bow({KS.PITCH['main_slide']:g})"),
        ("main_slide_inner2", "主管抜差: 中管 2", n2, "k_slides.LENGTHS"),
        ("mouthpipe_gap", "吹込管: 中管 2 の端から吹込管の太い端までの隙間", KS.GAP, "k_slides.GAP"),
    ]


def mouthpipe_target():
    """全長を Dahlia に合わせるための吹込管の芯線の長さ。"""
    return dahlia_total() - MOUTHPIECE_OUT - sum(p[2] for p in parts())


def main():
    import k_mouthpipe as MP

    t, rows = 0.0, parts()
    target = mouthpipe_target()
    rows += [("mouthpipe", "吹込管(太い端 → 入口の端面)", MP.wire().length, "k_mouthpipe.wire"), ("mouthpiece_out", "マウスピースの飛び出し", MOUTHPIECE_OUT, "model202611 と同じ")]
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "name", "length_mm", "cumulative_mm", "note"])
        for i, n, v, note in rows:
            t += v
            w.writerow([i, n, f"{v:.3f}", f"{t:.3f}", note])
            print(f"{i:18s} {v:9.3f} {t:9.3f}  {n}")
    print(f"全長 {t:.3f}(Dahlia {dahlia_total():.3f}、差 {t - dahlia_total():+.3f})、吹込管の目標 {target:.3f}")


if __name__ == "__main__":
    main()
