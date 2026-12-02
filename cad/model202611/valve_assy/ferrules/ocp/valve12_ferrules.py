"""植込組立の桂: 第 1・第 2、第 2・第 3 植込をつなぐ枝管の継ぎ目に、L8 の桂(cad/tubes/ocp/ferrule.py)をはめる。

第 1・第 2: 第 2 の 135° 枝管(+X)と第 1 の 45° 枝管(-X)の端面が突き合う所(x = 17.5、y = 10)。
第 2・第 3: 第 2 の 45° 枝管(-X)と第 3 の 135° 枝管(+X)の端面が突き合う所(x = -17.5、y = 10)。
  1 階(F 階)z = 17、2 階(B 階)z = 34。管軸は X。
桂(外径 13.6 / 内径 12.8 = 枝管の外径、飾り線は両側)の幅の中央を継ぎ目に合わせる(x = 継ぎ目 ± 4)。

    uv run python cad/model202611/valve_assy/ferrules/ocp/valve12_ferrules.py [--check]
表示は管体組立(bell_body_plate の hook までの部品)に足す。--check は表示せず、枝管・近くの部品との距離と重なりを出す。
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "model202611")))
import model_paths  # noqa: E402

ROOT = model_paths.add()
sys.path.insert(0, str(ROOT / "cad/bellscrew/ocp"))

FERRULE_L = 8
JOINT_Y = 10.0
PAIRS = {"v12": 17.5, "v23": -17.5}  # 継ぎ目 → x(第 3 / 第 2 / 第 1 = x -35 / 0 / 35 の中間)
FLOORS = {"F": 17.0, "B": 34.0}  # 階 → 継ぎ目の z
# (継ぎ目, 階) → 継ぎ目で突き合う 2 本の枝管(valve_row の名前)
KNUCKLES = {("v12", "F"): ("valve2_knuckle_L2_135", "valve1_knuckle_L2_45"),
            ("v12", "B"): ("valve2_knuckle_L1_135", "valve1_knuckle_L1_45"),
            ("v23", "F"): ("valve2_knuckle_L2_45", "valve3_knuckle_L2_135"),
            ("v23", "B"): ("valve2_knuckle_L1_45", "valve3_knuckle_L1_135")}
COLOR = "#d4b060"


def ferrules():
    """(名前, 形) の並び。桂の管軸 Z(片端が原点)を X に向け、幅の中央を継ぎ目に置く。"""
    from build123d import Pos, Rot

    from ferrule import ferrule

    f = ferrule(FERRULE_L)  # 飾り線は両側(z = 2, 6)で、中央に対して対称
    out = []
    for pair, x in PAIRS.items():
        for floor, z in FLOORS.items():
            out.append((f"ferrule_{pair}_{floor}", Pos(x - FERRULE_L / 2, JOINT_Y, z) * Rot(0, 90, 0) * f))
    return out


def neighbours():
    """距離を測る相手: 植込みの列(ケース・枝管)、第 4 の枝管、抜差。ベルは遠いので測らない。"""
    import all_slides as A
    from valve_row import build_row_cached

    out = []
    for v, (case, ks, nms) in build_row_cached().items():
        out += [(f"{v}_case", case)] + list(zip(nms, ks))
    out += list(zip(A.V4_NAMES, A.valve4_knuckles()))
    for tag, p in A.collect().items():
        out += [(f"{tag}_{k}", s) for k, s in p.items()]
    return out


def check(fs, others):
    """枝管との距離・重なり(はまっていれば 0)と、ほかの部品との最小距離(外形の箱が 10 mm 以内のものだけ測る)。"""
    named = dict(others)
    for name, f in fs:
        key = tuple(name.split("_")[1:])
        bb = f.bounding_box()
        print(f"{name}: x=[{bb.min.X:.3f}, {bb.max.X:.3f}] centre ({bb.center().X:.3f}, {bb.center().Y:.3f}, "
              f"{bb.center().Z:.3f}) valid={f.is_valid} volume={f.volume:.4f}")
        for k in KNUCKLES[key]:
            print(f"  {k}: distance {f.distance_to(named[k]):.4f}, overlap {(f & named[k]).volume:.2e}")
        near = []
        for n, s in others:
            if n in KNUCKLES[key]:
                continue
            sb = s.bounding_box()
            gap = max(max(sb.min.X - bb.max.X, bb.min.X - sb.max.X), max(sb.min.Y - bb.max.Y, bb.min.Y - sb.max.Y),
                      max(sb.min.Z - bb.max.Z, bb.min.Z - sb.max.Z))
            if gap < 10:
                near.append((f.distance_to(s), n))
        for d, n in sorted(near)[:5]:
            print(f"  {n}: {d:.4f}")
    d = dict(fs)
    for pair in PAIRS:
        print(f"ferrule {pair} F <-> B: {d[f'ferrule_{pair}_F'].distance_to(d[f'ferrule_{pair}_B']):.4f}")


def hook(M, branch, others):
    import bell_body_plate as BBP

    branch, p0, n0, c0 = BBP.hook(M, branch, others)
    fs = ferrules()
    return branch, p0 + [s for _, s in fs], n0 + [n for n, _ in fs], c0 + [COLOR] * len(fs)


def main() -> None:
    if "--check" in sys.argv:  # 表示せず、距離だけ
        sys.path.insert(0, str(ROOT / "cad/valves/ocp"))
        check(ferrules(), neighbours())
        return
    import assy_with_valves as AW

    AW.main(hook=hook)


if __name__ == "__main__":
    main()
