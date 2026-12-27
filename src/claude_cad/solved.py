"""最適化で解いた答えを git に入れて、どの計算機で作っても同じ形にする(2026-12-27 ユーザー指示)。

答えがきつく決まらない最適化は、CPU や数値計算ライブラリの違いで止まる位置が変わる(B♭ 第 1 の頭管で 0.2 mm)。
解く所を solved() で包み、答えを JSON(元のコードの隣の solved/)に残す。条件が同じなら、解かずに JSON の答えを使う。
条件が変わったときは今までどおり解く。形が決まったら、SOLVED_WRITE=1 を付けて組み立てると、その答えを JSON に足す。
"""

import json
import os
from pathlib import Path

TOL = 1e-5  # 条件の数値の許容差。計算機による丸めの違いより大きく、形を変えたと言える差より小さい


def _gap(a, b, at=""):
    """(a と b のいちばん大きい数値の差, その場所)。形(長さ・キー)や数値以外の値が違えば inf。"""
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        pairs = [(x, y, f"{at}[{i}]") for i, (x, y) in enumerate(zip(a, b, strict=False))] if len(a) == len(b) else None
    elif isinstance(a, dict) and isinstance(b, dict):
        pairs = [(a[k], b[k], f"{at}.{k}") for k in a] if a.keys() == b.keys() else None
    elif isinstance(a, float) or isinstance(b, float):
        return (abs(a - b), at) if isinstance(a, (int, float)) and isinstance(b, (int, float)) else (float("inf"), at)
    else:
        return (0.0 if a == b else float("inf"), at)
    if pairs is None:
        return float("inf"), at
    return max((_gap(*q) for q in pairs), key=lambda g: g[0], default=(0.0, at))


def solved(path, inputs, fn, tol=TOL):
    """path(JSON)に inputs と同じ条件の答えがあればそれを、無ければ fn() を返す。inputs と答えは JSON にできる値(配列は tolist() で)。
    tol: 条件の許容差。inputs が dict なら {キー: 許容差} も渡せる(書かないキーは TOL)。長さと向きのように、単位の違う値は分ける。
    """
    path = Path(path)
    entries = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    tols = tol if isinstance(tol, dict) else {}
    best = (float("inf"), "", -1)  # (許容差に対する比, 説明, 番号)
    for n, e in enumerate(entries):
        old = e["inputs"]
        if tols and isinstance(old, dict) and old.keys() == inputs.keys():
            gaps = [(*_gap(old[k], inputs[k], f".{k}"), tols.get(k, TOL)) for k in inputs]
        else:
            gaps = [(*_gap(old, inputs), TOL if tols else tol)]
        g, at, lim = max(gaps, key=lambda x: x[0] / x[2])
        best = min(best, (g / lim, f"差 {g:.3g}(許容 {lim:g}、場所 {at})", n))
        if g <= TOL:
            best = (0.0, "", n)
            break
    if best[0] <= 1:
        if best[1]:
            print(f"[solved] {path.name}: 保存した答えを使う。条件の{best[1]}", flush=True)
        return entries[best[2]]["value"]
    value = fn()
    if os.environ.get("SOLVED_WRITE") == "1":
        entries.append({"inputs": inputs, "value": value})
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("[\n" + ",\n".join(json.dumps(e, ensure_ascii=False) for e in entries) + "\n]\n", encoding="utf-8")
    else:
        print(f"[solved] {path.name} に無い条件なので解いた(形が決まったら SOLVED_WRITE=1 で保存する)。いちばん近い条件との{best[1] or '比較なし(空)'}", flush=True)
    return value
