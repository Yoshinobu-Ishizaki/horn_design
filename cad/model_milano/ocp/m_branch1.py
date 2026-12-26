"""model_milano の 1番管: V4 の右下の口(+X 向き)からベルの細い端まで。

形(model_a103 と同じ考え方。2026-12-26 ユーザー指示): V4 の口から U 字で折り返し、ベルの平面の中を −X へまっすぐ進み、左側の大きな C と
下を回る円弧でベルへつながる。直線から先はすべてベルの平面の中。

- 直線は y = LINE_Y。U 字は、口と直線の始まりを結ぶ 1 つの平面の半円(どちらも X 向きなので 1 つの平面に乗る)。
- 左の C から下の円弧、ベルの細い端までは、曲率を 1 本の 3 次 B スプラインにして解く(どこでも曲率が連続)。
- ベルに沿う範囲(ベルの内円の中心から見た角度 ALONG、組立の +X から)では、ベルとの外面どうしの距離を GAP にする。  # GAP_CHECK_REQUESTED
- 解いた結果は solved/branch1.json に置き、組立はそれを読む。つながりの位置や定数を変えたら `uv run python cad/model_milano/ocp/m_branch1.py` で
  解き直す(古いままだとエラーで止まる)。
- 内径は bell03 の分布の続き(φ12 になったら、その先は φ12)、板厚はベルと同じ。
芯線は、ベルの細い端 → V4 の向きに作る。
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

SOLVED = HERE / "solved/branch1.json"
LINE_Y = -45.0  # 直線の y。V5 からの主管補助管が急に上らなくて済むように、−30 から下げた(2026-12-26 ユーザー指示。値は仮)
LEG = 18.0  # U 字の両端のまっすぐな部分。5 → 18(2026-12-26): 吹込管の巻きを −X 側のベルから離して短くした分を、ここ(+X 側の空き)で補う
GAP = 1.4  # ベルに沿う範囲の、外面どうしの距離(仮。ユーザー指示)
ALONG = (214.0, 204.0)  # 沿う範囲(度)。ベルは下では朝顔の側へ離れ、先まで沿うと左の C の曲げが急になる
BOTTOM_L, BOTTOM_R = 270.0, 133.0  # 下を回る部分: ベルの細い端からこの長さまでは、この半径の 1 つの円弧に近づける。ベルの端と ALONG の始まりを、向きも合わせてほぼそのまま結ぶ円
RMIN = 38.0  # 曲げ半径の下限(U 字を除く)
N_COEF, N_S = 22, 501
W_BOTTOM, W_SMOOTH = 400.0, (900.0, 6000.0)  # 下を回る部分の曲率、曲率の変化(1 階・2 階)の重み


def port():
    """V4 の右下の口の端面の中心(外向きは +X)。"""
    import model_milano as M
    import wing_valve as W

    x, y = M.WING_XY["valve4"]
    return (x + 17.5, y - 10.0, W.Z)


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


def wire():
    """芯線(ワールド)。ベルの細い端 → 下の円弧・左の C → 直線(+X へ) → U 字 → V4 の口。"""
    from build123d import Edge, Line, ThreePointArc, Vector, Wire

    c = centerline()
    pts = [Vector(*p) for p in c["points"]]
    x, y, z = port()
    e = pts[-1]
    a, b = Vector(x + LEG, e.Y, e.Z), Vector(x + LEG, y, z)  # U 字の半円の両端
    top = (a + b) * 0.5 + Vector((a - b).length / 2, 0, 0)
    return Wire([Edge.make_spline(pts, tangents=[Vector(*c["t0"]), Vector(1, 0, 0)], scale=False), Line(e, a), ThreePointArc(a, top, b), Line(b, Vector(x, y, z))])


@part("milano_branch1_wall")
def branch1():
    """1番管の壁(ワールド、板厚 0.4)。"""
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

    value = B.solve()
    SOLVED.parent.mkdir(exist_ok=True)
    SOLVED.write_text(json.dumps({"inputs": B.inputs(), "value": value}, ensure_ascii=False) + "\n", encoding="utf-8")
    for key, v in value["info"].items():
        print(key, v)
