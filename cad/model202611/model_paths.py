"""model202611(2026-11 に設計中のホルン)のスクリプトが使う import パス。

フォルダの深さによらず、このファイルの場所からリポジトリのルートと各部品のフォルダを決める。
各スクリプトの冒頭(ルートの決め方とパス):

    HERE = Path(__file__).resolve().parent
    sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "model202611")))
    import model_paths  # noqa: E402

    ROOT = model_paths.add()

構成(組立のレベルごと。2026-11-25):
    bb_length/              Bb 管の全長の集計(モデル全体)
    valve_assy/             植込組立: 植込みどうしをつなぐ管
        bb34/               第 3〜第 4 の U・直管・L 字管
        bb_return/          Bb の戻り(Bb抜差組立: 中管・U・山形管)
        ferrules/           植込みどうしの継ぎ目の桂
        f2_slide/           F第2抜差組立(頭の指掛け座・指掛けリング)
        bb2_slide/          Bb第2抜差組立(頭の指掛け座・棒・指掛けリング)
        a103_parts/         model_a103 の部品への差し替え(第 1〜3 のレバーまわり・第 3 抜差・水抜き。2026-12-19)
    body_assy/              管体組立: ベルに沿う管
        branch2/            1番管の L 字管・(外した)2番管
        main_aux_tube/      主管補助管 1・2
        main_slide/         主管抜差・主管頭・その桂と外管
        mouthpipe/          吹込管
        f_slide/            F管抜差(仮)・頭の桂
        mouthpiece/         マウスピースの差し込み(形は cad/mouthpiece)
    bell_assy/              朝顔1番管組立: ベル(+ 1番管)に付く部品(ベルスクリューの支柱座など)
共通の部品(植込み cad/valves、ベル cad/bell03、bellscrew、bows、tubes、mouthpiece、lever_base、lever_holder、lever、rotor)は cad/ の直下のまま。
"""

from __future__ import annotations

import sys
from pathlib import Path

MODEL = Path(__file__).resolve().parent
ROOT = MODEL.parents[1]

PARTS = {
    "bb_length": MODEL / "bb_length",
    "bb34": MODEL / "valve_assy/bb34",
    "bb_return": MODEL / "valve_assy/bb_return",
    "branch2": MODEL / "body_assy/branch2",
    "main_aux_tube": MODEL / "body_assy/main_aux_tube",
    "main_slide": MODEL / "body_assy/main_slide",
    "mouthpipe": MODEL / "body_assy/mouthpipe",
    "f_slide": MODEL / "body_assy/f_slide",
    "mouthpiece": MODEL / "body_assy/mouthpiece",
    "bell_assy": MODEL / "bell_assy",
    "ferrules": MODEL / "valve_assy/ferrules",
    "f2_slide": MODEL / "valve_assy/f2_slide",
    "bb2_slide": MODEL / "valve_assy/bb2_slide",
    "a103_parts": MODEL / "valve_assy/a103_parts",
}
COMMON = ["cad/rotor/ocp", "cad/lever_base/ocp", "cad/lever_holder/ocp", "cad/lever/ocp", "cad/mouthpiece/ocp", "cad/bellscrew/ocp", "cad/valves/ocp", "cad/bows/ocp", "cad/bell03/ocp", "cad/bell03/tools", "cad/tubes/ocp", "src"]


def part(name: str) -> Path:
    """部品のフォルダ(例: part("mouthpipe") / "worklog.md")。"""
    return PARTS[name]


def dirs() -> list[Path]:
    """import に使うフォルダ: 各部品の ocp・tools と、共通の部品。モジュール名の重なりはない(2026-11-25 確認)。"""
    out = [p / s for p in PARTS.values() for s in ("ocp", "tools") if (p / s).is_dir()]
    return out + [ROOT / c for c in COMMON]


def add() -> Path:
    """dirs() を sys.path の先頭へ(すでにあれば足さない)。戻り値はリポジトリのルート。"""
    for d in reversed(dirs()):
        if str(d) not in sys.path:
            sys.path.insert(0, str(d))
    return ROOT
