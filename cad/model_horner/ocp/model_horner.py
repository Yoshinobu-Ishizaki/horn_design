"""model_horner の総組立(植込組立 + 管体組立 + 総組立のレベルの部品)を OCP Viewer に出す入口。

総組立のレベルの部品:
- 第 1〜3 のレバーホルダ(2026-12-20。cad/lever_holder、置き方は model_a103 と同じ: レバー支持台の孔に合わせる)。第 4 用はまだない。
- 第 1〜3 植込の回転子まわりと、第 1〜3 レバーのベアリング・連絡棒(2026-12-21、第 2・3 は 2026-12-23。levers.py、a103 と同じ作り)。
- 第 1〜3 レバー・指板・鍵管(2026-12-20、第 2・3 は 2026-12-23。cad/lever の lever_assy の置き方、腕の形は cad/lever の lever2.ARM_COMMON_123、model_a103 と共通)。

    uv run python cad/model_horner/ocp/model_horner.py
    uv run python cad/model_horner/ocp/model_horner.py --press    # 第 1〜3 レバーを押し切った姿勢
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))


# 第 1〜3 レバーの腕(cad/lever の lever2 を上書き)。model_a103 の valve_layout.LEVER_ARM の最終の値(2026-12-20 時点)と同じ
LEVER_ARM = {"ARM_SHIFT": 10.0, "ARM_TOP_STRAIGHT": 20.0, "ARM_CTRL7": (7.955, 1.592, (20.021, 39.408), (-11.677, 7.116)), "ARM_ARCS": (11.5, 15.0),
             "ARM_DROP": 60.8188799 + 2.5, "ROOT_SUPPORT": (1.5, 25.0, 1.0), "ROOT_SUPPORT_FILLET": 1.0, "ARM_NARROW": 1.0, "ARM_MID_LINE": 10.0}
# 1番管を +Y へ 4.39 動かした(1番管補助管 R 25)ので、腕が 1番管に当たる。−X から見て「?」を横にした形で 1番管を +Y 側から回り込むよう、
# 腕の付け根の円弧(ARM_ARCS の R1、左回り)を 11.5 → 18 にした(2026-12-20 ユーザー指示「足のデザインを変えて対応」)。作りは a103 と同じ
# 円弧 + 直線 + 円弧で、中間の直線 10(R2 はそれから 13.391)、幅 5(ARM_NARROW)、指板の位置も a103 と同じ。
# R1 は 0.5 刻みで、押していないときから押し切る(11.628°)までのどの角度でも、腕と 1番管の外面の距離が 2 以上になる最小(scratch arcs.py、
# 17.5 で 1.94、18 で 2.52)。支え部と腕の内側の角(R1 のフィレット)は鍵管の軸から 22.5(a103 は 20.8)。
# (一度 7 次ベジェ(ARM_CTRL7、幅は ARM_W 5)にしたが、指板の面と鍵管まわりの面に段差 1 ができ、付け根が鍵管の軸から 31 と遠かったのでやめた)
# 2026-12-20 ユーザー指示「指板支えの下の R1 の場所、あと 3mm ほど軸側に寄せられない?」: 付け根の直線(ARM_STRAIGHT、lever2 は 5)を 1 に、
# R1 18 → 21.5、R2 は中間の直線から決めるのをやめ 10 に(scratch root2.py: 直線 0.5〜2・R1 0.5 刻み・R2 10/12/15 で、1番管との距離 2 以上で
# フィレットが鍵管の軸に最も近い組。直線 2 なら 20.04、1.5 なら 19.66)。フィレットは鍵管の軸から 22.44 → 19.31
LEVER_ARM.update({"ARM_ARCS": (21.5, 10.0), "ARM_MID_LINE": None, "ARM_STRAIGHT": 1.0})
# 2026-12-20 ユーザー指示「+Z 側の直線と円弧の繋がりが急すぎる。ベアリング受けにつながる直線を短くして急に曲がらないように。−Y 側の ? 上のカーブの
# K2 を極力小さく」: 先端の直線(ARM_TOP_STRAIGHT)20 → 2、R1 21.5 → 22、R2 10 → 40(scratch top.py: 直線 0〜20・R1 0.5 刻み・R2 2 刻みで、
# 1番管との距離 2 以上、付け根の直線から先端までの上の輪郭の K2 が小さい組。K2 3.499 → 2.497。最小は直線 0・R2 50 の 2.467、直線を残すと 2 の
# R2 44 で 2.495 だが R2 は 40 に丸めた)。中間の直線 22.5、R2 の円弧 17°。フィレットは鍵管の軸から 19.3 のまま
LEVER_ARM.update({"ARM_ARCS": (22.0, 40.0), "ARM_TOP_STRAIGHT": 2.0})
# 2026-12-20 ユーザー指示: 同じ腕を a103 に置くと第 3 レバーが F 管 1 と重なるので、先端から直線で下ろし、付け根の直線までの間を 1 本のスプラインに
# (cad/lever の lever2.ARM_COMMON_123、model_a103 と共通)。ARM_BUMP(足を −Y へずらす山)は「ぐにゃぐにゃすぎる」で使わない
sys.path.insert(0, str(ROOT / "cad/lever/ocp"))
import lever2 as _LV2  # noqa: E402

LEVER_ARM = dict(_LV2.ARM_COMMON_123)
# 指板の長さ(cad/lever の finger_plate.PLATE_L 50)を 2 短く(2026-12-20 ユーザー指示「y 方向への長さが長い。2mm 短く」)
FINGER_PLATE_L = 48.0
LEVERS = ("lever1", "lever2", "lever3")  # 置くレバー(lever_assy.LEVERS の名前)
# 押し切ったときのレバーの回転(鍵管の軸まわり、度。+ で指板が +Z へ)。model_a103 の四節リンクで求めた値(2026-12-20、scratch press.py):
# 回転子の玉 A(足の上のボス、REVOLVER123_EXTRA 2.5 込み)が植込の軸まわりに 90° 回ってストッパーに当たるまで、レバーの玉 B は鍵管の軸
# (y 49.3、z 4.5)まわりに回り、A–B 60.455 は一定。第 1〜3 とも同じ: 回転子 45° で 5.914°、90° で 11.628°。
# model202611 は 90° で 12.141°(支持台の板 9、回転子は 2.5 低い)。horner の植込 1〜3・支持台・レバーの形は a103 と同じなので a103 の値を使う。
# 回転子と連絡棒はまだないので、レバーだけを回す
LEVER123_PRESS = 11.628


def lever_parts(hloc):
    """[(名前, 形)]: LEVERS のレバー・指板・鍵管(lever_assy.parts と同じ置き方)。"""
    sys.path.insert(0, str(ROOT / "cad/lever/ocp"))
    import finger_plate as F
    import key_tube as K
    import lever2 as L
    import lever_assy as LA

    for k, v in LEVER_ARM.items():
        setattr(L, k, v)
    F.PLATE_L = FINGER_PLATE_L
    out = []
    for name in LEVERS:
        slot, _, h, side = LA.LEVERS[name]
        loc = LA.lever_location(hloc, slot)
        out += [(name, loc * L.lever2(L.BOSS_H if h is None else h, side)), (f"{name}_finger_plate", loc * F.finger_plate()),
                (f"{name}_key_tube", loc * K.key_tube())]
    return out


def press(shape, hloc, deg=LEVER123_PRESS):
    """shape を鍵管の軸(組立の X に平行、レバーホルダの孔の軸)まわりに deg 回す。"""
    import lever_assy as LA
    from build123d import Axis, Location

    piv = (LA.lever_location(hloc, 3) * Location((0, 0, 0))).position
    return shape.rotate(Axis((0.0, piv.Y, piv.Z), (1.0, 0.0, 0.0)), deg)


def build(pressed: bool = False, pressed4: float = 0.0, opposite4: bool = False):
    import body_layout as BL
    import valve_layout as VL

    sys.path.insert(0, str(ROOT / "cad/lever_holder/ocp"))
    import lever_holder as LH

    parts, names = BL.build()
    hloc = VL.lever_holder_location()
    parts.append(hloc * LH.lever_holder())
    names.append("lever_holder")
    for n, sh in lever_parts(hloc):
        parts.append(press(sh, hloc) if pressed else sh)
        names.append(n)
    import levers as LVS  # 第 1 植込の回転子まわり、第 1 レバーのベアリング・連絡棒(2026-12-21。押した姿勢は未対応)

    for n, sh in LVS.parts():
        parts.append(sh)
        names.append(n)
    # 第 4 レバーの芯線の曲線(horner_lever4、2026-12-21)は表示の計算から外した(2026-12-22 ユーザー指示「レバーの曲線を計算から切り離す」)。
    # ホルダ・第 4 の向きを変えるたびに曲線を解き直して 5〜8 分かかるため。曲線は第 4 の Z 反転に合わせて作り直す(TODO.md)。
    import horner_lever4 as HL4  # 代わりに、ホルダの溝の高さから親指板へ L 字に下がる芯線(2026-12-22、計算は軽い)

    for n, sh in HL4.l_parts() + HL4.l_solids():  # 芯線と、鍵管・φ4 の丸棒(2026-12-22)
        parts.append(sh)
        names.append(n)
    if pressed4 or opposite4:  # 第 4 レバーを、ローターが pressed4 度回るまで押した姿勢。opposite4: 連絡棒を回転子の反対側の腕につなぐ(ローターは逆回り)
        moved = LVS.lever4_pressed(list(zip(names, parts)), pressed4, opposite4)
        names, parts = [n for n, _ in moved], [sh for _, sh in moved]
    return parts, names


def main():
    from ocp_vscode import Camera

    from claude_cad.viewer import show

    p4 = next((a for a in sys.argv[1:] if a.startswith("--press4")), None)  # --press4(押し切り 90°)か --press4=45 など
    parts, names = build(pressed="--press" in sys.argv, pressed4=0.0 if p4 is None else float(p4.partition("=")[2] or 90.0), opposite4="--opp4" in sys.argv)
    show(*parts, names=names, reset_camera=Camera.KEEP)


if __name__ == "__main__":  # モジュール名をそろえる(__main__ のままだと shape_cache の依存の名前が変わる。speedup.md の 1)
    import model_horner

    model_horner.main()
