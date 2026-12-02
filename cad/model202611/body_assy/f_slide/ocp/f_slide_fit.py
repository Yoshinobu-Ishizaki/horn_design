"""F管抜差の頭の桂(管体組立のレベル、2026-12-02): F管抜差頭(f_slide_bow、U 字管)と中管 1・2 の継ぎ目に、L10 の片側飾りの桂
(cad/tubes/ocp/ferrule.py、飾り線は端から 3)。飾りの側を U 字管へ向け、U 字管に BOW_INSERT = 4、中管の側に 6 かかる。
継ぎ目は U 字管の芯線の両端(U の脚の直線は 5 なので、4 は直線の中)。主管頭の桂も同じ作り方(bow_joints・bow_ferrules を main_slide_fit が使う)。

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
COLOR = "#d4b060"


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


def hook(M, branch, others, check=True):
    import valve12_ferrules as VF

    branch, p0, n0, c0 = VF.hook(M, branch, others, check=False)
    parts = dict(list(others) + list(zip(n0, p0)))
    js = bow_joints(parts, F_BOW_ENDS)
    fs = bow_ferrules(js)
    if check and "--check" in sys.argv:
        VF.check(fs, js, list(others) + list(zip(n0, p0)))
        raise SystemExit(0)
    return branch, p0 + [s for _, s in fs], n0 + [n for n, _ in fs], c0 + [COLOR] * len(fs)


def main() -> None:
    import assy_with_valves as AW

    AW.main(hook=hook)


if __name__ == "__main__":
    main()
