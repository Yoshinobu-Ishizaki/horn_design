"""bell_lt(Large Throat)の検討で使う共通の計算。

- 上流(マウスピース〜第 4 の 2 階)は model202611 と同じ(impedance/model202611/model_imp.py の bb_rows・f_rows、長さは CAD の CSV)。
- ベル側(1番管の L 字管〜リム)のメンズールだけを替える。関数は bell03 と同じ(cad/bell03/tools/make_mensur.py)。
- 右手補正は windimp の righthand と同じ式(断面積から手の断面積を引く)を行に直接掛ける。手の大きさ(断面積の倍率)も変えられる。
- f' の高さは、主管抜差にあたる ⌀12 の円筒の長さで合わせる(tune)。負の長さは主管頭から引く。
"""

from __future__ import annotations

import math
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "impedance/model202611"))
import model_imp as M  # noqa: E402

I, BM = M.I, M.BM  # noqa: E741
L_T, D_T = 134.0, 71.0  # 指定: リムから 134 mm で内径 71 mm
F_TARGET = 7.7  # Bb 管の f' の高さ(セント)。model202611 の今の値にそろえる
MAXF, STEP = 1000.0, 0.5
_L, _LF = M.lengths(), M.lengths(M.F_LENGTHS)
_MP = M.cup_rows()
HEAD, _TAIL = M.bb_rows(_L, _MP)
HEAD_F = M.f_rows(_LF, _MP)
L_END = sum(r[2] for r in _TAIL)  # ベル側の長さ


def solve_p(d_t: float = D_T, l_t: float = L_T, **kw) -> float:
    """bell03 の値のうち p だけを変えて D(l_t) = d_t にする(リム ⌀300・開き角・⌀12 になる長さ・Q・摂動は bell03 のまま)。"""
    return brentq(lambda p: float(BM.diameter(l_t, p=p, **kw)) - d_t, 0.5, 6.0, xtol=1e-13)


def solve_ang(d_t: float = D_T, l_t: float = L_T, **kw) -> float:
    return brentq(lambda a: float(BM.diameter(l_t, ang=a, **kw)) - d_t, -80.0, -60.0, xtol=1e-13)


def bell(extra=None, **kw):
    """リムからの距離 → 内径の関数。extra(x) は足す径 (mm)。"""
    def fn(s):
        d = BM.diameter(np.minimum(s, BM.X_END), **kw)
        return d if extra is None else d + extra(np.asarray(s, dtype=float))
    return fn


_C1 = (53850.5913442462, -651.892740561032, 3.0202682136402, -0.00622251283612901, 5.23783146454382e-6)
_C2 = (3.25485768156112, 44.978137542976, -0.771000030608202, 0.0097727440203273, -0.0000348780907024995)


def hand_area(x, depth=220.0):
    """windimp の righthand の手の断面積 (mm²)。x はリムからの距離。"""
    t = depth - np.asarray(x, dtype=float)
    s = np.where(t >= 163.888, np.polyval(_C1[::-1], t), np.polyval(_C2[::-1], t))
    return np.where(t >= 0, s, 0.0)


def tail_rows(fn, hand=1.0, depth=220.0):
    n = int(math.ceil(L_END / 2.0))
    s = np.linspace(L_END, 0.0, n + 1)
    d2 = fn(s) ** 2 - 4 / math.pi * hand * hand_area(s, depth)
    if np.any(d2 <= 0):
        raise ValueError("手がベルより太い")
    d = np.sqrt(d2)
    return [(float(d[i]), float(d[i + 1]), float(s[i] - s[i + 1]), "bell") for i in range(n)]


def retune(head, dl):
    """⌀12 の主管頭(main_bow)の長さを dl だけ変える。"""
    k = next(i for i, r in enumerate(head) if r[3] == "main_bow")
    a, b, r, c = head[k]
    assert r + dl > 0, "主管頭より長くは縮められない"
    return head[:k] + [(a, b, r + dl, c)] + head[k + 1:]


def cents(rows, key="Bb") -> tuple[np.ndarray, np.ndarray]:
    """(平均律とのずれ [セント], ピークの高さ [dB])。添字は倍音番号 − 1。"""
    with tempfile.TemporaryDirectory() as td:
        men, imp = Path(td) / "a.men", Path(td) / "a.imp"
        res = Path(td) / "a.res"
        I.write_men(men, "a", rows)
        for a in (["calcimp", "-m", str(MAXF), "-s", str(STEP), "-o", str(imp), str(men)], ["imppeak", "-o", str(res), str(imp)]):
            subprocess.run([str(I.BIN / a[0]), *a[1:]], check=True, capture_output=True)
        v = [ln.split(",") for ln in res.read_text().splitlines()[2:]]
    v = [c for c in v if len(c) >= 6]
    f = np.array([float(c[3]) for c in v])
    return np.array([c for *_, c in I.cents_vs_series(f, key)]), np.array([float(c[5]) for c in v])


def tune(fn, target=F_TARGET, head=None, **hand):
    """Bb 管の f' を target に合わせる。(⌀12 の長さの増減, セント, dB)。"""
    head = HEAD if head is None else head
    t = tail_rows(fn, **hand)
    dl = 0.0
    for _ in range(4):
        c, db = cents(retune(head, dl) + t)
        if abs(c[5] - target) < 0.05:
            break
        dl += (c[5] - target) / 0.54
    return dl, c, db


def f_side(fn, dl, **hand):
    return cents(retune(HEAD_F, dl) + tail_rows(fn, **hand), "F")
