"""horner の吹込管に、model_a103 と同じ作りの水抜きを付けた形を作る(ocp/horner_water_key.py が別のプロセスで呼ぶ)。

a103 の mouthpipe_assy は、horner と同じ名前のモジュール(valve_layout・mouthpipe など)を使うので、組立とは別のプロセスで動かす
(202611 の a103_export.py と同じ理由・同じ作り)。
引数: フォルダ(centerline.brep・wall.brep・params.json)。結果は同じフォルダの out_<名前>.brep と names.json。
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
    from build123d import export_brep, import_brep

    w = import_brep(str(d / "centerline.brep"))
    w = w.wires()[0] if w.wires() else w
    prm = json.loads((d / "params.json").read_text())
    MA.ENTRY_TILT = prm.pop("entry_tilt")
    out = MA.assembly_on(w, import_brep(str(d / "wall.brep")), **prm)
    for k, v in out.items():
        export_brep(v, str(d / f"out_{k}.brep"))
    (d / "names.json").write_text(json.dumps(list(out)))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
