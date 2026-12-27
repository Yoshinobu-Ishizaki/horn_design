"""D(134) = 71 と D(184) = 55.5 の 2 点を通るパラメータを求め、音程を計算する。

p のほかに 1 つ自由にする: (A) 開き角 ANG、(B) 1 次の項 Q。ほかは bell03 のまま。

    uv run python impedance/bell_lt/two_point.py
"""

import json
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy.optimize import brentq

import lt as T
from survey import line

L2, D2 = 184.0, 55.5
XS = [20, 50, 80, 100, 134, 184, 220, 250, 300, 400, 531, 700, 840, 1000, 1200]


def solve(name, grid):
    """name(ang か q)を grid で走査し、各点で p を D(134) = 71 に合わせ、D(184) = 55.5 になる解をすべて返す。"""
    def g(v):
        return float(T.BM.diameter(L2, p=T.solve_p(**{name: v}), **{name: v})) - D2

    val = []
    for v in grid:
        try:
            val.append(g(v))
        except ValueError:
            val.append(np.nan)
    sol = [brentq(g, grid[i], grid[i + 1], xtol=1e-13) for i in range(len(grid) - 1) if val[i] * val[i + 1] < 0]
    if not sol:
        print(name, "no solution; D184 - 55.5 =", np.round(val, 2))
    return [{name: v, "p": T.solve_p(**{name: v})} for v in sol]


def main():
    cases = {"bell03": {}, "p only": {"p": T.solve_p()}}
    for name, grid in (("ang", np.linspace(-80, -62, 37)), ("q", np.linspace(-0.03, 0.02, 41))):
        for i, k in enumerate(solve(name, grid)):
            cases[f"p + {name}" + (f" #{i + 1}" if i else "")] = k
    x = np.arange(0.0, T.BM.X_END + 0.5, 1.0)
    print("L", XS)
    for n, k in cases.items():
        d = T.BM.diameter(x, **k)
        a, b, c = T.BM.coefficients(**k)
        print(f"{n}: {k} a={a:.8g} b={b:.6f} c={c:.6f} monotone={bool(np.all(np.diff(d) < 0))} min={d.min():.2f}\n   ", [round(float(T.BM.diameter(q, **k)), 2) for q in XS])

    def one(k):
        fn = T.bell(**k)
        r = T.tune(fn)
        h = [T.cents(T.retune(T.HEAD, r[0]) + T.tail_rows(fn, depth=q))[0] for q in (200.0, 210.0)]
        return r, [float(c[7] - c[3]) for c in h], T.f_side(fn, r[0])[0]

    out = {}
    with ThreadPoolExecutor(4) as ex:
        for (n, k), (r, h, f) in zip(cases.items(), ex.map(one, cases.values())):
            print(line(n, *r))
            print(f"    4-8 at hand 200/210: {h[0]:+.1f} {h[1]:+.1f} | F f' {f[7]:+.1f} " + " ".join(f"{i}:{f[i - 1] - f[7]:+.1f}" for i in range(2, 13)))
            out[n] = {"params": k, "dl": r[0], "cents": r[1].tolist(), "oct48_hand200_210": h, "F": f.tolist()}
    (T.HERE / "two_point.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
