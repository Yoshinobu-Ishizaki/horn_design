"""log 型の吹込管の膨らみのパラメータ s を振り、ピークの高さ(dB)と音程を計算する。

吹込管: D = d0 + (d1 − d0) ln(1 + (e^s − 1) x/L)/s、d0 = 8.4 − 0.03·18 = 7.86、L = 450 で d1 = 12、その先 17.73 mm の ⌀12
(吹込管の区間の長さは 467.73 にそろえる)。s = 0 が直線のテーパー、s > 0 で上に凸(中膨らみ)、s < 0 で下に凸。
膨らみの大きさは、直線のテーパーからの径の差が最も大きくなる位置 x_h と、そこでの径の差 h で表す。

構成と条件は compare_peaks.py と同じ(bell03、右手補正あり、Bb 管と F 管。全長・dcyl・Fx は変えない)。

    uv run python impedance/mouthpipe/sweep_s.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import compare_peaks as C  # noqa: E402

S_LIST = [-1.0, -0.5, 0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0]
N_SHOW = 16


def mouthpipe(x, s):
    return C.D0_DESIGN + (C.D1 - C.D0_DESIGN) * C.phi_log(np.asarray(x, dtype=float) / C.L_DESIGN, s)


def bulge(s):
    """(h, x_h): 直線のテーパーからの径の差が最も大きくなる位置 x_h と、そこでの差 h(上に凸で正)。"""
    x = np.linspace(0.0, C.L_DESIGN, 45001)
    dv = mouthpipe(x, s) - (C.D0_DESIGN + (C.D1 - C.D0_DESIGN) * x / C.L_DESIGN)
    i = int(np.abs(dv).argmax())
    return float(dv[i]), float(x[i])


def main() -> None:
    C.OUT.mkdir(exist_ok=True)
    hr = C.I.read_refhorn()
    up = hr[: next(i for i, r in enumerate(hr) if C.I.UPSTREAM_END in r[3])]
    r = json.loads(C.RESULT.read_text())
    p, ang, q, a_, l0, lam, dcyl, fx = r["x"]
    bell, _ = C.R.rows_of(p, ang, q, r["xe"], [(a_, l0, lam / C.R.WIN, lam)])

    out = []
    for s in S_LIST:
        h, xh = bulge(s)
        mp = C.rows_from(lambda x, s=s: mouthpipe(x, s), C.L_DESIGN, f"mp log s={s:g}", cyl=C.LEN_MP - C.L_DESIGN)
        u = C.S.adjust_up(up[: C.I_MP0] + mp + up[C.I_MP1 :], dcyl)
        res = {}
        for key, extra in (("Bb", 0.0), ("F", fx)):
            rows = list(u) + ([(12.0, 12.0, extra, "F extra")] if extra else []) + bell
            f, db = C.peaks_db(C.I.build_rows(f"s{s:+.1f}_{key}", rows, C.OUT))
            res[key] = [{"n": n, "note": nm, "f": float(fr), "cents": float(ct), "dB": float(db[n - 1])}
                        for n, nm, fr, ct in C.I.cents_vs_series(f, key)]
        out.append({"s": s, "h": h, "x_h": xh, "d150": float(mouthpipe(C.L2, s)), "peaks": res})
        print(f"s {s:+.1f}  h {h:+.3f} mm at x {xh:.1f}  D(150) {float(mouthpipe(C.L2, s)):.3f}")
    (HERE / "result_sweep_s.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    lines = []
    for key in ("Bb", "F"):
        for item, fmt in (("dB", "{:7.2f}"), ("cents", "{:+7.1f}")):
            lines.append(f"\n{key} horn, right hand: peak {item}")
            lines.append(" s      " + " ".join(f"{e['s']:+7.1f}" for e in out))
            lines.append(" h      " + " ".join(f"{e['h']:+7.3f}" for e in out))
            lines.append(" x_h    " + " ".join(f"{e['x_h']:7.1f}" for e in out))
            for n in range(1, N_SHOW + 1):
                vals = [next(z for z in e["peaks"][key] if z["n"] == n) for e in out]
                lines.append(f"{n:2d} {vals[0]['note']:5s}" + " ".join(fmt.format(v[item]) for v in vals))
    text = "\n".join(lines)
    print(text)
    (HERE / "sweep_s.txt").write_text(text.lstrip() + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
