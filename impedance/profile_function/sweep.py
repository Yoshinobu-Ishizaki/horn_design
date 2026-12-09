"""吹込管とベルの φ を族ごとに差し替え、model202611 の入力インピーダンスのピーク(dB と音程)を比べる。

構成は impedance/model202611/model_imp.py と同じ(カップ関数のマウスピース、CAD の芯線の長さ、F 迂回路、
右手補正はベル側だけ、calcimp 0〜1500 Hz、24 ℃、a' = 442 Hz)。全長・F 迂回路は変えない(音程の合わせ直しはしない)。

- 吹込管: D = d0 + (d1 − d0) φ(u)、u = (入口からの長さ − 差込 18)/450、d0 = 7.5、d1 = 12、その先 ⌀12。シャンクは変えない。
  基準は log 型 Λ = s = 1.75(mouthpipe_try.LOG_S)。
  (a) log 型の Λ を振る、(b) Λ = 1.75・3.0 で p を変える(p = −0.5、1、∞、−2)、(c) 膨らみ h を基準にそろえて p を変える。
- ベル(bell03): D = D0 + (D_L − D0 − qL) φ(u) + qLu + δD、u = リムからの長さ/1450。q と摂動 δD はそのまま。
  基準は φ_p、p = 1.587、Λ = 7.64。(d) Λ をそろえて p を変える(リムの角度が変わる)、(e) p = 1.587 で Λ を ±10 %。

    uv run python impedance/profile_function/sweep.py
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "impedance/model202611"))
import families as F  # noqa: E402
import model_imp as MI  # noqa: E402

MT, BM = MI.MT, MI.BM
MI.OUT = HERE / "out"  # bell_right_hand・run の書き出し先
RESULT = HERE / "result_sweep.json"
MP_P = (-0.5, 1.0, F.INF, -2.0)  # 吹込管で基準(log 型)と比べる p。exp は log の、−2 は −0.5 の双対

MP_D0, MP_D1, MP_L = MT.BORE_D0, MT.BORE_OUT, MT.LOG_L
MP_BASE = {"p": 0.0, "Lam": MT.LOG_S}
BELL_L, BELL_D0, BELL_DL, BELL_Q = BM.X_END, BM.DF, BM.D_END, BM.Q
BELL_K = 1.0 / BM.coefficients()[1] * BELL_L  # k = L/b
BELL_BASE = {"p": BM.P, "Lam": (BM.P + 1.0) * math.log1p(BELL_K)}


def mp_bore(dist, spec):
    """吹込管の内径(入口の端面からの芯線の長さ)。mouthpipe_try.bore の log 型を φ に置き換えたもの。"""
    d = np.asarray(dist, float)
    u = np.clip((d - MT.SHANK_LEN) / MP_L, 0.0, 1.0)
    body = MP_D0 + (MP_D1 - MP_D0) * F.phi(u, spec)
    return np.where(d < MT.SHANK_LEN, MT.SHANK_IN - MT.SHANK_TAPER * np.maximum(d, 0.0), body)


def bell_d(x, spec):
    """ベルの内径(リムからの長さ、X_END の先は ⌀12)。"""
    xc = np.minimum(np.asarray(x, float), BELL_L)
    u = xc / BELL_L
    a = BELL_DL - BELL_D0 - BELL_Q * BELL_L
    return BELL_D0 + a * F.phi(u, spec) + BELL_Q * xc + BM.perturbation(xc)


def rim_deg(spec) -> float:
    """リムの開き角 [deg](D'(0) = 2 tan(−θ)。基準は 70.66)。"""
    h = 1e-4
    dd = (float(bell_d(h, spec)) - float(bell_d(0.0, spec))) / h
    return math.degrees(math.atan(-dd / 2.0))


def lam_D(fn, a, b) -> float:
    """径そのものの傾き減衰量 ln(D'(a)/D'(b))(q や摂動を含めた値)。"""
    h = 1e-4
    g0 = (float(fn(a + h)) - float(fn(a))) / h
    g1 = (float(fn(b)) - float(fn(b - h))) / h
    return math.log(g0 / g1)


def rows(L, mp_spec, bell_spec):
    head, _ = MI.bb_rows(L, MI.cup_rows())
    # bb_rows の吹込管の行を差し替える(ラベル "mouthpipe")
    i0 = next(i for i, r in enumerate(head) if r[3] == "mouthpipe")
    i1 = max(i for i, r in enumerate(head) if r[3] == "mouthpipe") + 1
    mp = MI.profile(lambda s: mp_bore(s, mp_spec), MT.SHANK_LEN, L["mouthpipe"], "mouthpipe")
    head = head[:i0] + mp + head[i1:]
    l_end = L["bell"] + L["branch1"] + L["branch1_L"]
    tail = MI.profile(lambda s: bell_d(s, bell_spec), l_end, 0.0, "branch1 + bell")
    return head, tail


def h_target(spec_ref) -> float:
    return F.features(spec_ref)["h"]


def lam_for_h(p, h) -> float:
    return brentq(lambda lam: F.features({"p": p, "Lam": lam})["h"] - h, 0.01, 30.0, xtol=1e-10)


def cases() -> list[dict]:
    c = []
    for lam in (0.0, 0.5, 1.0, MT.LOG_S, 2.5, 3.0):
        c.append({"group": "a", "part": "mp", "spec": {"p": 0.0, "Lam": lam}})
    for lam in (MT.LOG_S, 3.0):
        for p in MP_P:
            c.append({"group": "b", "part": "mp", "spec": {"p": p, "Lam": lam}})
    ht = h_target(MP_BASE)
    for p in MP_P:
        c.append({"group": "c", "part": "mp", "spec": {"p": p, "Lam": lam_for_h(p, ht)}})
    lb = BELL_BASE["Lam"]
    for p in (0.5, 1.0, BM.P, 2.5, 4.0, F.INF):
        c.append({"group": "d", "part": "bell", "spec": {"p": p, "Lam": lb}})
    for f in (0.9, 1.1):
        c.append({"group": "e", "part": "bell", "spec": {"p": BM.P, "Lam": lb * f}})
    return c


def tag(case) -> str:
    s = case["spec"]
    p = "inf" if math.isinf(s["p"]) else f"{s['p']:+.3f}"
    return f"{case['part']}_{case['group']}_p{p}_L{s['Lam']:.4f}"


def main() -> None:
    MI.OUT.mkdir(exist_ok=True)
    # 基準の形が元の式と一致することの確認
    xs = np.linspace(0, BELL_L, 14501)
    e_bell = float(np.abs(bell_d(xs, BELL_BASE) - BM.diameter(xs)).max())
    ds = np.linspace(0, 520, 5201)
    e_mp = float(np.abs(mp_bore(ds, MP_BASE) - MT.bore(ds)).max())
    print(f"check: bell {e_bell:.1e} mm, mouthpipe {e_mp:.1e} mm; bell Λ = {BELL_BASE['Lam']:.6f}, k = {BELL_K:.6f}")

    L = MI.lengths()
    fdet = MI.f_detour()
    out = {"check": {"bell": e_bell, "mouthpipe": e_mp}, "mp_base": MP_BASE, "bell_base": BELL_BASE,
           "mp": {"d0": MP_D0, "d1": MP_D1, "L": MP_L}, "bell": {"D0": BELL_D0, "DL": BELL_DL, "L": BELL_L, "q": BELL_Q, "k": BELL_K},
           "cases": [], "f_detour": sum(r[2] for r in fdet)}
    base_tail_rh = None
    for case in [{"group": "base", "part": "base", "spec": MP_BASE}] + cases():
        mp_spec = case["spec"] if case["part"] == "mp" else MP_BASE
        bell_spec = case["spec"] if case["part"] == "bell" else BELL_BASE
        head, tail = rows(L, mp_spec, bell_spec)
        if case["part"] == "bell" or base_tail_rh is None:
            tail_rh = MI.bell_right_hand(tail)
            if case["part"] != "bell":
                base_tail_rh = tail_rh
        else:
            tail_rh = base_tail_rh
        t = tag(case) if case["part"] != "base" else "base"
        res = {"Bb": MI.run(f"{t}_Bb", head + tail_rh), "F": MI.run(f"{t}_F", head + fdet + tail_rh)}
        ft = F.features(case["spec"])
        item = {"group": case["group"], "part": case["part"], "label": F.label(case["spec"]),
                "spec": {**case["spec"], "p": None if math.isinf(case["spec"]["p"]) else case["spec"]["p"]},
                "features": ft, "peaks": res}
        if case["part"] == "bell":
            item["rim_deg"] = rim_deg(bell_spec)
            item["lam_D"] = lam_D(lambda x: bell_d(x, bell_spec), 0.0, BELL_L - 1e-3)
        else:
            item["h_mm"] = ft["h"] * (MP_D1 - MP_D0)
            item["x_h"] = ft["u_h"] * MP_L
        out["cases"].append(item)
        b6 = next(z for z in res["Bb"] if z["n"] == 6)
        f8 = next(z for z in res["F"] if z["n"] == 8)
        extra = f"rim {item['rim_deg']:.2f} deg" if "rim_deg" in item else f"h {item['h_mm']:.3f} mm at {item['x_h']:.1f}"
        print(f"{case['group']:4s} {case['part']:4s} {item['label']:10s} Λ {case['spec']['Lam']:.4f}  {extra}  "
              f"Bb f' {b6['cents']:+.1f} {b6['dB']:.2f} dB  F f' {f8['cents']:+.1f} {f8['dB']:.2f} dB")
    RESULT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"-> {RESULT}")


if __name__ == "__main__":
    main()
