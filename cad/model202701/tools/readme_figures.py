"""README の画像を作る(img/)。最後に表示した形(output/viewer_registry)を描く。先に全体(B♭ の状態)を表示しておく(2026-12-29 ユーザー指示)。

    uv run python cad/model202701/tools/readme_figures.py
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
IMG = HERE.parent / "img"
sys.path.insert(0, str(HERE.parents[1] / "model202611/render"))
import snapshot as SN  # noqa: E402

VALVES = (-75.0, -85.0, -10.0, 135.0, 95.0, 80.0)  # 植込とレバーを拡大する範囲
FIGURES = (("iso", "iso", None), ("front", "front", None), ("back", "back", None), ("right", "right", None), ("valves", "valves", VALVES))


def main():
    from PIL import Image

    mesh = SN.load(None)
    v = mesh[0]
    names = SN.json.loads((SN.REG / "index.json").read_text(encoding="utf-8"))["parts"]
    if missing := [k for k in ("mp_D176L28T45", "bell_rim_roll", "bell_rim_wire", "bell03_bell_wall", "mouthpipe_wall", "valve4_case") if k not in names]:
        raise SystemExit(f"表示した形に {missing} が無い。全体を表示してから動かす")
    print("大きさ(幅 X × 高さ Y × 奥行 Z)", (v.max(0) - v.min(0)).round(1), flush=True)
    IMG.mkdir(exist_ok=True)
    for name, view, box in FIGURES:
        f = IMG / f"model202701_{name}.png"
        SN.draw(mesh, view, 1200, box).convert("RGB").quantize(128, dither=Image.Dither.NONE).save(f, optimize=True)
        print(f, f.stat().st_size, flush=True)


if __name__ == "__main__":
    main()
