"""φ の族の形の特徴量の表と、doc/profile_function の図を作る(インピーダンスは sweep.py の result_sweep.json を読む)。

    uv run python impedance/profile_function/analysis.py

出力: result_shapes.json(形の表)、tables.json(文書の表に使う整形済みの値)、doc/profile_function/fig/*.png
"""

from __future__ import annotations

import json
import re
import math
import sys
from pathlib import Path

import matplotlib
import matplotlib.text

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import families as F  # noqa: E402

FIG = ROOT / "doc/profile_function/fig"
P_BELL = 1.5869990410476502
LAM_BELL = 7.638596
LAM_MP = 1.75
C2 = math.sqrt(3) / 216  # max|φ_p − φ_∞| ≈ C2 Λ²/|p+1|(2 次の近似)

PS = [-0.5, 0.0, 1.0, 2.0, 4.0, F.INF, -4.0, -2.0]  # 図と表に出す p
COL = {-0.5: "#7b3294", 0.0: "#1f77b4", 1.0: "#2ca02c", P_BELL: "#bcbd22", 2.0: "#bcbd22", 4.0: "#ff7f0e", F.INF: "#d62728",
       -2.0: "#555555", -4.0: "#e377c2", 0.5: "#17becf", 2.5: "#8c564b", None: "#d62728"}
plt.rcParams.update({"font.family": "IPAexGothic", "font.size": 9, "axes.grid": True, "grid.linewidth": 0.3})


FIG_EN = ROOT / "doc/profile_function/fig_en"  # 英語版の文書の図(文字だけ置き換える)
EN = [  # 長いものから順に置き換える
    ("ピークの高さ [dB]", "peak height [dB]"), ("Δ ピークの高さ [dB]", "Δ peak height [dB]"),
    ("Δ(セント − f' のセント)", "Δ(cents − cents of f')"), ("平均律からのずれ [セント]", "deviation from equal temperament [cents]"),
    ("倍音(Bb 管)", "partial (Bb horn)"), ("x [mm](マウスピースの出口から)", "x [mm] (from the mouthpiece exit)"),
    ("x [mm](リムから)", "x [mm] (from the rim)"), ("D − 直線のテーパー [mm]", "D − linear taper [mm]"),
    ("直線のテーパー(基準)", "linear taper (reference)"), ("直線(Λ = 0)", "linear (Λ = 0)"), ("直線", "linear"),
    ("h をそろえる(0.945 mm)", "equal h (0.945 mm)"), ("h をそろえて p を変える", "p varied at equal h"),
    ("log 型で Λ を振る", "log type, Λ varied"), ("で p を変える", ": p varied"),
    ("(a) k = 10 で p を変える", "(a) p varied at k = 10"), ("をそろえて p → ∞", " fixed, p → ∞"),
    ("(c) 双曲線 p = 1: 漸近線(破線)と中心(点)", "(c) hyperbola p = 1: asymptotes (dashed) and center (dot)"),
    ("指数型 κ", "exponential κ"), ("指数型との差(破線: ", "difference from the exponential (dashed: "),
    ("膨らみ h と Λ", "bulge h and Λ"), ("(対数軸)", " (log axis)"), ("、点線は反対角線", ", dotted: anti-diagonal"),
    ("(a) 吹込管 log 型: 井戸の深さ", "(a) mouthpipe, log type: well depth"), ("(b) 吹込管", "(b) mouthpipe"),
    (": p による違い", ": effect of p"), ("(c) ベル", "(c) bell"), ("局所カットオフ", "local cutoff"),
    ("周波数換算 [Hz]", "as frequency [Hz]"), ("ベル(リムから 400 mm)", "bell (400 mm from the rim)"),
    ("ベル全体(対数軸)", "whole bell (log axis)"), ("(基準)", " (base)"), ("(リム ", " (rim "), ("°)", "°)"),
    ("x [mm](マウスピースのリムから)", "x [mm] (from the mouthpiece rim)"), ("感度 [セント/mm](δS/S = 1 を 1 mm)", "sensitivity [cents/mm] (δS/S = 1 over 1 mm)"),
    ("(a) 断面積を太くしたときの感度(灰色: 吹込管、破線: 膨らみの位置)", "(a) sensitivity to widening (gray: mouthpipe, dashed: bulge position)"), (" 倍音", " partial"),
    ("直線のテーパーとの音程の差 [セント]", "pitch difference from the linear taper [cents]"), ("(b) 計算(実線)と摂動の予測(破線)", "(b) computed (solid) and perturbation estimate (dashed)"),
    ("計算 [セント]", "computed [cents]"), ("摂動の予測 [セント]", "perturbation estimate [cents]"), ("(c) 全ケース・全倍音(色は Λ)", "(c) all cases and partials (color: Λ)"),
    ("第", "#"), ("(直線)", " (linear)"), ("(双曲線)", " (hyperbola)"), ("(冪型)", " (power)"), ("(log 型)", " (log)"),
]
JA = re.compile(r"[぀-ヿ一-鿿]")


def save(fig, name):
    """日本語の図を FIG に、文字を英語に置き換えた図を FIG_EN に保存する。"""
    fig.savefig(FIG / name, dpi=150)
    FIG_EN.mkdir(parents=True, exist_ok=True)
    left = set()
    for t in fig.findobj(matplotlib.text.Text):
        txt = t.get_text()
        if not JA.search(txt):
            continue
        for a, b in sorted(EN, key=lambda ab: -len(ab[0])):
            txt = txt.replace(a, b)
        t.set_text(txt)
        if JA.search(txt):
            left.add(txt)
    fig.savefig(FIG_EN / name, dpi=150)
    if left:
        print(f"untranslated in {name}: {sorted(left)}")


def sp(p, lam):
    return {"p": p, "Lam": lam}


def name(p):
    return F.label(sp(p, 1.0))


def pval(p):
    return F.INF if p is None else p


def pfmt(p):
    return "∞" if p is None or math.isinf(p) else f"{p:.4g}"


def phi_k(u, p, k):
    """φ_p(u; k) を k で直接与える(p = 0 は log 型、p = ∞ は k を κ とした指数型)。"""
    u = np.asarray(u, float)
    if math.isinf(p):
        return np.expm1(-k * u) / math.expm1(-k)
    if abs(p + 1.0) < 1e-12:
        return u.copy()
    return F.phi(u, {"p": p, "Lam": (p + 1.0) * math.log1p(k)})


def fig_types():
    """1.3 の図: (a) k をそろえて p を変える、(b) pk = κ をそろえて p → ∞(指数型への収束)、(c) 双曲線と漸近線。"""
    u = np.linspace(0, 1, 1001)
    fig, ax = plt.subplots(1, 3, figsize=(13, 4.2))
    k = 10.0
    cmt = plt.get_cmap("plasma")
    types = ((-1.0, "p = −1(直線)"), (-0.5, "p = −0.5(冪型)"), (1e-9, "p → 0(log 型)"), (0.5, "p = 0.5"),
             (1.0, "p = 1(双曲線)"), (2.0, "p = 2"), (4.0, "p = 4"))
    for i, (p, lab) in enumerate(types):
        ax[0].plot(u, phi_k(u, p, k), color=cmt(i / len(types)), label=lab)
    ax[0].set_title(f"(a) k = {k:g} で p を変える")
    kap = 3.0
    cm = plt.get_cmap("viridis")
    for i, p in enumerate((0.5, 1.0, 2.0, 4.0, 16.0)):
        ax[1].plot(u, phi_k(u, p, kap / p), color=cm(i / 5), label=f"p = {p:g}, k = {kap / p:.3g}")
    ax[1].plot(u, phi_k(u, F.INF, kap), "k--", lw=1.2, label=f"指数型 κ = {kap:g}")
    ax[1].set_title(f"(b) pk = κ = {kap:g} をそろえて p → ∞")
    for kk, c in ((1.0, "#9ecae1"), (3.0, "#4292c6"), (10.0, "#08519c")):
        uu = np.linspace(-1 / kk + 1e-3, 1.6, 2000)
        ax[2].plot(uu, (1 + kk) * uu / (1 + kk * uu), color=c, lw=0.8, ls=":")
        ax[2].plot(u, (1 + kk) * u / (1 + kk * u), color=c, lw=1.8, label=f"k = {kk:g}")
        ax[2].axvline(-1 / kk, color=c, lw=0.6, ls="--")
        ax[2].axhline(1 + 1 / kk, color=c, lw=0.6, ls="--")
        ax[2].plot(-1 / kk, 1 + 1 / kk, "o", color=c, ms=3)
    ax[2].plot([-1.1, 1.6], [2.1, -0.6], "k:", lw=0.6)
    ax[2].set_xlim(-1.1, 1.6)
    ax[2].set_ylim(-0.6, 2.1)
    ax[2].set_aspect("equal")
    ax[2].set_title("(c) 双曲線 p = 1: 漸近線(破線)と中心(点)")
    for a in ax:
        a.set_xlabel("u")
        a.legend(fontsize=7)
    ax[0].set_ylabel("φ(u)")
    fig.tight_layout()
    save(fig, "types.png")
    plt.close(fig)


def fig_phi_lambda():
    u = np.linspace(0, 1, 2001)
    fig, ax = plt.subplots(2, 2, figsize=(10, 7))
    for p in PS:
        c = COL[p]
        for j, lam in enumerate((LAM_MP, LAM_BELL)):
            s = sp(p, lam)
            if j == 0:
                ax[0, 0].plot(u, F.phi(u, s) - u, color=c, label=name(p))
            else:
                ax[0, 1].plot(u, F.phi(u, s), color=c, label=name(p))
            ax[1, j].plot(u, F.lam_local(u, s), color=c)
    ax[0, 0].set_title(f"Λ = {LAM_MP}: φ(u) − u")
    ax[0, 1].set_title(f"Λ = {LAM_BELL:.2f}: φ(u)")
    ax[1, 0].set_title(f"Λ = {LAM_MP}: λ(u) = −φ''/φ'")
    ax[1, 1].set_title(f"Λ = {LAM_BELL:.2f}: λ(u)(対数軸)")
    ax[1, 0].set_ylim(0, 6)
    ax[1, 1].set_yscale("log")
    for a in ax.ravel():
        a.set_xlabel("u")
    ax[0, 0].legend(fontsize=8)
    fig.tight_layout()
    save(fig, "phi_lambda.png")
    plt.close(fig)


def fig_dual():
    """双対 R[φ](u) = 1 − φ^{-1}(1 − u): 反対角線で折り返す。λ と μ = −φ''/φ'^2 が入れ替わり、p → 1/p。"""
    lam = 3.0
    u = np.linspace(0, 1, 2001)
    pairs = [(0.0, F.INF), (-0.5, -2.0)]
    fig, ax = plt.subplots(1, 3, figsize=(13, 4))
    ax[0].plot([0, 1], [1, 0], "k:", lw=0.8)
    ax[0].plot([0, 1], [0, 1], color="0.7", lw=0.6)
    for a_, b_ in pairs:
        for p, ls in ((a_, "-"), (b_, "--")):
            s = sp(p, lam)
            ax[0].plot(u, F.phi(u, s), ls, color=COL[p], label=name(p))
            ax[1].plot(u, F.lam_local(u, s), ls, color=COL[p], label=name(p))
            ax[2].plot(u, F.mu_local(u, s), ls, color=COL[p], label=name(p))
    ax[0].set_aspect("equal")
    ax[0].set_title(f"φ(Λ = {lam:g})、点線は反対角線")
    ax[1].set_title("λ = −φ''/φ'")
    ax[2].set_title("μ = −φ''/φ'²")
    ax[1].set_ylim(0, 12)
    ax[2].set_ylim(0, 12)
    for a in ax:
        a.set_xlabel("u")
        a.legend(fontsize=8)
    fig.tight_layout()
    save(fig, "dual.png")
    plt.close(fig)


def fig_scaling():
    lams = np.geomspace(0.05, 10, 40)
    u = np.linspace(0, 1, 20001)
    fig, ax = plt.subplots(1, 2, figsize=(10, 4))
    for p in [q for q in PS if not math.isinf(q)]:
        dv = [np.abs(F.phi(u, sp(p, lm)) - F.phi(u, sp(F.INF, lm))).max() for lm in lams]
        ax[0].loglog(lams, dv, color=COL[p], label=name(p))
        ax[0].loglog(lams, C2 * lams**2 / abs(p + 1), "--", color=COL[p], lw=0.7)
    ax[0].set_xlabel("Λ")
    ax[0].set_ylabel("max |φ_p − φ_exp|")
    ax[0].set_title("指数型との差(破線: √3 Λ² / (216 |p+1|))")
    ax[0].legend(fontsize=8)
    for p in PS:
        h = [F.features(sp(p, lm))["h"] for lm in lams]
        ax[1].plot(lams, h, color=COL[p], label=name(p))
    ax[1].plot(lams, lams / 8, "k--", lw=0.8, label="Λ/8")
    ax[1].set_xlim(0, 4)
    ax[1].set_ylim(0, 0.45)
    ax[1].set_xlabel("Λ")
    ax[1].set_ylabel("h = max(φ − u)")
    ax[1].set_title("膨らみ h と Λ")
    ax[1].legend(fontsize=8)
    fig.tight_layout()
    save(fig, "scaling.png")
    plt.close(fig)
    lm = 0.01  # 近似の確かめ(小さな Λ での比)
    uf = np.linspace(0, 1, 200001)
    return {name(p): float(np.abs(F.phi(uf, sp(p, lm)) - F.phi(uf, sp(F.INF, lm))).max() / (C2 * lm**2 / abs(p + 1)))
            for p in PS if not math.isinf(p)}


def shape_table():
    rows = []
    for lam in (LAM_MP, 3.0, LAM_BELL):
        for p in PS:
            f = F.features(sp(p, lam))
            rows.append({"Lam": lam, "p": None if math.isinf(p) else p, "name": name(p), **f})
    return rows


def load_sweep():
    return json.loads((HERE / "result_sweep.json").read_text())


def pk(case, key, n):
    return next(z for z in case["peaks"][key] if z["n"] == n)


N_PART = np.arange(2, 17)  # 図に出す倍音(Bb 管)
REF_N = 6  # Bb 管の f'


def by(res, group, lam=None):
    return [c for c in res["cases"] if c["group"] == group and (lam is None or abs(c["spec"]["Lam"] - lam) < 1e-9)]


def peak_rows(ax_db, ax_ct, items, base, diff):
    """items: (case, color, linestyle, label)。diff なら基準との差(dB と、f' に対するセントの差)。"""
    for c, col, ls, lab in items:
        if diff:
            db = [pk(c, "Bb", m)["dB"] - pk(base, "Bb", m)["dB"] for m in N_PART]
            ct = [(pk(c, "Bb", m)["cents"] - pk(c, "Bb", REF_N)["cents"]) - (pk(base, "Bb", m)["cents"] - pk(base, "Bb", REF_N)["cents"])
                  for m in N_PART]
        else:
            db = [pk(c, "Bb", m)["dB"] for m in N_PART]
            ct = [pk(c, "Bb", m)["cents"] for m in N_PART]
        ax_db.plot(N_PART, db, "o", ls=ls, ms=2.5, lw=1, color=col, label=lab)
        ax_ct.plot(N_PART, ct, "o", ls=ls, ms=2.5, lw=1, color=col)
    ax_db.set_ylabel("Δ ピークの高さ [dB]" if diff else "ピークの高さ [dB]")
    ax_ct.set_ylabel("Δ(セント − f' のセント)" if diff else "平均律からのずれ [セント]")
    for a in (ax_db, ax_ct):
        a.set_xticks(N_PART)
        if diff:
            a.axhline(0, color="k", lw=0.6)
    ax_ct.set_xlabel("倍音(Bb 管)")


def fig_mp(res):
    d0, d1, L = res["mp"]["d0"], res["mp"]["d1"], res["mp"]["L"]
    x = np.linspace(0, L, 1801)
    lin = d0 + (d1 - d0) * x / L
    base = by(res, "a", 0.0)[0]  # 吹込管どうしの比較の相手: 直線のテーパー(ベルは基準のまま)
    log175 = by(res, "a", LAM_MP)[0]
    groups = [("b", LAM_MP, f"Λ = {LAM_MP}"), ("b", 3.0, "Λ = 3.0"), ("c", None, "h をそろえる(0.945 mm)")]
    # メンズール D(x) そのもの(直線のテーパーの基準も)
    fig, ax = plt.subplots(1, 3, figsize=(13, 3.8), sharey=True)
    for a, (g, lam, title) in zip(ax, groups):
        a.plot(x, lin, color="k", lw=1.0, label="直線のテーパー(基準)")
        for c in by(res, "a", lam or LAM_MP)[:1] + by(res, g, lam):
            s = {"p": pval(c["spec"]["p"]), "Lam": c["spec"]["Lam"]}
            a.plot(x, d0 + (d1 - d0) * F.phi(x / L, s), color=COL.get(s["p"], "k"), label=f"{c['label']} (Λ {s['Lam']:.2f})")
        a.set_title(title)
        a.set_xlabel("x [mm](マウスピースの出口から)")
        a.legend(fontsize=7)
    ax[0].set_ylabel("D [mm]")
    fig.tight_layout()
    save(fig, "mp_D.png")
    plt.close(fig)

    fig, ax = plt.subplots(1, 3, figsize=(13, 3.8), sharey=True)
    for a, (g, lam, title) in zip(ax, groups):
        ref = by(res, "a", lam or LAM_MP)[0]
        for c in [ref] + by(res, g, lam):
            s = {"p": pval(c["spec"]["p"]), "Lam": c["spec"]["Lam"]}
            a.plot(x, (d1 - d0) * F.phi(x / L, s) + d0 - lin, color=COL.get(s["p"], "k"), label=f"{c['label']} (Λ {s['Lam']:.2f})")
            a.plot(c["x_h"], c["h_mm"], "o", ms=3, color=COL.get(s["p"], "k"))
        a.axhline(0, color="k", lw=0.8, label="直線のテーパー(基準)")
        a.set_title(title)
        a.set_xlabel("x [mm](マウスピースの出口から)")
        a.legend(fontsize=7)
    ax[0].set_ylabel("D − 直線のテーパー [mm]")
    fig.tight_layout()
    save(fig, "mp_shape.png")
    plt.close(fig)

    cmap = plt.get_cmap("viridis")
    a_cases = [c for c in by(res, "a") if c["spec"]["Lam"] > 0]
    sets = [
        ("log 型で Λ を振る", [(base, "k", "-", "直線(Λ = 0)")] + [(c, cmap((i + 1) / len(a_cases)), "-", f"log Λ = {c['spec']['Lam']:g}")
                                                                    for i, c in enumerate(a_cases)]),
        (f"Λ = {LAM_MP} で p を変える", [(base, "k", "-", "直線"), (log175, COL[0.0], "-", "log")]
         + [(c, COL.get(pval(c["spec"]["p"]), "k"), "-", c["label"]) for c in by(res, "b", LAM_MP)]),
        ("h をそろえて p を変える", [(base, "k", "-", "直線"), (log175, COL[0.0], "-", "log (Λ 1.75)")]
         + [(c, COL.get(pval(c["spec"]["p"]), "k"), "-", f"{c['label']} (Λ {c['spec']['Lam']:.2f})") for c in by(res, "c")]),
    ]
    for diff, fn in ((False, "mp_abs.png"), (True, "mp_diff.png")):
        fig, ax = plt.subplots(2, 3, figsize=(13, 6.5), sharex=True, sharey="row")
        for j, (title, items) in enumerate(sets):
            peak_rows(ax[0, j], ax[1, j], items, base, diff)
            ax[0, j].set_title(title)
            ax[0, j].legend(fontsize=7)
            if j:
                ax[0, j].set_ylabel("")
                ax[1, j].set_ylabel("")
        fig.tight_layout()
        save(fig, fn)
        plt.close(fig)


def bell_label(c):
    lam = c["spec"]["Lam"]
    if c["group"] == "e":
        return f"p=1.587 Λ {lam:.2f}(Λ −10 %)"
    if c["spec"]["p"] is not None and abs(c["spec"]["p"] - P_BELL) < 1e-9:
        return f"p=1.587 Λ {lam:.2f}(基準)"
    return f"{c['label']} Λ {lam:.2f}"


def fig_bell(res):
    b = res["bell"]
    x = np.linspace(0, b["L"], 2901)
    import sweep as W

    cs = by(res, "d") + by(res, "e")

    def style(c):
        if c["spec"]["p"] is not None and abs(c["spec"]["p"] - P_BELL) < 1e-9:
            return ("k", "-")  # 基準のベル
        return (COL.get(pval(c["spec"]["p"]), "k"), "-")

    fig, ax = plt.subplots(1, 2, figsize=(12, 4.2))
    for c in cs:
        s = {"p": pval(c["spec"]["p"]), "Lam": c["spec"]["Lam"]}
        col, ls = style(c)
        d = W.bell_d(x, s)
        ax[0].plot(x, d, ls, color=col, label=f"{bell_label(c)}(リム {c['rim_deg']:.1f}°)")
        ax[1].plot(x, d, ls, color=col)
    ax[0].set_xlim(0, 400)
    ax[0].set_title("ベル(リムから 400 mm)")
    ax[1].set_yscale("log")
    ax[1].set_title("ベル全体(対数軸)")
    for a in ax:
        a.set_xlabel("x [mm](リムから)")
        a.set_ylabel("D [mm]")
    ax[0].legend(fontsize=7)
    fig.tight_layout()
    save(fig, "bell_shape.png")
    plt.close(fig)

    base = next(c for c in res["cases"] if c["group"] == "base")
    items = [(c, *style(c), bell_label(c)) for c in cs]
    for diff, fn in ((False, "bell_abs.png"), (True, "bell_diff.png")):
        fig, ax = plt.subplots(2, 1, figsize=(8, 6.5), sharex=True)
        peak_rows(ax[0], ax[1], items, base, diff)
        ax[0].legend(fontsize=7, ncol=2)
        fig.tight_layout()
        save(fig, fn)
        plt.close(fig)


def tables(res, shapes, ratio):
    base = next(c for c in res["cases"] if c["group"] == "base")  # 基準の仮想ホルン(log 型 Λ 1.75 + ベル)
    lin = by(res, "a", 0.0)[0]  # 吹込管の比較の相手(直線のテーパー)
    t = {"shape": [], "mp": [], "bell": [], "ratio": ratio, "check": res["check"], "bell_base": res["bell_base"]}
    for r in shapes:
        t["shape"].append([f"{r['Lam']:.2f}", r["name"], pfmt(r["p"]), f"{r['m'] + 0.0:.3g}", f"{r['k']:.4g}", f"{r['dphi0']:.4g}", f"{r['dphi1']:.4f}",
                           f"{r['h']:.4f}", f"{r['Lam'] / 8:.4f}", f"{r['u_h']:.3f}"])
    t["base"] = {"ref_cents": pk(base, "Bb", REF_N)["cents"], "ref_dB": pk(base, "Bb", REF_N)["dB"]}

    def summary(c, ref):
        lo = np.mean([pk(c, "Bb", m)["dB"] - pk(ref, "Bb", m)["dB"] for m in (2, 3, 4)])
        hi = np.mean([pk(c, "Bb", m)["dB"] - pk(ref, "Bb", m)["dB"] for m in (8, 9, 10)])
        return [f"{pk(c, 'Bb', REF_N)['cents']:+.1f}", f"{pk(c, 'Bb', REF_N)['cents'] - pk(ref, 'Bb', REF_N)['cents']:+.1f}",
                f"{lo:+.2f}", f"{hi:+.2f}"]

    for c in res["cases"]:
        s = c["spec"]
        if c["part"] == "mp":
            grp = "比較の相手" if c is lin else c["group"]
            t["mp"].append([grp, c["label"], pfmt(s["p"]), f"{s['Lam']:.3f}", f"{c['h_mm']:.3f}", f"{c['x_h']:.0f}" if c["h_mm"] else "–"] + summary(c, lin))
        elif c["part"] == "bell":
            t["bell"].append([c["group"], c["label"], pfmt(s["p"]), f"{s['Lam']:.3f}", f"{c['features']['k']:.3g}",
                              f"{c['rim_deg']:.1f}", f"{c['lam_D']:.2f}"] + summary(c, base))
    t["bell_lamD_base"] = next(c for c in res["cases"] if c["part"] == "bell" and c["group"] == "d"
                               and c["spec"]["p"] is not None and abs(c["spec"]["p"] - P_BELL) < 1e-9)["lam_D"]
    t["checks"] = [[n, f"{v:.1e}"] for n, v in F.checks()]
    t["check_str"] = {k: f"{v:.1e}" for k, v in res["check"].items()}
    return t


C_SOUND = 345.8e3  # 24 ℃ の音速 [mm/s]


def horn_U(res, part, spec, n=14501):
    """Webster のホーン関数 U = D''/D [1/mm²](x, U, D)。D'' = −(λ/L) D'(@eq-webU)。"""
    u = np.linspace(0, 1, n)
    if part == "mp":
        L, D0, dD, q = res["mp"]["L"], res["mp"]["d0"], res["mp"]["d1"] - res["mp"]["d0"], 0.0
    else:
        b = res["bell"]
        L, D0, q = b["L"], b["D0"], b["q"]
        dD = b["DL"] - D0 - q * L
    x = u * L
    D = D0 + dD * F.phi(u, spec) + q * x
    d2 = -dD * F.lam_local(u, spec) * F.dphi(u, spec) / L**2
    return x, d2 / D, D


def f_of_U(U):
    """U を周波数に換算 c√|U|/(2π)(符号は U の符号)。"""
    return np.sign(U) * C_SOUND * np.sqrt(np.abs(U)) / (2 * math.pi)


def fig_webster(res):
    base = next(c for c in res["cases"] if c["group"] == "base")
    fn = [pk(base, "Bb", m)["f"] for m in N_PART]
    fig, ax = plt.subplots(1, 3, figsize=(14, 4.2))
    cmap = plt.get_cmap("viridis")
    lams = (0.5, 1.0, LAM_MP, 2.5, 3.0)
    for i, lam in enumerate(lams):
        x, U, _ = horn_U(res, "mp", sp(0.0, lam), 4501)
        ax[0].plot(x, -f_of_U(U), color=cmap(i / (len(lams) - 1)), label=f"log Λ = {lam:g}")
    for p in (-0.5, 0.0, 1.0, F.INF, -2.0):
        x, U, _ = horn_U(res, "mp", sp(p, LAM_MP), 4501)
        ax[1].plot(x, -f_of_U(U), color=COL[p], label=name(p))
    ax[0].set_title("(a) 吹込管 log 型: 井戸の深さ c√(−U)/2π")
    ax[1].set_title(f"(b) 吹込管 Λ = {LAM_MP}: p による違い")
    for a in ax[:2]:
        a.set_yscale("log")
        a.set_ylim(20, 1500)
        a.set_xlabel("x [mm](マウスピースの出口から)")
        a.set_ylabel("周波数換算 [Hz]")
        for f in fn[::2]:
            a.axhline(f, color="0.6", lw=0.5, ls=":")
        a.legend(fontsize=7)
    for p in (0.5, 1.0, P_BELL, 2.5, 4.0, F.INF):
        x, U, _ = horn_U(res, "bell", sp(p, LAM_BELL))
        col = "k" if p == P_BELL else COL.get(p, "k")
        ax[2].plot(x, f_of_U(U), color=col, label=f"{name(p)}" + ("(基準)" if p == P_BELL else ""))
    for m, f in zip(N_PART, fn):
        if m % 2 == 0:
            ax[2].axhline(f, color="0.6", lw=0.5, ls=":")
            ax[2].text(1300, f, f"第{m}", fontsize=6, va="bottom", ha="right", color="0.4")
    ax[2].set_yscale("log")
    ax[2].set_ylim(30, 6000)
    ax[2].set_xlim(0, 1450)
    ax[2].set_title(f"(c) ベル Λ = {LAM_BELL:.2f}: 局所カットオフ f_c = c√U/2π")
    ax[2].set_xlabel("x [mm](リムから)")
    ax[2].set_ylabel("f_c [Hz]")
    ax[2].legend(fontsize=7)
    fig.tight_layout()
    save(fig, "webster.png")
    plt.close(fig)

    rows_mp, rows_bell = [], []
    for g, p, lam in [("a", 0.0, l_) for l_ in lams] + [("b", p_, LAM_MP) for p_ in (-0.5, 1.0, F.INF, -2.0)]:
        x, U, _ = horn_U(res, "mp", sp(p, lam), 4501)
        rows_mp.append([g, name(p), f"{lam:g}", f"{-f_of_U(U[0]):.0f}", f"{-f_of_U(U[-1]):.0f}", f"{np.trapezoid(U, x) * 1e3:.2f}"])
    for p in (0.5, 1.0, P_BELL, 2.5, 4.0, F.INF):
        x, U, _ = horn_U(res, "bell", sp(p, LAM_BELL))
        f = f_of_U(U)

        def turn(ft):
            j = np.where(f >= ft)[0]
            return f"{x[j.max()]:.0f}" if len(j) else "なし"
        c = next(c for c in res["cases"] if c["part"] == "bell" and (c["spec"]["p"] is None if math.isinf(p) else
                                                                     c["spec"]["p"] is not None and abs(c["spec"]["p"] - p) < 1e-9))
        rows_bell.append([name(p) + ("(基準)" if p == P_BELL else ""), pfmt(p), f"{f[0]:.0f}", turn(fn[0]), turn(fn[4]), turn(fn[8]),
                          f"{pk(c, 'Bb', REF_N)['cents'] - pk(base, 'Bb', REF_N)['cents']:+.1f}",
                          f"{np.mean([pk(c, 'Bb', m)['dB'] - pk(base, 'Bb', m)['dB'] for m in (8, 9, 10)]):+.2f}"])
    return {"mp": rows_mp, "bell": rows_bell, "f_partials": [round(v, 1) for v in fn]}



def fig_perturb():
    """断面積の摂動による音程の予測(perturb.py)と計算の比較。"""
    r = json.loads((HERE / "result_perturb.json").read_text())
    ns = r["n"]
    fig, ax = plt.subplots(1, 3, figsize=(14, 4.2))
    cm = plt.get_cmap("plasma")
    for i, (n, d) in enumerate(r["sens"].items()):
        ax[0].plot(d["x"], d["g"], color=cm(i / len(r["sens"])), label=f"第{n} 倍音")
    ax[0].axhline(0, color="k", lw=0.6)
    ax[0].axvspan(r["x_mouthpipe_start"], r["x_mouthpipe_start"] + 450, color="0.9", zorder=0)
    ax[0].set_xlim(0, 900)
    ax[0].set_ylim(-1.0, 1.5)
    ax[0].axvline(r["x_mouthpipe_start"] + 162.5, color="0.4", lw=0.8, ls="--")
    ax[0].set_xlabel("x [mm](マウスピースのリムから)")
    ax[0].set_ylabel("感度 [セント/mm](δS/S = 1 を 1 mm)")
    ax[0].set_title("(a) 断面積を太くしたときの感度(灰色: 吹込管、破線: 膨らみの位置)")
    ax[0].legend(fontsize=7)
    sel = [c for c in r["cases"] if (c["group"] == "a" and c["Lam"] in (1.0, 1.75, 3.0)) or (c["group"] == "b" and c["Lam"] == 1.75 and c["label"] in ("exp", "quadratic"))]
    for c in sel:
        col = COL.get(math.inf if c["p"] is None else c["p"], "k") if c["group"] == "b" else plt.get_cmap("viridis")(c["Lam"] / 3.2)
        lab = f"{c['label']} Λ {c['Lam']:g}"
        ax[1].plot(ns, c["calc"], "o-", ms=2.5, lw=1, color=col, label=lab)
        ax[1].plot(ns, c["pred"], "--", lw=1, color=col)
    ax[1].axhline(0, color="k", lw=0.6)
    ax[1].set_xticks(ns)
    ax[1].set_xlabel("倍音(Bb 管)")
    ax[1].set_ylabel("直線のテーパーとの音程の差 [セント]")
    ax[1].set_title("(b) 計算(実線)と摂動の予測(破線)")
    ax[1].legend(fontsize=7)
    for c in r["cases"]:
        col = plt.get_cmap("viridis")(c["Lam"] / 3.2)
        ax[2].plot(c["calc"], c["pred"], "o", ms=3, color=col, alpha=0.8)
    lim = [-30, 40]
    ax[2].plot(lim, lim, "k-", lw=0.6)
    ax[2].set_xlim(lim)
    ax[2].set_ylim(lim)
    ax[2].set_aspect("equal")
    ax[2].set_xlabel("計算 [セント]")
    ax[2].set_ylabel("摂動の予測 [セント]")
    ax[2].set_title("(c) 全ケース・全倍音(色は Λ)")
    fig.tight_layout()
    save(fig, "perturb.png")
    allc = np.array([v for c in r["cases"] for v in c["calc"]])
    allp = np.array([v for c in r["cases"] for v in c["pred"]])
    small = [c for c in r["cases"] if c["Lam"] <= 1.75 + 1e-9]
    e_small = max(abs(a - b) for c in small for a, b in zip(c["calc"], c["pred"]))
    e_all = float(np.abs(allc - allp).max())
    return {"err_small": e_small, "err_all": e_all, "corr": float(np.corrcoef(allc, allp)[0, 1])}


def main() -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    fig_types()
    fig_phi_lambda()
    fig_dual()
    ratio = fig_scaling()
    shapes = shape_table()
    (HERE / "result_shapes.json").write_text(json.dumps(shapes, ensure_ascii=False, indent=1), encoding="utf-8")
    res = load_sweep()
    fig_mp(res)
    fig_bell(res)
    t = tables(res, shapes, ratio)
    t["webster"] = fig_webster(res)
    t["perturb"] = fig_perturb()
    (HERE / "tables.json").write_text(json.dumps(t, ensure_ascii=False, indent=1), encoding="utf-8")
    print("ratio (numeric / 2nd-order prediction at Λ = 0.01):", {k: round(v, 4) for k, v in ratio.items()})
    print(f"-> {FIG}, tables.json")


if __name__ == "__main__":
    main()
