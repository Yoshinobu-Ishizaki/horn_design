"""model_a103 の主管抜差・F 管抜差の中管(暫定の位置、2026-12-13 ユーザー指示: Web の 103 の写真を参考に)。

写真(高岡の楽器店の 103、レバー側から。楽器は 90° 回っていて、写真の上が +X、左が +Y。植込の間隔 115 px = 35 mm、3.3 px/mm。
第 4 は第 1 から (26, 38) と読め、モデルの (30, 38) と合う)で、X 方向に長く伸びる抜差 2 組を、第 2 の軸を原点に読んだ:
- 主管抜差: 脚 y ≈ +11・−29、管 x 67〜118、頭は +X 側(x ≈ 139)。y は 2 本とも −10 して 0.5・−39.5(2026-12-13 ユーザー指示)。
  主管補助管(第 4 の 5 番から)は y 0.5 の中管の −X 側の端につなぐ。
- F 管抜差: 脚 y ≈ −68・−130、管 x −15〜55、頭は −X 側(x ≈ −45)。
  (最初は逆に読んでいた: 脚 +11 が 6 番に近いので F、5 番の先なので主管と。ユーザーの指摘で入れ替えた)
中管は主管頭平面(bow_plane.py、z = A·y + B)の上に X 方向に置く。y は 0.5 単位、長さは暫定 INNER_LEN、頭の側の端を写真の管の端にそろえる。
写真はスクラッチパッドだけ(リポジトリに入れない)。

    uv run python cad/model_a103/ocp/valve_layout.py   # 全体と一緒に表示
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))

INNER_LEN = 40.0  # 中管の長さ(暫定)
# 名前 → (脚の y の組、頭の側の端の x、頭の向き +1 = +X / −1 = −X)
SLIDES = {
    "main_slide": ((-10.0, -50.0), 118.0, +1),  # 写真の y 10.5・−29.5 を 2 本とも −10 → 0.5・−39.5 → 上の中管を y −10 に(ピッチ 40 のまま、2026-12-13 ユーザー指示)
    "f_slide": ((-72.0, -122.0), -15.0, -1),  # 写真の −68・−130 → 1 本目を −72(F 管 2 が中管より −Y へ出ないで U 字を保つ)、ピッチ 50(2026-12-13 ユーザー指示)
}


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
            pl = Plane(origin=(x_head - sgn * INNER_LEN, y, z), z_dir=(sgn, 0.0, 0.0))
            out.append((f"{name}_inner_tube_{i}", pl * inner_tube(INNER_LEN)))
    return out
