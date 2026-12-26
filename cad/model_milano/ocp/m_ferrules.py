"""model_milano の管の継ぎ目の桂(2026-12-27 ユーザー指示)。

- cad/tubes の ferrule(8)(飾り線は両側)の幅の中央を、継ぎ目に合わせる(ほかのモデルと同じ)。継ぎ目の位置は、つなぐ部品の関数から取る。
- ベルと 1番管の継ぎ目は、model202611 の ferrule_bell_branch1(L14、テーパー)をこのモデルのベルの置き方で置く。
- 第 1〜3 の間の桂は m_levers.ferrules、抜差の桂は m_slides・m_f_slide2・第 1〜3 抜差の中。
- 抜差の中管の手前の管の端(主管補助管・吹込管・F 管)は外管が 4 かぶるので、桂は付けない。
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (ROOT / "cad/valves/ocp", ROOT / "cad/tubes/ocp", ROOT / "cad/model202611", HERE):
    if str(p) not in sys.path:
        sys.path.append(str(p))
import model_paths  # noqa: E402

for _p in model_paths.dirs():
    if str(_p) not in sys.path:
        sys.path.append(str(_p))

from shape_cache import part  # noqa: E402

L = 8


def joints():
    """{名前: (継ぎ目の中心, 管軸)}。"""
    import m_branch1
    import m_f_slide2
    import m_f_tubes
    import m_main_aux
    import wing_valve as W

    x, y = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)
    aux = m_main_aux.ends()
    return {"v1_v4": ((45.0, 17.5, W.Z), y), "v3_v5": ((-45.0, 17.5, W.Z), y),  # 植込どうし(B♭ の階)
            "v4_branch1": m_branch1.port(), "v5_main_aux": (aux[0], aux[1]),
            "v5_f_tube": (m_f_tubes.ends("f_tube_v5")[0], x), "v3_f_tube": (m_f_tubes.ends("f_tube_v3")[0], x),
            "v1_f2_tube": ((*m_f_slide2.START, m_f_slide2.Z[0]), x), "v4_f2_tube": ((*m_f_slide2.port(), m_f_slide2.Z[1]), x)}


@part("milano_ferrules")
def ferrules():
    from build123d import Plane, Pos
    from ferrule import ferrule

    f = Pos(0, 0, -L / 2) * ferrule(L)
    return {f"ferrule_{n}": Plane(origin=tuple(p), z_dir=tuple(t)) * f for n, (p, t) in joints().items()}


@part("milano_ferrule_bell_branch1")
def bell_ferrule():
    import ferrule_bell_branch1 as FB
    import model_milano as M
    import numpy as np

    return dict(FB.parts(np.array(M.bell_matrix()))[0])


def parts():
    return ferrules() | bell_ferrule()
