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
    # 吹込管のメンズール: log 型と冪型の比較

    `make_mouthpipe.py` では、吹込管のメンズールを冪型 $D(x) = a\,(x+b)^p$ で表し、形のパラメータ $\mu$ で整理した。
    ここでは、上に凸な吹込管にふさわしいもう一つの関数として log 型

    $$
    D(x) = a \ln(x + b) + c
    $$

    を考え、パラメータを振ったときの形を冪型と比べる。

    $x$ はマウスピースの出口(差し込んだマウスピースの先端)からの芯線に沿った長さ [mm]、$D$ は内径 [mm]。
    $L$ は広がり終わる位置(太い側)までの長さで、$u = x/L$(0〜1)と書く。条件は冪型と同じ:

    1. $D(0) = d_0$(マウスピースの出口。シャンクの入口の内径 $D_\mathrm{shank}$ と差込長さ $L_\mathrm{insert}$ から $d_0 = D_\mathrm{shank} - 0.03\,L_\mathrm{insert}$)
    2. $D(L) = d_1$(太い側)
    3. $D(L_2) = d_2$(途中の点。3 点で合わせるときだけ使う)

    ## まとめ(見立て): log 型のほうが扱いやすい

    後の節で導く log 型のメンズールは、形のパラメータ $s$ を使って

    $$
    D(x) = d_0 + (d_1 - d_0)\,\frac{\ln\left(1 + (e^{s} - 1)\,u\right)}{s},\qquad u = \frac{x}{L}
    $$

    と書ける。$s = 0$ で直線のテーパー $D = d_0 + (d_1 - d_0)\,u$、$s > 0$ で上に凸(中膨らみ)、$s < 0$ で下に凸。
    途中の点 $D(L_2) = d_2$ で形を決めるときは、$\ln\left(1 + (e^{s} - 1)\,L_2/L\right)/s = (d_2 - d_0)/(d_1 - d_0)$ を満たす $s$ を求める。

    形そのものは、2 つの型でほとんど変わらない。3 点で合わせると差は 0.01 mm 程度で、
    直線からの膨らみをそろえて比べても差は 0.04 mm 以下(膨らみ 1 mm 程度まで)。
    形で優劣がつかないので、式とパラメータの扱いやすさで選べばよく、その点で log 型のほうが扱いやすいと考える。

    1. **式が単純**。両端の径 $d_0, d_1$ が 1 次で入る。
       冪型は $D = d_0\,(d_1/d_0)^{(\cdots)}$ と径の比のべき乗になり、直線になるパラメータの値も $d_1/d_0$ を含む式で決まる。
    2. **パラメータ $s$ の性質がよい**。0 で直線、符号で凸の向きが決まり、$\pm s$ の曲線は点対称。
       形の大きさは $s$ に対して正負どちらの側もほぼ均等に変わる。
       冪型の $\mu$ も 0 で直線・符号で凸の向きが決まるが、均等なのは $\mu > 0$ の側だけで、負の側は頭打ちになる。
    3. **3 点の条件がいつも解ける**。log 型は $d_2$ が $d_0$ と $d_1$ の間なら必ず $s$ が決まる。
       冪型は解ける $d_2$ の範囲が狭く、下に凸の側に限りがある。

    ただし、これは式とパラメータの扱いやすさについての見立てで、音響的な違い(インピーダンスや音程)は調べていない。
    形の差がこの程度なら音響の差も小さいと思われるが、確かめるなら計算で比べる必要がある。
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
    R = d1 / d0
    xx = np.linspace(0.0, L, int(L * 10) + 1)  # 0.1 mm おき
    lin = d0 + (d1 - d0) * xx / L  # 直線のテーパー
    mo.md(f"$d_0$ = **{d0:.4f}**、$L$ = {L:g}、$d_1$ = {d1:g}、$L_2$ = {L2:g}、$d_2$ = {d2:g}、$R = d_1/d_0$ = {R:.6f}")
    return L, L2, R, d0, d1, d2, lin, xx


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## log 型の式

    条件 1 から $c = d_0 - a \ln b$ なので $D = d_0 + a \ln(1 + x/b)$。
    $k = L/b$ と置き、条件 2 から $a = (d_1 - d_0)/\ln(1+k)$。したがって

    $$
    D(x) = d_0 + (d_1 - d_0)\,\varphi(u),\qquad \varphi(u) = \frac{\ln(1 + k\,u)}{\ln(1 + k)}
    $$

    $\varphi$ は冪型を `make_mouthpipe.py` で $k$ の形にしたときと同じ関数。違いは $\varphi$ で補間する量で、

    | 型 | 式 | $\varphi$ で補間する量 |
    |---|---|---|
    | 冪型 | $D = d_0 \left(d_1/d_0\right)^{\varphi(u)}$ | $\ln D$ |
    | log 型 | $D = d_0 + (d_1 - d_0)\,\varphi(u)$ | $D$ |

    また log 型は、4 パラメータの冪型 $a\,(x+b)^p + d$ で $p \to 0$ とした極限
    ($(x+b)^p \approx 1 + p\ln(x+b)$)にあたる。

    ### 形のパラメータ $s = \ln(1+k)$

    $k \to 0$ で $\varphi \to u$(直線)。$-1 < k < 0$ でも式は成り立ち、下に凸になる。そこで

    $$
    s = \ln(1 + k),\qquad
    \varphi(u) = \frac{\ln\left(1 + (e^{s} - 1)\,u\right)}{s}
    $$

    とすると、$s = 0$ で直線、$s > 0$ で上に凸、$s < 0$ で下に凸。さらに

    $$
    \varphi(u; -s) = 1 - \varphi(1 - u;\, s)
    $$

    が成り立つ($\ln(1 + (e^{-s}-1)u) = -s + \ln(1 + (e^{s}-1)(1-u))$ から)。
    $\pm s$ の曲線は直線のテーパーの中点について点対称で、上に凸と下に凸が同じ形の裏返しになる。

    ### 3 点の条件

    条件 3 は $\varphi(L_2/L) = r$、$r = (d_2 - d_0)/(d_1 - d_0)$(`make_mouthpipe.py` の 4 パラメータの節の $r$)。
    $\varphi(L_2/L)$ は $s$ について単調に増え、$s \to -\infty$ で 0、$s \to \infty$ で 1 なので、$0 < r < 1$ なら $s$ がただ一つ決まる。

    ### 冪型(比べる相手)

    $$
    D(x) = d_0\,R^{\varphi(u)},\qquad \varphi(u) = \frac{\ln\left(1 + (R-1)\,e^{\mu}\,u\right)}{\ln\left(1 + (R-1)\,e^{\mu}\right)},\qquad R = \frac{d_1}{d_0}
    $$

    $\mu = \ln\left(k/(R-1)\right)$ で、$\mu = 0$ で直線、$\mu > 0$ で上に凸、$\mu < 0$ で下に凸(導出は `make_mouthpipe.py`)。
    3 点の条件は $\varphi(L_2/L) = \ln(d_2/d_0)/\ln R$ で、右辺は $L_2/L$ と 1 の間になければならない。

    形の大きさは、直線のテーパーからの最大のずれ $h$(上に凸なら正)で比べる。
    """)


@app.cell
def _(L, R, brentq, d0, d1, lin, np, xx):
    def d_log(x, s):
        """log 型: D = d0 + (d1 - d0) ln(1 + (e^s - 1) u) / s"""
        _u = np.asarray(x, dtype=float) / L
        if abs(s) < 1e-12:
            return d0 + (d1 - d0) * _u
        return d0 + (d1 - d0) * np.log1p(np.expm1(s) * _u) / s

    def d_pow(x, mu):
        """冪型: D = d0 R^φ(u)、k = (R - 1) e^μ"""
        _u = np.asarray(x, dtype=float) / L
        _k = (R - 1.0) * np.exp(mu)
        return d0 * R ** (np.log1p(_k * _u) / np.log1p(_k))

    def dev_max(y):
        """直線のテーパーからの最大のずれ h(符号付き)と、その位置"""
        _dv = y - lin
        _i = int(np.abs(_dv).argmax())
        return float(_dv[_i]), float(xx[_i])

    def slope0(f, prm):
        """x = 0 での傾き(前進差分、0.001 mm)"""
        return float((f(1e-3, prm) - f(0.0, prm)) / 1e-3)

    def fit_log(L2, d2):
        """3 点目 D(L2) = d2 を満たす s"""
        return brentq(lambda s: float(d_log(L2, s)) - d2, -50.0, 50.0, xtol=1e-14)

    def fit_pow(L2, d2):
        """3 点目 D(L2) = d2 を満たす μ"""
        return brentq(lambda m: float(d_pow(L2, m)) - d2, -30.0, 30.0, xtol=1e-14)

    return d_log, d_pow, dev_max, fit_log, fit_pow, slope0


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 実例: log 型で $s$ を振る

    $s$ を −1.0 から 3.0 まで 0.5 ずつ変える。
    """)


@app.cell
def _(L, d_log, dev_max, mo, np, slope0):
    s_list = [-1.0 + 0.5 * i for i in range(9)]
    _rows = []
    for _s in s_list:
        _h, _x = dev_max(d_log(np.linspace(0, L, int(L * 10) + 1), _s))
        _rows.append(
            f"| {_s:+.1f} | {np.expm1(_s):.4g} | {_h:+.4f} | " + ("–" if _s == 0 else f"{_x:.1f}") + f" | {slope0(d_log, _s):.5f} |"
        )
    mo.md("| s | k | h | h の位置 x | D'(0) |\n|---|---|---|---|---|\n" + "\n".join(_rows))
    return (s_list,)


@app.cell
def _(L, L2, d0, d1, d2, d_log, lin, plt, s_list, xx):
    fig_log, ax_log = plt.subplots(2, 1, figsize=(8, 7), sharex=True)
    for _s in s_list:
        _y = d_log(xx, _s)
        ax_log[0].plot(xx, _y, label=f"s = {_s:+.1f}")
        ax_log[1].plot(xx, _y - lin)
    ax_log[0].plot([0, L2, L], [d0, d2, d1], "ko")
    ax_log[0].set_ylabel("D [mm]")
    ax_log[0].legend(fontsize=8, ncol=2)
    ax_log[1].set_ylabel("D - linear taper [mm]")
    ax_log[1].set_xlabel("x [mm] from the mouthpiece exit")
    for _ax in ax_log:
        _ax.grid(True)
    fig_log


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    $\pm s$ で $h$ の大きさが等しく、下の段の曲線は中点について点対称になる。

    ## 実例: パラメータと形の大きさ

    log 型の $s$ と冪型の $\mu$ を同じ範囲で動かし、$h$ の変わり方を比べる。
    """)


@app.cell
def _(d_log, d_pow, dev_max, np, plt, xx):
    _t = np.linspace(-3.0, 4.0, 141)
    _h_log = [dev_max(d_log(xx, _v))[0] for _v in _t]
    _h_pow = [dev_max(d_pow(xx, _v))[0] for _v in _t]
    fig_h, ax_h = plt.subplots(figsize=(8, 4))
    ax_h.plot(_t, _h_log, label="log type (parameter s)")
    ax_h.plot(_t, _h_pow, label="power type (parameter mu)")
    ax_h.axhline(0, color="k", lw=0.6)
    ax_h.axvline(0, color="k", lw=0.6)
    ax_h.set_xlabel("s or mu")
    ax_h.set_ylabel("h [mm]")
    ax_h.grid(True)
    ax_h.legend()
    fig_h


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    log 型の $s$ は、0 を挟んで点対称で、$h$ がほぼ一定の割合で増える。
    冪型の $\mu$ は、正の側はほぼ均等だが、負の側は指数の形 $D = d_0 R^u$ に近づいて頭打ちになる。
    また同じ値のパラメータでは、log 型のほうが形の変化が大きい。

    ## 実例: 同じ $h$ どうしで比べる

    冪型の $\mu$ を 0.5〜3.0 で選び、$h$ が等しくなる log 型の $s$ を求めて形を比べる。
    """)


@app.cell
def _(brentq, d_log, d_pow, dev_max, mo, np, slope0, xx):
    mu_list = [0.5, 1.0, 1.5, 2.0, 2.5, 3.0]
    pairs = []
    _rows = []
    for _m in mu_list:
        _yp = d_pow(xx, _m)
        _hp = dev_max(_yp)[0]
        _s = brentq(lambda s: dev_max(d_log(xx, s))[0] - _hp, 1e-6, 20.0, xtol=1e-10)
        _yl = d_log(xx, _s)
        _dd = _yl - _yp
        _i = int(np.abs(_dd).argmax())
        pairs.append((_m, _s))
        _rows.append(
            f"| {_m:.1f} | {_s:.4f} | {_hp:.4f} | {dev_max(_yp)[1]:.1f} / {dev_max(_yl)[1]:.1f} | "
            f"{_dd[_i]:+.4f}(x = {xx[_i]:.1f}) | {slope0(d_pow, _m):.5f} / {slope0(d_log, _s):.5f} |"
        )
    mo.md(
        "| μ(冪型) | s(log 型) | h | h の位置 x(冪 / log) | log − 冪 の最大 | D'(0)(冪 / log) |\n"
        "|---|---|---|---|---|---|\n" + "\n".join(_rows)
    )
    return (pairs,)


@app.cell
def _(d_log, d_pow, pairs, plt, xx):
    fig_pair, ax_pair = plt.subplots(figsize=(8, 4))
    for _m, _s in pairs:
        ax_pair.plot(xx, d_log(xx, _s) - d_pow(xx, _m), label=f"mu = {_m:.1f} / s = {_s:.3f}")
    ax_pair.axhline(0, color="k", lw=0.6)
    ax_pair.set_xlabel("x [mm] from the mouthpiece exit")
    ax_pair.set_ylabel("D_log - D_power [mm]")
    ax_pair.grid(True)
    ax_pair.legend(fontsize=8)
    fig_pair


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    同じ $h$ でも、log 型は冪型より入口側が細く、膨らみの位置が太い側に寄る(入口の傾き $D'(0)$ が小さい)。
    差は $h$ が大きいほど大きい。

    ## 実例: 3 点で合わせて比べる
    """)


@app.cell
def _(
    L,
    L2,
    d0,
    d1,
    d2,
    d_log,
    d_pow,
    dev_max,
    fit_log,
    fit_pow,
    mo,
    np,
    plt,
    slope0,
    xx,
):
    s_fit = fit_log(L2, d2)
    mu_fit = fit_pow(L2, d2)
    _yl = d_log(xx, s_fit)
    _yp = d_pow(xx, mu_fit)
    _dd = _yl - _yp
    _i = int(np.abs(_dd).argmax())
    fig_fit, ax_fit = plt.subplots(2, 1, figsize=(8, 7), sharex=True)
    ax_fit[0].plot(xx, _yp, label=f"power (mu = {mu_fit:.4f})")
    ax_fit[0].plot(xx, _yl, "--", label=f"log (s = {s_fit:.4f})")
    ax_fit[0].plot([0, L], [d0, d1], "k:", lw=0.8, label="linear taper")
    ax_fit[0].plot([0, L2, L], [d0, d2, d1], "ko")
    ax_fit[0].set_ylabel("D [mm]")
    ax_fit[0].legend()
    ax_fit[1].plot(xx, _dd)
    ax_fit[1].set_ylabel("D_log - D_power [mm]")
    ax_fit[1].set_xlabel("x [mm] from the mouthpiece exit")
    for _ax in ax_fit:
        _ax.grid(True)
    mo.vstack(
        [
            mo.md(
                f"| 型 | パラメータ | h | h の位置 x | D'(0) |\n|---|---|---|---|---|\n"
                f"| 冪型 | μ = {mu_fit:.6f} | {dev_max(_yp)[0]:.4f} | {dev_max(_yp)[1]:.1f} | {slope0(d_pow, mu_fit):.5f} |\n"
                f"| log 型 | s = {s_fit:.6f} | {dev_max(_yl)[0]:.4f} | {dev_max(_yl)[1]:.1f} | {slope0(d_log, s_fit):.5f} |\n\n"
                f"log − 冪 の最大: **{_dd[_i]:+.4f} mm**(x = {xx[_i]:.1f})"
            ),
            fig_fit,
        ]
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    3 点で合わせると、2 つの型の差は 0.01 mm 程度で、形はほぼ同じになる。
    3 点を決めれば形がほぼ決まるのは、`make_mouthpipe.py` の 4 パラメータの節で見たことと同じ。
    型の違いが効くのは、3 点目を与えずにパラメータで形を選ぶとき(上の 2 つの実例)。
    """)


if __name__ == "__main__":
    app.run()
