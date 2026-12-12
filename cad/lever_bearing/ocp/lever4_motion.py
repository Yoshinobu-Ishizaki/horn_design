"""第 4 レバーの動作の解析と動画(GIF)(2026-12-12)。

機構: 回転子(第 4 植込の軸まわり)の玉 A と、レバー(鍵管の軸まわり)の玉 B を、長さ一定(A–B 31)の連絡棒でつなぐ。
A・B はどちらも z = 71、2 つの回転軸は Z に平行なので、平面の四節リンク(固定節 = 2 つの軸の間、原動節 = レバー、従動節 = 回転子)。
- 押す: 指板を押すとレバーが鍵管の軸まわりに回り、連絡棒が回転子を押して、ローターが 90° 回る(回転子の足がもう一方のストッパーのゴムに当たって止まる)。
- 戻す: レバーの軸のダブルトーションばね(モデルにはない)がレバーを戻し、ローターが逆に回って、元のゴムに当たって止まる。

解析(摩擦・質量なし、静的・運動学):
- 回転子の角 φ(0〜90°)ごとに、連絡棒の長さが変わらないレバーの角 θ を解く(bearing_on_valve2._solve_angle と同じ)。
- 速度比 dθ/dφ、指の送り(指板の中心の円弧の長さ)、てこ比 T_rotor / F_finger = r_f · dθ/dφ(仮想仕事。指の力は円弧の接線向き)。
  ばねの戻し: 回転子に効くトルク = レバーのばねのトルク × dθ/dφ。
- 回転のロック(死点): レバー側の玉 B・回転子の玉 A・ローターの軸 Q が一直線(∠BAQ = 180° または 0°)になると、連絡棒の力が
  ローターの軸を通り、回転子にトルクがかからない(戻りでばねが回せない)。∠BAQ と、伝達角 μ(連絡棒と、各玉の速度の向きのなす角を 90° から
  引いたもの。90° が理想、0° で死点。μA = |90° − ∠BAQ| の余角)を見る。連絡棒はくの字だが、両端は玉なので力は玉の中心を結ぶ直線 A–B に沿う。
- 伝達角 μ、連絡棒の力 F_link = T_rotor / (r_A · sin μ_A)。
- 玉の継手の振れ(外輪+軸の、玉に対する回り)。
- 回転子との干渉(--clear): 回転子と一緒に回る部品(回転台・回転子側の玉)と、連絡棒・2 つの外輪+軸・レバー側の玉・レバー・指板の距離。
- すき間(--clear): 動く部品(レバー・指板・玉・外輪・連絡棒・回転台)と、ベル・植込・ストッパー・ゴム・レバーホルダ・B♭ 戻りの距離。
  両端では、回転台(回転子の足)とストッパーのゴムの距離(当たっているか)。

形は全体の表示の記録(output/viewer_registry、静止の状態)から読む。先に全体を表示しておく。

    uv run python cad/lever_bearing/ocp/lever4_motion.py [--clear] [--gif] [--step 2.5]
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bearing_on_valve2 as BV  # noqa: E402  (import パスも整える)

ROOT = next(p for p in HERE.parents if (p / "pyproject.toml").exists())
REG = ROOT / "output/viewer_registry"
OUT_GIF = HERE.parent / "lever4_motion.gif"
OUT_PNG = HERE.parent / "lever4_motion_analysis.png"

ROTOR_MOVES = ["valve4_rotor", "valve4_revolver", "valve4_lever_bearing_ball"]  # 回転子と一緒に回る
LEVER_MOVES = ["lever4", "lever4_finger_plate", "lever4_bearing_ball"]  # レバーと一緒に回る
FIXED = ["bell03_bell_wall", "valve4_case", "valve4_stopper", "valve4_stopper_rubber_1", "valve4_stopper_rubber_2", "lever4_holder",
         "lever4_key_tube", "bb_return_wall", "ferrule_bbr_v1", "ferrule_bbr_u", "valve4_valve_cap"]


def arg(k, d):
    return type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d


def points():
    """(鍵管の軸 P(x, y), 植込の軸 Q(x, y), 玉 A, 玉 B)(静止、z = 71)。"""
    import lever4 as L4
    import lever4_holder as L4H
    import valve12_ferrules as VF
    import valve_row as VR

    piv4 = L4H.pivot(*VF.bbr_v1_joint())
    _, c4 = BV.valve4_aux()
    r4, _ = L4.rod_direction(piv4, c4, (VR.VALVES["valve4"], 0.0))
    _, c4 = BV.valve4_aux(r4)
    b4 = np.array(c4) + L4.link_len() * r4
    return np.array(piv4[:2], float), np.array([VR.VALVES["valve4"], 0.0]), np.array(c4, float), b4


def rot2(v, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([c * v[0] - s * v[1], s * v[0] + c * v[1]])


def kinematics(P, Q, A, B, finger, phis):
    """回転子の角 φ(度)ごとの表。finger: 指板の中心(静止、xy)。"""
    L = float(np.linalg.norm(B[:2] - A[:2]))  # z が同じなので平面の長さ
    rA, rB, rF = np.linalg.norm(A[:2] - Q), np.linalg.norm(B[:2] - P), np.linalg.norm(finger - P)

    def theta(phi):
        a = Q + rot2(A[:2] - Q, phi)
        return BV._solve_angle(lambda t: float(np.linalg.norm(a - (P + rot2(B[:2] - P, t)))) - L)

    th = np.array([theta(p) for p in phis])
    dth = np.gradient(th, phis)  # dθ/dφ
    rows = []
    for p, t, k in zip(phis, th, dth):
        a = Q + rot2(A[:2] - Q, p)
        b = P + rot2(B[:2] - P, t)
        u = (b - a) / np.linalg.norm(b - a)  # 連絡棒 A → B
        va = rot2(a - Q, 90) / rA  # A の速度の向き(φ が増える向き)
        vb = rot2(b - P, 90) / rB  # B の速度の向き(θ が増える向き)
        muA = math.degrees(math.acos(min(1, abs(float(u @ va)))))  # 伝達角(力の向きと速度の向きの余角: 90° が理想)
        muB = math.degrees(math.acos(min(1, abs(float(u @ vb)))))
        muA, muB = 90 - muA, 90 - muB
        link_deg = math.degrees(math.atan2(u[1], u[0]))
        ang = lambda p1, p0, p2: math.degrees(math.acos(np.clip((p1 - p0) @ (p2 - p0) / np.linalg.norm(p1 - p0) / np.linalg.norm(p2 - p0), -1, 1)))  # noqa: E731
        rows.append(dict(phi=p, theta=t, dth=k, travel=rF * math.radians(abs(t)), ma=rF * abs(k), muA=muA, muB=muB,
                         BAQ=ang(b, a, Q), PBA=ang(P, b, a),
                         link=link_deg, jointA=link_deg - p, jointB=link_deg - t, a=a, b=b))
    return rows, dict(L=L, rA=rA, rB=rB, rF=rF)


def place(shapes, A, B, P, Q, phi, th):
    """回転子 φ・レバー θ の状態の形 {名前: 形}(連絡棒と 2 つの外輪+軸は置き直す)。"""
    from build123d import Pos, Rot

    R = Pos(Q[0], Q[1], 0) * Rot(0, 0, phi) * Pos(-Q[0], -Q[1], 0)
    T = Pos(P[0], P[1], 0) * Rot(0, 0, th) * Pos(-P[0], -P[1], 0)
    d = {}
    for n in ROTOR_MOVES:
        d[n] = R * shapes[n]
    for n in LEVER_MOVES:
        d[n] = T * shapes[n]
    d["valve4_lever_bearing_outer"], d["lever4_bearing_outer"], d["lever4_link_rod"], _ = BV._link4_shapes(R * Pos(*A), T * Pos(*B))
    return d


def load(names):
    from build123d import import_brep

    return {n: import_brep(str(REG / f"{n}.brep")) for n in names if (REG / f"{n}.brep").exists()}


def clearances(shapes, A, B, P, Q, rows):
    """φ ごとの、動く部品と固定の部品の最小距離。両端では回転台とゴム。"""
    out = []
    for r in rows:
        d = place(shapes, A, B, P, Q, r["phi"], r["theta"])
        mv = {k: v for k, v in d.items() if k != "valve4_rotor"}  # ローター本体はケースの中で回る(ケースとのすき間は設計の外)
        best = {}
        for f in FIXED:
            if f not in shapes:
                continue
            for k, s in mv.items():
                if k == "valve4_revolver" and f.startswith("valve4_stopper"):
                    continue  # 回転台とストッパーは別に見る
                if f == "valve4_case" and k in ("valve4_revolver", "valve4_lever_bearing_ball", "valve4_lever_bearing_outer"):
                    continue  # 回転台はケースの上で回る(ケースとのすき間は設計の外)
                if f == "lever4_key_tube" and k == "lever4":
                    continue  # 鍵管はレバーの孔に通っている
                dd = s.distance_to(shapes[f])
                if f not in best or dd < best[f][0]:
                    best[f] = (dd, k)
        rub = {f: d["valve4_revolver"].distance_to(shapes[f]) for f in ("valve4_stopper_rubber_1", "valve4_stopper_rubber_2")}
        mm = {}
        for k in ("valve4_lever_bearing_outer", "lever4_link_rod", "lever4_bearing_outer", "lever4_bearing_ball", "lever4", "lever4_finger_plate"):
            dd = d["valve4_revolver"].distance_to(d[k])
            ov = 0.0
            if dd < 1e-6:
                x = d["valve4_revolver"] & d[k]
                ov = x.volume if x is not None else 0.0
            mm[k] = (dd, ov)
        out.append((r["phi"], best, rub, mm))
    return out


# ---- 絵 ----
SILVER, BRASS, RUBBER, RED = np.array([200, 202, 206]), np.array([226, 178, 76]), np.array([30, 30, 32]), np.array([220, 60, 50])


def color_of(name):
    if "rubber" in name:
        return RUBBER
    if name in ("lever4_link_rod",):
        return RED
    import top_spin_gif as T

    return SILVER if T.material(name) == 1 else BRASS


def mesh_of(shape):
    import top_spin_gif as T

    return T.tessellate(shape)


def draw(meshes, window, size, title, lines, marks=()):
    """+Z 側から見る(画面の右 = +X、上 = +Y、手前 = +z)。meshes: [(頂点, 三角形, 色)]。window: (x0, x1, y0, y1)。"""
    from PIL import Image, ImageDraw

    W, H = size
    x0, x1, y0, y1 = window
    s = min(W / (x1 - x0), H / (y1 - y0))
    SS = 2
    img = Image.new("RGB", (W * SS, H * SS), (250, 250, 248))
    dr = ImageDraw.Draw(img)
    light = np.array([-0.3, 0.4, 0.87])
    light /= np.linalg.norm(light)
    allp, allc, alld = [], [], []
    for v, t, c in meshes:
        if not len(t):
            continue
        a, b, cc = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
        n = np.cross(b - a, cc - a)
        nl = np.linalg.norm(n, axis=1)
        ok = (nl > 1e-12) & (n[:, 2] > 0)
        ctr = (a + b + cc) / 3
        ok &= (ctr[:, 0] > x0 - 20) & (ctr[:, 0] < x1 + 20) & (ctr[:, 1] > y0 - 20) & (ctr[:, 1] < y1 + 20)
        if not ok.any():
            continue
        n = n[ok] / nl[ok, None]
        lam = np.clip(n @ light, 0, 1)
        spec = np.clip(n @ ((light + [0, 0, 1]) / np.linalg.norm(light + [0, 0, 1])), 0, 1) ** 20
        col = np.clip(c * (0.4 + 0.6 * lam[:, None]) + 255 * 0.4 * spec[:, None], 0, 255).astype(int)
        tri = np.stack([a[ok], b[ok], cc[ok]], 1)
        allp.append(tri)
        allc.append(col)
        alld.append(ctr[ok, 2])
    tri, col, dep = np.concatenate(allp), np.concatenate(allc), np.concatenate(alld)
    o = np.argsort(dep)
    X = ((tri[o, :, 0] - x0) * s) * SS
    Y = ((y1 - tri[o, :, 1]) * s) * SS
    C = col[o]
    for k in range(len(o)):
        dr.polygon([(X[k, 0], Y[k, 0]), (X[k, 1], Y[k, 1]), (X[k, 2], Y[k, 2])], fill=tuple(C[k]))
    img = img.resize((W, H), Image.LANCZOS)
    dr = ImageDraw.Draw(img)
    to = lambda q: ((q[0] - x0) * s, (y1 - q[1]) * s)  # noqa: E731
    for pts, c, w in marks:  # 線(点 1 つなら丸)
        if len(pts) == 1:
            x, y = to(pts[0])
            dr.ellipse((x - 3, y - 3, x + 3, y + 3), fill=c)
        else:
            dr.line([to(q) for q in pts], fill=c, width=w)
    font = _font(13)
    dr.text((8, 6), title, fill=(30, 30, 30), font=_font(15))
    for i, ln in enumerate(lines):
        dr.text((8, 28 + 17 * i), ln, fill=(40, 40, 40), font=font)
    return img


def _font(sz):
    from PIL import ImageFont

    for f in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if Path(f).exists():
            return ImageFont.truetype(f, sz)
    return ImageFont.load_default()


def chart(rows, phi_now, size):
    """右の欄: θ(φ) とてこ比・伝達角、今の φ に印。"""
    import io

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from PIL import Image

    plt.rcParams["font.family"] = ["Noto Sans CJK JP", "DejaVu Sans"]
    ph = np.array([r["phi"] for r in rows])
    fig, ax = plt.subplots(3, 1, figsize=(size[0] / 100, size[1] / 100), dpi=100, sharex=True)
    ax[0].plot(ph, [r["theta"] for r in rows], color="#2a6fb0")
    ax[0].set_ylabel("レバー θ [°]")
    ax[1].plot(ph, [r["ma"] for r in rows], color="#b0602a")
    ax[1].set_ylabel("T/F [mm]")
    ax[2].plot(ph, [r["BAQ"] for r in rows], label="∠B-A-軸", color="#d03030", ls="--")
    ax[2].plot(ph, [r["muA"] for r in rows], label="μA 回転子", color="#3a9a4a")
    ax[2].plot(ph, [r["muB"] for r in rows], label="μB レバー", color="#8a4ab0")
    ax[2].set_ylabel("角 [°]")
    ax[2].legend(fontsize=7, loc="lower right")
    ax[2].set_xlabel("ローター φ [°]")
    for a in ax:
        a.axvline(phi_now, color="#d03030", lw=1)
        a.grid(alpha=0.3)
        a.tick_params(labelsize=7)
        a.yaxis.label.set_size(8)
    ax[2].xaxis.label.set_size(8)
    fig.tight_layout(pad=0.4)
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)
    buf.seek(0)
    return Image.open(buf).convert("RGB")


def timeline():
    """(φ, 段階) の並び。押す(一定の速さに近い)→ 押し切り(止まる)→ 離す(ばねで加速して戻る)→ 止まる。時間の尺度は目安。"""
    seq = []
    for k in range(25):  # 押す
        s = k / 24
        seq.append((90 * (0.5 - 0.5 * math.cos(math.pi * s)), "押す"))
    seq += [(90.0, "押し切り(足がゴムに当たる)")] * 6
    for k in range(1, 15):  # 戻る(ばね: 初めはゆっくり、だんだん速く)
        s = k / 14
        seq.append((90 * (1 - s * s), "離す(ばねで戻る)"))
    seq += [(0.0, "元のゴムに当たって止まる")] * 8
    return seq


def make_gif(shapes, A, B, P, Q, rows, info):
    from PIL import Image

    phis = np.array([r["phi"] for r in rows])
    view = ["valve4_case", "valve4_stopper", "valve4_stopper_rubber_1", "valve4_stopper_rubber_2", "lever4_holder",
            "lever4_key_tube", "bb_return_wall", "ferrule_bbr_v1", "valve4_valve_cap"]
    static = [(*mesh_of(shapes[n]), color_of(n)) for n in view if n in shapes and n != "valve4_valve_cap"]
    W, H, CW = 440, 440, 300
    bph = np.arange(0, 90 + 1e-9, 7.5)
    bgap = []
    for ph in bph:  # 指板とベルの距離(間は補間)
        th = float(np.interp(ph, phis, [r["theta"] for r in rows]))
        bgap.append(place(shapes, A, B, P, Q, ph, th)["lever4_finger_plate"].distance_to(shapes["bell03_bell_wall"]))
    bell_gap = lambda ph: float(np.interp(ph, bph, bgap))  # noqa: E731
    frames = []
    cache = {}
    for phi, stage in timeline():
        th = float(np.interp(phi, phis, [r["theta"] for r in rows]))
        key = round(phi, 3)
        if key not in cache:
            d = place(shapes, A, B, P, Q, phi, th)
            cache[key] = [(*mesh_of(s), color_of(n)) for n, s in d.items() if n != "valve4_rotor"]
        r = min(rows, key=lambda q: abs(q["phi"] - phi))
        lines = [f"ローター φ {phi:5.1f}°   レバー θ {th:+6.2f}°",
                 f"指の送り {info['rF'] * math.radians(abs(th)):5.2f} mm   T/F {r['ma']:5.2f} mm",
                 f"伝達角 μA {r['muA']:4.1f}°  μB {r['muB']:4.1f}°",
                 f"∠B-A-軸 {r['BAQ']:5.1f}°(0° か 180° で死点)",
                 f"指板とベル {bell_gap(phi):.2f} mm(ベルは表示しない)"]
        a, b = r["a"], r["b"]
        marks = [([b, a], (220, 40, 40), 2), ([a, Q], (40, 110, 220), 2), ([P, b], (60, 160, 60), 1),
                 ([Q], (40, 110, 220)), ([P], (60, 160, 60)), ([a], (220, 40, 40)), ([b], (220, 40, 40))]
        marks = [(m[0], m[1], m[2] if len(m) > 2 else 0) for m in marks]
        left = draw(static + cache[key], (22, 100, -22, 78), (W, H), f"第 4 レバー: {stage}", lines, marks)
        img = Image.new("RGB", (W + CW, H), (250, 250, 248))
        img.paste(left, (0, 0))
        img.paste(chart(rows, phi, (CW, H)), (W, 0))
        frames.append(img)
    pal = frames[0].quantize(colors=128, method=Image.Quantize.MEDIANCUT)
    q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    q[0].save(OUT_GIF, save_all=True, append_images=q[1:], duration=80, loop=0, optimize=True)
    print(f"{OUT_GIF} {OUT_GIF.stat().st_size / 1e6:.2f} MB, {len(frames)} frames")


def main() -> None:
    step = arg("--step", 2.5)
    P, Q, A, B = points()
    shapes = load(ROTOR_MOVES + LEVER_MOVES + FIXED)
    fp = shapes["lever4_finger_plate"].center()
    finger = np.array([fp.X, fp.Y])
    phis = np.arange(0, 90 + 1e-9, 0.5)
    rows, info = kinematics(P, Q, A, B, finger, phis)
    print(f"pivot (key tube axis) {np.round(P, 4).tolist()}, valve 4 axis {Q.tolist()}, A {np.round(A, 4).tolist()}, B {np.round(B, 4).tolist()}; "
          f"link {info['L']:.4f}, crank rA {info['rA']:.4f}, lever arm rB {info['rB']:.4f}, finger radius rF {info['rF']:.4f} "
          f"(finger plate centre {np.round(finger, 3).tolist()}), ground {np.linalg.norm(Q - P):.4f}")
    th = np.array([r["theta"] for r in rows])
    ma = np.array([r["ma"] for r in rows])
    print(f"lever turn 0 -> {th[-1]:+.4f} deg; finger travel {rows[-1]['travel']:.3f} mm (arc at rF)")
    print("phi  theta   dth/dphi  travel  T/F[mm]  muA   muB   link  jointA jointB")
    for r in rows[:: int(round(10 / 0.5))]:
        print(f"{r['phi']:4.0f} {r['theta']:+7.3f} {r['dth']:+7.4f} {r['travel']:6.3f} {r['ma']:7.3f} {r['muA']:5.1f} {r['muB']:5.1f} "
              f"{r['link']:+7.2f} {r['jointA']:+7.2f} {r['jointB']:+7.2f}")
    mu = [min(r["muA"], r["muB"]) for r in rows]
    k = int(np.argmin(mu))
    print(f"T/F (rotor torque per finger force) {ma.min():.3f} .. {ma.max():.3f} mm (mean {ma.mean():.3f}); "
          f"min transmission angle {mu[k]:.2f} deg at phi {rows[k]['phi']:.1f}; dth/dphi {min(r['dth'] for r in rows):.4f} .. {max(r['dth'] for r in rows):.4f} "
          f"(no dead point if > 0 throughout)")
    bq = [r["BAQ"] for r in rows]
    pb = [r["PBA"] for r in rows]
    kb = int(np.argmax(np.abs(np.array(bq) - 90)))
    print(f"lock check: angle B-A-Q (lever ball - rotor ball - rotor axis; 180 or 0 = dead point) {min(bq):.2f} .. {max(bq):.2f} deg, "
          f"farthest from 90 at phi {rows[kb]['phi']:.1f} ({bq[kb]:.2f} deg, {min(bq[kb], 180 - bq[kb]):.2f} deg from a straight line); "
          f"angle P-B-A (key tube axis - lever ball - rotor ball) {min(pb):.2f} .. {max(pb):.2f} deg")
    for r in rows[:: int(round(10 / 0.5))]:
        print(f"  phi {r['phi']:4.0f}: B-A-Q {r['BAQ']:6.2f}  P-B-A {r['PBA']:6.2f}")
    jA = [r["jointA"] for r in rows]
    jB = [r["jointB"] for r in rows]
    print(f"ball joint swing (outer+rod relative to its ball): A {min(jA) - jA[0]:+.2f} .. {max(jA) - jA[0]:+.2f} deg, "
          f"B {min(jB) - jB[0]:+.2f} .. {max(jB) - jB[0]:+.2f} deg")
    # 指の力 1 N あたり: 回転子のトルク、連絡棒の力
    for r in (rows[0], rows[len(rows) // 2], rows[-1]):
        T = r["ma"]  # N·mm(F = 1 N)
        Fl = T / (info["rA"] * math.sin(math.radians(r["muA"])))
        print(f"  phi {r['phi']:.0f}: finger 1 N -> rotor torque {T:.3f} N·mm, link force {Fl:.3f} N; "
              f"spring: lever torque 1 N·mm -> rotor torque {abs(r['dth']):.3f} N·mm")
    if "--clear" in sys.argv:
        cl = clearances(shapes, A, B, P, Q, [r for r in rows if abs(r["phi"] / step - round(r["phi"] / step)) < 1e-9])
        for phi, best, rub, mm in cl:
            print(f"  phi {phi:5.1f}: revolver vs " + ", ".join(f"{k} {dd:.3f}" + (f" (overlap {ov:.4f})" if ov > 1e-9 else "") for k, (dd, ov) in mm.items()))
            near = sorted(best.items(), key=lambda kv: kv[1][0])[:3]
            print(f"  phi {phi:5.1f}: " + ", ".join(f"{f} {d:.3f} ({k})" for f, (d, k) in near)
                  + f"; revolver–rubber 1 {rub['valve4_stopper_rubber_1']:.3f}, rubber 2 {rub['valve4_stopper_rubber_2']:.3f}")
        for f in FIXED:
            vals = [(best[f][0], phi, best[f][1]) for phi, best, _, _ in cl if f in best]
            if vals:
                m = min(vals)
                print(f"  min over the stroke: {f} {m[0]:.4f} at phi {m[1]:.1f} ({m[2]})")
        for k in cl[0][3]:
            m = min((c[3][k][0], c[0]) for c in cl)
            print(f"  min over the stroke: revolver vs {k} {m[0]:.4f} at phi {m[1]:.1f}")
    if "--gif" in sys.argv:
        make_gif(shapes, A, B, P, Q, rows, info)
        chart(rows, -10, (520, 560)).save(OUT_PNG)
        print(OUT_PNG)


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT / "cad/model202611/render"))
    main()
