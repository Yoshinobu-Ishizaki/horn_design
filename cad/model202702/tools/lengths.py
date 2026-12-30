"""Hop の B♭ 管・F 管の全長を、部品ごとの芯線の長さで足して bb_lengths.csv・f_lengths.csv に書く。数え方は model202701 の tools/bb_length.py と同じ。

    PYTHONDONTWRITEBYTECODE=1 uv run python cad/model202702/tools/lengths.py [--solve]     # --solve: 1番管と吹込管を解き直す
"""

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "cad/model202702/ocp"), str(ROOT / "cad/model202701/tools")]
import model202702  # noqa: E402
import p_branch1  # noqa: E402
import p_mouthpipe  # noqa: E402

BB_TARGET, F_TARGET, OUT = 2754.041, 3695.109, ROOT / "cad/model202702"


def rows():
    import bb_length as BB
    import h_bb_return
    import h_branch1
    import h_f_tubes
    import h_valve4
    import p_f3_tube
    import p_valve4

    k, t = BB.KN.D1 + BB.KN.L2, BB.through
    import p_main_aux
    import p_slides as S
    import ubows

    n1, n2 = S.LENGTHS["main_slide"]
    bow = ubows.u_bow(S.PITCHES[0], with_solid=False)[1]["curve_len"] + 2 * ubows.LEG
    c, main = h_f_tubes.curves(), k + p_valve4.MAIN_PULL
    v1, out = k + model202702.pine.V4_DX, k + p_valve4.F_IN[1]
    head = [("ベル", BB.build_wire().length), ("1番管・2番管", h_branch1.wire().length)]
    tail = [("主管補助管", p_main_aux.wire().length), ("主管抜差", 2 * S.GAP + n1 + bow + n2), ("吹込管", p_mouthpipe.route()["info"]["length"]), ("マウスピースの飛び出し", BB.MOUTHPIECE_OUT)]
    bb = [*head, ("第 4 の 1 階(右上 → 右下)", t(out, k + h_valve4.OUT_PULL)), ("B♭ 管の戻り(抜差を含む)", h_bb_return.length()), ("第 3 → 第 2 → 第 1", 3 * t(k, k)), ("第 4 の 2 階(左上 → 左下)", t(v1, main)), *tail]
    f = [*head, ("第 4 の 1 階(右上 → 左上)", t(out, v1)), ("第 1 → 第 2 → 第 3", 3 * t(k, k) - (k - 17.5)), ("第 3 → F 管抜差", p_f3_tube.wire().length), ("F 管抜差", h_f_tubes.f_slide_length()),
         ("F 管 2", c["tube2"]["length"]), ("補助の抜差", c["aux"]), ("F 管 1", c["tube1"]["length"]), ("第 4 の 2 階(右下 → 左下)", t(k, main)), *tail]
    return bb, f


def solve(length=None):
    if length:
        p_mouthpipe.LENGTH = length
    for m, v in ((p_branch1, p_branch1.solve()), (p_mouthpipe, p_mouthpipe.solve(p_mouthpipe.LENGTH))):
        m.SOLVED.parent.mkdir(exist_ok=True)
        m.SOLVED.write_text(json.dumps({"inputs": m.inputs(), "value": v}, ensure_ascii=False) + "\n", encoding="utf-8")
        print(v["info"])


def main():
    if "--solve" in sys.argv:
        solve()
    for name, target, rs in zip(("bb", "f"), (BB_TARGET, F_TARGET), rows()):
        t = 0.0
        with open(OUT / f"{name}_lengths.csv", "w", newline="", encoding="utf-8") as fp:
            w = csv.writer(fp)
            w.writerow(["name", "length_mm", "cumulative_mm"])
            for n, v in rs:
                t += v
                w.writerow([n, f"{v:.3f}", f"{t:.3f}"])
                print(f"{v:9.3f} {t:9.3f}  {n}")
        print(f"全長 {t:.3f}(目標 {target:.3f}、差 {t - target:+.3f})")
        if name == "bb":
            print(f"吹込管の目標 {dict(rs)['吹込管'] - (t - target):.3f}")


if __name__ == "__main__":
    main()
