"""model_milano の組立を出す入口。

- 第 1〜3 植込(x = +35 / 0 / −35)と抜差: model202611(Dahlia)のまま。枝管だけ、外側もすべて ±X を向く 45° の枝管にする。
- 切替の単弁(wing_valve): V4 は (55, 35)。左下の枝管(−Y 向き)が、第 1 の B♭ の階の右上の枝管(+Y 向き、出口 (45, 17.5))と一直線に突き合う位置。V5 は X = 0 に対して V4 と左右対称で、第 3 の左上と突き合う。
- ベル: bell03。Z まわり 15° と傾き(bell_place.TILT_DEG)は Dahlia と同じ。曲げの内側の円の中心は (5, −50, 48) で、Dahlia より Y が +10(model_k と同じ)。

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

WING_XY = {"valve4": (55.0, 35.0), "valve5": (-55.0, 35.0)}  # 枝管の出口は軸から (10, 17.5): x = 35 + 10 + 10、y = 17.5 + 17.5
BELL_CENTER = (5.0, -50.0, 48.0)  # 曲げの内側の円の中心。Y は Dahlia の −60 から +10(model_k と同じ)


@part("milano_valves123")
def valves123():
    """{名前: 形}: 第 1〜3 のケースと枝管(枝管は 45°。B♭ の階の、第 1 の右上と第 3 の左上だけ、V4・V5 へ向けて +Y 向き)。"""
    import bore_cut
    from build123d import Plane, Pos, Rot
    from knuckle import knuckle
    from valve_row import MIRROR_STOPPER, VALVES, place_unit

    out = {}
    for v in ("valve1", "valve2", "valve3"):
        case, ks, names = place_unit(VALVES[v], True, v in MIRROR_STOPPER)
        out[f"{v}_case"] = case
        out |= {f"{v}_{n}": k for n, k in zip(names, bore_cut.cut(ks, VALVES[v]))}
    # B♭ の階の両端(消す名前の角度は、反転する前のケースのもの)
    for v, old, a, k in (("valve1", "L1_135", 45.0, knuckle(45.0)), ("valve3", "L1_45", 135.0, knuckle(45.0).mirror(Plane.XZ))):
        del out[f"{v}_knuckle_{old}"]
        out[f"{v}_knuckle_F2_{a:.0f}_plusy"] = bore_cut.cut([Pos(VALVES[v], 0, 34.0) * Rot(0, 0, a) * k], VALVES[v])[0]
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
