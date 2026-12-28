"""吹込管と B♭ 管の戻りの U 字の水抜き(2026-12-27・28 ユーザー指示。model_milano の m_water_key の写し)。

作りは model_a103 の mouthpipe_assy、寸法は model202611・horner・model_k と同じ(レバー長さ 40、臼から孔まで 12、ゴムの厚さ 4)。
位置は、細端の直線がマウスピースへ向かって ENTRY_TILT 上がる構えで一番低くなる所。
B♭ 管の戻り: U 字の背中(曲がりの外側)に、芯線の平面に沿って付け、レバーは +Y の側へ出す(2026-12-28 ユーザー指示)。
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
BB_ANGLE = 20.0  # B♭ 管の戻りの U 字: 臼の所。背中の真ん中(U 字の頂点)から −Y の側へ、U 字の平面の中の角度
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


@part("pine_water_key_bb")
def bb_key(tube, sources, angle):  # noqa: ARG001
    """B♭ 管の戻りの U 字の水抜き。"""
    import numpy as np
    import p_returns as R

    w = R.R.wire(R.bb_return())  # 第 3 の側から(レバーは始まりの側へ出る)
    v = np.array([0.0, R.BB_Y - R.V3_BB[1], R.BB_Z - R.V3_BB[2]])  # U 字の平面の中で、2 本の直線に直角(第 3 の側 → 第 4 の側)
    q = np.radians(angle)
    d = np.cos(q) * np.array([-1.0, 0.0, 0.0]) + np.sin(q) * v / np.linalg.norm(v)
    us = np.linspace(0, 1, 8001)
    s = float(us[int(np.argmax([np.array(tuple(w.position_at(u))) @ d for u in us]))] * w.length)  # 外側の向きが d になる所
    print("bb water key: 臼の所", np.round(tuple(w.position_at(s / w.length)), 2), "向き", np.round(d, 3), flush=True)
    out = export(w, tube, {"key_s": s, "inner": tuple(float(c) for c in -d), "od": R.R.BORE + 2 * R.R.WALL})
    return {"bb_return_tube" if k == "wall" else f"bb_return_{k}": v for k, v in out.items()}


def parts(shapes):
    """{名前: 形}: 水抜きの部品と、孔をあけた管(吹込管 mouthpipe_wall、B♭ 管の戻り bb_return_tube)。"""
    src = [hashlib.sha1(p.read_bytes()).hexdigest() for p in SOURCES]
    return mouthpipe_key(shapes["mouthpipe_wall"], src) | bb_key(shapes["bb_return_tube"], src, BB_ANGLE)
