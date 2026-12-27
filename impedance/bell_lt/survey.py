"""太さ・右手・場所ごとの感度を調べる。結果は survey.json と標準出力。

    uv run python impedance/bell_lt/survey.py
"""

import importlib.util
import json
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import lt as T


def other(name):
    s = importlib.util.spec_from_file_location(name, T.ROOT / f"cad/{name}/tools/make_mensur.py")
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return lambda x: m.diameter(np.minimum(x, m.X_END))


def line(t, dl, c, db):
    r = c - c[5]
    return (f"{t:26s} dl {dl:+6.1f} | 4-8 {c[7] - c[3]:+6.1f} 2-4 {c[3] - c[1]:+6.1f} 3-6 {c[5] - c[2]:+6.1f} 5-10 {c[9] - c[4]:+6.1f} 6-12 {c[11] - c[5]:+6.1f} | "
            + " ".join(f"{n}:{r[n - 1]:+.1f}" for n in range(2, 13)) + f" | dB4 {db[3]:.1f} dB8 {db[7]:.1f}")


def main():
    p = T.solve_p()
    a = T.solve_ang()
    print(f"p = {p!r} (bell03 {T.BM.P}); a, b, c = {T.BM.coefficients(p=p)}\nang only: {a!r}")
    x = np.arange(0, 1450.5, 1.0)
    assert np.all(np.diff(T.BM.diameter(x, p=p)) < 0)
    lt = T.bell(p=p)
    jobs = {"bell03": (T.bell(), {}), "LT71 (p)": (lt, {}), "LT71 (ang)": (T.bell(ang=a), {}), "bell01": (other("bell01"), {})}
    for d in (62, 65, 68, 74, 77, 80, 84, 88):
        jobs[f"D134={d} (p)"] = (T.bell(p=T.solve_p(d)), {})
    for d in (65, 77, 82):
        jobs[f"D134={d} (ang)"] = (T.bell(ang=T.solve_ang(d)), {})
    for h in (0.0, 0.5, 0.8, 1.1, 1.2):
        jobs[f"LT71 hand x{h}"] = (lt, {"hand": h})
    for q in (180.0, 200.0, 235.0):
        jobs[f"LT71 depth {q:.0f}"] = (lt, {"depth": q})
    def one(kv):
        try:
            return kv[0], T.tune(kv[1][0], **kv[1][1])
        except Exception as e:  # noqa: BLE001
            return kv[0], e
    out = {"p": p, "ang": a, "cases": {}, "sens": []}
    with ThreadPoolExecutor(4) as ex:
        for k, r in ex.map(one, jobs.items()):
            if isinstance(r, Exception):
                print(k, "failed:", r)
                continue
            print(line(k, *r), flush=True)
            out["cases"][k] = {"dl": r[0], "cents": r[1].tolist(), "dB": r[2].tolist()}
        # 感度: 位置 x0(マウスピースのリムから)に幅 σ=30 の +2 % の膨らみ。f' は合わせ直さず、倍音ごとのずれの変化だけを見る
        base = T.HEAD + T.tail_rows(lt)
        fine, s = [], 0.0
        for da, db, r, _ in base:
            n = max(1, int(np.ceil(r / 5.0)))
            for i in range(n):
                fine.append((s + r * i / n, s + r * (i + 1) / n, da + (db - da) * i / n, da + (db - da) * (i + 1) / n))
            s += r
        fine = np.array(fine)
        def bump(x0, e=0.02, sg=30.0):
            g = lambda z: 1 + e * np.exp(-((z - x0) / sg) ** 2 / 2)  # noqa: E731
            rows = [(u, v, z1 - z0, "") for z0, z1, u, v in zip(fine[:, 0], fine[:, 1], fine[:, 2] * g(fine[:, 0]), fine[:, 3] * g(fine[:, 1]))]
            return T.cents(rows)[0][:12]
        c0 = bump(0, 0.0)
        xs = np.arange(20, s, 40.0)
        for x0, c in zip(xs, ex.map(bump, xs)):
            out["sens"].append([float(s - x0), *(c - c0).tolist()])
    print("sensitivity: distance from bell rim, d(4->8), d(4), d(6), d(8)  [cents for +2% dia, sigma 30]")
    for r in out["sens"]:
        print(f"{r[0]:7.0f} {r[8] - r[4]:+6.2f} | {r[4]:+6.2f} {r[6]:+6.2f} {r[8]:+6.2f}")
    (T.HERE / "survey.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
