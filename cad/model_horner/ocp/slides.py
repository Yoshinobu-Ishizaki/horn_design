"""model_horner の主管抜差・F 管抜差の中管(2026-12-20)。

中管は主管頭平面(bow_plane.py、z = A·y + B)の上に X 方向に置く。頭の側の端の x・頭の向き・中管の長さは model_a103 と同じ
(cad/model_a103/ocp/slides.py の SLIDES・INNER_EXTRA の最終の値)。y はピッチから決める(SLIDES の上の説明。2026-12-20 ユーザー指示):
主管のピッチ 72(写真の推定は約 82 で、80・70 を経て F管抜差 2 とそろえた)、F 管のピッチ 60(Woodhead Horns の Kruspe Double Horner の写真から推定した約 82・63)、主管の中管 2 と F 管の中管 1 の間 17。
桂・外管・頭の U 字管はまだ出さない。

    uv run python cad/model_horner/ocp/body_layout.py   # 植込・ベルと一緒に表示
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))

import bow_plane as BPL  # noqa: E402

INNER_LEN = 40.0  # 中管の基本の長さ(a103 と同じ)
MAIN_PITCH = 60.0  # 主管抜差の 2 本の中管の芯の距離。40(a103)→ 80(2026-12-20 ユーザー指示。Woodhead Horns の写真で約 82)→ 70 → 72(同日ユーザー指示。F管抜差 2 とそろえる)→ 60(同日ユーザー指示「F管抜差 2 のピッチと独立化させます。60 に」。F2_PITCH は 72 のまま)
F_PITCH = 60.0  # F 管抜差の 2 本の中管の芯の距離。50(a103)→ 60(同、写真で約 63)
MAIN2_F1 = 17.0  # 主管の中管 2 から F 管の中管 1 までの芯の距離(同。それまでは a103 と同じ y −92 に F の中管 1)
MAIN1_Y = 0.0  # 主管の中管 1 の y(a103 と同じ)
_K = 1.0 / math.sqrt(1.0 + BPL.A**2)  # 主管頭平面の中で、芯の距離 → y の差
# 名前 → (脚の y の組、頭の側の端の x、頭の向き +1 = +X / −1 = −X)。x・頭の向きは a103 と同じ。
# y は主管の中管 1 から −Y へ順に、芯の距離(主管頭平面の中で軸に垂直に測る)で決める: 主管 2 は MAIN_PITCH、F 1 はそこから 17、F 2 はさらに 60
_M2 = MAIN1_Y - MAIN_PITCH * _K
_F1 = _M2 - MAIN2_F1 * _K
SLIDES = {
    "main_slide": ((MAIN1_Y, _M2), 108.0, +1),
    "f_slide": ((_F1, _F1 - F_PITCH * _K), -15.0, -1),
}
INNER_EXTRA = {("f_slide", 1): 15.0, ("main_slide", 1): -10.0, ("main_slide", 2): 5.0}  # 中管を頭と反対の側へ伸ばす量(a103 と同じ)


# 中管を X 方向にずらす量(長さは変えない)。主管の中管 1 は +11(2026-12-20 ユーザー指示「主管中1のX位置を右に動かすことで最小Rを10、直線長さ5を確保」:
# 主管補助管が輪を描かずに直線 5・最小曲げ半径 10 以上でつながる、1 刻みの最小。+10 以下では輪を描く形しかない)
# 2026-12-20 ユーザー指示「足りない分は主管頭と中管を +X へ移動することで稼ぐ」: 主管の中管 1・2(と主管頭)を +9.25(4 → 13.25)。
# 吹込管を平面の中で作り直して短くなった分を、吹込管の太い端の直線(+9.25)と主管補助管(K2 最小で求め直して +6.75)で稼ぐ。+8 では全長が 2.19 足りなかった
X_SHIFT = {("main_slide", 1): 13.25,  # 11 → 4(2026-12-20 ユーザー指示。7 次・K2 最小の主管補助管なら 0 でも半径 10 は取れる。4 で最小曲げ半径 12.18)
           ("main_slide", 2): 13.25}  # 主管の中管 2 の右(+X、頭の側)の端面を中管 1 にそろえる(2026-12-20 ユーザー指示): 108 → 112、開いた端 63 → 67


def inner_len(name: str, i: int) -> float:
    """抜差 name の i 本目(1 から)の中管の長さ。"""
    return INNER_LEN + INNER_EXTRA.get((name, i), 0.0)


def open_x(name: str, i: int) -> float:
    """抜差 name の i 本目の中管の、頭と反対の端(管がつながる側)の x。"""
    _, x_head, sgn = SLIDES[name]
    return x_head - sgn * inner_len(name, i) + X_SHIFT.get((name, i), 0.0)


# F管抜差 2(2026-12-20 ユーザー指示): 第 4 の 1 階右上の枝管(+X 向き)の先に置く 2 本目の F 管の抜差。頭は +X 側。
F2_GAP = 1.0  # 枝管の出口の端面から中管 1 の開いた端まで
F2_LEN = (25.0, 35.0)  # 中管 1・2 の長さ。30・40 → 25・35(2026-12-21 ユーザー指示「F 抜差 2 の U 頭がベルの外形のほぼ円からはみ出すのが嫌なので、U 字の張り出し量を抑えて少し角ばった形に。中管 1・2 の長さを 5mm 減らしてみる」)
F2_PITCH = 72.0  # 中管 1 から中管 2 までの芯の距離(−Y 側)。50 → 70 → 72(2026-12-20 ユーザー指示)。主管の MAIN_PITCH とは独立(同日、主管は 60)


def f2_plane_normal():
    """F管抜差 2 の中管がのる平面の法線(ワールド): 主管頭平面の法線を、ベルの芯線の平面(設計の z = 0 の平面を bell_matrix で写したもの)
    に対して鏡映した向き。ベルの傾きは X 軸まわりだけなので、鏡映した平面も X 方向を含む。"""
    import numpy as np

    import body_layout as BL

    n = np.array([0.0, -BPL.A, 1.0])
    n /= np.linalg.norm(n)
    nb = BL.bell_matrix()[:3, :3] @ np.array([0.0, 0.0, 1.0])
    m = n - 2.0 * (n @ nb) * nb
    return m / np.linalg.norm(m)


def f2_axes():
    """F管抜差 2 の中管 1・2 の、開いた端(−X 側)の中心と長さ: [(点, 長さ), (点, 長さ)]。軸はどちらも +X。
    中管 1 は第 4 の 1 階右上の枝管の出口の端面から F2_GAP 離す。中管 2 は、法線 f2_plane_normal の平面(中管 1 の芯線を含む)の中で
    −Y 側へ F2_PITCH、+X 側の端面を中管 1 にそろえる。"""
    import numpy as np

    import valve_layout as VL

    e = np.array(VL.plusx_knuckle_exit(VL.V4_X, VL.V4_Y, 17.0 + VL.V4_DZ, upper=True))
    p1 = e + np.array([F2_GAP, 0.0, 0.0])
    m = f2_plane_normal()
    d = np.cross(m, [1.0, 0.0, 0.0])  # 平面の中で X に垂直
    d /= np.linalg.norm(d)
    if d[1] > 0:
        d = -d  # −Y 側
    x_head = p1[0] + F2_LEN[0]
    p2 = p1 + F2_PITCH * d
    p2[0] = x_head - F2_LEN[1]
    return [(p1, F2_LEN[0]), (p2, F2_LEN[1])]


def inner_tubes() -> list[tuple[str, object]]:
    from build123d import Plane

    sys.path.insert(0, str(ROOT / "cad/tubes/ocp"))
    from inner_tube import inner_tube

    out = []
    for name, (ys, _, sgn) in SLIDES.items():
        for i, y in enumerate(ys, start=1):
            z = BPL.A * y + BPL.B
            pl = Plane(origin=(open_x(name, i), y, z), z_dir=(sgn, 0.0, 0.0))  # inner_tube の軸は局所 Z、片端が原点
            out.append((f"{name}_inner_tube_{i}", pl * inner_tube(inner_len(name, i))))
    for i, (p, ln) in enumerate(f2_axes(), start=1):
        out.append((f"f2_slide_inner_tube_{i}", Plane(origin=tuple(p), z_dir=(1.0, 0.0, 0.0)) * inner_tube(ln)))
    return out


BOW_LEG = 5.0  # 主管頭の直線の長さ(2026-12-20 ユーザー指示「主管頭を配置。ピッチ 60 の U 字。直線長さ 5」。cad/bows の ubows.LEG と同じ)


def head_x(name: str, i: int) -> float:
    """抜差 name の i 本目の中管の、頭の側の端の x。"""
    _, _, sgn = SLIDES[name]
    return open_x(name, i) + sgn * inner_len(name, i)


def bows() -> list[tuple[str, object]]:
    """主管頭(2026-12-20 ユーザー指示): cad/bows の u_bow(芯の距離 = 中管のピッチ、直線 BOW_LEG)を、2 本の中管の頭の側の端面に脚の端を合わせ、
    2 本の芯を含む平面(主管頭平面)の上に頭の向き(+X)へ置く(model_a103 の slides.bows と同じ置き方)。"""
    import numpy as np
    from build123d import Location, Plane

    sys.path.insert(0, str(ROOT / "cad/bows/ocp"))
    import ubows
    from ubows import u_bow

    assert ubows.LEG == BOW_LEG, f"ubows.LEG {ubows.LEG} != BOW_LEG {BOW_LEG}"
    out = []
    for name in ("main_slide", "f_slide"):  # f_slide: 2026-12-21 ユーザー指示「F 管抜差の頭を作成」(u_bow(F_PITCH) の既定の形、頭は −X)
        (y1, y2), _, sgn = SLIDES[name]
        x1, x2 = head_x(name, 1), head_x(name, 2)
        assert abs(x1 - x2) < 1e-9, f"{name}: 頭の側の端面がそろっていない ({x1}, {x2})"
        p1 = np.array([x1, y1, BPL.A * y1 + BPL.B])
        p2 = np.array([x2, y2, BPL.A * y2 + BPL.B])
        pitch = float(np.linalg.norm(p2 - p1))
        w = (p2 - p1) / pitch  # 局所 +X(1 本目 → 2 本目)
        yl = np.array([float(sgn), 0.0, 0.0])  # 局所 +Y = 脚の伸びる向き(頭の向き)
        bow, _ = u_bow(pitch)
        pl = Plane(origin=tuple((p1 + p2) / 2), x_dir=tuple(w), z_dir=tuple(np.cross(w, yl)))
        out.append((f"{name}_bow", Location(pl) * bow))
    # F 管抜差 2 の頭(2026-12-21 ユーザー指示「F 抜差 2 には U 字の頭と外管をつけましょう」): 主管頭と同じ置き方。2 本の中管の頭の側(+X)の端面に脚の端を合わせ、
    # 2 本の芯を含む平面(f2_plane_normal)の上に +X へ。ピッチは 2 本の芯の距離(F2_PITCH)
    (q1, l1), (q2, l2) = f2_axes()
    h1, h2 = q1 + np.array([l1, 0.0, 0.0]), q2 + np.array([l2, 0.0, 0.0])
    assert abs(h1[0] - h2[0]) < 1e-9
    pitch = float(np.linalg.norm(h2 - h1))
    w = (h2 - h1) / pitch
    yl = np.array([1.0, 0.0, 0.0])
    bow, _ = u_bow(pitch, h=F2_BOW_H, rmin=F2_BOW_RMIN)
    pl = Plane(origin=tuple((h1 + h2) / 2), x_dir=tuple(w), z_dir=tuple(np.cross(w, yl)))
    out.append(("f2_slide_bow", Location(pl) * bow))
    return out


# F 管抜差 2 の頭の高さ(直線の端から頂点まで)と最小曲げ半径の下限(2026-12-21 ユーザー指示「U 字の張り出し量を抑えて少し角ばった形に」→「最小 R 14.3 で良い」):
# 既定(高さ 38、最小 R 31.3、曲線 117.7)→ 高さ 26、最小 R 14.25、曲線 98.67(u_bow は高さを下げるには最小 R の下限も下げる必要がある)
F2_BOW_H, F2_BOW_RMIN = 26.0, 14.0


# 外管と桂(2026-12-21 ユーザー指示「F 抜差 2 には U 字の頭と外管をつけましょう」): model_a103 の slides.outer_ferrules と同じ組み方。桂は中管と頭管の継ぎ目に、
# 頭管側 FERRULE_ON_BOW・中管側 FERRULE_L − FERRULE_ON_BOW。外管(外径 13.6)は管体の端(中管の開いた端から OUTER_GAP 先)に OUTER_INSERT 差し込み、
# つばを頭の側に向けて、つばが桂の中管側の端に当たる: 外管の長さ = 中管の長さ + OUTER_GAP + OUTER_INSERT − (FERRULE_L − FERRULE_ON_BOW)
OUTER_INSERT, OUTER_GAP, FERRULE_L, FERRULE_ON_BOW = 4.0, 1.0, 10, 4.0


def outer_ferrules() -> list[tuple[str, object]]:
    """主管抜差・F 管抜差の桂と外管(2026-12-21 ユーザー指示「桂・外管を付けていきます」)と F 管抜差 2 の桂と外管(f2_outer_ferrules)。
    組み方は f2_outer_ferrules と同じ(抜き量 0)。"""
    from build123d import Plane

    sys.path.insert(0, str(ROOT / "cad/tubes/ocp"))
    from ferrule import ferrule
    from outer_tube import outer_tube

    out = []
    on_inner = FERRULE_L - FERRULE_ON_BOW
    for name, (ys, _, sgn) in SLIDES.items():
        a = -float(sgn)  # 頭 → 開いた端の向き(X 成分)
        for i, y in enumerate(ys, start=1):
            z = BPL.A * y + BPL.B
            xh = head_x(name, i)
            ln = inner_len(name, i) + OUTER_GAP + OUTER_INSERT - on_inner
            out.append((f"{name}_ferrule_{i}", Plane(origin=(xh - a * FERRULE_ON_BOW, y, z), z_dir=(a, 0.0, 0.0)) * ferrule(FERRULE_L)))
            out.append((f"{name}_outer_tube_{i}", Plane(origin=(xh + a * on_inner, y, z), z_dir=(a, 0.0, 0.0)) * outer_tube(ln)))
    return out + f2_outer_ferrules()


def f2_outer_ferrules() -> list[tuple[str, object]]:
    """F 管抜差 2 の桂と外管(頭は +X)。"""
    from build123d import Plane

    sys.path.insert(0, str(ROOT / "cad/tubes/ocp"))
    from ferrule import ferrule
    from outer_tube import outer_tube

    out = []
    on_inner = FERRULE_L - FERRULE_ON_BOW
    for i, (p, ln_in) in enumerate(f2_axes(), start=1):
        x_head = float(p[0]) + ln_in
        y, z = float(p[1]), float(p[2])
        ln = ln_in + OUTER_GAP + OUTER_INSERT - on_inner
        out.append((f"f2_slide_ferrule_{i}", Plane(origin=(x_head + FERRULE_ON_BOW, y, z), z_dir=(-1.0, 0.0, 0.0)) * ferrule(FERRULE_L)))
        out.append((f"f2_slide_outer_tube_{i}", Plane(origin=(x_head - on_inner, y, z), z_dir=(-1.0, 0.0, 0.0)) * outer_tube(ln)))
    return out


if __name__ == "__main__":
    import numpy as np

    print("F2 plane normal", np.round(f2_plane_normal(), 6), "slope dz/dy", -f2_plane_normal()[1] / f2_plane_normal()[2])
    for i, (p, ln) in enumerate(f2_axes(), start=1):
        print(f"f2_slide {i}: open end {np.round(p, 3)} → x {p[0] + ln:.1f} (len {ln:.0f})")
    for name, (ys, xh, sgn) in SLIDES.items():
        for i, y in enumerate(ys, start=1):
            print(f"{name} {i}: y {y:.3f} z {BPL.A * y + BPL.B:.3f} x {open_x(name, i):.1f} → {open_x(name, i) + sgn * inner_len(name, i):.1f} (len {inner_len(name, i):.0f})")
