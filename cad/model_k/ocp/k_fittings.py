"""ベルと吹込管の付属部品(2026-12-26 ユーザー指示「支柱、補強座、指掛け、引手環等」)。

model202611(Dahlia)の部品の作り方を、このモデルのベルの置き方(model_k.bell_matrix)・1番管・吹込管(k_mouthpipe.wire)に当てる(horner と同じ)。
- ベルの補強板(bell_body_plate)、ベルスクリューの上の支柱座と 1番管への支柱(bell_stay_seat)、小指掛け(finger_hook_on_assy)。
- F 管 1・2 とベルの支柱(2026-12-26 ユーザー指示「y = −50 ぐらい、どちらも表面に直交するように」): F 管 1 は y −50 でベルの細い側と背合わせの座
  (間 1.55、芯なし)。F 管 2 は y −50 だと芯が 6° 傾くので、芯が両方の面に直交する y −72(間 4.86、座と芯)。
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
PLATE_X = (-70.8, 71.0)  # 補強座の両端の x。ベルの補強板の両端とそろえる(2026-12-26 ユーザー指示)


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


def length_at_x(w, x):
    """吹込管の芯線 w(太い端 → 入口)の、+Y 側を +X へ走る部分で x になる点までの長さ。"""
    import numpy as np
    from scipy.optimize import brentq

    u = np.linspace(0, 1, 201)
    i = int(np.argmin([w.position_at(t).X for t in u]))  # 一番 −X の所から先
    return float(brentq(lambda t: w.position_at(t).X - x, u[i], 1.0, xtol=1e-9) * w.length)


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
    s0, s1 = (length_at_x(w, x) for x in PLATE_X)
    assert s1 < total - MS.SLEEVE_L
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


F1_BRACE_Y = -50.0
F2_BRACE_Y = (-85.0, -60.0)  # この間で、芯線の点とベルの外面の最近点を結ぶ線が、芯線に直交する所


MP_BRACE_X = -13.25  # 吹込管とベルの隙間が一番小さい所(ここで 1.4 = 座 0.7 × 2。2026-12-26 ユーザー指示)
MP_SEAT_LEN = 12.0  # その吹込管側の座の長さ。標準のブランク(楕円 18 × 6)を相似に縮めて、補強板の縁をよける(a103 と同じ。2026-12-26 ユーザー指示)


@part("k_mouthpipe_bell_brace")
def mouthpipe_bell_brace(bell, tube):
    """{名前: 形}: 吹込管とベルの、隙間が一番小さい所の背合わせ支柱(芯なし)。"""
    import f_slide_braces as FB
    import k_mouthpipe as KM
    import numpy as np
    from brace_plate_blank import CHORD, WIDTH, blank_face
    from brace_plate_wrap import seat_on_cylinder
    from build123d import Plane

    ps, i = FB.back_to_back("brace_mouthpipe_bell", KM.wire(), None, bell, ("x", MP_BRACE_X), tube=tube)
    t, n = np.array(i["T"]), np.array(i["n"])
    small = blank_face(chord=MP_SEAT_LEN, width=WIDTH * MP_SEAT_LEN / CHORD)
    ps[0] = (ps[0][0], Plane(origin=tuple(i["C"]), x_dir=tuple(n - (n @ t) * t), z_dir=tuple(t)) * seat_on_cylinder(i["tube_r"], 0.0, 0.0, i["t"], outline=small)[0])
    print(f"brace_mouthpipe_bell: C {[round(v, 2) for v in i['C']]}, gap {i['gap']:.4f}, seat {i['t']:.4f}")
    return dict(ps)


@part("k_f1_bell_brace")
def f1_bell_brace(bell, pts):
    """{名前: 形}: F 管 1 とベルの細い側の背合わせ支柱。pts: F 管 1 の芯線の、F1_BRACE_Y の前後の点。
    ベルの側も、その場の円筒(最近点を通る母線の向き、半径はその場の断面から)に巻く。細いので面への貼り付け(wrap)では座ができない。"""
    import f_slide_braces as FB
    import numpy as np
    from brace_plate_wrap import seat_on_cylinder
    from build123d import Plane
    from scipy.interpolate import CubicSpline

    p = np.array(pts)
    f = CubicSpline(np.arange(len(p)), p)
    u = float(CubicSpline(np.arange(len(p)), p[:, 1] - F1_BRACE_Y).roots(extrapolate=False)[0])
    c, t = f(u), f(u, 1) / np.linalg.norm(f(u, 1))
    q, q1, q2 = (FB.foot_on_bell(c + d * t, bell) for d in (0.0, -FB.DX, FB.DX))
    tb = (q2 - q1) / np.linalg.norm(q2 - q1)
    n = (q - c) / np.linalg.norm(q - c)
    rb = bell_radius(q, bell, tb, n)
    gap = float(np.linalg.norm(q - c)) - 6.4
    print(f"brace_f_tube_1_bell: C {c.round(2).tolist()}, Q {q.round(2).tolist()}, gap {gap:.3f}, bell r {rb:.3f}, "
          f"{np.degrees(np.arccos(abs(n @ t))):.2f} / {np.degrees(np.arccos(abs(n @ tb))):.2f} deg to the axes")
    out = {}
    for k, o, ax, r, x in (("a", c, t, 6.4, n), ("b", q + rb * n, tb, rb, -n)):
        x = x - (x @ ax) * ax
        out[f"brace_f_tube_1_bell_seat_{k}"] = Plane(origin=tuple(o), x_dir=tuple(x), z_dir=tuple(ax)) * seat_on_cylinder(r, 0.0, 0.0, gap / 2)[0]
    return out


def bell_radius(q, bell, tb, n):
    """ベルの細い側の、点 q での断面(tb に直交)の外半径: 断面の輪のうち q を通るものの、n の向きの差し渡しの半分。"""
    import numpy as np
    from build123d import Plane

    sec = bell.intersect(Plane(origin=tuple(q), z_dir=tuple(tb)))
    pts = np.array([tuple(e @ k) for e in sec.edges() for k in np.linspace(0, 1, 361)])
    s = (pts - q) @ n
    return float(s[np.linalg.norm(pts - q, axis=1) < 40].max() / 2)


@part("k_f2_bell_brace")
def f2_bell_brace(bell, pts):
    """{名前: 形}: F 管 2 とベルの支柱(座 2 枚と芯)。pts: F 管 2 の芯線の、F2_BRACE_Y の間の点。"""
    import f_slide_braces as FB
    import numpy as np
    from build123d import Line, Vector, Wire
    from scipy.interpolate import CubicSpline
    from scipy.optimize import brentq

    f = CubicSpline(np.arange(len(pts)), np.array(pts))

    def tilt(u):
        n = FB.foot_on_bell(f(u), bell) - f(u)
        return float(n @ f(u, 1))

    u = brentq(tilt, 0, len(pts) - 1, xtol=1e-6)
    c, t = f(u), f(u, 1) / np.linalg.norm(f(u, 1))
    cl = Wire([Line(Vector(*(c - 0.05 * t)), Vector(*(c + 0.05 * t)))])
    ps, i = FB.tube_bell_brace("brace_f_tube_2_bell", cl, 6.4, bell, edges="all")
    print(f"brace_f_tube_2_bell: C {[round(v, 2) for v in i['C']]}, gap {i['gap']:.3f}, core {i['core_len']:.3f}, {i['perp']:.3f} deg to the tube, {i['bell_normal_angle']:.3f} deg to the bell normal")
    return dict(ps)


def f_tube_braces(bell):
    """[(名前, 形)]: F 管 1・2 とベルの支柱。"""
    import k_body as KB

    def near(pts, a, b):
        return [[round(float(v), 6) for v in p] for p in pts if a <= p[1] <= b]

    p1 = near(KB.f1_guide(), F1_BRACE_Y - 8, F1_BRACE_Y + 8)
    return [*f1_bell_brace(bell, p1).items(), *f2_bell_brace(bell, near(KB.f2_route()["pts"], *F2_BRACE_Y)).items()]


def parts(shapes):
    """[(名前, 形)]。shapes: model_k.bell() と吹込管の {名前: 形}。"""
    bell, sl = shapes["bell03_bell_wall"], sleeve()
    return [("bell_body_plate", bell_plate(bell)), *bell_stay(bell, shapes["branch1_wall"], shapes["bellscrew"]).items(), *finger_hook(bell).items(), *sl.items(),
            ("mouthpipe_plate", mouthpipe_plate()), ("mouthpipe_stay", mouthpipe_stay(bell, shapes["mouthpipe"], *sl.values())), *f_tube_braces(bell),
            *mouthpipe_bell_brace(bell, shapes["mouthpipe"]).items()]
