"""バックボアの形(log 型の s)を振り、model202611 の Bb 管・F 管の入力インピーダンスを計算する。カップは sweep_cup.BASE に固定。

バックボア(x = 34〜64、30 mm、⌀4.5 → 6.5)は吹込管と同じ log 型 D = d0 + (d1 − d0)·ln(1 + (e^s − 1)·u)/s(cup.backbore)。
s = 0 が単純なテーパー(sweep_cup の base と同じ)、s > 0 で中膨らみ。下流・長さ・dB のそろえ方は sweep_cup.py と同じ。

    uv run python impedance/mouthpiece/sweep_backbore.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cup as C  # noqa: E402
import sweep_cup as S  # noqa: E402

S_LEVELS = [0.0, 1.5, 3.0]  # バックボアの s。0 が単純なテーパー


def key_of(s: float) -> str:
    return "base" if s == 0 else f"s_bb={s:g}"


def main() -> None:
    ctx = S.setup()
    res = {}
    for s in S_LEVELS:
        c = S.BASE.with_(s_bb=s)
        h, xh = C.bulge(c)
        res[key_of(s)] = S.evaluate(ctx, key_of(s), f"s {s:g}", c) | {"s_bb": s, "h": h, "x_h": xh}
        print(f"   s {s:g}: h {h:.3f} mm at x {xh:.2f}, V(backbore) {res[key_of(s)]['v_bb']:.4f} cm3")

    out = {"d_ref": S.D_REF, "total_bb": ctx["total_bb"], "f_detour": ctx["f_detour"], "cup": S.BASE.__dict__, "s_levels": S_LEVELS, "results": res}
    (HERE / "result_sweep_backbore.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    lines = [f"Bb total {ctx['total_bb']:.3f} mm, F detour {ctx['f_detour']:.3f} mm; cup {S.BASE}; backbore x {C.X_BB}-{C.MP_LEN}, log type s"]
    lines += [f"{k}: h {e['h']:+.3f} mm at x {e['x_h']:.2f}, V(backbore) {e['v_bb']:.4f} cm3" for k, e in res.items()]
    lines += S.table(res, "v_bb")
    text = "\n".join(lines)
    (HERE / "sweep_backbore.txt").write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
