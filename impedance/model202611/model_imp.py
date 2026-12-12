"""model202611 の Bb 管・F 管の入力インピーダンスを、CAD の芯線の長さで組んだメンズールで計算する。

構成(マウスピース側から。長さは cad/model202611/bb_length/bb_lengths.csv、先に make_lengths.py で今の CAD から作り直す):
- マウスピース: impedance/mouthpiece のカップ関数の base(MOUTHPIECE。2026-11-29 に RefMP から)。x = 0〜64(飛び出し 46 + 差込 18)。出口 ⌀6.5。
- 吹込管: CAD の芯線の長さ(太い端 → 入口の端面、差込 18 を含む)。内径は mouthpipe_try.bore(シャンク 8.4 → 7.86、
  マウスピースの出口から log 型 s = mouthpipe_try.LOG_S(2026-11-29 に 1.75 → 2.0) で 450 で ⌀12、その先 ⌀12)。差込の 18 mm はマウスピースが占めるので、出口から先だけを使う。
- 抜差の隙間(吹込管の太い端と中管 2 の間、補助管 2 と中管 1 の間): 長さ 1 の ⌀12.8(外管の内径。中管の内径は 12.0、外径 12.8)。
- 主管抜差・主管頭・補助管・第 4・Bb 戻り・ローター通過・bb34: ⌀12.0。
- 1番管の L 字管 + 1番管 + ベル: bell03 のメンズール(cad/bell03/tools/make_mensur.diameter、L はリムから、X_END の先は ⌀12)。
  CAD と同じく、リムから bell + branch1 + branch1_L の長さまで(末端 ⌀12.179、第 4 の枝管 ⌀12.0 との段もそのまま)。
- F 管: 第 4 の 2 階(v4_2f)とベル側の間に F 迂回路を足す。長さは CAD の芯線(viewer_registry: 左 f_route、
  F管抜差の中管 1・2 は f_slide_inner の LEN1・LEN2、U は f_slide_bow、右 f_route_r)と隙間 2 か所(⌀12.8、各 1)。
  第 4 の中の通り道の違いは入れていない(Bb と同じ)。

右手補正(220 mm)、calcimp 0〜1500 Hz、24 ℃、a' = 442 Hz は impedance/bell01・bell03 と同じ。
右手補正はベル側(1番管の L 字管〜リム)だけに掛けてから、残りの行とつなぐ(段差を変換に通さない。bell_right_hand)。

    uv run python impedance/model202611/model_imp.py   # 計算に使った .men は out/ と、このフォルダ(model202611_Bb.men・model202611_F.men)に出す
"""

from __future__ import annotations

import csv
import json
import shutil
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "cad/model202611"))
import model_paths  # noqa: E402

model_paths.add()
sys.path.insert(0, str(ROOT / "impedance/mouthpipe"))
import compare_peaks as CP  # noqa: E402  (I = bell01 の intonation、peaks_db、RefHorn の行)
import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location("bell03_make_mensur", ROOT / "cad/bell03/tools/make_mensur.py")
BM = importlib.util.module_from_spec(_spec)  # bell03 のメンズール。名前で import すると bell01 の make_mensur(compare_peaks 経由)と取り違える
_spec.loader.exec_module(BM)
import mouthpipe_try as MT  # noqa: E402

sys.path.insert(0, str(ROOT / "impedance/mouthpiece"))
import cup as CUP  # noqa: E402
from build123d import import_brep  # noqa: E402

I = CP.I  # noqa: E741
LENGTHS = ROOT / "cad/model202611/bb_length/bb_lengths.csv"
REG = ROOT / "output/viewer_registry"
OUT = HERE / "out"
D_GAP = 12.8  # 抜差の外管の内径(隙間の径)
D_TUBE = 12.0
MP_ROWS = 41  # RefHorn のサンプルの行 0〜40 がマウスピース RefMP(x = 0〜64)
# マウスピース(2026-11-29 から): impedance/mouthpiece のカップ関数の base(sweep_cup.BASE。振り幅の真ん中の中間型)。リムの内径 ⌀21.37、容積は README
MOUTHPIECE = dict(Lc=28.0, Rc=17.6 / 2, Rt=4.5 / 2, ang0=-3.0, beta=0.52, R=2.0, s_bb=0.0)
STEP = 2.0  # 吹込管・ベルの円錐の刻み (mm)
N_SHOW = 16


# モデルを変える前に、決めた長さで計算するための置き換え(bb_lengths.csv の id → 長さ)。モデルを変えて make_lengths.py を回したら空に戻す。
# 2026-11-29: ローターのポートの定義で全長が 22.903 短くなったので、主管抜差の中管を +11.0 ずつ(28 → 39、43 → 54)。
# 吹込管は上流が動くと形が変わるが、モデルを変えるまでは今の長さのまま。
PLANNED: dict[str, float] = {}  # 2026-11-29 の主管抜差 39・54 はモデルに入れた


def lengths() -> dict[str, float]:
    with open(LENGTHS, encoding="utf-8") as f:
        L = {r["id"]: float(r["length_mm"]) for r in csv.DictReader(f)}
    for k, v in PLANNED.items():
        print(f"planned: {k} {L[k]:.3f} -> {v:.3f}")
        L[k] = v
    return L


def cyl(length, d=D_TUBE, label=""):
    return [(d, d, float(length), label)] if length > 0 else []


def profile(fn, a, b, label):
    """径の関数 fn を区間 a → b(芯線の長さ)で刻み STEP の円錐の行に(a > b なら逆向き)。"""
    n = max(1, int(np.ceil(abs(b - a) / STEP)))
    s = np.linspace(a, b, n + 1)
    d = fn(s)
    return [(float(d[i]), float(d[i + 1]), float(abs(s[i + 1] - s[i])), label) for i in range(n)]


def f_detour() -> list:
    import f_slide_inner as FS

    left = import_brep(str(REG / "f_route_centerline.brep")).length
    right = import_brep(str(REG / "f_route_r_centerline.brep")).length
    bow = import_brep(str(REG / "f_slide_bow_centerline.brep")).length
    rows = cyl(left, label="F route left") + cyl(1.0, D_GAP, "F slide gap") + cyl(FS.LEN1 + bow + FS.LEN2, label="F slide")
    return rows + cyl(1.0, D_GAP, "F slide gap") + cyl(right, label="F route right")


def refmp_rows() -> list:
    up = I.read_refhorn()[:MP_ROWS]
    assert abs(sum(r[2] for r in up) - 64.0) < 1e-6
    return [(df, db, r, "RefMP") for df, db, r, _ in up]


def cup_rows() -> list:
    """impedance/mouthpiece のカップ関数のマウスピース(振り幅の真ん中の base、バックボアは単純なテーパー)。長さ 64、出口 ⌀6.5。"""
    c = CUP.Cup(**MOUTHPIECE)
    rows = CUP.mp_rows(c)
    assert abs(sum(r[2] for r in rows) - 64.0) < 1e-6
    return rows


def bb_rows(L: dict[str, float], mp: list | None = None) -> tuple[list, list]:
    """(マウスピース〜第 4 の 2 階まで, 1番管の L 字管〜ベル)。F 迂回路はこの間に入る。mp: マウスピースの行(None なら RefMP。
    impedance/mouthpiece の sweep は先頭の MP_ROWS 行を捨てて自分のマウスピースに置き換えるので、既定は RefMP のまま)。"""
    lmp = L["mouthpipe"]
    rows = list(refmp_rows() if mp is None else mp)
    rows += profile(lambda s: MT.bore(s), MT.SHANK_LEN, lmp, "mouthpipe")  # 入口の端面からの長さで、差込の先から太い端まで
    rows += cyl(L["mouthpipe_gap"], D_GAP, "mouthpipe gap")
    for k in ("main_slide_inner2", "main_bow", "main_slide_inner"):
        rows += cyl(L[k], label=k)
    rows += cyl(L["main_slide_gap"], D_GAP, "main slide gap")
    for k in ("main_aux2", "main_aux1", "v4_1f", "v4_f1_315_U", "bb_return", "valves321", "bb34_L", "bb34_straight", "bb34_U", "v4_2f"):
        rows += cyl(L[k], label=k)
    l_end = L["bell"] + L["branch1"] + L["branch1_L"]
    tail = profile(lambda s: BM.diameter(np.minimum(s, BM.X_END)), l_end, 0.0, "branch1 + bell03")
    assert abs(BM.X_END - 1450.0) < 1e-9 and abs(tail[-1][1] - 300.0) < 0.01, "bell03 のメンズールでない"
    return rows, tail


def bell_right_hand(tail) -> list:
    """ベル側(1番管の L 字管〜リム)だけに右手補正を掛けた行。右手補正(開口から HAND_L)はこの区間の中で終わり、ここには径の段差がない。
    全体に掛けると、変換(メンズール → XY → メンズール)が段差を表せず、段差の次の行全体をテーパーにしてしまう
    (⌀12.8 の隙間の先の 425 mm が 12.8 → 12.0 のテーパーになった、2026-11-29)。"""
    assert sum(r[2] for r in tail) > I.HAND_L
    men = OUT / "bell_tail.men"
    I.write_men(men, "bell_tail", tail)
    rows = []
    for line in I.with_right_hand(men).read_text().splitlines()[1:]:
        c = line.split(",")
        if len(c) >= 3 and float(c[2]) > 0:
            rows.append((float(c[0]), float(c[1]), float(c[2]), "branch1 + bell03 (right hand)"))
    assert abs(sum(r[2] for r in rows) - sum(r[2] for r in tail)) < 0.01 and abs(rows[0][0] - tail[0][0]) < 1e-3
    return rows


def run(name: str, rows) -> list[dict]:
    """右手補正済みの行で calcimp と imppeak(右手補正はここでは掛けない)。"""
    men = OUT / f"{name}.men"
    I.write_men(men, name, rows)
    f, db = CP.peaks_db(men)
    shutil.copyfile(men, HERE / men.name)  # 計算に使ったメンズール(右手補正済み)を README から引けるよう、git 管理のフォルダにも置く
    key = "F" if name.endswith("F") else "Bb"
    return [{"n": n, "note": nm, "f": float(fr), "cents": float(ct), "dB": float(db[n - 1])} for n, nm, fr, ct in I.cents_vs_series(f, key)]


def main() -> None:
    OUT.mkdir(exist_ok=True)
    L = lengths()
    mp = cup_rows()
    head, tail = bb_rows(L, mp)
    fdet = f_detour()
    total_cad = sum(L.values())
    total_bb = sum(r[2] for r in head + tail)
    total_f = sum(r[2] for r in fdet)
    print(f"Bb: mensur {total_bb:.3f} mm, CAD (bb_lengths.csv) {total_cad:.3f} mm, diff {total_bb - total_cad:+.6f}; "
          f"mouthpipe {L['mouthpipe']:.3f} (log s {MT.LOG_S:g}); F detour {total_f:.3f} mm")
    tail_rh = bell_right_hand(tail)
    res = {"Bb": run("model202611_Bb", head + tail_rh), "F": run("model202611_F", head + fdet + tail_rh)}

    ref = json.loads((ROOT / "impedance/mouthpipe/result_peaks.json").read_text())["ref"]["peaks"]  # bell03 の計算(上流は RefHorn)
    out = {"total_bb": total_bb, "total_cad": total_cad, "planned": PLANNED, "mouthpiece": MOUTHPIECE, "rim_D": mp[0][0], "f_detour": total_f, "mouthpipe_len": L["mouthpipe"], "log_s": MT.LOG_S, "peaks": res}
    (HERE / "result_model.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    lines = [f"Bb total {total_bb:.3f} mm (CAD {total_cad:.3f}), F detour {total_f:.3f} mm, mouthpipe {L['mouthpipe']:.3f} mm (log s = {MT.LOG_S:g})"]
    for key, nref in (("Bb", 6), ("F", 8)):
        a = {e["n"]: e for e in res[key]}
        b = {e["n"]: e for e in ref[key]}
        lines.append(f"\n{key} horn, right hand (f' = partial {nref}: {a[nref]['cents']:+.1f} cents)")
        lines.append(" n  note      Hz   cents  vs f'     dB |  bell03 calc: cents     dB")
        for n in range(1, N_SHOW + 1):
            lines.append(f"{n:2d}  {a[n]['note']:5s} {a[n]['f']:8.2f} {a[n]['cents']:+7.1f} {a[n]['cents'] - a[nref]['cents']:+6.1f} {a[n]['dB']:6.2f} | "
                         f"{b[n]['cents']:+18.1f} {b[n]['dB']:6.2f}")
    text = "\n".join(lines)
    print(text)
    (HERE / "model_imp.txt").write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
