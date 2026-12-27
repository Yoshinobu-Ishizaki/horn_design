"""model202701(愛称 Pine)の組立を出す入口。model202611(Dahlia)を元にした、オリジナルの巻の F/B♭ フルダブル。

今あるもの:
- 第 1〜4 植込と枝管: Dahlia のまま(2026-12-27 ユーザー指示)。
- 第 1〜3 の抜差: 第 1・第 2 は共通の部品。第 3 は model_milano と同じ新しい頭管と差し込み方(model_k が元)。
- ベル: bell03。回転 15°・傾き 4.5° は Dahlia と同じ。曲げの内側の円の中心の Y は −50(Dahlia は −60。model_k・model_milano に合わせる。2026-12-27 ユーザー指示)。
- 1番管・2番管: Dahlia と同じ型で描き直した(p_branch1)。

    uv run python cad/model202701/ocp/model202701.py
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (ROOT / "src", ROOT / "cad/valves/ocp", ROOT / "cad/bell03/tools", ROOT / "cad/bell03/ocp", ROOT / "cad/tubes/ocp", ROOT / "cad/bows/ocp", HERE, ROOT / "cad/model_milano/ocp"):
    if str(p) not in sys.path:
        sys.path.append(str(p))

from shape_cache import cached  # noqa: E402

BELL_CENTER = (5.0, -50.0, 48.0)  # 曲げの内側の円の中心。X・Z は Dahlia と同じ


def valves():
    """{名前: 形}: 第 1〜4 のケースと枝管(Dahlia のまま)。"""
    import all_slides
    from valve_row import build_row_cached

    out = {}
    for v, (case, ks, names) in build_row_cached().items():
        out |= {f"{v}_case": case} | dict(zip(names, ks))
    return out | dict(zip(all_slides.V4_NAMES, all_slides.valve4_knuckles()))


def slides():
    """{名前: 形}: 第 1〜3 の B♭・F の抜差。奥まで差し込んだ位置。"""
    import model_milano

    return model_milano.slides()


def bell_matrix():
    """ベルの、設計の座標 → ワールドの 4×4 行列(list)。"""
    import bell_place as BP

    x, b, c = BELL_CENTER
    return BP.tilt_about_top_tangent(BP.placed_manual(b, c, x)[2], BP.TILT_DEG)[0].tolist()


def bell():
    import bell_place as BP
    import numpy as np

    info = cached("bell03_walls", BP.WALL, ROOT / "cad/bell03/ocp/bell03_surface.py", BP.build_bell)
    return {"bell03_bell_wall": BP.apply(info["bell"], np.array(bell_matrix()))}


def build():
    import p_branch1

    return valves() | slides() | bell() | p_branch1.branches()


def main():
    from ocp_vscode import Camera

    from claude_cad.viewer import show

    items = build()
    show(*items.values(), names=list(items), reset_camera=Camera.KEEP)


if __name__ == "__main__":  # モジュール名をそろえる(shape_cache の依存の名前が変わらないように)
    import model202701

    model202701.main()
