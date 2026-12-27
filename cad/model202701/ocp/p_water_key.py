"""吹込管の水抜き(2026-12-27 ユーザー指示。model_milano の m_water_key の写し)。

作りは model_a103 の mouthpipe_assy、寸法は model202611・horner・model_k と同じ(レバー長さ 40、臼から孔まで 12、ゴムの厚さ 4)。
位置は、細端の直線がマウスピースへ向かって ENTRY_TILT 上がる構えで一番低くなる所。
a103 のモジュールは他のモデルと名前が重なるので、tools/water_key_export.py を別のプロセスで動かす。
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT / "cad/valves/ocp") not in sys.path:
    sys.path.append(str(ROOT / "cad/valves/ocp"))
from shape_cache import part  # noqa: E402

ENTRY_TILT = 20.0
PARAMS = {"lever_len": 40.0, "lever_tube_dx": 12.0, "cork_t": 4.0}
EXPORT = ROOT / "cad/model_milano/tools/water_key_export.py"
SOURCES = (EXPORT, ROOT / "cad/model_a103/mouthpipe_assy/ocp/mouthpipe_assy.py")  # 別のプロセスで動くので、中身を鍵にする


def export(w, tube, params):
    """芯線 w・壁 tube に水抜きを付ける。{名前: 形}(孔をあけた管は "wall")。"""
    from build123d import export_brep, import_brep

    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        export_brep(w, str(d / "centerline.brep"))
        export_brep(tube, str(d / "wall.brep"))
        (d / "params.json").write_text(json.dumps({**params, **PARAMS}))
        r = subprocess.run([sys.executable, str(EXPORT), str(d)], cwd=ROOT, capture_output=True, text=True, check=False,
                           env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8"))
        if r.returncode:
            raise RuntimeError(f"water_key_export.py: {r.stdout[-2000:]}\n{r.stderr[-2000:]}")
        return {n: import_brep(str(d / f"out_{n}.brep")) for n in json.loads((d / "names.json").read_text())}


@part("pine_water_key")
def mouthpipe_key(tube, sources):  # noqa: ARG001  (sources はキャッシュの鍵)
    import p_mouthpipe as MM

    out = export(MM.wire(), tube, {"entry_tilt": ENTRY_TILT})
    out["mouthpipe_wall"] = out.pop("wall")
    return out


def parts(shapes):
    """{名前: 形}: 水抜きの部品と、孔をあけた吹込管(mouthpipe_wall)。"""
    return mouthpipe_key(shapes["mouthpipe_wall"], [hashlib.sha1(p.read_bytes()).hexdigest() for p in SOURCES])
