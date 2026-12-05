#!/usr/bin/env python3
"""v5: clear glass, eave seals, readable exterior stone, gold carpet, real altar wall, ToT-mood lighting."""
import bpy, bmesh, math, os
from mathutils import Vector, Euler

ROOT = "/workspace/cathedral-hall"
BLEND = os.path.join(ROOT, "gothic-cathedral-hall.blend")
TEX = os.path.join(ROOT, "assets", "textures")
ITER = os.path.join(ROOT, "preview", "v5-iter")
PREV = os.path.join(ROOT, "preview")
os.makedirs(ITER, exist_ok=True)

HALL_LEN, HALL_W = 44.0, 18.0
WALL_H, DOME_Z, DOME_R = 16.0, 16.0, 7.5
OX = HALL_W / 2 + 1.6
OY0, OY1 = -2.8, HALL_LEN + 2.8
EAVE_Z = 16.5
PLINTH_H = 1.0

def mat(n): return bpy.data.materials.get(n)

def clear(name):
    o = bpy.data.objects.get(name)
    if o: bpy.data.objects.remove(o, do_unlink=True)

def ensure_obj():
    if bpy.context.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')

def assign(o, m):
    if not o or not m: return
    if o.data.materials: o.data.materials[0] = m
    else: o.data.materials.append(m)

def add_box(name, loc, size, m=None):
    clear(name)
    ensure_obj()
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if m: assign(o, m)
    return o

def cube_uv(o, cs=1.5):
    ensure_obj()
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

def load_img(path):
    if not os.path.isfile(path): return None
    name = os.path.basename(path)
    img = bpy.data.images.get(name)
    if img is None:
        img = bpy.data.images.load(path)
    return img

def make_clear_glass():
    name = "ClearGlassV5"
    if name in bpy.data.materials:
        m = bpy.data.materials[name]
        for n in list(m.node_tree.nodes):
            m.node_tree.nodes.remove(n)
    else:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        for n in list(m.node_tree.nodes):
            m.node_tree.nodes.remove(n)
    nt = m.node_tree
    nodes, links = nt.nodes, nt.links
    out = nodes.new("ShaderNodeOutputMaterial")
    # Principled with transmission (Blender 4.x)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (0, 0)
    bsdf.inputs["Base Color"].default_value = (0.85, 0.92, 0.95, 1)
    bsdf.inputs["Roughness"].default_value = 0.02
    bsdf.inputs["Metallic"].default_value = 0.0
    # Transmission / IOR
    for key, val in (("Transmission Weight", 1.0), ("Transmission", 1.0),
                     ("IOR", 1.45), ("Alpha", 0.15)):
        if key in bsdf.inputs:
            bsdf.inputs[key].default_value = val
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.5
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    m.blend_method = 'HASHED'
    try:
        m.shadow_method = 'HASHED'
    except Exception:
        pass
    m.use_screen_refraction = True
    return m

def apply_clear_glass():
    glass = make_clear_glass()
    count = 0
    for o in bpy.data.objects:
        if o.type != 'MESH': continue
        n = o.name.lower()
        # glass panes and tips that were colored glass
        use = False
        if "glass" in n and "lantern" not in n and "chandelier" not in n:
            use = True
        if n.endswith("_tip") and any(k in n for k in ("lancet", "apse")):
            use = True
        if use:
            assign(o, glass)
            count += 1
        # also replace material slots that still point at old glass mats
        for slot in o.material_slots:
            if slot.material and slot.material.name in ("Glass_lancet_glass.png", "Glass_rose_glass.png"):
                slot.material = glass
                count += 1
    # Clerestory panes
    for o in bpy.data.objects:
        if o.name.startswith("Clerestory"):
            assign(o, glass)
            count += 1
    print("clear glass assigned", count)

def rebuild_carpet():
    name = "PH_CarpetGoldV5"
    if name in bpy.data.materials:
        m = bpy.data.materials[name]
        for n in list(m.node_tree.nodes):
            m.node_tree.nodes.remove(n)
    else:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        for n in list(m.node_tree.nodes):
            m.node_tree.nodes.remove(n)
    nt = m.node_tree
    nodes, links = nt.nodes, nt.links
    out = nodes.new("ShaderNodeOutputMaterial"); out.location = (900, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled"); bsdf.location = (650, 0)
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    tc = nodes.new("ShaderNodeTexCoord"); tc.location = (-1000, 0)
    map1 = nodes.new("ShaderNodeMapping"); map1.location = (-800, 200)
    map1.inputs["Scale"].default_value = (3.5, 14.0, 1.0)
    links.new(tc.outputs["UV"], map1.inputs["Vector"])
    map2 = nodes.new("ShaderNodeMapping"); map2.location = (-800, -100)
    map2.inputs["Scale"].default_value = (2.5, 10.0, 1.0)
    links.new(tc.outputs["UV"], map2.inputs["Vector"])

    def tex(fname, y, cs="sRGB"):
        n = nodes.new("ShaderNodeTexImage"); n.location = (-550, y)
        img = load_img(os.path.join(TEX, fname))
        if img:
            n.image = img
            if cs == "Non-Color":
                try: n.image.colorspace_settings.name = "Non-Color"
                except: pass
        return n

    ornament = tex("carpet_gold_ornament_2k.png", 250)
    fabric = tex("fabric_pattern_07_diff_2k.jpg", 50)
    leather = tex("leather_red_03_diff_2k.jpg", -150)
    links.new(map2.outputs["Vector"], ornament.inputs["Vector"])
    links.new(map1.outputs["Vector"], fabric.inputs["Vector"])
    links.new(map1.outputs["Vector"], leather.inputs["Vector"])

    # Base: deep crimson over leather
    mix_base = nodes.new("ShaderNodeMix"); mix_base.data_type = 'RGBA'; mix_base.location = (-200, 100)
    mix_base.inputs["Factor"].default_value = 0.55
    links.new(leather.outputs["Color"], mix_base.inputs["A"])
    links.new(fabric.outputs["Color"], mix_base.inputs["B"])
    crimson = nodes.new("ShaderNodeMix"); crimson.data_type = 'RGBA'; crimson.location = (50, 150)
    crimson.inputs["Factor"].default_value = 0.7
    links.new(mix_base.outputs["Result"], crimson.inputs["A"])
    crimson.inputs["B"].default_value = (0.45, 0.02, 0.05, 1)

    # Detect gold from ornament (high R+G, low B)
    sep = nodes.new("ShaderNodeSeparateColor"); sep.location = (-200, -150)
    links.new(ornament.outputs["Color"], sep.inputs["Color"])
    add = nodes.new("ShaderNodeMath"); add.operation = 'ADD'; add.location = (0, -100)
    links.new(sep.outputs["Red"], add.inputs[0])
    links.new(sep.outputs["Green"], add.inputs[1])
    sub = nodes.new("ShaderNodeMath"); sub.operation = 'SUBTRACT'; sub.location = (200, -100)
    links.new(add.outputs[0], sub.inputs[0])
    links.new(sep.outputs["Blue"], sub.inputs[1])
    mul = nodes.new("ShaderNodeMath"); mul.operation = 'MULTIPLY'; mul.location = (400, -100)
    mul.inputs[1].default_value = 1.2
    links.new(sub.outputs[0], mul.inputs[0])
    # Clamp-ish via minimum
    # Mix gold color onto crimson using mask
    goldmix = nodes.new("ShaderNodeMix"); goldmix.data_type = 'RGBA'; goldmix.location = (450, 150)
    links.new(mul.outputs[0], goldmix.inputs["Factor"])
    links.new(crimson.outputs["Result"], goldmix.inputs["A"])
    goldmix.inputs["B"].default_value = (0.82, 0.62, 0.18, 1)
    links.new(goldmix.outputs["Result"], bsdf.inputs["Base Color"])
    links.new(mul.outputs[0], bsdf.inputs["Metallic"])

    rough_tex = tex("carpet_gold_rough_2k.png", -350, "Non-Color")
    links.new(map2.outputs["Vector"], rough_tex.inputs["Vector"])
    # Prefer ornament rough; fallback fabric rough
    links.new(rough_tex.outputs["Color"], bsdf.inputs["Roughness"])

    nor = tex("fabric_pattern_07_nor_gl_2k.jpg", -500, "Non-Color")
    links.new(map1.outputs["Vector"], nor.inputs["Vector"])
    nmap = nodes.new("ShaderNodeNormalMap"); nmap.location = (450, -300)
    nmap.inputs["Strength"].default_value = 0.6
    links.new(nor.outputs["Color"], nmap.inputs["Color"])
    links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    carpet = bpy.data.objects.get("Carpet")
    if carpet:
        assign(carpet, m)
        ensure_obj()
        bpy.ops.object.select_all(action='DESELECT')
        carpet.select_set(True)
        bpy.context.view_layer.objects.active = carpet
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.unwrap(method='ANGLE_BASED', margin=0.002)
        bpy.ops.object.mode_set(mode='OBJECT')
    print("carpet rebuilt")

def rebuild_altar_wall():
    stone = mat("PH_StoneWall") or mat("PH_ExteriorStone")
    cornice = mat("PH_Cornice") or stone
    gold = mat("PH_GoldAccent") or mat("PH_MetalGold")
    glass = mat("ClearGlassV5") or make_clear_glass()

    # Thick end wall replacing thin WallEnd card feel
    # Keep WallEnd but thicken / extend and add masonry face
    we = bpy.data.objects.get("WallEnd")
    if we:
        # Replace with thick masonry slab
        clear("WallEnd")
    wall = add_box("WallEnd", (0, HALL_LEN + 0.85, WALL_H / 2 + 0.5),
                   (HALL_W + 4.0, 1.6, WALL_H + 2.0), stone)
    cube_uv(wall, 1.4)

    # Interior face cladding (slightly proud) for readable ashlar toward nave
    face = add_box("AltarWallFace", (0, HALL_LEN - 0.15, WALL_H / 2 + 0.3),
                   (HALL_W - 1.0, 0.45, WALL_H + 0.5), stone)
    cube_uv(face, 1.3)

    # Reredos / shallow pilasters
    for sx in (-3.5, 3.5):
        p = add_box(f"ReredosPilaster{sx}", (sx, HALL_LEN - 0.35, 8.0),
                    (0.7, 0.55, 12.0), stone)
        cube_uv(p)
        cap = add_box(f"ReredosCap{sx}", (sx, HALL_LEN - 0.35, 14.5),
                      (0.9, 0.7, 0.5), gold)
        cube_uv(cap)

    # Horizontal moldings
    add_box("AltarString", (0, HALL_LEN - 0.4, 5.5), (HALL_W - 2.0, 0.35, 0.25), gold)
    add_box("AltarCornice", (0, HALL_LEN - 0.35, 15.2), (HALL_W - 1.5, 0.5, 0.35), cornice)

    # Deep rose reveal (stone ring already exists; add recess plate behind glass)
    # Move / ensure RoseAltar_* sit in the wall
    for o in bpy.data.objects:
        if o.name.startswith("RoseAltar"):
            # push slightly into wall face
            if abs(o.location.y) < 0.01 and o.location.length < 0.01:
                # geometry already applied; leave
                pass
            assign(o, stone if "Glass" not in o.name else glass)
            if "Glass" in o.name:
                assign(o, glass)
            elif "Bar" in o.name or "Ring" in o.name or "Foil" in o.name:
                assign(o, stone)

    # Reveal surround for rose
    add_box("RoseReveal", (0, HALL_LEN - 0.55, 12.8), (5.6, 0.7, 5.6), stone)
    # Cut? skip boolean for stability — frame as border boxes
    for dx, dz, sx, sz in [
        (0, 2.7, 5.8, 0.45), (0, -2.7, 5.8, 0.45),
        (2.7, 0, 0.45, 5.8), (-2.7, 0, 0.45, 5.8),
    ]:
        add_box(f"RoseFrame_{dx}_{dz}", (dx, HALL_LEN - 0.5, 12.8 + dz),
                (sx, 0.55, sz), stone)

    # Lancet reveals (thicker surrounds)
    for dx in (-3.2, 0.0, 3.2):
        add_box(f"LancetReveal{dx}", (dx, HALL_LEN - 0.5, 7.0),
                (1.4, 0.65, 4.2), stone)
        # ensure glass mats clear
        for suffix in ("_Glass", "_Tip"):
            # names: ApseLancet-3.2_Glass etc
            pass
    for o in bpy.data.objects:
        if o.name.startswith("ApseLancet") and ("Glass" in o.name or "Tip" in o.name):
            assign(o, glass)
        if o.name.startswith("ApseLancet") and any(k in o.name for k in ("Jamb", "Mullion")):
            assign(o, stone)

    # Dado / base of altar wall
    add_box("AltarDado", (0, HALL_LEN - 0.45, 1.2), (HALL_W - 1.5, 0.5, 2.4), stone)
    print("altar wall rebuilt")

def seal_eaves_and_base():
    stone = mat("PH_ExteriorStone") or mat("PH_StoneWall")
    brick = mat("PH_CastleBrick") or stone
    roof = mat("PH_RoofTiles") or stone
    clad = mat("PH_ExteriorClad") or stone

    # Continuous fascia under roof edge
    for side, sx in (("L", -1), ("R", 1)):
        f = add_box(f"Fascia{side}", (sx * OX, HALL_LEN / 2, EAVE_Z - 0.05),
                    (1.8, (OY1 - OY0) + 2.0, 1.0), stone)
        cube_uv(f, 1.4)
    add_box("FasciaF", (0, OY0, EAVE_Z - 0.05), (OX * 2 + 2.5, 1.8, 1.0), clad)
    add_box("FasciaB", (0, OY1, EAVE_Z - 0.05), (OX * 2 + 2.5, 1.8, 1.0), stone)

    # Gable fill under pediment (kill black triangle)
    add_box("GableFill", (0, OY0 - 0.1, EAVE_Z + 1.5),
            (OX * 1.6, 1.6, 4.0), clad)
    # Extra wedge-ish by stacking
    add_box("GableFill2", (0, OY0 - 0.15, EAVE_Z + 3.2),
            (OX * 1.0, 1.4, 2.5), clad)

    # Base / plinth contact strip (kill black base line)
    for side, sx in (("L", -1), ("R", 1)):
        add_box(f"BaseSeal{side}", (sx * OX, HALL_LEN / 2, 0.35),
                (2.2, (OY1 - OY0) + 2.5, 0.8), brick)
    add_box("BaseSealF", (0, OY0, 0.35), (OX * 2 + 3.0, 2.2, 0.8), brick)
    add_box("BaseSealB", (0, OY1, 0.35), (OX * 2 + 3.0, 2.2, 0.8), brick)

    # Ground raise slightly under building
    g = bpy.data.objects.get("ExtGround")
    if g:
        # ensure ground exists under walls
        pass
    else:
        add_box("ExtGround", (0, HALL_LEN / 2, -0.15),
                (OX * 2 + 30, (OY1 - OY0) + 28, 0.4), brick)

    # Roof overhang skirts
    for side, sx in (("L", -1), ("R", 1)):
        add_box(f"RoofSkirt{side}", (sx * (OX + 0.3), HALL_LEN / 2, EAVE_Z + 0.35),
                (1.2, (OY1 - OY0) + 1.5, 0.5), roof)
    print("eaves/base sealed")

def exterior_stone_readable():
    """Stronger distant-readable ashlar: denser UV + contrast boost on exterior mats."""
    for mname, scale in [
        ("PH_ExteriorStone", (4.5, 4.5, 4.5)),
        ("PH_CastleBrick", (3.5, 3.5, 3.5)),
        ("PH_ExteriorClad", (3.8, 3.8, 3.8)),
        ("PH_RoofTiles", (5.0, 5.0, 5.0)),
        ("PH_StoneWall", (2.8, 2.8, 2.8)),
    ]:
        m = mat(mname)
        if not m or not m.use_nodes: continue
        nt = m.node_tree
        mapping = tc = bsdf = diff = None
        for n in nt.nodes:
            if n.type == 'MAPPING': mapping = n
            if n.type == 'TEX_COORD': tc = n
            if n.type == 'BSDF_PRINCIPLED': bsdf = n
            if n.type == 'TEX_IMAGE' and n.image and 'diff' in n.image.name.lower():
                diff = n
        if mapping:
            mapping.inputs['Scale'].default_value = scale
            if tc:
                for link in list(nt.links):
                    if link.to_node == mapping and link.to_socket == mapping.inputs['Vector']:
                        nt.links.remove(link)
                nt.links.new(tc.outputs['UV'], mapping.inputs['Vector'])
        # Insert contrast on albedo if not present
        if diff and bsdf:
            # check if already mixed
            has_contrast = any(n.name.startswith("V5Contrast") for n in nt.nodes)
            if not has_contrast:
                # disconnect diff -> base if linked
                for link in list(nt.links):
                    if link.from_node == diff and link.to_socket == bsdf.inputs.get("Base Color"):
                        nt.links.remove(link)
                # Brightness/Contrast node
                bc = nt.nodes.new("ShaderNodeBrightContrast")
                bc.name = "V5Contrast"
                bc.location = (50, 200)
                bc.inputs["Contrast"].default_value = 0.28
                bc.inputs["Bright"].default_value = -0.04
                nt.links.new(diff.outputs["Color"], bc.inputs["Color"])
                # Slight cool-grey stone grade (avoid peach)
                mix = nt.nodes.new("ShaderNodeMix")
                mix.data_type = 'RGBA'
                mix.name = "V5StoneGrade"
                mix.location = (250, 200)
                mix.inputs["Factor"].default_value = 0.22
                mix.inputs["B"].default_value = (0.62, 0.64, 0.66, 1)
                nt.links.new(bc.outputs["Color"], mix.inputs["A"])
                nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])

    # Re-UV exterior meshes with smaller cube size
    for o in bpy.data.objects:
        if o.type != 'MESH': continue
        if o.name.startswith(("ExtShell", "ExtPlinth", "Buttress", "CornerPier",
                              "Facade", "CrossingMass", "DomeDrum", "Fascia",
                              "BaseSeal", "Gable", "Roof", "WinFrame", "Eave",
                              "Shell", "RoofSkirt", "RoofWall")):
            try:
                cube_uv(o, cs=1.2)
            except Exception:
                pass
    print("exterior stone contrast/UV updated")

def improve_ceiling():
    plaster = mat("PH_PlasterVault")
    stone = mat("PH_StoneWall")
    # Soften flat disc: ensure dome materials plaster; add rib rings
    for n in ("Dome", "DomeInnerSmooth", "DomeInnerFill", "DomeApexPlug",
              "NaveVaultSolid", "CrossingCollar", "CrossingCeiling"):
        o = bpy.data.objects.get(n)
        if o and plaster:
            assign(o, plaster)
    # Decorative rib torus under dome
    clear("DomeRibRing")
    bpy.ops.mesh.primitive_torus_add(
        major_radius=5.5, minor_radius=0.18, major_segments=48, minor_segments=10,
        location=(0, HALL_LEN * 0.72, DOME_Z + 3.5))
    r = bpy.context.active_object
    r.name = "DomeRibRing"
    assign(r, stone)
    clear("DomeRibRing2")
    bpy.ops.mesh.primitive_torus_add(
        major_radius=3.2, minor_radius=0.14, major_segments=40, minor_segments=10,
        location=(0, HALL_LEN * 0.72, DOME_Z + 5.2))
    r2 = bpy.context.active_object
    r2.name = "DomeRibRing2"
    assign(r2, mat("PH_GoldAccent") or stone)

def tot_lighting():
    """Sacred cinematic shafts: warm-gold volume + strong window suns. Lighting mood only."""
    # Volume / haze
    haze = mat("HazeV2")
    if haze and haze.use_nodes:
        for n in haze.node_tree.nodes:
            for inp in n.inputs:
                if inp.name == "Density":
                    try:
                        inp.default_value = 0.012  # readable shafts, not mud
                    except Exception:
                        pass
                if "Color" in inp.name or inp.name == "Absorption Color":
                    try:
                        if hasattr(inp, 'default_value') and len(list(inp.default_value)) >= 3:
                            inp.default_value = (0.95, 0.88, 0.72, 1)
                    except Exception:
                        pass
                if inp.name in ("Anisotropy",):
                    try: inp.default_value = 0.35
                    except: pass

    # Strong warm window shafts (ToT-like)
    for o in bpy.data.objects:
        if o.type != 'LIGHT': continue
        if o.name.startswith("WinShaft"):
            o.data.type = 'AREA' if o.data.type == 'AREA' else o.data.type
            o.data.energy = 4500
            o.data.color = (1.0, 0.88, 0.62)
            if hasattr(o.data, 'size'):
                o.data.size = 2.5
            # aim inward/down
            o.rotation_euler = (math.radians(55), math.radians(-25), math.radians(-90))
        if o.name.startswith("WinFill"):
            o.data.energy = 900
            o.data.color = (0.75, 0.85, 1.0)
        if o.name == "EndWallFill":
            o.data.energy = 2800
            o.data.color = (1.0, 0.9, 0.75)

    # Key sun for shafts through clear glass (outside right side)
    clear("SacredSun")
    bpy.ops.object.light_add(type='SUN', location=(30, 20, 35))
    sun = bpy.context.active_object
    sun.name = "SacredSun"
    sun.data.energy = 4.5
    sun.data.color = (1.0, 0.92, 0.75)
    sun.data.angle = math.radians(1.2)
    sun.rotation_euler = (math.radians(35), math.radians(15), math.radians(-50))

    # Exterior sun stronger for stone read
    es = bpy.data.objects.get("ExtSun")
    if es:
        es.data.energy = 9.0
        es.data.color = (1.0, 0.95, 0.88)
        es.rotation_euler = (math.radians(50), math.radians(8), math.radians(-42))
    ef = bpy.data.objects.get("ExtFill")
    if ef:
        ef.data.energy = 1800
        ef.data.color = (0.7, 0.82, 1.0)

    # Cool upper fill (sacred contrast)
    clear("VaultCoolFill")
    bpy.ops.object.light_add(type='AREA', location=(0, HALL_LEN * 0.5, 18))
    vf = bpy.context.active_object
    vf.name = "VaultCoolFill"
    vf.data.energy = 600
    vf.data.size = 20
    vf.data.color = (0.65, 0.75, 1.0)
    vf.rotation_euler = (0, 0, 0)

    # World
    world = bpy.context.scene.world
    if world and world.use_nodes:
        for n in world.node_tree.nodes:
            if n.type == 'BACKGROUND':
                n.inputs[0].default_value = (0.04, 0.045, 0.055, 1)
                n.inputs[1].default_value = 0.08

    # Enable refraction for glass
    scene = bpy.context.scene
    if hasattr(scene.cycles, 'transmission_bounces'):
        scene.cycles.transmission_bounces = max(scene.cycles.transmission_bounces, 8)
    scene.cycles.max_bounces = max(scene.cycles.max_bounces, 12)
    scene.cycles.transparent_max_bounces = max(getattr(scene.cycles, 'transparent_max_bounces', 8), 12)
    print("ToT-mood lighting set")

def render_tag(tag, spp=64, publish=False):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = spp
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.image_settings.file_format = 'PNG'
    scene.cycles.use_preview_denoising = False
    # refraction
    try:
        scene.cycles.use_adaptive_sampling = True
    except Exception:
        pass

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
        if not cam:
            print("missing", cam_name); continue
        old = None
        if bg:
            old = (list(bg.inputs[0].default_value), bg.inputs[1].default_value)
            if is_ext:
                bg.inputs[0].default_value = (0.48, 0.62, 0.85, 1)
                bg.inputs[1].default_value = 2.2
            else:
                bg.inputs[0].default_value = (0.03, 0.035, 0.04, 1)
                bg.inputs[1].default_value = 0.05
        scene.camera = cam
        out = os.path.join(ITER, fname)
        scene.render.filepath = out
        print("RENDER", out)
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
        d = cv2.fastNlMeansDenoisingColored(img, None, 5, 5, 7, 21)
        blur = cv2.GaussianBlur(d, (0, 0), 0.85)
        sharp = cv2.addWeighted(d, 1.3, blur, -0.3, 0)
        cv2.imwrite(path, sharp)
        if publish:
            cv2.imwrite(os.path.join(PREV, dst), sharp)
            print("published", dst)

def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    apply_clear_glass()
    rebuild_carpet()
    rebuild_altar_wall()
    seal_eaves_and_base()
    exterior_stone_readable()
    improve_ceiling()
    tot_lighting()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    render_tag("iter1", spp=58, publish=False)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    print("v5 iter1 complete")

if __name__ == "__main__":
    main()
