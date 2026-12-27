"""解いた芯線を値で持つ仕組み(2026-12-26)。

芯線を決める計算は、周りの部品を障害物として読む。これを表示のたびに走らせると、例えば B♭ 第 3 の頭管を直しただけで 1番管と F 管まで解き直しになる。
そこで、解いた結果を solved/<名前>.json に置き、組立はそれを読むだけにする。解くのは tools/resolve.py を実行したときだけ。

    @solved("f2_route", inputs=f2_inputs)
    def f2_route(): return solve_f2()

- f2_route() は JSON の値を返す。f2_route.solve() が計算そのもの。
- inputs() は「つながりと設計の値」(両端の位置・向き、自分の定数、土台にする芯線)を返す関数。障害物は入れない。解いたときの値を JSON に
  一緒に置き、読むときに今の値と TOL まで比べて、違えば止める(黙って古い形を出さない)。
- 障害物を動かしたときは止まらない。大きく動かしたら隙間を確かめ、要れば解き直す。
"""

from __future__ import annotations

import functools
import json
from pathlib import Path

DIR = Path(__file__).resolve().parent / "solved"
TOL = 1e-4
REGISTRY = {}


def flat(v):
    """入れ子の数値・配列を 1 列に。"""
    if hasattr(v, "tolist"):
        v = v.tolist()
    return [x for q in v for x in flat(q)] if isinstance(v, (list, tuple)) else [float(v)]


def differ(old, new):
    """値が違う項目の名前。"""
    def same(a, b):
        return len(a) == len(b) and all(abs(x - y) <= TOL for x, y in zip(a, b))

    return [k for k in sorted(set(old) | set(new)) if k not in old or k not in new or not same(old[k], new[k])]


def solved(name, inputs):
    def deco(fn):
        path = DIR / f"{name}.json"

        @functools.wraps(fn)
        def load():
            with open(path, encoding="utf-8") as f:
                d = json.load(f)
            bad = differ(d["inputs"], {k: flat(v) for k, v in inputs().items()})
            if bad:
                raise ValueError(f"{name}: 解いたときから {', '.join(bad)} が変わっている。uv run python cad/model_k/tools/resolve.py {name} で解き直す")
            return d["value"]

        def save(value):
            DIR.mkdir(exist_ok=True)
            now = {k: [round(x, 9) for x in flat(v)] for k, v in inputs().items()}
            path.write_text(json.dumps({"inputs": now, "value": value}, ensure_ascii=False) + "\n", encoding="utf-8")

        load.solve, load.save, load.path = fn, save, path
        REGISTRY[name] = load
        return load

    return deco
