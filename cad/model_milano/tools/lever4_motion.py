"""第 4 レバーを押して離す動きの動画(output/snapshots/lever4_motion.mp4)。上 = −Z 側から、下 = 斜めから。

動く部品は m_linkage.parts(角度)と V4・V5 のローター、動かない部品は最後に表示した形(output/viewer_registry)から取る。先に model_milano.py を表示しておく。
動画への変換に imageio-ffmpeg を使う(プロジェクトには入れない)。

    PYTHONDONTWRITEBYTECODE=1 uv run --with imageio-ffmpeg python cad/model_milano/tools/lever4_motion.py [--frames 24] [--still]
"""

import json
import re
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "cad/model_milano/ocp"), str(ROOT / "cad/model202611/render")]
import snapshot as SN  # noqa: E402

SN.VIEWS["lever4"] = ((0.75, 0.75, -1), (0, 1, 0))
VIEWS = ("front", "lever4")
BOX = (-78, 8, -22, 82, 92, 50)
SIZE, FPS, HOLD = 1000, 24, 10  # 1 面の長い辺の画素数、1 秒のこま数、両端で止めるこま数
SKIP = re.compile(r"bell|mouthpipe|finger_hook|^brace|water_key|^main_|^f_slide|branch|screw|seat_stay|f_tube_v5")  # 手前で隠す物・遠い物
OUT = SN.OUT / "lever4_motion.mp4"


def mesh(shapes):
    """{名前: 形} → snapshot.draw の mesh。"""
    argv, sys.argv = sys.argv, sys.argv[:1]
    import top_spin_gif as TS

    sys.argv = argv
    TS.TOL, TS.ANG_TOL = SN.TOL, SN.ANG_TOL
    vs, ts, ms, off = [], [], [], 0
    for name, s in shapes.items():
        v, t = TS.tessellate(s)
        vs.append(v)
        ts.append(t + off)
        ms.append(np.full(len(t), TS.material(name)))
        off += len(v)
    v, t, m = np.vstack(vs), np.vstack(ts), np.concatenate(ms)
    fn = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    n = np.stack([np.bincount(t.ravel(), np.repeat(fn[:, i], 3), len(v)) for i in range(3)], 1)
    return v, t, n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None], m, TS


def moving(s):
    """V4 の回転子が s 度回ったときの、動く部品(とホルダ)。"""
    import m_linkage as L
    import wing_valve as W
    from build123d import Pos, Rot

    turn = {"valve4": s, "valve5": L.pose(s)[1]}
    return L.parts(s) | {f"{v}_rotor": Pos(*L.XY[v], 0) * Rot(0, 0, a) * W.rotor(v) for v, a in turn.items()}


def fixed():
    from build123d import import_brep

    names, out = set(moving(0.0)), {}
    for n, i in json.loads((SN.REG / "index.json").read_text(encoding="utf-8"))["parts"].items():
        if not i["faces"] or n in names or SKIP.search(n):
            continue
        s = import_brep(str(SN.REG / i["file"]))
        b = s.bounding_box()
        if all(getattr(b.min, k) < BOX[j + 3] and getattr(b.max, k) > BOX[j] for j, k in enumerate("XYZ")):
            out[n] = s
    return mesh(out)


def frames(angles):
    """[1 こまの画像(RGB の配列)]。"""
    still, out = fixed(), []
    for a in angles:
        v, t, n, m, _ = mesh(moving(a))
        whole = (np.vstack([still[0], v]), np.vstack([still[1], t + len(still[0])]), np.vstack([still[2], n]), np.r_[still[3], m], still[4])
        ims = [np.asarray(SN.draw(whole, x, SIZE, BOX)) for x in VIEWS]
        w = min(i.shape[1] for i in ims)
        out.append(np.vstack([i[:, (i.shape[1] - w) // 2:][:, :w] for i in ims]))
    return out


def main():
    import m_linkage as L
    from PIL import Image

    SN.OUT.mkdir(parents=True, exist_ok=True)
    if "--still" in sys.argv:
        Image.fromarray(np.hstack(frames([0.0, L.TURN]))).save(OUT.with_suffix(".png"))
        return
    n = int(sys.argv[sys.argv.index("--frames") + 1]) if "--frames" in sys.argv else 24
    angles = [L.TURN * (1 - np.cos(np.pi * i / (n - 1))) / 2 for i in range(n)]
    with ProcessPoolExecutor(3) as ex:
        ims = [im for part in ex.map(frames, np.array_split(angles, 3)) for im in part]
    order = [0] * HOLD + list(range(n)) + [n - 1] * HOLD + list(range(n - 1, -1, -1))
    import imageio_ffmpeg

    h, w = (k // 2 * 2 for k in ims[0].shape[:2])
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-movflags", "+faststart", str(OUT)]
    subprocess.run(cmd, input=b"".join(ims[i][:h, :w].tobytes() for i in order * 3), check=True, capture_output=True)
    print(OUT, f"{w}x{h}", f"{len(order) * 3 / FPS:.1f} s", OUT.stat().st_size)


if __name__ == "__main__":
    main()
