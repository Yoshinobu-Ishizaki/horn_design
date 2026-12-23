"""README 用の model_horner の画像を Blender(Cycles)で作る(2026-12-23 ユーザー指示「モデルの画像付きで README を仕上げて」)。

形は、ビューアに最後に出した組立(output/viewer_registry)。model_horner.py を引数なしで表示してから動かす。材質と光は model202611 の
render/(export_meshes.py・render_turntable.py)と同じ。このファイルは 2 役で、uv で動かすとメッシュを書き出して Blender を呼び、
Blender の中では VIEWS の静止画を描く。Blender は環境変数 BLENDER か PATH、なければ ~/opt/blender-*/blender。

    uv run python cad/model_horner/tools/render_views.py [--no-export] [--scale 0.4] [--samples 48] [--threads 4] [--only 名前] [--out フォルダ]
"""

from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SRC = ROOT / "output/render/model_horner"
# 名前: (見る人のいる側, 画面の上, 画像の幅・高さ, 見る範囲 (lo, hi)(モデルの座標)か None = 全体)
VIEWS = {
    "model_horner_iso": ((-0.55, 0.35, -1), (0, 1, 0), (680, 1000), None),
    "model_horner_front": ((0, 0, -1), (0, 1, 0), (700, 1000), None),
    "model_horner_back": ((0, 0, 1), (0, 1, 0), (700, 1000), None),
    "model_horner_valves": ((0.45, 0.55, -1), (0, 1, 0), (1000, 760), ((-65, -85, -10), (125, 95, 80))),
}


def arg(k, d):
    return type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d


def export_and_run():
    sys.path.insert(0, str(ROOT / "cad/model202611/render"))
    import export_meshes as EM
    from PIL import Image

    if "--no-export" not in sys.argv:
        EM.OUT, EM.TOL = SRC, 0.03
        EM.main()
    exe = os.environ.get("BLENDER") or shutil.which("blender") or str(max(Path.home().glob("opt/blender-*/blender")))
    out = Path(arg("--out", str(HERE.parent / "img")))
    out.mkdir(parents=True, exist_ok=True)
    only = arg("--only", "")
    subprocess.run([exe, "-b", "-t", str(arg("--threads", 4)), "-P", str(Path(__file__).resolve()), "--", "--scale", str(arg("--scale", 1.0)),
                    "--samples", str(arg("--samples", 48)), "--only", only], check=True, stdout=subprocess.DEVNULL)
    for n in VIEWS:
        if only in ("", n):
            im = Image.open(SRC / f"{n}.png").convert("RGBA")
            bg = Image.new("RGBA", im.size, (236, 238, 241, 255))
            f = out / f"{n}.png"
            Image.alpha_composite(bg, im).convert("RGB").quantize(256).save(f, optimize=True)
            print(f"{f} {im.size} {f.stat().st_size // 1024} KB")


def render():
    import bpy
    from mathutils import Matrix, Vector

    sys.path.insert(0, str(HERE))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene

    def material(name, color, rough, metallic=1.0):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        p = m.node_tree.nodes["Principled BSDF"]
        p.inputs["Base Color"].default_value = (*color, 1.0)
        p.inputs["Metallic"].default_value = metallic
        p.inputs["Roughness"].default_value = rough
        return m

    mats = {"brass": material("brass", (0.95, 0.72, 0.36), 0.22), "nickel": material("nickel", (0.86, 0.85, 0.80), 0.16),
            "rubber": material("rubber", (0.02, 0.02, 0.02), 0.6, 0.0)}
    model = bpy.data.objects.new("model", None)
    sc.collection.objects.link(model)
    pts = []
    for name, p in json.loads((SRC / "parts.json").read_text()).items():
        bpy.ops.wm.stl_import(filepath=p["stl"])
        ob = bpy.context.selected_objects[0]
        ob.name = name
        ob.data.materials.append(mats[p["material"]])
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35.0))
        pts += [v.co.copy() for v in list(ob.data.vertices)[::20]]
        ob.parent = model

    cd = bpy.data.cameras.new("cam")
    cd.lens = 100.0
    cam = bpy.data.objects.new("cam", cd)
    sc.collection.objects.link(cam)
    cam.rotation_euler = (math.radians(90.0), 0.0, math.radians(180.0))  # +Y 側から −Y を向く。画面の右が −X、上が +Z(render_turntable と同じ)
    sc.camera = cam
    world = bpy.data.worlds.new("world")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(str(Path(bpy.utils.system_resource("DATAFILES", path="studiolights/world")) / "studio.exr"))
    nt.links.new(env.outputs["Color"], nt.nodes["Background"].inputs["Color"])
    R = 0.35  # 光の置き方の基準の大きさ (m)
    key = bpy.data.lights.new("key", "AREA")
    key.energy, key.size = 400.0 * R**2, R * 1.5
    kob = bpy.data.objects.new("key", key)
    sc.collection.objects.link(kob)
    kob.location = (R * 2.0, R * 3.0, R * 3.0)
    kob.rotation_euler = (-kob.location).to_track_quat("-Z", "Y").to_euler()

    r = sc.render
    r.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = arg("--samples", 48)
    sc.cycles.use_denoising = True
    r.film_transparent = True
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGBA"
    sc.view_settings.view_transform = "AgX"
    k, only = arg("--scale", 1.0), arg("--only", "")
    for name, (eye, up, size, box) in VIEWS.items():
        if only not in ("", name):
            continue
        w = Vector(eye).normalized()
        rt = Vector(up).cross(w).normalized()
        u = w.cross(rt)
        M = Matrix((-rt, w, u))  # モデル → Blender: 画面の右 −X、見る人の側 +Y、上 +Z
        P = pts if box is None else [Vector((box[i][0], box[j][1], box[h][2])) for i in (0, 1) for j in (0, 1) for h in (0, 1)]
        Q = [M @ q for q in P]
        lo, hi = (Vector([f(q[i] for q in Q) for i in range(3)]) for f in (min, max))
        c, d = (lo + hi) / 2, (hi - lo) / 2 * 0.001
        model.matrix_world = Matrix.Scale(0.001, 4) @ Matrix.Translation(-c) @ M.to_4x4()
        r.resolution_x, r.resolution_y = (round(s * k) for s in size)
        t = cd.sensor_width / 2 / cd.lens  # 長い方の辺の半分の画角の tan
        L = max(size)
        cam.location = (0.0, max(d.x / (t * size[0] / L), d.z / (t * size[1] / L)) * 1.03 + d.y * (0.6 if box is None else 0.0), 0.0)
        r.filepath = str(SRC / f"{name}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    render() if "bpy" in sys.modules or "--" in sys.argv else export_and_run()
