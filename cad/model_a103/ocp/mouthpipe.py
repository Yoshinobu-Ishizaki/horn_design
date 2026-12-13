"""model_a103 の吹込管(2026-12-14 ユーザー指示): まずは model202611 の吹込管(mouthpipe_try)をそのまま暫定で置き、少しずつ直す。
model202611 の形は tools/export_mouthpipe202611.py で output/model_a103/ に保存したものを読む。
置き方: 太い端 T0 を、主管抜差の中管 2(slides.SLIDES["main_slide"] の 2 本目)の −X 側の端から GAP だけ −X へ離した点に平行移動する
(model202611 でも太い端の直線は ±X 向きで、主管の中管 2 の −X 端から GAP 離していた)。
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "output/model_a103"
GAP = 1.0  # 主管の中管 2 の −X 端との隙間(2026-12-14 ユーザー指示)


def target():
    """太い端を置く点(主管の中管 2 の −X 端から GAP)。"""
    import bow_plane as BPL
    import slides

    (_, y2), _, _ = slides.SLIDES["main_slide"]
    return (slides.open_x("main_slide", 2) - GAP, y2, BPL.A * y2 + BPL.B)


def centerline():
    """吹込管の芯線(model202611 の形を平行移動)と、移動量。"""
    from build123d import Location, Wire, import_brep

    info = json.loads((SRC / "mouthpipe202611.json").read_text())
    w = import_brep(str(SRC / "mouthpipe202611_centerline.brep"))
    w = Wire(w.edges()) if not isinstance(w, Wire) else w
    t = target()
    d = tuple(a - b for a, b in zip(t, info["T0"]))
    return Location(d) * w, d
