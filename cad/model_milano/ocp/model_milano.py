"""model_milano の組立を出す入口。

- 第 1〜3 植込(x = +35 / 0 / −35)と抜差: model202611(Dahlia)のまま。枝管だけ、外側もすべて ±X を向く 45° の枝管にする。
- 切替の単弁(wing_valve): 右翼 x = +70、左翼 x = −70。第 1〜3 と同じ間隔 35 で、B♭ の階の枝管が第 1・第 3 と突き合う。
- ベル: bell03。Dahlia と同じ姿勢(Z まわり 15°、曲げの内側の円の中心 (5, −60, 48)、傾き bell_place.TILT_DEG)。

    uv run python cad/model_milano/ocp/model_milano.py [--f]     # --f: 切替を F 管の状態に
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (ROOT / "src", ROOT / "cad/valves/ocp", ROOT / "cad/bell03/tools", ROOT / "cad/bell03/ocp", ROOT / "cad/tubes/ocp", ROOT / "cad/bows/ocp", HERE):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from shape_cache import cached, part  # noqa: E402

WING_X = {"right": 70.0, "left": -70.0}
WING_NAME = {"right": "valve4a", "left": "valve4b"}  # 4a: 吹込管の側、4b: ベルの側
BELL_CENTER = (5.0, -60.0, 48.0)


@part("milano_valves123")
def valves123():
    """{名前: 形}: 第 1〜3 のケースと枝管(枝管はすべて 45°)。"""
    import bore_cut
    from valve_row import MIRROR_STOPPER, VALVES, place_unit

    out = {}
    for v in ("valve1", "valve2", "valve3"):
        case, ks, names = place_unit(VALVES[v], True, v in MIRROR_STOPPER)
        out[f"{v}_case"] = case
        out |= {f"{v}_{n}": k for n, k in zip(names, bore_cut.cut(ks, VALVES[v]))}
    return out


def wings(f=False):
    """{名前: 形}: 両翼の単弁。"""
    import wing_valve as W
    from build123d import Pos

    out = {}
    for side, x in WING_X.items():
        n = WING_NAME[side]
        out |= {f"{n}_case": Pos(x, 0, 0) * W.case(side), f"{n}_rotor": Pos(x, 0, 0) * W.rotor(side, f)}
        out |= {f"{n}_knuckle_{p}": Pos(x, 0, 0) * k for p, k in W.knuckles(side).items()}
    return out


def slides():
    """{名前: 形}: 第 1〜3 の B♭・F の抜差(Dahlia の共通部品。頭管は仮)。"""
    import all_slides

    return {f"{t}_{k}": s for t, p in all_slides.collect().items() for k, s in p.items()}


def bell():
    import bell_place as BP

    x, b, c = BELL_CENTER
    _, _, M, _ = BP.placed_manual(b, c, x)
    M, _, _ = BP.tilt_about_top_tangent(M, BP.TILT_DEG)
    info = cached("bell03_walls", BP.WALL, ROOT / "cad/bell03/ocp/bell03_surface.py", BP.build_bell)
    return {"bell03_bell_wall": BP.apply(info["bell"], M)}


def build(f=False):
    return valves123() | wings(f) | slides() | bell()


def main():
    from ocp_vscode import Camera

    from claude_cad.viewer import show

    items = build("--f" in sys.argv)
    show(*items.values(), names=list(items), reset_camera=Camera.KEEP)


if __name__ == "__main__":  # モジュール名をそろえる(shape_cache の依存の名前が変わらないように)
    import model_milano

    model_milano.main()
