"""第 4 レバー(2026-12-06)。z = 34 の面(第 4 レバーホルダの溝の中央)で芯線を作図する。

- 芯線の最初の円弧: 半径 ARC_R = 12。鍵管(外径 lever2.HOLE_D = 5、軸は第 4 レバーホルダの R4 の中心、Z 向き)の表面に外から接し、
  中心は鍵管の軸から右上(+X から 30°)に 12 + 2.5 = 14.5 の位置。角度は中心から見て +X を 0° とし、165° から 260° まで(反時計回り)。
  鍵管の表面に接する点は 210° の点。
- 直線(2026-12-06): 円弧の 165° の端から、円弧の接線の向き(円弧から離れる側)に長さ LINE_L = 15。
- 直線 2(2026-12-06): 円弧の 260° の端から、接線の向き(円弧から離れる側)に長さ LINE2_L = 5。
  芯線の向きは直線の先 → 165° の端 → 円弧 → 260° の端 → 直線 2 の先。

    表示はレバー周りの表示(cad/lever_bearing/ocp/bearing_on_valve2.py)。
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

ARC_R = 12.0
ARC_DIR_DEG = 30.0  # 鍵管の軸から円弧の中心への向き(右上。45 → 30 2026-12-06)
ARC_FROM, ARC_TO = 165.0, 260.0  # 170 → 165、270 → 260(2026-12-06)
LINE_L = 15.0  # 165° の端からの接線の直線(20 → 15 2026-12-06)
LINE2_L = 5.0  # 260° の端からの接線の直線(10 → 5 2026-12-06)


def arc_centre(pivot):
    """pivot: 鍵管の軸上の z = 34 の点。"""
    import lever2 as L

    d = ARC_R + L.HOLE_D / 2
    a = math.radians(ARC_DIR_DEG)
    return (pivot[0] + d * math.cos(a), pivot[1] + d * math.sin(a), pivot[2])


def centerline(pivot):
    """第 4 レバーの芯線: 直線(165° の端の接線、長さ LINE_L)+ 円弧(165°〜260°)+ 直線 2(260° の端の接線、長さ LINE2_L)。"""
    from build123d import CenterArc, Line, Plane, Wire

    c = arc_centre(pivot)
    arc = CenterArc((c[0], c[1]), ARC_R, ARC_FROM, ARC_TO - ARC_FROM)
    a = math.radians(ARC_FROM)
    p0 = (c[0] + ARC_R * math.cos(a), c[1] + ARC_R * math.sin(a))
    u = (math.sin(a), -math.cos(a))  # 反時計回りの円弧の接線 (-sin, cos) の逆(円弧から離れる向き)
    line = Line((p0[0] + LINE_L * u[0], p0[1] + LINE_L * u[1]), p0)
    b = math.radians(ARC_TO)
    p1 = (c[0] + ARC_R * math.cos(b), c[1] + ARC_R * math.sin(b))
    v = (-math.sin(b), math.cos(b))  # 反時計回りの円弧の接線(円弧から離れる向き)
    line2 = Line(p1, (p1[0] + LINE2_L * v[0], p1[1] + LINE2_L * v[1]))
    return Plane.XY.offset(c[2]).location * Wire([line, arc, line2])
