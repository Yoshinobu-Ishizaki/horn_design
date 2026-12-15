"""model_a103 の吹込管組立(2026-12-15 ユーザー指示)。
吹込管(a103 の芯線に沿った管、../../ocp/mouthpipe.py)を、芯線の平面が z = 0 になる姿勢で単独に置く。
姿勢: 芯線の平面の法線(+Z 側を向く向き)を +Z へ最小の回転で合わせ(回転の中心は太い端 T0)、太い端の z を 0 に下げる。
太い端の x・y は組立のまま。
続けて、細端の直線(入口の直線、芯線の最後の辺)が、細端へ向かって +X から ENTRY_TILT 度(+Z から見て右上)を向くように、
太い端のまわりに Z 軸で回す(2026-12-15 ユーザー指示)。
実行: PYTHONDONTWRITEBYTECODE=1 uv run python cad/model_a103/mouthpipe_assy/ocp/mouthpipe_assy.py
"""

import sys
from pathlib import Path

import numpy as np

A103_OCP = Path(__file__).resolve().parents[2] / "ocp"
sys.path.insert(0, str(A103_OCP))

import mouthpipe  # noqa: E402
import valve_layout as VL  # noqa: E402  (キャッシュ a103_mouthpipe_* を組立の表示と共有する)


ENTRY_TILT = 10.0  # 細端の直線の向き(+Z から見て +X から反時計回りの角度、度)


def to_plane_xy(w):
    """芯線 w の平面を z = 0 に移す Location と、元の平面の法線・傾き(度)・太い端。"""
    from build123d import Location

    P = np.array([tuple(w.position_at(u)) for u in np.linspace(0, 1, 201)])
    n = np.linalg.svd(P - P.mean(0))[2][2]
    n = -n if n[2] < 0 else n
    T0 = np.array(tuple(w.position_at(0)))
    ax = np.cross(n, [0.0, 0.0, 1.0])
    s = float(np.linalg.norm(ax))
    ang = float(np.degrees(np.arctan2(s, n[2])))
    rot = Location((0, 0, 0), tuple(ax / s), ang) if s > 1e-12 else Location()
    return Location((T0[0], T0[1], 0.0)) * rot * Location(tuple(-T0)), n, ang, T0


def build():
    """[(部品名, 形)]。z = 0 の姿勢。"""
    src = [f for f in (mouthpipe.SRC / "mouthpipe_a103_centerline.brep", mouthpipe.SRC / "mouthpipe202611_centerline.brep") if f.exists()]
    key = [(f.name, f.stat().st_mtime_ns) for f in src]
    w = VL._cached("mouthpipe_centerline", VL._b_mouthpipe_centerline, key)
    t = VL._cached("mouthpipe_wall", VL._b_mouthpipe_tube, key)
    from build123d import Location

    L, n, ang, T0 = to_plane_xy(w)
    e = (L * w).edges()[-1]
    d = e.position_at(1) - e.position_at(0)
    rz = ENTRY_TILT - float(np.degrees(np.arctan2(d.Y, d.X)))
    L = Location((T0[0], T0[1], 0.0)) * Location((0, 0, 0), (0, 0, 1), rz) * Location((-T0[0], -T0[1], 0.0)) * L
    print(f"centerline plane normal {n.round(5).tolist()}, tilt {ang:.3f} deg; thick end {T0.round(3).tolist()} -> z 0; centerline {w.length:.3f}")
    print(f"thin-end straight {e.length:.3f}: {ENTRY_TILT - rz:.3f} -> {ENTRY_TILT:g} deg from +X (rotated {rz:+.3f} deg about Z at the thick end)")
    return [("mouthpipe_wall", L * t), ("mouthpipe_centerline", L * w)]


def point_p(w):
    """点 P(2026-12-15 ユーザー指示): 太い端側で芯線の接線が水平(X 軸に平行)になる点。z = 0 の姿勢の芯線 w で、
    太い端から順に辺を見て、接線の Y が最初に符号を変える所。V は P を通る垂直線(x = P.X、Y に平行)。
    返り値: (P, 太い端からの芯線の長さ)。作図用なので表示しない。"""
    from scipy.optimize import brentq

    s0 = 0.0
    for e in w.edges():
        L = e.length
        ss = np.linspace(0.0, L, 4001)
        ty = np.array([e.tangent_at(s / L).Y for s in ss])
        k = np.where(np.sign(ty[:-1]) != np.sign(ty[1:]))[0]
        if len(k):
            s = brentq(lambda x: e.tangent_at(x / L).Y, ss[k[0]], ss[k[0] + 1], xtol=1e-12)
            return e.position_at(s / L), s0 + s
        s0 += L
    raise ValueError("no horizontal tangent")


def main():
    from ocp_vscode import Camera

    from claude_cad.viewer import show

    parts = build()
    col = {"mouthpipe_wall": "#e0a020", "mouthpipe_centerline": "#00c0ff"}
    show(*[s for _, s in parts], names=[n for n, _ in parts], colors=[col[n] for n, _ in parts], reset_camera=Camera.KEEP)


if __name__ == "__main__":
    main()
