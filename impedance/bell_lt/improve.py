"""(1) 太さ × 右手の挿入深さで bb-bb' の幅を調べ、(2) 感度(survey.json)から bb' を上げる小さな径の修正を作って計算し直す。

修正は ⌀71(L=134)を変えない範囲(リムから 250 mm 以上)のベル・1番管、または吹込管に入れる。先に survey.py を回す。

    uv run python impedance/bell_lt/improve.py
"""

import json
from concurrent.futures import ThreadPoolExecutor

import matplotlib
import numpy as np
from scipy.optimize import lsq_linear

import lt as T
from survey import line

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

SG, E0 = 30.0, 0.02
S = json.loads((T.HERE / "survey.json").read_text())
SENS = np.array(S["sens"])
P = S["p"]


def solve(mask, bound, gain):
    """bb'(第8)だけを f' に対して gain セント上げ、ほかの倍音の f' との差を保つ径の修正(±bound の範囲)。"""
    a = SENS[mask][:, 1:].T  # 倍音 × 位置(+2 % あたりのセント)
    rel = a - a[5]
    w = {2: .5, 3: 1, 4: 2, 5: 1, 7: .3, 8: 2, 9: .7, 10: 1, 12: .5}
    m = np.array([rel[n - 1] * k for n, k in w.items()])
    y = np.array([gain * k if n == 8 else 0.0 for n, k in w.items()])
    reg = 0.6 * np.eye(m.shape[1])
    r = lsq_linear(np.vstack([m, reg]), np.append(y, np.zeros(len(reg))), bounds=(-bound / E0, bound / E0))
    return r.x * E0


def factor(pos, amp):
    return lambda z: 1 + np.sum(amp * np.exp(-((np.asarray(z, float)[..., None] - pos) / SG) ** 2 / 2), axis=-1)


def main():
    base = T.bell(p=P)
    out = {}
    ds = (66.6, 71.0, 73.04, 77.0, 82.0, 88.0)
    deps = (180.0, 200.0, 210.0, 220.0, 230.0)
    with ThreadPoolExecutor(4) as ex:
        g = list(ex.map(lambda a: T.cents(T.HEAD + T.tail_rows(T.bell(p=T.solve_p(a[0])), depth=a[1]))[0], [(d, q) for d in ds for q in deps]))
    print("4->8 [cents], columns: hand depth", deps)
    grid = [[float(c[7] - c[3]) for c in g[i * len(deps):(i + 1) * len(deps)]] for i in range(len(ds))]
    for d, r in zip(ds, grid):
        print(f"  D134={d:5.1f} " + " ".join(f"{v:+6.1f}" for v in r))
    out["grid"] = {"D": ds, "depth": deps, "oct48": grid}

    pos = SENS[:, 0]
    x = np.arange(0.0, T.L_END, 1.0)
    d0 = base(x)
    curves, cases = {}, {"LT71": T.tune(base)}
    # 吹込管の行(差し込みの先〜太い端)の位置はリムからの距離で表す
    head_len = sum(r[2] for r in T.HEAD)
    z_mp = [T.L_END + head_len - 64.0, T.L_END + head_len - 64.0 - 490.0]

    def head_mod(f):
        z, rows = T.L_END + head_len, []
        for a, b, r, c in T.HEAD:
            rows.append((a * float(f(z)), b * float(f(z - r)), r, c) if c == "mouthpipe" else (a, b, r, c))
            z -= r
        return rows

    for name, mask, bound, gain in (
        ("bell +8", (pos > 250) & (pos < 1400), 0.03, 10.0),
        ("bell +16", (pos > 250) & (pos < 1400), 0.05, 20.0),
        ("mouthpipe", (pos < z_mp[0] - 20) & (pos > z_mp[1] + 20), 0.04, 12.0),
    ):
        amp = solve(mask, bound, gain)
        f = factor(pos[mask], amp)
        if name.startswith("bell"):
            fn = lambda s, f=f: base(s) * f(s)  # noqa: E731
            d = fn(x)
            print(f"{name}: D134 {fn(np.array([134.0]))[0]:.3f}, monotone {bool(np.all(np.diff(d) < 0))}, change {(d / d0 - 1).min() * 100:+.1f}..{(d / d0 - 1).max() * 100:+.1f} %, {(d - d0).min():+.2f}..{(d - d0).max():+.2f} mm")
            print("   L: dD  " + "  ".join(f"{q}: {fn(np.array([q]))[0] - base(np.array([q]))[0]:+.2f}" for q in range(250, 1401, 50)))
            curves[name] = (d - d0).tolist()
            cases[name] = T.tune(fn)
        else:
            h = head_mod(f)
            m = [r for r in h if r[3] == "mouthpipe"]
            print(f"{name}: monotone {all(b >= a - 1e-9 for a, b, *_ in m)}, change {(f(np.arange(z_mp[1], z_mp[0])).min() - 1) * 100:+.1f}..{(f(np.arange(z_mp[1], z_mp[0])).max() - 1) * 100:+.1f} %")
            print("   from mouthpipe start: " + "  ".join(f"{q}: {(float(f(z_mp[0] - q)) - 1) * 100:+.1f}%" for q in range(0, 491, 35)))
            cases[name] = T.tune(base, head=h)
    for k, r in cases.items():
        print(line(k, *r))
    fb = {"LT71": base}
    for name in curves:
        dd = np.array(curves[name])
        fb[name] = lambda s, dd=dd: base(s) + np.interp(s, x, dd)
    for k, fn in fb.items():
        c, _ = T.f_side(fn, cases[k][0])
        print(f"F {k:10s} f' {c[7]:+.1f} | " + " ".join(f"{n}:{c[n - 1] - c[7]:+.1f}" for n in range(2, 13)))
        out.setdefault("F", {})[k] = c.tolist()
        for q in (200.0, 210.0):
            cb = T.cents(T.retune(T.HEAD, cases[k][0]) + T.tail_rows(fn, depth=q))[0]
            print(f"   depth {q:.0f}: 4->8 {cb[7] - cb[3]:+.1f}")
    out["cases"] = {k: {"dl": r[0], "cents": r[1].tolist(), "dB": r[2].tolist()} for k, r in cases.items()}
    out["dD"] = curves
    (T.HERE / "improve.json").write_text(json.dumps(out, indent=1))

    fig, ax = plt.subplots(3, 1, figsize=(9, 11))
    dv = [(float(k.split("=")[1].split()[0]), v["cents"][7] - v["cents"][3]) for k, v in S["cases"].items() if k.startswith("D134") and "(p)" in k]
    dv += [(71.0, S["cases"]["LT71 (p)"]["cents"][7] - S["cases"]["LT71 (p)"]["cents"][3]), (73.04, S["cases"]["bell03"]["cents"][7] - S["cases"]["bell03"]["cents"][3])]
    dv = np.array(sorted(dv))
    ax[0].plot(dv[:, 0], dv[:, 1], "o-")
    ax[0].axhline(0, color="k", lw=.6)
    ax[0].axvline(71, color="C3", lw=.8, ls="--")
    ax[0].set(xlabel="bore at 134 mm from the rim [mm]", ylabel="bb-bb' (4 to 8) [cents]", title="Octave width vs throat (bell03 family, p varied, hand 220 mm)")
    ax[1].plot(pos, SENS[:, 8] - SENS[:, 4])
    ax[1].axhline(0, color="k", lw=.6)
    ax[1].set(xlabel="distance from the bell rim [mm]", ylabel="change of bb-bb' [cents]", title="Effect of a local +2 % bore (sigma 30 mm)")
    for k, v in curves.items():
        ax[2].plot(x, v, label=k)
    ax[2].axhline(0, color="k", lw=.6)
    ax[2].legend()
    ax[2].set(xlabel="distance from the bell rim [mm]", ylabel="bore change [mm]", title="Bore corrections (71 mm at 134 mm kept)")
    fig.tight_layout()
    fig.savefig(T.HERE / "bell_lt.png", dpi=90)


if __name__ == "__main__":
    main()
