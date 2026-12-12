"""ローターまわりの部品(ローター・中ブタ・バルブキャップ・回転子・ストッパーゴム 2 つ・ストッパー)を、植込ごとに置く(2026-12-05)。

部品は第 2 植込(組立の x = 0)の座標で作ってあるので、植込の中心 x0 へ平行移動する(第 2・3 は同じ向き。第 1 は回転子・ストッパーを
YZ 平面に対して反転、2026-12-06)。
全体モデル(main_slide_fit の hook)で第 1〜3 に置く。第 4 はまだ。
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import valve2_assy  # noqa: E402,F401  (import パスを整える)

VALVES = ["valve1", "valve2", "valve3", "valve4"]
ROTATED = {"valve4"}  # ローターまわりの部品を -90° 回す植込
MIRRORED = {"valve1"}  # 回転子(足)・ストッパー・ストッパーゴムを、植込の軸を通る YZ 平面に対して反転する植込(2026-12-06)
COLORS = {"rotor": "#4080d0", "inner_cap": "#60c080", "valve_cap": "#c06080", "revolver": "#a060d0",
          "stopper_rubber_1": "#303030", "stopper_rubber_2": "#303030", "stopper": "#e0e0e0"}


def base_parts():
    """[(名前, 形)]: 第 2 植込の座標の部品。キャッシュはこのフォルダのソースで引く。"""
    from shape_cache import cached

    def build():
        import inner_cap as IC
        import revolver as RV
        import rotor as R
        import stopper as ST
        import stopper_rubber as SR
        import valve_cap as VC

        return [("rotor", R.rotor()), ("inner_cap", IC.inner_cap()), ("valve_cap", VC.valve_cap()), ("revolver", RV.revolver())] + SR.stopper_rubbers() + [("stopper", ST.stopper())]

    return cached("rotor_parts", "v1", Path(__file__), build)


def base_parts_v4():
    """第 4 の部品(第 2 植込の座標、x = 0)。ローターは FLAT_ROT_V4、回転子は足と逆の側にも腕の先の円筒を足して -90° 回す。ほかは第 1〜3 と同じ。"""
    from shape_cache import cached

    def build():
        from build123d import Rot

        import rotor as R

        rot = Rot(0, 0, R.FLAT_ROT_V4)
        out = []
        for n, s in base_parts():
            if n == "rotor":
                s = R.rotor(R.FLAT_ROT_V4)
            elif n == "revolver":
                import revolver as RV

                s = rot * RV.revolver(opposite=True)  # 足と逆の側にも腕の先の円筒(2026-12-06)
            out.append((n, s))
        return out

    return cached("rotor_parts_v4", "v2", Path(__file__), build)


def base_parts_mirrored():
    """回転子・ストッパー・ストッパーゴムを YZ 平面に対して反転した部品(第 2 植込の座標、x = 0)。回転子の穴(軸のカットの形)を反転すると
    軸のカットを +90° 回した形になるので、ローターは軸のカットを +90° 回す(丸い部分が左上 (-1, 1) に残る)。中ブタ・バルブキャップはそのまま。"""
    from shape_cache import cached

    def build():
        from build123d import Plane

        import rotor as R

        out = []
        for n, s in base_parts():
            if n == "rotor":
                s = R.rotor(FLAT_ROT_MIRRORED)
            elif n in ("revolver", "stopper", "stopper_rubber_1", "stopper_rubber_2"):
                s = s.mirror(Plane.YZ)
            out.append((n, s))
        return out

    return cached("rotor_parts_mirrored", "v1", Path(__file__), build)


FLAT_ROT_MIRRORED = 90.0  # 反転した植込のローターの軸のカットの回転(YZ 平面に対する反転 = +90° 回転)


def parts(valves=VALVES):
    """[(名前, 形, 色)]: 植込ごとに平行移動した部品(名前は <植込>_<部品>)。"""
    from build123d import Pos

    import valve_row as VR

    out = []
    for v in valves:
        x0 = VR.VALVES[v]
        base = base_parts_v4() if v in ROTATED else base_parts_mirrored() if v in MIRRORED else base_parts()
        out += [(f"{v}_{n}", Pos(x0, 0, 0) * s, COLORS.get(n, "#cccccc")) for n, s in base]
    return out
