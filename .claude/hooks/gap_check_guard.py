#!/usr/bin/env python3
"""PreToolUse(Bash)のフック: 隙間・距離・重なりの計算を、ユーザーの指示があるときだけにする(2026-12-14 ユーザー指示)。

コマンドに距離の計算(distance_to、cKDTree、BRepExtrema、claude_cad.clash、--check)が含まれていれば止める。
ユーザーが隙間を測る・隙間を条件に形を探すよう指示したときだけ、コマンドに GAP_CHECK_REQUESTED(コメントでよい)を書いて通す。
標準ライブラリだけ。
"""

import json
import re
import sys

PATTERNS = [r"distance_to\s*\(", r"cKDTree", r"BRepExtrema", r"claude_cad\.clash", r"\s--check\b"]


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0
    cmd = (data.get("tool_input") or {}).get("command") or ""
    if "GAP_CHECK_REQUESTED" in cmd:
        return 0
    hits = [p for p in PATTERNS if re.search(p, cmd)]
    if not hits:
        return 0
    reason = (
        "隙間・距離・重なりの計算は、ユーザーが指示したときだけ行う(このリポジトリの決まり)。"
        "形を足した・動かした後の念のためのチェックはしない。"
        "ユーザーがこの計算を指示している(隙間を測る、隙間を条件に形を探す)なら、コマンドに "
        "`# GAP_CHECK_REQUESTED` を付けて実行し直す。検出: " + ", ".join(hits)
    )
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": reason}}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
