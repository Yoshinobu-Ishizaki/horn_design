"""主管抜差の桂と外管(管体組立のレベル、2026-12-02)。

桂: 主管頭(main_bow、U 字管)と中管 1・2 の継ぎ目に、L10 の片側飾りの桂。作り方は F管抜差の頭と同じ(f_slide_fit.bow_ferrules:
  飾りの側を U 字管へ、U 字管に 4、中管の側に 6)。
外管(cad/tubes/ocp/outer_tube.py: 外径 13.6 / 内径 12.8、片端につば): 中管 1・2 にかぶせる(作り方は f_slide_fit.outers)。
  - つばの側の端面を、桂の中管側の端面にそろえる。
  - 反対側は、中管の先と次の管の間のすき間(中管 1 → 主管補助管 2、中管 2 → 吹込管)を通り越して、次の管に OVERLAP = 4 かぶる。
    次の管の端 = その芯線の、中管の先に近い方の端。外管の長さ = 桂の端面から次の管の端までの軸方向の距離 + OVERLAP。
  桂の位置は主管頭の芯線から取るので、主管頭・中管が動けば外管も追従する。

    uv run python cad/model202611/body_assy/main_slide/ocp/main_slide_fit.py [--check]
表示は F管抜差の頭の桂までの組立(f_slide_fit.hook)に足す。--check は表示せず、桂・外管と相手の管・近くの部品との距離と重なりを出す。
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "model202611")))
import model_paths  # noqa: E402

ROOT = model_paths.add()

MAIN_BOW_ENDS = {
    "ferrule_mbow_1": ("main_bow_centerline", 0.0, ("main_bow_wall", "main_slide_inner_tube")),
    "ferrule_mbow_2": ("main_bow_centerline", 1.0, ("main_bow_wall", "main_slide_inner_tube2")),
}
# 外管: 名前 → (桂, 中管, 次の管の芯線, 次の管)
OUTERS = {
    "main_slide_outer_tube1": ("ferrule_mbow_1", "main_slide_inner_tube", "main_aux2_centerline", "main_aux2_wall"),
    "main_slide_outer_tube2": ("ferrule_mbow_2", "main_slide_inner_tube2", "mouthpipe_centerline", "mouthpipe_wall"),
}
FERRULE_COLOR, OUTER_COLOR = "#d4b060", "#c8c8c8"


def hook(M, branch, others):
    import f_slide_fit as FS

    branch, p0, n0, c0 = FS.hook(M, branch, others, check=False)
    parts = dict(list(others) + list(zip(n0, p0)))
    js = FS.bow_joints(parts, MAIN_BOW_ENDS)
    fs = FS.bow_ferrules(js)
    p0, n0, c0 = p0 + [s for _, s in fs], n0 + [n for n, _ in fs], c0 + [FERRULE_COLOR] * len(fs)
    parts.update(fs)
    os_ = FS.outers(parts, js, OUTERS)
    FS.report_outers(os_)
    if "--check" in sys.argv:
        import valve12_ferrules as VF

        allp = list(others) + list(zip(n0, p0))
        VF.check(fs, js, [x for x in allp if x[0] not in js])
        FS.check_outers(os_, allp, OUTERS)
        raise SystemExit(0)
    # 1番管と 2番管をつなぐ桂(2026-12-05、branch2/ocp/ferrule_branch12.py)
    import ferrule_branch12 as BF

    bf, bfi = BF.parts(M)
    BF.report(bf, bfi)
    # 桂と吹込管の間の支柱(2026-12-12、f_slide/ocp/f_slide_braces.py の LATE_BRACES)
    import f_slide_braces as FBR

    lb_, lbi = FBR.parts({**dict(list(others) + list(zip(n0, p0))), **dict(bf), **{k: x for k, x, _ in os_}},
                         {k: (i["e"], i["t"], i["length"]) for k, _, i in os_}, table=FBR.LATE_BRACES, b2b={}, b2b_cyl={}, tube_bell={}, cross={}, bow_self={}, par={})
    FBR.report(lb_, lbi)
    # 主管抜差の外管 1 と F管1 の支柱(2026-12-12)
    o1 = next((x, i) for k, x, i in os_ if k == "main_slide_outer_tube1")
    msb, msi = FBR.ms1_f1_parts(dict(list(others) + list(zip(n0, p0)))["f_route_r_centerline"], o1[1]["e"], o1[1]["t"], o1[1]["length"])
    FBR.report_ms1(msb, msi)
    lb_ = lb_ + msb
    # ベルと 1番管の継ぎ目の桂(2026-12-05、branch2/ocp/ferrule_bell_branch1.py)
    import ferrule_bell_branch1 as FB

    fb, fbi = FB.parts(M)
    FB.report(fb, fbi)
    bf += fb
    # ローターまわりの部品(2026-12-05、cad/rotor/ocp/rotor_assy.py): 第 1〜4 植込に(第 4 は向きが違う)
    import rotor_assy as RA

    ra = RA.parts()
    p0, n0, c0 = p0 + [s for _, s, _ in ra], n0 + [n for n, _, _ in ra], c0 + [c for _, _, c in ra]
    # レバーのベアリングと連絡棒(第 1〜3)、第 4 レバーの組(2026-12-06、cad/lever_bearing/ocp/bearing_on_valve2.py)
    sys.path.insert(0, str(ROOT / "cad/lever_bearing/ocp"))
    import bearing_on_valve2 as BV

    lb = BV.parts()
    d0 = dict(zip(n0, p0))
    l4, _, _, _ = BV.lever4_parts(d0["lever4_centerline"], {k: d0[k] for k in ("bb_return_centerline", "bb_return_wall")})
    lb += [(n, x) for n, x in l4 if n != "lever4_centerline_to_bearing"]
    p0, n0, c0 = p0 + [x for _, x in lb], n0 + [n for n, _ in lb], c0 + ["#c8c8c8"] * len(lb)
    return (branch, p0 + [s for _, s, _ in os_] + [s for _, s in bf] + [s for _, s in lb_], n0 + [k for k, _, _ in os_] + [n for n, _ in bf] + [n for n, _ in lb_],
            c0 + [OUTER_COLOR] * len(os_) + [FERRULE_COLOR] * len(bf) + FBR.colors(lb_))


def main() -> None:
    import assy_with_valves as AW

    AW.main(hook=hook)


if __name__ == "__main__":
    main()
