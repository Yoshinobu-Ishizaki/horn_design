"""model202701(愛称 Pine)の組立を出す入口。model202611(Dahlia)を元にした、オリジナルの巻の F/B♭ フルダブル。

今あるもの:
- 第 1〜4 植込: 並びは Dahlia のまま(2026-12-27 ユーザー指示)。第 4 は口の使い方だけ違う(p_valve4)。
- 第 1〜3 の抜差: 第 1・第 2 は共通の部品。第 3 は model_milano と同じ新しい頭管と差し込み方(model_k が元)。
- ベル: bell03。回転 15°・傾き 4.5° は Dahlia と同じ。曲げの内側の円の中心の Y は −50(Dahlia は −60。model_k・model_milano に合わせる。2026-12-27 ユーザー指示)。
- 1番管・2番管: Dahlia と同じ型で描き直した(p_branch1)。
- F 管のループの、第 4 から第 1 まで(p_f_loop)。
- 主管抜差・F 管抜差(p_slides)と、第 3 から F 管抜差への F 管 3(p_f3_tube)。
- 第 3 から第 4 への F 管・B♭ 管の戻り(p_returns)。
- 第 4 から主管抜差への主管補助管(p_main_aux)と、吹込管(p_mouthpipe)。
- 第 4 のローター(p_rotor4)。基本姿勢は B♭ 管。
- 管の継ぎ目の桂(p_ferrules)。
- 第 1〜3 のローターまわり・レバー(model_milano の m_levers をそのまま使う)と、第 4 レバー(p_lever4)。
- ベルの補強板・支柱座・小指掛け、吹込管の補強管・補強板・支柱(p_fittings)、水抜き(p_water_key)。
- 第 1〜3 抜差の支柱と引手環(model_milano の m_slide_fittings)、管どうし・管とベルの支柱(p_braces)。
- マウスピースと、ベルのフチ巻(p_mouthpiece)。

    uv run python cad/model202701/ocp/model202701.py [--f]     # --f(--press4): 第 4 レバーを押し切った状態に(OpenB♭ なら F 管)
    uv run python cad/model202701/ocp/model202701.py --open-f  # 第 4 の連絡棒を反対側の腕につなぐ(離した時が F 管)。押し切りは --press4 も付ける
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (ROOT / "src", ROOT / "cad/valves/ocp", ROOT / "cad/bell03/tools", ROOT / "cad/bell03/ocp", ROOT / "cad/tubes/ocp", ROOT / "cad/bows/ocp", HERE, ROOT / "cad/model_milano/ocp"):
    if str(p) not in sys.path:
        sys.path.append(str(p))

from shape_cache import cached  # noqa: E402

V4_DX = 0.5  # 第 4 の軸の x を Dahlia(70)から +X へずらす量。F 第 1 の外管と、B♭ 管の戻りの桂の間を空ける(2026-12-29 ユーザー指示)
BELL_CENTER = (5.0, -50.0, 48.0)  # 曲げの内側の円の中心。X・Z は Dahlia と同じ

import valve4_knuckle  # noqa: E402
import valve_row  # noqa: E402

V4_X = valve_row.VALVE4_X + V4_DX
valve_row.VALVES["valve4"] = valve4_knuckle.X_VALVE4 = V4_X  # Pine だけの位置(共通のファイルは変えない)


def valves():
    """{名前: 形}: 第 1〜4 のケースと枝管。第 2・第 3 は Dahlia のまま、第 1 の右上と第 4 は p_valve4。"""
    import p_valve4
    from valve_row import build_row_cached

    out = {}
    for v, (case, ks, names) in build_row_cached().items():
        if v != "valve4":
            out |= {f"{v}_case": case} | dict(zip(names, ks))
    for n in ("valve1_knuckle_L2_135", "valve1_tube_F2_45"):  # 第 1 の右上(1 階・2 階)を差し替える
        del out[n]
    return out | p_valve4.valve1_upper_right() | p_valve4.parts()


def slides():
    """{名前: 形}: 第 1〜3 の B♭・F の抜差。奥まで差し込んだ位置。"""
    import model_milano

    return model_milano.slides()


def bell_matrix():
    """ベルの、設計の座標 → ワールドの 4×4 行列(list)。"""
    import bell_place as BP

    x, b, c = BELL_CENTER
    return BP.tilt_about_top_tangent(BP.placed_manual(b, c, x)[2], BP.TILT_DEG)[0].tolist()


def bell():
    import bell_place as BP
    import numpy as np

    info = cached("bell03_walls", BP.WALL, ROOT / "cad/bell03/ocp/bell03_surface.py", BP.build_bell)
    return {"bell03_bell_wall": BP.apply(info["bell"], np.array(bell_matrix()))}


def tubes(f=False):
    """{名前: 形}: 植込・抜差・管とローター(桂・支柱・レバーなどを除く)。"""
    import p_branch1
    import p_f3_tube
    import p_f_loop
    import p_main_aux
    import p_mouthpipe
    import p_returns
    import p_rotor4
    import p_slides

    return (valves() | slides() | bell() | p_branch1.branches() | p_f_loop.parts() | p_slides.slides() | p_f3_tube.parts() | p_returns.parts() | p_main_aux.parts() | p_mouthpipe.parts()
            | p_rotor4.parts("F" if f else "Bb"))


def build(press4=False, open_f=False):
    """{名前: 形}: 組立の全部。press4: 第 4 レバーを押し切る。open_f: 離した時が F 管のつなぎ方。"""
    import m_levers
    import m_slide_fittings
    import p_braces
    import p_ferrules
    import p_fittings
    import p_lever4
    import p_mouthpiece
    import p_water_key

    out = tubes(press4 != open_f) | p_ferrules.parts() | m_levers.parts() | p_lever4.parts(1.0 if press4 else 0.0, open_f)
    out |= m_slide_fittings.parts(out)
    out |= p_fittings.parts(out) | p_braces.parts(out)  # 吹込管は、水抜きの孔をあける前の形で
    out |= p_water_key.parts(out)
    return out | p_mouthpiece.bell_rim() | p_mouthpiece.mouthpiece()  # 表示のベルは、最後にリムを切ったものへ差し替える


def main():
    from ocp_vscode import Camera

    from claude_cad.viewer import show

    items = build(bool({"--f", "--press4"} & set(sys.argv)), "--open-f" in sys.argv)
    show(*items.values(), names=list(items), reset_camera=Camera.KEEP)


if __name__ == "__main__":  # モジュール名をそろえる(shape_cache の依存の名前が変わらないように)
    import model202701

    model202701.main()
