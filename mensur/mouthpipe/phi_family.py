import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo
    import matplotlib.pyplot as plt
    import numpy as np
    from scipy.integrate import quad
    from scipy.optimize import brentq

    return brentq, mo, np, plt, quad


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
    3. **中間点 $(L_2, d_2)$ で決まる膨らみが小さいときは、3 点を決めると $p$ による形の差は小さい**。
       既定の条件($d_2$ = 9.6、直線のテーパーからの膨らみ $h$ = 0.38、$k \approx 1$)では、$p$ = 0〜∞ の範囲で log 型との差は 0.024 mm 以下、
       $p = -0.75$ でも 0.064 mm。ただし入口の傾き $D'(0)$ は 0.0131〜0.0187 と 4 割変わり、曲率の比 $\rho$ は大きく変わる。
       中間点の選び方で膨らみが大きくなると、$p$ による形の差も大きくなる(6)。
    4. **膨らみの大きさ $h$ をそろえると、差は大きくなる**。$h$ = 0.4 で、膨らみの位置は $x$ = 150〜210、log 型との差は $p \ge 0$ で 0.022 mm まで。
       $p < 0$ の側は $h$ に上限がある($p = -0.75$ では $h$ = 0.8 にできない)。
    5. **膨らみを太い側に寄せる形は、この族では作れない**。どの $p$ でも曲率は入口から太い側へ減り、膨らみの頂点は中央より入口側にある。
       $\varphi_p$ を中点について点対称に裏返すと、同じ $p$ の下に凸の形になる(族が裏返しについて閉じている)。
       太い側に曲がりを集めた形が要るなら、別の関数形を考える必要がある。
    6. **3 で $p$ が効かないのは、膨らみが小さく $k$ が小さいから**。$\varphi_p \approx u + \tfrac{(p+1)k}{2}u(1-u)$ で、$p$ は $k^2$ の項にしか出ない。
       中間点 $d_2$ を太くして膨らみを大きくすると $k$ が大きくなり、$p$ が効く
       ($d_2$ = 9.79 で $k$ = 2、差 0.05 mm。$d_2$ = 10.62 で $k$ = 19、log 型と双曲線の差 0.22 mm、入口の傾きは 1.6 倍)。
       これはベル(`mensur/bell/three_point_forms.py`、$k$ = 18〜40)と同じ状態で、入口の傾きなど 4 つ目の条件と $p$ が要る。
    7. **膨らみの程度は、ROC 曲線になぞらえた KL ダイバージェンスで測れる**。$\varphi(u)$ を ROC 曲線とみなすと、
       $\mathrm{KL} = \int_0^1 \varphi' \ln \varphi'\,du$(log 型なら $\ln\frac{k}{\ln(1+k)} - \frac{\ln(1+k)}{2}$)。
       既定の中間点で 0.022 nat、ベルで 3.2 nat。$p$ による形の差はおおむね $(0.1 \sim 0.3) \times \mathrm{KL} \times (d_1 - d_0)$ で見積もれる。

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
    この中間点(膨らみ $h$ = 0.38 と小さい)では、3 点を通る形は、$p$ を −0.75 から ∞ まで変えても径の差が 0.1 mm に満たない。
    $p \ge 0$(log 型からベルの側)の範囲では 0.024 mm 以下で、ほぼ同じ形と言ってよい。
    膨らみが大きくなる中間点では、この差は大きくなる(「3 点目を動かす」の節)。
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
    $h_{\max} = (d_1 - d_0)\left(q^{q/(1-q)} - q^{1/(1-q)}\right)$($q = -p$)。$p$ が −1 に近いほど上限は小さい。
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
    ## 3 点目を動かす: 膨らみが大きいと $p$ が効く

    上の実例で $p$ が形にほとんど効かないのは、既定の条件では $k$ が小さい($k \approx 1$)から。$k \ll 1$ で $\varphi_p$ を展開すると

    $$
    \varphi_p(u) = u + \frac{(p+1)\,k}{2}\,u(1-u) + O(k^2)
    $$

    で、1 次までは $p$ と $k$ が $(p+1)k$ の組でしか入らない。3 点目はこの組を決めるので、$p$ の違いは $k^2$ の項にしか出ない。
    $k = L/b$ は管の長さと、細い側の端($x = 0$)から関数の極(径が $\pm\infty$ になる点、$x = -b$)までの距離の比で、
    既定の条件では極が 400 mm ほど外にあり、$[0, L]$ では関数がゆるく曲がるだけになる。

    ベル(`mensur/bell/three_point_forms.py`)は $k$ = 18〜40 で、3 点を通しても $p$ によって形が数 mm〜100 mm 変わる。
    吹込管でも、3 点目 $d_2$ を太くして膨らみを大きくすると $k$ は大きくなり、極が入口に近づいて、ベルと同じく $p$ が効く。
    $L_2$ を上の値に置いたまま $d_2$ を振り、3 点を通る形の log 型との差と、入口の傾き $D'(0)$ を見る。
    $d_2$ は、直線のテーパーの値から $d_1$ までの 1〜7 割と、上の入力の値。
    """)


@app.cell
def _(L, L2, P_INF, d0, d1, d2, d_phi, dev_max, k_for, mo, np, phi, xx):
    def slope0(k, p):
        """D'(0) = (d1 - d0)/L · φ_p'(0)"""
        if np.isinf(p):
            _s = -k / np.expm1(-k)
        elif abs(p) < 1e-12:
            _s = k / np.log1p(k)
        else:
            _s = -p * k / np.expm1(-p * np.log1p(k))
        return (d1 - d0) / L * _s

    def k_3pt(p, d2_):
        """L2 で d2_ を通る k。解がなければ None"""
        try:
            return k_for(lambda k: float(phi(L2 / L, k, p)), (d2_ - d0) / (d1 - d0))
        except ValueError:
            return None

    _lin2 = d0 + (d1 - d0) * L2 / L
    _d2s = sorted({round(_lin2 + (d1 - _lin2) * _f, 2) for _f in [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7]} | {round(d2, 2)})
    _ps = [-0.5, 1.0, P_INF]
    _rows = []
    for _d2 in _d2s:
        _k0 = k_3pt(0.0, _d2)
        _y0 = d_phi(xx, _k0, 0.0)
        _cells = []
        _sl = [slope0(_k0, 0.0)]
        for _p in _ps:
            _k = k_3pt(_p, _d2)
            if _k is None:
                _cells.append("解なし")
                continue
            _cells.append(f"{np.abs(d_phi(xx, _k, _p) - _y0).max():.3f}")
            if _p > 0:
                _sl.append(slope0(_k, _p))
        _mark = "**" if _d2 == round(d2, 2) else ""
        _rows.append(
            f"| {_mark}{_d2:.2f}{_mark} | {(_d2 - _lin2) / (d1 - _lin2):.2f} | {dev_max(_y0)[0]:.3f} | {_k0:.4g} | {L / _k0:.1f} | "
            + " | ".join(_cells)
            + " | "
            + " / ".join(f"{_s:.4f}" for _s in _sl)
            + " |"
        )
    mo.md(
        f"$L_2$ = {L2:g}、直線のテーパーなら $D(L_2)$ = {_lin2:.3f}(太字は上の入力の $d_2$)\n\n"
        "| d2 | (d2 − 直線)/(d1 − 直線) | 膨らみ h(log 型) | log 型の k | 極までの距離 b = L/k | log 型との差: p = −0.5 | p = 1(双曲線) | p = ∞(指数) | D'(0): log 型 / p = 1 / p = ∞ |\n"
        "|---|---|---|---|---|---|---|---|---|\n" + "\n".join(_rows)
    )
    return k_3pt, slope0


@app.cell
def _(L, L2, P_INF, d0, d1, d2, np):
    _lin2 = d0 + (d1 - d0) * L2 / L
    d2_cases = sorted({round(d2, 2)} | {round(_lin2 + (d1 - _lin2) * _f, 2) for _f in [0.3, 0.5, 0.7]})
    pk_cases = [-0.5, 0.0, 1.0, P_INF]
    pk_color = {-0.5: "tab:blue", 0.0: "k", 0.5: "tab:cyan", 1.0: "tab:orange", 3.0: "tab:green", P_INF: "tab:red"}

    def pk_label(p):
        return "p = inf (exp)" if np.isinf(p) else {0.0: "p = 0 (log)", 1.0: "p = 1 (hyperbola)"}.get(p, f"p = {p:+.1f}")

    return d2_cases, pk_cases, pk_color, pk_label


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### メンズールそのものを比べる

    $d_2$ を 4 通りにし(上の入力の値と、直線との差の 3・5・7 割)、それぞれで同じ 3 点を通る $p$ = −0.5、0(log 型)、1(双曲線)、∞(指数)の形を重ねる。
    上の段が $D(x)$ の全体、中の段が入口の近く($x \le 100$)の拡大、下の段が log 型との差(縦軸は 4 つでそろえてある)。
    黒い点は 3 点、破線は直線のテーパー。
    """)


@app.cell
def _(L, L2, d0, d1, d2_cases, d_phi, k_3pt, lin, np, pk_cases, pk_color, pk_label, plt, xx):
    figS, axS = plt.subplots(3, len(d2_cases), figsize=(4 * len(d2_cases), 10), sharey="row")
    _ytop = d0
    for _j, _d2 in enumerate(d2_cases):
        _k0 = k_3pt(0.0, _d2)
        _y0 = d_phi(xx, _k0, 0.0)
        _dmax = 0.0
        for _p in pk_cases:
            _k = k_3pt(_p, _d2)
            if _k is None:
                continue
            _y = d_phi(xx, _k, _p)
            _dmax = max(_dmax, float(np.abs(_y - _y0).max()))
            _ytop = max(_ytop, float(_y[xx <= 100].max()))
            for _r in (0, 1):
                axS[_r, _j].plot(xx, _y, color=pk_color[_p], lw=1.2, label=pk_label(_p))
            axS[2, _j].plot(xx, _y - _y0, color=pk_color[_p], lw=1.2)
        for _r in (0, 1):
            axS[_r, _j].plot(xx, lin, "k--", lw=0.6)
            axS[_r, _j].plot([0, L2, L], [d0, _d2, d1], "ko", ms=4)
        axS[0, _j].set_title(f"d2 = {_d2:.2f}, k(log) = {_k0:.3g}\nmax diff from log = {_dmax:.3f} mm", fontsize=10)
        axS[1, _j].set_xlim(0, 100)
        axS[2, _j].axhline(0, color="k", lw=0.6)
        axS[2, _j].set_xlabel("x [mm] from the mouthpiece exit")
    axS[1, 0].set_ylim(d0 - 0.1, _ytop + 0.1)
    axS[0, 0].set_ylabel("D [mm]")
    axS[1, 0].set_ylabel("D [mm] (entry, x <= 100)")
    axS[2, 0].set_ylabel("D - D_log [mm]")
    axS[0, 0].legend(fontsize=8)
    for _ax in axS.flat:
        _ax.grid(True, lw=0.3)
    figS.tight_layout()
    figS


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    既定の $d_2$(左端)では 4 つの形が重なって見分けられず、差は 0.02 mm ほど。
    $d_2$ を太くすると、入口の近くで形が分かれる。log 型が入口で最も急に開き、$p$ が大きいほど入口の開きがゆるく、その先で追いつく。
    $p = -0.5$ は膨らみが大きいと 3 点を通せない(線がない)。

    ### $d_2$ を連続に動かす

    同じことを $d_2$ について連続に見る。(a) log 型の $k$、(b) 同じ 3 点を通る形の log 型との差の最大、(c) 入口の傾き $D'(0)$。
    点線の縦線は上の図の 4 つの $d_2$、実線は上の入力の $d_2$。
    """)


@app.cell
def _(L, L2, P_INF, d0, d1, d2, d2_cases, d_phi, k_3pt, np, pk_color, pk_label, plt, slope0, xx):
    _lin2 = d0 + (d1 - d0) * L2 / L
    _d2s = np.linspace(_lin2 + 0.02 * (d1 - _lin2), _lin2 + 0.75 * (d1 - _lin2), 60)
    figK, axK = plt.subplots(1, 3, figsize=(15, 4.2))
    _klog = np.array([k_3pt(0.0, _v) for _v in _d2s])
    axK[0].semilogy(_d2s, _klog, color="k")
    axK[0].set_title("(a) k of the log type (L / distance to the pole)", fontsize=10)
    for _p in [-0.5, 0.0, 0.5, 1.0, 3.0, P_INF]:
        _dd, _sl = [], []
        for _v, _k0 in zip(_d2s, _klog):
            _k = k_3pt(_p, _v)
            _dd.append(np.nan if _k is None else np.abs(d_phi(xx, _k, _p) - d_phi(xx, _k0, 0.0)).max())
            _sl.append(np.nan if _k is None else slope0(_k, _p))
        if _p != 0.0:
            axK[1].semilogy(_d2s, _dd, color=pk_color[_p], label=pk_label(_p))
        axK[2].plot(_d2s, _sl, color=pk_color[_p], label=pk_label(_p))
    axK[1].set_title("(b) max |D_p - D_log| through the same 3 points [mm]", fontsize=10)
    axK[1].legend(fontsize=8)
    axK[2].axhline(0.03, color="k", lw=0.6, ls="--")
    axK[2].text(_d2s[0], 0.031, "shank taper 0.03", fontsize=8)
    axK[2].set_title("(c) slope at the mouthpiece exit D'(0)", fontsize=10)
    axK[2].set_ylim(0, 0.1)
    axK[2].legend(fontsize=8)
    for _ax in axK:
        for _v in d2_cases:
            _ax.axvline(_v, color="gray", lw=0.6, ls=":")
        _ax.axvline(d2, color="k", lw=0.6)
        _ax.set_xlabel(f"d2 at L2 = {L2:g} [mm]")
        _ax.grid(True, which="both", lw=0.3)
    figK.tight_layout()
    figK


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    $d_2$ を太くすると、log 型の $k$ は急に大きくなり、$p$ による形の差もそれにつれて大きくなる(既定の条件の値は表を参照)。

    - 膨らみが小さい(既定の $d_2$ = 9.6、$h$ = 0.4、$k \approx 1$)うちは、3 点で形がほぼ決まり、log 型 1 つで足りる。
    - $d_2$ = 9.8(直線との差の 2 割、$k \approx 2$)で、$p \ge 0$ の差は 0.05 mm ほどになる。
    - 膨らみが大きくなり $k$ が 10 を超えると、極が入口から数十 mm 以内に来て、ベルと同じ状態になる。
      3 点を通しても $p$ によって 0.2 mm 以上ずれ、入口の傾き $D'(0)$ は log 型と双曲線で 1.5〜2.5 倍違う。
      log 型は極が最も入口に近く、入口で急に開く(ベルで縁がほぼ垂直になったのと同じ)。$p < 0$ の側は解がなくなる。
    - そうした形は、入口から急に開いてあとはほぼ円筒に近い吹込管になる。使うなら、ベルの縁の角度と同じく、
      入口の傾き(シャンクのテーパー 0.03 とのつながりなど)を 4 つ目の条件として与え、$p$ で合わせることになる。

    「log 型 1 つで足りる」は、膨らみが小さく $k$ が数以下の吹込管についての結論。
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 膨らみの程度を測る: ROC 曲線との類比と KL ダイバージェンス

    中間点 $(L_2, d_2)$ を与えたとき、膨らみがどの程度か(上の節で $p$ が効くかどうか)を 1 つの数で測りたい。
    両端の径で割った $\varphi(u)$ は、(0, 0) から (1, 1) へ単調に増える上に凸の曲線で、ROC 曲線と同じ形をしている。

    ### ROC 曲線との対応

    ROC 曲線は、陽性と陰性を判定するときの、しきい値を動かしたときの偽陽性率(横軸)と真陽性率(縦軸)の曲線。
    対角線はでたらめな判定で、判定がよく効くほど曲線が左上に膨らむ。

    | ROC 曲線 | 吹込管 |
    |---|---|
    | 偽陽性率 FPR | $u = x/L$ |
    | 真陽性率 TPR | $\varphi = (D - d_0)/(d_1 - d_0)$ |
    | 対角線(でたらめな判定) | 直線のテーパー |
    | 曲線の傾き = 尤度比(陽性と陰性の密度の比) | $\varphi'(u)$ = 直線のテーパーに対する傾きの比 $D'/\big((d_1 - d_0)/L\big)$ |
    | Youden の $J = \max(\mathrm{TPR} - \mathrm{FPR})$ | 膨らみ $h/(d_1 - d_0)$ |
    | AUC − 1/2(曲線と対角線の間の面積) | 直線のテーパーとの間の面積を $L\,(d_1 - d_0)$ で割った値 |
    | 陽性と陰性の分布の KL ダイバージェンス | $\displaystyle \mathrm{KL} = \int_0^1 \varphi' \ln \varphi'\,du$ |

    ### KL ダイバージェンス

    2 つの確率分布 $P$、$Q$(密度 $p$、$q$)の **Kullback–Leibler ダイバージェンス**は

    $$
    \mathrm{KL}(P \,\|\, Q) = \int p(x) \ln \frac{p(x)}{q(x)}\,dx
    $$

    で、$P$ が $Q$ からどれだけ違うかを表す。0 以上で、$P = Q$ のときだけ 0。単位は nat(自然対数のとき)。
    「$P$ に従うデータを見たとき、$Q$ ではなく $P$ だと判る手がかり(対数尤度比)の平均」と読める。
    ROC 曲線では、傾きが尤度比 $p/q$ なので、$\int_0^1 \varphi' \ln \varphi'\,du$ が陽性と陰性の分布の KL にあたる。

    吹込管では $\varphi'$ が直線のテーパーに対する傾きの比なので、$\mathrm{KL} = \int_0^1 \ln \varphi'\,d\varphi$ は
    「径の増え方で重みを付けた、傾きの比の対数の平均」。直線のテーパーで 0、膨らむほど大きくなる。
    log 型($\varphi' = k/\big((1+ku)\,s\big)$、$s = \ln(1+k)$)では $\varphi$ で積分すると閉じた形になる:

    $$
    \mathrm{KL}_{\log} = \int_0^1 \left(\ln\frac{k}{s} - s\,\varphi\right) d\varphi = \ln\frac{k}{\ln(1+k)} - \frac{\ln(1+k)}{2}
    $$

    膨らみが小さいときは $\varphi \approx u + c\,u(1-u)$ で、$J = c/4$、$\mathrm{KL} \approx c^2/6 = \tfrac{8}{3}J^2$。

    ### 中間点ごとの値

    上の節と同じ $d_2$ について、log 型で 3 点を通したときの $J$、AUC、KL と、同じ 3 点を通る双曲線・指数の形の KL、
    log 型と双曲線の差を並べる。最後の行は比べるためのベル(`mensur/bell/three_point_forms.py` の make_bell の条件、3 点は縁・$x$ = 120・$x$ = 850)。
    """)


@app.cell
def _(L, L2, P_INF, d0, d1, d2, k_for, np, phi, quad):
    def dphi(u, k, p):
        """φ_p'(u; k)"""
        _u = np.asarray(u, dtype=float)
        if np.isinf(p):
            return -k * np.exp(-k * _u) / np.expm1(-k)
        if abs(p) < 1e-12:
            return k / ((1.0 + k * _u) * np.log1p(k))
        return -p * k * (1.0 + k * _u) ** (-p - 1.0) / np.expm1(-p * np.log1p(k))

    def kl_div(k, p):
        """KL = ∫ φ' ln φ' du(log 型は閉じた形)"""
        if abs(p) < 1e-12:
            _s = np.log1p(k)
            return float(np.log(k / _s) - _s / 2.0)

        def _f(u):
            _g = dphi(u, k, p)
            return _g * np.log(_g)

        return quad(_f, 0.0, 1.0, limit=500, epsabs=1e-13, epsrel=1e-11, points=[min(0.5, 1.0 / k)])[0]

    def k_pt(p, u2_, t2_):
        try:
            return k_for(lambda k: float(phi(u2_, k, p)), t2_)
        except ValueError:
            return None

    _lin2 = d0 + (d1 - d0) * L2 / L
    _d2s = sorted({round(d2, 2)} | {round(_lin2 + (d1 - _lin2) * _f, 2) for _f in [0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7]})
    # (名前, u2, φ(u2), 両端の径の差 [mm])
    kl_cases = [(f"吹込管 d2 = {_v:.2f}", L2 / L, (_v - d0) / (d1 - d0), d1 - d0) for _v in _d2s]
    kl_cases.append(("ベル(make_bell の条件)", 120.0 / 850.0, (300.0 - 65.0) / (300.0 - 16.0), 300.0 - 16.0))
    _uu = np.linspace(0.0, 1.0, 200001)
    kl_rows = []
    for _nm, _u2, _t2, _span in kl_cases:
        _k0, _k1, _ke = k_pt(0.0, _u2, _t2), k_pt(1.0, _u2, _t2), k_pt(P_INF, _u2, _t2)
        _f0 = phi(_uu, _k0, 0.0)
        kl_rows.append(
            dict(
                name=_nm,
                e=_t2 - _u2,
                J=float((_f0 - _uu).max()),
                auc=float(np.trapezoid(_f0, _uu)),
                kl0=kl_div(_k0, 0.0),
                kl1=kl_div(_k1, 1.0),
                kle=kl_div(_ke, P_INF),
                dh=float(np.abs(phi(_uu, _k1, 1.0) - _f0).max()),
                de=float(np.abs(phi(_uu, _ke, P_INF) - _f0).max()),
                span=_span,
                k0=_k0,
            )
        )
    return kl_cases, kl_rows


@app.cell
def _(d2, kl_rows, mo):
    _rows = []
    for _r in kl_rows:
        _mk = "**" if _r["name"] == f"吹込管 d2 = {d2:.2f}" else ""
        _rows.append(
            f"| {_mk}{_r['name']}{_mk} | {_r['e']:.4f} | {_r['J']:.4f} | {_r['auc']:.4f} | {_r['kl0']:.4f} | {8 / 3 * _r['J'] ** 2:.4f} | "
            f"{_r['kl1']:.4f} / {_r['kle']:.4f} | {_r['dh'] * _r['span']:.4f} | {_r['dh'] / _r['kl0']:.3f} |"
        )
    mo.md(
        "太字は上の入力の $d_2$。KL の単位は nat。\n\n"
        "| 中間点 | φ(u2) − u2 | Youden の J(= h/(d1 − d0)) | AUC | KL(log 型) | 8/3·J² | KL(双曲線 / 指数) | log 型と双曲線の差 [mm] | 差/(d1 − d0)/KL(log 型) |\n"
        "|---|---|---|---|---|---|---|---|---|\n" + "\n".join(_rows)
    )


@app.cell
def _(kl_cases, kl_rows, np, phi, plt):
    figR, axR = plt.subplots(1, 2, figsize=(12, 5.5))
    _uu = np.linspace(0.0, 1.0, 2001)
    _show = [0, 2, 4, 6, len(kl_cases) - 2]
    for _i, ((_nm, _u2, _t2, _sp), _r) in enumerate(zip(kl_cases, kl_rows)):
        _bell = _i == len(kl_cases) - 1
        if _i in _show or _bell:
            _lb = ("bell (make_bell)" if _bell else f"mouthpipe d2 = {_nm.split('= ')[1]}") + f", KL = {_r['kl0']:.3f}"
            axR[0].plot(_uu, phi(_uu, _r["k0"], 0.0), "k" if _bell else "-", lw=1.4, label=_lb)
            axR[0].plot([_u2], [_t2], "ko", ms=3)
    axR[0].plot([0, 1], [0, 1], "k--", lw=0.6)
    axR[0].set_aspect("equal")
    axR[0].set_xlim(0, 1)
    axR[0].set_ylim(0, 1)
    axR[0].set_xlabel("u = x / L   (ROC: false positive rate)")
    axR[0].set_ylabel("phi = (D - d0)/(d1 - d0)   (ROC: true positive rate)")
    axR[0].set_title("log type through the 3 points, as an ROC curve", fontsize=10)
    axR[0].legend(fontsize=8, loc="lower right")
    _mp = kl_rows[:-1]
    _kl = np.array([_r["kl0"] for _r in _mp])
    axR[1].loglog(_kl, [_r["dh"] for _r in _mp], "o-", color="tab:orange", label="mouthpipe: |hyperbola - log|")
    axR[1].loglog(_kl, [_r["de"] for _r in _mp], "s-", color="tab:red", label="mouthpipe: |exp - log|")
    _b = kl_rows[-1]
    axR[1].loglog([_b["kl0"]], [_b["dh"]], "o", color="tab:orange", mfc="none", ms=9, label="bell: |hyperbola - log|")
    axR[1].loglog([_b["kl0"]], [_b["de"]], "s", color="tab:red", mfc="none", ms=9, label="bell: |exp - log|")
    _g = np.geomspace(1e-3, 5.0, 10)
    for _c in [0.1, 0.3]:
        axR[1].loglog(_g, _c * _g, "k:", lw=0.7)
        axR[1].text(_g[-1], _c * _g[-1], f" {_c:g} KL", fontsize=8, va="center")
    axR[1].set_xlabel("KL of the log type through the 3 points [nat]")
    axR[1].set_ylabel("max shape difference / (d1 - d0)")
    axR[1].set_title("how much p matters vs. KL", fontsize=10)
    axR[1].grid(True, which="both", lw=0.3)
    axR[1].legend(fontsize=8)
    figR.tight_layout()
    figR


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    - KL は、中間点が直線から離れるほど大きくなる。既定の中間点で 0.022 nat、ベルは 3.2 nat(log 型で通した値)。
      膨らみが小さいうちは $\tfrac{8}{3}J^2$ とよく合い、$p$ による違い(双曲線・指数で通した KL)も小さい。
    - 同じ 3 点を通る形の $p$ による差(両端の径の差で割った値)は、吹込管からベルまで、おおむね KL に比例する
      (log 型と双曲線の差で KL の 0.1〜0.18 倍、log 型と指数の形の差で 0.15〜0.29 倍)。
      したがって、中間点を与えたら log 型の閉じた形で KL を計算し、

      $$
      p \text{ による形の差} \approx (0.1 \sim 0.3) \times \mathrm{KL} \times (d_1 - d_0)
      $$

      で、log 型 1 つで足りるかの見当がつく。既定の条件では KL = 0.0225 で 0.009〜0.028 mm(実際は双曲線 0.012 mm、指数 0.024 mm)。
    - ROC 曲線では KL が大きいほど判定がよく効く(陽性と陰性がよく分かれる)。吹込管では、径の増え方が入口に偏っているほど KL が大きい。
      ROC 曲線でも、分布の族(正規分布どうし、指数分布どうしなど)の違いは、AUC が 0.5 に近いうちはほとんど曲線の形に出ないが、
      よく分かれるようになると形に出る。上の節の「膨らみが小さいと $p$ が効かない」はこれにあたる。
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## $p$ をどう決めるか

    膨らみが小さい中間点で 3 点を合わせると、$p$ は形にはほとんど効かず、入口の傾きと曲率の配り方を選ぶパラメータになる。決め方の候補は

    - 4 つ目の条件として入口の傾き $D'(0)$ を与える(マウスピースのバックボアや、シャンクのテーパーとのつながり)
    - 曲率の比 $\rho$ を与える(曲がりをどれだけ入口に集めるか)
    - 特に理由がなければ $p = 0$(log 型)。式が最も単純で、3 点の条件がいつも解ける。ただし膨らみが小さい($k$ が数以下)ときに限る

    いずれも音響的に意味があるかは確かめていない。
    """)


if __name__ == "__main__":
    app.run()
