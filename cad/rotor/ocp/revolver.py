"""回転子(revolver、2026-12-05〜)。ローターの +Z 側の軸の先(カットした部分)にはめる。組立の座標は rotor.py と同じ。

- ストッパーの位置から決める(2026-12-05): 回転ストッパーゴムの中心(足の中心と同じ円の上)の軸からの距離 STOP_DIST = 10。
  足の中心の距離 FOOT_DIST = STOP_DIST = 10 → 腕の先の円筒の中心の距離 PIN_DIST = FOOT_DIST - PIN_R + FOOT_D / 2 = 9。
  中央の円筒の外径は OD = 11(一度 13 に広げてつないだが大きすぎた。10 → 11 に戻した)。腕の先の円筒(内側の端は軸から 6)とは 0.5 離れるので、
  45° の線に沿った幅 BRIDGE_W = 6(腕の先の円筒の径と同じ)のブリッジでつなぐ(軸から腕の先の円筒の中心まで、同じ Z 範囲)。
- 円筒: Z = Z0 = 58.5〜Z1 = 69、外径 OD = 11(11 → 10 → 13 → 10 → 11)。
- 腕の先の円筒: 中心は 45° の線上 (c, c)、軸からの距離 PIN_DIST = 9(c = 6.364)、半径 PIN_R = 3、同じ Z 範囲。
  (最初は中心 (7.5, 7.5) としたが、指示の間違いで距離 7.5 に訂正、そのあと 9)
- 足: 腕の先の円筒の下(Z の小さい側)へ、φ FOOT_D = 4・長さ FOOT_L = 7(Z 51.5〜58.5)。中心 (f, f) は、いちばん外側が
  腕の先の円筒(φ6)と同じ(軸から 12)になる位置: 軸から 10、f = 7.0711。
- 第 4 の回転子(2026-12-06、revolver(opposite=True)): 足と逆の側(軸をはさんで 225°)にも腕の先の円筒(φ6)とブリッジを足す(足はなし)。
  そちらにベアリングと連絡棒をつなぐと、ローターが逆向きに回る仕組みにでき、レバーを押していないときに Bb(Open Bb)か F(Open F)かを
  切り替えられる。
- 腕の先の円筒は上の面を PIN_RAISE(0.5)高くし(Z 69.5、ボス)、玉はその上に乗る(2026-12-12。第 4 は両方の腕、第 1〜3 も同じ)。
- 中の穴: ローターの軸と同じ形(テーパ R = 3.75 + (47 - Z)·tan 1.73° を Z 69 まで延長、3 面のカットも同じ面)。すき間 0。

    python3 cad/valves/ocp/warm.py run cad/rotor/ocp/revolver.py
表示は第2植込組立・ローター・中ブタ・バルブキャップと一緒。
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import valve2_assy  # noqa: E402,F401  (import パスを整える)

Z0, Z1 = 58.5, 69.0
PIN_RAISE = 0.5  # 腕の先の円筒(ボス)だけを Z1 より上へ伸ばす量(2026-12-12: 連絡棒の面ごと玉を上げ、回転台と外輪+軸を離す。第 4 で決め、第 1〜3 にも)
STOP_DIST = 10.0  # 回転ストッパーゴムの中心(= 足の中心)の軸からの距離(2026-12-05、8.5 → 10)
PIN_R = 3.0  # 腕の先の円筒の半径
BRIDGE_W = 6.0  # 中央の円筒と腕の先の円筒をつなぐブリッジの幅
FOOT_D, FOOT_L = 4.0, 7.0  # 足: 径、長さ(-Z へ)
FOOT_DIST = STOP_DIST  # 足の中心の軸からの距離
PIN_DIST = FOOT_DIST - PIN_R + FOOT_D / 2  # 腕の先の円筒の中心の距離(足の外側を腕の先の円筒にそろえる)= 9
OD = 11.0  # 中央の円筒の外径(11 → 10 → 13 → 10 → 11)
PIN_C = (PIN_DIST / 2**0.5, PIN_DIST / 2**0.5)


def hole():
    """ローターの軸と同じ形の穴(Z0 - 1〜Z1 + 1)。"""
    from build123d import Align, Cone, Pos

    import rotor as R

    a, b = Z0 - 1, Z1 + 1
    cone = Pos(0, 0, a) * Cone(R.shaft_r(a), R.shaft_r(b), b - a, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return cone - R.flats(a - 1, b + 1)


def revolver(opposite=False):
    """opposite: 足と逆の側(225°)にも腕の先の円筒(φ6)とブリッジを足す(足はなし。第 4 用、2026-12-06)。"""
    from build123d import Align, Box, Cylinder, Pos, Rot

    al = (Align.CENTER, Align.CENTER, Align.MIN)
    out = Pos(0, 0, Z0) * Cylinder(OD / 2, Z1 - Z0, align=al)
    for ang, (px, py) in [(45, PIN_C)] + ([(225, (-PIN_C[0], -PIN_C[1]))] if opposite else []):
        out = out + Pos(0, 0, Z0) * Rot(0, 0, ang) * Box(PIN_DIST, BRIDGE_W, Z1 - Z0, align=(Align.MIN, Align.CENTER, Align.MIN))  # ブリッジ
        out = out + Pos(px, py, Z0) * Cylinder(PIN_R, Z1 - Z0 + PIN_RAISE, align=al)
    out = out - hole()
    f = FOOT_DIST / 2**0.5
    out = out + Pos(f, f, Z0) * Cylinder(FOOT_D / 2, FOOT_L, align=(Align.CENTER, Align.CENTER, Align.MAX))  # 足
    return out.solids()[0] if len(out.solids()) == 1 else out


def main():
    from ocp_vscode import Camera

    import inner_cap as IC
    import rotor as R
    import valve_cap as VC
    from claude_cad.viewer import show

    parts = valve2_assy.build()
    r, rv = R.rotor(), revolver()
    case = dict(parts)["valve2_case"]
    x = rv & r
    print(f"revolver: Z {Z0:g}..{Z1:g}, OD {OD:g}; hole = rotor shaft (taper extended to Z {Z1:g}: D {2 * R.shaft_r(Z0):.4f} -> {2 * R.shaft_r(Z1):.4f}, 3 flats); "
          f"solids {len(rv.solids())}, valid {rv.is_valid}, volume {rv.volume:.4f}; distance to the rotor {rv.distance_to(r):.2e}, overlap {x.volume if x is not None else 0:.2e}; "
          f"distance to the case {rv.distance_to(case):.4f}")
    parts += [("rotor", r), ("inner_cap", IC.inner_cap()), ("valve_cap", VC.valve_cap()), ("revolver", rv)]
    col = {"rotor": "#4080d0", "inner_cap": "#60c080", "valve_cap": "#c06080", "revolver": "#a060d0"}
    show(*[s for _, s in parts], names=[n for n, _ in parts],
         colors=[col.get(n, "#c8a040" if n.startswith("valve2_") else "#d8b860") for n, _ in parts], reset_camera=Camera.KEEP)


if __name__ == "__main__":
    main()
