"""model_a103 の吹込管の芯線(2026-12-14 ユーザー指示): model202611 の吹込管(mouthpipe_try)と同じ作図で、
+Y の最大の所とその周辺(入口の直線の接点から x = FOLLOW_X_END まで)を、a103 のベルの内側の円を吹込管平面へ投影して
外側へ OFFSET_OUT ずらした曲線に沿わせる。
  太い端 T0: 主管の中管 2 の −X 端から 1(ocp/mouthpipe.py の target())。
  入口 M・吹込管平面の向き: model202611 の値を、太い端と同じだけ平行移動したもの(暫定)。
  ガイドの円弧・つなぎ 1・2: model202611 と同じ決め方(つなぎは a103 用に解き直す)。
入力: output/model_a103/mouthpipe202611.json(tools/export_mouthpipe202611.py)・bell_circle_a103.json(ocp/mouthpipe.py の実行)。
出力: output/model_a103/mouthpipe_a103_centerline.brep。model202611 の import パスで動かすので、a103 とは別のプロセスにする。
実行: PYTHONDONTWRITEBYTECODE=1 uv run python cad/model_a103/tools/mouthpipe_a103_curve.py
"""

import json
import math
import sys
import types
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "cad/model202611"))
import model_paths  # noqa: E402

model_paths.add()
import mouthpipe_try as MT  # noqa: E402

OUT = ROOT / "output/model_a103"


def main():
    from build123d import Edge, Vector, Wire, export_brep

    src = json.loads((OUT / "mouthpipe202611.json").read_text())
    bc = json.loads((OUT / "bell_circle_a103.json").read_text())
    T0 = np.array(bc["target"])
    Mp = np.array(src["Mp"]) + (T0 - np.array(src["T0"]))
    nrm = np.array(src["nrm"])
    # construct() はベルの円を make_centerline.geometry() と M から作る。a103 の円(中心 c3、軸 a3・b3)をそのまま渡す
    a3, b3, c3 = (np.array(bc[k]) for k in ("a3", "b3", "c3"))
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = a3, b3, np.cross(a3, b3) / np.linalg.norm(np.cross(a3, b3)), c3
    sys.modules["make_centerline"] = types.SimpleNamespace(geometry=lambda: {"c": (0.0, 0.0), "ri": 1.0})
    c = MT.construct(M, T0, Mp, nrm, MT.FOLLOW_X_END, MT.THICK_X_END, MT.OFFSET_OUT)
    to3 = lambda q: T0 + np.asarray(q)[..., 0, None] * c["e1"] + np.asarray(q)[..., 1, None] * c["e2"]  # noqa: E731
    t3 = lambda t: t[0] * c["e1"] + t[1] * c["e2"]  # noqa: E731
    g = MT.guide(c, T0)
    thA, thB, A2, B2, cpt = g["thA"], g["thB"], g["A2"], g["B2"], g["cpt"]
    cp1 = MT.join_ctrl(MT.fit_join("a103_join_lo", *g["j1"]), *g["j1"])  # model202611 のキャッシュ(join_lo・join_hi)を上書きしない名前
    cp2 = MT.join_ctrl(MT.fit_join("a103_join_hi", *g["j2"]), *g["j2"])
    oe = c["oe"]
    fseg = np.linspace(c["fe"], c["ft"], max(40, int(abs(c["ft"] - c["fe"]) * 140 / (2 * math.pi) * 20)))
    Q = to3(oe.pos(fseg))
    tq = oe.tan(fseg) * (-c["sgn"])
    edges = [Edge.make_line(Vector(*T0), Vector(*to3(c["S2"]))),
             Edge.make_bezier(*[Vector(*q) for q in to3(cp1)]),
             Edge.make_three_point_arc(Vector(*to3(A2)), Vector(*to3(cpt(0.5 * (thA + thB)))), Vector(*to3(B2))),
             Edge.make_bezier(*[Vector(*q) for q in to3(cp2)]),
             Edge.make_spline([Vector(*q) for q in Q], tangents=[Vector(*t3(tq[0])), Vector(*t3(tq[-1]))], scale=False),
             Edge.make_line(Vector(*Q[-1]), Vector(*Mp))]
    w = Wire(edges)
    for nm, cp in (("join 1", cp1), ("join 2", cp2)):
        _, kj = MT.MP.curv2(cp)
        print(f"{nm}: min R {1 / np.abs(kj).max():.2f}, {'one sign (cw)' if (kj <= 1e-6).all() else 'MIXED SIGN'}")
    print(f"offset {MT.OFFSET_OUT:g} of the a103 bell inner circle: follows x {MT.FOLLOW_X_END:g} {to3(c['E2']).round(2).tolist()} -> "
          f"tangent {to3(c['Pt']).round(2).tolist()}, R {1 / oe.kappa(c['fe'])[0]:.2f} .. {1 / oe.kappa(c['ft'])[0]:.2f}")
    print("centerline: " + " + ".join(f"{e.length:.3f}" for e in edges) + f" = {w.length:.3f} (model202611 {src['length']:.3f})")
    export_brep(w, str(OUT / "mouthpipe_a103_centerline.brep"))


if __name__ == "__main__":
    main()
