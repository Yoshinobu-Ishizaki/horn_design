"""第 4 植込の周辺だけを表示する(2026-12-05)。

- 第 4 植込: ケース(孔 6 個、valve_row.place_unit の valve4)と枝管 6 本(all_slides.valve4_knuckles、内径で切ったもの)。今のソースから作る。
- 第 4 のローターまわりの部品(rotor_assy の valve4: ローターは軸のカットの向きが第 1〜3 と違う rotor.FLAT_ROT_V4、
  回転子・ストッパーゴム・ストッパーは -90° 回したもの。中ブタ・バルブキャップは同じ)。
- 周辺の部品: 全体モデルを最後に表示したときの記録(--registry のフォルダ。既定は output/viewer_registry)から、外接箱が第 4 の部品の
  外接箱と NEAR = 3 mm 以内で重なるもの(植込・枝管そのものは除く)。距離の計算はしない(遅い。2026-12-05)。
- 重なりの検査は --check のときだけ。

    PYTHONDONTWRITEBYTECODE=1 uv run python cad/rotor/ocp/valve4_view.py [--registry DIR] [--check]
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import valve2_assy  # noqa: E402,F401  (import パスを整える)

NEAR = 3.0


def valve4_parts():
    import all_slides as A
    import valve_row as VR

    import rotor_assy as RA

    x0 = VR.VALVES["valve4"]
    case, _, _ = VR.place_unit(x0, knuckles=False)
    return [("valve4_case", case)] + list(zip(A.V4_NAMES, A.valve4_knuckles())) + [(n, s) for n, s, _ in RA.parts(["valve4"])]


def nearby(core, reg):
    from build123d import import_brep

    names = list(json.load(open(reg / "index.json"))["parts"])
    out = []
    for n in names:
        if n.startswith("valve4_") or any(k in n for k in ("rotor", "cap", "revolver", "stopper")):
            continue
        s = import_brep(str(reg / f"{n}.brep"))
        b = s.bounding_box()
        if any(b.min.X - NEAR <= c.bounding_box().max.X and c.bounding_box().min.X - NEAR <= b.max.X
               and b.min.Y - NEAR <= c.bounding_box().max.Y and c.bounding_box().min.Y - NEAR <= b.max.Y
               and b.min.Z - NEAR <= c.bounding_box().max.Z and c.bounding_box().min.Z - NEAR <= b.max.Z for _, c in core):
            out.append((n, s))  # 外接箱だけで選ぶ(距離の計算はしない)
    return out


def check(core):
    """ローターまわりの部品と、ケース・枝管・互いの重なり。"""
    d = dict(core)
    rp = [n for n in d if any(k in n for k in ("rotor", "cap", "revolver", "stopper"))]
    for n in rp:
        print(f"{n}: valid {d[n].is_valid}, volume {d[n].volume:.4f}")
    names = list(d)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if a not in rp and b not in rp:
                continue
            x = d[a] & d[b]
            v = x.volume if x is not None else 0.0
            if v > 1e-6:
                print(f"  overlap {a} x {b}: {v:.4f}")
    case = d["valve4_case"]
    for n in ("valve4_stopper",):
        print(f"{n} - case distance {d[n].distance_to(case):.4f}")


def main():
    from ocp_vscode import Camera

    from bope_claude_cad.viewer import show

    reg = Path(sys.argv[sys.argv.index("--registry") + 1]) if "--registry" in sys.argv else Path("output/viewer_registry")
    import rotor_assy as RA

    core = valve4_parts()
    near = nearby(core, reg)
    if "--check" in sys.argv:  # 重なりの検査は指示があるときだけ
        check(core)
    print(f"valve 4: {[n for n, _ in core]}")
    print(f"nearby (<= {NEAR:g} mm, from {reg}): {[n for n, _ in near]}")
    parts = core + near
    show(*[s for _, s in parts], names=[n for n, _ in parts],
         colors=[RA.COLORS.get(n[len("valve4_"):], "#4080d0") if any(k in n for k in ("rotor", "cap", "revolver", "stopper")) else "#c8a040" if n.startswith("valve4_") else "#d8b860" for n, _ in parts], reset_camera=Camera.KEEP)


if __name__ == "__main__":
    main()
