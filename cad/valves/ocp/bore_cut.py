"""植込のケースの内径(テーパ面)へ飛び出した枝管・まっすぐな管を、内径のテーパ面で切り取る(2026-12-05)。

内径のテーパ面: ケースの座標で上端 R 11(z = 47)から R 9.565(z = -0.5)、テーパ 1.73°(valve_case)。組立ではケースを反転して
置く(valve_row: (x, y, z) → (X0 - x, y, 47 - z))ので、組立の Z = 0 で R 11、Z = 47.5 で R 9.565、軸は (X0, 0)。
この面の内側の円錐台(軸方向は両端を MARGIN 延ばし、半径は同じテーパで延長)を引く。
"""

from __future__ import annotations

import math

MARGIN = 1.0


def bore_cone(x0, margin=MARGIN):
    """組立の座標の、植込(中心 x = x0)の内径のテーパ面の内側(円錐台)。"""
    from build123d import Align, Cone, Pos

    import valve_case as VC

    z_top = 47.0  # valve_row.Z_TOP(ケースの上端を組立の Z = 0 に置く)
    tan = math.tan(math.radians(VC.TAPER_DEG))
    z0, z1 = z_top - VC.Z_TOP, z_top - VC.Z_BORE_END  # 0, 47.5
    r0, r1 = VC.R_TOP_IN + margin * tan, VC.R_BORE_END - margin * tan
    return Pos(x0, 0, z0 - margin) * Cone(r0, r1, z1 - z0 + 2 * margin, align=(Align.CENTER, Align.CENTER, Align.MIN))


def cut(shapes, x0):
    """形の並びから、植込 x0 の内径の内側を引く(1 つのソリッドになればソリッドで返す)。"""
    cone = bore_cone(x0)
    out = []
    for k in shapes:
        c = k - cone
        out.append(c.solids()[0] if len(c.solids()) == 1 else c)
    return out
