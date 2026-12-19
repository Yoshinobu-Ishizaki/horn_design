"""model202611 の吹込管(mouthpipe_try、2026-11-24 採用)を、表示せずに組み立てて取り出し、output/model_a103/ に保存する
(model_a103 で暫定に置くため、2026-12-14 ユーザー指示)。
  mouthpipe202611_centerline.brep・mouthpipe202611_tube.brep・mouthpipe202611.json(太い端 T0、太い端の直線の向き、主管の中管 2 の −X 端)
実行: PYTHONDONTWRITEBYTECODE=1 uv run python cad/model_a103/tools/export_mouthpipe202611.py
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "cad/model202611"))
import model_paths  # noqa: E402

model_paths.add()

import claude_cad.viewer as V  # noqa: E402

V.show = lambda *a, **k: None  # 表示しない
import mouthpipe_try as MT  # noqa: E402

OUT = ROOT / "output/model_a103"
cap = {}
_hook = MT.hook


def hook(M, branch, others):
    r = _hook(M, branch, others)
    _, p, n, _ = r
    d = dict(zip(n, p))
    cap["w"], cap["tube"] = d["mouthpipe_centerline"], d["mouthpipe_wall"]
    cap["slide2"] = d["main_slide_inner_tube2"].bounding_box(optimal=False)
    b2 = cap["slide2"]
    T = [b2.min.X - MT.MP.GAP, 0.5 * (b2.min.Y + b2.max.Y), 0.5 * (b2.min.Z + b2.max.Z)]
    _, cap["Mp"], cap["nrm"], _ = MT.fixed_ends(M, T)
    bd = MT.MP.bell_data(M)  # ベルの縁(リムの中心・軸・半径)。入口 M と縁の近接点の距離を a103 でそろえるため(2026-12-14)
    cap["rim"] = dict(rim=[float(v) for v in bd["rim"]], ax=[float(v) for v in bd["ax"]], rim_r=float(bd["rim_r"]))
    return r


MT.hook = hook
import assy_with_valves as AW  # noqa: E402

AW.show = V.show
AW.main(hook=hook)
from build123d import export_brep  # noqa: E402

OUT.mkdir(parents=True, exist_ok=True)
w, tube, b2 = cap["w"], cap["tube"], cap["slide2"]
export_brep(w, str(OUT / "mouthpipe202611_centerline.brep"))
export_brep(tube, str(OUT / "mouthpipe202611_tube.brep"))
e0 = w.edges()[0]
info = dict(T0=list(e0.position_at(0.0)), thick_dir=list(e0.tangent_at(0.0)), length=w.length,
            Mp=[float(v) for v in cap["Mp"]], nrm=[float(v) for v in cap["nrm"]], rim=cap["rim"],
            slide2_minus_x_end=[b2.min.X, 0.5 * (b2.min.Y + b2.max.Y), 0.5 * (b2.min.Z + b2.max.Z)])
(OUT / "mouthpipe202611.json").write_text(json.dumps(info, indent=1))
print("saved", info)
