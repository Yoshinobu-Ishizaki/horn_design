import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")


@app.cell
def _():
    import importlib.util

    import marimo as mo
    import matplotlib.pyplot as plt
    import numpy as np
    from scipy.optimize import brentq, least_squares

    return brentq, importlib, least_squares, mo, np, plt


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # ベルのメンズール: 3 点を通す条件なら log 型か双曲線 1 つで足りるか

    吹込管では、$\varphi_p$ の族

    $$
    D = D_0 + (D_L - D_0)\,\varphi_p(u),\qquad
    \varphi_p(u) = \frac{1 - (1 + k\,u)^{-p}}{1 - (1 + k)^{-p}},\qquad u = \frac{x}{L}
    $$

    で 3 点を通すと、既定の中間点(膨らみが小さい)では $p$ を変えても形はほぼ同じ(差 0.024 mm 以下)になるので、log 型($p = 0$)1 つで表せると結論した(`mensur/mouthpipe/phi_family.py`)。
    ベルでも同じことが言えるなら、冪型 $a(x+b)^{-p} + c$(4 パラメータ)の代わりに、3 パラメータの

    - log 型 $D = c - a\ln(x + b)$($p = 0$)
    - 双曲線 $D = a/(x + b) + c$($p = 1$)

    のどちらか 1 つで表せることになる。これを調べる。$x$ はベルの縁から芯線に沿った長さ [mm]、$D$ は内径 [mm]。
    3 点は `make_bell.ipynb` と同じ縁 $(0, D_0)$、途中 $(x_2, D_2)$、細い側 $(L, D_L)$ とし、縁の接線の角度 $\theta$ は 3 点で形が決まったあとの結果として見る。

    ## まとめ(見立て): ベルでは 3 点で形が決まらず、log 型も双曲線も 1 つでは表せない

    1. **3 点を通る形は、$p$ ごとに大きく違う**。既定の条件で、4 条件の冪型($p$ = 0.83)との差は
       log 型で 113 mm(縁の角度 89.95°、ほぼ垂直)、双曲線で 7.4 mm(78.4°)。吹込管の 0.024 mm とは桁が違う。
       3 点を決めたあとの $p$ は、縁の角度を一対一で決めるパラメータになる($p$ = 0 → ∞ で 89.95° → 64.3°)。
       ベルでは縁の角度が設計の条件なので、それを満たすには $p$ が要る。
    2. **吹込管で $p$ が効かなかったのは、主に $k$ が小さいから**。$k \ll 1$ では
       $\varphi_p(u) \approx u + \tfrac{(p+1)k}{2}\,u(1-u)$ で、$p$ と $k$ は $(p+1)k$ の組でしか効かない。
       3 点目はこの組を決め、$p$ は $k^2$ の項にしか残らない。吹込管は $k \approx 1$、ベルは $k \approx 18$〜$40$($b = L/k$ が 20〜80 mm)で、この近似が成り立たない。
       両端の径の差が小さいことも mm の値を小さくしているが、それだけではない。3 点を通す log 型と双曲線の差は
       吹込管 0.0115 mm、ベル 116 mm(1 万倍)で、そのうち両端の径の差(4.1 mm と 284 mm)が 69 倍、両端の径の差で割った形の差(0.28 % と 41 %)が 146 倍。
       吹込管の形のまま両端の径の差をベルの 284 mm にすると差は 0.8 mm になり、「同じ形」とは言えなくなる。
       逆に吹込管でも、3 点目を太くして膨らみを大きくすれば $k$ は大きくなり、$p$ が効く(`mensur/mouthpipe/phi_family.py` の「3 点目を動かす」)。
    3. **log 型はベルの形を作れない**。$D_0$ から $D_2$ への落ち(全体の 83 %)を最初の 14 % の長さで済ませるには、
       $b$ = 0.01 mm、縁の傾き $D'(0) = -2490$ が要る。log 型は遠くで $-\infty$ に下がり、(i)(行き着く径が有限)も満たさない。
    4. **双曲線は、4 条件の $p$ がたまたま 1 に近いときだけ合う**。$D_2$ = 60〜70 と $\theta$ = 75〜85° を振ると、4 条件の $p$ は 0.36〜1.81 に動き、
       3 点の双曲線との差は 1.2〜40 mm になる。bell03 の基本形($p$ = 1.59、縁 70.65°)では($x_2$ = 120 で)差 13 mm、縁の角度は 4.3° 違う。
       端の径もずらしてよい最小二乗でも、法線方向の差 0.7 mm が残り、縁の径が 8 mm ずれる。
    5. **3 パラメータで済ませるなら**、$p$ を決めて置き、縁の角度を 3 点から出る結果として受け入れることになる(`compare_bell_forms.py` の「3 条件のとき」と同じ)。
       形は 4 条件の冪型とは別物になる。

    これは形についての見立てで、音響的な違い(インピーダンスや音程)は調べていない。
    """)


@app.cell
def _(mo):
    D0_in = mo.ui.number(value=300.0, step=1.0, label="D0(縁の径)")
    th_in = mo.ui.number(value=80.0, step=0.5, label="θ(縁の接線の角度 [deg]、4 条件の冪型に使う)")
    L_in = mo.ui.number(value=850.0, step=1.0, label="L(細い側の位置)")
    DL_in = mo.ui.number(value=16.0, step=0.1, label="D_L(細い側の径)")
    x2_in = mo.ui.number(value=120.0, step=1.0, label="x2(途中の位置)")
    D2_in = mo.ui.number(value=65.0, step=0.1, label="D2(途中の径)")
    mo.vstack([D0_in, th_in, L_in, DL_in, x2_in, D2_in])
    return D0_in, D2_in, DL_in, L_in, th_in, x2_in


@app.cell
def _(D0_in, D2_in, DL_in, L_in, mo, np, th_in, x2_in):
    D0, L, DL, x2, D2 = D0_in.value, L_in.value, DL_in.value, x2_in.value, D2_in.value
    S0 = 2.0 * np.tan(-np.radians(th_in.value))  # 4 条件の冪型での縁の D の傾き
    xx = np.linspace(0.0, L, int(L * 10) + 1)  # 0.1 mm おき
    u2 = x2 / L
    t2 = (D0 - D2) / (D0 - DL)  # 3 点目での φ の値
    mo.md(
        f"$D_0$ = {D0:g}、$L$ = {L:g}、$D_L$ = {DL:g}、$x_2$ = {x2:g}、$D_2$ = {D2:g}(4 条件の冪型には $\\theta$ = {th_in.value:g}°、$D'(0)$ = {S0:.4f})\n\n"
        f"正規化した 3 点目: $u_2 = x_2/L$ = **{u2:.4f}** で $\\varphi(u_2) = (D_0 - D_2)/(D_0 - D_L)$ = **{t2:.4f}**"
        f"(直線のテーパーなら {u2:.4f})"
    )
    return D0, D2, DL, L, S0, t2, u2, x2, xx


@app.cell
def _(D0, DL, L, brentq, np):
    P_INF = np.inf  # 指数の形(このとき k の欄は κ = p k)

    def phi(u, k, p):
        """φ_p(u; k)。p = 0 で log 型、p = 1 で双曲線、p = ∞ で指数の形(k は κ)"""
        _u = np.asarray(u, dtype=float)
        if np.isinf(p):
            return np.expm1(-k * _u) / np.expm1(-k)
        _t = np.log1p(k * _u)
        if abs(p) < 1e-12:
            return _t / np.log1p(k)
        return np.expm1(-p * _t) / np.expm1(-p * np.log1p(k))

    def k_3pt(p, u2, t2):
        """φ_p(u2; k) = t2 となる k(φ_p(u2) は k について増える)。解がなければ ValueError"""
        return brentq(lambda k: float(phi(u2, k, p)) - t2, 1e-12, 1e14, xtol=1e-15, rtol=1e-15, maxiter=500)

    def d_fam(x, k, p, d0=D0, dl=DL, ll=L):
        return d0 + (dl - d0) * phi(np.asarray(x, dtype=float) / ll, k, p)

    def rim_deg(k, p, d0=D0, dl=DL, ll=L):
        """縁の接線の角度 [deg](D'(0) = 2 tan(-θ))。φ_p'(0) = p k/(1 - (1+k)^-p)"""
        if np.isinf(p):
            _s = -k / np.expm1(-k)
        elif abs(p) < 1e-12:
            _s = k / np.log1p(k)
        else:
            _s = -p * k / np.expm1(-p * np.log1p(k))
        return float(np.degrees(np.arctan((d0 - dl) * _s / ll / 2.0)))

    def diff(y, ref, xx):
        """(ΔD の最大とその x、ΔD/D の最大 [%]、法線方向の距離 Δn の最大)"""
        _d = y - ref
        _i = int(np.abs(_d).argmax())
        _dn = np.abs(_d / 2) / np.sqrt(1 + (np.gradient(ref, xx) / 2) ** 2)
        return float(_d[_i]), float(xx[_i]), float(np.abs(_d / ref).max() * 100), float(_dn.max())

    return P_INF, d_fam, diff, k_3pt, phi, rim_deg


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 4 条件の冪型(基準)

    `compare_bell_forms.py` と同じく、$D(0) = D_0$、$D'(0) = 2\tan(-\theta)$、$D(x_2) = D_2$、$D(L) = D_L$ で $(k, p)$ を決める。
    3 点を通る形はどれもこの 3 点を共有するので、違いは縁の角度と途中の形に出る。
    """)


@app.cell
def _(D0, DL, L, S0, brentq, d_fam, k_3pt, mo, np, phi, rim_deg, t2, u2, xx):
    def _sig(k, p):
        return k / np.log1p(k) if abs(p) < 1e-12 else -p * k / np.expm1(-p * np.log1p(k))

    def fit4(s0, u2_, t2_):
        """4 条件の (k, p)。3 点を通る k(p) の上で、縁の傾きが合う p を探す"""
        _sg = -s0 * L / (D0 - DL)
        _p = brentq(lambda p: _sig(k_3pt(p, u2_, t2_), p) - _sg, 1e-6, 30.0, xtol=1e-14)
        return k_3pt(_p, u2_, t2_), _p

    k4, p4 = fit4(S0, u2, t2)
    ref = d_fam(xx, k4, p4)
    mo.md(
        f"4 条件の冪型: $p$ = **{p4:.8f}**、$k$ = {k4:.6f}($b = L/k$ = {L / k4:.4f} mm)、縁の角度 {rim_deg(k4, p4):.4f}°、"
        f"$\\varphi(u_2)$ = {float(phi(u2, k4, p4)):.6f}(目標 {t2:.6f})"
    )
    return fit4, p4, ref


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 3 点を通る形を $p$ で比べる

    $p$ ごとに $\varphi_p(u_2) = (D_0 - D_2)/(D_0 - D_L)$ となる $k$ を求める(`phi_family.py` の「同じ 3 点を通る形」と同じ手順)。
    $p \ge 0$ ではいつも解があり、$-1 < p < 0$ では $k \to \infty$ の上限 $u_2^{-p}$ が目標より小さいと解がない。
    """)


@app.cell
def _(P_INF, d_fam, diff, k_3pt, mo, np, p4, ref, rim_deg, t2, u2, xx):
    p_list = [-0.5, -0.25, 0.0, 0.25, 0.5, p4, 1.0, 1.5, 2.0, 3.0, 5.0, P_INF]
    fam3 = {}
    for _p in p_list:
        try:
            fam3[_p] = k_3pt(_p, u2, t2)
        except ValueError:
            fam3[_p] = None
    _rows = []
    for _p, _k in fam3.items():
        _pl = "∞" if np.isinf(_p) else (f"**{_p:.4f}**(4 条件)" if _p == p4 else f"{_p:+.2f}")
        _nm = {0.0: "log 型", 1.0: "双曲線"}.get(_p, "")
        if _k is None:
            _rows.append(f"| {_pl} | {_nm} | 解なし | | | | | |")
            continue
        _y = d_fam(xx, _k, _p)
        _d, _xd, _rel, _dn = diff(_y, ref, xx)
        _rows.append(
            f"| {_pl} | {_nm} | {_k:.5g} | {rim_deg(_k, _p):.2f} | {_d:+.3f}(x = {_xd:.1f}) | {_rel:.2f} | {_dn:.3f} | {_y[200]:.2f} / {_y[4000]:.2f} |"
        )
    mo.md(
        "| p | | k(p = ∞ は κ) | 縁の角度 [deg] | 4 条件との差 ΔD の最大 [mm] | ΔD/D の最大 [%] | Δn の最大 [mm] | D(20) / D(400) |\n"
        "|---|---|---|---|---|---|---|---|\n" + "\n".join(_rows)
    )
    return (fam3,)


@app.cell
def _(L, d_fam, fam3, np, p4, plt, ref, rim_deg, t2, u2, x2, xx, k_3pt, D2):
    fig3, ax3 = plt.subplots(2, 2, figsize=(11, 7))
    for _p, _k in fam3.items():
        if _k is None:
            continue
        _y = d_fam(xx, _k, _p)
        _lb = "p = inf" if np.isinf(_p) else (f"p = {_p:.3f} (4 cond.)" if _p == p4 else f"p = {_p:+.2f}")
        _st = "k-" if _p == p4 else "-"
        ax3[0, 0].plot(xx, _y, _st, lw=1.2, label=_lb)
        ax3[0, 1].plot(xx, _y, _st, lw=1.2)
        ax3[1, 0].plot(xx, _y - ref, _st, lw=1.2)
    for _ax in (ax3[0, 0], ax3[0, 1]):
        _ax.plot([0, x2, L], [_y[0], D2, _y[-1]], "ko", ms=4)
    ax3[0, 0].set_yscale("log")
    ax3[0, 0].set_ylabel("D [mm]")
    ax3[0, 0].legend(fontsize=7, ncol=2)
    ax3[0, 1].set_xlim(0, 2.0 * x2)
    ax3[0, 1].set_ylim(0, _y[0] * 1.05)
    ax3[0, 1].set_title("near the rim")
    ax3[1, 0].axhline(0, color="k", lw=0.6)
    ax3[1, 0].set_xlim(0, L)
    ax3[1, 0].set_ylabel("D - D_4cond [mm]")
    ax3[1, 0].set_xlabel("x [mm] from the bell rim")
    _ps = np.linspace(0.0, 6.0, 121)
    ax3[1, 1].plot(_ps, [rim_deg(k_3pt(_q, u2, t2), _q) for _q in _ps])
    ax3[1, 1].axvline(p4, color="k", lw=0.6)
    ax3[1, 1].set_xlabel("p (3-point fit)")
    ax3[1, 1].set_ylabel("rim angle [deg]")
    for _ax in ax3.flat:
        _ax.grid(True)
    fig3.tight_layout()
    fig3


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    3 点を通しても、縁から $x_2$ までの区間(ここで径が $D_0$ から $D_2$ まで大きく落ちる)の形は $p$ で大きく変わる。
    $p$ を大きくすると縁の角度が寝て、縁のすぐ内側が太くなる。log 型は縁がほぼ垂直で、縁のすぐ内側で急に細くなる。
    縁の角度は $p$ について単調なので、角度を与えれば $p$ が一つに決まる。これが 4 条件の冪型。

    ## 吹込管との違い: $k$ の大きさ

    $k \ll 1$ で $\varphi_p$ を $k$ について展開すると

    $$
    \varphi_p(u) = u + \frac{(p+1)\,k}{2}\,u(1-u) + O(k^2)
    $$

    で、1 次までは $p$ と $k$ が $(p+1)k$ の組でしか入らない。3 点目はこの組を決めるので、$p$ の違いは $k^2$ の項にしか出ない。
    吹込管(`phi_family.py` の既定の条件)は log 型で $k \approx 1.1$ で、$p$ による差は $D_1 - D_0$ = 4.1 mm の 0.28 % ほど(0.01 mm)。
    ベルは $k$ = 18〜40(make_bell の条件で 39、bell03 で 18)で、展開の外にある。$b = L/k$ が 20〜80 mm と、縁から $x_2$ までの長さより短く、縁の近くの曲がり方を 3 点では押さえられない。
    """)


@app.cell
def _(mo, np, phi):
    _u = np.linspace(0, 1, 201)
    _rows = []
    for _k in [0.01, 0.1, 0.3, 1.0, 3.0, 30.0]:
        _e0 = np.abs(phi(_u, _k, 0.0) - (_u + 0.5 * _k * _u * (1 - _u))).max()
        _e1 = np.abs(phi(_u, _k, 1.0) - (_u + 1.0 * _k * _u * (1 - _u))).max()
        _rows.append(f"| {_k:g} | {_e0:.2e} | {_e1:.2e} |")
    mo.md(
        "1 次の展開との差の最大(差が $k^2$ に比例して減ることの確認):\n\n"
        "| k | p = 0 | p = 1 |\n|---|---|---|\n" + "\n".join(_rows)
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    下の図は、3 点目の位置 $u_2$ を決め、3 点目の高さ $\varphi(u_2)$ を直線($k = 0$)からベルの側へ動かしたときの、
    3 点を通る log 型と双曲線の差の最大($D_0 - D_L$ で割った値)。横軸は log 型の $k$。
    $k$ が小さいところで差は $k^2$ に比例し、吹込管はその中にある。ベルは右端の外(log 型の $k$ = $10^4$〜$10^5$)にある。
    """)


@app.cell
def _(k_3pt, np, phi, plt, t2, u2):
    _u = np.linspace(0, 1, 2001)
    _d0, _d1, _L, _L2, _d2 = 8.4 - 0.03 * 18.0, 12.0, 450.0, 150.0, 9.6  # phi_family.py の既定の条件
    _mp = (_L2 / _L, (_d2 - _d0) / (_d1 - _d0))
    figk, axk = plt.subplots(figsize=(8, 4.5))
    _kl = np.geomspace(1e-2, 1e6, 161)
    for _uu, _lb in [(_mp[0], f"u2 = {_mp[0]:.3f} (mouthpipe)"), (u2, f"u2 = {u2:.3f} (bell)")]:
        _sp = []
        for _k0 in _kl:
            _k1 = k_3pt(1.0, _uu, float(phi(_uu, _k0, 0.0)))
            _sp.append(np.abs(phi(_u, _k0, 0.0) - phi(_u, _k1, 1.0)).max())
        axk.loglog(_kl, _sp, label=_lb)
    for (_uu, _tt), _mk, _lb in [(_mp, "o", "mouthpipe (phi_family)"), ((u2, t2), "s", "bell (this notebook)")]:
        _k0 = k_3pt(0.0, _uu, _tt)
        _k1 = k_3pt(1.0, _uu, _tt)
        axk.plot(_k0, np.abs(phi(_u, _k0, 0.0) - phi(_u, _k1, 1.0)).max(), "k" + _mk, label=_lb)
    axk.plot(_kl[:40], 0.5 * (_kl[:40] / _kl[0]) ** 2 * 1e-5, "k:", lw=0.8, label="slope k^2")
    axk.set_xlabel("k of the log type through the 3 points")
    axk.set_ylabel("max |phi_log - phi_hyperbola|  (= max |dD| / (D0 - DL))")
    axk.grid(True, which="both", lw=0.3)
    axk.legend(fontsize=8)
    figk


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### 両端の径の差が小さいからか

    一部はそう。ただし主な理由ではない。$\varphi_p$ は両端の径の差 $D_L - D_0$ で割った形なので、
    mm の差は「両端の径の差」×「割った形の差」に分かれる。両端の径の差は mm の値を一律に縮めるだけで、
    $p$ による形の違いの割合は変えない。割った形の差を決めるのは、形が直線のテーパーからどれだけ外れているか($k$)。
    下の表のとおり、吹込管とベルの差(1 万倍)のうち、両端の径の差は 69 倍、割った形の差は 146 倍を受け持つ。
    吹込管の形でも両端の径の差が 284 mm なら差は 0.8 mm になり、ベルの形を両端の径の差 4.1 mm に縮めても差は 1.7 mm 残る。

    - $k = L/b$ は、管の長さ $L$ と、端から関数の極(径が $\infty$ になる点)までの距離 $b$ の比。
    - 吹込管は極が細い側の端($x = 0$)から外へ 400〜1000 mm 離れていて、$[0, L]$ では関数がゆるく曲がるだけ。
      ゆるく曲がる滑らかな曲線は、どの関数でも最初は 2 次式 $u(1-u)$ で曲がるので、曲がりの大きさ(3 点目)が同じなら形も同じになる。
    - 吹込管でも、3 点目を太くして膨らみを大きくすると $k$ が大きくなり、極が入口に近づいて $p$ が効く
      (既定の $L_2$ = 150 で $d_2$ = 10.62 にすると $k$ = 19、log 型と双曲線の差 0.22 mm。詳しくは `mensur/mouthpipe/phi_family.py` の「3 点目を動かす」)。
    - ベルは極が縁から 20〜80 mm 外にあり(make_bell の条件の冪型と双曲線で 22〜30 mm、bell03 で 80 mm。log 型では 0.01 mm)、$[0, L]$ が極のすぐ近くを含む。極の近くでは、極の種類(冪の指数 $p$、log なら $p = 0$)がそのまま形に出る。
    """)


@app.cell
def _(D0, DL, k_3pt, mo, np, phi, t2, u2):
    _u = np.linspace(0, 1, 8501)
    _d0 = 8.4 - 0.03 * 18.0  # phi_family.py の既定の条件
    _cases = [
        ("吹込管(phi_family.py の既定)", 150.0 / 450.0, (9.6 - _d0) / (12.0 - _d0), 12.0 - _d0),
        ("ベル(この notebook)", u2, t2, D0 - DL),
    ]
    _spans = [_c[3] for _c in _cases]
    _rows = []
    for _nm, _uu, _tt, _sp in _cases:
        _k0, _k1 = k_3pt(0.0, _uu, _tt), k_3pt(1.0, _uu, _tt)
        _s = float(np.abs(phi(_u, _k0, 0.0) - phi(_u, _k1, 1.0)).max())
        _mm = " / ".join(f"{_s * _w:.4g}" for _w in _spans)
        _rows.append(f"| {_nm} | {_tt - _uu:.4f} | {_k0:.4g} | {_k1:.4g} | {_s * 100:.2f} | {_sp:.2f} | {_mm} |")
    mo.md(
        "3 点を通す log 型と双曲線の差:\n\n"
        "| | 3 点目の直線からの外れ $\\varphi(u_2) - u_2$ | log 型の k | 双曲線の k | 両端の径の差で割った差の最大 [%] | 両端の径の差 [mm] | "
        f"差の最大 [mm](両端の径の差を {_spans[0]:.2f} / {_spans[1]:.0f} にしたとき) |\n"
        "|---|---|---|---|---|---|---|\n" + "\n".join(_rows)
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## log 型: ベルの形にならない理由

    log 型で 3 点を通すと

    $$
    \frac{D_0 - D_2}{D_0 - D_L} = \frac{\ln(1 + x_2/b)}{\ln(1 + L/b)},\qquad
    D'(0) = -\frac{D_0 - D_L}{b\,\ln(1 + L/b)}
    $$

    右辺の比は $b \to 0$ でも $\ln(x_2/b)/\ln(L/b)$ と、ゆっくりしか 1 に近づかない。
    径の落ちの大部分を短い区間で済ませるベルでは、$b$ を極端に小さくするしかなく、縁がほぼ垂直になる。
    """)


@app.cell
def _(D0, DL, L, fam3, mo, np, t2, u2):
    _k = fam3[0.0]
    _b = L / _k
    mo.md(
        f"既定の条件: $\\varphi(u_2)$ = {t2:.4f} にするには $b$ = **{_b:.4g} mm**、"
        f"$D'(0)$ = {-(D0 - DL) / (_b * np.log1p(L / _b)):.1f}、"
        f"$x_2$ の点の比 $\\ln(1 + x_2/b)/\\ln(1 + L/b)$ = {np.log1p(u2 * _k) / np.log1p(_k):.4f}"
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 双曲線: 条件を振る

    双曲線($p = 1$)は $\varphi_1(u) = (1+k)\,u/(1 + k u)$ で、3 点目から $k$ が閉じた形で決まる:
    $k = (\varphi(u_2) - u_2)/\left(u_2\,(1 - \varphi(u_2))\right)$。
    4 条件の $p$ が 1 なら 4 条件の形そのものになるので、差は 4 条件の $p$ が 1 からどれだけ離れているかで決まる。
    `compare_bell_forms.py` と同じく $D_2$ = 60〜70、$\theta$ = 75〜85° を振る(他は上の値)。
    """)


@app.cell
def _(D0, DL, d_fam, diff, fit4, k_3pt, mo, np, rim_deg, u2, x2, xx):
    _rows = []
    for _th in [75.0, 80.0, 85.0]:
        _S = 2.0 * np.tan(-np.radians(_th))
        for _D2v in [60.0, 62.5, 65.0, 67.5, 70.0]:
            _t = (D0 - _D2v) / (D0 - DL)
            try:
                _k4, _p4 = fit4(_S, u2, _t)
            except ValueError:
                _rows.append(f"| {_th:g} | {_D2v:g} | 解なし | | | |")
                continue
            _r = d_fam(xx, _k4, _p4)
            _k1 = k_3pt(1.0, u2, _t)
            _kc = (_t - u2) / (u2 * (1 - _t))
            assert abs(_k1 / _kc - 1) < 1e-9
            _d, _xd, _rel, _dn = diff(d_fam(xx, _k1, 1.0), _r, xx)
            _rows.append(f"| {_th:g} | {_D2v:g} | {_p4:.4f} | {rim_deg(_k1, 1.0):.2f} | {_d:+.3f}(x = {_xd:.1f}) | {_dn:.3f} |")
    mo.md(
        f"$x_2$ = {x2:g}\n\n"
        "| θ [deg] | D2 | 4 条件の p | 3 点の双曲線の縁の角度 [deg] | 双曲線との差 ΔD の最大 [mm] | Δn の最大 [mm] |\n"
        "|---|---|---|---|---|---|\n" + "\n".join(_rows)
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### bell03 の基本形

    採用した bell03(`cad/bell03/tools/make_mensur.py`、$p$ = 1.587、縁 −70.66°)は、冪型に 1 次の項 $q\,x$ と局所的な摂動 $\delta D$(最大 ±1.8 mm)を足している。
    この 2 つは 3 パラメータの形では表せないので、ここでは冪型の部分 $a(x+b)^{-p} + c$ だけ($x = L$ で $D_L - qL$)を基準にする。
    途中の点は $x_2$ = 120 など、いくつか選んで比べる。
    """)


@app.cell
def _(diff, importlib, k_3pt, mo, np, phi, rim_deg):
    _path = mo.notebook_dir().parents[1] / "cad" / "bell03" / "tools" / "make_mensur.py"
    _spec = importlib.util.spec_from_file_location("bell03_make_mensur", _path)
    _mm = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_mm)
    _a, _b, _c = _mm.coefficients()
    _p, _L = _mm.P, _mm.X_END
    _xx = np.linspace(0.0, _L, int(_L * 10) + 1)
    _ref = _a * (_xx + _b) ** -_p + _c
    _D0, _DL = float(_ref[0]), float(_ref[-1])
    _rows = []
    for _x2 in [20.0, 50.0, 120.0, 300.0]:
        _u2 = _x2 / _L
        _t = (_D0 - float(np.interp(_x2, _xx, _ref))) / (_D0 - _DL)
        for _q, _nm in [(0.0, "log 型"), (1.0, "双曲線")]:
            _k = k_3pt(_q, _u2, _t)
            _y = _D0 + (_DL - _D0) * phi(_xx / _L, _k, _q)
            _d, _xd, _rel, _dn = diff(_y, _ref, _xx)
            _rows.append(
                f"| {_x2:g} | {_nm} | {_k:.5g} | {rim_deg(_k, _q, _D0, _DL, _L):.2f} | {_d:+.3f}(x = {_xd:.1f}) | {_rel:.2f} | {_dn:.3f} |"
            )
    mo.md(
        f"bell03 の基本形: $p$ = {_p:.4f}、$b$ = {_b:.3f}($k = L/b$ = {_L / _b:.3f})、$L$ = {_L:g}、$D_0$ = {_D0:.3f}、$D(L)$ = {_DL:.3f}、"
        f"縁の角度 {rim_deg(_L / _b, _p, _D0, _DL, _L):.2f}°\n\n"
        "| x2 | 形 | k | 縁の角度 [deg] | 差 ΔD の最大 [mm] | ΔD/D の最大 [%] | Δn の最大 [mm] |\n"
        "|---|---|---|---|---|---|---|\n" + "\n".join(_rows)
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    途中の点をどこに選んでも、log 型は数十 mm 以上、双曲線は 8〜28 mm ずれる。
    make_bell の条件($p$ = 0.83)と bell03($p$ = 1.59)は双曲線を挟んで反対側にあり、$p$ = 1 に決めて置くとどちらにも合わない。

    ## 参考: 端の径もずらしてよい最小二乗

    3 点を通すのをやめ、3 パラメータ($D_0$、$D_L$、$k$)を $[0, L]$ 全体の最小二乗で 4 条件の冪型に合わせても、どこまで近づけるかを見る。
    """)


@app.cell
def _(D0, DL, d_fam, diff, least_squares, mo, np, ref, rim_deg, xx):
    _rows = []
    for _q, _nm in [(0.0, "log 型"), (1.0, "双曲線")]:
        _best = None
        for _lk in np.linspace(-2.0, 12.0, 15):
            _s = least_squares(lambda v: d_fam(xx, np.exp(v[2]), _q, v[0], v[1]) - ref, [D0, DL, _lk])
            if _best is None or _s.cost < _best.cost:
                _best = _s
        _d0, _dl, _k = _best.x[0], _best.x[1], float(np.exp(_best.x[2]))
        _y = d_fam(xx, _k, _q, _d0, _dl)
        _d, _xd, _rel, _dn = diff(_y, ref, xx)
        _rows.append(
            f"| {_nm} | {_d0:.2f} | {_dl:.2f} | {rim_deg(_k, _q, _d0, _dl):.2f} | {np.sqrt(np.mean((_y - ref) ** 2)):.3f} | {_d:+.3f}(x = {_xd:.1f}) | {_dn:.3f} |"
        )
    mo.md(
        "| 形 | D(0) | D(L) | 縁の角度 [deg] | ΔD の RMS [mm] | ΔD の最大 [mm] | Δn の最大 [mm] |\n"
        "|---|---|---|---|---|---|---|\n" + "\n".join(_rows)
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    双曲線は全体ではかなり近づくが、縁の径が 8 mm ずれる。縁の径と細い側の径は設計の条件なので、これは使えない。
    log 型は縁を太らせ、細い側を細らせても形が合わない。

    ## 3 パラメータで済ませるなら

    ベルで 4 つ目のパラメータ $p$ を落とすと、縁の角度を条件として与えられなくなる。
    3 パラメータで済ませるなら、$p$ を決めて置き(双曲線なら $p = 1$)、3 点から出る縁の角度を受け入れることになる。
    その形は 4 条件の冪型とは別物で、上の表のとおり 1〜40 mm 違う。吹込管の「log 型 1 つで足りる」は、ベルには当てはまらない。
    """)


if __name__ == "__main__":
    app.run()
