"""model_a103 と同じ作りの水抜きを付けた形を作る(ocp/m_water_key.py が別のプロセスで呼ぶ)。

a103 の mouthpipe_assy は model_milano と同じ名前のモジュールを使うので、組立とは別のプロセスで動かす。
引数: フォルダ(centerline.brep・wall.brep・params.json)。結果は同じフォルダの out_<名前>.brep と names.json。
params.json: assembly_on の引数のほか、
- 吹込管: entry_tilt(細端の直線の角度)。位置は a103 の決め方。
- ほかの管: key_s(臼の位置。芯線の長さ)・inner(そこでの曲がりの内側の向き)・od(外径)。レバーは芯線の始まりの側へ出る。
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "cad/model_a103/ocp"))
sys.path.insert(0, str(ROOT / "cad/model_a103/mouthpipe_assy/ocp"))
import mouthpipe_assy as MA  # noqa: E402

for _p in ("cad/tubes/ocp", "cad/braces/ocp", "cad/valves/ocp", "cad/bell03/ocp", "cad/bell03/tools", "cad/model202611/body_assy/mouthpipe/ocp"):
    sys.path.append(str(ROOT / _p))  # mouthpipe_try(吹込管の内径)など。後ろに足す(a103 の mouthpipe を隠さない)


def main(d: Path) -> None:
    from build123d import Location, Plane, PositionMode, Vector, export_brep, import_brep

    w = import_brep(str(d / "centerline.brep"))
    w = w.wires()[0] if w.wires() else w
    prm = json.loads((d / "params.json").read_text())
    if "entry_tilt" in prm:
        MA.ENTRY_TILT = prm.pop("entry_tilt")
    else:
        s, y, od = prm["key_s"], Vector(*prm.pop("inner")), prm.pop("od")
        x = w.tangent_at(s, position_mode=PositionMode.LENGTH)
        prm["pose"] = Location(Plane(origin=w.position_at(s, position_mode=PositionMode.LENGTH), x_dir=x, z_dir=x.cross(y))).inverse()
        prm["outer_d"] = lambda _: od
    out = MA.assembly_on(w, import_brep(str(d / "wall.brep")), **prm)
    for k, v in out.items():
        export_brep(v, str(d / f"out_{k}.brep"))
    (d / "names.json").write_text(json.dumps(list(out)))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
