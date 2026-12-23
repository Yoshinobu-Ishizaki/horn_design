"""model_k の第 4 ローター(120° 回転。2026-12-23 ユーザー指示で 90° 回転から変更)。

外形(本体・軸・肉の逃し・軸のカット)は第 1〜3 と同じ(cad/rotor の rotor.py。一度、半径を 2 小さくしたが、同日ユーザー指示で戻した)。
口は 2 階とも 120° 刻み: 30°・150°・270°(−Y)。通路は各階 1 本で、120° 離れた 2 つの口をつなぐ(残りの 1 つはふさがる)。

  階(Z)     | B♭ 管の状態(基本姿勢。ここで作る向き) | F 管の状態(F_ROT = −120° 回す)
  2 階(34) | 270° 吹込管 – 30° 第 3 の B♭             | 270° 吹込管 – 150° F 管のループへ
  1 階(17) | 270° 第 1 の B♭ から – 150° ベル         | 30° 第 3 の F から – 150° ベル

90° 回転では、1 階の第 3 の F(+X)とベル(−X)が向かい合ってつなげず、F 管の状態でベルがふさがった。
通路の芯線は、つなぐ 2 つの口の中心(ローターの外面の上)をまっすぐ結ぶ線(中心からの距離は外面の半径の半分)。口の軸とは両端で 30° ずつ折れる。
断面が広がりすぎないように外面へ寄せた(同日ユーザー指示、折れは許容)。
通路は貫通孔でなく、外面へ開いた溝(2026-12-23 ユーザー指示): φ12 のボールエンドミルを、2 つの口の真ん中の向きに外から当てて芯線に沿って動かした形。
底は R 6 の丸、芯線から外側は高さ 12 のまま外面まで削り取る。溝のふたになるのはケースの内面。
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for p in (ROOT / "cad/valves/ocp", ROOT / "cad/rotor/ocp"):
    if str(p) not in sys.path:
        sys.path.append(str(p))

from shape_cache import part  # noqa: E402

PASS_MID = {34.0: 330.0, 17.0: 210.0}  # 階の Z → 通路がつなぐ 2 つの口の真ん中の向き(口はその ±60°)
PASS_D = 12.0  # ボールエンドミルの径
F_ROT = -120.0  # 基本姿勢(B♭ 管)から F 管の状態への回転(+Z から見て時計回り)
FLAT_ROT = 90.0  # 仮。軸のカットの向き(回転子・レバーが決まったら決める)


def passage(z, mid):
    """階 z の通路の溝(引く形)。mid: 2 つの口の真ん中の向き。"""
    import rotor as R
    from build123d import Align, Box, Cylinder, Pos, Rot

    m = R.bore_r(z) * math.cos(math.radians(60))  # 芯線の、中心からの距離(口の中心は mid から ±60° の外面の上)
    ball = Rot(90, 0, 0) * Cylinder(PASS_D / 2, 40)  # 球の部分の包絡(局所: 芯線が Y、外側が +X)
    side = Box(20, 40, PASS_D, align=(Align.MIN, Align.CENTER, Align.CENTER))  # 軸の円筒の部分
    return Pos(0, 0, z) * Rot(0, 0, mid) * Pos(m, 0, 0) * (ball + side)


@part("k_rotor4")
def rotor4():
    """第 4 ローター(軸が原点、組立の Z。基本姿勢 = B♭ 管の状態)。"""
    import rotor as R
    from build123d import Align, Cone, Cylinder, Pos

    al = (Align.CENTER, Align.CENTER, Align.MIN)
    z2 = R.shaft_end()
    r2a, r2b = R.shaft2_r()

    def ring(od, z):
        return Pos(0, 0, z) * (Cylinder(od / 2, R.RELIEF_DEPTH, align=al) - Cylinder(R.RELIEF_ID / 2, R.RELIEF_DEPTH, align=al))

    body = Pos(0, 0, R.Z0) * Cone(R.bore_r(R.Z0), R.bore_r(R.Z1), R.Z1 - R.Z0, align=al)
    body += Pos(0, 0, R.Z1) * Cone(R.shaft_r(R.Z1), R.shaft_r(z2), z2 - R.Z1, align=al)
    body += Pos(0, 0, R.Z0 - R.SHAFT2_L) * Cone(r2b, r2a, R.SHAFT2_L, align=al)
    body = body - ring(R.RELIEF_OD, R.Z0) - ring(R.RELIEF2_OD, R.Z1 - R.RELIEF_DEPTH) - R.flats(rot=FLAT_ROT)
    for z, mid in PASS_MID.items():
        body = body - passage(z, mid)
    return body.solids()[0] if len(body.solids()) == 1 else body
