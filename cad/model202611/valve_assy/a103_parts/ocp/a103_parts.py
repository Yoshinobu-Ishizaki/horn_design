"""model202611 の部品を model_a103 のものに差し替える(2026-12-19 ユーザー指示「model202611について、1-3レバーや回転子などを
a103のものに差し替え。F,Bb第3抜差も差し替え。それで全体を表示する」「吹込み管に水抜きもつける。水抜きはBb迂回のU字管にもつける」)。

- 第 1〜3 のレバー支持台・レバーホルダ・レバー 1〜3・ベアリングと連絡棒・回転子・レバーの軸のナット(a103 と同じ形)
- 第 1〜3 の枝管: 植込の内面より内側へ飛び出した分を、ローターの範囲の内面の円錐で切り取る(a103 と同じ)
- B♭ 第 3 抜差(中管 −10 とムダ管、差し込んだ姿)、F・B♭ 第 3 の頭管の底の支柱、B♭ 第 3 の 2 つの桂の支柱
- 水抜き: 吹込管(a103 と同じ作り・決め方)と、bb34 の U の一番低い所(吹込管の入口の直線が 20° 上がる構えでの下)
第 4 の植込・第 4 レバーは 202611 のまま(a103 とは並びが違う)。ただし第 4 の回転子の高さ・ザグリは第 1〜3 に合わせ、連絡棒は真っ直ぐ(valve4_like_123)。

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
           "cad/model_a103/mouthpipe_assy/ocp/mouthpipe_assy.py", "cad/model_a103/ocp/valve4.py", "cad/lever/ocp/lever2.py",
           # 第 3 抜差(slide3_parts)の形を決めるもの。抜けていて、頭管を変えても前の形を読んでいた(2026-12-27)
           "cad/valves/ocp/bb_slide.py", "cad/valves/ocp/f_slide.py", "cad/valves/ocp/valve3_bb3_slide.py", "cad/valves/ocp/valve3_f3_slide.py",
           "cad/bows/ocp/f3bow_slide.py", "cad/bows/ocp/b3bow_slide.py", "cad/bows/ocp/bow_spline.py", "cad/model202611/body_assy/f_slide/ocp/f_slide_braces.py")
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


REVOLVER4_EXTRA = 2.5  # 第 4 の回転子も第 1〜3(a103 の REVOLVER123_EXTRA)と同じだけ高く
REVOLVER4_CBORE = (8.0, 2.5)  # 第 4 の回転子の中央の円筒のザグリ(第 1〜3 と同じ)


def valve4_like_123(parts):
    """第 4 の回転子・レバー 4 の組を、第 1〜3 に合わせる(2026-12-20 ユーザー指示「第4の回転子の中心部ボスの高さとザグリも1-3とあわせる。
    高さが変わるのでレバー4の末端の長さも変更する。ベアリングにカットが入れば連絡棒は真っ直ぐでも回転子との干渉はないのでは?」)。
    - 回転子: 上端 Z1 を +REVOLVER4_EXTRA、中央の円筒の先端の面にザグリ REVOLVER4_CBORE(置き方は 202611 の第 4 と同じ)。
    - 第 4 のベアリング・連絡棒・レバー 4: bearing_on_valve2.lever4_parts を、Z1 を上げた回転子で作り直す(玉は +2.5)。
      レバー 4 の末端の Z に平行な直線 END_LINE を +2.5(スプラインはそのまま)、連絡棒はくの字をやめて真っ直ぐ(_link_shapes)。
    {名前: 形}。"""
    from build123d import Align, Cylinder, Pos, Rot

    for d in ("cad/rotor/ocp", "cad/lever_bearing/ocp", "cad/lever/ocp"):
        sys.path.insert(0, str(ROOT / d))
    import bearing_on_valve2 as BV
    import lever4 as L4
    import revolver as RV
    import rotor as R

    z1, el, lk = RV.Z1, L4.END_LINE, BV._link4_shapes
    base0 = Rot(0, 0, R.FLAT_ROT_V4) * RV.revolver(opposite=True)
    try:
        RV.Z1, L4.END_LINE = z1 + REVOLVER4_EXTRA, el + REVOLVER4_EXTRA
        BV._link4_shapes = lambda la, lb: (*BV._link_shapes(la, lb), 0.0)  # 真っ直ぐな連絡棒
        rv = RV.revolver(opposite=True) - Pos(0, 0, RV.Z1 - REVOLVER4_CBORE[1]) * Cylinder(
            REVOLVER4_CBORE[0] / 2, REVOLVER4_CBORE[1] + 1, align=(Align.CENTER, Align.CENTER, Align.MIN))
        rv = Rot(0, 0, R.FLAT_ROT_V4) * (rv.solids()[0] if len(rv.solids()) == 1 else rv)
        l4, _, c4, b4 = BV.lever4_parts(parts["lever4_centerline"], {k: parts[k] for k in ("bb_return_centerline", "bb_return_wall")})
    finally:
        RV.Z1, L4.END_LINE, BV._link4_shapes = z1, el, lk
    # 置き方: 202611 の第 4 の回転子(植込の軸 x へ平行移動)と同じ。z の下端・x・y の中心を元の形にそろえる
    o, b0 = parts["valve4_revolver"].bounding_box(), base0.bounding_box()
    out = {"valve4_revolver": Pos(o.center().X - b0.center().X, o.center().Y - b0.center().Y, o.min.Z - b0.min.Z) * rv}
    nb = out["valve4_revolver"].bounding_box()
    print(f"valve4 revolver: z {o.min.Z:.3f}..{o.max.Z:.3f} -> {nb.min.Z:.3f}..{nb.max.Z:.3f}, counterbore D {REVOLVER4_CBORE[0]:g} x {REVOLVER4_CBORE[1]:g}; "
          f"bearing balls A {[round(float(v), 3) for v in c4]}, B {[round(float(v), 3) for v in b4]}; straight link")
    out.update({n: x for n, x in l4 if n != "lever4_centerline_to_bearing"})
    return out


def parts(others):
    """[(名前, 形, 色)]。others: 組立の (名前, 形) の並び(全部)。色 None は、差し替える部品の色のまま。"""
    d = dict(others)
    out = [(k, v, None) for k, v in knuckles_cut(d).items()]
    out += [(k, v, None) for k, v in valve4_like_123(d).items()]
    for k, v in exported(d).items():
        new = k not in d
        col = None if (not new or k.startswith("Bb3_")) else SILVER
        out.append((k, v, col))
    print(f"a103 parts: {len(out)} ({sum(1 for k, _, _ in out if k in d)} replace, {sum(1 for k, _, _ in out if k not in d)} new: "
          f"{sorted(k for k, _, _ in out if k not in d)})")
    return out
