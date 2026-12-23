"""PostToolUse hook(Write・Edit): cad/ の下で、ビューアに出す(show を呼ぶ)・組立を作る .py を書いたのに、形のキャッシュ(shape_cache)を
使っていなければ、speedup.md の工夫を最初から入れるよう Claude に伝える(2026-12-21。新しいモデルで毎回ユーザーに言われてから入れていた)。
あわせて、他のモデルのモジュールを借りたあと sys.modules から消す書き方(del sys.modules[...]・sys.modules.pop)を見つけたら伝える
(shape_cache の依存が引けず、毎回作り直しになる)。
さらに(2026-12-21 追加)、モジュールの関数のうち @part / @memo で包まれず、キャッシュの builder でもないのに、キャッシュの外で重いこと
(繰り返しの中の position_at・tangent_at、最適化・根の探索、full_matrices=False のない svd)をしているものを行番号つきで知らせる
(speedup.md の 0。horner で支柱の位置の 3 万点の点取りを判定の前に書き、表示のたびに 24 秒かかった)。止めはしない(additionalContext で伝える)。
"""

import ast
import json
import re
import sys
from pathlib import Path

CACHE_WORDS = ("shape_cache", "cached(", "_cached(", "memo_value(")
SHOW = re.compile(r"(^|[^\w.])show\(|def build\(|def parts\(", re.M)
DROP = re.compile(r"del sys\.modules\[|sys\.modules\.pop\(")
HEAVY_CALLS = {"minimize", "minimize_scalar", "differential_evolution", "brentq", "least_squares", "root_scalar", "linprog", "basinhopping", "dual_annealing"}
SAMPLE_ATTRS = {"position_at", "tangent_at", "distance_to"}
WRAPS = {"part", "memo", "lru_cache", "cache"}


def _deco_names(fn):
    out = set()
    for d in fn.decorator_list:
        d = d.func if isinstance(d, ast.Call) else d
        out.add(d.attr if isinstance(d, ast.Attribute) else getattr(d, "id", ""))
    return out


def _walk_outside_nested(node):
    """node の中を、入れ子の関数・ラムダの中には入らずにたどる(入れ子の関数はキャッシュの builder として中で動く)。"""
    for ch in ast.iter_child_nodes(node):
        if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            continue
        yield ch
        yield from _walk_outside_nested(ch)


def _call_name(c):
    f = c.func
    return f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")


def heavy_outside_cache(text):
    """[(行, 関数名, 何)]: @part / @memo で包まれず、cached・memo_value・partial に渡されてもいない関数の、キャッシュの外の重い計算。"""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return []
    out = []
    for fn in tree.body:
        if not isinstance(fn, ast.FunctionDef) or _deco_names(fn) & WRAPS:
            continue
        if re.search(rf"(cached|memo_value|partial)\([^\n]*\b{re.escape(fn.name)}\b", text):
            continue  # builder として使われている(中身はキャッシュの中で動く)
        for n in _walk_outside_nested(fn):
            if isinstance(n, ast.Call) and _call_name(n) in HEAVY_CALLS:
                out.append((n.lineno, fn.name, f"{_call_name(n)}()"))
            elif isinstance(n, (ast.For, ast.ListComp, ast.GeneratorExp, ast.SetComp, ast.DictComp)):
                for m in ast.walk(n):
                    if isinstance(m, ast.Call) and isinstance(m.func, ast.Attribute) and m.func.attr in SAMPLE_ATTRS:
                        out.append((m.lineno, fn.name, f"繰り返しの中の {m.func.attr}"))
                        break
            elif isinstance(n, ast.Call) and _call_name(n) == "svd" and not any(k.arg == "full_matrices" for k in n.keywords):
                out.append((n.lineno, fn.name, "full_matrices=False のない svd"))
    seen, uniq = set(), []
    for r in out:
        if (r[0], r[2]) not in seen:
            seen.add((r[0], r[2]))
            uniq.append(r)
    return uniq


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:  # noqa: BLE001
        return
    p = (data.get("tool_input") or {}).get("file_path") or ""
    path = Path(p)
    if path.suffix != ".py" or "/cad/" not in str(path).replace("\\", "/") or not path.is_file():
        return
    text = path.read_text(encoding="utf-8", errors="replace")
    notes = []
    if SHOW.search(text) and not any(w in text for w in CACHE_WORDS):
        notes.append(f"{path.name} は形を作って表示する書き方だが、shape_cache(cached・memo_value)を使っていない。部品ごとに cached で包み、"
                     "芯線の点取り・最適化など重い下ごしらえもキャッシュの中に入れる(.claude/skills/claude_cad_general/references/speedup.md)。"
                     "小さな作業用の関数なら気にしなくてよい。")
    if DROP.search(text) and path.name != "warm.py":  # warm.py は実行ごとに読み直すために消す(意図どおり)
        notes.append(f"{path.name} に sys.modules から消す書き方がある。借りたモジュールを消すと shape_cache の依存が引けず、毎回作り直しになる"
                     "(speedup.md の 6)。消すのは、名前の衝突を避けるためでもやめて、名前を重ねないようにする。")
    heavy = heavy_outside_cache(text)
    if heavy:
        lst = "; ".join(f"{path.name}:{ln} {fn}() の{what}" for ln, fn, what in heavy[:8])
        notes.append(f"キャッシュの外の重い計算: {lst}{' …' if len(heavy) > 8 else ''}。この編集で書いた関数なら、部品の関数を @part、位置の探索を @memo で包む"
                     "(.claude/skills/claude_cad_general/references/speedup.md の 0)。表示のたびに呼ばれないもの(道具のスクリプトなど)なら気にしなくてよい。")
    if notes:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": "\n".join(notes)}}, ensure_ascii=False))


if __name__ == "__main__":
    main()
