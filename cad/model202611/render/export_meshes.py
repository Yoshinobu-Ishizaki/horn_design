"""レンダリング用に、組立全体(output/viewer_registry に最後に記録した形)をメッシュ(STL)に書き出す。

芯線・補助線(*_centerline、*_bell_offset など、面のない形)は除く。部品ごとに材質の種類を決め、parts.json に書く。
出力は output/render/model202611/(git 管理外)。座標は管体組立のワールド(mm)のまま。

    uv run python cad/model202611/render/export_meshes.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import model_paths  # noqa: E402

ROOT = model_paths.ROOT
REG = ROOT / "output/viewer_registry"
OUT = ROOT / "output/render/model202611"
TOL, ANG_TOL = 0.02, 0.15  # メッシュの弦の誤差 (mm) と角度の誤差 (rad)

# 材質は top_spin_gif.material と同じ分け方(2026-12-12 ユーザー指定): 銀色(nickel)・真鍮(brass)・ゴム(rubber)
sys.path.insert(0, str(HERE))
from top_spin_gif import material as _material  # noqa: E402

MATERIAL = ("brass", "nickel", "rubber")


def main() -> None:
    from build123d import export_stl, import_brep

    (OUT / "meshes").mkdir(parents=True, exist_ok=True)
    index = json.loads((REG / "index.json").read_text())["parts"]
    parts = {}
    for name, info in index.items():
        shape = import_brep(str(REG / info["file"]))
        if not shape.faces():
            continue  # 芯線などの線だけの形
        path = OUT / "meshes" / f"{name}.stl"
        export_stl(shape, str(path), tolerance=TOL, angular_tolerance=ANG_TOL)
        parts[name] = {"stl": str(path), "material": MATERIAL[_material(name)]}
        print(f"{name:40s} {parts[name]['material']:7s} {path.stat().st_size / 1e6:6.2f} MB")
    (OUT / "parts.json").write_text(json.dumps(parts, indent=1), encoding="utf-8")
    print(f"{len(parts)} parts -> {OUT / 'parts.json'}")


if __name__ == "__main__":
    main()
