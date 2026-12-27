"""芯線を解き直して cad/model_k/ocp/solved/<名前>.json に書く(k_solved)。周りの部品を障害物として読むのは、このときだけ。

    PYTHONDONTWRITEBYTECODE=1 uv run python cad/model_k/tools/resolve.py              # 名前と、解き直しが要るものの一覧
    PYTHONDONTWRITEBYTECODE=1 uv run python cad/model_k/tools/resolve.py f2_route f2_tail  # この順に解き直す(上流から)
    ... --dry f2_route    # 書かずに、今の値との差だけを出す
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bb_length  # noqa: E402, F401  (ocp のパスを足す)
import k_body  # noqa: E402, F401
import k_mouthpipe  # noqa: E402, F401
import k_solved as S  # noqa: E402


def change(old, new):
    a, b = (S.flat([v[k] for k in ("pts", "ctrl", "planar", "along", "follow", "join", "n", "c") if k in v]) if isinstance(v, dict) else S.flat(v) for v in (old, new))
    return f"点の差の最大 {max(abs(x - y) for x, y in zip(a, b)):.4f}" if len(a) == len(b) else f"点の数が変わった({len(a)} → {len(b)})"


def main():
    names = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not names:
        for n, f in S.REGISTRY.items():
            try:
                f()
                print(f"{n}: そのまま使える")
            except (ValueError, FileNotFoundError) as e:
                print(f"{n}: {e}")
        return
    for n in names:
        f = S.REGISTRY[n]
        old = json.loads(f.path.read_text(encoding="utf-8"))["value"] if f.path.exists() else None
        new = json.loads(json.dumps(f.solve()))
        print(f"{n}: {'はじめて' if old is None else change(old, new)}{'(書かない)' if '--dry' in sys.argv else ''}")
        if "--dry" not in sys.argv:
            f.save(new)


if __name__ == "__main__":
    main()
