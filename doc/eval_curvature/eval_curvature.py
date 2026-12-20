"""曲線の曲がりの程度を測る量 K1(全絶対曲率)と K2(正規化 RMS 曲率)を計算する。

定義は同じフォルダの eval_curvature.md:

    K1 = ∫|κ| ds
    K2 = sqrt(L ∫κ² ds)

曲線は点列(折れ線、2次元または3次元)で与える。各頂点の転回角 Δθ_i と、
頂点まわりの長さ ℓ_i(隣接する2辺の長さの平均)から

    K1 ≈ Σ|Δθ_i|,   K2 ≈ sqrt(L Σ Δθ_i² / ℓ_i)

で求める。最適化の目的関数には平方根のない k2_squared() を使う。

使い方:
    from eval_curvature import curvature_measures, k2, k2_squared
    m = curvature_measures(points)            # 開曲線
    m = curvature_measures(points, closed=True)  # 閉曲線(終点と始点を結ぶ)
    print(m.k1, m.k2)

    uv run python doc/eval_curvature/eval_curvature.py   # 既知の曲線での確認
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class CurvatureMeasures:
    length: float  # 全長 L
    k1: float  # 全絶対曲率 ∫|κ| ds [rad]
    k2: float  # 正規化 RMS 曲率 sqrt(L ∫κ² ds) [rad]

    @property
    def k2_squared(self) -> float:
        """L ∫κ² ds(最適化の目的関数向け)"""
        return self.k2**2

    @property
    def nonuniformity(self) -> float:
        """K2 / K1 ≥ 1(|κ| 一定で 1)。K1 = 0 なら nan。"""
        return self.k2 / self.k1 if self.k1 > 0 else float("nan")


def _turning(points, closed: bool):
    """各頂点の転回角 Δθ_i [rad]、頂点まわりの長さ ℓ_i、全長 L を返す。"""
    p = np.asarray(points, dtype=float)
    if p.ndim != 2 or p.shape[1] not in (2, 3):
        raise ValueError("points は (N, 2) または (N, 3) の配列で与える")
    if closed and np.allclose(p[0], p[-1]):
        p = p[:-1]  # 終点が始点と同じなら重複を外す
    if p.shape[1] == 2:
        p = np.column_stack([p, np.zeros(len(p))])

    e = np.roll(p, -1, axis=0) - p if closed else np.diff(p, axis=0)
    h = np.linalg.norm(e, axis=1)
    if np.any(h <= 0):
        raise ValueError("長さ 0 の辺がある(同じ点が続いている)")
    length = float(h.sum())

    # 頂点 i の前の辺 a と後の辺 b
    if closed:
        a, b = np.roll(e, 1, axis=0), e
        ha, hb = np.roll(h, 1), h
    else:
        if len(e) < 2:
            return np.zeros(0), np.zeros(0), length
        a, b = e[:-1], e[1:]
        ha, hb = h[:-1], h[1:]

    # 符号なしの転回角(3次元でも使える)。atan2 なので 0 や π 付近でも精度が落ちない。
    dtheta = np.arctan2(np.linalg.norm(np.cross(a, b), axis=1), np.einsum("ij,ij->i", a, b))
    ell = 0.5 * (ha + hb)
    return dtheta, ell, length


def curvature_measures(points, closed: bool = False) -> CurvatureMeasures:
    """点列(折れ線)から L、K1、K2 を求める。"""
    dtheta, ell, length = _turning(points, closed)
    k1 = float(np.sum(dtheta))
    k2 = float(np.sqrt(length * np.sum(dtheta**2 / ell)))
    return CurvatureMeasures(length=length, k1=k1, k2=k2)


def k2(points, closed: bool = False) -> float:
    """正規化 RMS 曲率 K2 = sqrt(L ∫κ² ds)。評価値として使う。"""
    return curvature_measures(points, closed).k2


def k2_squared(points, closed: bool = False) -> float:
    """K2² = L ∫κ² ds。最適化の目的関数として使う(0 でも滑らか)。"""
    dtheta, ell, length = _turning(points, closed)
    return float(length * np.sum(dtheta**2 / ell))


def k2_from_curvature(s, kappa) -> float:
    """弧長 s と曲率 κ(s) の標本から K2 を求める(台形則)。κ の符号は問わない。"""
    s = np.asarray(s, dtype=float)
    kappa = np.asarray(kappa, dtype=float)
    length = float(s[-1] - s[0])
    return float(np.sqrt(length * np.trapezoid(kappa**2, s)))


# ---------------------------------------------------------------------------
# 既知の曲線での確認


def _arc(radius, theta, n, sign=1.0):
    """原点から +x 向きに出る中心角 Θ の円弧。sign=+1 で左曲がり、-1 で右曲がり。"""
    t = np.linspace(0.0, theta, n + 1)
    return np.column_stack([radius * np.sin(t), sign * radius * (1 - np.cos(t))])


def _s_curve(radius, theta, n):
    """左に Θ 曲がる円弧の後に、右に Θ 曲がる円弧をつないだ S 字。"""
    t = np.linspace(0.0, theta, n + 1)
    left = np.column_stack([radius * np.sin(t), radius * (1 - np.cos(t))])
    # 右曲がりの円弧は、左曲がりの円弧を終点まわりに点対称に置いたもの
    end = left[-1]
    right = 2 * end - left[::-1]
    return np.vstack([left, right[1:]])


def _self_test():
    th = np.pi / 2
    n = 2000
    cases = [
        ("直線", np.column_stack([np.linspace(0, 1, 50), np.zeros(50)]), False, 0.0, 0.0),
        ("円弧 Θ=π/2 (R=1)", _arc(1.0, th, n), False, th, th),
        ("円弧 Θ=π/2 (R=10、相似)", _arc(10.0, th, n), False, th, th),
        ("円弧 Θ=π/2 右曲がり", _arc(1.0, th, n, sign=-1.0), False, th, th),
        ("S字 Θ=π/2", _s_curve(1.0, th, n), False, 2 * th, 2 * th),
    ]
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    cases.append(("円 (閉曲線)", np.column_stack([np.cos(t), np.sin(t)]), True, 2 * np.pi, 2 * np.pi))
    # 3次元: つる巻線 1 巻き(κ 一定なので K2 = K1 = κL)
    r, c = 1.0, 0.3
    t3 = np.linspace(0, 2 * np.pi, n + 1)
    helix = np.column_stack([r * np.cos(t3), r * np.sin(t3), c * t3])
    kl = r / (r**2 + c**2) * 2 * np.pi * np.hypot(r, c)
    cases.append(("つる巻線 1 巻き (3次元)", helix, False, kl, kl))

    print(f"{'曲線':<26}{'K1':>10}{'K1 理論':>10}{'K2':>10}{'K2 理論':>10}")
    for name, pts, closed, k1_ref, k2_ref in cases:
        m = curvature_measures(pts, closed)
        print(f"{name:<26}{m.k1:10.5f}{k1_ref:10.5f}{m.k2:10.5f}{k2_ref:10.5f}")

    # 曲率が集中する例: 長さ 2 の直線の真ん中だけ半径 0.05 で 90° 曲げる
    # K1 = π/2 のまま、K2 = sqrt(L·(π/2)/R) で集中するほど大きい
    R = 0.05
    straight = (2.0 - R * th) / 2
    a = np.column_stack([np.linspace(-straight, 0, 200), np.zeros(200)])
    tt = np.linspace(0, th, 400)
    arc = np.column_stack([R * np.sin(tt), R * (1 - np.cos(tt))])
    b = np.column_stack([np.full(200, R), R + np.linspace(0, straight, 200)])
    pts = np.vstack([a, arc[1:], b[1:]])
    m = curvature_measures(pts)
    print(
        f"\n曲がりの集中(L=2、R=0.05 で 90°): K1={m.k1:.5f} (π/2={th:.5f}), "
        f"K2={m.k2:.5f} (理論 {np.sqrt(2.0 * th / R):.5f}), K2/K1={m.nonuniformity:.3f}"
    )

    # 曲率の標本から
    s = np.linspace(0, th, 1001)
    print(f"k2_from_curvature(円弧 Θ=π/2, R=1): {k2_from_curvature(s, np.ones_like(s)):.5f}")


if __name__ == "__main__":
    _self_test()
