"""干渉チェックを、前回から変わった部品だけで行う(2026-12-29 ユーザー指示)。

前回調べた形と結果を output/clash_base/<モデル名>/ に基準として残し、今ビューアに出ている形(output/viewer_registry)と比べる。形が変わった部品・
足した部品を含む組だけを clash.check で調べ、変わっていない組の結果は基準から引き継いで、基準を今の形に置き換える。基準が無ければ全部の組を調べる。

    timeout 3000 uv run python -m claude_cad.clash_diff model202701            # 変わった部品だけ
    timeout 3000 uv run python -m claude_cad.clash_diff model202701 --full     # 全部の組をやり直す
    uv run python -m claude_cad.clash_diff model202701 --adopt REG RESULT      # clash.py の全体の結果(--out の json)を基準にする
    --reg DIR: 比べる形の記録(既定は output/viewer_registry)

出力は、新しく出た重なり・無くなった重なり・前からの重なり・新しく狭くなった所。途中で止めると基準は変わらない。
"""

from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

from claude_cad.clash import WORKERS, Model, _root, bb_hit, changed_parts, check, log, pairs_with

ROOT = _root()
NARROW = 0.5  # 正確に測った隙間がこれより狭い組を「狭い所」として出す (mm)
SAME_MODEL = 0.5  # 部品名の一致がこの割合より少なければ、別のモデルの形とみなして止める


def copy_registry(src: Path, dst: Path) -> None:
    """index.json と、そこに載っている形だけを写す。"""
    dst.mkdir(parents=True)
    for v in json.loads((src / "index.json").read_text(encoding="utf-8"))["parts"].values():
        (dst / v["file"]).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src / v["file"], dst / v["file"])
    shutil.copy2(src / "index.json", dst / "index.json")


def load_result(p: Path) -> dict:
    """{(a, b): (種類, 値, 方法)}。組の名前は並べ替えてそろえる。"""
    return {tuple(sorted(k.split(" | "))): tuple(v) for k, v in json.loads(p.read_text(encoding="utf-8"))["result"].items()}


def save_result(p: Path, res: dict) -> None:
    p.write_text(json.dumps({"result": {" | ".join(k): v for k, v in sorted(res.items())}}, ensure_ascii=False, indent=1), encoding="utf-8")


def replace(base: Path, tmp: Path) -> None:
    """基準を tmp に置き換える。"""
    old = base.with_name(base.name + ".old")
    shutil.rmtree(old, ignore_errors=True)
    if base.exists():
        base.rename(old)
    tmp.rename(base)
    shutil.rmtree(old, ignore_errors=True)


def merge(prev: dict, new: dict, touched) -> dict:
    """基準の結果から、変わった・無くなった部品を含む組を除き、新しい結果を足す。"""
    t = set(touched)
    return {k: v for k, v in prev.items() if not t & set(k)} | new


def report(prev: dict | None, now: dict) -> None:
    def over(r):
        return {k: v for k, v in (r or {}).items() if v[0] == "重なり"}

    def narrow(r):
        return {k: v for k, v in (r or {}).items() if v[0] == "離れ" and v[2] == "正確" and v[1] < NARROW}

    a, b = over(prev), over(now)
    for title, ks, src in (("新しく出た重なり", b.keys() - a.keys(), b), ("無くなった重なり", a.keys() - b.keys(), a), ("前からの重なり", a.keys() & b.keys(), b)):
        print(f"{title}: {len(ks)} 組")
        for k in sorted(ks, key=lambda k: -src[k][1]):
            print(f"  {' | '.join(k)}  {src[k][1]:.3f} mm³")
    c, d = narrow(prev), narrow(now)
    ks = d.keys() - c.keys()
    print(f"新しく {NARROW} mm より狭くなった所: {len(ks)} 組(全部で {len(d)} 組)")
    for k in sorted(ks, key=lambda k: d[k][1]):
        print(f"  {' | '.join(k)}  {d[k][1]:.3f} mm")


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    name = argv[0]
    base = ROOT / "output/clash_base" / name
    tmp = base.with_name(f"{name}.tmp{os.getpid()}")
    if "--adopt" in argv:
        i = argv.index("--adopt")
        copy_registry(Path(argv[i + 1]), tmp)
        save_result(tmp / "result.json", load_result(Path(argv[i + 2])))
        replace(base, tmp)
        print(f"基準にした: {base}")
        return 0
    # 調べている間に表示が変わってもよいように、写しで調べる
    copy_registry(Path(argv[argv.index("--reg") + 1]) if "--reg" in argv else ROOT / "output/viewer_registry", tmp)
    try:
        new, old, prev = Model(tmp), None, None
        if (base / "result.json").exists():
            old = Model(base)
            if len(new.files.keys() & old.files.keys()) < SAME_MODEL * len(old.files):
                print(f"今の形は {name} ではないようです(部品名がほとんど合わない)。{name} を表示してから実行してください。")
                return 2
            prev = load_result(base / "result.json")
        if old is None or "--full" in argv:
            ch, rm = [n for n in new.files if new.is_solid(n)], []
            ps = [(a, b) for i, a in enumerate(ch) for b in ch[i + 1:] if bb_hit(new.bb(a), new.bb(b))]
            now = {}
            log(f"PROGRESS 全部の組 {len(ps)}")
        else:
            ch, rm = changed_parts(new, old)
            ps = pairs_with(new, ch)
            now = merge(prev, {}, [*ch, *rm])
            print("変わった・足した部品:", ", ".join(ch) or "なし")
            print("無くなった部品:", ", ".join(rm) or "なし")
            log(f"PROGRESS 変わった・足した部品 {len(ch)}、無くなった部品 {len(rm)}、調べる組 {len(ps)}")
        now |= {tuple(sorted(k)): tuple(v) for k, v in check(new, ps, WORKERS, name).items()}
        report(prev, now)
        save_result(tmp / "result.json", now)
        replace(base, tmp)
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
