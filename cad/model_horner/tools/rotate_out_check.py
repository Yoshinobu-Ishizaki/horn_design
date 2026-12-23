"""F 管抜差を、短い中管 2 が外管から抜けた後に、残った中管 1 を軸に回しながら抜けるかを調べる(2026-12-23 ユーザー案)。

形は直前に表示した model_horner の保存済みの形(pullout_check と同じ)。抜く量 s × 回す角 θ(+X から見て反時計回りが +)の格子で、
動く部品(頭管・中管 2・桂 2)とほかの部品(外管 2 も)の最短距離を表面の点で概算し、θ = 0 の始まりから抜き切りまでの、最小の隙間が一番大きい道を探す。

    timeout 100 uv run python cad/model_horner/tools/rotate_out_check.py  # GAP_CHECK_REQUESTED
"""

from __future__ import annotations

import heapq
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pullout_check import REG, points  # noqa: E402

# θ > 0 で中管 2 の側が動く向き: 中管 2 は中管 1 の −Y 側なので、−Z へ下がる
DS, DTH, TH_MAX, FREE, CLEAR = 1.0, 3.0, 120.0, 1.0, 5.0  # 刻み、角の刻みと範囲、回し始める前の中管 2 の先端の余裕、抜けた先の余裕
CAP = 8.0  # これより離れていれば 8 とみなす
COARSE = 2.5  # 格子を探すときの、動く側の点の間隔(見つけた道は間引かない点で確かめる)


def main():
    from build123d import import_brep
    from scipy.spatial import cKDTree

    t0 = time.time()
    names = [n for n in json.loads((REG / "index.json").read_text())["parts"] if "centerline" not in n]
    ld = lambda n: import_brep(str(REG / f"{n}.brep"))  # noqa: E731
    bx = lambda s: np.array([list(s.bounding_box().min), list(s.bounding_box().max)])  # noqa: E731
    mov = {n: ld(n) for n in ("f_slide_bow", "f_slide_inner_tube_2", "f_slide_ferrule_2")}
    i1, o1, i2, o2 = (bx(ld(f"f_slide_{n}")) for n in ("inner_tube_1", "outer_tube_1", "inner_tube_2", "outer_tube_2"))
    c = i1.mean(axis=0)  # 中管 1 の軸(X に平行)
    s1 = i1[1, 0] - o1[0, 0]  # 中管 1 の先端(+X)が外管 1 の開いた端(−X)に来る抜き量
    s2 = i2[1, 0] - o2[0, 0]
    P = np.vstack([points(s) for s in mov.values()])
    rad = np.linalg.norm(P[:, 1:] - c[1:], axis=1).max() + CAP
    x0, x1 = P[:, 0].min() - s1 - CLEAR - CAP, P[:, 0].max() - s2 + CAP
    Q, who = [], []
    skip = set(mov) | {"f_slide_inner_tube_1", "f_slide_outer_tube_1", "f_slide_ferrule_1"}
    obs = [n for n in names if n not in skip]
    for n in obs:
        s = ld(n)
        b = bx(s)
        if b[0, 0] > x1 or b[1, 0] < x0 or (b[0, 1:] > c[1:] + rad).any() or (b[1, 1:] < c[1:] - rad).any():
            continue
        q = points(s)
        q = q[(q[:, 0] > x0) & (q[:, 0] < x1) & (np.linalg.norm(q[:, 1:] - c[1:], axis=1) < rad)]
        Q.append(q)
        who += [n] * len(q)
    tr, who = cKDTree(np.vstack(Q)), np.array(who)
    print(f"tube 2 leaves its outer at {s2:.1f}, tube 1 at {s1:.1f}; axis y {c[1]:.2f} z {c[2]:.2f}; {len(P)} moving points, {len(who)} fixed points, {time.time() - t0:.0f} s", flush=True)
    Pf = P
    P = Pf[np.unique(np.round(Pf / COARSE).astype(int), axis=0, return_index=True)[1]]

    def turned(p, th):
        a = np.radians(th)
        R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
        return np.c_[p[:, 0], (p[:, 1:] - c[1:]) @ R.T + c[1:]]

    S = np.append(np.arange(s2 + FREE, s1 + CLEAR, DS), s1 + CLEAR)
    TH = np.arange(-TH_MAX, TH_MAX + 1e-9, DTH)
    D, W = np.zeros((len(S), len(TH))), np.empty((len(S), len(TH)), object)
    for j, th in enumerate(TH):
        p = turned(P, th)
        for i, s in enumerate(S):
            r, k = tr.query(p - [s, 0, 0], distance_upper_bound=CAP, workers=-1)
            m = int(r.argmin())
            D[i, j], W[i, j] = min(r[m], CAP), who[k[m]] if np.isfinite(r[m]) else "-"
    print(f"grid {D.shape}, {time.time() - t0:.0f} s", flush=True)
    for j in range(len(TH)):
        if j % 5 == 0:
            print(f"  θ {TH[j]:6.0f}: " + " ".join(f"{D[i, j]:4.1f}" for i in range(0, len(S), 2)) + f"   closest at the end: {W[-1, j]}")
    print("  (columns: pull " + " ".join(f"{s:.0f}" for s in S[::2]) + ")")
    j0 = int(np.argmin(abs(TH)))
    best, prev, h = {(0, j0): D[0, j0]}, {}, [(-D[0, j0], 0, j0)]
    while h:
        v, i, j = heapq.heappop(h)
        if i == len(S) - 1:
            path = [(i, j)]
            while path[-1] in prev:
                path.append(prev[path[-1]])
            path = path[::-1]
            fine = []
            for a, b in path:
                r, k = tr.query(turned(Pf, TH[b]) - [S[a], 0, 0], distance_upper_bound=CAP, workers=-1)
                m = int(r.argmin())
                fine.append((min(float(r[m]), CAP), who[k[m]] if np.isfinite(r[m]) else "-"))
            m = min(range(len(path)), key=lambda q: fine[q][0])
            print(f"best path (all points): smallest gap {fine[m][0]:.2f} at pull {S[path[m][0]]:.1f}, θ {TH[path[m][1]]:.0f} ({fine[m][1]})")
            for (a, b), (g, w) in zip(path, fine):
                print(f"    pull {S[a]:5.1f}  θ {TH[b]:5.0f}  gap {g:.2f}  {w}")
            break
        for di, dj in ((1, 0), (0, 1), (0, -1), (1, 1), (1, -1)):
            q = (i + di, j + dj)
            if q[0] < len(S) and 0 <= q[1] < len(TH):
                g = min(-v, D[q])
                if g > best.get(q, -1):
                    best[q], prev[q] = g, (i, j)
                    heapq.heappush(h, (-g, *q))
    print(f"{time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
