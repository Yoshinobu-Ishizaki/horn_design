"""表示を速く保つための見張りのテスト(2026-12-21。.claude/skills/claude_cad_general/references/speedup.md の 6・7)。"""

import importlib
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_horner_module_names_do_not_clash_with_model202611():
    """horner の ocp と model202611 のモジュールの名前が重ならない(重なると shape_cache の依存を取り違え、毎回作り直しになる)。"""
    sys.path.insert(0, str(ROOT / "cad/model_horner/ocp"))
    m = importlib.import_module("m202611")
    m.check_names()
    m.check_names(("cad/basic_parts/ocp",))


def test_shape_cache_warns_on_unresolvable_dependency(capsys):
    """依存の値のモジュールが引けないときは、SHAPE_CACHE_LOG が無くても警告し、summary() に残す。"""
    sys.path.insert(0, str(ROOT / "cad/valves/ocp"))
    sc = importlib.import_module("shape_cache")
    assert not sc._dep_ok(("val", "no_such_module_for_test", "X", "0"))
    assert "no_such_module_for_test.X" in sc.summary()["unresolved"]
    assert "引けない" in capsys.readouterr().err


def test_borrowed_keeps_modules():
    """借りたモジュールは出たあとも sys.modules に残る(キャッシュの判定で引けるように)。"""
    sys.path.insert(0, str(ROOT / "cad/model_horner/ocp"))
    m = importlib.import_module("m202611")
    with m.borrowed():
        importlib.import_module("model_paths")
        mod = importlib.import_module("f_slide_braces")
    assert sys.modules.get("f_slide_braces") is mod


@pytest.mark.parametrize("hook", ["slow_show_guard.py", "speedup_reminder.py"])
def test_hooks_exist_and_registered(hook):
    assert (ROOT / ".claude/hooks" / hook).is_file()
    assert hook in (ROOT / ".claude/settings.json").read_text(encoding="utf-8")


def test_shape_cache_resolves_module_not_on_path():
    """import のパスに無いモジュール(cad/ の下に同じ名前がただ 1 つ)でも、依存の判定では引ける。"""
    sys.path.insert(0, str(ROOT / "cad/valves/ocp"))
    sc = importlib.import_module("shape_cache")
    sys.modules.pop("brace_core", None)
    sys.path[:] = [p for p in sys.path if not p.endswith("cad/braces/ocp")]
    assert sc._resolve("brace_core", "D_END") is not None


def test_part_decorator_caches_whole_function():
    """@part で包んだ関数は、2 回目はキャッシュから読む(中身は動かない)。"""
    sys.path.insert(0, str(ROOT / "cad/valves/ocp"))
    sc = importlib.import_module("shape_cache")
    from build123d import Box

    calls = []

    @sc.part("test_part_decorator")
    def box(a):
        calls.append(a)
        return Box(a, 2, 3)

    v1 = box(1.25).volume
    h = sc.summary()["hit"]
    v2 = box(1.25).volume
    assert abs(v1 - v2) < 1e-9 and sc.summary()["hit"] == h + 1 and len(calls) <= 1
