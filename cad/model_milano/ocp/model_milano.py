"""model_milano の組立を出す入口。

- 第 1〜3 植込(x = +35 / 0 / −35)と抜差: model202611(Dahlia)のまま。枝管だけ、外側もすべて ±X を向く 45° の枝管にする。
- 切替の単弁(wing_valve): V4 は第 1 から斜め 45°(右上)に V14 = 35 離して置き、B♭ の階のまっすぐな管どうしを突き合わせる。V5(左)は未定。
- ベル: bell03。Dahlia と同じ姿勢(Z まわり 15°、曲げの内側の円の中心 (5, −60, 48)、傾き bell_place.TILT_DEG)。

    uv run python cad/model_milano/ocp/model_milano.py [--f]     # --f: 切替を F 管の状態に
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (ROOT / "src", ROOT / "cad/valves/ocp", ROOT / "cad/bell03/tools", ROOT / "cad/bell03/ocp", ROOT / "cad/tubes/ocp", ROOT / "cad/bows/ocp", HERE):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from shape_cache import cached, part  # noqa: E402

V14 = 35.0  # 第 1 と V4 の軸の間隔。まっすぐな管の端面は軸から 17.5
WING_XY = {"valve4": (35.0 + V14 * math.sqrt(0.5), V14 * math.sqrt(0.5))}  # (59.749, 24.749)
BELL_CENTER = (5.0, -60.0, 48.0)


@part("milano_valves123")
def valves123():
    """{名前: 形}: 第 1〜3 のケースと枝管(枝管は 45°。第 1 の B♭ の階の右上だけ、V4 へ向かうまっすぐな管)。"""
    import bore_cut
    from build123d import Pos, Rot
    from knuckle import straight_tube
    from valve_row import MIRROR_STOPPER, VALVES, place_unit

    out = {}
    for v in ("valve1", "valve2", "valve3"):
        case, ks, names = place_unit(VALVES[v], True, v in MIRROR_STOPPER)
        out[f"{v}_case"] = case
        out |= {f"{v}_{n}": k for n, k in zip(names, bore_cut.cut(ks, VALVES[v]))}
    del out["valve1_knuckle_L1_135"]  # B♭ の階の右上(名前の角度は反転する前のケースのもの)
    out["valve1_tube_F2_45"] = bore_cut.cut([Pos(VALVES["valve1"], 0, 34.0) * Rot(0, 0, 45.0) * straight_tube()], VALVES["valve1"])[0]
    return out


def wings(f=False):
    """{名前: 形}: 切替の単弁。"""
    import wing_valve as W
    from build123d import Pos

    out = {}
    for v, (x, y) in WING_XY.items():
        at = Pos(x, y, 0)
        out |= {f"{v}_case": at * W.case(v), f"{v}_rotor": at * W.rotor(v, f)}
        out |= {f"{v}_knuckle_{p}": at * k for p, k in W.knuckles(v).items()}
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
