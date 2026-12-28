"""変わった部品だけの干渉チェック(claude_cad.clash_diff)。"""

import json

import pytest
from build123d import Box, Pos, export_brep

from claude_cad import clash_diff as D


def registry(d, parts):
    d.mkdir()
    for n, s in parts.items():
        export_brep(s, d / f"{n}.brep")
    (d / "index.json").write_text(json.dumps({"parts": {n: {"file": f"{n}.brep"} for n in parts}}))
    return d


@pytest.fixture
def root(tmp_path, monkeypatch):
    monkeypatch.setattr(D, "ROOT", tmp_path)
    monkeypatch.setattr(D, "WORKERS", 1)
    return tmp_path


def test_only_changed_parts(root, monkeypatch, capsys):
    a, b, c = Box(10, 10, 10), Pos(10.2, 0, 0) * Box(10, 10, 10), Pos(0, 9, 0) * Box(10, 10, 10)
    assert D.main(["m", "--reg", str(registry(root / "r1", {"a": a, "b": b, "c": c}))]) == 0
    res = D.load_result(root / "output/clash_base/m/result.json")
    assert res["a", "c"][0] == "重なり" and res["a", "b"][0] == "離れ"

    seen = []
    real = D.check
    monkeypatch.setattr(D, "check", lambda m, ps, *k: seen.extend(ps) or real(m, ps, *k))
    capsys.readouterr()
    # b を a へ食い込ませる。a–c は調べ直さず、結果を引き継ぐ
    assert D.main(["m", "--reg", str(registry(root / "r2", {"a": a, "b": Pos(9, 0, 0) * Box(10, 10, 10), "c": c}))]) == 0
    out = capsys.readouterr().out
    assert ("a", "b") in seen and all("b" in p for p in seen)
    assert "新しく出た重なり: " in out and "前からの重なり: 1 組" in out
    res = D.load_result(root / "output/clash_base/m/result.json")
    assert res["a", "b"][0] == "重なり" and res["a", "c"][0] == "重なり"

    # c を無くすと、その組の結果も消える。変わっていないときは何も調べない
    r3 = registry(root / "r3", {"a": a, "b": Pos(9, 0, 0) * Box(10, 10, 10)})
    assert D.main(["m", "--reg", str(r3)]) == 0
    assert not any("c" in k for k in D.load_result(root / "output/clash_base/m/result.json"))
    seen.clear()
    assert D.main(["m", "--reg", str(r3)]) == 0
    assert seen == []


def test_other_model_is_refused(root):
    a = Box(1, 1, 1)
    assert D.main(["m", "--reg", str(registry(root / "r1", {"a": a, "b": a}))]) == 0
    assert D.main(["m", "--reg", str(registry(root / "r2", {"x": a, "y": a}))]) == 2
    assert ("a", "b") in D.load_result(root / "output/clash_base/m/result.json")
