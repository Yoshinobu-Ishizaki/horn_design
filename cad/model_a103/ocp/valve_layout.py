"""model_a103 の植込の並び: 第 1〜3(model202611 と同じ植込のユニット、cad/valves)と、第 4(valve4.py の 1 階層・6 本のバルブ)。

ワールドの座標は model202611 の植込組立(cad/valves/ocp/valve_row.py)と同じ: 第 3 / 第 2 / 第 1 が x = -35 / 0 / +35、軸は Z、
ケースの開口(蓋)の側が Z = 0 の面、枝管の階は F 管が Z 17・B♭ 管が Z 34。抜差は -Y 側へ伸びる。

第 4 の置き方(2026-12-13、Woodhead Horns の写真で蓋の側から見た並びを、植込の間隔 = 35 として読んだ):
- 位置: 第 1 の先(+X)へ V4_ALONG = 30(間隔の約 0.85 倍)、抜差と反対の側(+Y)へ V4_SIDE = 35(約 1.0 倍)。
- 蓋は第 1〜3 と反対の側(+Z、第 1〜3 のフランジ・レバーの側)。103 は第 4 の Z の向きが第 1〜3 と逆(2026-12-13 ユーザー指示。
  レバー側から撮った写真に第 4 の大きな円板が写っているのと合う)。valve4 の座標の +Z がそのままワールドの +Z。
- 口の平面は Z = V4_Z = 42.5(第 1〜3 の B♭ 管の階 Z 34 より上、階の間隔 17 の半分だけ上。試し。2026-12-13 ユーザー指示)。
  (一時、蓋を -Z に向けて口の平面を Z 14、そのあと F 管と B♭ 管の階の真ん中 Z 25.5 にしていた)
- 向き: valve4 の座標を Z 軸まわりに V4_ROT 回す。valve4 の角度 θ の口は、ワールドで V4_ROT + θ。
  口の 1 組が X 軸を向き、B♭ 入口が -X(第 3 の B♭ 側へ)を向く(ユーザー指示)。

    uv run python cad/model_a103/ocp/valve_layout.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "cad/valves/ocp"))

import valve4 as V4  # noqa: E402

PITCH = 35.0
V1_X = PITCH
V4_ALONG, V4_SIDE = 30.0, 35.0
V4_X, V4_Y = V1_X + V4_ALONG, V4_SIDE
V4_Z = 34.0 + 17.0 / 2  # 口の平面のワールドの Z(25.5 → 42.5、2026-12-13 ユーザー指示: 第 1〜3 の B♭ 管の階 34 より上。試しに階の間隔 17 の半分だけ上)
TOWARD_V1 = math.degrees(math.atan2(0.0 - V4_Y, V1_X - V4_X))  # 第 4 から第 1 の軸へ向かう向き
# 口の 1 組(向かい合う 2 つ)が X 軸を向き、吹込管から入って B♭ 管へ抜ける口(B♭ 入口)が -X を向いて第 3 の B♭ 側に入る(2026-12-13 ユーザー指示)。
# → V4_ROT = 180 − 30 = 150。X 軸を向く組は B♭ 入口(180°)と B♭ 出口(0°)。
V4_ROT = 180.0 - V4.PORTS["bb_in"]


def v4_transform():
    from build123d import Pos, Rot

    return Pos(V4_X, V4_Y, V4_Z) * Rot(0, 0, V4_ROT)


def port_world_angles() -> dict[str, float]:
    return {n: (V4_ROT + a) % 360.0 for n, a in V4.PORTS.items()}


# 左側(-X)の枝管を、F・B♭ のどちらの階も +Y へ曲げる植込(2026-12-13 ユーザー指示: 第 3 の左側の枝管は +Y 側に出る)。
# model202611 では -X へ曲がる。ユニットは反転して置く(x → -x)ので、ワールドの左側はケースの座標の 45° の枝管。
# 曲げる向きを逆(時計回り → 反時計回り)にすると、2 本目はケースの座標の +Y(反転しても +Y)を向く。
LEFT_TO_PLUS_Y = {"valve3"}


def left_knuckle_plus_y(x0: float, knuckle_name: str):
    from build123d import Pos, Rot

    import valve_row as VR
    from valve_assy import place_knuckle
    from valve_case import SPACING, Z_LOW

    lv = int(knuckle_name.split("_L")[1].split("_")[0])
    z = Z_LOW + (lv - 1) * SPACING
    return Pos(x0, 0, VR.Z_TOP) * Rot(0, 180, 0) * place_knuckle(45.0, +1, z)


def build(rot_pos: float = 0.0):
    import valve_row as VR  # model202611 の植込の並び(cad/valves)

    parts = []
    for name in ("valve3", "valve2", "valve1"):
        case, ks, names = VR.place_unit(VR.VALVES[name], mirror_stopper=name in VR.MIRROR_STOPPER)
        parts.append((f"{name}_case", case))
        if name in LEFT_TO_PLUS_Y:
            ks = [left_knuckle_plus_y(VR.VALVES[name], n) if n.endswith("_45") else k for n, k in zip(names, ks)]
        parts += [(f"{name}_{n}", k) for n, k in zip(names, ks)]
    T = v4_transform()
    c, _ = V4.case()
    parts += [("valve4_case", T * c), ("valve4_rotor", T * V4.rotor(rot_pos)), ("valve4_cap", T * V4.cap())]
    parts += [(f"valve4_port_{n}", T * s) for n, s in V4.stubs().items()]
    return parts


def main():
    from ocp_vscode import Camera

    from claude_cad.viewer import show

    parts = build()
    v1 = dict(parts)["valve1_case"]
    v4 = dict(parts)["valve4_case"]
    print(f"valve 4 at ({V4_X:g}, {V4_Y:g}), ports plane Z {V4_Z:g}, rot {V4_ROT:.3f}; valve 1 to valve 4 axis distance {math.hypot(V4_X - V1_X, V4_Y):.3f}, "
          f"case-to-case gap {v1.distance_to(v4):.3f}")
    print("port directions (world, deg from +X):", {n: round(a, 1) for n, a in port_world_angles().items()})
    col = ["#c8a040" if n.endswith("_case") else "#4080d0" if n.endswith("rotor") else "#c0c0c8" if n.endswith("cap") else "#d8b860" for n, _ in parts]
    show(*[s for _, s in parts], names=[n for n, _ in parts], colors=col, reset_camera=Camera.KEEP)


if __name__ == "__main__":
    main()
