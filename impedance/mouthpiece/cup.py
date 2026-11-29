"""マウスピースのカップ関数(mensur/mouthpiece/cup_profile_notebook.jl の Python 版)と、それで組んだマウスピースの行。

カップ関数(x はマウスピースの端面 x = 0 から、半径):
    f(x) = a·atan(b·(x − β·Lc)) + c
条件: f(0) = Rc、f(Lc) = Rt、f'(0) = tan(ang0)。β を決めれば a, b, c が 3 条件から決まる(ノートブックと同じ連立方程式)。

マウスピースの組み方(長さ MP_LEN = 64、出口 ⌀6.5):
- リム: 端面の直線 x = 0 とカップ関数の交点 (0, Rc) の角を半径 R の円弧で丸める。円は x = 0(Y 軸)に接し(中心 (R, yc))、
  カップ関数にも接する。リムの内径(x = 0 での径)は 2·yc。
- カップ: 円弧の接点 xt から x = Lc まで、関数の径(刻み STEP)。
- スロート: ⌀2·Rt の円筒。x = Lc から X_BB まで(RefMP では x = 30.56〜34.6)。Lc を変えるとこの長さで吸収する(Lc < X_BB)。
- バックボア: x = X_BB〜64、⌀2·Rt → ⌀6.5。吹込管と同じ log 型(s_bb、0 で単純なテーパー。backbore)。
"""


from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
from scipy.optimize import brentq, fsolve

X_BB = 34.60  # RefMP のバックボアの始まり(⌀4.5)
MP_LEN = 64.0
D_EXIT = 6.5
STEP = 0.5  # カップの刻み (mm)
N_RIM = 24  # リムの円弧の分割数


@dataclass(frozen=True)
class Cup:
    Lc: float  # カップの深さ
    Rc: float  # カップの始まりの半径
    Rt: float  # スロートの半径
    ang0: float  # 始まりの傾き(度、負)
    beta: float  # 変曲点の位置(Lc に対する比)
    R: float = 1.5  # リムのフィレットの半径
    s_bb: float = 0.0  # バックボアの log 型の形のパラメータ(0 で単純なテーパー、> 0 で中膨らみ)

    def with_(self, **kw) -> "Cup":
        return replace(self, **kw)

    @property
    def tau(self) -> float:
        """臨界の傾き (Rt − Rc)/Lc。tan(ang0) > tau なら U カップ。"""
        return (self.Rt - self.Rc) / self.Lc

    @property
    def is_u(self) -> bool:
        return np.tan(np.deg2rad(self.ang0)) > self.tau


def solve(c: Cup, guess=(10.0, 1.0, 1.0)) -> tuple[float, float, float]:
    """(a, b, c)。収束しない・形が単調でないときは ValueError。"""
    t0 = np.tan(np.deg2rad(c.ang0))
    al = c.beta * c.Lc

    def eqs(v):
        a, b, cc = v
        return [a * np.arctan(b * (0 - al)) + cc - c.Rc, a * np.arctan(b * (c.Lc - al)) + cc - c.Rt, a * b / ((b * al) ** 2 + 1) - t0]

    best = None
    for g in (guess, (3.0, -0.2, 5.0), (-3.0, 0.2, 5.0), (1.0, -1.0, 5.0), (-1.0, 1.0, 5.0), (10.0, -0.05, 5.0)):
        v, info, ier, _ = fsolve(eqs, g, full_output=True, xtol=1e-13)
        if ier == 1 and max(abs(np.array(eqs(v)))) < 1e-9:
            best = tuple(float(x) for x in v)
            break
    if best is None:
        raise ValueError(f"cup function did not converge: {c}")
    x = np.linspace(0, c.Lc, 2001)
    y = radius(c, x, best)
    if np.any(np.diff(y) > 1e-12):
        raise ValueError(f"cup profile is not monotonic: {c}")
    return best


def radius(c: Cup, x, abc=None):
    a, b, cc = abc if abc is not None else solve(c)
    return a * np.arctan(b * (np.asarray(x, float) - c.beta * c.Lc)) + cc


def _relabel(rows, label):
    return [(df, db, r, label) for df, db, r, _ in rows]


def _cut(rows, x0, x1):
    """行 (df, db, r) を x0〜x1 で切り出す(行の中で切るときは直線で補間)。"""
    out, x = [], 0.0
    for df, db, r, lab in rows:
        a, b = max(x, x0), min(x + r, x1)
        if b > a + 1e-9:
            da = df + (db - df) * (a - x) / r
            dbb = df + (db - df) * (b - x) / r
            out.append((da, dbb, b - a, lab))
        x += r
    return out


def slope(c: Cup, x, abc):
    a, b, _ = abc
    return a * b / (1 + (b * (np.asarray(x, float) - c.beta * c.Lc)) ** 2)


def fillet(c: Cup, abc=None) -> tuple[float, float]:
    """(xt, yc): リムの円弧(中心 (R, yc)、x = 0 に接する)がカップ関数に接する点の x と、円の中心の高さ。"""
    abc = abc if abc is not None else solve(c)

    def g(x):  # 接点 x の法線を R 進んだ点の x 座標 − R
        s = slope(c, x, abc)
        return x - c.R * s / np.sqrt(1 + s * s) - c.R

    xt = brentq(g, 0.0, c.Lc)
    s = slope(c, xt, abc)
    yc = float(radius(c, xt, abc) + c.R / np.sqrt(1 + s * s))
    return float(xt), yc


def backbore(c: Cup, x):
    """バックボアの径(x = X_BB〜MP_LEN)。吹込管と同じ log 型 D = d0 + (d1 − d0)·ln(1 + (e^s − 1)·u)/s、u = (x − X_BB)/(MP_LEN − X_BB)。
    d0 = 2·Rt、d1 = D_EXIT。s = 0 は単純なテーパー。"""
    u = np.clip((np.asarray(x, float) - X_BB) / (MP_LEN - X_BB), 0.0, 1.0)
    w = u if abs(c.s_bb) < 1e-12 else np.log1p(np.expm1(c.s_bb) * u) / c.s_bb
    return 2 * c.Rt + (D_EXIT - 2 * c.Rt) * w


def bulge(c: Cup) -> tuple[float, float]:
    """(h, x_h): 単純なテーパーからの径の差の最大値と、その位置。"""
    x = np.linspace(X_BB, MP_LEN, 5901)
    diff = backbore(c, x) - backbore(c.with_(s_bb=0.0), x)
    i = int(np.argmax(np.abs(diff)))
    return float(diff[i]), float(x[i])


def mp_rows(c: Cup | None, refmp) -> list:
    """マウスピースの行 (df, db, 長さ, 注記)。c が None なら RefMP そのまま(注記だけ付け替え)。refmp は RefMP の行(x = 0〜64)。"""
    assert abs(sum(r[2] for r in refmp) - MP_LEN) < 1e-6
    if c is None:
        return _relabel(refmp, "RefMP")
    if c.Lc >= X_BB:
        raise ValueError(f"cup too deep for the throat cylinder: Lc {c.Lc} >= {X_BB}")
    abc = solve(c)
    xt, yc = fillet(c, abc)
    # リム: 円弧を角度で等分(x = 0 では x 方向に接するので、角度で刻むと端面の近くが細かくなる)
    s = slope(c, xt, abc)
    phi_t = np.arctan2(-1.0, s)  # 中心から接点への向き((s, -1) の向き。左下の 1/4 円の中)
    ph = np.linspace(np.pi, phi_t + 2 * np.pi if phi_t < 0 else phi_t, N_RIM + 1)
    px, pr = c.R + c.R * np.cos(ph), yc + c.R * np.sin(ph)
    px[0], px[-1], pr[-1] = 0.0, xt, radius(c, xt, abc)
    rows = [(2 * float(pr[i]), 2 * float(pr[i + 1]), float(px[i + 1] - px[i]), "rim") for i in range(N_RIM)]
    n = max(1, int(np.ceil((c.Lc - xt) / STEP)))
    xs = np.linspace(xt, c.Lc, n + 1)
    d = 2 * radius(c, xs, abc)
    d[-1] = 2 * c.Rt
    rows += [(float(d[i]), float(d[i + 1]), float(xs[i + 1] - xs[i]), "cup") for i in range(n)]
    rows.append((2 * c.Rt, 2 * c.Rt, X_BB - c.Lc, "throat"))
    n = max(1, int(np.ceil((MP_LEN - X_BB) / STEP)))
    xs = np.linspace(X_BB, MP_LEN, n + 1)
    d = backbore(c, xs)
    rows += [(float(d[i]), float(d[i + 1]), float(xs[i + 1] - xs[i]), "backbore") for i in range(n)]
    assert all(r[2] > 0 for r in rows) and abs(sum(r[2] for r in rows) - MP_LEN) < 1e-6
    return rows


def volume(rows, x0=0.0, x1=None) -> float:
    """行の x0〜x1 の容積 (mm3、円錐台)。"""
    v = 0.0
    for df, db, r, _ in _cut(rows, x0, x1 if x1 is not None else 1e9):
        v += np.pi * r / 12 * (df * df + df * db + db * db)
    return v


def profile_xy(rows):
    """(x, D) の点列(図用)。"""
    xs, ds, x = [0.0], [rows[0][0]], 0.0
    for df, db, r, _ in rows:
        x += r
        xs.append(x)
        ds.append(db)
    return np.array(xs), np.array(ds)
