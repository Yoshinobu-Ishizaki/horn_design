"""model_milano の組立を出す入口。

- 第 1〜3 植込(x = +35 / 0 / −35)と抜差: model202611(Dahlia)のまま。枝管だけ、外側もすべて ±X を向く 45° の枝管にする。
- 切替の単弁(wing_valve): V4 は (55, 35)。左下の枝管(−Y 向き)が、第 1 の B♭ の階の右上の枝管(+Y 向き、出口 (45, 17.5))と一直線に突き合う位置。V5 は X = 0 に対して V4 と左右対称で、第 3 の左上と突き合う。
- ベル: bell03。Z まわり 15° と傾き(bell_place.TILT_DEG)は Dahlia と同じ。曲げの内側の円の中心は (5, −50, 48) で、Dahlia より Y が +10(model_k と同じ)。

    uv run python cad/model_milano/ocp/model_milano.py [--f]     # --f: 切替を F 管の状態に
"""

from __future__ import annotations

import re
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
        out |= {f"{v}_{n}": at * c for n, c in W.caps(v).items()}
        out |= {f"{v}_knuckle_{p}": at * k for p, k in W.knuckles(v).items()}
    return out


PULL3 = 10.0  # 第 3 抜差(B♭・F)を抜いておく量。組立の最後に、動く側だけを −Y へずらす(2026-12-27 ユーザー指示。0 = 奥まで差し込んだ姿)
PULLED = re.compile(r"(Bb3|F3)_(?!outer|dummy)|brace_(bb3|f3)_(ferrules|bow)_")  # 第 3 抜差と一緒に動く部品: 中管・桂・頭管と、桂の間・頭管の中の支柱
BB3_INNER_SHORT = 10.0  # B♭ 第 3 の中管を短くする量。その長さのムダ管を外管の奥に入れる(model_k と同じ)


@part("milano_bb3_slide")
def bb3_slide():
    """{名前: 形}: B♭ 第 3 抜差(model_k の写し)。奥まで差し込んだ位置。頭管は b3bow_slide。"""
    import bb_slide as S
    import b3bow_slide
    import valve3_bb3_slide as B3
    from build123d import Pos, Rot
    from inner_tube import inner_tube

    parts, info = B3.build()[:2]
    y = b3bow_slide.Y_JOINT
    out = {n: sh if n.startswith("outer") else Pos(0, y - info["y_b"], 0) * sh for n, sh in parts.items() if n != "bow" and not n.startswith("inner")}
    for n, x in (("L", -35 - S.PITCH / 2), ("R", -35 + S.PITCH / 2)):
        out[f"inner_tube_{n}"] = Pos(x, y, S.Z_B) * Rot(-90, 0, 0) * inner_tube(B3.L_TUBE - BB3_INNER_SHORT)
        out[f"dummy_tube_{n}"] = Pos(x, S.Y_STUB - BB3_INNER_SHORT, S.Z_B) * Rot(-90, 0, 0) * inner_tube(BB3_INNER_SHORT)
    return {**out, "bow": b3bow_slide.bow()}


@part("milano_f3_slide")
def f3_slide():
    """{名前: 形}: F 第 3 抜差(model_k の写し)。奥まで差し込んだ位置。頭管は f3bow_slide。"""
    import f3bow_slide
    import valve3_f3_slide as F3
    from build123d import Pos

    parts, _, cfg = F3.build()
    out = {n: sh if n.startswith("outer") else Pos(0, cfg["d"], 0) * sh for n, sh in parts.items() if n != "bow"}
    return {**out, "bow": f3bow_slide.bow()}


def slides():
    """{名前: 形}: 第 1〜3 の B♭・F の抜差。第 1・第 2 は Dahlia の共通部品、第 3 は model_k の形。"""
    import all_slides

    groups = all_slides.collect() | {"Bb3": bb3_slide(), "F3": f3_slide()}
    return {f"{t}_{k}": s for t, p in groups.items() for k, s in p.items()}


def bell_matrix():
    """ベルの、設計の座標 → ワールドの 4×4 行列(list)。"""
    import bell_place as BP

    x, b, c = BELL_CENTER
    m, _, _ = BP.tilt_about_top_tangent(BP.placed_manual(b, c, x)[2], BP.TILT_DEG)
    return m.tolist()


def bell():
    import bell_place as BP
    import numpy as np

    info = cached("bell03_walls", BP.WALL, ROOT / "cad/bell03/ocp/bell03_surface.py", BP.build_bell)
    return {"bell03_bell_wall": BP.apply(info["bell"], np.array(bell_matrix()))}


def branch1():
    import m_branch1

    return m_branch1.branches()


def base(f=False):
    """F 管(m_f_tubes・m_f2_tube)を除く全部。"""
    import m_main_aux
    import m_mouthpipe
    import m_slides

    return valves123() | wings(f) | slides() | m_slides.slides() | bell() | branch1() | {"main_aux_tube": m_main_aux.main_aux(), "mouthpipe": m_mouthpipe.mouthpipe()}


def build(f=False):
    from build123d import Pos

    import m_braces
    import m_ferrules
    import m_fittings
    import m_f2_tube
    import m_f_tubes
    import m_levers
    import m_linkage
    import m_slide_fittings
    import m_water_key

    out = base(f) | m_f_tubes.f_tubes() | m_f2_tube.parts() | m_levers.parts() | m_linkage.parts(m_linkage.TURN if f else 0.0)
    out |= m_ferrules.parts() | m_slide_fittings.parts(out)
    out |= m_fittings.parts(out) | m_braces.parts(out)  # 吹込管は、水抜きの孔をあける前の形で
    out |= m_water_key.parts(out)
    return {n: Pos(0, -PULL3, 0) * s if PULLED.match(n) else s for n, s in out.items()}


def main():
    from ocp_vscode import Camera

    from claude_cad.viewer import show

    items = build("--f" in sys.argv)
    show(*items.values(), names=list(items), reset_camera=Camera.KEEP)


if __name__ == "__main__":  # モジュール名をそろえる(shape_cache の依存の名前が変わらないように)
    import model_milano

    model_milano.main()
