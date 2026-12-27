"""claude_cad.solved: 解いた答えを JSON から使う。"""

from claude_cad.solved import solved


def test_solved_reuses_saved_value(tmp_path, monkeypatch):
    f = tmp_path / "solved/a.json"
    monkeypatch.setenv("SOLVED_WRITE", "1")
    assert solved(f, {"x": [1.0, 2.0], "gap": None}, lambda: [3.0]) == [3.0]
    monkeypatch.delenv("SOLVED_WRITE")

    def never():
        raise AssertionError("保存した答えがあるのに解いた")

    assert solved(f, {"x": [1.0, 2.0 + 1e-7], "gap": None}, never) == [3.0]  # 計算機による丸めの違いは同じ条件


def test_solved_tol(tmp_path, monkeypatch):
    f = tmp_path / "a.json"
    monkeypatch.setenv("SOLVED_WRITE", "1")
    solved(f, [[1.0]], lambda: 1)
    monkeypatch.delenv("SOLVED_WRITE")
    assert solved(f, [[1.00006]], lambda: 2) == 2
    assert solved(f, [[1.00006]], lambda: 2, tol=5e-4) == 1


def test_solved_tol_per_key(tmp_path, monkeypatch):
    f = tmp_path / "a.json"
    monkeypatch.setenv("SOLVED_WRITE", "1")
    solved(f, {"p": [1.0], "dir": [0.0, 1.0], "n": 7}, lambda: 1)
    monkeypatch.delenv("SOLVED_WRITE")
    tol = {"p": 1e-3, "dir": 3e-3}
    assert solved(f, {"p": [1.00006], "dir": [8e-4, 1.0], "n": 7}, lambda: 2, tol=tol) == 1
    assert solved(f, {"p": [1.002], "dir": [0.0, 1.0], "n": 7}, lambda: 2, tol=tol) == 2  # 位置が許容を超えた
    assert solved(f, {"p": [1.0], "dir": [0.0, 1.0], "n": 8}, lambda: 2, tol=tol) == 2


def test_solved_solves_when_inputs_change(tmp_path, monkeypatch):
    f = tmp_path / "a.json"
    monkeypatch.setenv("SOLVED_WRITE", "1")
    solved(f, {"x": 1.0, "gap": 3.4}, lambda: 1)
    monkeypatch.delenv("SOLVED_WRITE")
    before = f.read_text(encoding="utf-8")
    assert solved(f, {"x": 1.001, "gap": 3.4}, lambda: 2) == 2
    assert solved(f, {"x": 1.0, "gap": None}, lambda: 3) == 3
    assert f.read_text(encoding="utf-8") == before  # 指定しないかぎり書かない
