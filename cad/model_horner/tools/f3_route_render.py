"""F 管 3 の 2 つの道(low・high)を、ocp のモデル(管の形)から陰影付きの画像にする(README 用。2026-12-21 ユーザー指示
「README の F 管 3 の道については、ocp モデルを画像化したのも並べてほしい」)。
相手の管: 吹込管、主管抜差の中管 2 と外管 2、F 管抜差 2 の中管 2 と外管 2、J 字管、F 管抜差の中管 1(F 管 3 の始まり)。
F 管 3 は青、ほかは真鍮色(外管は銀色)。範囲 BOX の中の三角形だけを、面の向きの陰影で奥から塗る(cad/model202611/render/top_spin_gif.py と同じ描き方)。
視点: 横(+X から見る、右 = +Y・上 = +Z、tools/f3_route_figure.py の左の図と同じ向き)と、斜め上から。
出力: cad/model_horner/img/f3_route_{low,high}_model.png
実行: PYTHONDONTWRITEBYTECODE=1 uv run python cad/model_horner/tools/f3_route_render.py
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "ocp"))
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "cad/model202611/render"))
import horner_mouthpipe as MP  # noqa: E402
import slides as SL  # noqa: E402
import tubes as TB  # noqa: E402
import valve_layout as VL  # noqa: E402
from top_spin_gif import tessellate  # noqa: E402

OUT = HERE.parent / "img"
BOX = (np.array([20.0, -100.0, 0.0]), np.array([150.0, 30.0, 105.0]))
SIZE, SS = 520, 2
BRASS, SILVER, BLUE = np.array([205, 160, 70]), np.array([200, 200, 205]), np.array([60, 110, 220])
VIEWS = {"横(+X から)": (np.array([1.0, 0, 0]), np.array([0, 0, 1.0])), "斜め上から": (np.array([1.0, -0.8, 0.9]), np.array([0, 0, 1.0]))}


def parts(route):
    inner = dict(SL.inner_tubes())
    outer = dict(SL.outer_ferrules())
    out = [(dict(MP.parts())["mouthpipe_wall"], BRASS), (VL.j_tube(), BRASS)]
    for k in ("main_slide_inner_tube_2", "f2_slide_inner_tube_2", "f_slide_inner_tube_1"):
        out.append((inner[k], BRASS))
    for k in ("main_slide_outer_tube_2", "f2_slide_outer_tube_2", "f_slide_outer_tube_1"):
        out.append((outer[k], SILVER))
    out.append((TB.f3_tube(route), BLUE))
    return out


def mesh(route):
    vs, ts, cs, off = [], [], [], 0
    for shape, col in parts(route):
        v, t = tessellate(shape)
        c = v[t].mean(1)
        keep = np.all((c > BOX[0]) & (c < BOX[1]), axis=1)
        t = t[keep]
        vs.append(v)
        ts.append(t + off)
        cs.append(np.tile(col, (len(t), 1)))
        off += len(v)
    return np.vstack(vs), np.vstack(ts), np.vstack(cs)


def render(v, t, col, eye, up, center, scale):
    w = eye / np.linalg.norm(eye)  # 見る人の側
    r = np.cross(up, w)
    r /= np.linalg.norm(r)
    u = np.cross(w, r)
    p = (v - center) @ np.c_[r, u, w]
    sx = SIZE * SS / 2 + p[:, 0] * scale * SS
    sy = SIZE * SS / 2 - p[:, 1] * scale * SS
    a, b, c = p[t[:, 0]], p[t[:, 1]], p[t[:, 2]]
    n = np.cross(b - a, c - a)
    nl = np.linalg.norm(n, axis=1)
    ok = nl > 1e-12
    n[ok] /= nl[ok, None]
    view = np.array([0.0, 0.0, 1.0])
    light = np.array([-0.3, 0.5, 0.8])
    light /= np.linalg.norm(light)
    lam = np.clip(n @ light, 0, 1)
    spec = np.clip(n @ ((light + view) / np.linalg.norm(light + view)), 0, 1) ** 24
    idx = np.flatnonzero(ok & ((n @ view) > 0))
    idx = idx[np.argsort((a[idx, 2] + b[idx, 2] + c[idx, 2]) / 3)]  # 奥(小さい z)から
    cc = np.clip(col[idx] * (0.35 + 0.65 * lam[idx, None]) + 90 * spec[idx, None], 0, 255).astype(int)
    img = Image.new("RGB", (SIZE * SS, SIZE * SS), (255, 255, 255))
    dr = ImageDraw.Draw(img)
    X, Y = sx[t[idx]], sy[t[idx]]
    for k in range(len(idx)):
        dr.polygon([(X[k, 0], Y[k, 0]), (X[k, 1], Y[k, 1]), (X[k, 2], Y[k, 2])], fill=tuple(cc[k]))
    return img.resize((SIZE, SIZE), Image.LANCZOS)


def main():
    OUT.mkdir(exist_ok=True)
    try:
        font = ImageFont.truetype("NotoSansCJK-Regular.ttc", 18)
    except OSError:
        font = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 18)
    center = (BOX[0] + BOX[1]) / 2
    for route, label in (("low", "下を通す(採用)"), ("high", "上を通す(Horner と同じ)")):
        v, t, col = mesh(route)
        imgs = [render(v, t, col, eye, up, center, 3.6) for eye, up in VIEWS.values()]
        out = Image.new("RGB", (SIZE * 2, SIZE + 34), (255, 255, 255))
        dr = ImageDraw.Draw(out)
        dr.text((10, 6), f"F 管 3 {label}", fill=(0, 0, 0), font=font)
        for i, (img, name) in enumerate(zip(imgs, VIEWS)):
            out.paste(img, (i * SIZE, 34))
            dr.text((i * SIZE + 10, 40), name, fill=(80, 80, 80), font=font)
        p = OUT / f"f3_route_{route}_model.png"
        out.save(p, optimize=True)
        print(f"{route}: {len(t)} triangles -> {p} ({p.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
