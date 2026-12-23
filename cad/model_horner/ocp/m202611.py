"""model202611(Dahlia)の部品の作り方を借りる間だけ、import のパスを足す(2026-12-21)。

shape_cache はキャッシュを使ってよいかを、作るときに読んだ定数((「val」, モジュール名, 名前))を引き直して決める(cad/valves/ocp/shape_cache._resolve:
まず sys.modules、なければ import)。借りたモジュールを出るときに捨てると、判定のときに引けずに「変わった」となり、毎回作り直しになる
(2026-12-21 に model_horner の表示が約 10 分かかっていた原因。SHAPE_CACHE_LOG=1 で「('val', 'finger_hook', 'ARC_L') が変わった」などと出た)。
また依存はモジュール名で覚えるので、horner と 202611 に同じ名前のモジュールがあると取り違える(旧 horner の mouthpipe.py → horner_mouthpipe.py に改名)。
そこで:
- 借りたモジュールは読み込んだまま残す(sys.modules から消さない)。import のパスも戻さず、後ろに足したままにする(install)。
- horner の ocp と 202611 のフォルダに同じ名前の .py があれば、借りる前に止める(check_names)。
"""

import sys
from contextlib import contextmanager
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
_checked: set = set()


def _model_paths():
    if str(ROOT / "cad/model202611") not in sys.path:
        sys.path.insert(0, str(ROOT / "cad/model202611"))
    import model_paths

    return model_paths


def check_names(extra=()):
    """horner の ocp のモジュールと、202611 のフォルダ(と extra)のモジュールの名前が重ならないことを確かめる。重なれば ValueError。"""
    mine = {p.stem for p in HERE.glob("*.py")}
    clash = {}
    for d in [Path(d) for d in _model_paths().dirs()] + [ROOT / e for e in extra]:
        for p in d.glob("*.py"):
            if p.stem in mine and p.resolve().parent != HERE:
                clash.setdefault(p.stem, []).append(str(p.relative_to(ROOT)))
    if clash:
        raise ValueError(f"horner の ocp と 202611 のモジュールの名前が重なる(shape_cache の依存を取り違え、キャッシュが毎回外れる): {clash}")


def install(*extra):
    """202611 のフォルダ(と extra)を import のパスの**後ろ**に足したままにする(horner のモジュールが先に見つかる)。
    キャッシュの判定は借りる前(新しいプロセスの最初)にも走り、そのとき 202611 のモジュールを import できないと毎回作り直しになる
    (2026-12-21、F 管抜差外管 1 と吹込管の支柱が 2 回目も 80 秒。shape_cache の「引けない」警告で分かった)。だからパスは戻さない。"""
    if extra not in _checked:
        check_names(extra)
        _checked.add(extra)
    for d in [str(p) for p in _model_paths().dirs()] + [str(ROOT / e) for e in extra]:
        if d not in sys.path:
            sys.path.append(d)


@contextmanager
def borrowed(*extra):
    """with borrowed(): の中で 202611 のモジュールを import できる(install と同じ。パスもモジュールも残す)。"""
    install(*extra)
    yield


install()
