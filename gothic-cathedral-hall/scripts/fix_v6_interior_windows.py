#!/usr/bin/env python3
"""Replace solid side walls with segmented walls that have real window gaps; re-render key views."""
import bpy, math, os
from mathutils import Vector

ROOT = "/workspace/cathedral-hall"
BLEND = os.path.join(ROOT, "gothic-cathedral-hall.blend")
ITER = os.path.join(ROOT, "preview", "v6-iter")
PREV = os.path.join(ROOT, "preview")

HALL_LEN = 44.0

def mat(n):
    return bpy.data.materials.get(n)

def clear(name):
    o = bpy.data.objects.get(name)
    if o:
        bpy.data.objects.remove(o, do_unlink=True)

def ensure_obj():
    if bpy.context.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")

def assign(o, m):
    if o and m:
        if o.data.materials:
            o.data.materials[0] = m
        else:
            o.data.materials.append(m)

def add_box(name, loc, size, m=None):
    clear(name)
    ensure_obj()
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if m:
        assign(o, m)
    return o

def cube_uv(o, cs=1.2):
    ensure_obj()
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    try:
        bpy.ops.uv.cube_project(cube_size=cs, correct_aspect=True)
    except Exception:
        pass
    bpy.ops.object.mode_set(mode="OBJECT")

def join_named(names, out_name, m=None):
    ensure_obj()
    bpy.ops.object.select_all(action="DESELECT")
    objs = []
    for n in names:
        o = bpy.data.objects.get(n)
        if o:
            o.select_set(True)
            objs.append(o)
    if not objs:
        return None
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.active_object
    o.name = out_name
    if m:
        assign(o, m)
    return o

bpy.ops.wm.open_mainfile(filepath=BLEND)
stone = mat("PH_StoneWall") or mat("PH_ExteriorStone")
glass = mat("ClearGlassV5")

# Remove blocking WinHood / solid walls
for o in list(bpy.data.objects):
    if o.name.startswith("WinHood") or o.name.startswith(("WallL", "WallR", "AisleSolid", "WallUpper")):
        clear(o.name)

# Window centers (Y) and opening half-width
wins = [8.15, 14.45, 20.75, 27.05, 33.35]
open_hw = 1.05  # half width of opening in Y
wall_y0, wall_y1 = 5.0, 40.5
wall_h, wall_cz = 10.0, 8.0  # covers lancet band

def build_pierced_wall(side, sx, x, thick, name_prefix):
    """Build wall as segments between window openings + below/above bands."""
    parts = []
    # Sort openings
    openings = [(y - open_hw, y + open_hw) for y in wins]
    # Below windows (plinth to sill)
    p = add_box(f"_tmp_{name_prefix}_lo", (x, (wall_y0 + wall_y1) / 2, 3.5),
                (thick, wall_y1 - wall_y0, 3.0), stone)
    parts.append(p.name)
    # Above windows (head to upper)
    p = add_box(f"_tmp_{name_prefix}_hi", (x, (wall_y0 + wall_y1) / 2, 12.2),
                (thick, wall_y1 - wall_y0, 3.5), stone)
    parts.append(p.name)
    # Vertical piers between openings
    edges = [wall_y0] + [v for op in openings for v in op] + [wall_y1]
    # edges: y0, o0a, o0b, o1a, o1b, ...
    i = 0
    while i + 1 < len(edges):
        a, b = edges[i], edges[i + 1]
        # skip if this span is an opening
        is_open = False
        for oa, ob in openings:
            if abs(a - oa) < 0.01 and abs(b - ob) < 0.01:
                is_open = True
                break
        if not is_open and (b - a) > 0.15:
            cy = (a + b) / 2
            p = add_box(f"_tmp_{name_prefix}_p{i}", (x, cy, 7.5),
                        (thick, b - a, 5.0), stone)
            parts.append(p.name)
        i += 1
    joined = join_named(parts, f"{name_prefix}", stone)
    if joined:
        cube_uv(joined, 1.1)
    return joined

# Interior outer walls
build_pierced_wall("L", -1, -9.15, 0.6, "WallL")
build_pierced_wall("R", 1, 9.15, 0.6, "WallR")
# Aisle solids slightly inward
build_pierced_wall("L", -1, -8.6, 0.55, "AisleSolidL")
build_pierced_wall("R", 1, 8.6, 0.55, "AisleSolidR")

# Upper clerestory band with gaps
cler = [9, 15, 21, 27, 33]
cler_hw = 0.75
for side, sx, x, name in (("L", -1, -9.15, "WallUpperL"), ("R", 1, 9.15, "WallUpperR")):
    parts = []
    y0, y1 = 5.0, 40.5
    # continuous strip with gaps: build piers between cler openings + below/above not needed (thin band)
    openings = [(y - cler_hw, y + cler_hw) for y in cler]
    edges = [y0] + [v for op in openings for v in op] + [y1]
    i = 0
    while i + 1 < len(edges):
        a, b = edges[i], edges[i + 1]
        is_open = any(abs(a - oa) < 0.01 and abs(b - ob) < 0.01 for oa, ob in openings)
        if not is_open and (b - a) > 0.1:
            cy = (a + b) / 2
            p = add_box(f"_tmp_{name}_{i}", (x, cy, 14.2), (0.55, b - a, 1.8), stone)
            parts.append(p.name)
        i += 1
    join_named(parts, name, stone)

# Ensure glass panes exist in openings (interior)
for side, sx in (("L", -1), ("R", 1)):
    for i, y in enumerate(wins):
        n = f"V6InGlass{side}{i}"
        if not bpy.data.objects.get(n):
            add_box(n, (sx * 9.15, y, 7.4), (0.05, 1.7, 4.0), glass)
        else:
            assign(bpy.data.objects[n], glass)

# Neutral lights still present; ensure no volume
clear("VolumeDomain")
haze = mat("HazeV2")
if haze and haze.use_nodes:
    for n in haze.node_tree.nodes:
        for inp in n.inputs:
            if "Density" in inp.name:
                try:
                    inp.default_value = 0.0
                except Exception:
                    pass

bpy.ops.wm.save_as_mainfile(filepath=BLEND)

# Quick render main/alt/exterior/wall-detail
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 90
scene.cycles.use_denoising = False
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080
world = scene.world
bg = None
if world and world.use_nodes:
    for n in world.node_tree.nodes:
        if n.type == "BACKGROUND":
            bg = n
            n.inputs[0].default_value = (0.82, 0.85, 0.90, 1)
            n.inputs[1].default_value = 0.7

for cam_name, fname, is_ext in [
    ("Camera", "fix-main.png", False),
    ("CameraAlt", "fix-alt.png", False),
    ("CameraExterior", "fix-exterior.png", True),
    ("CameraWallDetail", "fix-wall-detail.png", False),
    ("CameraCeiling", "fix-ceiling.png", False),
]:
    cam = bpy.data.objects.get(cam_name)
    if not cam:
        continue
    if bg:
        if is_ext:
            bg.inputs[0].default_value = (0.7, 0.8, 0.92, 1)
            bg.inputs[1].default_value = 1.3
        else:
            bg.inputs[0].default_value = (0.82, 0.85, 0.90, 1)
            bg.inputs[1].default_value = 0.7
    scene.camera = cam
    out = os.path.join(ITER, fname)
    scene.render.filepath = out
    print("RENDER", fname)
    bpy.ops.render.render(write_still=True)

bpy.ops.wm.save_as_mainfile(filepath=BLEND)
# export glb
glb = os.path.join(ROOT, "gothic-cathedral-hall.glb")
bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=False,
                          export_apply=True, export_cameras=True, export_lights=True)
print("GLB", os.path.getsize(glb))
print("interior windows fixed")
