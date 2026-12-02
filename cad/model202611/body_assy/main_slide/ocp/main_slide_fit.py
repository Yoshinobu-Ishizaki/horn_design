"""主管抜差の桂と外管(管体組立のレベル、2026-12-02)。

桂: 主管頭(main_bow、U 字管)と中管 1・2 の継ぎ目に、L10 の片側飾りの桂。作り方は F管抜差の頭と同じ(f_slide_fit.bow_ferrules:
  飾りの側を U 字管へ、U 字管に 4、中管の側に 6)。
外管(cad/tubes/ocp/outer_tube.py: 外径 13.6 / 内径 12.8、片端につば): 中管 1・2 にかぶせる。
  - つばの側の端面を、桂の中管側の端面にそろえる。
  - 反対側は、中管の先と次の管の間のすき間(中管 1 → 主管補助管 2、中管 2 → 吹込管)を通り越して、次の管に OVERLAP = 4 かぶる。
    次の管の端 = その芯線の、中管の先に近い方の端。外管の長さ = 桂の端面から次の管の端までの軸方向の距離 + OVERLAP。
  桂の位置は主管頭の芯線から取るので、主管頭・中管が動けば外管も追従する。

    uv run python cad/model202611/body_assy/main_slide/ocp/main_slide_fit.py [--check]
表示は F管抜差の頭の桂までの組立(f_slide_fit.hook)に足す。--check は表示せず、桂・外管と相手の管・近くの部品との距離と重なりを出す。
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "model202611")))
import model_paths  # noqa: E402

ROOT = model_paths.add()

MAIN_BOW_ENDS = {
    "ferrule_mbow_1": ("main_bow_centerline", 0.0, ("main_bow_wall", "main_slide_inner_tube")),
    "ferrule_mbow_2": ("main_bow_centerline", 1.0, ("main_bow_wall", "main_slide_inner_tube2")),
}
OVERLAP = 4.0  # 次の管にかぶる長さ
# 外管: 名前 → (桂, 中管, 次の管の芯線, 次の管)
OUTERS = {
    "main_slide_outer_tube1": ("ferrule_mbow_1", "main_slide_inner_tube", "main_aux2_centerline", "main_aux2_wall"),
    "main_slide_outer_tube2": ("ferrule_mbow_2", "main_slide_inner_tube2", "mouthpipe_centerline", "mouthpipe_wall"),
}
FERRULE_COLOR, OUTER_COLOR = "#d4b060", "#c8c8c8"


def end_od(tube, q, t):
    """管 tube の、点 q にある端の外径: q を通り t に垂直な面の上にあり(0.05 以内)、q から 10 以内の辺の点の、q からの距離の最大 × 2。"""
    import numpy as np

    best = 0.0
    for e in tube.edges():
        pts = [np.array(list(e.position_at(u))) - q for u in np.linspace(0, 1, 25)]
        if all(abs(float(np.dot(v, t))) < 0.05 and np.linalg.norm(v) < 10 for v in pts):
            best = max(best, max(float(np.linalg.norm(v)) for v in pts))
    return 2 * best


def outers(parts, js):
    """(名前, 形, 情報) の並び。管軸 t は桂の継ぎ目の管軸(U 字管の側 → 中管の側)。"""
    import numpy as np
    from build123d import Location, Plane, Vector
    from outer_tube import outer_tube

    import f_slide_fit as FS

    out = []
    for k, (fer, inner, line, nxt) in OUTERS.items():
        p, t, _ = js[fer]
        e = p + (FS.BOW_L - FS.BOW_INSERT) * t  # 桂の中管側の端面の中心 = つばの面
        tip = max(float(np.dot(np.array(list(v)) - e, t)) for v in parts[inner].vertices())  # 中管の先(e から軸方向)
        w = parts[line]
        q = min((np.array(list(w.position_at(a))) for a in (0.0, 1.0)), key=lambda q: abs(float(np.dot(q - e, t)) - tip))
        to_next = float(np.dot(q - e, t))
        length = to_next + OVERLAP
        shape = Location(Plane(origin=Vector(*e), z_dir=Vector(*t))) * outer_tube(length)
        out.append((k, shape, dict(e=e, t=t, tip=tip, gap=to_next - tip, length=length, next_od=end_od(parts[nxt], q, t))))
    return out


def hook(M, branch, others):
    import f_slide_fit as FS

    branch, p0, n0, c0 = FS.hook(M, branch, others, check=False)
    parts = dict(list(others) + list(zip(n0, p0)))
    js = FS.bow_joints(parts, MAIN_BOW_ENDS)
    fs = FS.bow_ferrules(js)
    p0, n0, c0 = p0 + [s for _, s in fs], n0 + [n for n, _ in fs], c0 + [FERRULE_COLOR] * len(fs)
    parts.update(fs)
    os_ = outers(parts, js)
    for k, _, i in os_:
        print(f"{k}: collar face {i['e'].round(3).tolist()}, axis {i['t'].round(4).tolist()}, inner tube tip {i['tip']:.3f} from the collar face, "
              f"gap to the next tube {i['gap']:.3f}, length {i['length']:.3f} (overlap {OVERLAP:g}), next tube end OD {i['next_od']:.3f}")
    if "--check" in sys.argv:
        import valve12_ferrules as VF

        allp = list(others) + list(zip(n0, p0))
        VF.check(fs, js, [x for x in allp if x[0] not in js])
        check(os_, allp)
        raise SystemExit(0)
    return branch, p0 + [s for _, s, _ in os_], n0 + [k for k, _, _ in os_], c0 + [OUTER_COLOR] * len(os_)


def check(os_, others):
    named = dict(others)
    for k, s, _ in os_:
        fer, inner, _, nxt = OUTERS[k]
        print(f"{k}: valid={s.is_valid} volume={s.volume:.4f}")
        for n in (fer, inner, nxt):
            print(f"  {n}: distance {s.distance_to(named[n]):.4f}, overlap {(s & named[n]).volume:.2e}")
        bb = s.bounding_box()
        near = []
        for n, o in others:
            if n in (fer, inner, nxt) or "centerline" in n or not hasattr(o, "bounding_box"):
                continue
            sb = o.bounding_box()
            gap = max(max(sb.min.X - bb.max.X, bb.min.X - sb.max.X), max(sb.min.Y - bb.max.Y, bb.min.Y - sb.max.Y),
                      max(sb.min.Z - bb.max.Z, bb.min.Z - sb.max.Z))
            if gap < 10:
                near.append((s.distance_to(o), n))
        for d, n in sorted(near)[:5]:
            print(f"  {n}: {d:.4f}")


def main() -> None:
    import assy_with_valves as AW

    AW.main(hook=hook)


if __name__ == "__main__":
    main()
