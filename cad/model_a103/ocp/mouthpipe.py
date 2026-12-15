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
    """吹込管の芯線と、model202611 の形からの太い端の移動量。
    2026-12-14: +Y の最大の所とその周辺を a103 のベルの内側の円のオフセットに沿わせた芯線(tools/mouthpipe_a103_curve.py の出力)があればそれ、
    なければ model202611 の形を平行移動したもの。"""
    from build123d import Location, Wire, import_brep

    a103 = SRC / "mouthpipe_a103_centerline.brep"

    info = json.loads((SRC / "mouthpipe202611.json").read_text())
    w = import_brep(str(SRC / "mouthpipe202611_centerline.brep"))
    w = Wire(w.edges()) if not isinstance(w, Wire) else w
    t = target()
    d = tuple(a - b for a, b in zip(t, info["T0"]))
    if a103.exists():
        w = import_brep(str(a103))
        return (Wire(w.edges()) if not isinstance(w, Wire) else w), d
    return Location(d) * w, d


def tube(w=None):
    """吹込管の管(2026-12-15 ユーザー指示「吹込管を表示して」): a103 の芯線に沿って、model202611 の mouthpipe_try と同じ内径
    (シャンク + log 型 → 12)と板厚で掃引する(mouthpipe_try.mouthpipe_tube をそのまま使う。芯線の向きは太い端 → 入口)。"""
    import sys

    sys.path.insert(0, str(ROOT / "cad/model202611"))
    import model_paths

    model_paths.add()
    import mouthpipe_try as MT

    return MT.mouthpipe_tube(centerline()[0] if w is None else w)


def write_bell_circle():
    """a103 のベルの内側の円(ワールドの中心 c3、半径 ri の 2 本の軸 a3・b3)と、太い端の置き場所を output/model_a103/bell_circle_a103.json に書く。
    tools/export_mouthpipe202611.py --a103-follow が読み、model202611 と同じ作図で、沿う区間をこの円から作る(2026-12-14)。"""
    import numpy as np

    import valve_layout as L
    from make_centerline import RI, geometry

    M = L.bell_matrix()
    R3, T3 = M[:3, :3], M[:3, 3]
    c = np.array(geometry(rot_z=L.BELL_ROT_Z)["c"])
    out = dict(c3=(R3 @ np.r_[c, 0.0] + T3).tolist(), a3=(R3 @ np.array([RI, 0.0, 0.0])).tolist(), b3=(R3 @ np.array([0.0, RI, 0.0])).tolist(),
               target=list(target()), M=M.tolist())
    SRC.mkdir(parents=True, exist_ok=True)
    (SRC / "bell_circle_a103.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import valve_layout  # noqa: F401  (bell03 のパスを足す)

    print(write_bell_circle())
