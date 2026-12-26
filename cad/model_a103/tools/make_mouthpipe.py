"""model_a103 の吹込管の芯線など(output/model_a103/、git 管理外)を、元のスクリプトから順に作る(2026-12-26)。

新しく clone した所(クラウドのセッションなど)には output/ が無く、この芯線を読む model_horner・model_a103 が組み立てられないため。
  1. tools/export_mouthpipe202611.py → mouthpipe202611.json・mouthpipe202611_centerline.brep・mouthpipe202611_tube.brep
  2. ocp/mouthpipe.py                → bell_circle_a103.json
  3. tools/mouthpipe_a103_curve.py   → mouthpipe_a103_centerline.brep・mouthpipe_a103.json
model_horner(ocp/horner_mouthpipe.py)と model_a103(ocp/model_a103.py)は、芯線が無いときだけ ensure() でこれを動かす。
すでにあるファイルは上書きしない(作り直すときは --force)。モジュール名が重なるので、どれも別のプロセスで動かす。

PC にある 2026-12-19 の芯線は全長 521.168・最小 R 67.65。2026-12-26 につなぎ(芯線の 2 本目の辺)の最適化を直し、どの環境でも
520.380・67.66 になる。そろえるには --force で作り直す。model_horner は 3・4 本目の辺しか使わないので、どちらでも形は変わらない。

    uv run python cad/model_a103/tools/make_mouthpipe.py [--force]
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

A103 = Path(__file__).resolve().parents[1]
ROOT = A103.parents[1]
OUT = ROOT / "output/model_a103"
CENTERLINE = OUT / "mouthpipe_a103_centerline.brep"
STEPS = (
    ("tools/export_mouthpipe202611.py", ("mouthpipe202611.json", "mouthpipe202611_centerline.brep", "mouthpipe202611_tube.brep")),
    ("ocp/mouthpipe.py", ("bell_circle_a103.json",)),
    ("tools/mouthpipe_a103_curve.py", ("mouthpipe_a103_centerline.brep", "mouthpipe_a103.json")),
)


def ensure(force: bool = False) -> Path:
    """芯線が無ければ(force なら必ず)作り、そのパスを返す。途中のファイルも、あるものは作り直さない。"""
    if CENTERLINE.exists() and not force:
        return CENTERLINE
    for script, outs in STEPS:
        if not force and all((OUT / f).exists() for f in outs):
            continue
        print(f"[make_mouthpipe] {script}", flush=True)
        r = subprocess.run([sys.executable, str(A103 / script)], cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                           env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8"))
        missing = [f for f in outs if not (OUT / f).exists()]
        if r.returncode or missing:
            raise RuntimeError(f"{script} failed (missing: {missing})\n{r.stdout[-2000:]}\n{r.stderr[-4000:]}")
        if script == STEPS[-1][0]:
            print("\n".join(s for s in r.stdout.splitlines() if s.startswith(("join 1", "centerline"))), flush=True)
    return CENTERLINE


if __name__ == "__main__":
    print(ensure("--force" in sys.argv))
