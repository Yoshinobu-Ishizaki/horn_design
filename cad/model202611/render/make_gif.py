"""render_turntable.py の連番画像(背景は透明、床の影つき)を明るい背景に重ねて、ループする animated WebP にする。

    uv run python cad/model202611/render/make_gif.py [--fps 15] [--size 480] [--quality 80] [--out PATH]

GIF でなく WebP にするのは、同じ見た目で数分の 1 の大きさになり、README に ![](...) で埋め込めるから
(リポジトリに大きいバイナリを積まない。CLAUDE.md の「開発ルール」)。
"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
FRAMES = ROOT / "output/render/model202611/frames"
OUT = HERE / "model202611_turntable.webp"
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
    fps, size, quality = arg("--fps", 15), arg("--size", 480), arg("--quality", 80)
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else OUT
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
    # 非可逆(lossy)。method=6 は遅いが最も小さくなる
    frames[0].save(
        out, format="WEBP", save_all=True, append_images=frames[1:],
        duration=round(1000 / fps), loop=0, quality=quality, method=6,
    )
    print(f"{len(frames)} frames, {fps} fps -> {out} ({out.stat().st_size / 1e6:.2f} MB)")


if __name__ == "__main__":
    main()
