"""model_a103 の主管抜差・F 管抜差の中管(暫定の位置、2026-12-13 ユーザー指示: Web の 103 の写真を参考に)。

写真(高岡の楽器店の 103、レバー側から。楽器は 90° 回っていて、写真の上が +X、左が +Y。植込の間隔 115 px = 35 mm、3.3 px/mm。
第 4 は第 1 から (26, 38) と読め、モデルの (30, 38) と合う)で、X 方向に長く伸びる抜差 2 組を、第 2 の軸を原点に読んだ:
- 主管抜差: 脚 y ≈ +11・−29、管 x 67〜118、頭は +X 側(x ≈ 139)。y は 2 本とも −10 して 0.5・−39.5(2026-12-13 ユーザー指示)。
  主管補助管(第 4 の 5 番から)は y 0.5 の中管の −X 側の端につなぐ。
- F 管抜差: 脚 y ≈ −68・−130、管 x −15〜55、頭は −X 側(x ≈ −45)。
  (最初は逆に読んでいた: 脚 +11 が 6 番に近いので F、5 番の先なので主管と。ユーザーの指摘で入れ替えた)
中管は主管頭平面(bow_plane.py、z = A·y + B)の上に X 方向に置く。y は 0.5 単位、長さは暫定 INNER_LEN、頭の側の端を写真の管の端にそろえる。
写真はスクラッチパッドだけ(リポジトリに入れない)。

    uv run python cad/model_a103/ocp/model_a103.py   # 全体と一緒に表示
"""

from __future__ import annotations

import sys
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))

INNER_LEN = 40.0  # 中管の長さ(暫定)
# 名前 → (脚の y の組、頭の側の端の x、頭の向き +1 = +X / −1 = −X)
MAIN_PITCH = 40.0  # 主管抜差の 2 本の中管の芯の距離(= 頭の U 字管 u_bow のピッチ)
F_PITCH = 50.0  # F 管抜差の 2 本の中管の芯の距離(= 頭の U 字管 u_bow のピッチ)
BPL_A = -0.06658  # 主管頭平面の傾き(bow_plane.A と同じ値。ここで import すると循環するので写す)
SLIDES = {
    "main_slide": ((0.0, 0.0 - MAIN_PITCH / math.sqrt(1.0 + BPL_A**2)), 108.0, +1),  # 2026-12-16 ユーザー指示「主管の中管2つのY値を+10する」: 1 本目 −10 → 0。 頭の x 118 → 108(2026-12-14 ユーザー指示: 全長を縮める)。 写真の y 10.5・−29.5 を 2 本とも −10 → 0.5・−39.5 → 上の中管を y −10 に(2026-12-13 ユーザー指示)。2 本目は芯の距離がちょうど 40 になる y(−49.91。y の差 40 では 40.09、2026-12-13 ユーザー指示)
    "f_slide": ((-92.0, -92.0 - F_PITCH / math.sqrt(1.0 + BPL_A**2)), -15.0, -1),  # 2026-12-17 ユーザー指示で頭の x −15 → −10 にしたが「Bb抜差しとF抜差しの先の5mmの変更はもとに戻す」で −15 に戻した。 2026-12-16 ユーザー指示「F抜差しの中管のY値を両方-20する」: 1 本目 −72 → −92。 写真の −68・−130 → 1 本目を −72(F 管 2 が中管より −Y へ出ないで U 字を保つ)、ピッチ 50(2026-12-13 ユーザー指示)。2 本目は主管頭平面の傾きの分を見て芯の距離がちょうど 50 になる y(−121.89。y の差 50 では 50.11)
}


INNER_EXTRA = {("f_slide", 1): 15.0, ("main_slide", 1): -10.0, ("main_slide", 2): 5.0}  # 2026-12-14 ユーザー指示: 主管の頭を −X へ 10(x 118 → 108)、中管 1 を 40 → 30・中管 2 を 55 → 45(管がつながる端 x 78・63 はそのまま)。 中管を頭と反対(開いた端)の側へ伸ばす量。F の中管 1 を +X へ 15、主管の中管 2 を −X へ 15(2026-12-13 ユーザー指示)


def inner_len(name: str, i: int) -> float:
    """抜差 name の i 本目(1 から)の中管の長さ。"""
    return INNER_LEN + INNER_EXTRA.get((name, i), 0.0)


def open_x(name: str, i: int) -> float:
    """抜差 name の i 本目の中管の、頭と反対の端(管がつながる側)の x。"""
    _, x_head, sgn = SLIDES[name]
    return x_head - sgn * inner_len(name, i)


PULL_CLEAR = {}  # 2026-12-19 ユーザー指示「F管抜差しも差し込んで」で差し込んだ姿(d = 0)に。それまで {"f_slide": 5.0}。 抜差を抜いた姿で出す(表示だけ。管体の位置は変えない): 長い方の中管の先端が外管の端面(つば)から この値 離れる位置まで頭の向きへ引く
# (2026-12-17 ユーザー指示「F管抜差しを長い方の中管の先端が外管端面から5mm離れる位置まで抜く」)。抜かないときは {}


def pull(name: str) -> float:
    """抜差 name を頭の向きへ引く量(PULL_CLEAR から)。中管の先端と外管のつばの距離は d = 0 で 中管の長さ − 桂の中管側。"""
    if name not in PULL_CLEAR:
        return 0.0
    ys, _, _ = SLIDES[name]
    return max(inner_len(name, i) for i in range(1, len(ys) + 1)) - (FERRULE_L - FERRULE_ON_BOW) + PULL_CLEAR[name]


OUTER_SHOW = ("f_slide", "main_slide")  # 2026-12-17 ユーザー指示「今から管体組立のレベルで。主管の外管を配置。主管抜差しには桂」で main_slide を足した。 桂と外管を出す抜差(2026-12-17 ユーザー指示「F管抜差が抜けるか気になる。まず桂と外管を配置」)
OUTER_INSERT, OUTER_GAP, FERRULE_L, FERRULE_ON_BOW = 4.0, 1.0, 10, 4.0  # B♭ 抜差(tubes.v1_bb_slide)と同じ組み方: 外管を管体の端に差し込む長さ、
# d = 0 での中管の開いた端と管体の端の隙間、桂の長さ(片側飾り線、飾り線は頭管側)、桂の頭管側の長さ(中管側は 6)


def outer_ferrules() -> list[tuple[str, object]]:
    """抜差の桂と外管(OUTER_SHOW の抜差)。桂は中管と頭管の継ぎ目(x_head)に、頭管側 FERRULE_ON_BOW・中管側 FERRULE_L − FERRULE_ON_BOW。
    外管は管体の端(中管の開いた端から OUTER_GAP 先)に OUTER_INSERT 差し込み、つばを頭の側に向けて、d = 0 でつばが桂の中管側の端に当たる:
    外管の長さ = 中管の長さ + OUTER_GAP + OUTER_INSERT − (FERRULE_L − FERRULE_ON_BOW)。"""
    from build123d import Plane

    import bow_plane as BPL

    sys.path.insert(0, str(ROOT / "cad/tubes/ocp"))
    from ferrule import ferrule
    from outer_tube import outer_tube

    out = []
    for name in OUTER_SHOW:
        ys, x_head, sgn = SLIDES[name]
        a = -float(sgn)  # 頭 → 開いた端の向き(X 成分)
        on_inner = FERRULE_L - FERRULE_ON_BOW
        for i, y in enumerate(ys, start=1):
            z = BPL.A * y + BPL.B
            ln = inner_len(name, i) + OUTER_GAP + OUTER_INSERT - on_inner
            out.append((f"{name}_ferrule_{i}", Plane(origin=(x_head - a * (FERRULE_ON_BOW + pull(name)), y, z), z_dir=(a, 0.0, 0.0)) * ferrule(FERRULE_L)))
            out.append((f"{name}_outer_tube_{i}", Plane(origin=(x_head + a * on_inner, y, z), z_dir=(a, 0.0, 0.0)) * outer_tube(ln)))
            print(f"{name} {i}: inner {inner_len(name, i):.1f}, outer {ln:.1f} (x {x_head + a * on_inner:.1f} -> {x_head + a * (on_inner + ln):.1f})")
    return out


def inner_tubes() -> list[tuple[str, object]]:
    from build123d import Plane

    import bow_plane as BPL

    sys.path.insert(0, str(ROOT / "cad/tubes/ocp"))
    from inner_tube import inner_tube

    out = []
    for name, (ys, x_head, sgn) in SLIDES.items():
        for i, y in enumerate(ys, start=1):
            z = BPL.A * y + BPL.B
            # 中管は x_head から頭と反対へ INNER_LEN。inner_tube の軸は局所 Z、片端が原点
            pl = Plane(origin=(open_x(name, i) + sgn * pull(name), y, z), z_dir=(sgn, 0.0, 0.0))  # 抜いた姿(PULL_CLEAR)は頭の向きへ
            out.append((f"{name}_inner_tube_{i}", pl * inner_tube(inner_len(name, i))))
    return out


def bows() -> list[tuple[str, object]]:
    """抜差の頭の U 字管(2026-12-13 ユーザー指示: F 管抜差)。u_bow(芯の距離)を、2 本の中管の頭の側の端(x_head)に脚の端を合わせ、
    2 本の芯を含む平面(主管頭平面)の上に頭の向き(sgn·X)へ置く。中管と同じく桂・外管は出さない。"""
    import numpy as np
    from build123d import Location, Plane

    import bow_plane as BPL

    sys.path.insert(0, str(ROOT / "cad/bows/ocp"))
    from ubows import u_bow

    out = []
    for name in ("f_slide", "main_slide"):  # 主管抜差の頭は +X 側(2026-12-13 ユーザー指示)
        (y1, y2), x_head, sgn = SLIDES[name]
        x_head = x_head + sgn * pull(name)  # 抜いた姿(PULL_CLEAR)
        p1 = np.array([x_head, y1, BPL.A * y1 + BPL.B])
        p2 = np.array([x_head, y2, BPL.A * y2 + BPL.B])
        pitch = float(np.linalg.norm(p2 - p1))
        w = (p2 - p1) / pitch  # 局所 +X(1 本目 → 2 本目)
        yl = np.array([float(sgn), 0.0, 0.0])  # 局所 +Y = 脚の伸びる向き(頭の向き)
        bow, info = u_bow(pitch)
        pl = Plane(origin=tuple((p1 + p2) / 2), x_dir=tuple(w), z_dir=tuple(np.cross(w, yl)))
        out.append((f"{name}_bow", Location(pl) * bow))
        print(f"{name} bow: pitch {pitch:.3f}")
    return out
