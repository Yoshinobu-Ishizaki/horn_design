"""README の画像を作る(img/)。どれもモデルの形から描く(2026-12-27 ユーザー指示)。

    uv run python cad/model_milano/tools/readme_figures.py views    # 全体 3 枚。最後に表示した形(output/viewer_registry)にマウスピースを足す
    uv run python cad/model_milano/tools/readme_figures.py open_f   # 「押すと F」「押すと B♭」の組み替えの図解。軸・回転子・V4 の実際の断面
"""

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
IMG = HERE.parent / "img"
sys.path[:0] = [str(HERE), str(HERE.parent / "ocp"), str(ROOT / "cad/mouthpiece/ocp")]


def mouthpiece():
    """共通のマウスピース。置き方は model_horner の horner_mouthpiece と同じ: 吹込管の入口の芯線の向きに、INSERT_L 差し込む。"""
    import D176L28T45 as MPC
    import m_mouthpipe as MP
    import mouthpipe_try as MT
    from build123d import Location, Plane

    if abs(MPC.INSERT_L - MT.SHANK_LEN) > 1e-9 or abs(MPC.RECEIVER_D - MT.SHANK_IN) > 1e-9 or abs(MPC.SHANK_TAPER - MT.SHANK_TAPER) > 1e-9:
        raise ValueError("マウスピースと吹込管の差し込みの寸法が合わない")
    w = MP.wire()
    q, t = w.position_at(1.0), w.tangent_at(1.0).normalized()
    out = MPC.C.MP_LEN - MPC.INSERT_L
    print(f"入口 {[round(v, 3) for v in q]}、飛び出し {out:g}")
    return {MPC.NAME: Location(Plane(origin=q + t * out, z_dir=-t)) * MPC.build()[0]}


def views():
    import lever4_motion as LM
    from PIL import Image

    v, t, n, m, ts = LM.SN.load(None)
    v2, t2, n2, m2, _ = LM.mesh(mouthpiece())
    whole = (np.vstack([v, v2]), np.vstack([t, t2 + len(v)]), np.vstack([n, n2]), np.r_[m, m2], ts)
    for x in ("iso", "front", "back"):
        f = IMG / f"model_milano_{x}.png"
        LM.SN.draw(whole, x, 1000, None).convert("RGB").quantize(128, dither=Image.Dither.NONE).save(f, optimize=True)
        print(f, f.stat().st_size, flush=True)


SILVER, BRASS, EDGE, INK, BLUE, ORANGE, RED = "#d3d6da", "#e6bf6a", "#44484e", "#22252a", "#3f7fbf", "#d9742b", "#cc2b2b"


def section(shape, z):
    """z の断面の面 [[外周, 穴, ...], ...]。−Z 側(回転子の側)から見た向き(X を反転)。"""
    from build123d import Pos, Rectangle

    s, out = shape & (Pos(0, 0, z) * Rectangle(120, 120)), []
    for f in s.faces() if s else []:
        loops = []
        for w in (f.outer_wire(), *f.inner_wires()):
            p = np.array([[q.X, q.Y] for q in (w.position_at(u) for u in np.linspace(0, 1, 600))])
            loops.append(p * [-1, 1])
        out.append(loops)
    return out


def paint(ax, faces, color, z=1, lw=1.0, ec=EDGE, **kw):
    from matplotlib.patches import PathPatch
    from matplotlib.path import Path as P

    for loops in faces:
        ps = []
        for i, p in enumerate(loops):
            area = np.sum(p[:-1, 0] * p[1:, 1] - p[1:, 0] * p[:-1, 1])
            ps.append(P(p if (area > 0) == (i == 0) else p[::-1], closed=True))
        ax.add_patch(PathPatch(P.make_compound_path(*ps), facecolor=color, edgecolor=ec, lw=lw, zorder=z, **kw))


def open_f():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import wing_valve as W  # 先に読む(回転子のモジュールへのパスもここで通る)
    import revolver as RV
    from build123d import Rot

    plt.rcParams.update({"font.family": "Noto Sans CJK JP", "text.color": INK, "font.size": 12})
    top = 2 * W.Z  # 反転して置く: 組立の z = top − 回転子の座標
    z = top - (RV.Z0 + RV.Z1) / 2  # 回転子の厚みの真ん中
    rev, rot = W.revolver("valve4"), W.rotor("valve4")
    arm, shaft = section(rev, z), section(rot, z)
    marks = [[p] for loops in section(rev, top - RV.Z1 + 0.2) for p in loops[1:] if np.ptp(p[:, 0]) < 2]  # 印のくぼみ
    turned = lambda a: Rot(0, 0, a) * rot  # noqa: E731
    over = {a: (rev & turned(a)) for a in (0, 90, 180, 270)}
    vol = {a: s.volume if s else 0.0 for a, s in over.items()}
    print("軸と回転子の重なり(mm³):", {a: round(v, 2) for a, v in vol.items()})
    if len(marks) != 3 or max(vol[0], vol[90]) > 1e-3 or min(vol[180], vol[270]) < 1:
        raise ValueError("図の説明(2 方向にだけ入る、印は 1 つと 2 つ)が形と合わない")
    body = section(W.case("valve4"), W.Z) + [f for k in W.knuckles("valve4").values() for f in section(k, W.Z)]

    fig = plt.figure(figsize=(11, 10.4), dpi=110, facecolor="white")
    W_IN, H_IN = fig.get_size_inches()

    def axes(x, y, w, h, title, scale, center=(0, 0), color=INK):
        """左上 (x, y)・大きさ (w, h) インチの枠。scale: 1 インチあたりの mm。"""
        ax = fig.add_axes((x / W_IN, 1 - (y + h) / H_IN, w / W_IN, h / H_IN))
        ax.axis("off")
        ax.set_xlim(center[0] - w * scale / 2, center[0] + w * scale / 2)
        ax.set_ylim(center[1] - h * scale / 2, center[1] + h * scale / 2)
        fig.text((x + w / 2) / W_IN, 1 - (y - 0.16) / H_IN, title, ha="center", va="center", fontsize=13.5, color=color, fontweight="bold")
        return ax

    def note(ax, text, xy, at, ha="center"):
        ax.annotate(text, xy, at, ha=ha, va="center", fontsize=12.5, arrowprops=dict(arrowstyle="-", color=INK, lw=0.9, shrinkA=2, shrinkB=0), zorder=9)

    def joint(ax, a):
        paint(ax, arm, SILVER)
        paint(ax, marks, INK, z=3, lw=0)
        paint(ax, section(turned(a), z), BRASS, z=2)
        if vol[a] > 1:
            paint(ax, section(over[a], z), RED, z=4, lw=0)

    fig.text(0.5, 1 - 0.32 / H_IN, "ローターを 90° ずらして組み、「押すと F」と「押すと B♭」を選ぶ", ha="center", va="center", fontsize=17, fontweight="bold")
    fig.text(0.5, 1 - 0.68 / H_IN, "どれも V4 を回転子の側(−Z 側)から見た断面。V5 も同じ仕組み", ha="center", va="center", fontsize=12)

    ax = axes(0.3, 1.35, 5.1, 2.3, "ローターの軸(かまぼこ形)", 4.0)
    paint(ax, shaft, BRASS)
    note(ax, "丸い側", (2.35, -2.35), (4.6, -3.0), "left")
    for q, at, ha in (((-1.77, 1.77), (-4.6, 3.0), "right"), ((1.77, 1.77), (4.6, 3.0), "left"), ((-1.77, -1.77), (-4.6, -3.0), "right")):
        note(ax, "平らな面", q, at, ha)
    ax = axes(5.6, 1.35, 5.1, 2.3, "回転子の穴(丸い側の逃げが 2 方向)", 8.6, (1.5, -2.6))
    paint(ax, arm, SILVER)
    paint(ax, marks, INK, z=3, lw=0)
    ctr = sorted((q[0].mean(0) for q in marks), key=lambda q: q[0])  # 左の 2 つが「印 2 つ」、右が「印 1 つ」
    note(ax, "印 2 つ", (ctr[0] + ctr[1]) / 2 + [-0.4, -0.4], (-9.5, -7.0), "right")
    note(ax, "印 1 つ", ctr[2] + [0.4, 0.1], (12.5, -0.5), "left")

    for n, (a, t, col) in enumerate(((0, "○ 丸い側を印 1 つへ", BLUE), (90, "○ 丸い側を印 2 つへ", ORANGE), (180, "× 180° 逆", RED), (270, "× 反対へ 90°", RED))):
        x = 0.3 + 2.6 * n
        joint(axes(x, 4.35, 2.6, 1.75, t, 10.8, (2.2, -2.6), col), a)
        fig.text((x + 1.3) / W_IN, 1 - 6.25 / H_IN, "入る" if vol[a] < 1 else "赤い所が当たって入らない", ha="center", va="center", fontsize=12)

    from matplotlib.patches import FancyArrowPatch
    from matplotlib.path import Path as P
    from scipy.interpolate import make_interp_spline

    r = W.bore_r(top - W.Z) - 0.1
    way = {"bb": [(12, -23), (12, -14), (7.6, -7.6), (0, -5.6), (-7.6, -7.6), (-14, -12.6), (-23, -13)],
           "f": [(-23, 11.6), (-13.5, 11.6), (-7.6, 7.6), (-5.6, 0), (-7.6, -7.6), (-14, -12.6), (-23, -13)]}  # 息の道の目安(見た目の矢印)
    label = {"common": ("2番管へ", (-26, -13), "right"), "f": ("F(第 1 から)", (-26, 11.6), "right"), "bb": ("B♭(第 1 から)", (12, -27), "center")}
    for x, a, t, col, port in ((0.3, 0, "印 1 つで組む:離すと B♭、押すと F", BLUE, "bb"), (5.6, 90, "印 2 つで組む:離すと F、押すと B♭", ORANGE, "f")):
        ax = axes(x, 6.95, 5.1, 2.85, t, 17.0, (-6, -5.0), col)
        th = np.radians(270 if port == "bb" else 180) + np.linspace(-np.pi / 2, np.pi / 2, 200)
        half = np.stack([np.cos(th), np.sin(th)], 1) * r
        paint(ax, [[np.vstack([half, half[:1]])]], col, z=1, lw=0, alpha=0.3)  # 息の通る側。ローターの断面で隠れない所 = 通路
        paint(ax, body, SILVER, z=2)
        paint(ax, section(turned(a), W.Z), BRASS, z=3)
        q = np.array(way[port], float)
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
        ax.add_patch(FancyArrowPatch(path=P(make_interp_spline(s, q, k=3)(np.linspace(0, s[-1], 80))), arrowstyle="-|>", mutation_scale=22, lw=3.5, color=col, zorder=5))
        for k, (name, at, ha) in label.items():
            on = k in ("common", port)
            ax.text(*at, name, ha=ha, va="center", fontsize=12.5, color=col if on else "#7d838a", fontweight="bold" if on else "normal", zorder=9)
    fig.text(0.5, 1 - 10.1 / H_IN, "下の 2 つはレバーを離したところ。押すとローターが 90° 回り、もう一方の道に替わる", ha="center", va="center", fontsize=12)
    f = IMG / "open_f_rotor.png"
    fig.savefig(f)
    from PIL import Image

    Image.open(f).convert("RGB").quantize(96, dither=Image.Dither.NONE).save(f, optimize=True)
    print(f, f.stat().st_size)


if __name__ == "__main__":
    for a in sys.argv[1:] or ("views", "open_f"):
        {"views": views, "open_f": open_f}[a]()
