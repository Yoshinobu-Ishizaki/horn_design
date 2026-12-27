"""model_a103 の全体(植込 4 つ・管体・ベル・吹込管・抜差・支柱・レバーなど)を OCP Viewer に出す入口。

組立の中身は valve_layout.py(ほかのスクリプトが import するので名前はそのまま)。引数も同じ(--press [角度]、--check)。

    uv run python cad/model_a103/ocp/model_a103.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import valve_layout  # noqa: E402

if __name__ == "__main__":
    import runpy

    # 吹込管の芯線(output/、git 管理外)が無ければ作る(2026-12-26)
    runpy.run_path(str(Path(__file__).resolve().parents[1] / "tools/make_mouthpipe.py"))["ensure"]()
    valve_layout.main()
