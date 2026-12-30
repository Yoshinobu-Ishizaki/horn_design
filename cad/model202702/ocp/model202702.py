"""model202702(愛称 Hop)の組立を出す入口。ガイヤー(K モデル)の左右反対の並びの、F/B♭ フルダブル(2026-12-30 ユーザー指示)。

+Z から見て左から V3・V2・V1・V4。V4 の V1 の側の枝管は 2 階とも左を向いて V1 に直結する。
- 息の道(B♭): 吹込管 → 主管抜差 → 主管補助管 → V4 2 階(左下 → 左上)→ V1・V2・V3 → B♭ の戻りの抜差(h_bb_return)→ V4 1 階(右下 → 右上)→ 2番管・1番管(h_branch1)→ ベル
- 息の道(F): V4 2 階(左下 → 右下)→ F 管(h_f_tubes)→ V3・V2・V1 → V4 1 階(左上 → 右上)→ 2番管・1番管 → ベル
- Pine(model202701)と共通の物: ベルと植込の位置、第 1〜3 の抜差、主管抜差・F 管抜差、主管補助管、V3 の側の F 管、レバー。Pine のモジュールをそのまま使い、
  違う値だけを下の「Hop だけの値」で差し替える(Pine が valve_row の第 4 の位置を差し替えるのと同じやり方。Pine のファイルは変えない)。

    uv run python cad/model202702/ocp/model202702.py [--f] [--open-f]     # 引数の意味は model202701 と同じ
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for _p in (HERE, ROOT / "cad/model202701/ocp"):
    if str(_p) not in sys.path:
        sys.path.append(str(_p))

import model202701 as pine  # noqa: E402  (import のパスを足し、第 4 の軸の x を決める)

# Hop だけの値
import p_branch1  # noqa: E402
import p_mouthpipe  # noqa: E402
import p_slides  # noqa: E402

p_branch1.ALONG, p_branch1.SOLVED = 172.0, HERE / "solved/branch1.json"  # 1番管がベルに沿う長さ。Pine は 240。2番管が U 字で長い分、早くベルから離して短くする
p_mouthpipe.LENGTH, p_mouthpipe.SOLVED = 539.948, HERE / "solved/mouthpipe.json"  # B♭ 管の全長が目標になる長さ(tools/bb_length.py の「吹込管の目標」)
p_slides.HEAD_X["f_slide"] = 51.0  # F 管抜差の頭の継ぎ目の x。Pine は 39.38


def valves():
    """{名前: 形}: 第 1〜4 のケースと枝管。"""
    import h_valve4
    from valve_row import build_row_cached

    out = {}
    for v, (case, ks, names) in build_row_cached().items():
        if v != "valve4":
            out |= {f"{v}_case": case} | dict(zip(names, ks))
    for n in ("valve1_knuckle_L2_135", "valve1_tube_F2_45"):  # 第 1 の右上(1 階・2 階)を差し替える
        del out[n]
    return out | h_valve4.valve1_upper_right() | h_valve4.parts()


def tubes(f=False):
    """{名前: 形}: 植込・抜差・管とローター。"""
    import h_bb_return
    import h_branch1
    import h_f_tubes
    import h_rotor4
    import p_f3_tube
    import p_main_aux

    return (valves() | pine.slides() | pine.bell() | h_branch1.branches() | h_bb_return.parts() | h_f_tubes.parts() | p_slides.slides() | p_f3_tube.parts()
            | p_main_aux.parts() | p_mouthpipe.parts() | h_rotor4.parts("F" if f else "Bb"))


def build(press4=False, open_f=False):
    """{名前: 形}: 組立の全部。press4: 第 4 レバーを押し切る。open_f: 離した時が F 管のつなぎ方。"""
    import h_ferrules
    import m_levers
    import m_slide_fittings
    import p_lever4
    import p_mouthpiece

    out = tubes(press4 != open_f) | h_ferrules.parts() | m_levers.parts() | p_lever4.parts(1.0 if press4 else 0.0, open_f)
    out |= m_slide_fittings.parts(out)
    return out | p_mouthpiece.bell_rim() | p_mouthpiece.mouthpiece()


def main():
    from ocp_vscode import Camera

    from claude_cad.viewer import show

    items = tubes("--f" in sys.argv) if "--tubes" in sys.argv else build(bool({"--f", "--press4"} & set(sys.argv)), "--open-f" in sys.argv)
    show(*items.values(), names=list(items), reset_camera=Camera.KEEP)


if __name__ == "__main__":  # モジュール名をそろえる(shape_cache の依存の名前が変わらないように)
    import model202702

    model202702.main()
