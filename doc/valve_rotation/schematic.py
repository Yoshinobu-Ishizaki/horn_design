"""valve_rotation.md の模式図: 第 1〜3 植込の組立の F 管の階(Z 17)の断面を、OCP のモデルから切って描く。

部品: 植込のケースと枝管(cad/valves/ocp/valve_row.build_row_cached)、ローターと回転子(cad/rotor/ocp/rotor_assy.parts。
第 1 は鏡像)、第 1〜3 抜差(F の階)の外管・中管・桂(cad/valves/ocp/valve{1,2,3}_f{1,2,3}_slide.build)。
+Z(回転子の側)から見る(X 右、Y 上)。第 1 が +X(右)、第 3 が −X(左)。

出力:
- fig/rotor_section.png: 静止の断面に、通路 A・B と口の役割を書き込んだもの
- fig/rotation_dir.png: 静止と、押したとき(第 1 は反時計回り +90°、第 2・3 は時計回り −90°)。回転子(Z 63 の断面)を重ねる
- fig/posture.png: 抜差の頭を右上 45° に向けた構え(重力が真下になるように図を回す)
- fig/midturn.png: 回っている途中(±45°)のブリッジの位置
- fig/linkage.png: レバー・連絡棒・回転子(今の形と、第 1 も時計回りにそろえる 2 案)

    PYTHONDONTWRITEBYTECODE=1 timeout 600 uv run python doc/valve_rotation/schematic.py
"""

from __future__ import annotations

import math
import sys
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import FancyArrowPatch, PathPatch  # noqa: E402
from matplotlib.path import Path as MPath  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for p in ("cad/valves/ocp", "cad/rotor/ocp", "src"):
    sys.path.insert(0, str(ROOT / p))

FIG = HERE / "fig"
plt.rcParams["font.family"] = ["Noto Sans CJK JP", "DejaVu Sans"]
Z_F = 17.0
Z_REV = 63.0  # 回転子の腕の高さ(Z 58.5〜69.5)
ROLE = {45: "主管\n(隣の第 1 へ)", 135: "主管\n(隣の第 3 へ)", 225: "抜差の脚", 315: "抜差の脚"}


def section(shape, z):
    """形を z の平面で切った面の輪郭 [(外周の点列, [内周の点列])]。"""
    from build123d import Plane, Rectangle

    cut = shape.intersect(Plane.XY.offset(z) * Rectangle(400, 400))
    out = []
    if cut is None:
        return out
    for f in cut.faces():
        def pts(w):
            p = [tuple(v)[:2] for v in w.positions(np.linspace(0, 1, 240))] if hasattr(w, "positions") else []
            return np.array(p)
        out.append((pts(f.outer_wire()), [pts(w) for w in f.inner_wires()]))
    return out


def draw(ax, secs, rot=0.0, **kw):
    t = math.radians(rot)
    m = np.array([[math.cos(t), -math.sin(t)], [math.sin(t), math.cos(t)]])
    for outer, inners in secs:
        verts, codes = [], []
        for loop in [outer] + inners:
            if len(loop) < 3:
                continue
            q = loop @ m.T
            verts += list(q) + [q[0]]
            codes += [MPath.MOVETO] + [MPath.LINETO] * (len(q) - 1) + [MPath.CLOSEPOLY]
        if verts:
            ax.add_patch(PathPatch(MPath(verts, codes), **kw))


VALVES = {"valve1": 35.0, "valve2": 0.0, "valve3": -35.0}
PRESS = {"valve1": +90.0, "valve2": -90.0, "valve3": -90.0}  # 押したときのローターの回転(+Z まわり)
FOOT = {"valve1": 135.0, "valve2": 45.0, "valve3": 45.0}  # 静止の回転子の足の向き


def load():
    from shape_cache import cached

    import rotor_assy as RA
    import valve1_f1_slide as F1
    import valve2_f2_slide as F2
    import valve3_f3_slide as F3
    import valve_row as VR

    tic = time.time()
    row = VR.build_row_cached()
    rparts = {n: s for n, s, _ in RA.parts(list(VALVES))}
    slides = {}
    for v, mod in (("valve1", F1), ("valve2", F2), ("valve3", F3)):
        sp = cached(f"vr_doc_{v}_slide", "v1", Path(__file__), lambda mod=mod: mod.build()[0])
        slides[v] = [s for n, s in sp.items() if n.startswith(("outer_tube", "inner_tube", "ferrule"))]
    print(f"loaded ({time.time() - tic:.1f}s)", flush=True)
    secs = {"case": [], "knuckles": [], "slide": [], "rotor": {}, "revolver": {}}
    for v in VALVES:
        case, ks, _ = row[v]
        secs["case"] += section(case, Z_F)
        secs["knuckles"] += sum((section(k, Z_F) for k in ks), [])
        secs["slide"] += sum((section(s, Z_F) for s in slides[v]), [])
        secs["rotor"][v] = section(rparts[f"{v}_rotor"], Z_F)
        secs["revolver"][v] = section(rparts[f"{v}_revolver"], Z_REV)
    from build123d import Pos

    base_rev = dict(RA.base_parts())["revolver"]
    secs["revolver_v1_cw"] = section(Pos(VALVES["valve1"], 0, 0) * base_rev, Z_REV)
    sys.path.insert(0, str(ROOT / "cad" / "lever_bearing" / "ocp"))
    import bearing_on_valve2 as BV
    import lever_assy as LA

    secs["links"] = {}
    for n, (_, v, _, _) in LA.LEVERS.items():
        _, _, pa, pb, _ = BV.link(n)
        secs["links"][v] = (np.array(pa[:2], float), np.array(pb[:2], float))
    print(f"sections ({time.time() - tic:.1f}s)", flush=True)
    return secs


C_CASE, C_KN, C_SL, C_ROT, C_AIR = "#d8b860", "#c8a040", "#b8c8d8", "#5f86b0", "#dcefff"
R_BORE = 11.425  # F 管の階のローターの半径(ケースの内径)


def _r(p, deg, c=(0.0, 0.0)):
    if len(p) == 0:
        return p
    t = math.radians(deg)
    c = np.asarray(c)
    return (p - c) @ np.array([[math.cos(t), -math.sin(t)], [math.sin(t), math.cos(t)]]).T + c


def _rs(secs, deg, c=(0.0, 0.0)):
    return [(_r(o, deg, c), [_r(i, deg, c) for i in ins]) for o, ins in secs]


def base(ax, secs, rots=None, turn=0.0, revolver=False):
    """rots: 植込ごとのローターの回転。turn: 図全体を回す角度(構えの図、原点 = 第 2 の軸まわり)。"""
    rots = rots or {}
    for v, x0 in VALVES.items():
        ax.add_patch(plt.Circle(tuple(_r(np.array([[x0, 0.0]]), turn)[0]), R_BORE, fc=C_AIR, ec="none"))
    draw(ax, _rs(secs["slide"], turn), fc=C_SL, ec="0.35", lw=0.5)
    draw(ax, _rs(secs["knuckles"], turn), fc=C_KN, ec="0.35", lw=0.5)
    draw(ax, _rs(secs["case"], turn), fc=C_CASE, ec="0.35", lw=0.5)
    for v, x0 in VALVES.items():
        a = rots.get(v, 0.0)
        draw(ax, _rs(_rs(secs["rotor"][v], a, (x0, 0)), turn), fc=C_ROT, ec="0.25", lw=0.6)
        if revolver:
            draw(ax, _rs(_rs(secs["revolver"][v], a, (x0, 0)), turn), fc="none", ec="#7030a0", lw=1.0, ls="--")
        for name, p in (("A", (x0, 6.5)), ("B", (x0, -6.5))):
            q = _r(_r(np.array([p]), a, (x0, 0)), turn)[0]
            ax.text(*q, name, ha="center", va="center", fontsize=9, weight="bold", color="#103060", clip_on=True)
    ax.set_aspect("equal")
    ax.axis("off")


def legend(ax, **kw):
    from matplotlib.patches import Patch

    ax.legend(handles=[Patch(fc=C_CASE, ec="0.35", label="ケース"), Patch(fc=C_KN, ec="0.35", label="枝管"),
                       Patch(fc=C_ROT, ec="0.25", label="ローター"), Patch(fc=C_AIR, label="ローターの通路(空気)"),
                       Patch(fc=C_SL, ec="0.35", label="抜差の外管・中管・桂")], fontsize=8, frameon=False, **kw)


def fig_section(secs):
    fig, ax = plt.subplots(figsize=(11.0, 6.4))
    base(ax, secs)
    wb = dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.9)
    for v, x0 in VALVES.items():
        ax.text(x0, 24, f"第 {v[-1]}", ha="center", fontsize=11, bbox=wb)
    lab = {45: "45° の口: 主管", 135: "135° の口: 主管", 225: "225° の口: 抜差の脚", 315: "315° の口: 抜差の脚"}
    pos = {45: (16, 33), 135: (-16, 33), 225: (-14, -55), 315: (14, -55)}
    for a, t in lab.items():
        u = np.array([math.cos(math.radians(a)), math.sin(math.radians(a))])
        ax.annotate(t, xy=u * 12.5, xytext=pos[a], fontsize=8.5, ha="center", va="center", bbox=wb, annotation_clip=False,
                    arrowprops=dict(arrowstyle="-", color="0.3", lw=0.7))
    ax.text(0, -62, "下へ: 第 1〜3 抜差の外管・中管(この断面は F の階。B♭ の階 Z 34 でも同じ向きに出る)。その先に頭管", ha="center", fontsize=9, clip_on=False)
    ax.set_xlim(-58, 58)
    ax.set_ylim(-46, 38)
    ax.set_title("第 1〜3 植込の組立、静止。断面 Z 17(F 管の階)、+Z(回転子の側)から見る", fontsize=10)
    legend(ax, loc="center left", bbox_to_anchor=(1.0, 0.5))
    fig.tight_layout()
    fig.savefig(FIG / "rotor_section.png", dpi=110, bbox_inches="tight")
    plt.close(fig)


HEAD_DEG = 45.0  # 構え: 抜差の頭(−Y)が、+Z から見て右上 45° を向く(座奏の休み・非演奏時。30° から戻した、2026-12-21)


def fig_posture(secs):
    """抜差の頭を右上へ向けた構えで、重力が真下になるように図全体を回す。"""
    turn = HEAD_DEG - 270.0
    fig, ax = plt.subplots(figsize=(8.6, 8.0))
    base(ax, secs, turn=turn)
    for v, x0 in VALVES.items():
        c = _r(np.array([[x0, 0.0]]), turn)[0]
        ax.text(*(c + [-15, 6]), f"第 {v[-1]}", ha="center", fontsize=10)
    ax.annotate("", xy=(-52, -40), xytext=(-52, -18), arrowprops=dict(arrowstyle="-|>", color="k", lw=2))
    ax.text(-50, -29, "重力(下)", fontsize=9, va="center")
    ax.text(-22, -40, "各植込で下になるのは 135° の口(主管)。\n通路 B の 225° の脚は水平になり、\n抜差から降りた水がたまる", fontsize=8.5, color="#a02020", ha="center")
    ax.text(44, 46, "抜差(頭は右上)", fontsize=9, ha="center", rotation=HEAD_DEG)
    ax.set_xlim(-58, 70)
    ax.set_ylim(-46, 70)
    ax.set_title(f"座奏の休み: 抜差の頭を右上 {HEAD_DEG:.0f}° に向けた構え(静止、Z 17 の断面、+Z から見る)", fontsize=10)
    fig.tight_layout()
    fig.savefig(FIG / "posture.png", dpi=110)
    plt.close(fig)


def fig_rotation(secs):
    fig, axs = plt.subplots(1, 2, figsize=(14.0, 5.6))
    for ax, (title, rots) in zip(axs, [("静止", {}), ("押した: 第 1 は反時計回り +90°、第 2・3 は時計回り −90°", PRESS)]):
        base(ax, secs, rots, revolver=True)
        for v, x0 in VALVES.items():
            ax.text(x0, 21, f"第 {v[-1]}", ha="center", fontsize=11)
            if rots:
                a0, a1 = FOOT[v], FOOT[v] + rots[v]
                r = 16.0
                p0 = (x0 + r * math.cos(math.radians(a0)), r * math.sin(math.radians(a0)))
                p1 = (x0 + r * math.cos(math.radians(a1)), r * math.sin(math.radians(a1)))
                ax.add_patch(FancyArrowPatch(p0, p1, connectionstyle=f"arc3,rad={-0.42 if rots[v] < 0 else 0.42}",
                                             arrowstyle="-|>", mutation_scale=15, color="#c03030", lw=2, zorder=5))
        ax.set_xlim(-58, 58)
        ax.set_ylim(-48, 30)
        ax.set_title(title, fontsize=11)
    fig.suptitle("第 1〜3 植込の断面(Z 17)。破線は回転子(Z 63 の断面)。+Z(回転子の側)から見る", fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(FIG / "rotation_dir.png", dpi=100)
    plt.close(fig)


def fig_midturn(secs):
    """回っている途中(45°)。時計回りと反時計回りで、ローターのブリッジ(通路の端の間の壁)が口を横切る様子を比べる。"""
    hw = math.degrees(math.asin(6.0 / R_BORE))  # 口・通路の端の、外面での半分の角度(内径 12)
    fig, axs = plt.subplots(1, 3, figsize=(13.0, 5.0))
    for ax, (title, a) in zip(axs, [("静止", 0.0), ("時計回りに 45°(途中)", -45.0), ("反時計回りに 45°(途中)", 45.0)]):
        base(ax, secs, {"valve2": a})
        for c in (0.0, 180.0):  # ブリッジ(静止の中心の角度)。通路 A・B の直線は外面を突き抜けるので、90°・270° に壁はない
            th = np.radians(np.linspace(c + a - (45 - hw), c + a + (45 - hw), 20))
            ax.plot(R_BORE * np.cos(th), R_BORE * np.sin(th), color="#d02020", lw=4, solid_capstyle="butt", zorder=6)
        for p in (45, 135, 225, 315):
            u = np.array([math.cos(math.radians(p)), math.sin(math.radians(p))])
            ax.text(*(u * 19), f"{p}°", ha="center", va="center", fontsize=8, color="0.3",
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))
        if a:
            th = np.radians(np.linspace(100, 100 + a, 20))
            ax.annotate("", xy=(15.5 * math.cos(th[-1]), 15.5 * math.sin(th[-1])), xytext=(15.5 * math.cos(th[0]), 15.5 * math.sin(th[0])),
                        arrowprops=dict(arrowstyle="-|>", color="#c03030", lw=1.8, connectionstyle=f"arc3,rad={-0.3 if a < 0 else 0.3}"))
        ax.set_xlim(-24, 24)
        ax.set_ylim(-24, 24)
        ax.set_title(title, fontsize=11)
    fig.suptitle("第 2 植込の断面(Z 17)。赤はローターのブリッジ(通路 A と B の間の壁)。+Z(回転子の側)から見る", fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(FIG / "midturn.png", dpi=100)
    plt.close(fig)


SLOT_X = {"valve1": 21.0, "valve2": 0.0, "valve3": -21.0}  # レバーホルダの溝の x


def fig_linkage(secs):
    """レバー・連絡棒・回転子を +Z から見た図。今の形と、第 1 も時計回りにそろえる 2 つの案(足を張り出す・連絡棒を曲げる)。"""
    fig, axs = plt.subplots(1, 3, figsize=(15.0, 6.4))
    titles = ["Dahlia: 第 1 は反時計回り(回転子を鏡像に)", "第 1 も時計回り: レバーの足を張り出す", "第 1 も時計回り: 連絡棒を曲げて張り出す"]
    for k, (ax, title) in enumerate(zip(axs, titles)):
        for v, x0 in VALVES.items():
            ax.add_patch(plt.Circle((x0, 0), R_BORE, fc="#eef3f8", ec="0.6", lw=0.8, ls=":"))
            ax.plot([x0], [0], "+", color="0.4")
            rev = secs["revolver_v1_cw"] if (v == "valve1" and k > 0) else secs["revolver"][v]
            draw(ax, rev, fc="#d9c8ec", ec="#7030a0", lw=1.0)
            a, b = secs["links"][v]
            if v == "valve1" and k > 0:
                a = np.array([x0 + 7.071, 7.071])  # 鏡像にしない回転子の足の上
            gx = SLOT_X[v]
            ax.plot([gx, gx], [b[1], b[1] + 30], color="0.45", lw=7, solid_capstyle="butt", zorder=2)  # レバー(溝の中)
            off = v == "valve1" and k > 0
            if k == 1 and off:  # 足(突起)を張り出す
                bb = np.array([a[0], b[1]])
                ax.plot([gx, bb[0]], [b[1], b[1]], color="#d02020", lw=4, zorder=3)
                ax.annotate(f"足の張り出し {bb[0] - gx:.0f}", xy=((gx + bb[0]) / 2, b[1] + 4.5), ha="center", fontsize=8.5, color="#d02020")
                ax.plot([a[0], bb[0]], [a[1], bb[1]], color="0.15", lw=2.2, zorder=4)
                b = bb
            elif k == 2 and off:  # 連絡棒を曲げる
                ax.plot([gx, b[0]], [b[1], b[1]], color="0.3", lw=4, zorder=3)
                ym = (a[1] + b[1]) / 2
                pts = np.array([a, [a[0], ym - 4], [b[0], ym + 4], b])
                ax.plot(pts[:, 0], pts[:, 1], color="#d02020", lw=2.4, zorder=4)
                ax.annotate(f"連絡棒の張り出し {a[0] - b[0]:.0f}", xy=(a[0] + 1.5, ym), fontsize=8.5, color="#d02020")
            else:
                ax.plot([gx, b[0]], [b[1], b[1]], color="0.3", lw=4, zorder=3)  # 突起 3.5(と溝の半分)
                ax.plot([a[0], b[0]], [a[1], b[1]], color="0.15", lw=2.2, zorder=4)
            for p, nm in ((a, "A"), (b, "B")):
                ax.add_patch(plt.Circle(tuple(p), 2.5, fc="white", ec="k", lw=1.0, zorder=5))
                ax.text(p[0] + (3.3 if nm == "A" else -3.3), p[1] - 0.2, nm, fontsize=8, ha="center", va="center", zorder=6)
            ax.annotate("", xy=(a[0], a[1] - 7), xytext=(a[0], a[1] - 1), arrowprops=dict(arrowstyle="-|>", color="#1060c0", lw=1.6), zorder=6)
            cw = (a[0] - x0) > 0
            th = np.radians([30, -30]) if cw else np.radians([150, 210])
            r = 15.5
            ax.add_patch(FancyArrowPatch((x0 + r * math.cos(th[0]), r * math.sin(th[0])), (x0 + r * math.cos(th[1]), r * math.sin(th[1])),
                                         connectionstyle=f"arc3,rad={-0.35 if cw else 0.35}", arrowstyle="-|>", mutation_scale=13, color="#c03030", lw=1.8, zorder=6))
            ax.text(x0, -19, f"第 {v[-1]}\n{'時計回り' if cw else '反時計回り'}", ha="center", va="top", fontsize=9)
            ax.text(gx, b[1] + 32, f"溝 x={gx:+.0f}" if gx else "溝 x=0", ha="center", fontsize=8, color="0.3")
        ax.set_xlim(-55, 58)
        ax.set_ylim(-30, 80)
        ax.set_aspect("equal")
        ax.axis("off")
        ax.set_title(title, fontsize=10.5)
    fig.suptitle("+Z(回転子の側)から見る。紫: 回転子(Z 63 の断面)、A: 回転子側の玉、B: レバー側の玉、灰: レバー、青矢印: 押したとき連絡棒が A を押す向き", fontsize=10)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(FIG / "linkage.png", dpi=100)
    plt.close(fig)


def main():
    FIG.mkdir(exist_ok=True)
    secs = load()
    fig_section(secs)
    fig_rotation(secs)
    fig_posture(secs)
    fig_midturn(secs)
    fig_linkage(secs)
    print("saved fig/rotor_section.png, fig/rotation_dir.png, fig/posture.png, fig/midturn.png, fig/linkage.png")


if __name__ == "__main__":
    main()
