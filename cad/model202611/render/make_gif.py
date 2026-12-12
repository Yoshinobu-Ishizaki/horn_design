"""render_turntable.py の連番画像(背景は透明、床の影つき)を明るい背景に重ねて、ループする GIF にする。

    uv run python cad/model202611/render/make_gif.py [--fps 15] [--size 480]
"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
FRAMES = ROOT / "output/render/model202611/frames"
OUT = HERE / "model202611_turntable.gif"
BG_TOP, BG_BOTTOM = (246, 246, 244), (214, 214, 210)  # 背景の上下の色(縦のグラデーション)


def arg(k: str, d: int) -> int:
    return int(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d


def background(w: int, h: int) -> Image.Image:
    bg = Image.new("RGB", (w, h))
    for y in range(h):
        t = y / max(1, h - 1)
        bg.paste(tuple(round(a + (b - a) * t) for a, b in zip(BG_TOP, BG_BOTTOM)), (0, y, w, y + 1))
    return bg


def main() -> None:
    fps, size = arg("--fps", 15), arg("--size", 480)
    files = sorted(FRAMES.glob("f*.png"))
    if not files:
        raise SystemExit(f"no frames in {FRAMES}")
    first = Image.open(files[0])
    bg = background(*first.size)
    frames = []
    for f in files:
        im = bg.copy()
        rgba = Image.open(f).convert("RGBA")
        im.paste(rgba, (0, 0), rgba)
        frames.append(im.resize((size, size), Image.LANCZOS) if size != im.width else im)
    # 全コマで同じパレット(ちらつきを抑える)
    pal = frames[len(frames) // 4].quantize(colors=255, method=Image.Quantize.MEDIANCUT)
    q = [im.quantize(palette=pal, dither=Image.Dither.FLOYDSTEINBERG) for im in frames]
    q[0].save(OUT, save_all=True, append_images=q[1:], duration=round(1000 / fps), loop=0, optimize=False, disposal=1)
    print(f"{len(q)} frames, {fps} fps -> {OUT} ({OUT.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
