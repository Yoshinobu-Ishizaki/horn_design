"""吹込管を log 型にしたときの入力インピーダンスのピーク(高さ dB と音程)を、RefHorn の吹込管と比べる。

構成は impedance/bell03/intonation.py と同じ(上流は refhornBb000.men の x=0〜1413、右手 220 mm、a' = 442 Hz、24 ℃、
ベルは bell03 の候補 c、⌀12 の円筒を dcyl だけ縮め、F 管は延長管 Fx を足す)。そのうち吹込管の区間
(上流の行 41〜134、x = 64〜531.73、長さ 467.73)だけを差し替える。マウスピース RefMP(x = 0〜64)とその先は変えない。
吹込管はどれも長さ 467.73 にそろえる(Bb 管の全長、dcyl、Fx は変えない)。

吹込管の形(x は吹込管の入口 = マウスピースの出口からの長さ):
- ref: RefHorn の吹込管(基準)
- logfit: log 型を RefHorn の吹込管の両端(⌀8.021、467.73 で ⌀12)と x = L2 の径に合わせたもの(形の違いだけを見る)
- split_entry・split_rest: logfit と ref の差を x < L2 と x ≥ L2 に分け、片方だけを ref に足したもの(どこの差が効くかを見る)
- log_*: 設計の条件 d0 = 8.4 − 0.03·18 = 7.86、L = 450 で ⌀12、その先 17.73 mm の ⌀12 の円筒。
  形のパラメータ s を、x = L2 の径 d2 で決める(d2 の一覧 D2_LIST。直線は d2 = d0 + (12 − d0)·L2/L)
- pow_*: make_mouthpipe.py の 3 パラメータの冪型 D = a (x + b)^p を、log_* と同じ 3 点に合わせたもの

    uv run python impedance/mouthpipe/compare_peaks.py
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "impedance/bell02"))
import refine_perturb as R  # noqa: E402
import scan_length as S  # noqa: E402

I = S.I  # noqa: E741
RESULT = ROOT / "impedance/bell03/result_c.json"
OUT = HERE / "out"  # 計算の生成物(.men・.imp・.res)

I_MP0, I_MP1 = 41, 135  # 上流の行のうち吹込管の区間 [I_MP0, I_MP1)
X_MP0, LEN_MP = 64.0, 467.73  # 吹込管の入口の位置と長さ (mm)
D0_DESIGN = 8.4 - 0.03 * 18.0  # 設計の d0(シャンクの入口 8.4、差込 18、テーパー率 0.03)
L_DESIGN, D1 = 450.0, 12.0
L2 = 150.0
D2_LIST = [None, 9.4, 9.6, 9.8, 10.0]  # None は直線(s = 0)
STEP = 2.0  # 吹込管の区間の刻み (mm)
N_SHOW = 16


def phi_log(u, s):
    u = np.asarray(u, dtype=float)
    return u if abs(s) < 1e-12 else np.log1p(np.expm1(s) * u) / s


def fit_s(d0, d1, length, x2, d2):
    """log 型 D = d0 + (d1 − d0) φ(x/length) が D(x2) = d2 を通る s。"""
    r = (d2 - d0) / (d1 - d0)
    return brentq(lambda s: float(phi_log(x2 / length, s)) - r, -50.0, 50.0, xtol=1e-14)


def fit_pow3(d0, d1, length, x2, d2):
    """D = a (x + b)^p が D(0) = d0、D(length) = d1、D(x2) = d2 を通る (a, b, p)(make_mouthpipe.py の solve3)。"""
    q = math.log(d2 / d0) / math.log(d1 / d0)
    if not x2 / length < q < 1:
        raise ValueError(f"解がない: q = {q:.6f}")
    b = brentq(lambda b: math.log1p(x2 / b) / math.log1p(length / b) - q, 1e-9, 1e12, xtol=1e-12)
    p = math.log(d1 / d0) / math.log1p(length / b)
    return d0 / b**p, b, p


def rows_from(fn, length, label, cyl=0.0):
    """径の関数 fn(x)(0〜length)を刻み STEP の円錐の行に。cyl > 0 なら ⌀12 の円筒を足す。"""
    xs = np.append(np.arange(0.0, length, STEP), length)
    d = fn(xs)
    rows = [(float(d[i]), float(d[i + 1]), float(xs[i + 1] - xs[i]), label) for i in range(len(xs) - 1)]
    if cyl > 0:
        rows.append((D1, D1, cyl, label))
    return rows


def ref_diameter(mp_rows):
    """RefHorn の吹込管の径(x は吹込管の入口から)。行の両端の径を直線でつなぐ。"""
    xs, ds, x = [], [], 0.0
    for df, db, r, _ in mp_rows:
        xs += [x, x + r]
        ds += [df, db]
        x += r
    xs, ds = np.array(xs), np.array(ds)
    return lambda xq: np.interp(xq, xs, ds)


def peaks_db(men_rh: Path):
    """calcimp → imppeak。(周波数, dB) の配列(低い順)。"""
    imp = men_rh.with_suffix(".imp")
    I.run("calcimp", "-m", str(I.MAXF), "-s", str(I.STEP), "-o", str(imp), str(men_rh))
    res = men_rh.with_suffix(".res")
    I.run("imppeak", "-o", str(res), str(imp))
    f, db = [], []
    for line in res.read_text().splitlines()[2:]:
        c = line.split(",")
        if len(c) >= 6:
            f.append(float(c[3]))
            db.append(float(c[5]))
    return np.array(f), np.array(db)


def main() -> None:
    OUT.mkdir(exist_ok=True)
    hr = I.read_refhorn()
    i_up = next(i for i, r in enumerate(hr) if I.UPSTREAM_END in r[3])
    up = hr[:i_up]
    x_at = np.concatenate([[0.0], np.cumsum([r[2] for r in up])])
    assert abs(x_at[I_MP0] - X_MP0) < 1e-6 and abs(x_at[I_MP1] - X_MP0 - LEN_MP) < 1e-6, "吹込管の区間の位置が違う"
    mp_ref = up[I_MP0:I_MP1]
    d_ref = ref_diameter(mp_ref)

    r = json.loads(RESULT.read_text())
    p, ang, q, a_, l0, lam, dcyl, fx = r["x"]
    bell, _ = R.rows_of(p, ang, q, r["xe"], [(a_, l0, lam / R.WIN, lam)])

    variants = {"ref": (mp_ref, "RefHorn の吹込管")}
    d0r, d1r = mp_ref[0][0], 12.0
    s_r = fit_s(d0r, d1r, LEN_MP, L2, float(d_ref(L2)))
    variants["logfit"] = (rows_from(lambda x: d0r + (d1r - d0r) * phi_log(x / LEN_MP, s_r), LEN_MP, "mp logfit"),
                          f"log 型、RefHorn の吹込管の 3 点(⌀{d0r:.3f}、x {L2:g} で ⌀{float(d_ref(L2)):.3f}、{LEN_MP:g} で ⌀12)、s = {s_r:.4f}")
    # logfit と ref の差を x < L2(入口側)と x ≥ L2 に分け、片方だけを ref に足す(差は x = 0 と L2 で 0 なので径はつながる)
    def logfit_d(x):
        return d0r + (d1r - d0r) * phi_log(x / LEN_MP, s_r)

    variants["split_entry"] = (rows_from(lambda x: d_ref(x) + np.where(x < L2, logfit_d(x) - d_ref(x), 0.0), LEN_MP, "mp split_entry"),
                               f"ref に logfit との差の x < {L2:g} の部分だけを足したもの(入口側だけ log 型)")
    variants["split_rest"] = (rows_from(lambda x: d_ref(x) + np.where(x >= L2, logfit_d(x) - d_ref(x), 0.0), LEN_MP, "mp split_rest"),
                              f"ref に logfit との差の x ≥ {L2:g} の部分だけを足したもの(太い側だけ log 型)")
    lin2 = D0_DESIGN + (D1 - D0_DESIGN) * L2 / L_DESIGN
    for d2 in D2_LIST:
        d2v = lin2 if d2 is None else d2
        s = 0.0 if d2 is None else fit_s(D0_DESIGN, D1, L_DESIGN, L2, d2v)
        tag = f"log_{d2v:.2f}"
        variants[tag] = (rows_from(lambda x, s=s: D0_DESIGN + (D1 - D0_DESIGN) * phi_log(x / L_DESIGN, s), L_DESIGN, "mp " + tag,
                                   cyl=LEN_MP - L_DESIGN),
                         f"log 型、設計の条件、d2 = {d2v:.3f}、s = {s:.4f}")
        if d2 is not None:
            try:
                pa, pb, pp = fit_pow3(D0_DESIGN, D1, L_DESIGN, L2, d2v)
            except ValueError:
                continue
            variants[f"pow_{d2v:.2f}"] = (rows_from(lambda x, pa=pa, pb=pb, pp=pp: pa * (x + pb) ** pp, L_DESIGN, f"mp pow_{d2v:.2f}",
                                                    cyl=LEN_MP - L_DESIGN),
                                          f"冪型(3 パラメータ)、設計の条件、d2 = {d2v:.3f}、p = {pp:.4f}")

    results = {}
    for tag, (mp, desc) in variants.items():
        u = S.adjust_up(up[:I_MP0] + mp + up[I_MP1:], dcyl)
        res = {}
        for key, extra in (("Bb", 0.0), ("F", fx)):
            rows = list(u) + ([(12.0, 12.0, extra, "F extra")] if extra else []) + bell
            men = I.build_rows(f"{tag}_{key}", rows, OUT)
            f, db = peaks_db(men)
            c = I.cents_vs_series(f, key)
            res[key] = [{"n": n, "note": nm, "f": float(fr), "cents": float(ct), "dB": float(db[n - 1])} for n, nm, fr, ct in c]
        dmax = max(abs(df - float(d_ref(x))) for df, x in zip(
            [r_[0] for r_ in mp], np.concatenate([[0.0], np.cumsum([r_[2] for r_ in mp])])[:-1]))
        results[tag] = {"desc": desc, "max_dD_vs_ref": dmax, "peaks": res}
        b6 = next(e for e in res["Bb"] if e["n"] == 6)
        f8 = next(e for e in res["F"] if e["n"] == 8)
        print(f"{tag:12s} Bb f' {b6['cents']:+6.1f} F f' {f8['cents']:+6.1f} | max |dD| vs ref {dmax:.3f} | {desc}")
    (HERE / "result_peaks.json").write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")

    lines = []
    for key in ("Bb", "F"):
        ref = {e["n"]: e for e in results["ref"]["peaks"][key]}
        tags = [t for t in results if t != "ref"]
        lines.append(f"\n{key} horn: peak height dB (ref) and difference from ref (dB)")
        lines.append(" n  note   ref dB | " + " ".join(f"{t:>10s}" for t in tags))
        for n in range(1, N_SHOW + 1):
            row = f"{n:2d}  {ref[n]['note']:5s} {ref[n]['dB']:6.2f} | "
            for t in tags:
                e = {x["n"]: x for x in results[t]["peaks"][key]}
                row += f"{e[n]['dB'] - ref[n]['dB']:+10.2f} "
            lines.append(row)
        lines.append(f"\n{key} horn: cents (ref) and difference from ref (cents)")
        lines.append(" n  note    ref c | " + " ".join(f"{t:>10s}" for t in tags))
        for n in range(1, N_SHOW + 1):
            row = f"{n:2d}  {ref[n]['note']:5s} {ref[n]['cents']:+6.1f} | "
            for t in tags:
                e = {x["n"]: x for x in results[t]["peaks"][key]}
                row += f"{e[n]['cents'] - ref[n]['cents']:+10.1f} "
            lines.append(row)
    text = "\n".join(lines)
    print(text)
    (HERE / "peaks.txt").write_text(text.lstrip() + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
