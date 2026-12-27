"""model_milano の 1番管と 2番管: V4 の右下の口(+X 向きで、+Z へ上がる。角度は wing_valve.V4_BEND)からベルの細い端まで。

形(model_a103 と同じ考え方。2026-12-26 ユーザー指示): V4 の口から U 字で折り返し、ベルの平面の中を −X へまっすぐ進み、左側の大きな C と
下を回る円弧でベルへつながる。直線から先はすべてベルの平面の中。

- 直線は y = LINE_Y。U 字は、口から上がりながら回ってベルの平面へ入り、いったん直線より −Y へ下がってから S 字で直線の始まり(x = U_X)へつながる
  1 本の滑らかな曲線(m_route.tube)。S 字で長さを稼いだ分、主管頭を −X へ寄せる(2026-12-26 ユーザー指示)。1番管の全長が LENGTH になるように解く。
  結果は solved/branch1_u.json。
- 左の C から下の円弧、ベルの細い端までは、曲率を 1 本の 3 次 B スプラインにして解く(どこでも曲率が連続)。
- ベルに沿う範囲(ベルの内円の中心から見た角度 ALONG、組立の +X から)では、ベルとの外面どうしの距離を GAP にする。  # GAP_CHECK_REQUESTED
- 解いた結果は solved/branch1.json に置き、組立はそれを読む。つながりの位置や定数を変えたら `uv run python cad/model_milano/ocp/m_branch1.py` で
  解き直す(古いままだとエラーで止まる)。
- 内径は bell03 の分布の続き(φ12 になったら、その先は φ12)、板厚はベルと同じ。
芯線は、ベルの細い端 → V4 の向きに作る(1番管と 2番管を通した 1 本)。
- 直線の上の x = JOINT_X で分け、ベルの側を 1番管、V4 の側を 2番管とする(2026-12-27 ユーザー指示)。継ぎ目の桂は m_ferrules。
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for p in (ROOT / "src", ROOT / "cad/valves/ocp", ROOT / "cad/bell03/tools", ROOT / "cad/bell03/ocp", ROOT / "cad/tubes/ocp", HERE):
    if str(p) not in sys.path:
        sys.path.append(str(p))

from shape_cache import part  # noqa: E402

SOLVED, SOLVED_U = HERE / "solved/branch1.json", HERE / "solved/branch1_u.json"
LINE_Y = -45.0  # 直線の y。V5 からの主管補助管が急に上らなくて済むように、−30 から下げた(2026-12-26 ユーザー指示。値は仮)
JOINT_X = -45.0  # 1番管と 2番管の継ぎ目。Bb 第 3 の左の外管の真上で、桂から支柱を下ろす(m_braces)
LENGTH = 763.187  # 吹込管を内側へ通して 4 短くした分を足した(759.187 から。2026-12-27 ユーザー指示)。その前: 1番管 + 2番管の全長。主管補助管の曲げを大きくし、吹込管を内側へ寄せて短くなった分 21.5 を張り出しで補う(737.651 から。2026-12-27 ユーザー指示)。その前: 主管頭を −X へ 20 寄せる分、697.651 から 40 長くした(S 字で稼ぐ)。前の変更: 701.651 では U 字の外側がベルに 0.34 まで近づいたので 4 短くした(その分は吹込管で補う。2026-12-26)
U_X = -25.0  # 直線の +X の端(S 字と U 字の始まり)
U_GAP = 3.6  # U 字と、ベル・まわりの部品との外面どうしの距離の下限。ベルとの間に標準の支柱(座 0.7 が 2 枚と、長さ 2.0 以上の芯)を入れる(2026-12-26・27 ユーザー指示。3.4 では芯が 1.96 で足りなかった)
SOLDER = 0.2  # F のループの L 字管(m_f2_tube の V4 の側)の上を越える所の、外面どうしの隙間。半田でべた付けする(2026-12-27 ユーザー指示)
U_LEGS, U_RMIN = (0.5, 4.0), 36.0  # S 字と U 字の曲線の両端(直線の側・V4 の側)のまっすぐな部分、曲げ半径の下限
GAP = 1.4  # ベルに沿う範囲の、外面どうしの距離(仮。ユーザー指示)
ALONG = (214.0, 204.0)  # 沿う範囲(度)。ベルは下では朝顔の側へ離れ、先まで沿うと左の C の曲げが急になる
BOTTOM_L, BOTTOM_R = 270.0, 133.0  # 下を回る部分: ベルの細い端からこの長さまでは、この半径の 1 つの円弧に近づける。ベルの端と ALONG の始まりを、向きも合わせてほぼそのまま結ぶ円
RMIN = 38.0  # 曲げ半径の下限(U 字を除く)
N_COEF, N_S = 22, 501
W_BOTTOM, W_SMOOTH = 400.0, (900.0, 6000.0)  # 下を回る部分の曲率、曲率の変化(1 階・2 階)の重み


def port():
    """V4 の右下の口の (端面の中心, 外向き)。"""
    import model_milano as M
    import wing_valve as W

    x, y = M.WING_XY["valve4"]
    c, d = W.raised_end("valve4")
    return (x + c[0], y + c[1], c[2]), d


def inputs():
    import model_milano as M

    return {"bell": [round(v, 6) for r in M.bell_matrix() for v in r],
            "const": [LINE_Y, GAP, *ALONG, BOTTOM_L, BOTTOM_R, RMIN, N_COEF, N_S, W_BOTTOM, *W_SMOOTH]}


def solve():
    """ベルの細い端から直線の始まり(+X 向き)まで。dict: points(ワールド)、t0(始まりの向き)、info。"""
    import bell03_surface as BS
    import bell_place as BP
    import make_centerline as MC
    import model_milano as MM
    import numpy as np
    from make_mensur import X_END, diameter
    from scipy.integrate import cumulative_trapezoid
    from scipy.interpolate import BSpline
    from scipy.optimize import least_squares

    m = np.array(MM.bell_matrix())
    rot, org = m[:3, :3], m[:3, 3]
    g = MC.geometry()
    c0 = np.array(g["c"])[:2]
    i0 = int(np.searchsorted(g["L_fine"], MC.TOTAL))
    p0, t0 = np.array(g["fine"][i0])[:2], g["tan_fine"][i0]
    th0 = math.atan2(t0[1], t0[0])
    head = np.unwrap(np.arctan2(g["tan_fine"][:, 1], g["tan_fine"][:, 0]))
    k0 = float(np.gradient(head, g["L_fine"])[i0 - 3])

    cl = BS.centerline()
    tt = np.linspace(0, 1, 1500)
    bell = np.array([list(cl.position_at(v))[:2] for v in tt])
    ld, dd = BS.read_ld(BS.LD_CSV)
    use = (tt * cl.length > 100) & (tt * cl.length < 450)
    bell, br = bell[use], (np.interp(tt * cl.length, ld, dd) / 2 + BP.WALL)[use]

    ex = rot.T @ np.array([1.0, 0.0, 0.0])  # ワールドの +X(ベルの平面の中)
    head_e = math.atan2(ex[1], ex[0])
    u = np.linspace(0, 1, N_S)
    knots = np.r_[[0] * 3, np.linspace(0, 1, N_COEF - 2), [1] * 3]
    basis = BSpline.design_matrix(u, knots, 3).toarray()
    rz = math.radians(MC.ASSEMBLY_ROT_Z)

    def curve(x):
        s = u * x[0] * 100
        k = basis @ np.r_[k0 * 100, x[1:], 0.0] / 100
        th = th0 + cumulative_trapezoid(k, s, initial=0)
        q = p0 + np.c_[cumulative_trapezoid(np.cos(th), s, initial=0), cumulative_trapezoid(np.sin(th), s, initial=0)]
        p = np.c_[q, np.zeros(len(q))] @ rot.T + org
        r = diameter(np.minimum(MC.TOTAL + s, X_END)) / 2 + BP.WALL
        phi = np.degrees(np.unwrap(np.arctan2(q[:, 1] - c0[1], q[:, 0] - c0[0]) + rz)) % 360
        gap = (np.linalg.norm(q[:, None] - bell[None], axis=2) - br).min(1) - r
        return s, k, th, p, r, phi, gap

    def resid(x):
        s, k, th, p, _, phi, gap = curve(x)
        ds = s[1]
        edge = np.clip((ALONG[0] + 1.5 - phi) / 1.5, 0, 1) * np.clip((phi - ALONG[1] + 1.5) / 1.5, 0, 1) * (s > 100)
        low = np.clip(s / 30, 0, 1) * np.clip((BOTTOM_L - s) / 20, 0, 1)
        return np.r_[(p[-1, 1] - LINE_Y) * 50, math.remainder(th[-1] - head_e, 2 * math.pi) * 3000, edge * (gap - GAP) * 6,
                     np.where(s > 60, np.maximum(GAP - gap, 0), 0) * 6, low * (k + 1 / BOTTOM_R) * W_BOTTOM, np.maximum(np.abs(k) - 1 / RMIN, 0) * 3000,
                     np.maximum(k, 0) * 3000, np.diff(k) / ds * math.sqrt(ds) * W_SMOOTH[0], np.diff(k, n=2) / ds**2 * math.sqrt(ds) * W_SMOOTH[1]]

    # 初めの形: 下を回る円弧 → 左の C
    start, turn = 305.0, 105.0
    k_init = np.where(np.linspace(0, 1, N_COEF) < start / (start + turn), -1 / BOTTOM_R, -1 / 45)
    lim = 100 / 25.0
    sol = least_squares(resid, np.r_[(start + turn) / 100, k_init[1:-1] * 100], bounds=(np.r_[3.4, np.full(N_COEF - 2, -lim)], np.r_[5.5, np.full(N_COEF - 2, lim)]), max_nfev=80)
    s, k, th, p, r, phi, gap = curve(sol.x)
    zone = (phi <= ALONG[0]) & (phi >= ALONG[1]) & (s > 100)
    i = int(np.abs(k).argmax())
    info = {"cost": float(sol.cost), "length": float(s[-1]), "end": p[-1].round(3).tolist(), "heading_error_deg": float(np.degrees(math.remainder(th[-1] - head_e, 2 * math.pi))),
            "rmin": float(1 / np.abs(k).max()), "rmin_at": p[i].round(1).tolist(), "along_gap": [float(gap[zone].min()), float(gap[zone].max())],
            "along_length": float(s[zone][-1] - s[zone][0]), "along_from_to": [p[zone][0].round(1).tolist(), p[zone][-1].round(1).tolist()],
            "bell_gap_min": float(gap[s > 60].min()), "bottom_radius": [float(v) for v in np.sort(1 / np.abs(k[(s > 30) & (s < BOTTOM_L)]))[[0, -1]]], "xmin": float((p[:, 0] - r).min())}
    p[-1, 1] = LINE_Y  # 解の残り(1e-3 以下)
    return {"points": np.r_[p[:-1:5], p[-1:]].round(6).tolist(), "t0": (rot @ np.r_[t0[0], t0[1], 0.0]).tolist(), "info": info}


def centerline():
    d = json.loads(SOLVED.read_text(encoding="utf-8"))
    if d["inputs"] != json.loads(json.dumps(inputs())):
        raise ValueError("1番管: 解いたときから、ベルの位置か定数が変わっている。uv run python cad/model_milano/ocp/m_branch1.py で解き直す")
    return d["value"]


def inputs_u():
    import m_f2_tube

    return {"line": inputs(), "port": [[round(v, 6) for v in p] for p in port()], "const": [LENGTH, U_X, *U_LEGS, U_RMIN, U_GAP, SOLDER],
            "leg": [round(v, 6) for v in m_f2_tube.corners()]}


def solve_u():
    """直線の端 → V4 の口。まわりの部品は第 1〜3・V4・ベルを見る。y が −35 より下はベルの平面の中に置く。"""
    import m_f2_tube
    import m_route
    import model_milano as M
    import numpy as np
    from build123d import Edge, Vector

    c = centerline()
    pts = [Vector(*p) for p in c["points"]]
    left = Edge.make_spline(pts, tangents=[Vector(*c["t0"]), Vector(1, 0, 0)], scale=False).length
    e, (p1, d) = pts[-1], port()
    want = LENGTH - left - (U_X - e.X) - sum(U_LEGS)
    near = np.vstack([m_route.cloud(s) for n, s in (M.valves123() | M.wings() | M.bell()).items() if n != "valve4_knuckle_common"])
    obstacle = near[(near[:, 0] > U_X) & (near[:, 1] > -100)]
    x, y, z = p1
    _, lx, _ = m_f2_tube.corners()  # F のループの L 字管の直線(+Y 向き)。XZ 平面では 1 点
    leg, over = np.array([lx, m_f2_tube.port()[2]]), 2 * (m_f2_tube.BORE / 2 + m_f2_tube.WALL) + SOLDER
    via = [(U_X + 35, LINE_Y - 5, e.Z), (U_X + 70, LINE_Y - 22, e.Z + 1), (92, LINE_Y - 28, e.Z + 2), (x + 46, LINE_Y - 10, e.Z), (x + 52, -15, e.Z), (x + 42, y - 12, z + 16)]
    m = np.array(M.bell_matrix())

    def extra(p, t):
        out = (p - m[:3, 3]) @ m[:3, 2] * np.clip((-25 - p[:, 1]) / 10, 0, 1)
        a, b = p[:-1, ::2], p[1:, ::2]
        d = b - a
        q = a + np.clip(((leg - a) * d).sum(1) / (d * d).sum(1), 0, 1)[:, None] * d
        near_leg = np.linalg.norm(q - leg, axis=1)[p[1:, 1] > 0].min()
        return np.r_[(np.linalg.norm(np.diff(p, axis=0), axis=1).sum() - want) * 3, (near_leg - over) * 5, out]

    return m_route.tube((U_X, e.Y, e.Z), (1, 0, 0), p1, [-v for v in d], U_LEGS, via, obstacle, extra, gap=U_GAP, rmin=U_RMIN, n=20)


def u_points():
    d = json.loads(SOLVED_U.read_text(encoding="utf-8"))
    if d["inputs"] != json.loads(json.dumps(inputs_u())):
        raise ValueError("1番管の U 字: 解いたときから条件が変わっている。uv run python cad/model_milano/ocp/m_branch1.py で解き直す")
    return d["value"]["points"]


def wire():
    """芯線(ワールド)。ベルの細い端 → 下の円弧・左の C → 直線(+X へ) → S 字 → U 字 → V4 の口。"""
    from build123d import Edge, Line, Vector, Wire

    c = centerline()
    pts, u = [Vector(*p) for p in c["points"]], [Vector(*p) for p in u_points()]
    p1, d = (Vector(*v) for v in port())
    return Wire([Edge.make_spline(pts, tangents=[Vector(*c["t0"]), Vector(1, 0, 0)], scale=False), Line(pts[-1], u[0]),
                 Edge.make_spline(u, tangents=[Vector(1, 0, 0), d * -1], scale=False), Line(u[-1], p1)])


def joint():
    """1番管と 2番管の継ぎ目: (中心, 管軸 +X, ベルの細い端からの芯線の長さ)。"""
    c, line = wire().edges()[:2]
    p = line.position_at(0)
    assert p.X + 5 < JOINT_X < line.position_at(1).X - 5, "継ぎ目の桂が直線からはみ出す"
    return (JOINT_X, p.Y, p.Z), (1.0, 0.0, 0.0), c.length + JOINT_X - p.X


@part("milano_branch12_wall")
def branches():
    """{名前: 形}: 1番管・2番管の壁(ワールド、板厚 0.4)。"""
    from build123d import Keep, Plane, split

    wall = _wall()
    ps = split(wall, bisect_by=Plane(origin=(JOINT_X, 0, 0), z_dir=(1, 0, 0)), keep=Keep.TOP).solids()  # 下の円弧も平面を横切る
    b2 = max(ps, key=lambda s: s.bounding_box().max.Y)  # V4 の口まで届く方
    return {"branch1_wall": (wall - b2).solids()[0], "branch2_wall": b2}


def _wall():
    """1番管 + 2番管の壁。"""
    import bell_place as BP
    import numpy as np
    from claude_cad.vss import variable_pipe_wall
    from make_centerline import TOTAL
    from make_mensur import X_END, diameter

    path = wire()
    s = np.linspace(0, path.length, 401)
    return variable_pipe_wall(path, s, diameter(np.minimum(TOTAL + s, X_END)), BP.WALL, method="sweep", binormal="discrete")[0]


if __name__ == "__main__":
    import m_branch1 as B

    SOLVED.parent.mkdir(exist_ok=True)
    try:  # 直線から先は、条件が変わったときだけ解き直す
        B.centerline()
    except (FileNotFoundError, ValueError):
        SOLVED.write_text(json.dumps({"inputs": B.inputs(), "value": B.solve()}, ensure_ascii=False) + "\n", encoding="utf-8")
    SOLVED_U.write_text(json.dumps({"inputs": B.inputs_u(), "value": B.solve_u()}, ensure_ascii=False) + "\n", encoding="utf-8")
    for path in (SOLVED, SOLVED_U):
        for key, v in json.loads(path.read_text(encoding="utf-8"))["value"]["info"].items():
            print(key, v)
    print("全長", B.wire().length)
