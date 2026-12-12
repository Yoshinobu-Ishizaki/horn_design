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
    # 吹込管のメンズール: 「直線 + log」と「log + 直線」を両端にもつ族

    入口 $p_0 = (0, d_0)$、途中 $p_2 = (L_2, d_2)$、出口 $p_1 = (L, d_1)$ を通る吹込管で、次の 2 つを両極端とする族を作る。

    - **A**: $p_0$–$p_2$ が直線、$p_2$–$p_1$ が log 型
    - **B**: $p_0$–$p_2$ が log 型、$p_2$–$p_1$ が直線

    $p_2$ では傾き $D'$ がつながる(C1)とする。つながりを課さないと、直線に任意の log をつなげられて、両極端が 1 つに決まらない。
    $x$ はマウスピースの出口からの芯線に沿った長さ [mm]、$D$ は内径 [mm]。条件は `compare_log_power.py`・`phi_family.py` と同じ。

    ## まとめ(見立て)

    1. **$w = 1/D'$(傾きの逆数)で見ると、両極端が同じ族に入る**。log 型 $D = d_0 + (d_1-d_0)\ln(1+ku)/\ln(1+k)$ は $1/D'$ が $x$ の 1 次式、
       直線は $1/D'$ が一定。そこで $w$ を「$p_2$ で折れる連続な折れ線」とし、
       $$ w'(x) = \alpha\ (x < L_2),\qquad w'(x) = \beta\ (x > L_2),\qquad \alpha, \beta \ge 0 $$
       とすると、各区間は log 型(または直線)になる。3 点と C1 で自由度が 1 つ残り、それを
       $$ t = \frac{\alpha - \beta}{\alpha + \beta} \in [-1, 1] $$
       で表す。**$t = -1$ が A、$t = +1$ が B、$t = 0$ が 3 点を通る 1 本の log 型**(`compare_log_power.py` の $s$)。
    2. **$w'$ は曲がりの強さ**。$D'' = -w'/w^2$ なので、$w'$ は傾きで割った曲率 $-D''/D'^2$。log 型はこれが一定の形で、
       この族は「その一定値を $p_2$ の前後で別々にしたもの」。$t$ は $p_2$ の前後で曲がりをどちらに寄せるかを表す。
    3. **$t \ne 0$ は C1 だが C2 ではない**。$p_2$ で曲率が $D''(L_2^-)/D''(L_2^+) = \alpha/\beta$ に跳ぶ。両極端は片側の曲率が 0 なので、跳びは避けられない。
       なめらかにしたいときは、$w'$ の段差をなめらかな段(tanh など)にすればよい(ここでは作っていない)。
    4. **解ける条件**: $r = (d_2-d_0)/(d_1-d_0) > L_2/L$($p_2$ が直線のテーパーより上)なら、どの $t \in [-1,1]$ にもただ 1 つ解がある。
    5. **既定の条件で、膨らみの頂点は $x$ = 114〜227 を動く**(中央は 225)。`phi_family.py` の $\varphi_p$ ではどの $p$ でも頂点が入口側に残ったが、
       この族の $t = -1$ では中央に届く。入口の傾き $D'(0)$ は 0.0116〜0.0177(log 型 0.0136)、log 型との径の差は最大 0.13 mm($t = +1$)。
       膨らみの大きさ $h$ は $t$ について単調でない($t \approx 0.5$ で最小)。
    6. $t < -1$($\alpha < 0$、前の区間が下に凸)まで広げれば頂点はさらに出口側へ動くが、ここでは扱わない。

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
    mo.vstack([d_shank, l_insert, L_in, d1_in, L2_in, d2_in])
    return L2_in, L_in, d1_in, d2_in, d_shank, l_insert


@app.cell
def _(L2_in, L_in, d1_in, d2_in, d_shank, l_insert, mo, np):
    d0 = d_shank.value - 0.03 * l_insert.value  # マウスピースの出口の内径(シャンクのテーパー率 0.03)
    L, d1, L2, d2 = L_in.value, d1_in.value, L2_in.value, d2_in.value
    xx = np.linspace(0.0, L, int(L * 10) + 1)  # 0.1 mm おき
    lin = d0 + (d1 - d0) * xx / L  # 直線のテーパー
    r = (d2 - d0) / (d1 - d0)
    mo.md(
        f"$d_0$ = **{d0:.4f}**、$L$ = {L:g}、$d_1$ = {d1:g}、$L_2$ = {L2:g}、$d_2$ = {d2:g}、"
        f"$r$ = {r:.6f}(直線なら $L_2/L$ = {L2 / L:.6f})"
        + ("" if r > L2 / L else "  \n**$r \\le L_2/L$ なので、上に凸の解はない**")
    )
    return L, L2, d0, d1, d2, lin, r, xx


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 式

    ### 1 区間の積分

    $w = w_a + a\,\xi$($\xi$ は区間の始点からの長さ)のとき

    $$
    \Delta D(\xi) = \int_0^{\xi} \frac{d\xi'}{w_a + a\,\xi'} = \frac{\ln(1 + a\,\xi/w_a)}{a}\quad(a = 0 \text{ なら } \xi/w_a)
    $$

    区間の長さ $\ell$、径の増え $\Delta$ で書き直すと $s = a\Delta$ として
    $\Delta D = \Delta\,\ln\!\left(1 + (e^{s}-1)\,\xi/\ell\right)/s$ で、これは `compare_log_power.py` の log 型そのもの。
    前の区間は $s_1 = \alpha\,(d_2 - d_0)$、後の区間は $s_2 = \beta\,(d_1 - d_2)$ で、A は $s_1 = 0$、B は $s_2 = 0$。

    ### 3 点と C1 の条件

    $\Delta_1 = d_2 - d_0$、$\Delta_2 = d_1 - d_2$、$\ell_1 = L_2$、$\ell_2 = L - L_2$ とする。

    1. 前の区間 $\ln(1 + \alpha\ell_1/w_0)/\alpha = \Delta_1$ から $w_0 = \alpha\ell_1/(e^{\alpha\Delta_1} - 1)$($\alpha = 0$ なら $\ell_1/\Delta_1$)
    2. $p_2$ での $w$ の連続(= $D'$ の連続)から $w_2 = w_0 + \alpha\ell_1$
    3. 後の区間 $\ln(1 + \beta\ell_2/w_2)/\beta = \Delta_2$

    $\alpha = g(1+t)$、$\beta = g(1-t)$ と置けば、$t$ を決めたとき未知数は $g$ だけで、3 を $g$ の 1 次元の根として解く。

    ### 両極端

    - $t = -1$(A): $\alpha = 0$ で $D'(0) = \Delta_1/\ell_1$。後の区間は、始点の傾きがこの値の log 型
    - $t = +1$(B): $\beta = 0$ で $D'(L) = \Delta_2/\ell_2$。前の区間は、終点の傾きがこの値の log 型
    - $t = 0$: $\alpha = \beta$ で $w$ は全体で 1 次式、つまり 3 点を通る 1 本の log 型で、$s = g\,(d_1 - d_0)$

    ### 解ける条件

    $w$ は増えるので $D'$ は減り(上に凸)、前の区間の平均の傾き $\Delta_1/\ell_1$ は後の区間の $\Delta_2/\ell_2$ より大きい。
    これは $r > L_2/L$ と同じ。逆にこれが成り立てば、両極端の log 型は `compare_log_power.py` の 3 点の条件と同じ理由で必ず解け、
    途中の $t$ も下の数値の確認のとおり $g$ がただ 1 つ決まる。
    """)


@app.cell
def _(L, L2, brentq, d0, d1, d2, np, r):
    D1, D2, l1, l2 = d2 - d0, d1 - d2, L2, L - L2

    def seg(xi, w, a):
        """w = w_a + a ξ の区間で、始点から ξ までの径の増え"""
        _xi = np.asarray(xi, dtype=float)
        return _xi / w if abs(a) < 1e-15 else np.log1p(a * _xi / w) / a

    def w0_of(a):
        return l1 / D1 if abs(a) < 1e-15 else a * l1 / np.expm1(a * D1)

    def resid(g, t):
        _a, _b = g * (1 + t), g * (1 - t)
        _w0 = w0_of(_a)
        return float(seg(l2, _w0 + _a * l1, _b)) - D2

    def solve(t):
        """t から (α, β, w0)。解がなければ None"""
        if not (r > L2 / L):
            return None
        try:
            _g = brentq(lambda g: resid(g, t), 1e-12, 50.0, xtol=1e-16, rtol=1e-15, maxiter=500)
        except ValueError:
            return None
        return _g * (1 + t), _g * (1 - t), w0_of(_g * (1 + t))

    def d_hinge(x, sol):
        _a, _b, _w0 = sol
        _x = np.asarray(x, dtype=float)
        _w2 = _w0 + _a * l1
        return np.where(
            _x <= L2,
            d0 + seg(np.minimum(_x, L2), _w0, _a),
            d2 + seg(np.maximum(_x - L2, 0.0), _w2, _b),
        )

    def slopes(sol):
        """D'(0), D'(L2), D'(L)"""
        _a, _b, _w0 = sol
        return 1 / _w0, 1 / (_w0 + _a * l1), 1 / (_w0 + _a * l1 + _b * l2)

    return D1, D2, d_hinge, l1, l2, resid, slopes, solve


@app.cell
def _(D1, D2, L, L2, brentq, d0, d1, d2, d_hinge, l1, l2, mo, np, resid, slopes, solve, xx):
    # 数値での確認
    _sA, _sB, _s0 = solve(-1.0), solve(1.0), solve(0.0)
    _s_log = brentq(
        lambda s: float(d0 + (d1 - d0) * np.log1p(np.expm1(s) * L2 / L) / s) - d2, 1e-9, 50.0, xtol=1e-15
    )
    _y0 = d_hinge(xx, _s0)
    _ylog = d0 + (d1 - d0) * np.log1p(np.expm1(_s_log) * xx / L) / _s_log
    # 途中の t で g の根がただ 1 つか(残差の符号の変わる回数)
    _gg = np.geomspace(1e-6, 50.0, 4001)
    _nroots = max(
        int(np.sum(np.diff(np.sign([resid(g, t) for g in _gg])) != 0)) for t in np.linspace(-1, 1, 41)
    )
    _fine = np.linspace(L2 - 1e-3, L2 + 1e-3, 3)
    _yy = [d_hinge(xx, solve(t)) for t in (-1.0, -0.5, 0.5, 1.0)]
    _ends = max(max(abs(float(y[0]) - d0), abs(float(y[-1]) - d1), abs(float(y[int(L2 * 10)]) - d2)) for y in _yy)
    mo.md(
        f"""
    数値での確認:

    | 項目 | 値 |
    |---|---|
    | $t = 0$ の $g\\,(d_1 - d_0)$ と 3 点の log 型の $s$ | {_s0[0] * (d1 - d0):.10f} / {_s_log:.10f} |
    | $t = 0$ と 3 点の log 型の径の差の最大 | {np.abs(_y0 - _ylog).max():.1e} |
    | $t = -1$ の $D'(0)$ と $\\Delta_1/\\ell_1$ | {slopes(_sA)[0]:.10f} / {D1 / l1:.10f} |
    | $t = +1$ の $D'(L)$ と $\\Delta_2/\\ell_2$ | {slopes(_sB)[2]:.10f} / {D2 / l2:.10f} |
    | $t$ = −1〜1(41 点)で $g$ の根の数の最大 | {_nroots} |
    | 3 点($x = 0, L_2, L$)での径のずれの最大 | {_ends:.1e} |
    | $p_2$ の前後 ±0.001 mm での $D$ の傾きの差($t = 0.5$) | {abs(np.diff(d_hinge(_fine, solve(0.5)))[0] - np.diff(d_hinge(_fine, solve(0.5)))[1]) / 1e-3:.1e} |
    """
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 実例: $t$ を −1 から 1 まで振る
    """)


@app.cell
def _(L, d_hinge, lin, mo, np, slopes, solve, xx):
    t_list = [-1.0, -0.75, -0.5, -0.25, 0.0, 0.25, 0.5, 0.75, 1.0]
    sols = {t: solve(t) for t in t_list}
    _rows = []
    if sols[0.0] is None:
        _out = mo.md("解なし($r \\le L_2/L$)")
    else:
        _y0 = d_hinge(xx, sols[0.0])
        for _t, _sol in sols.items():
            _a, _b, _w0 = _sol
            _y = d_hinge(xx, _sol)
            _dv = _y - lin
            _i = int(_dv.argmax())
            _dd = _y - _y0
            _j = int(np.abs(_dd).argmax())
            _g0, _g2, _gL = slopes(_sol)
            _rho = "∞" if _b == 0 else f"{_a / _b:.3g}"
            _rows.append(
                f"| {_t:+.2f} | {_a:.5f} | {_b:.5f} | {_dv[_i]:.4f} | {xx[_i]:.1f} | {_g0:.5f} | {_g2:.5f} | {_gL:.5f} | {_rho} | {_dd[_j]:+.4f}(x = {xx[_j]:.1f}) |"
            )
        _out = mo.md(
            f"中央 $L/2$ = {L / 2:g}\n\n"
            "| t | α | β | h | h の位置 x | D'(0) | D'(L2) | D'(L) | D''(L2−)/D''(L2+) = α/β | log 型(t = 0)との差 |\n"
            "|---|---|---|---|---|---|---|---|---|---|\n" + "\n".join(_rows)
        )
    _out
    return (sols,)


@app.cell
def _(L, L2, d0, d1, d2, d_hinge, lin, np, plt, sols, xx):
    fig, ax = plt.subplots(3, 1, figsize=(8, 10), sharex=True)
    _y0 = d_hinge(xx, sols[0.0])
    _cm = plt.get_cmap("coolwarm")
    for _t, _sol in sols.items():
        _y = d_hinge(xx, _sol)
        _c = _cm((_t + 1) / 2)
        _lw = 2.0 if _t in (-1.0, 0.0, 1.0) else 1.0
        ax[0].plot(xx, _y - lin, color=_c, lw=_lw, label=f"t = {_t:+.2f}")
        ax[1].plot(xx, _y - _y0, color=_c, lw=_lw)
        _a, _b, _w0 = _sol
        _w = np.where(xx <= L2, _w0 + _a * xx, _w0 + _a * L2 + _b * (xx - L2))
        ax[2].plot(xx, 1 / _w, color=_c, lw=_lw)
    ax[0].plot([L2], [d2 - (d0 + (d1 - d0) * L2 / L)], "ko")
    ax[0].axvline(L / 2, color="k", lw=0.6)
    ax[0].set_ylabel("D - linear taper [mm]")
    ax[0].legend(fontsize=8, ncol=3)
    ax[1].set_ylabel("D - D_log(t=0) [mm]")
    ax[2].set_ylabel("D' = 1/w")
    ax[2].set_xlabel("x [mm] from the mouthpiece exit")
    for _ax in ax:
        _ax.axvline(L2, color="gray", lw=0.6, ls=":")
        _ax.grid(True)
    fig


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    下の段の $D'$ で、$t = -1$ は $p_2$ まで傾きが一定(直線)、$t = +1$ は $p_2$ から傾きが一定。
    $t$ が −1 に近いほど曲がりが $p_2$ より出口側に寄って膨らみの頂点が出口側へ、+1 に近いほど入口側へ動く。

    ## `phi_family.py` の $\varphi_p$ との比べ

    同じ 3 点で、$\varphi_p$ の族($p$ = −0.75〜∞)は膨らみの頂点が入口側に残り、$D'(0)$ は 0.0131〜0.0187、log 型との差は 0.064 mm 以下だった。
    この族は $D'(0)$ を log 型より小さい側(0.0116 まで)にも動かせ、頂点を中央まで動かせる。
    曲率の配り方で言えば、$\varphi_p$ は「入口から出口へなめらかに減る曲率の、減り方」を選び、この族は「$p_2$ の前後での曲がりの割り振り」を選ぶ。
    2 つを組み合わせる(各区間に $\varphi_p$ を使う)こともできるが、ここでは扱わない。
    """)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 実際の形: 3 点を固定したとき、どこまで形を変えられるか

    $t$ を −1〜1 で細かく振り、各 $x$ での径の最大と最小(包絡)を取る。比べるため、`phi_family.py` の $\varphi_p$($p$ = −0.75〜∞、同じ 3 点)の包絡も出す。
    上の段は径そのもの(帯が包絡)、下の段は包絡の幅。
    実寸(縦横同じ縮尺)で描くと、径 8〜12 mm に対して幅 0.2 mm 以下なので、どの形も重なって見分けられない。
    """)


@app.cell
def _(L, L2, brentq, d0, d1, d2, d_hinge, mo, np, solve, xx):
    def _phi(u, k, p):
        _t = np.log1p(k * u)
        if np.isinf(p):
            return np.expm1(-k * u) / np.expm1(-k)
        if abs(p) < 1e-12:
            return _t / np.log1p(k)
        return np.expm1(-p * _t) / np.expm1(-p * np.log1p(k))

    _r = (d2 - d0) / (d1 - d0)
    env_t = np.linspace(-1.0, 1.0, 201)
    Y_t = np.array([d_hinge(xx, solve(_t)) for _t in env_t])
    _Yp = []
    for _p in list(np.linspace(-0.75, 10.0, 44)) + [np.inf]:
        try:
            _k = brentq(lambda k: float(_phi(L2 / L, k, _p)) - _r, 1e-10, 1e12, xtol=1e-14, rtol=1e-14, maxiter=500)
        except ValueError:
            continue
        _Yp.append(d0 + (d1 - d0) * _phi(xx / L, _k, _p))
    Y_p = np.array(_Yp)
    _wt = Y_t.max(0) - Y_t.min(0)
    _wp = Y_p.max(0) - Y_p.min(0)
    _ia, _ib = int(_wt[: int(L2 * 10)].argmax()), int(L2 * 10) + int(_wt[int(L2 * 10) :].argmax())
    _vol = np.trapezoid(np.pi * Y_t**2 / 4, xx, axis=1)
    # 包絡が t の両端で決まるか(各 x で t について単調か)
    _mono = bool(np.all(np.diff(Y_t[:, : int(L2 * 10)], axis=0) >= -1e-12)) and bool(
        np.all(np.diff(Y_t[:, int(L2 * 10) :], axis=0) <= 1e-12)
    )
    mo.md(
        f"""
    | 項目 | この族($t$ = −1〜1) | $\\varphi_p$($p$ = −0.75〜∞) |
    |---|---|---|
    | 包絡の幅の最大($x < L_2$) | **{_wt[_ia]:.4f} mm**(x = {xx[_ia]:.1f}、径の {_wt[_ia] / Y_t[100, _ia] * 100:.2f} %) | {_wp[: int(L2 * 10)].max():.4f} mm |
    | 包絡の幅の最大($x > L_2$) | **{_wt[_ib]:.4f} mm**(x = {xx[_ib]:.1f}、径の {_wt[_ib] / Y_t[100, _ib] * 100:.2f} %) | {_wp[int(L2 * 10) :].max():.4f} mm |
    | 内容積 | {_vol.min() / 1e3:.3f}〜{_vol.max() / 1e3:.3f} cm³(差 {(_vol.max() - _vol.min()) / 1e3:.3f} cm³、{(_vol.max() - _vol.min()) / _vol.mean() * 100:.2f} %) | |

    各 $x$ で径は $t$ について単調か($p_2$ より前で増え、後で減る): **{_mono}**。単調なら包絡は $t = \\pm 1$ の 2 本で決まる。
    """
    )
    return Y_p, Y_t, env_t


@app.cell
def _(L, L2, Y_p, Y_t, d0, d1, d2, d_hinge, lin, np, plt, sols, xx):
    figS, axS = plt.subplots(2, 1, figsize=(9, 8), sharex=True, gridspec_kw={"height_ratios": [2.0, 1.2]})
    axS = [None, *axS]
    _cm = plt.get_cmap("coolwarm")
    # 中: 径そのもの(包絡の帯)
    axS[1].fill_between(xx, Y_t.min(0), Y_t.max(0), color="tab:orange", alpha=0.3, lw=0, label="this family (t = -1..1)")
    axS[1].fill_between(xx, Y_p.min(0), Y_p.max(0), color="0.35", alpha=0.6, lw=0, label="phi_p family (p = -0.75..inf)")
    for _t in (-1.0, 0.0, 1.0):
        axS[1].plot(xx, d_hinge(xx, sols[_t]), color=_cm((_t + 1) / 2) if _t != 0 else "k", lw=1.0, label=f"t = {_t:+.0f}")
    axS[1].plot(xx, lin, "k:", lw=0.8, label="linear taper")
    axS[1].plot([0, L2, L], [d0, d2, d1], "ko", ms=5)
    for _x, _d, _n in ((0, d0, "p0"), (L2, d2, "p2"), (L, d1, "p1")):
        axS[1].annotate(_n, (_x, _d), textcoords="offset points", xytext=(6, -12))
    axS[1].set_ylabel("D [mm]")
    axS[1].legend(fontsize=8, loc="upper left")
    axS[1].grid(True)
    # 下: 包絡の幅
    axS[2].plot(xx, Y_t.max(0) - Y_t.min(0), color="tab:orange", label="this family (t = -1..1)")
    axS[2].plot(xx, Y_p.max(0) - Y_p.min(0), color="0.4", label="phi_p family (p = -0.75..inf)")
    axS[2].set_ylabel("D max - D min [mm]")
    axS[2].set_xlabel("x [mm] from the mouthpiece exit")
    axS[2].legend(fontsize=8)
    axS[2].grid(True)
    for _ax in axS[1:]:
        _ax.axvline(L2, color="gray", lw=0.6, ls=":")
    figS


if __name__ == "__main__":
    app.run()
