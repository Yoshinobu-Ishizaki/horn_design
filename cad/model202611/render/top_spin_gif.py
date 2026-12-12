"""組立全体を top view(+X が左・+Y が上、−Z 側から見る)から始めて、画面の縦(モデルの Y 軸)まわりに 360° 回す軽い GIF。
Blender は使わない(写実的なレンダリングはしない)。部品を三角形に分け、面の向きによる陰影だけをつけ、奥から順に塗る。

- 形: ビューアに最後に出した組立全体(output/viewer_registry)。芯線などの線だけの形は除く。
- 色: 銀色(外管・桂・マウスピース・ベルスクリュー・レバー部品・バルブキャップ・支柱・指掛け・引手環・補強板)、光沢のある真鍮色
  (管と植込管)、ゴム(黒)。回転台・ストッパも銀色。部品の名前で分ける(material)。
- 三角形は output/render/model202611/top_spin_mesh.npz に覚える(形を出し直したら --remesh)。

    uv run python cad/model202611/render/top_spin_gif.py [--frames 60] [--size 400] [--remesh]
"""

from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import model_paths  # noqa: E402

ROOT = model_paths.ROOT
REG = ROOT / "output/viewer_registry"
MESH = ROOT / "output/render/model202611/top_spin_mesh.npz"
OUT = HERE / "model202611_top_spin.gif"
TOL, ANG_TOL = 0.15, 0.35  # 三角形に分けるときの弦の誤差 (mm) と角度の誤差 (rad)。軽さ優先
# 材料の色(2026-12-12 ユーザー指定): 銀色 = 外管・桂(止め輪を含む)・マウスピース・ベルスクリュー・レバー部品・バルブキャップ(植込底)・
# 支柱(座・芯・ステー)・指掛け(第 2 抜差の引手環とレバーの指当てを含む)・補強板・吹込管の補強管(sleeve)。光沢のある真鍮色 = 管と植込管(それ以外)。ゴムは黒
SILVER = re.compile(r"(outer_tube|ferrule|_stopper_[LR]$|^mp_|bellscrew|lever|revolver|valve\d_stopper$|valve_cap|brace|stay|finger|_plate$|mouthpipe_sleeve)")
RUBBER = re.compile(r"stopper_rubber")
COLORS = np.array([[226, 178, 76], [200, 202, 206], [18, 18, 20]])  # 真鍮・銀・ゴム(黒)
SPEC = np.array([0.55, 0.45, 0.08])  # 照り返しの強さ(真鍮は光沢を強めに)
BG = (250, 250, 248)
SS = 2  # 縦横 2 倍で描いて縮める(縁のぎざぎざを減らす)


def arg(k: str, d):
    return type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d


def tessellate(shape):
    """面ごとの三角形 (頂点 (N, 3), 三角形 (M, 3))。三角形に分けられない面(まれ)だけを飛ばす(build123d の tessellate は形ごと失敗する)。"""
    from OCP.BRep import BRep_Tool
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.TopAbs import TopAbs_REVERSED
    from OCP.TopLoc import TopLoc_Location

    BRepMesh_IncrementalMesh(shape.wrapped, TOL, False, ANG_TOL, True)
    vs, ts, off = [], [], 0
    for f in shape.faces():
        loc = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(f.wrapped, loc)
        if tri is None:
            continue
        tr = loc.Transformation()
        v = np.array([[q.X(), q.Y(), q.Z()] for q in (tri.Node(i).Transformed(tr) for i in range(1, tri.NbNodes() + 1))])
        t = np.array([tri.Triangle(i).Get() for i in range(1, tri.NbTriangles() + 1)], int) - 1
        if f.wrapped.Orientation() == TopAbs_REVERSED:
            t = t[:, ::-1]
        vs.append(v)
        ts.append(t + off)
        off += len(v)
    if not vs:
        return np.zeros((0, 3)), np.zeros((0, 3), int)
    return np.vstack(vs), np.vstack(ts)


def material(name):
    """0 真鍮、1 銀、2 ゴム。"""
    return 2 if RUBBER.search(name) else 1 if SILVER.search(name) else 0


def meshes():
    """(頂点 (N, 3), 三角形 (M, 3), 三角形ごとの材質 0/1)。"""
    if MESH.exists() and "--remesh" not in sys.argv:
        z = np.load(MESH)
        return z["v"], z["t"], np.array([material(n) for n in z["names"]])[z["pi"]]
    from build123d import import_brep

    index = json.loads((REG / "index.json").read_text())["parts"]
    vs, ts, pis, names, off = [], [], [], [], 0
    for name, info in index.items():
        shape = import_brep(str(REG / info["file"]))
        if not shape.faces():
            continue
        v, t = tessellate(shape)
        if not len(t):
            continue
        vs.append(v)
        ts.append(t + off)
        pis.append(np.full(len(t), len(names)))
        names.append(name)
        off += len(v)
    v, t, pi = np.vstack(vs), np.vstack(ts), np.concatenate(pis)
    MESH.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(MESH, v=v, t=t, pi=pi, names=np.array(names))  # 部品の名前を覚え、色はあとで決める
    return v, t, np.array([material(n) for n in names])[pi]


def frame(v, t, m, theta, size, center, scale):
    from PIL import Image, ImageDraw

    c, s = math.cos(theta), math.sin(theta)
    R = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])  # モデルの Y 軸まわり
    p = (v - center) @ R.T
    # top view: −Z 側から見る。画面の右 = −X、上 = +Y、奥 = +Z
    sx = size * SS / 2 - p[:, 0] * scale * SS
    sy = size * SS / 2 - p[:, 1] * scale * SS
    a, b, cc = p[t[:, 0]], p[t[:, 1]], p[t[:, 2]]
    n = np.cross(b - a, cc - a)
    nl = np.linalg.norm(n, axis=1)
    keep = nl > 1e-12
    n[keep] /= nl[keep, None]
    view = np.array([0.0, 0.0, -1.0])
    facing = (n @ view) > 0  # 閉じた形なので裏を向いた三角形は描かない
    light = np.array([0.35, 0.45, -0.82])
    light /= np.linalg.norm(light)
    lam = np.clip(n @ light, 0, 1)
    spec = np.clip(n @ (light + view) / np.linalg.norm(light + view), 0, 1) ** 24
    idx = np.flatnonzero(facing & keep)
    depth = (a[idx, 2] + b[idx, 2] + cc[idx, 2]) / 3
    idx = idx[np.argsort(-depth)]  # 奥から
    base = COLORS[m[idx]]
    col = np.clip(base * (0.36 + 0.64 * lam[idx, None]) + 255 * SPEC[m[idx], None] * spec[idx, None], 0, 255).astype(int)
    img = Image.new("RGB", (size * SS, size * SS), BG)
    dr = ImageDraw.Draw(img)
    X, Y = sx[t[idx]], sy[t[idx]]
    for k in range(len(idx)):
        dr.polygon([(X[k, 0], Y[k, 0]), (X[k, 1], Y[k, 1]), (X[k, 2], Y[k, 2])], fill=tuple(col[k]))
    return img.resize((size, size), Image.LANCZOS)


def main() -> None:
    from PIL import Image

    nfr, size = arg("--frames", 60), arg("--size", 400)
    v, t, m = meshes()
    lo, hi = v.min(0), v.max(0)
    center = (lo + hi) / 2
    radius = float(np.linalg.norm(v - center, axis=1).max())  # どの向きでも画面に収まる大きさ
    scale = size / 2 * 0.96 / radius
    print(f"{len(t)} triangles, {len(v)} vertices; bbox {lo.round(1).tolist()} .. {hi.round(1).tolist()}")
    frames = [frame(v, t, m, 2 * math.pi * k / nfr, size, center, scale) for k in range(nfr)]
    pal = frames[0].quantize(colors=96, method=Image.Quantize.MEDIANCUT)
    q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    q[0].save(OUT, save_all=True, append_images=q[1:], duration=int(6000 / nfr), loop=0, optimize=True, disposal=1)
    print(f"{OUT} {OUT.stat().st_size / 1e6:.2f} MB, {nfr} frames, {size} px")


if __name__ == "__main__":
    main()
