"""F管抜差の頭の桂(管体組立のレベル、2026-12-02): F管抜差頭(f_slide_bow、U 字管)と中管 1・2 の継ぎ目に、L10 の片側飾りの桂
(cad/tubes/ocp/ferrule.py、飾り線は端から 3)。飾りの側を U 字管へ向け、U 字管に BOW_INSERT = 4、中管の側に 6 かかる。
継ぎ目は U 字管の芯線の両端(U の脚の直線は 5 なので、4 は直線の中)。
外管(2026-12-02、cad/tubes/ocp/outer_tube.py: 外径 13.6 / 内径 12.8、片端につば): 中管 1・2 にかぶせる。つばの面を桂の中管側の端面にそろえ、
反対側は中管の先と次の管の間のすき間(中管 1 → f_route、中管 2 → f_route_r)を通り越して、次の管に OVERLAP = 4 かぶる。
主管抜差の桂・外管も同じ作り方(bow_joints・bow_ferrules・outers を main_slide_fit が使う)。

    uv run python cad/model202611/body_assy/f_slide/ocp/f_slide_fit.py [--check]
表示は植込組立の桂までの組立(valve12_ferrules.hook)に足す。--check は表示せず、桂と 2 本の管・近くの部品との距離と重なりを出す。
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "model202611")))
import model_paths  # noqa: E402

ROOT = model_paths.add()

BOW_L, BOW_INSERT = 10, 4.0
# 名前 → (U 字管の芯線, 端 0/1, (U 字管, 中管))
F_BOW_ENDS = {
    "ferrule_fbow_1": ("f_slide_bow_centerline", 0.0, ("f_slide_bow_wall", "f_slide_inner_tube1")),
    "ferrule_fbow_2": ("f_slide_bow_centerline", 1.0, ("f_slide_bow_wall", "f_slide_inner_tube2")),
}
OVERLAP = 4.0  # 外管が次の管にかぶる長さ
# 外管: 名前 → (桂, 中管, 次の管の芯線, 次の管)
F_OUTERS = {
    "f_slide_outer_tube1": ("ferrule_fbow_1", "f_slide_inner_tube1", "f_route_centerline", "f_route_wall"),
    "f_slide_outer_tube2": ("ferrule_fbow_2", "f_slide_inner_tube2", "f_route_r_centerline", "f_route_r_wall"),
}
COLOR, OUTER_COLOR = "#d4b060", "#c8c8c8"


def bow_joints(parts, table):
    """名前 → (継ぎ目の点, 単位の管軸(U 字管の側 → 中管の側), (U 字管, 中管))。"""
    import numpy as np

    out = {}
    for k, (line, at, pr) in table.items():
        w = parts[line]
        q, t = w.position_at(at), w.tangent_at(at)
        t = np.array([t.X, t.Y, t.Z]) / t.length
        out[k] = (np.array([q.X, q.Y, q.Z]), -t if at == 0.0 else t, pr)
    return out


def bow_ferrules(js):
    """(名前, 形) の並び。桂の原点側の端(飾りの側)を U 字管へ、BOW_INSERT だけ U 字管にかける。"""
    from build123d import Location, Plane, Vector
    from ferrule import ferrule

    f = ferrule(BOW_L)
    return [(k, Location(Plane(origin=Vector(*(p - BOW_INSERT * t)), z_dir=Vector(*t))) * f) for k, (p, t, _) in js.items()]


def end_od(tube, q, t):
    """管 tube の、点 q にある端の外径: q を通り t に垂直な面の上にあり(0.05 以内)、q から 10 以内の辺の点の、q からの距離の最大 × 2。"""
    import numpy as np

    best = 0.0
    for e in tube.edges():
        pts = [np.array(list(e.position_at(u))) - q for u in np.linspace(0, 1, 25)]
        if all(abs(float(np.dot(v, t))) < 0.05 and np.linalg.norm(v) < 10 for v in pts):
            best = max(best, max(float(np.linalg.norm(v)) for v in pts))
    return 2 * best


def outers(parts, js, table):
    """table: 外管の名前 → (桂, 中管, 次の管の芯線, 次の管)。(名前, 形, 情報) の並び。管軸 t は桂の継ぎ目の管軸(U 字管の側 → 中管の側)。"""
    import numpy as np
    from build123d import Location, Plane, Vector
    from outer_tube import outer_tube

    out = []
    for k, (fer, inner, line, nxt) in table.items():
        p, t, _ = js[fer]
        e = p + (BOW_L - BOW_INSERT) * t  # 桂の中管側の端面の中心 = つばの面
        tip = max(float(np.dot(np.array(list(v)) - e, t)) for v in parts[inner].vertices())  # 中管の先(e から軸方向)
        w = parts[line]
        q = min((np.array(list(w.position_at(a))) for a in (0.0, 1.0)), key=lambda q: abs(float(np.dot(q - e, t)) - tip))
        to_next = float(np.dot(q - e, t))
        length = to_next + OVERLAP
        shape = Location(Plane(origin=Vector(*e), z_dir=Vector(*t))) * outer_tube(length)
        out.append((k, shape, dict(e=e, t=t, tip=tip, gap=to_next - tip, length=length, next_od=end_od(parts[nxt], q, t))))
    return out


def check_outers(os_, others, table):
    named = dict(others)
    for k, s, _ in os_:
        fer, inner, _, nxt = table[k]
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


def report_outers(os_):
    for k, _, i in os_:
        print(f"{k}: collar face {i['e'].round(3).tolist()}, axis {i['t'].round(4).tolist()}, inner tube tip {i['tip']:.3f} from the collar face, "
              f"gap to the next tube {i['gap']:.3f}, length {i['length']:.3f} (overlap {OVERLAP:g}), next tube end OD {i['next_od']:.3f}")


def hook(M, branch, others, check=True):
    import valve12_ferrules as VF

    branch, p0, n0, c0 = VF.hook(M, branch, others, check=False)
    parts = dict(list(others) + list(zip(n0, p0)))
    js = bow_joints(parts, F_BOW_ENDS)
    fs = bow_ferrules(js)
    parts.update(fs)
    os_ = outers(parts, js, F_OUTERS)
    report_outers(os_)
    if check and "--check" in sys.argv:
        allp = list(others) + list(zip(n0, p0))
        VF.check(fs, js, allp)
        check_outers(os_, allp + fs, F_OUTERS)
        raise SystemExit(0)
    # 支柱: 外管 2 と 1番管、外管 1 と吹込管(2026-12-12、f_slide_braces.py)
    import f_slide_braces as FBR

    shapes = {**parts, **{k: x for k, x, _ in os_}, "bell03_branch1_wall": branch}
    bp, bi = FBR.parts(shapes, {k: (i["e"], i["t"]) for k, _, i in os_})
    FBR.report(bp, bi)
    return (branch, p0 + [s for _, s in fs] + [s for _, s, _ in os_] + [x for _, x in bp], n0 + [n for n, _ in fs] + [k for k, _, _ in os_] + [n for n, _ in bp],
            c0 + [COLOR] * len(fs) + [OUTER_COLOR] * len(os_) + FBR.colors(bp))


def main() -> None:
    import assy_with_valves as AW

    AW.main(hook=hook)


if __name__ == "__main__":
    main()
