"""メンズールの正規化関数 φ(u) の族と、その特徴量(傾き減衰量 Λ ほか)。doc/profile_function の計算の土台。

D(x) = D0 + (D1 − D0) φ(x/L)、φ(0) = 0、φ(1) = 1。傾き減衰率を λ(u) = −φ''/φ' = −(ln φ')' とし、
その平均 Λ = ∫λ du = ln(φ'(0)/φ'(1)) を傾き減衰量と呼ぶ。φ は λ から φ' ∝ exp(−∫λ) で決まる。

族: φ_p(u; k) = (1 − (1+ku)^−p)/(1 − (1+k)^−p)、p は実数(p = −1 を除く)、p = ±∞ は指数型。
spec は辞書 {"p": p, "Lam": Λ}。k = e^{Λ/(p+1)} − 1(p < −1 では −1 < k < 0)。
- λ = (p+1)k/(1+ku)、Λ = (p+1) ln(1+k)。−φ''/φ'^m が一定の族で m = (p+2)/(p+1)。
- p = 0 が log 型(Λ = s)、p = 1 が双曲線、p = ±∞ が指数型(λ = Λ で一定)、p = −2 が 2 次式、p → −1 で直線。
- p > −1 は曲がりが入口(u = 0)側に、p < −1 は出口側に寄る。
- 双対 R[φ](u) = 1 − φ^{-1}(1 − u)(グラフを反対角線で折り返す)は Λ を保ち、p を 1/p に移す。

    uv run python impedance/profile_function/families.py   # 数値での確認
"""

from __future__ import annotations

import math

import numpy as np

INF = math.inf
NU = 200001  # 特徴量を数値で出すときの u の分割


def k_of(p: float, lam: float) -> float:
    """傾き減衰量 Λ になる k(p = ±∞ では指数型の κ = Λ を返す)。"""
    return lam if math.isinf(p) else math.expm1(lam / (p + 1.0))


def m_of(p: float) -> float:
    """−φ''/φ'^m が一定になる m。"""
    return 1.0 if math.isinf(p) else (p + 2.0) / (p + 1.0)


def phi(u, spec):
    u = np.asarray(u, dtype=float)
    p, lam = float(spec["p"]), float(spec["Lam"])
    if abs(lam) < 1e-14:
        return u.copy()
    if math.isinf(p):
        return np.expm1(-lam * u) / math.expm1(-lam)
    k = k_of(p, lam)
    t = np.log1p(k * u)
    if abs(p) < 1e-12:
        return t / math.log1p(k)
    return np.expm1(-p * t) / math.expm1(-p * math.log1p(k))


def dphi(u, spec):
    """φ'(u)"""
    u = np.asarray(u, dtype=float)
    p, lam = float(spec["p"]), float(spec["Lam"])
    if abs(lam) < 1e-14:
        return np.ones_like(u)
    if math.isinf(p):
        return -lam * np.exp(-lam * u) / math.expm1(-lam)
    k = k_of(p, lam)
    if abs(p) < 1e-12:
        return k / ((1.0 + k * u) * math.log1p(k))
    return -p * k * np.power(1.0 + k * u, -p - 1.0) / math.expm1(-p * math.log1p(k))


def lam_local(u, spec):
    """λ(u) = −φ''/φ'"""
    u = np.asarray(u, dtype=float)
    p, lam = float(spec["p"]), float(spec["Lam"])
    if math.isinf(p) or abs(lam) < 1e-14:
        return np.full_like(u, lam)
    k = k_of(p, lam)
    return (p + 1.0) * k / (1.0 + k * u)


def mu_local(u, spec):
    """μ(u) = −φ''/φ'^2 = λ/φ'"""
    return lam_local(u, spec) / dphi(u, spec)


def phi_from_lambda(lam_u: np.ndarray, u: np.ndarray) -> np.ndarray:
    """任意の λ(u)(u の格子上の値)から φ を作る: φ' ∝ exp(−∫λ)、台形則。"""
    cl = np.concatenate([[0.0], np.cumsum(0.5 * (lam_u[1:] + lam_u[:-1]) * np.diff(u))])
    g = np.exp(-(cl - cl.min()))
    G = np.concatenate([[0.0], np.cumsum(0.5 * (g[1:] + g[:-1]) * np.diff(u))])
    return G / G[-1]


def dual(u: np.ndarray, f: np.ndarray) -> np.ndarray:
    """R[φ](u) = 1 − φ^{-1}(1 − u)(φ は単調増加、u の格子上の値)。"""
    return 1.0 - np.interp(1.0 - u, f, u)


def features(spec) -> dict:
    """形の特徴量。h, u_h は直線 u からのずれ φ − u の最大(Λ > 0 で正)とその位置。"""
    u = np.linspace(0.0, 1.0, NU)
    f, g = phi(u, spec), dphi(u, spec)
    dv = f - u
    i = int(np.abs(dv).argmax())
    p, lam = float(spec["p"]), float(spec["Lam"])
    return {
        "Lam": lam,
        "Lam_num": float(math.log(g[0] / g[-1])),
        "h": float(dv[i]),
        "u_h": float(u[i]),
        "dphi0": float(g[0]),
        "dphi1": float(g[-1]),
        "M": float(1.0 / g[-1] - 1.0 / g[0]),  # μ の平均 ∫ −φ''/φ'^2 du
        "KL": float(np.trapezoid(g * np.log(g), u)),
        "rho": float(math.exp(m_of(p) * lam)),  # φ''(0)/φ''(1) = e^{mΛ}
        "k": k_of(p, lam),
        "m": m_of(p),
    }


def label(spec) -> str:
    p = float(spec["p"])
    if abs(float(spec["Lam"])) < 1e-14:
        return "linear"
    if math.isinf(p):
        return "exp"
    return {0.0: "log", 1.0: "hyperbola", -2.0: "quadratic"}.get(p, f"p={p:g}")


def checks() -> list[tuple[str, float]]:
    """式の確認(差の最大)。"""
    u = np.linspace(0.0, 1.0, 20001)
    out = []
    lam = 1.75
    s = {"p": 0.0, "Lam": lam}
    out.append(("log 型: φ_0(u; Λ) と ln(1 + (e^Λ − 1)u)/Λ(Λ = s)", np.abs(phi(u, s) - np.log1p(math.expm1(lam) * u) / lam).max()))
    out.append(("p = 10^-8 と log 型", np.abs(phi(u, {"p": 1e-8, "Lam": lam}) - phi(u, s)).max()))
    out.append(("p = 10^6 と指数型(κ = Λ)", np.abs(phi(u, {"p": 1e6, "Lam": lam}) - phi(u, {"p": INF, "Lam": lam})).max()))
    out.append(("p = −10^6 と指数型(κ = Λ)", np.abs(phi(u, {"p": -1e6, "Lam": lam}) - phi(u, {"p": INF, "Lam": lam})).max()))
    q = phi(u, {"p": -2.0, "Lam": lam})
    out.append(("p = −2 は 2 次式(3 階差分)", np.abs(np.diff(q, 3)).max()))
    for sp in ({"p": 1.0, "Lam": 3.0}, {"p": -0.5, "Lam": 3.0}, {"p": -2.0, "Lam": 3.0}, {"p": -4.0, "Lam": 3.0}):
        f = features(sp)
        out.append((f"{label(sp)}, Λ = 3: ln(φ'(0)/φ'(1)) − Λ", abs(f["Lam_num"] - 3.0)))
        rec = phi_from_lambda(lam_local(u, sp), u)
        out.append((f"{label(sp)}, Λ = 3: λ から作り直した φ との差", np.abs(rec - phi(u, sp)).max()))
        num = -np.gradient(np.log(dphi(u, sp)), u)[1:-1]
        ll = lam_local(u, sp)[1:-1]
        out.append((f"{label(sp)}, Λ = 3: −(ln φ')' と λ の差(λ の最大との比)", np.abs(num - ll).max() / ll.max()))
        # −φ''/φ'^m が一定
        g = dphi(u, sp)
        c = lam_local(u, sp) * g ** (1.0 - f["m"])
        out.append((f"{label(sp)}, Λ = 3: −φ''/φ'^m(m = {f['m'] + 0.0:.3g})の変動/平均", (c.max() - c.min()) / c.mean()))
        e = np.array([0.0, 1.0])
        d2 = lam_local(e, sp) * dphi(e, sp)  # −φ'' = λ φ'
        out.append((f"{label(sp)}, Λ = 3: φ''(0)/φ''(1) と e^(mΛ) の比 − 1", abs(d2[0] / d2[1] / f["rho"] - 1)))
    sp = {"p": 0.7, "Lam": 2.0}
    k = k_of(0.7, 2.0)
    refl = 1.0 - phi(1.0 - u, sp)
    out.append(("裏返し 1 − φ(1−u) = φ_p(u; −k/(1+k))(Λ → −Λ)", np.abs(refl - phi(u, {"p": 0.7, "Lam": -2.0})).max()))
    _ = k
    # 双対(グラフを反対角線 u + φ = 1 について折り返す): R[φ_p] = φ_{1/p}、Λ は同じ
    uf = np.linspace(0.0, 1.0, 400001)
    for p_, lm in ((0.0, 3.0), (-0.5, 3.0), (-0.25, 2.0), (1.0, 3.0), (1.5869990410476502, 7.638596)):
        pd = INF if p_ == 0.0 else 1.0 / p_
        out.append((f"R[φ_{p_:g}] = φ_{pd:g}(Λ = {lm:g})", np.abs(dual(uf, phi(uf, {"p": p_, "Lam": lm})) - phi(uf, {"p": pd, "Lam": lm})).max()))
    return out


if __name__ == "__main__":
    for name, v in checks():
        print(f"{v:9.1e}  {name}")
