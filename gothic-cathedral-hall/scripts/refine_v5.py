#!/usr/bin/env python3
"""v5 refine: fix rose cover, carpet gold overlay, eave plugs, god-ray spots, exterior stone."""
import bpy, math, os
from mathutils import Vector

ROOT = "/workspace/cathedral-hall"
BLEND = os.path.join(ROOT, "gothic-cathedral-hall.blend")
TEX = os.path.join(ROOT, "assets", "textures")
ITER = os.path.join(ROOT, "preview", "v5-iter")
PREV = os.path.join(ROOT, "preview")

HALL_LEN, HALL_W = 44.0, 18.0
OX = HALL_W / 2 + 1.6
OY0, OY1 = -2.8, HALL_LEN + 2.8
EAVE_Z = 16.5

def mat(n): return bpy.data.materials.get(n)

def clear(name):
    o = bpy.data.objects.get(name)
    if o: bpy.data.objects.remove(o, do_unlink=True)

def assign(o, m):
    if o and m:
        if o.data.materials: o.data.materials[0] = m
        else: o.data.materials.append(m)

def add_box(name, loc, size, m=None):
    clear(name)
    if bpy.context.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if m: assign(o, m)
    return o

def cube_uv(o, cs=1.1):
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    try:
        bpy.ops.uv.cube_project(cube_size=cs, correct_aspect=True)
    except Exception:
        pass
    bpy.ops.object.mode_set(mode='OBJECT')

def fix_altar():
    stone = mat("PH_MedievalBlocks") or mat("PH_StoneWall")
    glass = mat("ClearGlassV5")
    # REMOVE solid rose cover
    clear("RoseReveal")
    for o in list(bpy.data.objects):
        if o.name.startswith("LancetReveal"):
            # shrink depth so they don't swallow glass
            pass
    # Darker textured altar face
    face = bpy.data.objects.get("AltarWallFace")
    if face and stone:
        assign(face, stone)
        cube_uv(face, 1.0)
    we = bpy.data.objects.get("WallEnd")
    if we and stone:
        assign(we, stone)
        cube_uv(we, 1.0)
    # Ensure rose glass is clear and ring is stone
    for o in bpy.data.objects:
        if o.name.startswith("RoseAltar_Glass") or o.name == "FacadeRoseGlass":
            if glass: assign(o, glass)
        if o.name.startswith("RoseAltar_Ring") or o.name.startswith("RoseAltar_Bar") or o.name.startswith("RoseAltar_Foil"):
            assign(o, mat("PH_StoneWall") or stone)
    # Reduce end wall fill
    ew = bpy.data.objects.get("EndWallFill")
    if ew and ew.type == 'LIGHT':
        ew.data.energy = 1200
    print("altar fixed")

def force_carpet_gold():
    m = mat("PH_CarpetGoldV5")
    if not m or not m.use_nodes:
        print("no carpet mat"); return
    # Find goldmix Mix node and boost factor minimum via Math Maximum on factor
    nt = m.node_tree
    # Simpler: find TEX_IMAGE carpet_gold_ornament and Mix that uses it
    for n in nt.nodes:
        if n.type == 'MIX' and getattr(n, 'data_type', '') == 'RGBA':
            # If B is gold-ish default
            try:
                b = n.inputs['B'].default_value
                if b[0] > 0.7 and b[1] > 0.5:
                    # insert math maximum so factor never below 0.45 when linked
                    # reconnect: if factor is linked, add Math MAXIMUM with 0.5
                    fac_in = n.inputs['Factor']
                    if fac_in.is_linked:
                        link = fac_in.links[0]
                        from_s = link.from_socket
                        nt.links.remove(link)
                        mx = nt.nodes.new("ShaderNodeMath")
                        mx.operation = 'MAXIMUM'
                        mx.location = (n.location.x - 150, n.location.y - 50)
                        mx.inputs[1].default_value = 0.5
                        nt.links.new(from_s, mx.inputs[0])
                        nt.links.new(mx.outputs[0], fac_in)
                    else:
                        fac_in.default_value = 0.65
                if b[0] > 0.3 and b[1] < 0.15:  # crimson
                    n.inputs['Factor'].default_value = max(n.inputs['Factor'].default_value, 0.75)
            except Exception:
                pass
    # Also bump metallic default
    for n in nt.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            if not n.inputs['Metallic'].is_linked:
                n.inputs['Metallic'].default_value = 0.35
    print("carpet gold forced")

def plug_eaves_hard():
    stone = mat("PH_StoneWall") or mat("PH_ExteriorStone")
    brick = mat("PH_CastleBrick") or stone
    roof = mat("PH_RoofTiles") or stone
    # Massive continuous plugs under eaves (outside)
    for side, sx in (("L", -1), ("R", 1)):
        o = add_box(f"EavePlug{side}", (sx * (OX + 0.2), HALL_LEN / 2, EAVE_Z + 0.2),
                    (3.5, (OY1 - OY0) + 3.0, 2.2), stone)
        cube_uv(o, 1.0)
        # outer roof lip
        add_box(f"RoofLip{side}", (sx * (OX + 0.8), HALL_LEN / 2, EAVE_Z + 0.9),
                (2.5, (OY1 - OY0) + 2.5, 0.7), roof)
    add_box("EavePlugF", (0, OY0 - 0.3, EAVE_Z + 0.3),
            (OX * 2 + 4.0, 3.5, 2.5), stone)
    add_box("EavePlugB", (0, OY1 + 0.3, EAVE_Z + 0.3),
            (OX * 2 + 4.0, 3.5, 2.5), stone)
    # Base black-line killer
    add_box("BasePlugAll", (0, HALL_LEN / 2, 0.25),
            (OX * 2 + 5.0, (OY1 - OY0) + 4.0, 0.7), brick)
    # Assign stone_wall to ExtShell for more readable joints
    shell = bpy.data.objects.get("ExtShell")
    if shell and mat("PH_StoneWall"):
        assign(shell, mat("PH_StoneWall"))
        cube_uv(shell, 0.9)
    # Boost contrast further on PH_StoneWall / Exterior
    for mname in ("PH_StoneWall", "PH_ExteriorStone", "PH_CastleBrick", "PH_ExteriorClad"):
        m = mat(mname)
        if not m: continue
        for n in m.node_tree.nodes:
            if n.name.startswith("V5Contrast"):
                n.inputs["Contrast"].default_value = 0.45
                n.inputs["Bright"].default_value = -0.08
            if n.type == 'MAPPING':
                n.inputs['Scale'].default_value = (5.5, 5.5, 5.5)
    print("eaves plugged hard")

def god_ray_spots():
    # Volume denser for shafts
    haze = mat("HazeV2")
    if haze and haze.use_nodes:
        for n in haze.node_tree.nodes:
            for inp in n.inputs:
                if inp.name == "Density":
                    try: inp.default_value = 0.018
                    except: pass
                if inp.name == "Color" or "Emission" in inp.name:
                    try:
                        if len(list(inp.default_value)) >= 3:
                            inp.default_value = (1.0, 0.9, 0.7, 1)
                    except: pass

    # Spot lights through side windows into nave
    for i, y in enumerate([7.0, 12.5, 18.0, 23.5, 29.0, 34.0]):
        n = f"GodSpot{i}"
        clear(n)
        bpy.ops.object.light_add(type='SPOT', location=(HALL_W / 2 + 1.5, y, 9.5))
        L = bpy.context.active_object
        L.name = n
        L.data.energy = 80000
        L.data.color = (1.0, 0.86, 0.58)
        L.data.spot_size = math.radians(32)
        L.data.spot_blend = 0.35
        L.data.shadow_soft_size = 0.25
        # aim toward floor center of nave
        target = Vector((0, y - 2.0, 1.5))
        L.rotation_euler = (target - L.location).to_track_quat('-Z', 'Y').to_euler()

    # WinShaft boost
    for o in bpy.data.objects:
        if o.name.startswith("WinShaft") and o.type == 'LIGHT':
            o.data.energy = 7000
            o.data.color = (1.0, 0.85, 0.55)
            o.location.x = abs(o.location.x)  # keep on +X side
            o.location.z = 8.5

    sun = bpy.data.objects.get("SacredSun")
    if sun:
        sun.data.energy = 6.5
        sun.rotation_euler = (math.radians(28), math.radians(20), math.radians(-55))

    # Dim cool vault fill so shafts dominate
    vf = bpy.data.objects.get("VaultCoolFill")
    if vf:
        vf.data.energy = 250

    # Darker indoor world
    world = bpy.context.scene.world
    if world and world.use_nodes:
        for n in world.node_tree.nodes:
            if n.type == 'BACKGROUND':
                n.inputs[0].default_value = (0.02, 0.022, 0.03, 1)
                n.inputs[1].default_value = 0.04
    print("god rays set")

def render_tag(tag, spp, publish=False):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = spp
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.image_settings.file_format = 'PNG'
    world = scene.world
    bg = None
    if world and world.use_nodes:
        for n in world.node_tree.nodes:
            if n.type == 'BACKGROUND': bg = n
    jobs = [
        ("Camera", f"{tag}-main.png", False),
        ("CameraAlt", f"{tag}-alt.png", False),
        ("CameraCeiling", f"{tag}-ceiling.png", False),
        ("CameraExterior", f"{tag}-exterior.png", True),
        ("CameraWallDetail", f"{tag}-wall-detail.png", False),
    ]
    for cam_name, fname, is_ext in jobs:
        cam = bpy.data.objects.get(cam_name)
        if not cam: continue
        old = None
        if bg:
            old = (list(bg.inputs[0].default_value), bg.inputs[1].default_value)
            if is_ext:
                bg.inputs[0].default_value = (0.45, 0.6, 0.85, 1)
                bg.inputs[1].default_value = 2.4
            else:
                bg.inputs[0].default_value = (0.02, 0.022, 0.03, 1)
                bg.inputs[1].default_value = 0.04
        scene.camera = cam
        out = os.path.join(ITER, fname)
        scene.render.filepath = out
        print("RENDER", fname)
        bpy.ops.render.render(write_still=True)
        if bg and old:
            bg.inputs[0].default_value = old[0]
            bg.inputs[1].default_value = old[1]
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
        if not os.path.isfile(path): continue
        img = cv2.imread(path)
        d = cv2.fastNlMeansDenoisingColored(img, None, 4, 4, 7, 21)
        blur = cv2.GaussianBlur(d, (0, 0), 0.8)
        sharp = cv2.addWeighted(d, 1.28, blur, -0.28, 0)
        cv2.imwrite(path, sharp)
        if publish:
            cv2.imwrite(os.path.join(PREV, dst), sharp)
            print("published", dst)

def export_glb():
    glb = os.path.join(ROOT, "gothic-cathedral-hall.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb, export_format='GLB', use_selection=False,
        export_apply=True, export_cameras=True, export_lights=True)
    print("GLB", os.path.getsize(glb))

def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    fix_altar()
    force_carpet_gold()
    plug_eaves_hard()
    god_ray_spots()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    render_tag("iter2", spp=70, publish=False)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    print("iter2 mid done — rendering beauty")
    render_tag("final", spp=130, publish=True)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    export_glb()
    print("v5 refine+final complete")

if __name__ == "__main__":
    main()
