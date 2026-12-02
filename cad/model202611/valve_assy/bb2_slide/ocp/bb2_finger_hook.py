"""Bb第2抜差組立: 頭管(f2bow、F第2と同じ)の頭に、指掛け座・棒・指掛けリングを付ける(2026-12-03)。

- 指掛け座と指掛けリングは F第2抜差と同じ(f2_slide/ocp/f2_finger_hook.py の plate・ring)。
- 座とリングの間に棒: 軸は -Y(頭の頂点から外へ)、頭管の芯線の面(z = 頭管の z の中央)の上、x は頭の中心。
  両端の直径 ROD_D_END = 3、中央で ROD_D_MID = 5 の、直線で太る 2 つの円錐(XY 断面でほぼ菱形)。長さ ROD_L = 35(30 → 35、2026-12-03)。
  座の側の端面は座の頂点(座の -Y の端)に接し、リングは -Y 側から棒の先の端面に接するまで寄せる。

    python3 cad/valves/ocp/warm.py run cad/model202611/valve_assy/bb2_slide/ocp/bb2_finger_hook.py
表示は Bb第2抜差(cad/valves/ocp/valve2_bb2_slide.py の部品)と第 2 植込みに、指掛け座・棒・指掛けリングを足し、
F第2抜差(指掛け座・指掛けリングつき、f2_finger_hook.build)も一緒に出す。
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "model202611")))
import model_paths  # noqa: E402

ROOT = model_paths.add()

ROD_L = 35.0  # 30(暫定)→ 35(2026-12-03)
ROD_D_END, ROD_D_MID = 3.0, 5.0


def rod(bow, seat, length=ROD_L):
    """座の頂点から -Y へ伸びる棒。戻り値: (棒, 始点)。"""
    from build123d import Align, Cone, Pos, Rot

    bb, sb = bow.bounding_box(), seat.bounding_box()
    xc, zc = (bb.min.X + bb.max.X) / 2, (bb.min.Z + bb.max.Z) / 2
    y0 = sb.min.Y
    half = Cone(ROD_D_END / 2, ROD_D_MID / 2, length / 2, align=(Align.CENTER, Align.CENTER, Align.MIN))  # z 0 → L/2 で太る
    r = half + Pos(0, 0, length) * Rot(180, 0, 0) * half  # z L → L/2 で太る
    return Pos(xc, y0, zc) * Rot(90, 0, 0) * r, (xc, y0, zc)  # 軸 Z → -Y


FINGER_NAMES = ["F2_finger_seat", "F2_finger_ring", "Bb2_finger_seat", "Bb2_finger_rod", "Bb2_finger_ring"]


def finger_parts(named):
    """モデル全体の組立用(2026-12-03): 組立の頭管 F2_bow・Bb2_bow(抜いた表示でも頭管と一緒に動く)から、
    F第2の指掛け座・リング、Bb第2の指掛け座・棒・リングを作る。戻り値: (名前, 形) の並び。キャッシュは頭管の指紋と 2 つのファイルの中身で引く。"""
    import hashlib

    from shape_cache import cached, fingerprint

    import f2_finger_hook as FH

    def build():
        fb, bb = named["F2_bow"], named["Bb2_bow"]
        fseat, _, _ = FH.plate(fb)
        fring, _, _ = FH.ring(fb, fseat)
        seat, _, _ = FH.plate(bb)
        rd, _ = rod(bb, seat)
        rg, _, _ = FH.ring(bb, rd)
        return [fseat, fring, seat, rd, rg]

    src = hashlib.sha1(Path(FH.__file__).read_bytes() + Path(__file__).read_bytes()).hexdigest()[:12]
    shapes = cached("finger_hooks", [fingerprint(named["F2_bow"]), fingerprint(named["Bb2_bow"]), src], __file__, build)
    return list(zip(FINGER_NAMES, shapes))


def main():
    from ocp_vscode import Camera

    import f2_finger_hook as FH
    import valve2_bb2_slide as V2
    from bope_claude_cad.viewer import show
    from valve_row import build_row_cached

    parts, info, L, d = V2.build()
    bow = parts["bow"]
    seat, rep, top = FH.plate(bow)
    print(f"finger seat: top {[round(v, 3) for v in top]}, valid {seat.is_valid}, volume {seat.volume:.4f}, distance to the bow {seat.distance_to(bow):.4f}, "
          f"width worst {rep.get('width_worst', 0):.3f}, warnings {rep.get('warnings')}")
    rd, p0 = rod(bow, seat)
    rb = rd.bounding_box()
    print(f"rod: L {ROD_L:g}, D {ROD_D_END:g} / {ROD_D_MID:g} / {ROD_D_END:g}, start {[round(v, 4) for v in p0]}, valid {rd.is_valid}, volume {rd.volume:.4f}, "
          f"y {rb.min.Y:.3f}..{rb.max.Y:.3f}, distance to the seat {rd.distance_to(seat):.2e}, to the bow {rd.distance_to(bow):.3f}")
    rg, rc, gap = FH.ring(bow, rd)
    gb = rg.bounding_box()
    print(f"finger ring: centre {[round(v, 4) for v in rc]}, distance to the rod {gap:.2e}, to the seat {rg.distance_to(seat):.3f}, valid {rg.is_valid}, "
          f"y {gb.min.Y:.3f}..{gb.max.Y:.3f}")
    row = build_row_cached()
    case, ks, names = row[V2.VALVE]
    fparts, fseat, fring = FH.build()  # F第2抜差も一緒に出す(2026-12-03)
    show(case, *ks, *parts.values(), seat, rd, rg, *fparts.values(), fseat, fring,
         names=[f"{V2.VALVE}_case"] + names + [f"slide2_{k}" for k in parts] + ["slide2_finger_seat", "slide2_finger_rod", "slide2_finger_ring"]
         + [f"fslide2_{k}" for k in fparts] + ["fslide2_finger_seat", "fslide2_finger_ring"],
         colors=[None] * (1 + len(ks) + len(parts)) + [FH.COLOR] * 3 + [None] * len(fparts) + [FH.COLOR] * 2, reset_camera=Camera.KEEP)


if __name__ == "__main__":
    main()
