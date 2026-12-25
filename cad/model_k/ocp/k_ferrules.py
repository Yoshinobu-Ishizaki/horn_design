"""model_k の管の継ぎ目の桂(2026-12-25)。

- cad/tubes の ferrule(8)(飾り線は両側)の幅の中央を、継ぎ目に合わせる(model202611・a103・horner と同じ)。継ぎ目の位置は、つなぐ部品の関数から取る。
- ベルと 1番管の継ぎ目は、model202611 の ferrule_bell_branch1(L14、テーパー)をこのモデルのベルの置き方で置く(horner と同じ)。
- ここに無い桂: 第 3・第 4 の間(model_k.v34_ferrules)、1番管と第 4(k_branch1.end_ferrule)、抜差(k_slides、第 3 抜差)。
- 抜差の中管の手前の管の端(主管補助管・吹込管・F 管 1・2)は外管が 4 かぶるので、桂は付けない。
- F 管 1 の U 字管 1・2 は、その先の直線と 1 本の J 字管なので、桂は J 字管 1 の手前と、J 字管 1・2 の間の 2 個(2026-12-25 ユーザー指示)。
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for p in (ROOT / "cad/valves/ocp", ROOT / "cad/tubes/ocp", ROOT / "cad/model202611"):
    if str(p) not in sys.path:
        sys.path.append(str(p))
import model_paths  # noqa: E402

for _p in model_paths.dirs():
    if str(_p) not in sys.path:
        sys.path.append(str(_p))

from shape_cache import part  # noqa: E402

L = 8
X = (1.0, 0.0, 0.0)


def valve_joints():
    """{名前: (継ぎ目の中心, 管軸)}: 植込どうし(枝管の出口 x = ±17.5、y = 10)と、B♭ の戻りの管。"""
    import k_tubes as KT
    import model_k as K

    out = {f"v{a}_{t}": ((x, K.V4_Y, K.FLOORS[f]), X) for a, x in (("12", 17.5), ("23", -17.5)) for t, f in (("F", "F1"), ("B", "F2"))}
    u2 = KT.bb_u2_ends()
    return {**out, "v1_bb_u1": (KT.BB_U1_START, X), "bb_u1_s1": (KT.bb_u1_end(), X), "bb_s1_u2": (u2[0], X), "bb_u2_v4": (u2[1], X)}


def body_joints():
    """{名前: (継ぎ目の中心, 管軸)}: 第 4 と主管補助管・F 管 2、第 1 と F 管 1、F 管 1 の U 字管。"""
    import k_body as KB
    import model_k as K

    st = KB.f1_straights()
    return {"v4_main_aux": K.v4_y_exit("F2"), "v4_f_tube_2": ((K.V4_X - K.V4_TUBE_END, K.V4_Y, K.FLOORS["F2"]), X), "v1_f_tube_1": (KB.V1_F_EXIT, X),
            "f1_j1": (st[0][1], X), "f1_j1_j2": (st[1][1], X)}


def place(joints):
    from build123d import Plane, Pos
    from ferrule import ferrule

    f = Pos(0, 0, -L / 2) * ferrule(L)
    return {f"ferrule_{n}": Plane(origin=tuple(p), z_dir=tuple(t)) * f for n, (p, t) in joints.items()}


@part("k_valve_ferrules")
def valve_ferrules():
    return place(valve_joints())


@part("k_body_ferrules")
def body_ferrules():
    return place(body_joints())


@part("k_ferrule_bell_branch1")
def bell_ferrule():
    import ferrule_bell_branch1 as FB
    import model_k as K
    import numpy as np

    return dict(FB.parts(np.array(K.bell_matrix()))[0])
