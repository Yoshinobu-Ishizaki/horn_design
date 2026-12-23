"""model_horner の吹込管の水抜き(2026-12-23 ユーザー指示「吹込管には水抜きをセット」)。

作りは model_a103 の mouthpipe_assy と同じ。位置: 本来は、細端の直線がマウスピースへ向かって 20° 上がる構えで一番低い所(同日ユーザー指示。臼の x は −89)だが、
F 管抜差の頭管を抜く道に入るので、孔の x を HOLE_X にする(同日ユーザー指示「F管抜差の抜き方向に干渉しないよう、今回は特例的に水抜きの孔のXを-105の辺りにします」)。
臼はその所で管に直角。a103 の作りは「接線が水平になる所」に付けるので、そこが一番低くなる構えの角度(entry_tilt)を求めて渡す。
寸法は、a103 の後で 202611 で決め直した値(レバー長さ 40、臼から孔まで 12、ゴムの厚さ 4)。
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

import m202611  # noqa: E402

HOLE_X = -105.0  # 吹込管の外面での孔の中心の x(ワールド)
PARAMS = {"lever_len": 40.0, "lever_tube_dx": 12.0, "cork_t": 4.0}
EXPORT = HERE.parent / "tools/water_key_export.py"
SOURCES = (EXPORT, ROOT / "cad/model_a103/mouthpipe_assy/ocp/mouthpipe_assy.py")  # 別のプロセスで動くので、shape_cache の記録に入らない。中身を鍵にする


def entry_tilt(w):
    """芯線 w の、外面での孔の x が HOLE_X になる点が一番低くなる構えでの、細端の直線の角度(度)。"""
    import numpy as np
    from build123d import PositionMode
    from scipy.optimize import brentq

    m202611.install()
    import mouthpipe_try as MT

    def v(q):
        return np.array([q.X, q.Y, q.Z])

    P = np.array([v(w.position_at(u)) for u in np.linspace(0, 1, 201)])
    n = np.linalg.svd(P - P.mean(0))[2][2]
    n = n if n[2] > 0 else -n
    e = w.edges()[-1]
    d = v(e.position_at(1) - e.position_at(0))
    d /= np.linalg.norm(d)

    def at(s):
        """(外面での孔の中心, 接線)。孔は芯線から曲がりの外側へ。"""
        t = v(w.tangent_at(s, position_mode=PositionMode.LENGTH))
        t /= np.linalg.norm(t)
        r = float(MT.bore(w.length - s)) / 2 + MT.WALL_MP
        return v(w.position_at(s, position_mode=PositionMode.LENGTH)) - r * np.cross(t, n), t

    es = w.edges()
    s = brentq(lambda q: at(q)[0][0] - HOLE_X, es[0].length, es[0].length + es[1].length)  # 太い端の直線と、沿う区間の間のつなぎの上
    h, t = at(s)
    tilt = float(np.degrees(np.arctan2(np.cross(-t, d) @ n, -t @ d)))
    print(f"water key: hole at {np.round(h, 3).tolist()}, {s:.3f} from the thick end; lowest when the thin-end straight rises {tilt:.3f} deg")
    return tilt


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
            (d / "params.json").write_text(json.dumps({"entry_tilt": entry_tilt(w), **PARAMS}))
            r = subprocess.run([sys.executable, str(EXPORT), str(d)], cwd=ROOT, capture_output=True, text=True,
                               env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8"))
            print(r.stdout)
            if r.returncode:
                raise RuntimeError(f"water_key_export.py failed\n{r.stderr}")
            out = {n: import_brep(str(d / f"out_{n}.brep")) for n in json.loads((d / "names.json").read_text())}
        out["mouthpipe_wall"] = out.pop("wall")
        return out

    return cached("horner_water_key", [HOLE_X, PARAMS, [hashlib.sha1(p.read_bytes()).hexdigest() for p in SOURCES]], __file__, build)
