import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo
    import matplotlib.pyplot as plt
    import numpy as np
    from scipy.optimize import brentq

    return brentq, mo, np, plt


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # 吹込管のメンズール: ベルの $\varphi$ を吹込管に使う

    ベルの検討(`mensur/bell/compare_bell_forms.py`)では、冪型 $D = a(x+b)^{-p} + c$ を両端の径で書き直し

    $$
    D = D_0 + (D_L - D_0)\,\varphi_p(u),\qquad
    \varphi_p(u) = \frac{1 - (1 + k\,u)^{-p}}{1 - (1 + k)^{-p}},\qquad u = \frac{x}{L}
    $$

    とした。$p \to 0$ が吹込管の log 型 $\ln(1+ku)/\ln(1+k)$(`compare_log_power.py`)で、ベルは $p \approx 0.83$。
    ここでは逆に、この $\varphi_p$ を吹込管 $D = d_0 + (d_1 - d_0)\,\varphi_p(u)$ に使い、
    同じ上に凸(中膨らみ)でも、膨らみ方の傾向の違う形を作れるかを調べる。

    $x$ はマウスピースの出口からの芯線に沿った長さ [mm]、$D$ は内径 [mm]。条件は `compare_log_power.py` と同じ
    ($D(0) = d_0$、$D(L) = d_1$、3 点で合わせるときは $D(L_2) = d_2$)。

    ## まとめ(見立て)

    1. **$\varphi_p$ は、これまでの吹込管の形をすべて含む 1 つの族**。$k > 0,\ p > -1$ で上に凸。
       - $-1 < p < 0$: `make_mouthpipe.py` の 4 パラメータの形 $a(x+b)^{p'} + d$($p' = -p$)。$k \to \infty$ で冪 $u^{-p}$(入口の傾きが無限大)
       - $p = 0$: log 型
       - $p > 0$: ベルと同じ側(新しい側)。$p \to \infty$ で指数の形 $(1 - e^{-\kappa u})/(1 - e^{-\kappa})$
    2. **$p$ が決めるのは、曲がり(曲率)の配り方**。$D'' \propto -(1 + k u)^{-(p+2)}$ なので、入口と太い側の曲率の比は
       $\rho = D''(0)/D''(L) = (1+k)^{p+2}$。
       $p$ が小さい(−1 に近い)ほど曲がりが入口に集まって膨らみが入口側に寄り、$p$ が大きいほど曲がりが全体にならされて膨らみが中央に近づく。
    3. **3 点を決めると、$p$ による形の差は小さい**。既定の条件で、$p$ = 0〜∞ の範囲では log 型との差は 0.024 mm 以下、
       $p = -0.75$ でも 0.064 mm。ただし入口の傾き $D'(0)$ は 0.0131〜0.0187 と 4 割変わり、曲率の比 $\rho$ は大きく変わる。
    4. **膨らみの大きさ $h$ をそろえると、差は大きくなる**。$h$ = 0.4 で、膨らみの位置は $x$ = 150〜210、log 型との差は $p \ge 0$ で 0.022 mm まで。
       $p < 0$ の側は $h$ に上限がある($p = -0.75$ では $h$ = 0.8 にできない)。
    5. **膨らみを太い側に寄せる形は、この族では作れない**。どの $p$ でも曲率は入口から太い側へ減り、膨らみの頂点は中央より入口側にある。
       $\varphi_p$ を中点について点対称に裏返すと、同じ $p$ の下に凸の形になる(族が裏返しについて閉じている)。
       太い側に曲がりを集めた形が要るなら、別の関数形を考える必要がある。

    これは形についての見立てで、音響的な違い(インピーダンスや音程)は調べていない。
    """)


@app.cell
def _(mo):
    d_shank = mo.ui.slider(8.3, 8.4, step=0.01, value=8.4, show_value=True, label="シャンクの入口の内径 D_shank")
    l_insert = mo.ui.slider(18.0, 20.0, step=0.5, value=18.0, show_value=True, label="マウスピースの差込長さ L_insert")
    L_in = mo.ui.number(value=450.0, step=1.0, label="L(太い側の位置)")
    d1_in = mo.ui.number(value=12.0, step=0.01, label="d1(太い側の内径)")
    L2_in = mo.ui.number(value=150.0, step=1.0, label="L2(途中の位置、仮)")
    d2_in = mo.ui.number(value=9.6, step=0.01, label="d2(途中の内径、仮)")
    h_in = mo.ui.number(value=0.4, step=0.05, label="h(膨らみをそろえて比べるときの値)")
    mo.vstack([d_shank, l_insert, L_in, d1_in, L2_in, d2_in, h_in])
    return L2_in, L_in, d1_in, d2_in, d_shank, h_in, l_insert


@app.cell
def _(L2_in, L_in, d1_in, d2_in, d_shank, h_in, l_insert, mo, np):
    d0 = d_shank.value - 0.03 * l_insert.value  # マウスピースの出口の内径(シャンクのテーパー率 0.03)
    L, d1, L2, d2, h_target = L_in.value, d1_in.value, L2_in.value, d2_in.value, h_in.value
    xx = np.linspace(0.0, L, int(L * 10) + 1)  # 0.1 mm おき
    lin = d0 + (d1 - d0) * xx / L  # 直線のテーパー
    mo.md(
        f"$d_0$ = **{d0:.4f}**、$L$ = {L:g}、$d_1$ = {d1:g}、$L_2$ = {L2:g}、$d_2$ = {d2:g}、"
        f"$r = (d_2 - d_0)/(d_1 - d_0)$ = {(d2 - d0) / (d1 - d0):.6f}(直線なら $L_2/L$ = {L2 / L:.6f})"
    )
    return L, L2, d0, d1, d2, h_target, lin, xx


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## $\varphi_p$ の族

    ### 凸の向き

    $$
    \varphi_p'(u) = \frac{p\,k\,(1+ku)^{-p-1}}{1 - (1+k)^{-p}},\qquad
    \varphi_p''(u) = -(p+1)\,\frac{p\,k^2\,(1+ku)^{-p-2}}{1 - (1+k)^{-p}}
    $$

    $k > 0$ なら $p/(1 - (1+k)^{-p}) > 0$(どの $p \ne 0$ でも。$p = 0$ は極限で $1/\ln(1+k)$)なので、$p > -1$ で $\varphi'' < 0$(上に凸)。
    $-1 < k < 0$ なら下に凸。$p = -1$ はどの $k$ でも直線。

    ### 特別な場合

    | $p$ | $\varphi_p(u)$ | 備考 |
    |---|---|---|
    | $-1 < p < 0$ | $\dfrac{(1+ku)^{-p} - 1}{(1+k)^{-p} - 1}$ | `make_mouthpipe.py` の $a(x+b)^{p'} + d$、$p' = -p$、$k = L/b$。$k \to \infty$ で冪 $u^{-p}$(入口の傾きが無限大) |
    | $0$ | $\dfrac{\ln(1+ku)}{\ln(1+k)}$ | log 型(`compare_log_power.py` の $s = \ln(1+k)$) |
    | $1$ | $\dfrac{(1+k)\,u}{1+ku}$ | 双曲線 |
    | $p \to \infty$($p\,k = \kappa$ を一定) | $\dfrac{1 - e^{-\kappa u}}{1 - e^{-\kappa}}$ | 指数の形 |

    ### 曲率の配り方

    $\varphi''$ の $u$ による変化は $(1+ku)^{-(p+2)}$ だけなので、入口と太い側の曲率の比は

    $$
    \rho = \frac{D''(0)}{D''(L)} = (1+k)^{p+2}\quad(> 1)
    $$

    $p \to \infty$ の指数の形では $\rho = e^{\kappa}$。$k > 0,\ p > -1$ では $\rho > 1$ で、曲率はいつも入口から太い側へ減る。

    ### 裏返し

    直線のテーパーの中点について点対称に裏返すと

    $$
    1 - \varphi_p(1 - u;\, k) = \varphi_p\!\left(u;\, -\frac{k}{1+k}\right)
    $$

    で、同じ $p$ の族に戻る($k > 0$ の上に凸は $-1 < k' < 0$ の下に凸に移る)。
    log 型の $\varphi(u; -s) = 1 - \varphi(1-u; s)$ はこの $p = 0$ の場合。
    したがって、裏返しても太い側に曲がりを集めた上に凸の形は出てこない。
    """)


@app.cell
def _(L, brentq, d0, d1, lin, np):
    P_INF = np.inf  # 指数の形(このとき k の欄は κ = p k)

    def phi(u, k, p):
        """φ_p(u; k)。p = 0 で log 型、p = ∞ で指数の形(k は κ)"""
        _u = np.asarray(u, dtype=float)
        if np.isinf(p):
            return np.expm1(-k * _u) / np.expm1(-k)
        _t = np.log1p(k * _u)
        if abs(p) < 1e-12:
            return _t / np.log1p(k)
        return np.expm1(-p * _t) / np.expm1(-p * np.log1p(k))

    def d_phi(x, k, p):
        return d0 + (d1 - d0) * phi(np.asarray(x, dtype=float) / L, k, p)

    def rho(k, p):
        """D''(0)/D''(L)"""
        return np.exp(k) if np.isinf(p) else (1.0 + k) ** (p + 2.0)

    def dev_max(y):
        """直線のテーパーからの最大のずれ h とその位置"""
        _dv = y - lin
        _i = int(np.abs(_dv).argmax())
        return float(_dv[_i]), _i

    def k_for(f, target):
        """f(k) = target となる k(f は k について増える)"""
        return brentq(lambda k: f(k) - target, 1e-10, 1e12, xtol=1e-14, rtol=1e-14, maxiter=500)

    return P_INF, d_phi, dev_max, k_for, phi, rho


@app.cell
def _(mo, np, phi):
    _u = np.linspace(0, 1, 201)
    _k = 2.0
    _c1 = np.abs(phi(_u, _k, 1e-7) - np.log1p(_k * _u) / np.log1p(_k)).max()
    _c2 = np.abs(phi(_u, _k, -1.0) - _u).max()
    _c3 = np.abs(phi(_u, 1e12, -0.6) - _u**0.6).max()
    _c4 = np.abs(phi(_u, 1.5 / 1e5, 1e5) - phi(_u, 1.5, np.inf)).max()
    _c5 = np.abs((1 - phi(1 - _u, _k, 0.7)) - phi(_u, -_k / (1 + _k), 0.7)).max()
    mo.md(
        f"""
    数値での確認($k$ = 2 など):

    | 式 | 差の最大 |
    |---|---|
    | $p = 10^{{-7}}$ と log 型 | {_c1:.1e} |
    | $p = -1$ と直線 | {_c2:.1e} |
    | $p = -0.6,\\ k = 10^{{12}}$ と $u^{{0.6}}$ | {_c3:.1e} |
    | $p = 10^5,\\ k = 1.5/p$ と指数の形($\\kappa$ = 1.5) | {_c4:.1e} |
    | 裏返し $1 - \\varphi_{{0.7}}(1-u; 2)$ と $\\varphi_{{0.7}}(u; -2/3)$ | {_c5:.1e} |
    """
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 実例: 同じ 3 点を通る形を $p$ で比べる

    $p$ ごとに $\varphi_p(L_2/L) = r$ となる $k$ を求める。$\varphi_p(L_2/L)$ は $k$ について増え、$k \to \infty$ で
    $p \ge 0$ なら 1、$-1 < p < 0$ なら $(L_2/L)^{-p}$ に近づくので、$p < 0$ の側は $r < (L_2/L)^{-p}$ のときだけ解がある。
    """)


@app.cell
def _(L, L2, P_INF, d0, d1, d2, d_phi, dev_max, k_for, mo, np, phi, rho, xx):
    _r = (d2 - d0) / (d1 - d0)
    p_list = [-0.9, -0.75, -0.5, -0.25, 0.0, 0.5, 1.0, 2.0, 5.0, 10.0, P_INF]
    fam3 = {}
    for _p in p_list:
        try:
            fam3[_p] = k_for(lambda k, _p=_p: float(phi(L2 / L, k, _p)), _r)
        except ValueError:
            fam3[_p] = None
    _y0 = d_phi(xx, fam3[0.0], 0.0)
    _rows = []
    for _p, _k in fam3.items():
        _pl = "∞" if np.isinf(_p) else f"{_p:+.2f}"
        if _k is None:
            _rows.append(f"| {_pl} | 解なし | | | | | | |")
            continue
        _y = d_phi(xx, _k, _p)
        _h, _i = dev_max(_y)
        _g = np.gradient(_y, xx)
        _dd = _y - _y0
        _j = int(np.abs(_dd).argmax())
        _rows.append(
            f"| {_pl} | {_k:.5g} | {_h:.4f} | {xx[_i]:.1f} | {_g[0]:.5f} | {_g[-1]:.5f} | {rho(_k, _p):.3g} | {_dd[_j]:+.4f}(x = {xx[_j]:.1f}) |"
        )
    mo.md(
        "| p | k(p = ∞ は κ) | h | h の位置 x | D'(0) | D'(L) | ρ = D''(0)/D''(L) | log 型との差 |\n"
        "|---|---|---|---|---|---|---|---|\n" + "\n".join(_rows)
    )
    return (fam3,)


@app.cell
def _(L, L2, d0, d1, d2, d_phi, fam3, lin, np, plt, xx):
    fig3, ax3 = plt.subplots(3, 1, figsize=(8, 10), sharex=True)
    _y0 = d_phi(xx, fam3[0.0], 0.0)
    for _p, _k in fam3.items():
        if _k is None:
            continue
        _y = d_phi(xx, _k, _p)
        _lb = "p = inf" if np.isinf(_p) else f"p = {_p:+.2f}"
        ax3[0].plot(xx, _y - lin, label=_lb)
        ax3[1].plot(xx, _y - _y0)
        _c = -np.gradient(np.gradient(_y, xx), xx)
        ax3[2].plot(xx[5:-5], (_c / _c[5:-5].mean())[5:-5])
    ax3[0].plot([L2], [d2 - (d0 + (d1 - d0) * L2 / L)], "ko")
    ax3[0].set_ylabel("D - linear taper [mm]")
    ax3[0].legend(fontsize=8, ncol=3)
    ax3[1].set_ylabel("D - D_log [mm]")
    ax3[2].set_ylabel("-D'' / mean")
    ax3[2].set_yscale("log")
    ax3[2].set_xlabel("x [mm] from the mouthpiece exit")
    for _ax in ax3:
        _ax.grid(True)
    fig3


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    3 点を通る形は、$p$ を −0.75 から ∞ まで変えても径の差が 0.1 mm に満たない。
    $p \ge 0$(log 型からベルの側)の範囲では 0.024 mm 以下で、ほぼ同じ形と言ってよい。
    違いがはっきり出るのは、入口の傾き $D'(0)$ と曲率の配り方(下の段)。$p$ が −1 に近いほど入口で強く曲がり、
    $p$ が大きいほど曲がりが全体にならされる(指数の形で $\rho$ が最小)。

    ## 実例: 膨らみ $h$ をそろえて比べる

    3 点目を与えず、直線のテーパーからの最大のずれ $h$ を上の入力の値にそろえて、$p$ ごとに $k$ を求める。
    """)


@app.cell
def _(P_INF, d_phi, dev_max, h_target, k_for, mo, np, rho, xx):
    pH_list = [-0.75, -0.5, -0.25, 0.0, 0.5, 1.0, 3.0, 10.0, P_INF]
    famH = {}
    for _p in pH_list:
        try:
            famH[_p] = k_for(lambda k, _p=_p: dev_max(d_phi(xx, k, _p))[0], h_target)
        except ValueError:
            famH[_p] = None
    _y0 = d_phi(xx, famH[0.0], 0.0) if famH.get(0.0) else None
    _rows = []
    for _p, _k in famH.items():
        _pl = "∞" if np.isinf(_p) else f"{_p:+.2f}"
        if _k is None:
            _rows.append(f"| {_pl} | この h にできない | | | | | |")
            continue
        _y = d_phi(xx, _k, _p)
        _h, _i = dev_max(_y)
        _g = np.gradient(_y, xx)
        _dd = "" if _y0 is None else f"{np.abs(_y - _y0).max():.4f}"
        _rows.append(f"| {_pl} | {_k:.5g} | {xx[_i]:.1f} | {_g[0]:.5f} | {_g[-1]:.5f} | {rho(_k, _p):.3g} | {_dd} |")
    mo.md(
        f"$h$ = {h_target:g}\n\n"
        "| p | k(p = ∞ は κ) | h の位置 x | D'(0) | D'(L) | ρ = D''(0)/D''(L) | log 型との差の最大 |\n"
        "|---|---|---|---|---|---|---|\n" + "\n".join(_rows)
    )
    return (famH,)


@app.cell
def _(d_phi, famH, lin, np, plt, xx):
    figH, axH = plt.subplots(figsize=(8, 4))
    for _p, _k in famH.items():
        if _k is None:
            continue
        axH.plot(xx, d_phi(xx, _k, _p) - lin, label="p = inf" if np.isinf(_p) else f"p = {_p:+.2f}")
    axH.axvline(xx[-1] / 2, color="k", lw=0.6)
    axH.set_xlabel("x [mm] from the mouthpiece exit")
    axH.set_ylabel("D - linear taper [mm]")
    axH.grid(True)
    axH.legend(fontsize=8, ncol=3)
    figH


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    同じ $h$ でも、$p$ が小さいほど膨らみの頂点が入口側に寄り、入口の傾きが大きい。
    $p$ を大きくすると頂点は中央(縦線)に近づくが、中央を越えることはない。

    ## $p$ の上限と下限

    $h$ の取りうる範囲は $p$ で決まる。$-1 < p < 0$ では $k \to \infty$ の $u^{-p}$ が上限で
    $h_\max = (d_1 - d_0)\left(q^{q/(1-q)} - q^{1/(1-q)}\right)$($q = -p$)。$p$ が −1 に近いほど上限は小さい。
    $p \ge 0$ では $k$ を大きくすれば $h$ はいくらでも大きくできる。
    """)


@app.cell
def _(d0, d1, mo):
    _rows = []
    for _p in [-0.9, -0.75, -0.5, -0.25]:
        _q = -_p
        _rows.append(f"| {_p:+.2f} | {(d1 - d0) * (_q ** (_q / (1 - _q)) - _q ** (1 / (1 - _q))):.4f} |")
    mo.md("| p | h の上限 [mm] |\n|---|---|\n" + "\n".join(_rows))


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## $p$ をどう決めるか

    3 点で合わせると、$p$ は形にはほとんど効かず、入口の傾きと曲率の配り方を選ぶパラメータになる。決め方の候補は

    - 4 つ目の条件として入口の傾き $D'(0)$ を与える(マウスピースのバックボアや、シャンクのテーパーとのつながり)
    - 曲率の比 $\rho$ を与える(曲がりをどれだけ入口に集めるか)
    - 特に理由がなければ $p = 0$(log 型)。式が最も単純で、3 点の条件がいつも解ける

    いずれも音響的に意味があるかは確かめていない。
    """)


if __name__ == "__main__":
    app.run()
