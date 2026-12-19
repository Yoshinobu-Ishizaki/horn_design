"""model202611 の部品を model_a103 のものに差し替える(2026-12-19 ユーザー指示「model202611について、1-3レバーや回転子などを
a103のものに差し替え。F,Bb第3抜差も差し替え。それで全体を表示する」「吹込み管に水抜きもつける。水抜きはBb迂回のU字管にもつける」)。

- 第 1〜3 のレバー支持台・レバーホルダ・レバー 1〜3・ベアリングと連絡棒・回転子・レバーの軸のナット(a103 と同じ形)
- 第 1〜3 の枝管: 植込の内面より内側へ飛び出した分を、ローターの範囲の内面の円錐で切り取る(a103 と同じ)
- B♭ 第 3 抜差(中管 −10 とムダ管、差し込んだ姿)、F・B♭ 第 3 の頭管の底の支柱、B♭ 第 3 の 2 つの桂の支柱
- 水抜き: 吹込管(a103 と同じ作り・決め方)と、bb34 の U の一番低い所(吹込管の入口の直線が 20° 上がる構えでの下)
第 4 の植込・第 4 レバーは 202611 のまま(a103 とは並びが違う)。

a103 の形は別のプロセス(a103_export.py)で作る(a103 のスクリプトと 202611 の組立に同じ名前のモジュールがあるため)。
入力の形と使うスクリプトが同じなら、前の結果(output/model202611/a103_parts/)を読む。
全体の hook(cad/basic_parts/ocp/finger_hook_on_assy.py --whole)の最後に呼ぶ。同じ名前の部品は表示のときに差し替わる
(cad/bellscrew/ocp/assy_with_valves.main)。
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
WORK = ROOT / "output/model202611/a103_parts"
INPUTS = ("mouthpipe_wall", "mouthpipe_centerline", "bb34_U_wall", "bb34_U_centerline")
SOURCES = ("cad/model202611/valve_assy/a103_parts/ocp/a103_export.py", "cad/model_a103/ocp/valve_layout.py",
           "cad/model_a103/mouthpipe_assy/ocp/mouthpipe_assy.py", "cad/model_a103/ocp/valve4.py")
SILVER = "#c8c8c8"


def knuckles_cut(parts):
    """第 1〜3 の枝管を、ローターの範囲(Z0〜Z1)の内面の円錐で切る。{名前: 形}。"""
    from build123d import Align, Cone, Pos

    sys.path.insert(0, str(ROOT / "cad/rotor/ocp"))
    import rotor as RO
    import valve_row as VR

    cone = Pos(0, 0, RO.Z0) * Cone(RO.bore_r(RO.Z0), RO.bore_r(RO.Z1), RO.Z1 - RO.Z0, align=(Align.CENTER, Align.CENTER, Align.MIN))
    out = {}
    for v in ("valve1", "valve2", "valve3"):
        c = Pos(VR.VALVES[v], 0, 0) * cone
        for k, s in parts.items():
            if k.startswith(f"{v}_knuckle_"):
                x = s - c
                out[k] = x.solids()[0] if len(x.solids()) == 1 else x
    return out


def exported(parts):
    """a103_export.py の結果 {名前: 形}。"""
    import bb34_u as B
    import bell_place as BP
    from build123d import export_brep, import_brep

    inp = WORK / "in"
    inp.mkdir(parents=True, exist_ok=True)
    for n in INPUTS:
        export_brep(parts[n], str(inp / f"{n}.brep"))
    (inp / "params.json").write_text(json.dumps({"x_end": B.X_END, "od": B.D + 2 * BP.WALL}))
    h = hashlib.sha256()
    for f in sorted(inp.iterdir()):
        if f.is_file():
            h.update(f.read_bytes())
    for s in SOURCES:
        h.update((ROOT / s).read_bytes())
    key = h.hexdigest()
    out = inp / "out"
    kf = out / "key.txt"
    if not (kf.exists() and kf.read_text() == key):
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
        r = subprocess.run(["uv", "run", "python", str(HERE / "a103_export.py"), str(inp)], cwd=ROOT, env=env, capture_output=True, text=True)
        print(r.stdout)
        if r.returncode:
            print(r.stderr)
            raise RuntimeError("a103_export.py failed")
        kf.write_text(key)
    else:
        print("a103 parts: inputs unchanged, read the previous result")
    names = json.loads((out / "names.json").read_text())
    return {n: import_brep(str(out / f"{n}.brep")) for n in names}


def parts(others):
    """[(名前, 形, 色)]。others: 組立の (名前, 形) の並び(全部)。色 None は、差し替える部品の色のまま。"""
    d = dict(others)
    out = [(k, v, None) for k, v in knuckles_cut(d).items()]
    for k, v in exported(d).items():
        new = k not in d
        col = None if (not new or k.startswith("Bb3_")) else SILVER
        out.append((k, v, col))
    print(f"a103 parts: {len(out)} ({sum(1 for k, _, _ in out if k in d)} replace, {sum(1 for k, _, _ in out if k not in d)} new: "
          f"{sorted(k for k, _, _ in out if k not in d)})")
    return out
