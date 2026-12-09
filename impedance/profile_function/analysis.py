"""φ の族の形の特徴量の表と、doc/profile_function の図を作る(インピーダンスは sweep.py の result_sweep.json を読む)。

    uv run python impedance/profile_function/analysis.py

出力: result_shapes.json(形の表)、tables.json(文書の表に使う整形済みの値)、doc/profile_function/fig/*.png
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import matplotlib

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
    fig.savefig(FIG / "types.png", dpi=150)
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
    fig.savefig(FIG / "phi_lambda.png", dpi=150)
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
    fig.savefig(FIG / "dual.png", dpi=150)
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
    fig.savefig(FIG / "scaling.png", dpi=150)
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


def fig_mp(res):
    d0, d1, L = res["mp"]["d0"], res["mp"]["d1"], res["mp"]["L"]
    x = np.linspace(0, L, 1801)
    lin = d0 + (d1 - d0) * x / L
    base = next(c for c in res["cases"] if c["group"] == "base")
    groups = [("b", LAM_MP, f"Λ = {LAM_MP}"), ("b", 3.0, "Λ = 3.0"), ("c", None, "h をそろえる(0.945 mm)")]
    fig, ax = plt.subplots(1, 3, figsize=(13, 3.8), sharey=True)
    for a, (g, lam, title) in zip(ax, groups):
        ref = next(c for c in res["cases"] if c["group"] == "a" and abs(c["spec"]["Lam"] - (lam or LAM_MP)) < 1e-9)
        cs = [ref] + [c for c in res["cases"] if c["group"] == g and (lam is None or abs(c["spec"]["Lam"] - lam) < 1e-9)]
        for c in cs:
            s = {"p": pval(c["spec"]["p"]), "Lam": c["spec"]["Lam"]}
            a.plot(x, (d1 - d0) * F.phi(x / L, s) + d0 - lin, color=COL.get(s["p"], "k"), label=f"{c['label']} (Λ {s['Lam']:.2f})")
            a.plot(c["x_h"], c["h_mm"], "o", ms=3, color=COL.get(s["p"], "k"))
        a.set_title(title)
        a.set_xlabel("x [mm](マウスピースの出口から)")
        a.legend(fontsize=7)
    ax[0].set_ylabel("D − 直線のテーパー [mm]")
    fig.tight_layout()
    fig.savefig(FIG / "mp_shape.png", dpi=150)
    plt.close(fig)

    n = np.arange(2, 17)
    sets = [("a", None, "log 型で Λ を振る"), ("b", LAM_MP, f"Λ = {LAM_MP} で p を変える"), ("c", None, "h をそろえて p を変える")]
    for item, fn in (("dB", "mp_db.png"), ("cents", "mp_cents.png")):
        fig, ax = plt.subplots(2, 3, figsize=(13, 6.5), sharex=True, sharey="row")
        for j, (g, lam, title) in enumerate(sets):
            cs = [c for c in res["cases"] if c["group"] == g and (lam is None or abs(c["spec"]["Lam"] - lam) < 1e-9)]
            cmap = plt.get_cmap("viridis")
            for i, c in enumerate(cs):
                s = c["spec"]
                col = cmap(i / max(1, len(cs) - 1)) if g == "a" else COL.get(pval(s["p"]), "k")
                lab = f"Λ = {s['Lam']:g}" if g == "a" else f"{c['label']} (Λ {s['Lam']:.2f})"
                for r, k in enumerate(("Bb", "F")):
                    if item == "dB":
                        v = [pk(c, k, m)["dB"] - pk(base, k, m)["dB"] for m in n]
                    else:  # 倍音の並び: f' に対するセントの差
                        ref = 6 if k == "Bb" else 8
                        v = [(pk(c, k, m)["cents"] - pk(c, k, ref)["cents"]) - (pk(base, k, m)["cents"] - pk(base, k, ref)["cents"]) for m in n]
                    ax[r, j].plot(n, v, "o-", ms=2.5, lw=1, color=col, label=lab)
            ax[0, j].set_title(title)
            ax[0, j].legend(fontsize=7)
            for r, k in enumerate(("Bb", "F")):
                ax[r, j].axhline(0, color="k", lw=0.6)
                ylab = "ΔdB" if item == "dB" else "Δ(cents − f' の cents)"
                ax[r, 0].set_ylabel(f"{k} 管: {ylab}")
                ax[1, j].set_xlabel("倍音")
                ax[r, j].set_xticks(n)
        fig.tight_layout()
        fig.savefig(FIG / fn, dpi=150)
        plt.close(fig)


def fig_bell(res):
    b = res["bell"]
    x = np.linspace(0, b["L"], 2901)
    import sweep as W

    cs = [c for c in res["cases"] if c["group"] in ("d", "e")]

    def style(c):
        return (COL.get(pval(c["spec"]["p"]), "k"), "-") if c["group"] == "d" else (COL[P_BELL], ":")

    fig, ax = plt.subplots(1, 2, figsize=(12, 4.2))
    for c in cs:
        s = {"p": pval(c["spec"]["p"]), "Lam": c["spec"]["Lam"]}
        col, ls = style(c)
        d = W.bell_d(x, s)
        ax[0].plot(x, d, ls, color=col, label=f"{c['label']} Λ {s['Lam']:.2f}(リム {c['rim_deg']:.1f}°)")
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
    fig.savefig(FIG / "bell_shape.png", dpi=150)
    plt.close(fig)

    base = next(c for c in res["cases"] if c["group"] == "base")
    n = np.arange(2, 17)
    fig, ax = plt.subplots(2, 2, figsize=(12, 6.5), sharex=True)
    for c in cs:
        col, ls = style(c)
        for r, k in enumerate(("Bb", "F")):
            ref = 6 if k == "Bb" else 8
            ax[r, 0].plot(n, [pk(c, k, m)["dB"] - pk(base, k, m)["dB"] for m in n], "o", ls=ls, ms=2.5, lw=1, color=col,
                          label=f"{c['label']} Λ {c['spec']['Lam']:.2f}")
            ax[r, 1].plot(n, [(pk(c, k, m)["cents"] - pk(c, k, ref)["cents"]) - (pk(base, k, m)["cents"] - pk(base, k, ref)["cents"]) for m in n],
                          "o", ls=ls, ms=2.5, lw=1, color=col)
            ax[r, 0].set_ylabel(f"{k} 管: ΔdB")
            ax[r, 1].set_ylabel(f"{k} 管: Δ(cents − f' の cents)")
    for a in ax.ravel():
        a.axhline(0, color="k", lw=0.6)
        a.set_xticks(n)
    ax[1, 0].set_xlabel("倍音")
    ax[1, 1].set_xlabel("倍音")
    ax[0, 0].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(FIG / "bell_db.png", dpi=150)
    plt.close(fig)


def tables(res, shapes, ratio):
    base = next(c for c in res["cases"] if c["group"] == "base")
    t = {"shape": [], "mp": [], "bell": [], "ratio": ratio, "check": res["check"], "bell_base": res["bell_base"], "base": {}}
    for r in shapes:
        t["shape"].append([f"{r['Lam']:.2f}", r["name"], pfmt(r["p"]), f"{r['m'] + 0.0:.3g}", f"{r['k']:.4g}", f"{r['dphi0']:.4g}", f"{r['dphi1']:.4f}",
                           f"{r['h']:.4f}", f"{r['Lam'] / 8:.4f}", f"{r['u_h']:.3f}"])
    for key in ("Bb", "F"):
        ref = 6 if key == "Bb" else 8
        t["base"][key] = {"ref_cents": pk(base, key, ref)["cents"], "ref_dB": pk(base, key, ref)["dB"]}

    def summary(c):
        out = []
        for key, nlow, nhigh in (("Bb", (2, 3, 4), (8, 9, 10)), ("F", (3, 4, 5), (10, 11, 12))):
            ref = 6 if key == "Bb" else 8
            lo = np.mean([pk(c, key, m)["dB"] - pk(base, key, m)["dB"] for m in nlow])
            hi = np.mean([pk(c, key, m)["dB"] - pk(base, key, m)["dB"] for m in nhigh])
            out += [f"{pk(c, key, ref)['cents'] - pk(base, key, ref)['cents']:+.1f}", f"{lo:+.2f}", f"{hi:+.2f}"]
        return out

    for c in res["cases"]:
        s = c["spec"]
        if c["part"] == "mp":
            t["mp"].append([c["group"], c["label"], pfmt(s["p"]), f"{s['Lam']:.3f}", f"{c['h_mm']:.3f}", f"{c['x_h']:.0f}"] + summary(c))
        elif c["part"] == "bell":
            t["bell"].append([c["group"], c["label"], pfmt(s["p"]), f"{s['Lam']:.3f}", f"{c['features']['k']:.3g}",
                              f"{c['rim_deg']:.1f}", f"{c['lam_D']:.2f}"] + summary(c))
    t["bell_lamD_base"] = next(c for c in res["cases"] if c["part"] == "bell" and c["group"] == "d"
                               and c["spec"]["p"] is not None and abs(c["spec"]["p"] - P_BELL) < 1e-9)["lam_D"]
    t["checks"] = [[n, f"{v:.1e}"] for n, v in F.checks()]
    t["check_str"] = {k: f"{v:.1e}" for k, v in res["check"].items()}
    t["f_detour"] = res.get("f_detour", 0.0)
    return t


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
    (HERE / "tables.json").write_text(json.dumps(t, ensure_ascii=False, indent=1), encoding="utf-8")
    print("ratio (numeric / 2nd-order prediction at Λ = 0.01):", {k: round(v, 4) for k, v in ratio.items()})
    print(f"-> {FIG}, tables.json")


if __name__ == "__main__":
    main()
