"""最後に組み立てた model_milano(output/viewer_registry)が、基準どおりにできているかを確かめる(2026-12-27 ユーザー指示)。

GitHub Actions(.github/workflows/build-model.yml)が、キャッシュの無い環境で組み立てた直後に動かす。1 つでも外れたら終了コード 1。

- 部品の名前が基準(tools/expected_parts.json)と過不足なく一致する
- どの部品も valid で、ソリッドの数・体積・範囲(箱)が基準と一致する
- B♭ 管・F 管の全長が目標に合っている

    OCP_HEADLESS=1 uv run python cad/model_milano/ocp/model_milano.py   # 先に組み立てる
    uv run python cad/model_milano/tools/check_model.py                  # 比べる
    uv run python cad/model_milano/tools/check_model.py --write          # 形をわざと変えたとき、基準を今の形に置き換える
"""

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
REG = Path(os.environ.get("OCP_VIEWER_REGISTRY") or ROOT / "output/viewer_registry")
EXPECTED = HERE / "expected_parts.json"
VOL_REL, VOL_ABS = 1e-3, 0.05  # 体積の許容差: 比 0.1 % と 0.05 mm³ の大きい方
BOX_TOL = 0.05  # 範囲(箱)の許容差 (mm)
LEN_TOL = 0.05  # 全長と目標の許容差 (mm)


def volume(shape):
    """高精度の体積(build123d の .volume は B スプライン面で最大 0.1% ほどずれる。bow_spline.solid_volume と同じ)。"""
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps

    pr = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape.wrapped, pr, 1e-6)
    return pr.Mass()


def measure_one(item):
    """(名前, {solids, volume, box}, valid か)"""
    from build123d import import_brep

    n, file = item
    s = import_brep(REG / file)
    ok, vol = bool(s.is_valid), volume(s)
    # 箱は面の上の点(三角形の頂点)で測る。bounding_box() は、曲面に貼った面(ベルの補強板など)で形より 0.4 ほど大きく出ることがあり、計算機によっても違う
    pts = [tuple(v) for v in s.tessellate(0.02, 0.1)[0]]
    box = [f(c) for f in (min, max) for c in zip(*pts, strict=True)]
    return n, {"solids": len(s.solids()), "volume": round(vol, 3), "box": [round(v, 3) for v in box]}, ok


def measure():
    """({名前: {solids, volume, box}}, valid でない部品の名前)"""
    from concurrent.futures import ProcessPoolExecutor

    items = [(n, info["file"]) for n, info in json.loads((REG / "index.json").read_text(encoding="utf-8"))["parts"].items()]
    with ProcessPoolExecutor(min(4, os.cpu_count() or 1)) as ex:
        res = list(ex.map(measure_one, items, chunksize=4))
    return {n: v for n, v, _ in res}, [n for n, _, ok in res if not ok]


def compare(got, want):
    """基準との違いの文の list。"""
    bad = [f"部品が無い: {n}" for n in want if n not in got] + [f"基準に無い部品: {n}" for n in got if n not in want]
    for n in got.keys() & want.keys():
        g, w = got[n], want[n]
        if g["solids"] != w["solids"]:
            bad.append(f"{n}: ソリッドの数 {g['solids']}(基準 {w['solids']})")
        if abs(g["volume"] - w["volume"]) > max(VOL_ABS, VOL_REL * abs(w["volume"])):
            bad.append(f"{n}: 体積 {g['volume']}(基準 {w['volume']})")
        d = max(abs(a - b) for a, b in zip(g["box"], w["box"], strict=True))
        if d > BOX_TOL:
            bad.append(f"{n}: 範囲が {d:.3f} mm 違う {g['box']}(基準 {w['box']})")
    return bad


def lengths():
    """[(管, 全長, 目標)]"""
    sys.path.insert(0, str(HERE))
    import bb_length as BB
    import f_length as FL
    import m_mouthpipe as MP

    bb = sum(p[2] for p in BB.parts()) + MP.wire().length + BB.MOUTHPIECE_OUT
    return [("B♭ 管", bb, BB.BB_TARGET), ("F 管", sum(p[2] for p in FL.parts()), FL.F_TARGET)]


def main():
    got, invalid = measure()
    bad = [f"valid でない: {n}" for n in invalid]
    if "--write" in sys.argv:
        if bad:
            sys.exit("\n".join(bad))
        EXPECTED.write_text("{\n" + ",\n".join(f"{json.dumps(n)}: {json.dumps(v)}" for n, v in sorted(got.items())) + "\n}\n", encoding="utf-8")
        print(f"{EXPECTED.relative_to(ROOT)}: {len(got)} 部品")
        return
    bad += compare(got, json.loads(EXPECTED.read_text(encoding="utf-8")))
    for name, v, target in lengths():
        print(f"{name} {v:.3f}(目標 {target:.3f}、差 {v - target:+.3f})")
        if abs(v - target) > LEN_TOL:
            bad.append(f"{name}の全長 {v:.3f} が目標 {target:.3f} から外れている")
    print(f"{len(got)} 部品、外れ {len(bad)} 件")
    if bad:
        sys.exit("\n".join(bad))


if __name__ == "__main__":
    main()
