"""F 管(第 4 を F の状態にしたとき)の部品ごとの芯線長を CSV に書く(2026-12-24)。
uv run python cad/model202611/bb_length/tools/make_f_lengths.py   # 先に make_lengths.py(bb_lengths.csv)

流路(ベルのリム → マウスピース): ベル → 1番管 → L 字管 → 第 4 の 2 階(右下 315° ↔ 右上 45°)→ F 管 1・2 → F 管抜差 → F 管 3
→ 第 3 → 第 2 → 第 1(1 階)→ 第 4 の 1 階(左上 135° ↔ 左下 225°)→ 主管補助管 → 主管抜差 → 吹込管 → マウスピース。
F のとき通らない B♭ 側の管(bb34 の U・直管・L 字管、bb_return、v4_f1_315_U)は入れない。前は「B♭ 管の全長 + F 迂回路」としていて、
これらの 327.069 を含んだ 3695.109 を F 管の全長と誤っていた。
"""

import csv
import math
import sys
from pathlib import Path

sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if p.name == "model202611")))
import model_paths  # noqa: E402

ROOT = model_paths.add()
import f_route as FR  # noqa: E402
import f_route_r as FRR  # noqa: E402
import f_slide_inner as FS  # noqa: E402

OUT = Path(__file__).resolve().parent.parent
PORT_IN, PORT_LEN = 6.4 * math.sqrt(2), 12.8  # make_lengths.py と同じ数え方(枝管の端面 → 交点 + ポート + 交点 → 枝管の端面)
K, K_TWIST = 21.642, 23.056  # 中心 → 端面: 45° の枝管、抜き量 √2 のねじった枝管(v4-f1-225・v4-f2-315・v4-f2-45)
NOT_IN_F = ("bb34_U", "bb34_straight", "bb34_L", "bb_return", "v4_f1_315_U")


def reg_len(name):
    """いまビューアに出している組立の芯線の長さ(make_lengths.py と同じ。先に finger_hook_on_assy.py --whole で全体を表示しておく)。"""
    from build123d import import_brep

    return import_brep(str(ROOT / f"output/viewer_registry/{name}.brep")).length


def through(a, b):
    return (a - PORT_IN) + PORT_LEN + (b - PORT_IN)


def parts():
    with open(OUT / "bb_lengths.csv", encoding="utf-8") as f:
        bb = {r["id"]: (r["id"], r["name"], float(r["length_mm"]), r["note"]) for r in csv.DictReader(f)}
    return [
        bb["bell"], bb["branch1"], bb["branch1_L"],
        ("v4_2f_F", "第4 2階(F): 315°ねじり枝管 + ポート + 45°ねじり枝管", through(K_TWIST, K_TWIST), f"どちらも {K_TWIST:g}"),
        ("f_tube_12", "F 管 1・2(第4 → F 管抜差の中管 2)", reg_len("f_route_r_centerline"), "viewer_registry f_route_r_centerline(f_loop.py)"),
        ("f_slide_gap2", "F 管抜差: F 管 2 と中管 2 の隙間", FRR.GAP2, "f_route_r.py GAP2"),
        ("f_slide_inner2", "F 管抜差: 中管 2", FS.LEN2, "f_slide_inner.py LEN2"),
        ("f_slide_bow", "F 管抜差頭 U(直管5x2込み)", reg_len("f_slide_bow_centerline"), "viewer_registry f_slide_bow_centerline"),
        ("f_slide_inner", "F 管抜差: 中管 1", FS.LEN1, "f_slide_inner.py LEN1"),
        ("f_slide_gap", "F 管抜差: 中管 1 と F 管 3 の隙間", FR.GAP, "f_route.py GAP"),
        ("f_tube_3", "F 管 3(F 管抜差 → 第3)", reg_len("f_route_centerline"), "viewer_registry f_route_centerline"),
        ("valves321_F", "第3→第2→第1 ローター通過(1 階)", through(17.5, K) + 2 * through(K, K), "第3 左上は直管 17.5、ほか K"),
        ("v4_1f_F", "第4 1階(F): 135°枝管 K + ポート + 225°ねじり枝管", through(K, K_TWIST), f"{K:g}・{K_TWIST:g}"),
        *(bb[i] for i in ("main_aux1", "main_aux2", "main_slide_gap", "main_slide_inner", "main_bow", "main_slide_inner2", "mouthpipe_gap", "mouthpipe", "mouthpiece_out")),
    ], sum(v[2] for v in bb.values()), sum(bb[i][2] for i in NOT_IN_F)


def main():
    rows, bb, skipped = parts()
    t = 0.0
    with open(OUT / "f_lengths.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "name", "length_mm", "cumulative_mm", "note"])
        for i, n, v, note in rows:
            t += v
            w.writerow([i, n, f"{v:.3f}", f"{t:.3f}", note])
    print(f"F 管 {t:.3f}、B♭ 管 {bb:.3f}、F のとき通らない B♭ 側 {skipped:.3f}、F / B♭ {t / bb:.4f}")


if __name__ == "__main__":
    main()
