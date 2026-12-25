"""F管抜差(仮、2026-11-26): F管抜差の中管 1 を、主管頭平面の上に置く。座標は管体組立のワールド。

- 主管抜差の中管 2(main_slide_inner_tube2、軸は X 方向)の軸から、主管頭平面の中で -Y 側へ PITCH 離した平行な軸。
- +X の端面の x は、抜差の頭の頂点の x(BOW_APEX_X)から決まる。長さ LEN1(+Y 側の中管)。寸法は主管抜差の中管と同じ(slide_u.inner_tube_part: 外径 12.8・内径 12.0)。
- 中管 2: 中管 1 の軸から、さらに -Y 側へ PITCH2 離した平行な軸。+X の端面を中管 1 とそろえ、長さ LEN2。
- U 字管(F管抜差の頭、2026-11-27): 中管 1 の +X の端面から、中管 1・2 の軸間距離をピッチにした U
  (基本形のピッチ 50 の相似形、f_loop.u_tube)。主管頭平面の上。
- 全体(吹込管まで)を出したうえで足す(mouthpipe_try.hook のあと)。

    uv run python cad/model202611/body_assy/f_slide/ocp/f_slide_inner.py [--pitch 24] [--bow-apex-x 95] [--len1 50] [--pitch2 65] [--len2 65] [--check]
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "model202611")))
import model_paths  # noqa: E402

ROOT = model_paths.add()

PITCH = 24.0  # 主管抜差の中管 2 の軸から -Y 側へ(主管頭平面の中で、軸に垂直に測る)。17 → 24(2026-12-12、F管抜差の外管 1 と吹込管の太い端の表面距離 3.8 → 10.8)
BOW_APEX_X = 95.0  # F管抜差の頭の芯線の頂点の x(2026-12-25、新しい F ループ)。中管 1・2 の +X の端面はここから決まる(前は端面の x = X_MAX 56.217549 を直に与えていた)
LEN1 = 50.0  # 中管 1(+Y 側)の長さ
PITCH2 = 65.0  # 中管 1 の軸から中管 2 の軸まで(-Y 側)。17(仮)→ 50(2026-11-26)→ 65(2026-12-25、新しい F ループ)
LEN2 = 65.0  # 中管 2 の長さ(+X の端面は中管 1 とそろえる)


def arg(k, d):
    return float(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d


def hook(M, branch, others):
    import aux2_u as A2
    import branch2_l as B2
    import f_loop as FL
    import mouthpipe_try as MT
    import slide_u as SU
    from build123d import Pos, Rot

    branch, p0, n0, c0 = MT.hook(M, branch, others)
    others = others + list(zip(n0, p0))
    d = dict(zip(n0, p0))
    # 主管抜差の中管 2 の軸 = 主管頭の芯線の終点を通る X 方向の直線
    q = d["main_bow_centerline"].position_at(1.0)
    A = np.array([q.X, q.Y, q.Z])
    pitch, pitch2, length = arg("--pitch", PITCH), arg("--pitch2", PITCH2), arg("--len1", LEN1)
    n = -np.array([0.0, 1.0, A2.MB_A]) / np.hypot(1.0, A2.MB_A)  # 主管頭平面の中で軸に垂直、-Y 側
    C = A + pitch * n  # 中管 1 の軸の上の点(x は A と同じ)
    C2 = C + pitch2 * n
    bow_u = FL.u_tube(C[1:], C2[1:], apex=arg("--bow-apex-x", BOW_APEX_X), sgn=1.0)  # 抜差の頭の芯線
    x1 = bow_u["x"]  # 中管 1・2 の +X の端面
    x0 = x1 - length
    # inner_tube_part は軸 Y(先端 y = 0、桂側へ -Y)。Z まわり +90° で軸 +X(先端 x = 0 から +X へ)
    part = Pos(x0, C[1], C[2]) * (Rot(0, 0, 90) * SU.inner_tube_part(length))
    bb = part.bounding_box(optimal=False)
    on_plane = C[2] - (A2.MB_A * C[1] + A2.MB_B)
    print(f"F-slide inner tube 1 (provisional): axis y {C[1]:.3f} z {C[2]:.3f} (vs main-bow plane {on_plane:+.4f}), "
          f"pitch {pitch:g} from main-slide inner tube 2 (axis y {A[1]:.3f} z {A[2]:.3f}), x {bb.min.X:.3f}..{bb.max.X:.3f}, length {length:g}")
    print("clearance (F-slide inner tube 1):")
    B2.report_clearance(part, others)
    others = others + [("f_slide_inner_tube1", part)]

    len2 = arg("--len2", LEN2)
    part2 = Pos(x1 - len2, C2[1], C2[2]) * (Rot(0, 0, 90) * SU.inner_tube_part(len2))
    b2 = part2.bounding_box(optimal=False)
    print(f"F-slide inner tube 2 (provisional): axis y {C2[1]:.3f} z {C2[2]:.3f} (vs main-bow plane {C2[2] - (A2.MB_A * C2[1] + A2.MB_B):+.4f}), "
          f"pitch {pitch2:g} from inner tube 1, x {b2.min.X:.3f}..{b2.max.X:.3f}, length {len2:g}")
    print("clearance (F-slide inner tube 2):")
    B2.report_clearance(part2, others)
    # F管抜差の U 字管(2026-11-27、2026-12-25 からピッチ 65): 中管 1 の +X の端面 → 中管 2 の +X の端面。U の面は主管頭平面(2 本の中管の軸を含む)
    import bell_place as BP
    import branch2_u as U
    from build123d import Wire

    others = others + [("f_slide_inner_tube2", part2)]
    ww = Wire(bow_u["edges"])
    q1 = ww.position_at(1.0)
    print(f"F-slide bow (U pitch {bow_u['pitch']:g}, similar to pitch 50): inner tube +X ends x {x1:.3f}, apex x {bow_u['apex']:.3f}, "
          f"end vs inner tube 2 {np.linalg.norm(np.array([q1.X, q1.Y, q1.Z]) - [x1, C2[1], C2[2]]):.1e}, length {ww.length:.3f}, min bend R {bow_u['rmin']:.2f}")
    bow = U.const_d_tube(ww, SU.INNER_TUBE_ID, BP.WALL)
    print(f"F-slide bow tube D {SU.INNER_TUBE_ID:g} wall {BP.WALL:g}: valid {bow.is_valid}, volume {sum(x.volume for x in bow.solids()):.2f}")
    print("clearance (F-slide bow):")
    B2.report_clearance(bow, others)
    return (branch, p0 + [part, part2, bow, ww], n0 + ["f_slide_inner_tube1", "f_slide_inner_tube2", "f_slide_bow_wall", "f_slide_bow_centerline"],
            c0 + ["#40c040", "#40c040", "#40c040", "#ff2020"])


def main() -> None:
    import assy_with_valves as AW

    AW.main(hook=hook)
    __import__("shape_cache").phase("show done")


if __name__ == "__main__":
    main()
