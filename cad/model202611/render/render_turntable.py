"""Blender(Cycles)で、組立全体を Y 軸まわりに 1 回転させる連番画像をレンダリングする。Blender の中で実行する。

- 形: export_meshes.py が書いた output/render/model202611/parts.json の STL(座標は管体組立のワールド、mm)。
- 向き: 最初のコマは (-x, y) 向きを正面とする(画面の右が -X、上が +Y。-Z 側から見る)。そこからモデルの Y 軸まわりに 360°。
  Blender は Z が上なので、モデルを X 軸まわりに +90° 回して(モデルの Y → Blender の Z)、Blender の Z 軸まわりに回す。
- 光: Blender 付属のスタジオ用の環境光(HDRI)と、柔らかい主光 1 つ。床は影だけを写す(背景は透明。GIF にするとき色を付ける)。
- 材質: 真鍮(ラッカー仕上げの金色)と洋白(抜差の外管・中管・継ぎ目の輪など)。

    blender -b -P cad/model202611/render/render_turntable.py -- [--frames 72] [--size 640] [--samples 48] [--only 0] [--hdri forest.exr] [--skip 1]
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "output/render/model202611"


def args() -> dict:
    a = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    out = {"frames": 72, "size": 640, "samples": 48, "only": None, "part": 0, "parts": 1, "hdri": "studio.exr", "lens": 85.0}
    for i in range(0, len(a), 2):
        k, v = a[i].lstrip("-"), a[i + 1]
        out[k] = v if k == "hdri" else (float(v) if k == "lens" else int(v))
    return out


def material(name: str, color, rough: float, metallic: float = 1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*color, 1.0)
    p.inputs["Metallic"].default_value = metallic
    p.inputs["Roughness"].default_value = rough
    return m


def main() -> None:
    o = args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    parts = json.loads((SRC / "parts.json").read_text())
    mats = {"brass": material("brass", (0.95, 0.72, 0.36), 0.22), "nickel": material("nickel", (0.86, 0.85, 0.80), 0.16),
            "rubber": material("rubber", (0.02, 0.02, 0.02), 0.6, 0.0)}

    rig = bpy.data.objects.new("rig", None)  # モデルを載せる台(Blender の Z 軸まわりに回す)
    sc.collection.objects.link(rig)
    model = bpy.data.objects.new("model", None)  # モデルの座標(mm → m、モデルの Y を Blender の Z へ)
    sc.collection.objects.link(model)
    model.scale = (0.001, 0.001, 0.001)
    model.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    objs = []
    for name, p in parts.items():
        bpy.ops.wm.stl_import(filepath=p["stl"])
        ob = bpy.context.selected_objects[0]
        ob.name = name
        ob.data.materials.append(mats[p["material"]])
        ob.parent = model
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35.0))
        objs.append(ob)
    bpy.context.view_layer.update()

    pts = [ob.matrix_world @ Vector(c) for ob in objs for c in ob.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    ctr = (lo + hi) / 2
    radius = max((p - ctr).length for p in pts)
    model.location = -ctr  # 回転の中心をモデルの外接箱の中心に
    model.parent = rig
    rig.location = (0.0, 0.0, 0.0)
    print(f"model box {(hi - lo) * 1000} mm, radius {radius * 1000:.1f} mm")

    # 床(影だけ)
    bpy.ops.mesh.primitive_plane_add(size=radius * 12, location=(0, 0, -(hi.z - lo.z) / 2 - radius * 0.001))
    floor = bpy.context.active_object
    floor.is_shadow_catcher = True

    # カメラ: -Z 側(モデル)= Blender の +Y 側から -Y を向く。画面の右が -X、上が +Z(モデルの +Y)
    cam_data = bpy.data.cameras.new("cam")
    cam_data.lens = o["lens"]
    cam = bpy.data.objects.new("cam", cam_data)
    sc.collection.objects.link(cam)
    fov = 2 * math.atan(cam_data.sensor_width / 2 / cam_data.lens)
    dist = radius / math.sin(fov / 2) * 1.02
    elev = math.radians(8.0)  # 少しだけ上から
    cam.location = (0.0, dist * math.cos(elev), dist * math.sin(elev))
    cam.rotation_euler = (math.radians(90.0) - elev, 0.0, math.radians(180.0))
    sc.camera = cam

    # 光
    world = bpy.data.worlds.new("world")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    hdri = Path(bpy.utils.system_resource("DATAFILES", path="studiolights/world")) / o["hdri"]
    env.image = bpy.data.images.load(str(hdri))
    nt.links.new(env.outputs["Color"], nt.nodes["Background"].inputs["Color"])
    nt.nodes["Background"].inputs["Strength"].default_value = 1.0
    key = bpy.data.lights.new("key", "AREA")
    key.energy, key.size = 400.0 * radius**2, radius * 1.5
    kob = bpy.data.objects.new("key", key)
    sc.collection.objects.link(kob)
    kob.location = (-radius * 2.0, radius * 3.0, radius * 3.0)
    kob.rotation_euler = (Vector((0, 0, 0)) - kob.location).to_track_quat("-Z", "Y").to_euler()

    n = o["frames"]  # 1 回転のコマ数(最後のコマの次が最初のコマ)
    r = sc.render
    r.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = o["samples"]
    sc.cycles.use_denoising = True
    r.resolution_x = r.resolution_y = o["size"]
    r.film_transparent = True
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGBA"
    sc.view_settings.view_transform = "AgX"
    out = SRC / "frames"
    out.mkdir(exist_ok=True)
    frames = [o["only"]] if o["only"] is not None else range(o["part"], n, o["parts"])  # --part k --parts m: m 台で分けて描くときの k 台目(0 から)
    for f in frames:
        rig.rotation_euler = (0.0, 0.0, math.radians(360.0 * f / n))  # 等速で 1 回転
        r.filepath = str(out / f"f{f:03d}.png")
        if o.get("skip") and Path(r.filepath).exists():  # --skip 1: 途中で止めたレンダリングの続き(同じコマ数・大きさのとき)
            continue
        bpy.ops.render.render(write_still=True)
        print(f"frame {f} -> {r.filepath}", flush=True)


main()
