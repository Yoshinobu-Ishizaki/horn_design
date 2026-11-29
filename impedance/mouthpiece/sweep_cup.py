"""カップ関数のパラメータを 1 つずつ振り、model202611 の Bb 管・F 管の入力インピーダンス(ピークの高さと音程)を計算する。

マウスピースより下流は impedance/model202611/model_imp.py と同じ行(CAD の長さ、吹込管 log s = 1.75、bell03、右手補正はベル側だけ)。
下流の行は最初に 1 回だけ作り、すべての水準で同じものを使う。長さは bb_lengths_snapshot.csv(コミット 7220855 の bb_lengths.csv)。マウスピースの組み方は cup.py。

水準は LEVELS(基準 BASE から 1 つずつ変える)。基準は RefMP に関数とリムの円弧を当てはめた値。

    uv run python impedance/mouthpiece/sweep_cup.py
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "impedance/model202611"))
import cup as C  # noqa: E402
import model_imp as M  # noqa: E402

M.OUT = HERE / "out"  # model202611 の out/ を上書きしない
# 長さは bb_lengths.csv のコミット 7220855 の写し(Bb 全長 2747.011、model202611 の README と同じ)。別の作業で作り直されても水準の比較がずれないように固定する
LENGTHS = HERE / "bb_lengths_snapshot.csv"


def lengths() -> dict[str, float]:
    """bb_lengths_snapshot.csv の長さ(M.lengths は使わない。置き換え(PLANNED など)が入ることがある)。"""
    import csv

    with open(LENGTHS, encoding="utf-8") as f:
        return {r["id"]: float(r["length_mm"]) for r in csv.DictReader(f)}

OUT = M.OUT

# 基準: RefMP(x = 0〜30.56)に、Lc = 28 で関数とリムの円弧を当てはめた値を丸めたもの(当てはめのずれ: 二乗平均 0.19 mm、最大 0.61 mm(リム x = 0.52))
BASE = C.Cup(Lc=28.0, Rc=17.6 / 2, Rt=4.5 / 2, ang0=-3.0, beta=0.52, R=2.0)
# 振り幅(3 水準。真ん中が基準)。図を見て決め直す
LEVELS = {
    "Lc": [25.0, 28.0, 31.0],
    "Rc": [17.0 / 2, 17.6 / 2, 18.2 / 2],
    "Rt": [4.0 / 2, 4.5 / 2, 5.0 / 2],
    "ang0": [-1.0, -3.0, -5.0],
    "beta": [0.40, 0.52, 0.64],
    "R": [1.0, 2.0, 3.0],
}
# calcimp の値は入力端の面積に比例する(音響インピーダンス p/U × 面積。入力端に 0.001 mm で径を 2 倍にする円錐を足すと全部のピークが +12.04 dB)。
# リムの内径(入力端の径)が水準で変わるので、ピークの高さは音響インピーダンスに直し、径 D_REF(RefMP の入力端)のときの値にそろえる
D_REF = 21.74
V_END = C.X_BB  # 容積を測る範囲 x = 0〜V_END(カップ + スロートの円筒)


def label(p: str, v: float) -> str:
    if p in ("Rc", "Rt"):
        return f"D{p[1]} {2 * v:.1f}"
    return {"Lc": f"Lc {v:.1f}", "ang0": f"ang0 {v:+.1f}", "beta": f"beta {v:.2f}", "R": f"R {v:.1f}"}[p]


def run(name: str, rows) -> list[dict]:
    """M.run の結果に、入力端の径でそろえた dB(dB)と calcimp のままの値(dB_raw)を付ける。"""
    corr = -40 * math.log10(rows[0][0] / D_REF)
    return [e | {"dB_raw": e["dB"], "dB": e["dB"] + corr} for e in M.run(name, rows)]


def variants() -> list[tuple[str, str, C.Cup | None]]:
    out = [("RefMP", "RefMP", None), ("base", "base", BASE)]
    for p, vs in LEVELS.items():
        for v in vs:
            c = BASE.with_(**{p: v})
            if c != BASE:
                out.append((f"{p}={v:g}", label(p, v), c))
    return out


def main() -> None:
    OUT.mkdir(exist_ok=True)
    L = lengths()
    head, tail = M.bb_rows(L)
    refmp = head[: M.MP_ROWS]
    down = head[M.MP_ROWS :]
    fdet = M.f_detour()
    tail_rh = M.bell_right_hand(tail)
    total_bb = sum(r[2] for r in head + tail)
    print(f"Bb total {total_bb:.3f} mm, F detour {sum(r[2] for r in fdet):.3f} mm")

    res = {}
    for key, lab, c in variants():
        mp = C.mp_rows(c, refmp)
        name = "mp_" + key.replace("=", "_")
        entry = {"label": lab, "cup": None if c is None else c.__dict__ | {"abc": C.solve(c), "u_cup": bool(c.is_u), "tau": c.tau, "rim_D": 2 * C.fillet(c)[1], "x_tangent": C.fillet(c)[0]},
                 "v_cup": C.volume(mp, 0.0, V_END) / 1000, "v_mp": C.volume(mp) / 1000,
                 "d_in": mp[0][0], "Bb": run(name + "_Bb", mp + down + tail_rh), "F": run(name + "_F", mp + down + fdet + tail_rh)}
        res[key] = entry
        b6 = {e["n"]: e for e in entry["Bb"]}[6]
        f8 = {e["n"]: e for e in entry["F"]}[8]
        print(f"{key:12s} D_in {entry['d_in']:.2f} V(0-34.6) {entry['v_cup']:.3f} cm3, V(mp) {entry['v_mp']:.3f} cm3, Bb f' {b6['cents']:+.1f} {b6['dB']:.2f} dB, F f' {f8['cents']:+.1f} {f8['dB']:.2f} dB")

    out = {"d_ref": D_REF, "total_bb": total_bb, "f_detour": sum(r[2] for r in fdet), "base": BASE.__dict__, "levels": LEVELS, "results": res}
    (HERE / "result_sweep_cup.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    lines = [f"Bb total {total_bb:.3f} mm (with RefMP / base), F detour {out['f_detour']:.3f} mm; base cup {BASE}"]
    for horn in ("Bb", "F"):
        ns = range(2, 17 if horn == "F" else 13)
        lines.append(f"\n{horn} horn, right hand: dB (acoustic impedance, referred to input D {D_REF}) / cents (vs ET, a' 442)")
        lines.append(f"{'variant':12s} {'Vcup':>6s} " + " ".join(f"{n:>11d}" for n in ns))
        for key, e in res.items():
            a = {p["n"]: p for p in e[horn]}
            lines.append(f"{key:12s} {e['v_cup']:6.3f} " + " ".join(f"{a[n]['dB']:5.2f}/{a[n]['cents']:+5.1f}" for n in ns))
    text = "\n".join(lines)
    (HERE / "sweep_cup.txt").write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
