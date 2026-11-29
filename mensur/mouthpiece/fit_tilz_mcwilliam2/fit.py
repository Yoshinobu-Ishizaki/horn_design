"""マウスピース tilz_mcwilliam2 の内面の点列(mensur/mouthpiece/tilz_mcwilliam2/)に、
impedance/mouthpiece/cup.py のカップ関数とバックボアの log 型を当てはめる。

点列: 4 断面 section1_xplus・section2_zminus・section3_xminus・section4_zplus.csv(列 part, x, y, z。mm)。
y が軸の方向、x・z が径の方向。断面 1〜4 はそれぞれ +x・−z・−x・+z の側。
- part = cup: 各 131 点。スロート(y 31)→ カップ → リムの頂 → リムの外側の順。
  リムの頂(y が最小の点)までを内面とし、x = y − y(リムの頂)を端面からの距離にする。
- part = backbore: 各 65 点、y 44.5〜65.7。y 31〜44.5 は点がない。
径は向かい合う 2 断面(1 と 3、2 と 4)の半径の和(同じ x に補間)。軸の中心のずれが消える。

当てはめ:
1. カップ(x 0〜X_CUP_FIT): cup.mp_rows の形(リムの円弧 + カップ関数 + スロートの円筒)の Lc, Rc, Rt, ang0, β, R を最小二乗で。
   リムの頂までの各点列から外れ値(前後 7 点の中央値から OUTLIER を超えて離れる点)を除く。Lc は外側の 1 次元の探索で決める。
2. バックボア(y 44.5〜65.6): log 型 D = d0 + (d1 − d0)·ln(1 + (e^s − 1)·u)/s。
   (a) 点のある範囲の両端で u = 0〜1、d0, d1, s を自由に。
   (b) d0 = スロートの径(1 の 2·Rt)に固定し、始まりの位置 y0、d1, s を自由に(点のない範囲で、どこからバックボアが始まるかの見積もり)。

    uv run python mensur/mouthpiece/fit_tilz_mcwilliam2/fit.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from scipy.ndimage import median_filter  # noqa: E402
from scipy.optimize import least_squares, minimize_scalar  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
DATA = ROOT / "mensur/mouthpiece/tilz_mcwilliam2"
sys.path.insert(0, str(ROOT / "impedance/mouthpiece"))
import cup as C  # noqa: E402

X_CUP_FIT = 30.0  # カップの当てはめの範囲(端面から)
BB_TRIM = 0.1  # バックボアの点列の終わり(端の角)を除く幅
OUTLIER = 0.1  # 外れ値: 半径が前後 7 点の中央値から離れる量 (mm)


SECTIONS = {1: "section1_xplus.csv", 2: "section2_zminus.csv", 3: "section3_xminus.csv", 4: "section4_zplus.csv"}


def load(i: int, part: str) -> np.ndarray:
    """断面 i の part(cup / backbore)の点 (x, y, z)。ファイルの順のまま。"""
    with open(DATA / SECTIONS[i], encoding="utf-8") as f:
        rows = [ln.split(",") for ln in f.read().splitlines()[1:]]
    return np.array([[float(v) for v in r[1:4]] for r in rows if r[0] == part])


def cup_inner(a: np.ndarray):
    """(x, r, y_crown, 外れ値の x, r): リムの頂までの内面の点(x の小さい順)。外れ値は除く。"""
    k = int(np.argmin(a[:, 1]))
    p = a[: k + 1]
    y0 = float(a[k, 1])
    x, r = p[:, 1] - y0, np.hypot(p[:, 0], p[:, 2])
    i = np.argsort(x)
    x, r = x[i], r[i]
    ok = np.abs(r - median_filter(r, 7, mode="nearest")) <= OUTLIER
    return x[ok], r[ok], y0, x[~ok], r[~ok]


def pair_diameter(x1, r1, x2, r2, x_eval):
    return np.interp(x_eval, x1, r1) + np.interp(x_eval, x2, r2)


def measured_cup():
    pts = {i: cup_inner(load(i, "cup")) for i in SECTIONS}
    xe = np.arange(0.0, X_CUP_FIT + 1e-9, 0.1)
    d13 = pair_diameter(*pts[1][:2], *pts[3][:2], xe)
    d24 = pair_diameter(*pts[2][:2], *pts[4][:2], xe)
    return xe, d13, d24, {i: v[2] for i, v in pts.items()}, pts


def measured_backbore():
    pts = {}
    for i in SECTIONS:
        a = load(i, "backbore")
        y, r = a[:, 1], np.hypot(a[:, 0], a[:, 2])
        j = np.argsort(y)
        pts[i] = (y[j], r[j])
    lo = max(p[0][0] for p in pts.values())
    hi = min(p[0][-1] for p in pts.values()) - BB_TRIM
    ye = np.arange(np.ceil(lo * 10) / 10, hi, 0.1)
    d13 = pair_diameter(*pts[1], *pts[3], ye)
    d24 = pair_diameter(*pts[2], *pts[4], ye)
    return ye, d13, d24, pts


def model_cup(p, x):
    c = C.Cup(Lc=p[0], Rc=p[1], Rt=p[2], ang0=p[3], beta=p[4], R=p[5])
    xm, dm = C.profile_xy(C.mp_rows(c))
    return np.interp(x, xm, dm), c


def logtype(u, d0, d1, s):
    w = u if abs(s) < 1e-9 else np.log1p(np.expm1(s) * u) / s
    return d0 + (d1 - d0) * w


def main() -> None:
    xe, c13, c24, crowns, cpts = measured_cup()
    dmean = (c13 + c24) / 2

    def res(p):
        try:
            return model_cup(p, xe)[0] - dmean
        except ValueError:
            return np.full(xe.size, 10.0)

    def inner(lc):  # Lc を決めて残りを最小二乗(Lc はスロートの角の位置で、微分が効きにくいので外側で 1 次元に探す)
        best = None
        for p0 in ([8.6, 2.08, -8, 0.6, 1.6], [8.4, 2.08, -15, 0.45, 2.0], [8.8, 2.08, -4, 0.75, 1.2]):
            r = least_squares(lambda q: res([lc, *q]), p0, bounds=([7.0, 1.5, -60, 0.05, 0.2], [10.5, 3.0, -0.1, 0.95, 5.0]))
            if best is None or r.cost < best.cost:
                best = r
        return best

    opt = minimize_scalar(lambda lc: inner(lc).cost, bounds=(20.0, 28.0), method="bounded", options={"xatol": 1e-3})
    pc = np.array([opt.x, *inner(opt.x).x])
    dfit, cfit = model_cup(pc, xe)
    e = dfit - dmean
    xt, yc = C.fillet(cfit)
    cup = {"Lc": pc[0], "Dc": 2 * pc[1], "Dt": 2 * pc[2], "ang0": pc[3], "beta": pc[4], "R": pc[5], "rim_D": 2 * yc, "x_tangent": xt,
           "u_cup": bool(cfit.is_u), "rms": float(np.sqrt(np.mean(e**2))), "max": float(np.max(np.abs(e))), "x_max": float(xe[np.argmax(np.abs(e))]),
           "d13_minus_d24_rms": float(np.sqrt(np.mean((c13 - c24) ** 2))), "y_crown": crowns,
           "outliers": {k: [[float(a), float(b)] for a, b in zip(v[3], v[4])] for k, v in cpts.items()}}
    print("cup:", {k: (round(v, 4) if isinstance(v, float) else v) for k, v in cup.items()})

    ye, d13, d24, bpts = measured_backbore()
    dbb = (d13 + d24) / 2
    u = (ye - ye[0]) / (ye[-1] - ye[0])
    ra = least_squares(lambda q: logtype(u, *q) - dbb, [dbb[0], dbb[-1], 0.5])
    lin = np.polyfit(ye, dbb, 1)
    dt = 2 * pc[2]
    y_end = ye[-1]

    def res_b(q):
        y0, d1, s = q
        return logtype((ye - y0) / (y_end - y0), dt, d1, s) - dbb

    rb = least_squares(res_b, [35.0, dbb[-1], 0.0], bounds=([crowns[1] + pc[0], 5.0, -5], [ye[0] - 0.5, 9.0, 5]))
    bb = {"range_y": [float(ye[0]), float(ye[-1])], "d13_minus_d24_rms": float(np.sqrt(np.mean((d13 - d24) ** 2))),
          "a": {"d0": ra.x[0], "d1": ra.x[1], "s": ra.x[2], "rms": float(np.sqrt(np.mean(ra.fun**2))), "max": float(np.max(np.abs(ra.fun)))},
          "linear": {"slope": lin[0], "D_at_start": float(np.polyval(lin, ye[0])), "D_at_end": float(np.polyval(lin, ye[-1])),
                     "rms": float(np.sqrt(np.mean((np.polyval(lin, ye) - dbb) ** 2)))},
          "b": {"d0_fixed": dt, "y0": rb.x[0], "x0_from_rim": rb.x[0] - float(np.mean(list(crowns.values()))), "d1": rb.x[1], "s": rb.x[2],
                "rms": float(np.sqrt(np.mean(rb.fun**2))), "max": float(np.max(np.abs(rb.fun)))}}
    print("backbore:", json.dumps(bb, indent=1))
    (HERE / "fit_result.json").write_text(json.dumps({"cup": cup, "backbore": bb}, ensure_ascii=False, indent=1), encoding="utf-8")

    # 図
    fig, ax = plt.subplots(2, 2, figsize=(13, 8))
    y_c = float(np.mean(list(crowns.values())))
    for k, v in cpts.items():
        ax[0, 0].plot(v[0], 2 * v[1], ".", ms=2, color="0.6")
        ax[0, 0].plot(v[3], 2 * v[4], "x", ms=4, color="0.4")
    ax[0, 0].plot(xe, dmean, color="0.2", lw=1.0, label="measured (mean of 2 pairs)")
    ax[0, 0].plot(xe, dfit, color="#2f6fb0", lw=1.6,
                  label=f"fit: Lc {pc[0]:.2f}, Dc {2 * pc[1]:.2f}, Dt {2 * pc[2]:.3f}, ang0 {pc[3]:.1f}, beta {pc[4]:.3f}, R {pc[5]:.2f}")
    ax[0, 0].set_title("cup (x from rim crown)")
    ax[0, 1].plot(xe, e, color="#2f6fb0", lw=1.4, label=f"fit - measured (rms {cup['rms']:.3f}, max {cup['max']:.3f})")
    ax[0, 1].plot(xe, c13 - c24, color="0.6", lw=1.0, label="pair 1-3 minus pair 2-4")
    ax[0, 1].set_title("cup: difference")
    for i, (y, r) in bpts.items():
        ax[1, 0].plot(y - y_c, 2 * r, ".", ms=2, color="0.6")
    ax[1, 0].plot(ye - y_c, dbb, color="0.2", lw=1.0, label="measured (mean of 2 pairs)")
    ax[1, 0].plot(ye - y_c, logtype(u, *ra.x), color="#2f6fb0", lw=1.6, label=f"(a) log: d0 {ra.x[0]:.3f}, d1 {ra.x[1]:.3f}, s {ra.x[2]:.2f}")
    yy = np.linspace(rb.x[0], y_end, 300)
    ax[1, 0].plot(yy - y_c, logtype((yy - rb.x[0]) / (y_end - rb.x[0]), dt, rb.x[1], rb.x[2]), color="#0b2f5c", lw=1.2, ls="--",
                  label=f"(b) log from Dt {dt:.3f}: start x {bb['b']['x0_from_rim']:.1f}, d1 {rb.x[1]:.3f}, s {rb.x[2]:.2f}")
    ax[1, 0].set_title("backbore (x from rim crown)")
    ax[1, 1].plot(ye - y_c, logtype(u, *ra.x) - dbb, color="#2f6fb0", lw=1.4, label=f"(a) rms {bb['a']['rms']:.4f}")
    ax[1, 1].plot(ye - y_c, rb.fun, color="#0b2f5c", lw=1.2, ls="--", label=f"(b) rms {bb['b']['rms']:.4f}")
    ax[1, 1].plot(ye - y_c, np.polyval(lin, ye) - dbb, color="0.5", lw=1.0, label=f"linear rms {bb['linear']['rms']:.4f}")
    ax[1, 1].plot(ye - y_c, d13 - d24, color="0.75", lw=1.0, label="pair 1-3 minus pair 2-4")
    ax[1, 1].set_title("backbore: difference")
    for a in ax.ravel():
        a.grid(True, lw=0.3)
        a.legend(fontsize=7)
        a.set_xlabel("x [mm]")
    ax[0, 0].set_ylabel("diameter [mm]")
    ax[1, 0].set_ylabel("diameter [mm]")
    ax[0, 1].set_ylabel("diameter difference [mm]")
    ax[1, 1].set_ylabel("diameter difference [mm]")
    fig.suptitle("tilz_mcwilliam2: cup function and log-type backbore fitted to the measured points")
    fig.tight_layout()
    fig.savefig(HERE / "fit.png", dpi=105)
    print("-> fit.png")


if __name__ == "__main__":
    main()
