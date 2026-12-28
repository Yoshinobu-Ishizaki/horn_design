"""吹込管と B♭ 管の戻りの U 字の水抜き(2026-12-27・28 ユーザー指示。model_milano の m_water_key の写し)。

作りは model_a103 の mouthpipe_assy、寸法は model202611・horner・model_k と同じ(レバー長さ 40、臼から孔まで 12、ゴムの厚さ 4)。
位置は、細端の直線がマウスピースへ向かって ENTRY_TILT 上がる構えで一番低くなる所。
B♭ 管の戻り: U 字の、同じ構えで一番低い所から頂点の側へ BB_SHIFT 寄せた所(ユーザーが図で指した辺り)。真下は F 管 3 と第 3 の抜差が通るので、
臼は +Z の側(吹込管の水抜きと同じ、ローターのふたの側)へ起こす。一番低い所のままだと、レバーが吹込管の水抜きの下に隠れた。
レバーは、U 字の上の側だとベルと F 管 3 に当たるので、−Y の側へ出す。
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
BB_SHIFT, BB_TURN, BB_LEVER_UP = 15.0, 85.0, False  # B♭ 管の戻り: 一番低い所から U 字の頂点の側へ寄せる長さ、真下から +Z へ起こす角度(負なら −Z へ)、レバーを第 3 の側へ出すか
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


def gravity():
    """構えたときの真下(ベルの側)の向き。楽器の面(XY)の中で、細端の直線がマウスピースへ向かって ENTRY_TILT 上がる(model202611 の a103_export.gravity と同じ)。"""
    import numpy as np
    import p_mouthpipe as MM

    t = MM.wire().tangent_at(1.0)
    phi, a = np.arctan2(t.Y, t.X), np.arccos(-np.sin(np.radians(ENTRY_TILT)) / np.hypot(t.X, t.Y))
    return min((np.array([np.cos(q), np.sin(q), 0.0]) for q in (phi + a, phi - a)), key=lambda g: g[1])


@part("pine_water_key_bb")
def bb_key(tube, sources, shift, turn, lever_up):  # noqa: ARG001
    """B♭ 管の戻りの U 字の水抜き。"""
    import numpy as np
    import p_returns as R
    from build123d import Edge, Wire

    w = R.R.wire(R.bb_return())
    r = w
    if not lever_up:  # レバーは始まりの側へ出るので、第 4 の側から始まる線にする
        r = Wire([Edge.make_spline([w.position_at(u) for u in np.linspace(1.0, 0.0, 201)], tangents=[-w.tangent_at(1), -w.tangent_at(0)])])
    g, vs = gravity(), np.linspace(0, 1, 4001)
    u = vs[int(np.argmax([np.array(tuple(r.position_at(v))) @ g for v in vs]))] + (-1 if lever_up else 1) * shift / r.length
    t = np.array(tuple(r.tangent_at(u)))
    q = np.radians(turn)
    a, b = (v / np.linalg.norm(v) for v in (x - (x @ t) * t for x in (g, np.array([0.0, 0.0, 1.0]))))  # 管に直角な面の中の、下と +Z
    d = np.cos(q) * a + np.sin(q) * b
    d = d - (d @ t) * t
    d /= np.linalg.norm(d)
    print("bb water key: 臼の所", np.round(tuple(r.position_at(u)), 2), "向き", np.round(d, 3), "真下", np.round(g, 3), flush=True)
    out = export(r, tube, {"key_s": float(u * r.length), "inner": tuple(float(c) for c in -d), "od": R.R.BORE + 2 * R.R.WALL})
    return {"bb_return_tube" if k == "wall" else f"bb_return_{k}": v for k, v in out.items()}


def parts(shapes):
    """{名前: 形}: 水抜きの部品と、孔をあけた管(吹込管 mouthpipe_wall、B♭ 管の戻り bb_return_tube)。"""
    src = [hashlib.sha1(p.read_bytes()).hexdigest() for p in SOURCES]
    return mouthpipe_key(shapes["mouthpipe_wall"], src) | bb_key(shapes["bb_return_tube"], src, BB_SHIFT, BB_TURN, BB_LEVER_UP)
