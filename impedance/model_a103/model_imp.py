"""model_a103 の B♭ 管の入力インピーダンスを、CAD の芯線の長さ(cad/model_a103/bb_lengths.csv、tools/bb_length.py)で組んだメンズールで計算する。

組み方は impedance/model202611/model_imp.py と同じ(関数をそのまま使う):
- マウスピース: impedance/mouthpiece のカップ関数の base(x = 0〜64、飛び出し 46 + 差込 18)。
- 吹込管: CAD の芯線の長さ(太い端 → 入口の端面、差込 18 を含む)。内径は mouthpipe_try.bore。差込の 18 はマウスピースが占めるので、その先だけ。
- 隙間(吹込管と主管抜差の中管 2): 長さ 1 の ⌀12.8。主管補助管の中の隙間 1 も ⌀12.8 にする。
- 主管抜差・主管補助管・第 4・B♭ 管 1〜3・B♭ 抜差・第 1〜3 の通過: ⌀12.0(B♭ 抜差の隙間 2 か所は ⌀12.8)。
- 2 番管 + 1 番管 + ベル: bell03 のメンズール(L はリムから、X_END の先は ⌀12)。リムから bell + branch1 + branch2 の長さまで。
右手補正はベル側だけ(model202611 の bell_right_hand)。calcimp 0〜1500 Hz、24 ℃、a' = 442 Hz。
F 管(2026-12-16): cad/model_a103/f_lengths.csv。第 4 の 5 → 6 番、F 管 4、F 抜差(隙間 2 か所は ⌀12.8)、F 管 3B・3A、第 1〜3 の F の階、F 管 1、第 4 の 3 → 2 番。

    PYTHONDONTWRITEBYTECODE=1 uv run python impedance/model_a103/model_imp.py
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "impedance/model202611"))
import model_imp as M2  # noqa: E402  (model202611 の組み方: cup_rows・profile・cyl・bell_right_hand、CP・I・BM・MT)

LENGTHS = ROOT / "cad/model_a103/bb_lengths.csv"
F_LENGTHS = ROOT / "cad/model_a103/f_lengths.csv"
OUT = HERE / "out"
N_SHOW = 16


def lengths(path=LENGTHS) -> dict[str, float]:
    with open(path, encoding="utf-8") as f:
        return {r["id"]: float(r["length_mm"]) for r in csv.DictReader(f)}


def bb_rows(L: dict[str, float]) -> tuple[list, list]:
    """(マウスピース〜第 4 のベル側の手前まで, 2 番管 + 1 番管 + ベル)。"""
    cyl, gap = M2.cyl, lambda n, label: M2.cyl(n, M2.D_GAP, label)
    rows = list(M2.cup_rows())
    rows += M2.profile(lambda s: M2.MT.bore(s), M2.MT.SHANK_LEN, L["mouthpipe"], "mouthpipe")
    rows += gap(L["mouthpipe_gap"], "mouthpipe gap")
    rows += cyl(L["main_slide"], label="main_slide")
    rows += gap(1.0, "main aux gap") + cyl(L["main_aux_tube"] - 1.0, label="main_aux_tube")
    rows += cyl(L["v4_mouthpipe"], label="v4_mouthpipe") + cyl(L["bb_tube_3"], label="bb_tube_3")
    rows += cyl(L["valves123"], label="valves123") + cyl(L["bb_tube_2"], label="bb_tube_2")
    rows += gap(1.0, "bb slide gap") + cyl(L["bb_slide"] - 2.0, label="bb_slide") + gap(1.0, "bb slide gap")
    rows += cyl(L["bb_tube_1"], label="bb_tube_1") + cyl(L["v4_bell"], label="v4_bell")
    BM = M2.BM
    l_end = L["bell"] + L["branch1"] + L["branch2"]
    tail = M2.profile(lambda s: BM.diameter(min_(s, BM.X_END)), l_end, 0.0, "branch2 + branch1 + bell03")
    return rows, tail


def f_rows(L: dict[str, float]) -> list:
    """F 管の、マウスピース〜第 4 のベル側の手前まで(ベル側は B♭ と同じ)。"""
    cyl, gap = M2.cyl, lambda n, label: M2.cyl(n, M2.D_GAP, label)
    rows = list(M2.cup_rows())
    rows += M2.profile(lambda s: M2.MT.bore(s), M2.MT.SHANK_LEN, L["mouthpipe"], "mouthpipe")
    rows += gap(L["mouthpipe_gap"], "mouthpipe gap")
    rows += cyl(L["main_slide"], label="main_slide")
    rows += gap(1.0, "main aux gap") + cyl(L["main_aux_tube"] - 1.0, label="main_aux_tube")
    rows += cyl(L["v4_mouthpipe_f"], label="v4_mouthpipe_f") + cyl(L["f_tube_4"], label="f_tube_4")
    rows += gap(1.0, "f slide gap") + cyl(L["f_slide"] - 2.0, label="f_slide") + gap(1.0, "f slide gap")
    rows += cyl(L["f_tube_3b"], label="f_tube_3b") + cyl(L["f_tube_3a"], label="f_tube_3a")
    rows += cyl(L["valves123_f"], label="valves123_f") + cyl(L["f_tube_1"], label="f_tube_1") + cyl(L["v4_bell_f"], label="v4_bell_f")
    return rows


def run(name: str, rows: list, key: str) -> list[dict]:
    men = OUT / f"{name}.men"
    M2.I.write_men(men, name, rows)
    f, db = M2.CP.peaks_db(men)
    return [{"n": n, "note": nm, "f": float(fr), "cents": float(ct), "dB": float(db[n - 1])} for n, nm, fr, ct in M2.I.cents_vs_series(f, key)]


def min_(a, b):
    import numpy as np

    return np.minimum(a, b)


def main() -> None:
    OUT.mkdir(exist_ok=True)
    M2.OUT = OUT  # bell_right_hand の作業ファイルを a103 の out/ に
    L = lengths()
    head, tail = bb_rows(L)
    total_cad = sum(L.values())
    total = sum(r[2] for r in head + tail)
    tail_rh = M2.bell_right_hand(tail)
    LF = lengths(F_LENGTHS)
    fhead = f_rows(LF)
    total_f = sum(r[2] for r in fhead + tail)
    res = {"Bb": run("model_a103_Bb", head + tail_rh, "Bb"), "F": run("model_a103_F", fhead + tail_rh, "F")}
    lines = [f"Bb total: mensur {total:.3f} mm, CAD (bb_lengths.csv) {total_cad:.3f} mm, mouthpipe {L['mouthpipe']:.3f} mm; a' = {M2.I.A4:g} Hz",
             f"F total: mensur {total_f:.3f} mm, CAD (f_lengths.csv) {sum(LF.values()):.3f} mm"]
    for key in ("Bb", "F"):
        a = {e["n"]: e for e in res[key]}
        lines += [f"\n{key} horn, right hand", " n  note      Hz   cents     dB"]
        for n in range(1, N_SHOW + 1):
            lines.append(f"{n:2d}  {a[n]['note']:5s} {a[n]['f']:8.2f} {a[n]['cents']:+7.1f} {a[n]['dB']:6.2f}")
    text = "\n".join(lines)
    print(text)
    (HERE / "model_imp.txt").write_text(text + "\n", encoding="utf-8")
    (HERE / "result_model.json").write_text(json.dumps({"total": total, "total_cad": total_cad, "total_f": total_f, "lengths": L, "f_lengths": LF,
                                                        "peaks": res}, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
