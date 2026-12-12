"""吹込管の膨らみによる音程の変化を、断面積の摂動(レイリー商)で見積もり、入力インピーダンスの計算(sweep.py)と比べる。

Webster 方程式 (S p')' + k² S p = 0 のレイリー商 k² = ∫S p'² / ∫S p² から、断面積の変化 δS による 1 次の変化は

    δk/k = ∫ δS (p'² − k² p²) dx / (2 k² ∫ S p² dx)

(p'² が大きい = 粒子速度の腹で太くすると上がり、p² が大きい = 音圧の腹で太くすると下がる)。
定在波 p(x) は、比べる相手(直線のテーパーの吹込管)の管で、マウスピースのリムを閉じた端(p' = 0)として、
計算で得たピークの周波数で Webster 方程式を積分して求める(損失なし。放射の影響は周波数にだけ入る)。

    uv run python impedance/profile_function/perturb.py
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sweep as W  # noqa: E402

MI = W.MI
C_SOUND = 345.8e3  # 24 ℃ [mm/s]
DX = 0.25  # 積分の刻み [mm]
CENTS = 1200 / math.log(2)


def d_of_rows(rows):
    """行(前の径, 後の径, 長さ)から、入口(マウスピースのリム)からの長さ x → 径 D の関数。"""
    xs, ds, x = [0.0], [rows[0][0]], 0.0
    for df, db, r, _ in rows:
        if r <= 0:
            continue
        xs += [x + 1e-9, x + r]
        ds += [df, db]
        x += r
    xs, ds = np.array(xs), np.array(ds)
    return (lambda q: np.interp(q, xs, ds)), x


def mode(dfun, total, f):
    """閉じた入口から Webster 方程式を積分した定在波 (x, p, p')(p(0) = 1)。"""
    k = 2 * math.pi * f / C_SOUND
    x = np.arange(0.0, total, DX)
    S = math.pi / 4 * dfun(x) ** 2
    p, q = np.empty_like(x), np.empty_like(x)  # q = S p'
    p[0], q[0] = 1.0, 0.0

    def rhs(i_s, pv, qv):
        return qv / i_s[0], -k * k * i_s[1] * pv

    for i in range(len(x) - 1):
        s0, s1 = S[i], S[i + 1]
        sm = 0.5 * (s0 + s1)
        a1, b1 = rhs((s0, s0), p[i], q[i])
        a2, b2 = rhs((sm, sm), p[i] + 0.5 * DX * a1, q[i] + 0.5 * DX * b1)
        a3, b3 = rhs((sm, sm), p[i] + 0.5 * DX * a2, q[i] + 0.5 * DX * b2)
        a4, b4 = rhs((s1, s1), p[i] + DX * a3, q[i] + DX * b3)
        p[i + 1] = p[i] + DX / 6 * (a1 + 2 * a2 + 2 * a3 + a4)
        q[i + 1] = q[i] + DX / 6 * (b1 + 2 * b2 + 2 * b3 + b4)
    return x, p, q / S, S, k


def main() -> None:
    res = json.loads(W.RESULT.read_text())
    L = MI.lengths()
    head0, tail0 = W.rows(L, W.MP_BASE, W.BELL_BASE)  # 比べる相手: 直線のテーパー
    tail_rh = MI.bell_right_hand(tail0)
    d_lin, total = d_of_rows(head0 + tail_rh)
    lin = next(c for c in res["cases"] if c["group"] == "a" and c["spec"]["Lam"] == 0.0)
    f_lin = {z["n"]: z["f"] for z in lin["peaks"]["Bb"]}
    ns = list(range(2, 17))
    modes = {n: mode(d_lin, total, f_lin[n]) for n in ns}
    x_mp0 = sum(r[2] for r in head0 if r[3] not in ("mouthpipe",) and head0.index(r) < next(i for i, rr in enumerate(head0) if rr[3] == "mouthpipe"))

    targets = [c for c in res["cases"] if c["part"] == "mp" and c["spec"]["Lam"] > 0 and c["group"] in ("a", "b")]
    out = {"x_mouthpipe_start": x_mp0, "n": ns, "cases": [], "sens": {}}
    for n in (2, 4, 6, 8, 10, 12):
        x, p, dp, S, k = modes[n]
        g = S * (dp**2 - k * k * p**2) / (2 * k * k * np.trapezoid(S * p * p, x)) * CENTS  # 相対変化 δS/S = 1 を 1 mm にわたって与えたときのセント
        out["sens"][n] = {"x": x[::40].tolist(), "g": g[::40].tolist()}
    for c in targets:
        spec = {"p": math.inf if c["spec"]["p"] is None else c["spec"]["p"], "Lam": c["spec"]["Lam"]}
        h1, _ = W.rows(L, spec, W.BELL_BASE)
        d1, _ = d_of_rows(h1 + tail_rh)
        pred = {}
        for n in ns:
            x, p, dp, S, k = modes[n]
            dS = math.pi / 4 * (d1(x) ** 2 - d_lin(x) ** 2)
            dk = np.trapezoid(dS * (dp**2 - k * k * p**2), x) / (2 * k * k * np.trapezoid(S * p * p, x))
            pred[n] = CENTS * dk
        calc = {z["n"]: z["cents"] - next(w for w in lin["peaks"]["Bb"] if w["n"] == z["n"])["cents"] for z in c["peaks"]["Bb"]}
        out["cases"].append({"group": c["group"], "label": c["label"], "p": c["spec"]["p"], "Lam": c["spec"]["Lam"],
                             "pred": [pred[n] for n in ns], "calc": [calc[n] for n in ns]})
        print(f"{c['group']} {c['label']:10s} Λ {c['spec']['Lam']:.2f}  pred " + " ".join(f"{pred[n]:+5.1f}" for n in ns))
        print(f"{'':20s}  calc " + " ".join(f"{calc[n]:+5.1f}" for n in ns))
    (HERE / "result_perturb.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"mouthpipe starts at x = {x_mp0:.1f} mm from the mouthpiece rim")


if __name__ == "__main__":
    main()
