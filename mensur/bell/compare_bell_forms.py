import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo
    import matplotlib.pyplot as plt
    import numpy as np
    from scipy.optimize import brentq, fsolve

    return brentq, fsolve, mo, np, plt


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # ベルのメンズール: 冪型と他の関数形の比較

    `make_bell.ipynb` では、ベルのメンズールを冪型(オフセット付きの Bessel ホーン)

    $$
    D(x) = \frac{a}{(x+b)^p} + c
    $$

    で表し、4 つの条件から $a, b, c, p$ を決めた。$x$ はベルの縁(太い側)から芯線に沿った長さ [mm]、$D$ は内径 [mm]。条件は

    1. $D(0) = D_0$(縁の径、300)
    2. $D'(0) = 2\tan(-\theta)$(縁での接線の角度 $\theta$ = 80°。$D$ は直径なので半径の傾きの 2 倍)
    3. $D(L) = D_L$(細い側、$L$ = 850 で 16)
    4. $D(x_2) = D_2$(途中の点、$x_2$ = 120 で 65)

    吹込管では、冪型と log 型は形がほぼ同じで、log 型のほうが扱いやすかった(`mensur/mouthpipe/compare_log_power.py`)。
    ここでは、ベルについても同じ条件で実質同じ形になる、数学的に望ましい別の関数形があるかを調べる。望ましい関数形の条件は次の 2 つとする。

    - **(i) ∞ から有限の値への関数の一部**: 区間 $[x_p, \infty)$ で定義され、$x \to x_p$ で $D \to \infty$、$x \to \infty$ で $D \to D_\infty$(有限の値)となる関数の、$[0, L]$ を切り取った形。
    - **(ii) 至る処で下に凸**: パラメータの符号だけで、$[x_p, \infty)$ の全体で $D'' > 0$ が保証される。

    ## まとめ(見立て): 採用した冪型がそのまま望ましい形で、変える必要はない

    1. **採用した冪型は (i)(ii) を満たす**。$a > 0,\ p > 0$ なら、$x_p = -b$ で $\infty$、$x \to \infty$ で $D \to c$、
       $D'' = a\,p(p+1)(x+b)^{-p-2} > 0$。4 つのパラメータはそれぞれ、極の位置 $-b$、行き着く径 $c$、大きさ $a$、指数 $p$ と意味がはっきりしている。
       (i) を満たすのは $p > 0$ のときで、その境目の $p = 0$ が吹込管の log 型にあたる(log 型は遠くで $-\infty$ へ下がる)。
    2. **(i)(ii) を満たす別の形は、冪型と同じ形にならない**。同じ 4 条件で合わせると、差は小さいものでも 0.3 mm(0.6 %)あり、
       吹込管で「ほぼ同じ」とした 0.01 mm の 30 倍になる。

       | 形 | 冪型との差 |
       |---|---|
       | G: $D = \exp\left(c + a(x+b)^{-p}\right)$ | 0.30 mm |
       | E: $D = a(x+b)^{-p}\,e^{\lambda/(x+b)}$ | 0.89 mm |
       | L: $D = c + a\ln\left(1 + \lambda/(x+b)\right)$(log と双曲線の間) | 2.2 mm |

       (i)(ii) を満たさない形も含めて最も近いのは、$D^{-q}$ を $x$ の 2 次式とする形(0.09 mm)だが、$[0, L]$ の先で再び $\infty$ になる。
    3. **冪型だけが近い理由**: $D - c$ が $(x+b)^{-p}$ のとき、両対数で見た傾き(局所の指数)はどこでも $p$ で一定になる。
       これは、長さの尺度を持たない(拡大しても形が変わらない)関数が冪だけだから。
       ほかの形は固有の長さ $\lambda$ を持ち、局所の指数が $[0, L]$ の中で変わるので、4 条件を合わせても途中の形がずれる。
    4. **数学的に良くできるのは、式の書き方と解き方**。両端の径が 1 次で入る形に書き直すと、吹込管の log 型($p = 0$)や直線($p = -1$)と同じ族になり、
       条件は 1 次元の根探しの入れ子で解ける(`make_bell.ipynb` のような試行と補間は要らない)。

    注意: (i) の $D_\infty = c$ は条件によって負になる($\theta$ = 85° など)。そのときも $[0, L]$ の形は問題ないが、$[x_p, \infty)$ の全体で $D > 0$ とはならない。

    これは形と式についての見立てで、音響的な違い(インピーダンスや音程)は調べていない。
    """)


@app.cell
def _(mo):
    D0_in = mo.ui.number(value=300.0, step=1.0, label="D0(縁の径)")
    th_in = mo.ui.number(value=80.0, step=0.5, label="θ(縁の接線の角度 [deg])")
    L_in = mo.ui.number(value=850.0, step=1.0, label="L(細い側の位置)")
    DL_in = mo.ui.number(value=16.0, step=0.1, label="D_L(細い側の径)")
    x2_in = mo.ui.number(value=120.0, step=1.0, label="x2(途中の位置)")
    D2_in = mo.ui.number(value=65.0, step=0.1, label="D2(途中の径)")
    mo.vstack([D0_in, th_in, L_in, DL_in, x2_in, D2_in])
    return D0_in, D2_in, DL_in, L_in, th_in, x2_in


@app.cell
def _(D0_in, D2_in, DL_in, L_in, mo, np, th_in, x2_in):
    D0, L, DL, x2, D2 = D0_in.value, L_in.value, DL_in.value, x2_in.value, D2_in.value
    S0 = 2.0 * np.tan(-np.radians(th_in.value))  # 縁での D の傾き
    xx = np.linspace(0.0, L, int(L * 10) + 1)  # 0.1 mm おき
    mo.md(
        f"$D_0$ = {D0:g}、$D'(0)$ = {S0:.6f}、$L$ = {L:g}、$D_L$ = {DL:g}、$x_2$ = {x2:g}、$D_2$ = {D2:g}\n\n"
        f"正規化した条件: $\\sigma = -D'(0)\\,L/(D_0 - D_L)$ = **{-S0 * L / (D0 - DL):.4f}**、"
        f"$u_2 = x_2/L$ = **{x2 / L:.4f}**、$r = (D_2 - D_L)/(D_0 - D_L)$ = **{(D2 - DL) / (D0 - DL):.4f}**"
    )
    return D0, D2, DL, L, S0, x2, xx


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 採用した冪型

    ### 両端の径で書き直す

    条件 1 から $c = D_0 - a\,b^{-p}$ なので、$D = D_0 - a\,b^{-p}\left(1 - (1 + x/b)^{-p}\right)$。
    $k = L/b$ と置き、条件 3 から $a\,b^{-p} = (D_0 - D_L)/(1 - (1+k)^{-p})$。したがって

    $$
    D(x) = D_0 + (D_L - D_0)\,\varphi(u),\qquad
    \varphi(u) = \frac{1 - (1 + k\,u)^{-p}}{1 - (1 + k)^{-p}},\qquad u = \frac{x}{L}
    $$

    分子と分母を $p$ で割ると、$p \to 0$ で $\varphi = \ln(1+ku)/\ln(1+k)$(吹込管の log 型)、$p = -1$ で $\varphi = u$(直線のテーパー)になる。

    | $p$ | $x \to -b$ | $x \to \infty$ | (i) |
    |---|---|---|---|
    | $p > 0$ | $\infty$ | $c$ | 満たす(ベル) |
    | $p = 0$(log 型) | $\infty$ | $-\infty$ | 満たさない |
    | $-1 < p < 0$ | $c$(有限) | $-\infty$ | 満たさない |

    どの $p > -1$ でも $D'' > 0$(下に凸)。$p > 0$ のときに (i) も満たす。

    ### 条件から $(k, p)$ を決める

    条件 2 と 4 は、正規化した値で

    $$
    \sigma = -\frac{D'(0)\,L}{D_0 - D_L} = \varphi'(0) = \frac{p\,k}{1 - (1+k)^{-p}},\qquad
    r = \frac{D_2 - D_L}{D_0 - D_L} = 1 - \varphi(u_2)
    $$

    と書ける。$p > -1$ なら $\varphi'(0)$ は $k$ について 1 から単調に増えるので、$\sigma > 1$ なら $p$ ごとに $k$ がただ一つ決まる。
    その $k$ で $1 - \varphi(u_2) = r$ となる $p$ を探せば、1 次元の根探しの入れ子で $(k, p)$ が決まる。
    同じ $\sigma$ の log 型($p = 0$)より途中の点が細い($r$ が小さい)と $p > 0$ になり、(i) を満たす。
    元の式の係数へは $b = L/k$、$c = D_0 - (D_0 - D_L)/(1 - (1+k)^{-p})$、$a = (D_0 - c)\,b^{p}$ で戻る。
    """)


@app.cell
def _(D0, DL, L, S0, brentq, np):
    def phi(u, k, p):
        """φ(u) = (1 - (1 + k u)^-p) / (1 - (1 + k)^-p)。p = 0 で ln(1 + k u)/ln(1 + k)"""
        _t = np.log1p(k * np.asarray(u, dtype=float))
        if abs(p) < 1e-12:
            return _t / np.log1p(k)
        return np.expm1(-p * _t) / np.expm1(-p * np.log1p(k))

    def sigma_of(k, p):
        """φ'(0) = p k / (1 - (1 + k)^-p)"""
        if abs(p) < 1e-12:
            return k / np.log1p(k)
        return -p * k / np.expm1(-p * np.log1p(k))

    def k_of(p, sig):
        """σ を満たす k(p > -1、σ > 1)"""
        return brentq(lambda k: sigma_of(k, p) - sig, 1e-9, 1e9, xtol=1e-12, rtol=1e-14)

    def fit_pow(S0=S0, x2=None, D2=None):
        """4 条件を満たす冪型。(a, b, c, p)。D = a (x + b)^-p + c"""
        _sig = -S0 * L / (D0 - DL)
        _r = (D2 - DL) / (D0 - DL)
        _p = brentq(lambda p: 1.0 - float(phi(x2 / L, k_of(p, _sig), p)) - _r, -0.5, 20.0, xtol=1e-14)
        _k = k_of(_p, _sig)
        _b = L / _k
        _c = D0 - (D0 - DL) / (-np.expm1(-_p * np.log1p(_k)))
        return (D0 - _c) * _b**_p, _b, _c, _p

    def d_pow(x, prm):
        _a, _b, _c, _p = prm
        return _a * (np.asarray(x, dtype=float) + _b) ** -_p + _c

    return d_pow, fit_pow, k_of, phi


@app.cell
def _(D2, DL, L, S0, d_pow, fit_pow, mo, np, phi, x2, xx):
    prm_pow = fit_pow(x2=x2, D2=D2)
    ref = d_pow(xx, prm_pow)
    _a, _b, _c, _p = prm_pow
    _u = np.linspace(0, 1, 101)
    _lim0 = np.abs(phi(_u, 7.0, 1e-7) - np.log1p(7.0 * _u) / np.log1p(7.0)).max()
    _lim1 = np.abs(phi(_u, 7.0, -1.0) - _u).max()
    mo.md(
        f"""
    | | 値 | `make_bell.ipynb` |
    |---|---|---|
    | $p$ | **{_p:.8f}** | 0.83081841 |
    | $b$ | {_b:.6f}($k = L/b$ = {L / _b:.4f}) | 1/0.0458259763 = {1 / 0.0458259762955167:.6f} |
    | $c$ | {_c:.6f} | 2.08430264 |
    | $a\\,b^{{-p}}$ | {_a * _b**-_p:.6f} | 297.915697 |

    確認: $D(0)$ = {float(d_pow(0, prm_pow)):.6f}、$D'(0)$ = {float((d_pow(1e-5, prm_pow) - d_pow(0, prm_pow)) / 1e-5):.4f}(目標 {S0:.4f})、
    $D(x_2)$ = {float(d_pow(x2, prm_pow)):.6f}、$D(L)$ = {float(d_pow(L, prm_pow)):.6f}(目標 {DL:g})

    極限の確認($k$ = 7): $p = 10^{{-7}}$ と log 型の差 {_lim0:.1e}、$p = -1$ と直線の差 {_lim1:.1e}

    (i)(ii): $a$ = {_a:.3f} > 0、$p$ > 0 なので、$x_p = -b$ = {-_b:.3f} で $\\infty$、$x \\to \\infty$ で $D \\to c$ = {_c:.3f}、至る処で $D'' > 0$
    """
    )
    return prm_pow, ref


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 別の形の候補

    (i)(ii) を満たす 4 パラメータの形として、次の 4 つを考える。
    完全単調(微分の符号が $+, -, +, \dots$ と交互)な関数は $D' < 0,\ D'' > 0$ で、正の係数での和・積や $\exp$ をとっても完全単調なことを使う。

    | 形 | 式 | (i)(ii) の保証 | 4 条件の解き方 |
    |---|---|---|---|
    | G: 冪の指数関数 | $D = \exp\left(c + a(x+b)^{-p}\right)$ | $a, p > 0$($D_\infty = e^c$) | $p$ を決めると $a$ は条件 2、$c$ は条件 1、$b$ は条件 3。条件 4 で $p$ を探す |
    | E: 指数の補正 | $D = a(x+b)^{-p}\,e^{\lambda/(x+b)}$ | $p, \lambda > 0$($D_\infty = 0$) | $\ln D$ は $b$ を決めると残りが 1 次。条件 4 で $b$ を探す |
    | L: log と双曲線の間 | $D = c + a\ln\left(1 + \lambda/(x+b)\right)$ | $a, \lambda > 0$ | $(b, \lambda)$ を決めると $c, a$ は条件 1, 3 から 1 次。条件 2, 4 で $(b, \lambda)$ を探す |

    L は $\lambda \to \infty$ で log 型、$\lambda \to 0$ で双曲線 $c + a'/(x+b)$ になる。
    ほかに $c + a/(\exp((x+b)/\lambda) - 1)$(双曲線の和、遠くで指数で減る)も (i)(ii) を満たすが、4 条件で合わせると $\lambda \to \infty$ の双曲線 $c + a/(x+b)$ に縮退して合わない(双曲線の 3 点合わせで差 7 mm)。

    比べるため、(i)(ii) を満たさない 2 つの形も並べる。

    | 形 | 式 | (i)(ii) |
    |---|---|---|
    | A: $D^{-q}$ が 2 次式 | $D^{-q} = \alpha + \beta x + \gamma x^2$ | $\gamma < 0$ だと 2 次式が先で再び 0 になり、$D$ が再び $\infty$ になる |
    | B: 両対数で 2 次式 | $\ln D = \alpha + \beta t + \gamma t^2,\ t = \ln(1 + x/b)$ | $\gamma > 0$ だと遠くで $D \to \infty$ |

    形の差は、同じ $x$ での $\Delta D$ と $\Delta D/D$ のほか、半径の輪郭($x$, $D/2$)の法線方向の距離
    $\Delta_n = |\Delta D/2| / \sqrt{1 + (D'/2)^2}$ でも見る(縁の近くは傾きが大きく、同じ $x$ での差は形の差を大きく見せる)。
    """)


@app.cell
def _(brentq, fsolve, np):
    def _roots(f, grid):
        """grid 上で符号の変わる区間ごとに根を探す"""
        _v = []
        for _g in grid:
            try:
                with np.errstate(all="ignore"):
                    _v.append(f(_g))
            except (ValueError, ZeroDivisionError, np.linalg.LinAlgError):
                _v.append(np.nan)
        _out = []
        for _i in range(len(grid) - 1):
            if np.isfinite(_v[_i]) and np.isfinite(_v[_i + 1]) and _v[_i] * _v[_i + 1] < 0:
                try:
                    _out.append(brentq(f, grid[_i], grid[_i + 1], xtol=1e-13))
                except ValueError:
                    pass
        return _out

    def fit_G(D0, S0, L, DL, x2, D2):
        """G: ln D = c + a (1 + x/b)^-p(係数 a は b^-p を含める)。(c, a, b, p) か None"""

        def coef(p):
            def _g(b):
                _a = -(S0 / D0) * b / p
                return np.log(D0) - _a + _a * (1 + L / b) ** -p - np.log(DL)

            _b = brentq(_g, 1e-6, 1e9)
            _a = -(S0 / D0) * _b / p
            return np.log(D0) - _a, _a, _b

        def _h(p):
            _c, _a, _b = coef(p)
            return np.exp(_c + _a * (1 + x2 / _b) ** -p) - D2

        _ps = _roots(_h, np.geomspace(1e-4, 5.0, 300))
        return (*coef(_ps[0]), _ps[0]) if _ps else None

    def d_G(x, prm):
        _c, _a, _b, _p = prm
        return np.exp(_c + _a * (1 + np.asarray(x, dtype=float) / _b) ** -_p)

    def fit_E(D0, S0, L, DL, x2, D2):
        """E: ln D = α - p ln(x + b) + λ/(x + b)。(α, p, λ, b) か None(λ の大きいほう)"""

        def coef(b):
            _M = np.array([[1, -np.log(b), 1 / b], [0, -1 / b, -1 / b**2], [1, -np.log(L + b), 1 / (L + b)]])
            return np.linalg.solve(_M, [np.log(D0), S0 / D0, np.log(DL)])

        def _g(b):
            _al, _p, _lam = coef(b)
            return _al - _p * np.log(x2 + b) + _lam / (x2 + b) - np.log(D2)

        _sol = [(*coef(_b), _b) for _b in _roots(_g, np.geomspace(0.01, 1e5, 800))]
        return max(_sol, key=lambda s: s[2]) if _sol else None

    def d_E(x, prm):
        _al, _p, _lam, _b = prm
        _x = np.asarray(x, dtype=float)
        return np.exp(_al - _p * np.log(_x + _b) + _lam / (_x + _b))

    def F_L(t, lam):
        return np.log1p(lam / t)

    def dF_L(t, lam):
        return -lam / (t * (t + lam))

    def fit_offset(F, dF, D0, S0, L, DL, x2, D2):
        """D = c + a F(x + b, λ)。(c, a, b, λ) か None。初期値を格子で振って fsolve"""

        def lin(b, lam):
            return np.linalg.solve(np.array([[1.0, F(b, lam)], [1.0, F(L + b, lam)]]), [D0, DL])

        def res(v):
            _b, _lam = np.exp(v)
            _c, _a = lin(_b, _lam)
            return [_a * dF(_b, _lam) / S0 - 1.0, (_c + _a * F(x2 + _b, _lam)) / D2 - 1.0]

        _best = None
        for _lb in np.linspace(-3, 7, 11):
            for _ll in np.linspace(-4, 9, 14):
                with np.errstate(all="ignore"):
                    try:
                        _s, _info, _ier, _msg = fsolve(res, [_lb, _ll], full_output=True, xtol=1e-14)
                        _ok = _ier == 1 and np.abs(res(_s)).max() < 1e-10
                    except (ValueError, np.linalg.LinAlgError):
                        _ok = False
                if _ok:
                    _b, _lam = np.exp(_s)
                    _c, _a = lin(_b, _lam)
                    if _best is None or abs(_c) < abs(_best[0]):
                        _best = (_c, _a, _b, _lam)
        return _best

    def d_offset(F, x, prm):
        _c, _a, _b, _lam = prm
        return _c + _a * F(np.asarray(x, dtype=float) + _b, _lam)

    def fit_A(D0, S0, L, DL, x2, D2):
        """A: D^-q = α + β x + γ x^2。(q, α, β, γ) か None(|γ| の小さいほう)"""

        def coef(q):
            _a = D0**-q
            _b = -q * D0 ** (-q - 1) * S0
            return _a, _b, (DL**-q - _a - _b * L) / L**2

        def _g(q):
            _a, _b, _c = coef(q)
            _t = _a + _b * x2 + _c * x2**2
            return _t ** (-1.0 / q) - D2 if _t > 0 else np.nan

        _sol = [(abs(coef(_q)[2] * L / coef(_q)[1]), (_q, *coef(_q))) for _q in _roots(_g, np.linspace(0.05, 6.0, 600))]
        return min(_sol)[1] if _sol else None

    def d_A(x, prm):
        _q, _a, _b, _c = prm
        _t = _a + _b * x + _c * x**2
        return np.where(_t > 0, np.abs(_t) ** (-1.0 / _q), np.nan)

    def fit_B(D0, S0, L, DL, x2, D2):
        """B: ln D = α + β t + γ t^2、t = ln(1 + x/b)。(b, α, β, γ) か None(|γ| の小さいほう)"""

        def coef(b):
            _t2, _tL = np.log1p(x2 / b), np.log1p(L / b)
            _M = np.array([[1, 0, 0], [1, _t2, _t2**2], [1, _tL, _tL**2]])
            return np.linalg.solve(_M, np.log([D0, D2, DL]))

        _sol = [(abs(coef(_b)[2] / coef(_b)[1]), (_b, *coef(_b))) for _b in _roots(lambda b: coef(b)[1] / b - S0 / D0, np.geomspace(0.05, 1e5, 600))]
        return min(_sol)[1] if _sol else None

    def d_B(x, prm):
        _b, _a, _be, _ga = prm
        _t = np.log1p(x / _b)
        return np.exp(_a + _be * _t + _ga * _t**2)

    def compare(y, ref, xx):
        """(max ΔD とその x, max ΔD/D [%], max Δn)。y が不正なら None"""
        _d = y - ref
        if not np.all(np.isfinite(_d)):
            return None
        _i = int(np.abs(_d).argmax())
        _dn = np.abs(_d / 2) / np.sqrt(1 + (np.gradient(ref, xx) / 2) ** 2)
        return float(_d[_i]), float(xx[_i]), float(np.abs(_d / ref).max() * 100), float(_dn.max())

    return (
        F_L,
        compare,
        dF_L,
        d_A,
        d_B,
        d_E,
        d_G,
        d_offset,
        fit_A,
        fit_B,
        fit_E,
        fit_G,
        fit_offset,
    )


@app.cell
def _(
    D0,
    D2,
    DL,
    F_L,
    L,
    S0,
    compare,
    dF_L,
    d_A,
    d_B,
    d_E,
    d_G,
    d_offset,
    fit_A,
    fit_B,
    fit_E,
    fit_G,
    fit_offset,
    mo,
    np,
    ref,
    x2,
    xx,
):
    prm_G = fit_G(D0, S0, L, DL, x2, D2)
    prm_E = fit_E(D0, S0, L, DL, x2, D2)
    prm_L = fit_offset(F_L, dF_L, D0, S0, L, DL, x2, D2)
    prm_A = fit_A(D0, S0, L, DL, x2, D2)
    prm_B = fit_B(D0, S0, L, DL, x2, D2)
    curves = {
        "G": d_G(xx, prm_G),
        "E": d_E(xx, prm_E),
        "L": d_offset(F_L, xx, prm_L),
        "A": d_A(xx, prm_A),
        "B": d_B(xx, prm_B),
    }
    _cases = [
        ("G: 冪の指数関数", "G", f"p = {prm_G[3]:.5f}、b = {prm_G[2]:.3f}、$D_\\infty = e^c$ = {float(np.exp(prm_G[0])):.2e}",
         prm_G[1] > 0 and prm_G[3] > 0),
        ("E: 指数の補正", "E", f"p = {prm_E[1]:.4f}、λ = {prm_E[2]:.3f}、b = {prm_E[3]:.3f}", prm_E[1] > 0 and prm_E[2] > 0),
        ("L: log と双曲線の間", "L", f"c = {prm_L[0]:.3f}、b = {prm_L[2]:.3f}、λ = {prm_L[3]:.3f}", prm_L[1] > 0 and prm_L[3] > 0),
        ("A: $D^{-q}$ が 2 次式", "A", f"q = {prm_A[0]:.4f}、γ = {prm_A[3]:+.3e}", prm_A[3] > 0),
        ("B: 両対数で 2 次式", "B", f"b = {prm_B[0]:.3f}、γ = {prm_B[3]:+.5f}", prm_B[3] < 0),
    ]
    _rows = []
    for _nm, _key, _prm, _ok in _cases:
        _c = compare(curves[_key], ref, xx)
        _rows.append(f"| {_nm} | {_prm} | {'満たす' if _ok else '満たさない'} | {_c[0]:+.4f}(x = {_c[1]:.1f}) | {_c[2]:.3f} | {_c[3]:.4f} |")
    mo.md(
        "| 形 | パラメータ | (i)(ii) | 冪型との差 ΔD の最大 [mm] | ΔD/D の最大 [%] | Δn の最大 [mm] |\n"
        "|---|---|---|---|---|---|\n" + "\n".join(_rows)
    )
    return curves, prm_E, prm_G, prm_L


@app.cell
def _(L, curves, plt, ref, x2, xx):
    fig_c, ax_c = plt.subplots(2, 1, figsize=(8, 7), sharex=True)
    ax_c[0].plot(xx, ref, label="power (adopted)")
    for _k, _st in [("G", "--"), ("E", ":"), ("L", "-.")]:
        ax_c[0].plot(xx, curves[_k], _st, label=_k)
    ax_c[0].axvline(x2, color="k", lw=0.6)
    ax_c[0].set_yscale("log")
    ax_c[0].set_ylabel("D [mm]")
    ax_c[0].legend()
    for _k in ["G", "E", "L", "A", "B"]:
        ax_c[1].plot(xx, curves[_k] - ref, label=f"{_k} - power")
    ax_c[1].axhline(0, color="k", lw=0.6)
    ax_c[1].set_xlim(0, L)
    ax_c[1].set_ylabel("D - D_power [mm]")
    ax_c[1].set_xlabel("x [mm] from the bell rim")
    ax_c[1].legend(fontsize=8, ncol=2)
    for _ax in ax_c:
        _ax.grid(True)
    fig_c


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### 局所の指数で見る

    両対数での傾き $n(x) = -\,\dfrac{d \ln(D - D_\infty)}{d \ln(x + x_0)}$ を描く($x_0$ はそれぞれの極の位置 $-x_p$)。
    冪型は $p$ で一定。ほかの形は $[0, L]$ の中で $n$ が変わり、4 条件を合わせても途中の形が冪型とずれる。
    """)


@app.cell
def _(
    D0,
    F_L,
    L,
    d_E,
    d_G,
    d_offset,
    d_pow,
    np,
    plt,
    prm_E,
    prm_G,
    prm_L,
    prm_pow,
):
    _x = np.linspace(0.0, L, 4001)

    def _n(y, dinf, x0):
        return -np.gradient(np.log(y - dinf), np.log(_x + x0))

    fig_n, ax_n = plt.subplots(figsize=(8, 4))
    ax_n.plot(_x, _n(d_pow(_x, prm_pow), prm_pow[2], prm_pow[1]), label="power (adopted)")
    ax_n.plot(_x, _n(d_G(_x, prm_G), 0.0, prm_G[2]), "--", label="G (n of D itself)")
    ax_n.plot(_x, _n(d_E(_x, prm_E), 0.0, prm_E[3]), ":", label="E")
    ax_n.plot(_x, _n(d_offset(F_L, _x, prm_L), prm_L[0], prm_L[2]), "-.", label="L")
    ax_n.set_xlabel("x [mm] from the bell rim")
    ax_n.set_ylabel("local exponent n")
    ax_n.set_title(f"D0 = {D0:g}")
    ax_n.grid(True)
    ax_n.legend(fontsize=8)
    fig_n


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 条件を振る

    $D_2$ = 60〜70 と $\theta$ = 75〜85° を振り、冪型の $p$ と $c$、最も近い G との差 $|\Delta D|$ の最大を見る(他の条件は上の値)。
    冪型は表の範囲で $p > 0$ で、どれも (i)(ii) を満たす。$c$ は負になることがある。
    """)


@app.cell
def _(D0, DL, L, compare, d_G, d_pow, fit_G, fit_pow, mo, np, x2, xx):
    _rows = []
    for _th in [75.0, 80.0, 85.0]:
        _S = 2.0 * np.tan(-np.radians(_th))
        for _D2v in [60.0, 62.5, 65.0, 67.5, 70.0]:
            try:
                _pp = fit_pow(S0=_S, x2=x2, D2=_D2v)
            except ValueError:
                _rows.append(f"| {_th:g} | {_D2v:g} | 解なし | | |")
                continue
            _pg = fit_G(D0, _S, L, DL, x2, _D2v)
            _sg = "–" if _pg is None else f"{abs(compare(d_G(xx, _pg), d_pow(xx, _pp), xx)[0]):.3f}"
            _rows.append(f"| {_th:g} | {_D2v:g} | {_pp[3]:.4f} | {_pp[2]:+.3f} | {_sg} |")
    mo.md("| θ [deg] | D2 | 冪型の p | 冪型の c | G の差 [mm] |\n|---|---|---|---|---|\n" + "\n".join(_rows))


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    「–」は G に解がない条件。G は $D_\infty = e^c > 0$ なので、冪型の $c$ が負になる条件では合わせられないことが多い。
    G が解ける条件でも、差は 0.3 mm 以上ある。

    ## 3 条件のとき

    途中の点 $D(x_2)$ を外し、$D_0$、$D'(0)$、$D_L$ の 3 条件だけを与えると、冪型では $p$ が自由に残る
    (`make_bell.ipynb` で $p$ を 1 と仮に置いたのはこの状態)。$p > 0$ の範囲で、$p$ ごとの $D(x_2)$ と $c$ を見る。
    """)


@app.cell
def _(D0, D2, DL, L, S0, d_pow, k_of, mo, np, x2):
    _sig = -S0 * L / (D0 - DL)
    _rows = []
    for _p in [0.25, 0.5, 0.75, 0.83, 1.0, 1.5, 2.0]:
        _k = k_of(_p, _sig)
        _b = L / _k
        _c = D0 - (D0 - DL) / (-np.expm1(-_p * np.log1p(_k)))
        _prm = ((D0 - _c) * _b**_p, _b, _c, _p)
        _rows.append(f"| {_p:.2f} | {_b:.3f} | {_c:+.3f} | {float(d_pow(x2, _prm)):.3f} |")
    mo.md("| p | b | c | D(x2) |\n|---|---|---|---|\n" + "\n".join(_rows) + f"\n\n目標の $D_2$ = {D2:g}")


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    3 条件では $D(120)$ が $p$ によって数 mm 動き、形は決まらない。3 条件で形を決めるなら、$p$ を決めて置く(4 条件目の代わり)ことになる。
    """)


if __name__ == "__main__":
    app.run()
