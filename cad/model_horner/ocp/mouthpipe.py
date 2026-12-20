"""model_horner の吹込管(2026-12-20 ユーザー指示「吹込み管を配置。a103 の吹込み管をベルと一緒に回転させて角度 30 度にした状態とする。
後で主管側の直線の方向を変更する」)。

model_a103 の吹込管の芯線(output/model_a103/mouthpipe_a103_centerline.brep、a103 の tools/mouthpipe_a103_curve.py の出力)を、
a103 のベルの置き方(Z 軸まわり 5°)から horner のベルの置き方(30°)へ移す剛体変換 T = M_horner · M_a103⁻¹ で動かす
(ベルの曲げ内側の円の中心 (10, −35)・高さ 48.5・傾きは両モデルで同じなので、T はベルのリム中心の軸まわりの 25° の回転)。
管は model202611 の mouthpipe_try.mouthpipe_tube(シャンク + log 型の内径、板厚)で掃引する(a103 と同じ)。
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
A103_ROT_Z = 5.0  # model_a103 の valve_layout.BELL_ROT_Z
SRC = ROOT / "output/model_a103/mouthpipe_a103_centerline.brep"


def transform():
    """a103 → horner の 4×4 行列。"""
    import numpy as np

    import body_layout as BL

    return BL.bell_matrix() @ np.linalg.inv(BL.bell_matrix(A103_ROT_Z))


def _location(T):
    from build123d import Location
    from OCP.gp import gp_Trsf

    t = gp_Trsf()
    t.SetValues(*[float(T[i, j]) for i in range(3) for j in range(4)])
    return Location(t)


def centerline():
    """吹込管の芯線(horner の位置、太い端 → 入口)。"""
    from build123d import Wire, import_brep

    w = import_brep(str(SRC))
    w = Wire(w.edges()) if not isinstance(w, Wire) else w
    return _location(transform()) * w


def _tube():
    """model202611 の mouthpipe_try.mouthpipe_tube で掃引(202611 のモジュールは掃引の間だけ import のパスに入れ、horner の同じ名前のモジュールと混ぜない)。"""
    saved_path, saved_mods = list(sys.path), set(sys.modules)
    try:
        sys.path.insert(0, str(ROOT / "cad/model202611"))
        import model_paths

        model_paths.add()
        import mouthpipe_try as MT

        return MT.mouthpipe_tube(centerline())
    finally:
        sys.path[:] = saved_path
        for k in set(sys.modules) - saved_mods:
            del sys.modules[k]


def parts():
    """[(名前, 形)]: 吹込管の芯線と管。"""
    import numpy as np
    from shape_cache import cached

    key = [SRC.stat().st_mtime_ns, np.round(transform(), 9).tolist()]
    return [("mouthpipe_centerline", centerline()), ("mouthpipe_wall", cached("horner_mouthpipe_wall", key, __file__, _tube))]
