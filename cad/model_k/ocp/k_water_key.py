"""水抜き(2026-12-26 ユーザー指示): 吹込管と、第 4 に付く B♭ の U 字管(bb_u2)。

作りは model_a103 の mouthpipe_assy、寸法は model202611・horner と同じ(レバー長さ 40、臼から孔まで 12、ゴムの厚さ 4)。
- 吹込管: 細端の直線がマウスピースへ向かって ENTRY_TILT 上がる構えで一番低くなる所(horner でのユーザー指示と同じ 20°)。
- U 字管: U の頂点(一番 −X に出た所、bb_s1 の側から測って U2_ANGLE)。レバーは U に沿って第 4 の側へ(2026-12-26 ユーザー指示)。
  同じ構えで一番低いのは 43° の所だが、台・腕がベルに当たる。70° 未満は台が 0.4 以下、80° では押し切ると皿が当たり、90° で 3.4 残る。
a103 のモジュールは他のモデルと名前が重なるので、tools/water_key_export.py を別のプロセスで動かす。
"""

from __future__ import annotations

import hashlib
import json
import math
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
U2_ANGLE = 90.0
PARAMS = {"lever_len": 40.0, "lever_tube_dx": 12.0, "cork_t": 4.0}
EXPORT = ROOT / "cad/model_k/tools/water_key_export.py"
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


@part("k_water_key")
def mouthpipe_key(tube, sources):  # noqa: ARG001  (sources はキャッシュの鍵)
    import k_mouthpipe as KM

    out = export(KM.wire(), tube, {"entry_tilt": ENTRY_TILT})
    out["mouthpipe"] = out.pop("wall")
    return out


@part("k_water_key_u2")
def u2_key(tube, sources):  # noqa: ARG001
    import k_tubes as KT
    from build123d import Line, ThreePointArc, Vector, Wire
    from knuckle import OD

    a, b = (Vector(*p) for p in KT.bb_u2_ends())
    d = Vector(-1, 0, 0)
    m, r, e = (a + b) / 2 + d * KT.U_STRAIGHT, (b - a).length / 2, (a - b).normalized()
    q = math.radians(U2_ANGLE)
    w = Wire([Line(b, m - e * r), ThreePointArc(m - e * r, m + d * r, m + e * r), Line(m + e * r, a)])  # 第 4 の側から(レバーは始まりの側へ出る)
    out = export(w, tube, {"key_s": KT.U_STRAIGHT + r * (math.pi - q), "inner": tuple((e * math.cos(q) + d * math.sin(q)) * -1), "od": OD})
    return {"bb_u2" if k == "wall" else f"bb_u2_{k}": v for k, v in out.items()}


def parts(shapes):
    """{名前: 形}: 水抜きの部品と、孔をあけた管(mouthpipe・bb_u2)。"""
    src = [hashlib.sha1(p.read_bytes()).hexdigest() for p in SOURCES]
    return {**mouthpipe_key(shapes["mouthpipe"], src), **u2_key(shapes["bb_u2"], src)}
