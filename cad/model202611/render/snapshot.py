"""モデルを、OCP Viewer も GPU も Blender も使わずに PNG にする(クラウドで作業してスマホで見るため。2026-12-26)。

三角形に分け、numpy の Z バッファで描く。色は top_spin_gif.material(真鍮・銀・ゴム)。画像は output/snapshots/(git 管理外)。
--run を付けると、表示のスクリプトを OCP_HEADLESS=1 で動かしてから描く。付けなければ、最後に表示(記録)した形を描く。

    uv run python cad/model202611/render/snapshot.py --run cad/model_horner/ocp/model_horner.py [スクリプトの引数...]
    uv run python cad/model202611/render/snapshot.py --views front,iso --size 1600 --name horner
    uv run python cad/model202611/render/snapshot.py --only '^lever|revolver' --views front       # 名前(正規表現)で選んだ部品だけ
    uv run python cad/model202611/render/snapshot.py --box=-65,-85,-10,125,95,80 --views valves    # 範囲(x0,y0,z0,x1,y1,z1)を拡大

--run より後ろは、すべて動かすスクリプトの引数になる(snapshot の引数は --run より前に書く)。
向き(見る人のいる側。cad/model_horner/tools/render_views.py と同じ): front = −Z、back = +Z、iso、valves、left、right、top。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
REG = Path(os.environ.get("OCP_VIEWER_REGISTRY") or ROOT / "output/viewer_registry")
OUT = ROOT / "output/snapshots"
# 名前: (見る人のいる側, 画面の上)
VIEWS = {
    "front": ((0, 0, -1), (0, 1, 0)),
    "back": ((0, 0, 1), (0, 1, 0)),
    "iso": ((-0.55, 0.35, -1), (0, 1, 0)),
    "valves": ((0.45, 0.55, -1), (0, 1, 0)),
    "left": ((-1, 0, 0), (0, 1, 0)),
    "right": ((1, 0, 0), (0, 1, 0)),
    "top": ((0, 1, 0), (0, 0, 1)),
}
SS = 2  # 縦横 2 倍で描いて縮める
TOL, ANG_TOL = 0.1, 0.2  # 三角形に分けるときの弦の誤差 (mm) と角度の誤差 (rad)


def load(only: str | None):
    """記録した形の (頂点, 三角形, 頂点の法線, 三角形ごとの材質)。法線は面ごとに平均するので、面の境の角は残る。"""
    sys.argv, argv = sys.argv[:1], sys.argv  # top_spin_gif が引数を読まないように
    sys.path[:0] = [str(HERE), str(HERE.parent)]
    import top_spin_gif as TS

    sys.argv = argv
    from build123d import import_brep

    TS.TOL, TS.ANG_TOL = TOL, ANG_TOL
    index = REG / "index.json"
    if not index.exists():
        sys.exit(f"{index} が無い。先にモデルを表示するか、--run <スクリプト> を付ける")
    vs, ts, ms, off = [], [], [], 0
    for name, info in json.loads(index.read_text(encoding="utf-8"))["parts"].items():
        if not info["faces"] or (only and not re.search(only, name)):
            continue
        v, t = TS.tessellate(import_brep(str(REG / info["file"])))
        vs.append(v)
        ts.append(t + off)
        ms.append(np.full(len(t), TS.material(name)))
        off += len(v)
    if not off:
        sys.exit("描く部品が無い(--only の名前を確かめる)")
    print(f"{len(vs)} parts")
    v, t, m = np.vstack(vs), np.vstack(ts), np.concatenate(ms)
    fn = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    n = np.stack([np.bincount(t.ravel(), np.repeat(fn[:, i], 3), len(v)) for i in range(3)], 1)
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    return v, t, n, m, TS


def axes(view: str):
    """画面の右・上・見る人の側の単位ベクトル。"""
    w, up = (np.array(a, float) for a in VIEWS[view])
    w /= np.linalg.norm(w)
    r = np.cross(up, w)
    r /= np.linalg.norm(r)
    return r, np.cross(w, r), w


def rasterize(p, t, W, H):
    """Z バッファ。p は画面の座標 (x, y, 見る人への近さ)。(描く画素, その三角形の番号, 重心座標)。
    三角形を画素の行に分け、行ごとに三角形の中の x の範囲だけを塗る(細長い三角形でも、外接する箱の全体は計算しない)。"""
    q = p[t]
    a, e1, e2 = q[:, 0], q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]
    area = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]
    y0 = np.clip(np.ceil(q[..., 1].min(1) - 0.5), 0, H).astype(int)
    y1 = np.clip(np.floor(q[..., 1].max(1) - 0.5), -1, H - 1).astype(int)
    ids = np.flatnonzero((np.abs(area) > 1e-9) & (y1 >= y0))
    # 重心座標 w1 = g1·x + h1、w2 = g2·x + h2(行ごと)、w0 = 1 − w1 − w2
    g1, g2 = np.zeros(len(t)), np.zeros(len(t))
    g1[ids], g2[ids] = e2[ids, 1] / area[ids], -e1[ids, 1] / area[ids]

    def spread(n):
        """[0..n0-1, 0..n1-1, ...] と、もとの番号。"""
        k = np.repeat(np.arange(len(n)), n)
        return np.arange(len(k)) - np.repeat(np.cumsum(n) - n, n), k

    dy, k = spread((y1 - y0 + 1)[ids])
    row_t = ids[k]
    row_y = y0[row_t] + dy
    cy = row_y + 0.5 - a[row_t, 1]
    h1 = -cy * e2[row_t, 0] / area[row_t] - g1[row_t] * a[row_t, 0]
    h2 = cy * e1[row_t, 0] / area[row_t] - g2[row_t] * a[row_t, 0]
    lo, hi = np.zeros(len(row_t)), np.full(len(row_t), float(W))
    for g, h in ((g1[row_t], h1), (g2[row_t], h2), (-g1[row_t] - g2[row_t], 1 - h1 - h2)):
        with np.errstate(divide="ignore", invalid="ignore"):
            x = -h / g
        lo = np.where(g > 0, np.maximum(lo, x), lo)
        hi = np.where(g < 0, np.minimum(hi, x), hi)
        hi = np.where((g == 0) & (h < 0), -1.0, hi)
    x0 = np.clip(np.ceil(lo - 0.5 - 1e-6), 0, W).astype(int)
    x1 = np.clip(np.floor(hi - 0.5 + 1e-6), -1, W - 1).astype(int)
    n = np.maximum(x1 - x0 + 1, 0)

    zbuf, tid = np.full(W * H, -np.inf), np.full(W * H, -1)
    cut = np.searchsorted(np.cumsum(n), np.arange(0, n.sum() + 4_000_000, 4_000_000), side="right")  # メモリのため、約 400 万画素ずつ
    for s0, s1 in zip(cut[:-1], cut[1:]):
        dx, k = spread(n[s0:s1])
        k = k + s0
        x, tr = x0[k] + dx, row_t[k]
        w1, w2 = g1[tr] * (x + 0.5) + h1[k], g2[tr] * (x + 0.5) + h2[k]
        z = a[tr, 2] + w1 * e1[tr, 2] + w2 * e2[tr, 2]
        pix = row_y[k] * W + x
        np.maximum.at(zbuf, pix, z)
        win = z == zbuf[pix]
        tid[pix[win]] = tr[win]
    vis = np.flatnonzero(tid >= 0)
    tr = tid[vis]
    dx, dy = vis % W + 0.5 - a[tr, 0], vis // W + 0.5 - a[tr, 1]
    w1 = (dx * e2[tr, 1] - dy * e2[tr, 0]) / area[tr]
    w2 = (dy * e1[tr, 0] - dx * e1[tr, 1]) / area[tr]
    return vis, tr, np.c_[1 - w1 - w2, w1, w2]


def draw(mesh, view: str, size: int, box=None):
    """1 枚描く。長い辺が size になり、box(か全体)がちょうど収まる。"""
    from PIL import Image

    v, t, n, m, TS = mesh
    R = np.array(axes(view))
    p = v @ R.T
    pts = p if box is None else np.array([[x, y, z] for x in box[::3] for y in box[1::3] for z in box[2::3]]) @ R.T
    lo, hi = pts[:, :2].min(0), pts[:, :2].max(0)
    span = hi - lo
    scale = size * SS * 0.95 / span.max()
    W, H = (int(np.ceil(s * scale + 0.05 * size * SS)) for s in span)
    c = (lo + hi) / 2
    s = np.c_[W / 2 + (p[:, 0] - c[0]) * scale, H / 2 - (p[:, 1] - c[1]) * scale, p[:, 2] * scale]
    pix, tri, w = rasterize(s, t, W, H)
    nn = np.einsum("ij,ijk->ik", w, n[t[tri]]) @ R.T
    nn /= np.maximum(np.linalg.norm(nn, axis=1), 1e-12)[:, None]
    nn *= np.where(nn[:, 2:] < 0, -1.0, 1.0)  # 裏(開いた面・ベルの内側)も見えるように
    light = np.array([-0.35, 0.45, 0.82])
    light /= np.linalg.norm(light)
    half = (light + [0, 0, 1]) / np.linalg.norm(light + [0, 0, 1])
    lam, spec = np.clip(nn @ light, 0, 1), np.clip(nn @ half, 0, 1) ** 24
    img = np.full((W * H, 3), TS.BG, np.uint8)
    img[pix] = np.clip(TS.COLORS[m[tri]] * (0.36 + 0.64 * lam[:, None]) + 100 * TS.SPEC[m[tri], None] * spec[:, None], 0, 255)
    return Image.fromarray(img.reshape(H, W, 3)).resize((W // SS, H // SS), Image.LANCZOS)


def main() -> None:
    ap = argparse.ArgumentParser(description="モデルを PNG にする(ビューア不要)")
    ap.add_argument("--views", default="front,back,iso", help=f"カンマ区切り: {', '.join(VIEWS)}")
    ap.add_argument("--size", type=int, default=1400, help="長い辺の画素数")
    ap.add_argument("--only", help="描く部品の名前(正規表現)")
    ap.add_argument("--box", help="拡大する範囲 x0,y0,z0,x1,y1,z1 (mm)")
    ap.add_argument("--name", help="ファイル名の頭(既定は --run のスクリプト名か snapshot)")
    ap.add_argument("--run", nargs=argparse.REMAINDER, help="先に動かす表示のスクリプトと、その引数")
    a = ap.parse_args()
    views = a.views.split(",")
    if bad := [x for x in views if x not in VIEWS]:
        ap.error(f"向き {bad} は無い。{', '.join(VIEWS)} から選ぶ")
    box = None if a.box is None else [float(x) for x in a.box.split(",")]
    if box is not None and len(box) != 6:
        ap.error("--box は 6 つの数 x0,y0,z0,x1,y1,z1")
    if a.run is not None:
        if not a.run:
            ap.error("--run の後ろにスクリプトを書く")
        r = subprocess.run([sys.executable, *a.run], cwd=ROOT, env=dict(os.environ, OCP_HEADLESS="1", PYTHONDONTWRITEBYTECODE="1"))
        if r.returncode:
            sys.exit(r.returncode)
    name = a.name or (Path(a.run[0]).stem if a.run else "snapshot")
    t0 = time.time()
    mesh = load(a.only)
    OUT.mkdir(parents=True, exist_ok=True)
    for x in views:
        f = OUT / f"{name}_{x}.png"
        draw(mesh, x, a.size, box).save(f)
        print(f, flush=True)
    print(f"{len(mesh[1])} triangles, {time.time() - t0:.1f} s")


if __name__ == "__main__":
    main()
