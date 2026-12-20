#!/usr/bin/env python3
"""PreToolUse(Bash)のフック: 隙間・距離・重なりの計算を、ユーザーの指示があるときだけにし、指示があるときも狭い範囲で速く行わせる。

1. コマンドか、コマンドが実行する .py ファイルに距離の計算(distance_to、cKDTree、BRepExtrema、claude_cad.clash、--check)があれば止める
   (2026-12-14 ユーザー指示)。ユーザーが隙間を測る・隙間を条件に形を探すよう指示したときだけ、コマンドに GAP_CHECK_REQUESTED を書いて通す。
2. GAP_CHECK_REQUESTED のときも、次は止める(2026-12-20 ユーザー指示「毎度毎度距離計算においてムダに全体を調べる方法をとりがち」):
   - 組立全体を作る書き方(.build()、--whole、runpy、finger_hook_on_assy など)。相手は動く物の範囲の近くの部品に絞り、保存済みの形
     (shape_cache・個別の _cached)から読む。ユーザーが全体の干渉チェックを指示したときだけ WHOLE_MODEL_CHECK_REQUESTED を書いて通す。
   - 時間の上限のない実行(コマンドに `timeout` がない)。
2026-12-20: 距離の計算をスクリプトのファイルに書くと 1 をすり抜けたので、コマンドに出てくる .py ファイルの中身も調べる。
調べるのは uv run(か .venv の python)を使うコマンドだけ(文書を書き換えるだけのコマンドを止めないため)。
標準ライブラリだけ。
"""

import json
import os
import re
import sys

PATTERNS = [r"distance_to\s*\(", r"cKDTree", r"BRepExtrema", r"claude_cad\.clash", r"\s--check\b"]
WHOLE = [r"\.build\(\s*\)", r"\.build\(\s*pressed", r"--whole\b", r"\brunpy\b", r"finger_hook_on_assy", r"main_slide_fit"]


def script_texts(cmd: str) -> str:
    """コマンドに出てくる .py ファイル(あれば)の中身をつなげたもの。"""
    out = []
    root = os.environ.get("CLAUDE_PROJECT_DIR", "")
    # 実行される .py だけ: python(python3、.venv/bin/python)の直後(-I・-u などのオプションを挟んでよい)にあるもの
    for m in re.finditer(r"\bpython3?\s+(?:-\w+\s+)*([\w./~-]+\.py)\b", cmd):
        p = os.path.expanduser(m.group(1))
        for cand in (p, os.path.join(root, p)):
            if os.path.isfile(cand):
                try:
                    with open(cand, encoding="utf-8", errors="replace") as f:
                        out.append(f.read())
                except OSError:
                    pass
                break
    return "\n".join(out)


def deny(reason: str):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": reason}}, ensure_ascii=False))


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0
    cmd = (data.get("tool_input") or {}).get("command") or ""
    # cat > file <<EOF でスクリプトを書くだけのコマンドは、実行しないので調べない(実行するときに調べる)
    if re.match(r"\s*(cd [^;&]+&&\s*)?cat\s*>{1,2}\s*\S+\.py\s*<<", cmd) and "python" not in cmd.split("EOF")[-1]:
        return 0
    # CAD の計算は uv run(か .venv の python)で動かす。それ以外(文書を書き換える python3 など)は調べない(2026-12-20)
    # 行の頭か ; & | ( のあと(環境変数の代入・timeout を挟んでよい)にある uv run / .venv の python だけ(文面の中の語は数えない)
    if not re.search(r"(^|[;&|(\n])\s*(timeout\s+\S+\s+)?(\w+=\S*\s+)*(timeout\s+\S+\s+)?(uv\s+run\b|\S*\.venv/bin/python)", cmd):
        return 0
    text = cmd + "\n" + script_texts(cmd)
    hits = [p for p in PATTERNS if re.search(p, text)]
    if not hits:
        return 0
    if "GAP_CHECK_REQUESTED" not in cmd:
        deny(
            "隙間・距離・重なりの計算は、ユーザーが指示したときだけ行う(このリポジトリの決まり)。"
            "形を足した・動かした後の念のためのチェックはしない。"
            "ユーザーがこの計算を指示している(隙間を測る、隙間を条件に形を探す)なら、コマンドに "
            "`# GAP_CHECK_REQUESTED` を付けて実行し直す。検出(コマンドか実行する .py): " + ", ".join(hits)
        )
        return 0
    whole = [p for p in WHOLE if re.search(p, text)]
    if whole and "WHOLE_MODEL_CHECK_REQUESTED" not in cmd:
        deny(
            "距離の計算で組立全体を作っている(遅い。2026-12-20 ユーザー指示で禁止)。"
            "相手は、動く物が動く範囲(箱)の近くの部品に絞り、保存済みの形(shape_cache・個別の _cached)から読む。"
            "形は表面の点(tessellate + cKDTree)で概算し、正確な distance_to は近い 1〜2 組だけに。"
            "ユーザーが全体の干渉チェックを指示したときだけ `# WHOLE_MODEL_CHECK_REQUESTED` を付ける。検出: " + ", ".join(whole)
        )
        return 0
    if not re.search(r"(^|[\s;&|(])timeout\s+\d", cmd):
        deny(
            "距離の計算は時間の上限を付けて実行する(2026-12-20 ユーザー指示)。コマンドを `timeout 300 uv run python ...` のようにし、"
            "途中経過を flush して出す(経過時間つき)。上限を超えるなら、相手の部品・点の数を減らす。"
        )
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
