#!/usr/bin/env python3
"""v6: strip cinematic volume/god-rays; cut real aligned Gothic windows through interior+exterior."""
import bpy, bmesh, math, os
from mathutils import Vector

ROOT = "/workspace/cathedral-hall"
BLEND = os.path.join(ROOT, "gothic-cathedral-hall.blend")
ITER = os.path.join(ROOT, "preview", "v6-iter")
PREV = os.path.join(ROOT, "preview")
os.makedirs(ITER, exist_ok=True)

HALL_LEN, HALL_W = 44.0, 18.0
OX = HALL_W / 2 + 1.6  # ~10.6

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
    if not o or not m:
        return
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

def world_center(o):
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return Vector((
        sum(v.x for v in bb) / 8,
        sum(v.y for v in bb) / 8,
        sum(v.z for v in bb) / 8,
    ))

def apply_boolean(target, cutter, name="Cut"):
    ensure_obj()
    bpy.ops.object.select_all(action="DESELECT")
    target.select_set(True)
    bpy.context.view_layer.objects.active = target
    mod = target.modifiers.new(name, "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.object = cutter
    try:
        bpy.ops.object.modifier_apply(modifier=name)
        return True
    except Exception as e:
        print("bool fail", target.name, name, e)
        target.modifiers.remove(mod)
        return False

def strip_cinematic_lighting():
    # Delete volume domain and theatrical lights
    for name in list(bpy.data.objects.keys()):
        o = bpy.data.objects.get(name)
        if not o:
            continue
        n = name.lower()
        if name == "VolumeDomain" or n.startswith("godspot"):
            clear(name)
            continue
        if o.type == "LIGHT" and any(
            name.startswith(p)
            for p in (
                "GodSpot", "SacredSun", "WinShaft", "VaultCoolFill",
                "WallDetailLight", "ExtFill",
            )
        ):
            clear(name)
            continue
        if o.type == "LIGHT" and name.startswith(("WinFill", "AisleFill")):
            # keep but neutralize later
            pass

    # Zero haze material density if still present
    haze = mat("HazeV2")
    if haze and haze.use_nodes:
        for n in haze.node_tree.nodes:
            for inp in n.inputs:
                if "Density" in inp.name:
                    try:
                        inp.default_value = 0.0
                    except Exception:
                        pass

    # Neutral world
    world = bpy.context.scene.world
    if world is None:
        world = bpy.data.worlds.new("World")
        bpy.context.scene.world = world
    world.use_nodes = True
    for n in world.node_tree.nodes:
        if n.type == "BACKGROUND":
            n.inputs[0].default_value = (0.78, 0.82, 0.88, 1.0)  # soft cool grey-white
            n.inputs[1].default_value = 0.55

    # Neutralize remaining lights
    for o in bpy.data.objects:
        if o.type != "LIGHT":
            continue
        if o.name.startswith(("WinFill", "AisleFill", "EndWallFill", "DomeLight", "LeftFill")):
            o.data.energy = min(o.data.energy, 400.0)
            o.data.color = (1.0, 1.0, 1.0)
        if o.name in ("Sun", "ExtSun"):
            o.data.energy = 2.2
            o.data.color = (1.0, 1.0, 1.0)
            if hasattr(o.data, "angle"):
                o.data.angle = math.radians(2.0)

    # Add clean key/fill for readable interiors
    clear("V6Key")
    bpy.ops.object.light_add(type="AREA", location=(6, 18, 14))
    key = bpy.context.active_object
    key.name = "V6Key"
    key.data.energy = 1200
    key.data.size = 12
    key.data.color = (1.0, 1.0, 1.0)
    key.rotation_euler = (math.radians(50), 0, math.radians(40))

    clear("V6Fill")
    bpy.ops.object.light_add(type="AREA", location=(-8, 28, 10))
    fill = bpy.context.active_object
    fill.name = "V6Fill"
    fill.data.energy = 700
    fill.data.size = 14
    fill.data.color = (0.95, 0.97, 1.0)
    fill.rotation_euler = (math.radians(70), 0, math.radians(-30))

    clear("V6Sun")
    bpy.ops.object.light_add(type="SUN", location=(20, -10, 40))
    sun = bpy.context.active_object
    sun.name = "V6Sun"
    sun.data.energy = 2.5
    sun.data.color = (1.0, 1.0, 1.0)
    sun.data.angle = math.radians(1.5)
    sun.rotation_euler = (math.radians(45), math.radians(10), math.radians(-35))

    print("cinematic lighting stripped; neutral lights set")

def ensure_clear_glass():
    glass = mat("ClearGlassV5")
    if not glass:
        glass = bpy.data.materials.new("ClearGlassV5")
        glass.use_nodes = True
        for n in list(glass.node_tree.nodes):
            glass.node_tree.nodes.remove(n)
        nt = glass.node_tree
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (0.9, 0.95, 0.98, 1)
        bsdf.inputs["Roughness"].default_value = 0.02
        for key, val in (("Transmission Weight", 1.0), ("Transmission", 1.0), ("IOR", 1.45), ("Alpha", 0.12)):
            if key in bsdf.inputs:
                bsdf.inputs[key].default_value = val
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        glass.blend_method = "HASHED"
    # No emission on glass
    if glass.use_nodes:
        for n in glass.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                if "Emission Strength" in n.inputs:
                    n.inputs["Emission Strength"].default_value = 0.0
    return glass

def cut_windows():
    stone = mat("PH_StoneWall") or mat("PH_ExteriorStone")
    glass = ensure_clear_glass()

    # Interior cut targets
    interior_targets = [n for n in ("WallL", "WallR", "AisleSolidL", "AisleSolidR", "WallUpperL", "WallUpperR") if bpy.data.objects.get(n)]
    # Exterior shell
    shell = bpy.data.objects.get("ExtShell")

    # Lancet positions (interior bay windows)
    lancet_ys = [8.15, 14.45, 20.75, 27.05, 33.35]
    # Exterior WinGlass ys (slightly different spacing — use these for shell)
    exterior_ys = [7.0, 12.5, 18.0, 23.5, 29.0, 34.0]

    cutters = []

    # Cut interior walls at lancet locations — tall openings so they read
    for side, sx in (("L", -1), ("R", 1)):
        for i, y in enumerate(lancet_ys):
            # Long cutter spanning aisle wall + outer wall thickness
            c = add_box(
                f"_CutInt{side}{i}",
                (sx * 9.0, y, 7.2),
                (3.5, 1.7, 4.2),  # deep X so it pierces Wall + AisleSolid
                None,
            )
            cutters.append(c)

    # Apply to each interior target
    for tname in interior_targets:
        t = bpy.data.objects.get(tname)
        if not t:
            continue
        for c in cutters:
            apply_boolean(t, c, name=f"Bool_{c.name}")

    for c in cutters:
        clear(c.name)
    cutters.clear()

    # Cut ExtShell at exterior window bays
    if shell:
        for side, sx in (("L", -1), ("R", 1)):
            for i, y in enumerate(exterior_ys):
                c = add_box(
                    f"_CutExt{side}{i}",
                    (sx * OX, y, 7.6),
                    (3.0, 2.0, 4.0),
                    None,
                )
                apply_boolean(shell, c, name=f"BoolExt{side}{i}")
                clear(c.name)

        # Facade rose opening already mostly there; cut a clear facade rose hole if needed
        # Side clerestory row higher up on shell
        for side, sx in (("L", -1), ("R", 1)):
            for i, y in enumerate([9, 15, 21, 27, 33]):
                c = add_box(
                    f"_CutCler{side}{i}",
                    (sx * OX, y, 14.2),
                    (2.5, 1.4, 1.6),
                    None,
                )
                apply_boolean(shell, c, name=f"BoolCler{side}{i}")
                clear(c.name)

    # Rebuild visible window assemblies at openings (frame + sill + glass + tip)
    # Interior-facing at x≈±9.0, exterior glass at ±OX
    for side, sx in (("L", -1), ("R", 1)):
        for i, y in enumerate(lancet_ys):
            # Stone sill
            sill = add_box(f"V6Sill{side}{i}", (sx * 9.2, y, 5.05), (0.9, 1.9, 0.25), stone)
            # Jambs
            add_box(f"V6Jamb{side}{i}A", (sx * 9.2, y - 0.85, 7.3), (0.7, 0.18, 4.4), stone)
            add_box(f"V6Jamb{side}{i}B", (sx * 9.2, y + 0.85, 7.3), (0.7, 0.18, 4.4), stone)
            # Mullion
            add_box(f"V6Mull{side}{i}", (sx * 9.2, y, 7.1), (0.45, 0.12, 3.8), stone)
            # Head / lintel
            add_box(f"V6Head{side}{i}", (sx * 9.2, y, 9.5), (0.8, 1.95, 0.3), stone)
            # Clear glass (interior plane)
            g = add_box(f"V6GlassInt{side}{i}", (sx * 9.15, y, 7.3), (0.08, 1.55, 3.9), glass)
            # Pointed tip (triangle-ish tapered box)
            tip = add_box(f"V6Tip{side}{i}", (sx * 9.15, y, 9.85), (0.08, 1.55, 1.0), glass)
            ensure_obj()
            bpy.ops.object.select_all(action="DESELECT")
            tip.select_set(True)
            bpy.context.view_layer.objects.active = tip
            bpy.ops.object.mode_set(mode="EDIT")
            bm = bmesh.from_edit_mesh(tip.data)
            for v in bm.verts:
                if v.co.z > 0.15:
                    v.co.y *= 0.08
            bmesh.update_edit_mesh(tip.data)
            bpy.ops.object.mode_set(mode="OBJECT")

        # Exterior glass + frame in shell openings
        for i, y in enumerate(exterior_ys):
            add_box(f"V6ExtFrame{side}{i}", (sx * OX, y, 7.6), (0.55, 2.15, 4.2), stone)
            add_box(f"V6ExtSill{side}{i}", (sx * (OX + 0.15), y, 5.5), (0.7, 2.2, 0.3), stone)
            add_box(f"V6ExtGlass{side}{i}", (sx * OX, y, 7.6), (0.12, 1.8, 3.6), glass)
            # Clerestory glass
            if i < 5:
                yy = [9, 15, 21, 27, 33][i]
                add_box(f"V6ClerGlass{side}{i}", (sx * OX, yy, 14.2), (0.12, 1.15, 1.25), glass)
                add_box(f"V6ClerFrame{side}{i}", (sx * OX, yy, 14.2), (0.4, 1.45, 1.55), stone)

    # Facade lancet pair above door (exterior readable)
    for dx in (-2.2, 2.2):
        add_box(f"V6FacadeWinFrame{dx}", (dx, -2.8, 10.5), (1.6, 0.7, 3.2), stone)
        add_box(f"V6FacadeWinGlass{dx}", (dx, -2.8, 10.5), (1.3, 0.12, 2.7), glass)

    # Keep existing ClearGlass on old glass objects
    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        n = o.name.lower()
        if "glass" in n and "lantern" not in n and "chandelier" not in n:
            assign(o, glass)

    print("windows cut and framed")

def seal_base_gap():
    brick = mat("PH_CastleBrick") or mat("PH_StoneWall")
    # Continuous base strip under shell
    add_box("V6BaseSeal", (0, HALL_LEN / 2, 0.2), (OX * 2 + 4.5, HALL_LEN + 8, 0.7), brick)
    g = bpy.data.objects.get("ExtGround")
    if g and brick:
        assign(g, brick)
    print("base sealed")

def hide_old_solid_window_frames_that_block():
    # Old WinFrame boxes may sit in openings as solid fills — shrink or clear if they block see-through
    # Keep thin frames; remove oversized solid WinFrame if they fill the hole
    for o in list(bpy.data.objects):
        if o.name.startswith("WinFrame") and o.dimensions.x > 0.3:
            # keep as exterior trim but ensure not filling hole — already have new frames
            pass

def render_set(tag, spp=80, publish=False):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = spp
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.image_settings.file_format = "PNG"
    # No film transparency
    scene.render.film_transparent = False

    world = scene.world
    bg = None
    if world and world.use_nodes:
        for n in world.node_tree.nodes:
            if n.type == "BACKGROUND":
                bg = n

    jobs = [
        ("Camera", f"{tag}-main.png", False),
        ("CameraAlt", f"{tag}-alt.png", False),
        ("CameraCeiling", f"{tag}-ceiling.png", False),
        ("CameraExterior", f"{tag}-exterior.png", True),
        ("CameraWallDetail", f"{tag}-wall-detail.png", False),
    ]
    for cam_name, fname, is_ext in jobs:
        cam = bpy.data.objects.get(cam_name)
        if not cam:
            print("missing", cam_name)
            continue
        if bg:
            if is_ext:
                bg.inputs[0].default_value = (0.65, 0.75, 0.9, 1)
                bg.inputs[1].default_value = 1.2
            else:
                bg.inputs[0].default_value = (0.78, 0.82, 0.88, 1)
                bg.inputs[1].default_value = 0.55
        scene.camera = cam
        out = os.path.join(ITER, fname)
        scene.render.filepath = out
        print("RENDER", out)
        bpy.ops.render.render(write_still=True)

    import cv2
    pub = {
        f"{tag}-main.png": "preview-main.png",
        f"{tag}-alt.png": "preview-alt.png",
        f"{tag}-ceiling.png": "preview-ceiling.png",
        f"{tag}-exterior.png": "preview-exterior.png",
        f"{tag}-wall-detail.png": "preview-wall-detail.png",
    }
    for fname, dst in pub.items():
        path = os.path.join(ITER, fname)
        if not os.path.isfile(path):
            continue
        img = cv2.imread(path)
        d = cv2.fastNlMeansDenoisingColored(img, None, 5, 5, 7, 21)
        blur = cv2.GaussianBlur(d, (0, 0), 0.85)
        sharp = cv2.addWeighted(d, 1.28, blur, -0.28, 0)
        cv2.imwrite(path, sharp)
        if publish:
            cv2.imwrite(os.path.join(PREV, dst), sharp)
            print("published", dst)

def export_clean_glb():
    # Hide/delete remaining volume for export
    clear("VolumeDomain")
    # Deselect theatrical leftovers
    glb = os.path.join(ROOT, "gothic-cathedral-hall.glb")
    # Export without custom props drama
    bpy.ops.export_scene.gltf(
        filepath=glb,
        export_format="GLB",
        use_selection=False,
        export_apply=True,
        export_cameras=True,
        export_lights=True,  # simple V6 lights OK
    )
    print("GLB", os.path.getsize(glb))
    return glb

def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    strip_cinematic_lighting()
    cut_windows()
    seal_base_gap()
    hide_old_solid_window_frames_that_block()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    print("saved; rendering iter1")
    render_set("iter1", spp=64, publish=False)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    print("v6 iter1 complete")

if __name__ == "__main__":
    main()
