"""ベルと吹込管の付属部品(2026-12-26 ユーザー指示「支柱、補強座、指掛け、引手環等」)。

model202611(Dahlia)の部品の作り方を、このモデルのベルの置き方(model_k.bell_matrix)・1番管・吹込管(k_mouthpipe.wire)に当てる(horner と同じ)。
- ベルの補強板(bell_body_plate)、ベルスクリューの上の支柱座と 1番管への支柱(bell_stay_seat)、小指掛け(finger_hook_on_assy)。
- 吹込管の補強管 100・吹込桂(mouthpipe_sleeve の寸法)、補強座(mouthpipe_plate の作り)、ベルとの支柱(mouthpipe_stay)。
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
import k_ferrules  # noqa: E402, F401  model202611 のフォルダを import のパスの後ろに足す

for _p in (ROOT / "cad/basic_parts/ocp", ROOT / "cad/bell03/ocp", ROOT / "cad/bell03/tools", ROOT / "cad/bellscrew/ocp", ROOT / "cad/braces/ocp"):
    if str(_p) not in sys.path:
        sys.path.append(str(_p))
import mouthpipe_stay as MPS  # noqa: E402
from shape_cache import part  # noqa: E402

MPS.BELL_Y_MIN = 0.0  # 吹込管の支柱のベル側の線を切る y。Dahlia の −10 に、ベルの移動(+Y へ 10)を足した
PLATE_LEN = 137.359  # 補強座の芯線の長さ(Dahlia と同じ)
PLATE_TO_SLEEVE = 23.0  # 補強座の入口側の端と、補強管の太い端の間(horner と同じ)


def matrix():
    """ベルの、設計の座標 → ワールドの 4×4 行列。"""
    import model_k as K
    import numpy as np

    return np.array(K.bell_matrix())


# ベル・1番管などの形は引数で渡す(キーは形の指紋)。中で作ると、1番管が障害物として読む B♭ 第 3 の頭管を直すたびに、全部が作り直しになる(2026-12-26)
@part("k_bell_body_plate")
def bell_plate(bell):
    import bell_body_plate as BBP

    return BBP.build_plate(matrix(), bell)


@part("k_bell_stay")
def bell_stay(bell, branch, screw):
    """{名前: 形}: ベルの支柱座と、座から 1番管への支柱。"""
    import bell_stay_seat as BSS

    r = BSS.build(matrix(), branch, bell, screw)
    return {"bell_stay_seat": r[0], "seat_stay": r[4]}


@part("k_finger_hook")
def finger_hook(bell):
    """{名前: 形}: 小指掛け(台座はベルの外面に貼る)。"""
    import finger_hook_on_assy as FHA

    _, shapes, names, _ = FHA.hook(matrix(), None, [("bell03_bell_wall", bell)], plate=False)
    return dict(zip(names, shapes))


@part("k_mouthpipe_sleeve")
def sleeve():
    """{名前: 形}: 吹込管の補強管(入口から 100 の円錐管)と吹込桂(外径 11・長さ 12、V 溝の飾り線)。mouthpipe_sleeve.hook と同じ。"""
    import ferrule as FE
    import k_mouthpipe as KM
    import mouthpipe_sleeve as MS
    from build123d import Axis, Plane, Polyline, Vector, make_face, revolve

    w = KM.wire()
    d0, d1 = MS.sleeve_dims()[:2]
    n, t = MS.SLEEVE_L, MS.SLEEVE_WALL
    loc = Plane(origin=Vector(w.position_at(1.0)), z_dir=-Vector(w.tangent_at(1.0)))
    tube = revolve(make_face(Polyline((d0 / 2, 0, 0), (d1 / 2, 0, n), (d1 / 2 + t, 0, n), (d0 / 2 + t, 0, 0), close=True)), axis=Axis.Z)

    def ro(z):
        return (d0 + (d1 - d0) * z / n) / 2 + t

    r, zb, bw, bh = MS.RCV_OD / 2, FE.BEAD_OFFSET, FE.BEAD_W / 2, FE.BEAD_H
    sec = Polyline((ro(0), 0, 0), (r, 0, 0), (r, 0, zb - bw), (r - bh, 0, zb), (r, 0, zb + bw), (r, 0, MS.RCV_L), (ro(MS.RCV_L), 0, MS.RCV_L), close=True)
    return {"mouthpipe_sleeve": loc * tube, "mouthpipe_receiver_ferrule": loc * revolve(make_face(sec), axis=Axis.Z)}


@part("k_mouthpipe_plate")
def mouthpipe_plate():
    """吹込管の補強座: 吹込管の外面に厚み 0.4 の半割りの板(吹込管平面の +Z の側)。太い端は 20° で斜めに切る。mouthpipe_plate.hook と同じ作り。"""
    import k_mouthpipe as KM
    import mouthpipe_plate as MPL
    import mouthpipe_sleeve as MS
    import mouthpipe_try as MT
    import numpy as np
    from build123d import Compound, Keep, Plane, Vector, Wire, split

    from claude_cad.vss import variable_pipe_law

    w = KM.wire()
    total = w.length
    s1 = total - MS.SLEEVE_L - PLATE_TO_SLEEVE
    s0 = s1 - PLATE_LEN
    org, _, _, nrm = KM.frame()
    walls = []
    for sa, e in MPL.sub_edges(w, s0, s1):
        ss = np.linspace(0.0, e.length, MPL.N_SEC)
        od = MT.bore(total - (sa + ss)) + 2 * MT.WALL_MP
        kw = {} if e.geom_type.name == "LINE" else {"binormal": tuple(float(x) for x in nrm)}
        inner = variable_pipe_law(Wire([e]), ss, od, solid=True, **kw)[0]
        outer = variable_pipe_law(Wire([e]), ss, od + 2 * MPL.PLATE_T, solid=True, **kw)[0]
        walls += split(outer - inner, bisect_by=Plane(origin=Vector(*org), z_dir=Vector(*nrm)), keep=Keep.TOP).solids()
    t0 = np.array(tuple(w.tangent_at(s0 / total)))
    t0 -= (t0 @ nrm) * nrm
    t0 /= np.linalg.norm(t0)
    a = np.array(tuple(w.position_at(s0 / total))) + (float(MT.bore(total - s0)) / 2 + MT.WALL_MP) * nrm
    th = np.deg2rad(MPL.BEVEL_DEG)
    pn = np.cross(np.cross(t0, nrm), np.cos(th) * t0 - np.sin(th) * nrm)
    cut = Plane(origin=Vector(*a), z_dir=Vector(*(pn if pn @ t0 > 0 else -pn)))
    return Compound([s for x in walls for s in split(x, bisect_by=cut, keep=Keep.TOP).solids()])


@part("k_mouthpipe_stay")
def mouthpipe_stay(bell, tube, sleeve_, receiver):
    """吹込管(補強管)とベルの間の支柱。"""
    import k_mouthpipe as KM

    p = {"mouthpipe_sleeve": sleeve_, "mouthpipe_receiver_ferrule": receiver, "mouthpipe_wall": tube, "mouthpipe_centerline": KM.wire()}
    return MPS.build(matrix(), p, bell)[0]


def parts(shapes):
    """[(名前, 形)]。shapes: model_k.bell() と吹込管の {名前: 形}。"""
    bell, sl = shapes["bell03_bell_wall"], sleeve()
    return [("bell_body_plate", bell_plate(bell)), *bell_stay(bell, shapes["branch1_wall"], shapes["bellscrew"]).items(), *finger_hook(bell).items(), *sl.items(),
            ("mouthpipe_plate", mouthpipe_plate()), ("mouthpipe_stay", mouthpipe_stay(bell, shapes["mouthpipe"], *sl.values()))]
