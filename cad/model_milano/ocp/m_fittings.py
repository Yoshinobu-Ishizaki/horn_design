"""ベルと吹込管の付属部品(2026-12-27 ユーザー指示「支柱、補強板」。model_k の k_fittings の写し)。

model202611(Dahlia)の部品の作り方を、このモデルのベルの置き方(model_milano.bell_matrix)・1番管・吹込管(m_mouthpipe.wire)に当てる。
- ベルの補強板(bell_body_plate)、ベルスクリュー、その上の支柱座と 1番管への支柱(bell_stay_seat)、小指掛け(finger_hook_on_assy)。
- 吹込管の補強管 100・吹込桂(mouthpipe_sleeve の寸法)、補強板(mouthpipe_plate の作り)、ベルとの支柱(mouthpipe_stay)。
管どうしの支柱と、F 管とベルの支柱は m_braces。
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
import m_ferrules  # noqa: E402, F401  model202611 のフォルダを import のパスの後ろに足す

for _p in (ROOT / "cad/basic_parts/ocp", ROOT / "cad/bell03/ocp", ROOT / "cad/bell03/tools", ROOT / "cad/bellscrew/ocp", ROOT / "cad/braces/ocp"):
    if str(_p) not in sys.path:
        sys.path.append(str(_p))
import mouthpipe_stay as MPS  # noqa: E402
from shape_cache import part  # noqa: E402

MPS.BELL_Y_MIN = 0.0  # 吹込管の支柱のベル側の線を切る y。Dahlia の −10 に、ベルの移動(+Y へ 10)を足した
PLATE_X = (-55.8, 63.5)  # 吹込管の補強板の両端の x。ベルの補強板の両端(−70.8・71.0)から、−X の側を 15、+X の側を 7.5 短く(2026-12-27 ユーザー指示)
PLATE_MORE = 10.0  # −X の側の端は、PLATE_X の点から芯線に沿ってさらにこれだけ延ばす(2026-12-27 ユーザー指示)


def matrix():
    """ベルの、設計の座標 → ワールドの 4×4 行列。"""
    import model_milano as M
    import numpy as np

    return np.array(M.bell_matrix())


@part("milano_bellscrew")
def bellscrew():
    """ベルスクリュー(cad/bellscrew の外形だけ)をベルと同じ姿勢で置く。"""
    import bell_place as BP
    import bellscrew_thread as BT

    return BP.apply(BT.build(detail=False)[0], matrix())


# ベル・1番管などの形は引数で渡す(キーは形の指紋)。中で作ると、1番管が障害物として読む B♭ 第 3 の頭管を直すたびに、全部が作り直しになる(2026-12-26)
@part("milano_bell_body_plate")
def bell_plate(bell):
    import bell_body_plate as BBP

    return BBP.build_plate(matrix(), bell)


@part("milano_bell_stay")
def bell_stay(bell, branch, screw):
    """{名前: 形}: ベルの支柱座と、座から 1番管への支柱。"""
    import bell_stay_seat as BSS

    r = BSS.build(matrix(), branch, bell, screw)
    return {"bell_stay_seat": r[0], "seat_stay": r[4]}


@part("milano_finger_hook")
def finger_hook(bell):
    """{名前: 形}: 小指掛け(台座はベルの外面に貼る)。"""
    import finger_hook_on_assy as FHA

    _, shapes, names, _ = FHA.hook(matrix(), None, [("bell03_bell_wall", bell)], plate=False)
    return dict(zip(names, shapes))


@part("milano_mouthpipe_sleeve")
def sleeve():
    """{名前: 形}: 吹込管の補強管(入口から 100 の円錐管)と吹込桂(外径 11・長さ 12、V 溝の飾り線)。mouthpipe_sleeve.hook と同じ。"""
    import ferrule as FE
    import m_mouthpipe as MM
    import mouthpipe_sleeve as MS
    from build123d import Axis, Plane, Polyline, Vector, make_face, revolve

    w = MM.wire()
    d0, d1 = MS.sleeve_dims()[:2]
    n, t = MS.SLEEVE_L, MS.SLEEVE_WALL
    loc = Plane(origin=Vector(w.position_at(1.0)), z_dir=-Vector(w.tangent_at(1.0)))
    tube = revolve(make_face(Polyline((d0 / 2, 0, 0), (d1 / 2, 0, n), (d1 / 2 + t, 0, n), (d0 / 2 + t, 0, 0), close=True)), axis=Axis.Z)

    def ro(z):
        return (d0 + (d1 - d0) * z / n) / 2 + t

    r, zb, bw, bh = MS.RCV_OD / 2, FE.BEAD_OFFSET, FE.BEAD_W / 2, FE.BEAD_H
    sec = Polyline((ro(0), 0, 0), (r, 0, 0), (r, 0, zb - bw), (r - bh, 0, zb), (r, 0, zb + bw), (r, 0, MS.RCV_L), (ro(MS.RCV_L), 0, MS.RCV_L), close=True)
    return {"mouthpipe_sleeve": loc * tube, "mouthpipe_receiver_ferrule": loc * revolve(make_face(sec), axis=Axis.Z)}


def length_at_x(w, x):
    """吹込管の芯線 w(太い端 → 入口)の、+Y 側を +X へ走る部分で x になる点までの長さ。"""
    import numpy as np
    from scipy.optimize import brentq

    u = np.linspace(0, 1, 201)
    i = int(np.argmin([w.position_at(t).X for t in u]))  # 一番 −X の所から先
    return float(brentq(lambda t: w.position_at(t).X - x, u[i], 1.0, xtol=1e-9) * w.length)


@part("milano_mouthpipe_plate")
def mouthpipe_plate():
    """吹込管の補強座: 吹込管の外面に厚み 0.4 の半割りの板(吹込管平面の +Z の側)。太い端は 20° で斜めに切る。mouthpipe_plate.hook と同じ作り。"""
    import m_mouthpipe as MM
    import mouthpipe_plate as MPL
    import mouthpipe_sleeve as MS
    import mouthpipe_try as MT
    import numpy as np
    from build123d import Compound, Keep, Plane, Vector, Wire, split

    from claude_cad.vss import variable_pipe_law

    w = MM.wire()
    total = w.length
    s0, s1 = (length_at_x(w, x) for x in PLATE_X)
    s0 -= PLATE_MORE
    assert s1 < total - MS.SLEEVE_L
    org, _, _, nrm = MM.frame()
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


@part("milano_mouthpipe_stay")
def mouthpipe_stay(bell, tube, sleeve_, receiver):
    """吹込管(補強管)とベルの間の支柱。"""
    import m_mouthpipe as MM

    p = {"mouthpipe_sleeve": sleeve_, "mouthpipe_receiver_ferrule": receiver, "mouthpipe_wall": tube, "mouthpipe_centerline": MM.wire()}
    return MPS.build(matrix(), p, bell)[0]


def parts(shapes):
    """{名前: 形}。shapes: 組立の {名前: 形}。"""
    bell, sl, screw = shapes["bell03_bell_wall"], sleeve(), bellscrew()
    return {"bellscrew": screw, "bell_body_plate": bell_plate(bell), **bell_stay(bell, shapes["branch1_wall"], screw), **finger_hook(bell), **sl,
            "mouthpipe_plate": mouthpipe_plate(), "mouthpipe_stay": mouthpipe_stay(bell, shapes["mouthpipe"], *sl.values())}
