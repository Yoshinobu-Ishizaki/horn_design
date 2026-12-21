"""Stop hook: 表示(claude_cad.viewer.show)が遅かった・キャッシュの依存が引けなかったのに、そのまま終えないようにする(2026-12-21)。

claude_cad.viewer.show は、表示のたびに output/viewer_registry/timing.jsonl に「開始から表示までの秒数」と shape_cache の当たり外れを足す。
この hook は、前に見たとき(timing_seen)より後の記録に
  - 表示まで SLOW_SHOW_S(既定 60)秒を超えたもの
  - shape_cache の依存の値が引けなかったもの(借りたモジュールを捨てた・名前が重なった。毎回作り直しになる)
があれば、1 度だけ終了を止めて、原因を調べるよう Claude に伝える(同じ記録で 2 度は止めない)。
変えた部品を作り直しただけで遅かったのなら、その旨をユーザーに書いて終えてよい。変えていない部品を作り直していたら直す。
速くする工夫: .claude/skills/claude_cad_general/references/speedup.md
"""

import json
import os
import sys
from pathlib import Path

ROOT = Path(os.environ.get("CLAUDE_PROJECT_DIR", Path(__file__).resolve().parents[2]))
D = ROOT / "output" / "viewer_registry"
LOG, SEEN = D / "timing.jsonl", D / "timing_seen"
SLOW = float(os.environ.get("SLOW_SHOW_S", "60"))


def main():
    try:
        json.load(sys.stdin)
    except Exception:  # noqa: BLE001
        pass
    if not LOG.exists():
        return
    seen = float(SEEN.read_text()) if SEEN.exists() else 0.0
    bad, last = [], seen
    for line in LOG.read_text(encoding="utf-8").splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get("t", 0) <= seen:
            continue
        last = max(last, r["t"])
        c = r.get("cache") or {}
        if r.get("elapsed", 0) > SLOW or c.get("unresolved"):
            name = Path(r.get("script") or "?").name
            s = f"- {name} {' '.join(r.get('argv') or [])}: 表示まで {r.get('elapsed')} 秒"
            if c:
                s += f"、キャッシュ 当たり {c.get('hit')}・作った {len(c.get('built', []))}"
                if c.get("built"):
                    s += f"(作った: {', '.join(c['built'][:12])}{' …' if len(c['built']) > 12 else ''})"
                if c.get("reasons"):
                    s += f"、作り直した理由: {'; '.join(f'{k}: {v}' for k, v in list(c['reasons'].items())[:6])}"
                if c.get("unresolved"):
                    s += f"、引けない依存: {', '.join(c['unresolved'][:6])}"
            bad.append(s)
    D.mkdir(parents=True, exist_ok=True)
    SEEN.write_text(str(last))
    if bad:
        reason = ("表示が遅い、またはキャッシュの依存が引けない記録がある(claude_cad.viewer.show の timing.jsonl):\n" + "\n".join(bad) +
                  "\n変えていない部品を作り直していないか、作り直した理由を見て確かめる。引けない依存があれば必ず直す(借りたモジュールを捨てない・"
                  "名前を重ねない)。直せないとき・変えた部品だけなら、その旨と秒数をユーザーに書く。工夫は "
                  ".claude/skills/claude_cad_general/references/speedup.md。")
        print(json.dumps({"decision": "block", "reason": reason}, ensure_ascii=False))


if __name__ == "__main__":
    main()
