#!/usr/bin/env python3
"""PreToolUse(Bash)のフック: 生成物・大きいバイナリを Claude がコミットしないようにする(2026-12-19 ユーザー指示)。

リポジトリを分けずに続けるため、PDF・GIF・WebP・動画は大きさによらず、ほかのファイルも 1 MB を超えれば、
`git commit` を止める(Git LFS のポインタは小さいので通る。削除は通る)。見るのは、ステージ済みのファイル、
`commit -a` なら変更した追跡ファイル、同じコマンドの `git add` で足すファイル。
ユーザーが手でするコミットは止めない。ユーザーがその生成物のコミットを指示したときだけ、
コマンドに GENERATED_COMMIT_REQUESTED(コメントでよい)を書いて通す。標準ライブラリだけ。
"""

import json
import os
import re
import shlex
import subprocess
import sys

MEDIA = (".pdf", ".gif", ".webp", ".mp4", ".webm", ".mov")
LIMIT = 1024 * 1024
SEP = {";", "&&", "||", "|", "&"}


def git(cwd, *args):
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    return [s for s in r.stdout.split("\0") if s] if r.returncode == 0 else []


def segments(cmd):
    """コマンドを ; && || | で区切り、git の各コマンドを (サブコマンド, 引数) で返す。"""
    try:
        lex = shlex.shlex(cmd, posix=True, punctuation_chars=";&|")
        lex.whitespace_split = True
        toks = list(lex)
    except ValueError:
        toks = cmd.split()
    seg, out = [], []
    for t in toks + [";"]:
        if t in SEP:
            if seg and seg[0] == "git":
                rest = [a for a in seg[1:] if not a.startswith("-")]
                if rest:
                    sub = rest[0]
                    out.append((sub, seg[seg.index(sub) + 1:]))
            seg = []
        else:
            seg.append(t)
    return out


def candidates(cwd, cmd):
    files = set(git(cwd, "diff", "--cached", "--name-only", "--diff-filter=AM", "-z"))
    for sub, args in segments(cmd):
        if sub == "commit" and any(a in ("-a", "--all") or re.fullmatch(r"-[a-zA-Z]*a[a-zA-Z]*", a) for a in args):
            files |= set(git(cwd, "diff", "--name-only", "--diff-filter=M", "-z"))
        if sub == "add":
            paths = [a for a in args if not a.startswith("-")]
            if any(a in ("-A", "--all") for a in args) or not paths and "-u" not in args:
                paths = ["."]
            if paths:
                files |= set(git(cwd, "ls-files", "-z", "-m", "-o", "--exclude-standard", "--", *paths))
            if "-u" in args:
                files |= set(git(cwd, "diff", "--name-only", "--diff-filter=M", "-z"))
    return files


def size_of(cwd, f, staged):
    if staged:
        r = subprocess.run(["git", "cat-file", "-s", f":{f}"], cwd=cwd, capture_output=True, text=True)
        if r.returncode == 0:
            return int(r.stdout.strip())
    try:
        return os.path.getsize(os.path.join(cwd, f))
    except OSError:
        return 0


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0
    cmd = (data.get("tool_input") or {}).get("command") or ""
    if "GENERATED_COMMIT_REQUESTED" in cmd or not any(s == "commit" for s, _ in segments(cmd)):
        return 0
    cwd = data.get("cwd") or os.getcwd()
    top = git(cwd, "rev-parse", "--show-toplevel")
    if not top:
        return 0
    root = top[0].strip()
    staged = set(git(root, "diff", "--cached", "--name-only", "-z"))
    bad = []
    for f in sorted(candidates(root, cmd)):
        if f.lower().endswith(MEDIA):
            bad.append(f"{f} (生成物)")
        elif (n := size_of(root, f, f in staged)) > LIMIT:
            bad.append(f"{f} ({n // 1024} KB > 1 MB)")
    if not bad:
        return 0
    reason = (
        "生成物・大きいバイナリは、作り直すたびにはコミットしない(CLAUDE.md 開発ルール。リポジトリを大きくしない)。"
        "ステージから外す(git restore --staged)か、Releases への添付・git lfs track を検討する。"
        "ユーザーがこのファイルのコミットを指示しているときだけ、コマンドに `# GENERATED_COMMIT_REQUESTED` を付けて実行し直す。"
        "勝手に付けず、先にユーザーに確かめる。対象: " + ", ".join(bad)
    )
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": reason}}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
