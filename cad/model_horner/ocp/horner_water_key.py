"""model_horner の吹込管の水抜き(2026-12-23 ユーザー指示「吹込管には水抜きをセット」)。

作りと位置の決め方は model_a103 の mouthpipe_assy と同じ: 吹込管の平面を寝かせ、入口の直線を +X から 10° にした姿勢で、太い端の側で芯線の接線が水平になる
(一番低い)所に臼を付ける。寸法は、a103 の後で 202611 で決め直した値(レバー長さ 40、臼から孔まで 12、ゴムの厚さ 4)。
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

PARAMS = {"lever_len": 40.0, "lever_tube_dx": 12.0, "cork_t": 4.0}
EXPORT = HERE.parent / "tools/water_key_export.py"
SOURCES = (EXPORT, ROOT / "cad/model_a103/mouthpipe_assy/ocp/mouthpipe_assy.py")  # 別のプロセスで動くので、shape_cache の記録に入らない。中身を鍵にする


def water_key():
    """{名前: 形}: 水抜きの部品と、孔をあけた吹込管 mouthpipe_wall。"""
    import horner_mouthpipe as HMP
    from shape_cache import cached

    mp = dict(HMP.parts())
    w, t = mp["mouthpipe_centerline"], mp["mouthpipe_wall"]

    def build():
        from build123d import export_brep, import_brep

        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            export_brep(w, str(d / "centerline.brep"))
            export_brep(t, str(d / "wall.brep"))
            (d / "params.json").write_text(json.dumps(PARAMS))
            r = subprocess.run([sys.executable, str(EXPORT), str(d)], cwd=ROOT, capture_output=True, text=True,
                               env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8"))
            print(r.stdout)
            if r.returncode:
                raise RuntimeError(f"water_key_export.py failed\n{r.stderr}")
            out = {n: import_brep(str(d / f"out_{n}.brep")) for n in json.loads((d / "names.json").read_text())}
        out["mouthpipe_wall"] = out.pop("wall")
        return out

    return cached("horner_water_key", [PARAMS, [hashlib.sha1(p.read_bytes()).hexdigest() for p in SOURCES]], __file__, build)
