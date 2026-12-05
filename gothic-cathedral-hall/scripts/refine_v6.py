#!/usr/bin/env python3
"""v6 refine: remove solid frame fillers; keep open openings + thin frames/glass; final renders+export."""
import bpy, bmesh, math, os
from mathutils import Vector

ROOT = "/workspace/cathedral-hall"
BLEND = os.path.join(ROOT, "gothic-cathedral-hall.blend")
ITER = os.path.join(ROOT, "preview", "v6-iter")
PREV = os.path.join(ROOT, "preview")

HALL_LEN, HALL_W = 44.0, 18.0
OX = HALL_W / 2 + 1.6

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
        print("bool fail", target.name, e)
        try:
            target.modifiers.remove(mod)
        except Exception:
            pass
        return False

def purge_hole_fillers():
    # Solid frames that fill openings — collect names first
    names = []
    for o in bpy.data.objects:
        n = o.name
        if n.startswith(("V6ExtFrame", "V6ClerFrame", "V6FacadeWinFrame", "V6Head", "V6Jamb", "V6Mull", "V6Sill", "V6Tip", "V6GlassInt", "V6ExtGlass", "V6ExtSill", "V6ClerGlass", "V6FacadeWinGlass", "WinFrame")):
            names.append(n)
    for n in names:
        clear(n)
    print("purged solid fillers", len(names))

def recut_and_build_open_windows():
    stone = mat("PH_StoneWall") or mat("PH_ExteriorStone")
    glass = mat("ClearGlassV5")
    if not glass:
        glass = bpy.data.materials.new("ClearGlassV5")
        glass.use_nodes = True
        for n in list(glass.node_tree.nodes):
            glass.node_tree.nodes.remove(n)
        nt = glass.node_tree
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (0.92, 0.96, 0.98, 1)
        bsdf.inputs["Roughness"].default_value = 0.03
        for key, val in (("Transmission Weight", 1.0), ("Transmission", 1.0), ("IOR", 1.45), ("Alpha", 0.08)):
            if key in bsdf.inputs:
                bsdf.inputs[key].default_value = val
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = 0.0
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        glass.blend_method = "HASHED"

    shell = bpy.data.objects.get("ExtShell")
    exterior_ys = [7.0, 12.5, 18.0, 23.5, 29.0, 34.0]
    lancet_ys = [8.15, 14.45, 20.75, 27.05, 33.35]
    cler_ys = [9, 15, 21, 27, 33]

    # Enlarge cuts on ExtShell (re-boolean bigger holes)
    if shell:
        for side, sx in (("L", -1), ("R", 1)):
            for i, y in enumerate(exterior_ys):
                c = add_box(f"_Recut{side}{i}", (sx * OX, y, 7.8), (4.0, 2.4, 4.6), None)
                apply_boolean(shell, c, f"Recut{side}{i}")
                clear(c.name)
            for i, y in enumerate(cler_ys):
                c = add_box(f"_RecutC{side}{i}", (sx * OX, y, 14.3), (3.5, 1.7, 1.9), None)
                apply_boolean(shell, c, f"RecutC{side}{i}")
                clear(c.name)

    # Re-cut interior walls again with larger cutters
    for tname in ("WallL", "WallR", "AisleSolidL", "AisleSolidR", "WallUpperL", "WallUpperR"):
        t = bpy.data.objects.get(tname)
        if not t:
            continue
        for side, sx in (("L", -1), ("R", 1)):
            # only cut matching side wall
            if tname.endswith("L") and sx != -1:
                continue
            if tname.endswith("R") and sx != 1:
                continue
            for i, y in enumerate(lancet_ys):
                c = add_box(f"_ICut{tname}{i}", (sx * 9.0, y, 7.4), (4.0, 2.0, 4.8), None)
                apply_boolean(t, c, f"ICut{i}")
                clear(c.name)
            if "Upper" in tname:
                for i, y in enumerate(cler_ys):
                    c = add_box(f"_IUCut{tname}{i}", (sx * 9.0, y, 14.2), (3.0, 1.5, 1.8), None)
                    apply_boolean(t, c, f"IUCut{i}")
                    clear(c.name)

    # Thin open frames (jambs only — do NOT fill opening)
    for side, sx in (("L", -1), ("R", 1)):
        for i, y in enumerate(exterior_ys):
            # exterior jambs at outer face
            add_box(f"V6ExJamb{side}{i}A", (sx * OX, y - 1.05, 7.8), (0.55, 0.22, 4.4), stone)
            add_box(f"V6ExJamb{side}{i}B", (sx * OX, y + 1.05, 7.8), (0.55, 0.22, 4.4), stone)
            add_box(f"V6ExSill{side}{i}", (sx * OX, y, 5.55), (0.65, 2.3, 0.28), stone)
            add_box(f"V6ExLint{side}{i}", (sx * OX, y, 10.05), (0.65, 2.3, 0.28), stone)
            add_box(f"V6ExMull{side}{i}", (sx * OX, y, 7.7), (0.35, 0.12, 3.8), stone)
            # thin clear glass in opening center
            add_box(f"V6ExGlass{side}{i}", (sx * OX, y, 7.8), (0.06, 1.9, 4.0), glass)
        for i, y in enumerate(cler_ys):
            add_box(f"V6ClJamb{side}{i}A", (sx * OX, y - 0.7, 14.3), (0.4, 0.15, 1.6), stone)
            add_box(f"V6ClJamb{side}{i}B", (sx * OX, y + 0.7, 14.3), (0.4, 0.15, 1.6), stone)
            add_box(f"V6ClGlass{side}{i}", (sx * OX, y, 14.3), (0.06, 1.25, 1.35), glass)

        # Interior thin frames at WallL/R plane
        for i, y in enumerate(lancet_ys):
            add_box(f"V6InJamb{side}{i}A", (sx * 9.15, y - 0.9, 7.4), (0.5, 0.16, 4.5), stone)
            add_box(f"V6InJamb{side}{i}B", (sx * 9.15, y + 0.9, 7.4), (0.5, 0.16, 4.5), stone)
            add_box(f"V6InSill{side}{i}", (sx * 9.15, y, 5.1), (0.6, 2.0, 0.25), stone)
            add_box(f"V6InLint{side}{i}", (sx * 9.15, y, 9.7), (0.6, 2.0, 0.25), stone)
            add_box(f"V6InMull{side}{i}", (sx * 9.15, y, 7.3), (0.35, 0.1, 3.9), stone)
            add_box(f"V6InGlass{side}{i}", (sx * 9.15, y, 7.4), (0.05, 1.65, 4.1), glass)
            # pointed tip glass
            tip = add_box(f"V6InTip{side}{i}", (sx * 9.15, y, 10.1), (0.05, 1.65, 1.0), glass)
            ensure_obj()
            bpy.ops.object.select_all(action="DESELECT")
            tip.select_set(True)
            bpy.context.view_layer.objects.active = tip
            bpy.ops.object.mode_set(mode="EDIT")
            bm = bmesh.from_edit_mesh(tip.data)
            for v in bm.verts:
                if v.co.z > 0.2:
                    v.co.y *= 0.05
            bmesh.update_edit_mesh(tip.data)
            bpy.ops.object.mode_set(mode="OBJECT")

    # Facade windows — cut holes in FacadeMass / ShellF area
    fac = bpy.data.objects.get("FacadeMass")
    for dx in (-2.4, 2.4):
        if fac:
            c = add_box(f"_FacCut{dx}", (dx, -2.85, 10.8), (1.8, 2.0, 3.4), None)
            apply_boolean(fac, c, f"Fac{dx}")
            clear(c.name)
        add_box(f"V6FacJambA{dx}", (dx - 0.75, -2.85, 10.8), (0.2, 0.5, 3.2), stone)
        add_box(f"V6FacJambB{dx}", (dx + 0.75, -2.85, 10.8), (0.2, 0.5, 3.2), stone)
        add_box(f"V6FacGlass{dx}", (dx, -2.85, 10.8), (1.35, 0.08, 2.9), glass)

    # Assign clear glass to all glass panes
    for o in bpy.data.objects:
        if o.type == "MESH" and "glass" in o.name.lower() and "lantern" not in o.name.lower() and "chandelier" not in o.name.lower():
            assign(o, glass)

    print("open windows rebuilt; ExtShell verts", len(shell.data.vertices) if shell else 0)

def ensure_neutral_lights():
    # Kill any remaining volume users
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
    # Soft even lighting
    for name, loc, energy, size, rot in [
        ("V6Key", (8, 16, 13), 1400, 14, (55, 0, 35)),
        ("V6Fill", (-10, 26, 11), 900, 16, (65, 0, -25)),
        ("V6Rim", (0, 40, 12), 600, 10, (80, 0, 0)),
    ]:
        clear(name)
        bpy.ops.object.light_add(type="AREA", location=loc)
        L = bpy.context.active_object
        L.name = name
        L.data.energy = energy
        L.data.size = size
        L.data.color = (1, 1, 1)
        L.rotation_euler = tuple(math.radians(a) for a in rot)
    clear("V6Sun")
    bpy.ops.object.light_add(type="SUN", location=(25, -15, 45))
    sun = bpy.context.active_object
    sun.name = "V6Sun"
    sun.data.energy = 2.8
    sun.data.color = (1, 1, 1)
    sun.data.angle = math.radians(2.0)
    sun.rotation_euler = (math.radians(48), math.radians(8), math.radians(-40))
    # Dim leftover theatrical energies if any remain
    for o in bpy.data.objects:
        if o.type != "LIGHT":
            continue
        if o.name.startswith(("WinShaft", "GodSpot", "Sacred")):
            clear(o.name)
            continue
        if o.name.startswith(("WinFill", "AisleFill")):
            o.data.energy = min(o.data.energy, 250)
            o.data.color = (1, 1, 1)
    world = bpy.context.scene.world
    if world and world.use_nodes:
        for n in world.node_tree.nodes:
            if n.type == "BACKGROUND":
                n.inputs[0].default_value = (0.82, 0.85, 0.90, 1)
                n.inputs[1].default_value = 0.65
    print("neutral lights confirmed")

def seal_base():
    brick = mat("PH_CastleBrick") or mat("PH_StoneWall")
    add_box("V6BaseSeal", (0, HALL_LEN / 2, 0.15), (OX * 2 + 5.0, HALL_LEN + 10, 0.85), brick)
    # Raise ground flush
    clear("ExtGround")
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, HALL_LEN / 2, -0.05))
    g = bpy.context.active_object
    g.name = "ExtGround"
    g.scale = (OX * 2 + 34, HALL_LEN + 32, 0.5)
    bpy.ops.object.transform_apply(scale=True)
    assign(g, brick)

def render_final():
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 100
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.image_settings.file_format = "PNG"
    world = scene.world
    bg = None
    if world and world.use_nodes:
        for n in world.node_tree.nodes:
            if n.type == "BACKGROUND":
                bg = n
    jobs = [
        ("Camera", "final-main.png", False),
        ("CameraAlt", "final-alt.png", False),
        ("CameraCeiling", "final-ceiling.png", False),
        ("CameraExterior", "final-exterior.png", True),
        ("CameraWallDetail", "final-wall-detail.png", False),
    ]
    for cam_name, fname, is_ext in jobs:
        cam = bpy.data.objects.get(cam_name)
        if not cam:
            continue
        if bg:
            if is_ext:
                bg.inputs[0].default_value = (0.7, 0.8, 0.92, 1)
                bg.inputs[1].default_value = 1.3
            else:
                bg.inputs[0].default_value = (0.82, 0.85, 0.90, 1)
                bg.inputs[1].default_value = 0.65
        scene.camera = cam
        out = os.path.join(ITER, fname)
        scene.render.filepath = out
        print("RENDER", fname)
        bpy.ops.render.render(write_still=True)

def export_glb():
    clear("VolumeDomain")
    glb = os.path.join(ROOT, "gothic-cathedral-hall.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb,
        export_format="GLB",
        use_selection=False,
        export_apply=True,
        export_cameras=True,
        export_lights=True,
    )
    print("GLB", os.path.getsize(glb))

def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    purge_hole_fillers()
    recut_and_build_open_windows()
    ensure_neutral_lights()
    seal_base()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    render_final()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    export_glb()
    print("v6 refine complete")

if __name__ == "__main__":
    main()
