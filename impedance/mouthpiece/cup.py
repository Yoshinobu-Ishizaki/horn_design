"""マウスピースのカップ関数(mensur/mouthpiece/cup_profile_notebook.jl の Python 版)と、カップを差し替えたマウスピースの行。

カップ関数(x はカップの始まりから、半径):
    f(x) = a·atan(b·(x − β·Lc)) + c
条件: f(0) = Rc、f(Lc) = Rt、f'(0) = tan(ang0)。β を決めれば a, b, c が 3 条件から決まる(ノートブックと同じ連立方程式)。

マウスピースは RefMP(kanutils のサンプルの x = 0〜64、出口 ⌀6.5)を基にし、カップの区間だけを関数で置き換える:
- リム: RefMP の x = 0〜X_CUP の行。径はカップの始まりの径 2·Rc に合うように平行移動する。
- カップ: x = X_CUP から長さ Lc、関数の径(刻み STEP)。
- スロート: ⌀2·Rt の円筒。カップの終わりから X_BB まで(RefMP では x = 30.56〜34.6)。
- バックボア: RefMP の x = X_BB〜64。⌀4.5 の始まりを ⌀2·Rt に合わせ、出口 ⌀6.5 は変えない(差を出口に向かって直線で 0 に)。
Lc を変えるとスロートの円筒の長さが変わり、マウスピースの長さは変わらない(X_CUP + Lc < X_BB の範囲)。
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
from scipy.optimize import fsolve

X_CUP = 2.44  # RefMP のリムの終わり(⌀17.11)= カップの始まり
X_BB = 34.60  # RefMP のバックボアの始まり(⌀4.5)
MP_LEN = 64.0
D_EXIT = 6.5
STEP = 0.5  # カップの刻み (mm)


@dataclass(frozen=True)
class Cup:
    Lc: float  # カップの深さ
    Rc: float  # カップの始まりの半径
    Rt: float  # スロートの半径
    ang0: float  # 始まりの傾き(度、負)
    beta: float  # 変曲点の位置(Lc に対する比)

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


def mp_rows(c: Cup | None, refmp) -> list:
    """マウスピースの行 (df, db, 長さ, 注記)。c が None なら RefMP そのまま(注記だけ付け替え)。refmp は RefMP の行(x = 0〜64)。"""
    assert abs(sum(r[2] for r in refmp) - MP_LEN) < 1e-6
    if c is None:
        return _relabel(refmp, "RefMP")
    if X_CUP + c.Lc >= X_BB:
        raise ValueError(f"cup too deep for the throat cylinder: Lc {c.Lc} > {X_BB - X_CUP}")
    rim = _cut(refmp, 0.0, X_CUP)
    dd = 2 * c.Rc - rim[-1][1]
    rows = [(df + dd, db + dd, r, "rim") for df, db, r, _ in rim]
    abc = solve(c)
    n = max(1, int(np.ceil(c.Lc / STEP)))
    xs = np.linspace(0, c.Lc, n + 1)
    d = 2 * radius(c, xs, abc)
    d[0], d[-1] = 2 * c.Rc, 2 * c.Rt
    rows += [(float(d[i]), float(d[i + 1]), float(xs[i + 1] - xs[i]), "cup") for i in range(n)]
    rows.append((2 * c.Rt, 2 * c.Rt, X_BB - X_CUP - c.Lc, "throat"))
    bb = _cut(refmp, X_BB, MP_LEN)
    d0 = bb[0][0]
    x = 0.0
    span = MP_LEN - X_BB
    for df, db, r, _ in bb:
        w0, w1 = 1 - x / span, 1 - (x + r) / span
        rows.append((df + (2 * c.Rt - d0) * w0, db + (2 * c.Rt - d0) * w1, r, "backbore"))
        x += r
    assert abs(sum(r[2] for r in rows) - MP_LEN) < 1e-6 and abs(rows[-1][1] - D_EXIT) < 1e-6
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
