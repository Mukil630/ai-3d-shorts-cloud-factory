#!/usr/bin/env python3
"""
STUDIO-GRADE BLENDER 4.2 LTS (bpy) PROCEDURAL PBR TOOLKIT
for Autonomous Daily 1:00 PM IST 3D Cutaway Shorts Factory.
Provides:
  - Photoreal PBR shader node materials (earth, concrete, granite, steel, glass, water, tissue, gold, glowing energy)
  - 3-Point Cinema Area Lighting + AgX High Contrast + Compositor FOG_GLOW Bloom
  - 36mm Track-To Depth-of-Field Camera Rig + Smooth Keyframing + 3D Arrows + Billboard 3D Callouts
"""
import math
import bpy
from mathutils import Vector


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def set_key(obj, data_path, frame, value=None, interp="BEZIER"):
    if value is not None:
        setattr(obj, data_path, value)
    obj.keyframe_insert(data_path=data_path, frame=frame)
    if obj.animation_data and obj.animation_data.action:
        for fc in obj.animation_data.action.fcurves:
            if fc.data_path == data_path:
                for kp in fc.keyframe_points:
                    if abs(kp.co.x - frame) < 0.01:
                        kp.interpolation = interp


def set_vis(obj, start_f, end_f):
    """Toggle viewport & render visibility cleanly outside [start_f, end_f] for obj AND all children."""
    targets = [obj] + list(getattr(obj, "children_recursive", []))
    pts = [(1, True)]
    if start_f > 1:
        pts.append((start_f - 1, True))
    pts.extend([(start_f, False), (end_f, False), (end_f + 1, True)])
    for target in targets:
        for f, hidden in pts:
            target.hide_render = hidden
            target.hide_viewport = hidden
            target.keyframe_insert(data_path="hide_render", frame=f)
            target.keyframe_insert(data_path="hide_viewport", frame=f)


def _make_noise_pbr(name, col_a, col_b, scale=6.0, rough=0.65, metal=0.0, bump=0.25):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nodes, links = nt.nodes, nt.links
    bsdf = nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal

    tc = nodes.new("ShaderNodeTexCoord")
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.6

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.28
    ramp.color_ramp.elements[0].color = col_a
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = col_b

    bump_n = nodes.new("ShaderNodeBump")
    bump_n.inputs["Strength"].default_value = bump
    bump_n.inputs["Distance"].default_value = 0.06

    links.new(tc.outputs["Object"], noise.inputs["Vector"])
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(noise.outputs["Fac"], bump_n.inputs["Height"])
    links.new(bump_n.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def _make_emission(name, color, strength=5.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Emission Color"].default_value = color
    bsdf.inputs["Emission Strength"].default_value = strength
    bsdf.inputs["Roughness"].default_value = 0.2
    return m


def build_materials() -> dict:
    mats = {}
    mats["studio"] = _make_noise_pbr("StudioFloor", (0.030, 0.036, 0.050, 1.0), (0.052, 0.062, 0.082, 1.0), scale=3.5, rough=0.42, metal=0.18, bump=0.04)
    mats["dark_metal"] = _make_noise_pbr("DarkAnodizedMetal", (0.06, 0.07, 0.09, 1.0), (0.12, 0.14, 0.18, 1.0), scale=10.0, rough=0.32, metal=0.85, bump=0.06)
    mats["earth"] = _make_noise_pbr("EarthClay", (0.20, 0.12, 0.06, 1.0), (0.38, 0.25, 0.14, 1.0), scale=4.5, rough=0.88, bump=0.35)
    mats["concrete"] = _make_noise_pbr("Concrete", (0.38, 0.40, 0.43, 1.0), (0.56, 0.58, 0.61, 1.0), scale=7.5, rough=0.78, bump=0.22)
    mats["granite"] = _make_noise_pbr("Granite", (0.45, 0.39, 0.31, 1.0), (0.64, 0.56, 0.45, 1.0), scale=9.0, rough=0.72, bump=0.30)
    mats["steel"] = _make_noise_pbr("BrushedSteel", (0.25, 0.29, 0.34, 1.0), (0.58, 0.64, 0.71, 1.0), scale=12.0, rough=0.28, metal=0.88, bump=0.08)
    mats["gold"] = _make_noise_pbr("PolishedGold", (0.85, 0.62, 0.14, 1.0), (1.0, 0.80, 0.28, 1.0), scale=6.0, rough=0.22, metal=0.92, bump=0.05)
    mats["tissue"] = _make_noise_pbr("OrganicTissue", (0.58, 0.11, 0.14, 1.0), (0.78, 0.24, 0.26, 1.0), scale=6.0, rough=0.42, bump=0.18)
    mats["plaque"] = _make_noise_pbr("YellowPlaque", (0.82, 0.64, 0.18, 1.0), (0.94, 0.78, 0.28, 1.0), scale=8.0, rough=0.55, bump=0.28)
    mats["titanium"] = _make_noise_pbr("TitaniumMesh", (0.62, 0.70, 0.78, 1.0), (0.84, 0.90, 0.96, 1.0), scale=14.0, rough=0.20, metal=0.95, bump=0.05)

    # Translucent Water & Glass Cutaway
    w = bpy.data.materials.new("CrystalWater")
    w.use_nodes = True
    bsdf_w = w.node_tree.nodes["Principled BSDF"]
    bsdf_w.inputs["Base Color"].default_value = (0.05, 0.56, 0.85, 1.0)
    bsdf_w.inputs["Roughness"].default_value = 0.08
    bsdf_w.inputs["Alpha"].default_value = 0.72
    mats["water"] = w

    g = bpy.data.materials.new("CutawayGlass")
    g.use_nodes = True
    bsdf_g = g.node_tree.nodes["Principled BSDF"]
    bsdf_g.inputs["Base Color"].default_value = (0.80, 0.94, 1.0, 1.0)
    bsdf_g.inputs["Roughness"].default_value = 0.06
    bsdf_g.inputs["Alpha"].default_value = 0.22
    mats["glass"] = g

    # Glowing Physics Energy Shaders (Bloom nicely with Compositor Glare!)
    mats["glow_cyan"] = _make_emission("GlowCyan", (0.08, 0.86, 1.0, 1.0), strength=6.5)
    mats["glow_red"] = _make_emission("GlowRed", (1.0, 0.16, 0.12, 1.0), strength=6.5)
    mats["glow_green"] = _make_emission("GlowGreen", (0.12, 0.96, 0.48, 1.0), strength=6.0)
    mats["glow_gold"] = _make_emission("GlowGold", (1.0, 0.74, 0.10, 1.0), strength=6.0)
    mats["label_bg"] = _make_emission("LabelCardBG", (0.04, 0.07, 0.12, 1.0), strength=0.35)
    mats["label_txt"] = _make_emission("LabelText", (1.0, 1.0, 1.0, 1.0), strength=2.6)
    return mats


def add_bevel_smooth(obj, width=0.025, segments=2):
    """Add smooth shading and beveled edges so primitives catch realistic studio rim highlights."""
    if obj and obj.type == "MESH":
        for poly in obj.data.polygons:
            poly.use_smooth = True
        bev = obj.modifiers.new(name="StudioBevel", type="BEVEL")
        bev.width = width
        bev.segments = segments
        bev.limit_method = "ANGLE"
    return obj


def create_pedestal(name="HeroPedestal", radius=2.4, height=0.22, z=-1.6, mats=None, accent_key="glow_cyan"):
    """Grounded dark studio turntable stage with an illuminated accent ring."""
    holder = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(holder)
    holder.location = (0, 0, z)

    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=radius, depth=height, location=(0, 0, 0))
    base = bpy.context.active_object
    base.name = f"{name}_base"
    add_bevel_smooth(base, width=0.03, segments=3)
    if mats and "dark_metal" in mats:
        base.data.materials.append(mats["dark_metal"])
    base.parent = holder

    bpy.ops.mesh.primitive_torus_add(
        major_radius=radius * 0.96, minor_radius=0.025,
        major_segments=48, minor_segments=12,
        location=(0, 0, height * 0.5 + 0.01),
    )
    ring = bpy.context.active_object
    ring.name = f"{name}_ring"
    if mats and accent_key in mats:
        ring.data.materials.append(mats[accent_key])
    ring.parent = holder
    return holder


def create_pipe_tube(name, pts, mat, radius=0.055, parent=None):
    """Smooth spline pipe/channel for fluid flow, arteries, cables, or conduits."""
    curve_data = bpy.data.curves.new(name=f"{name}_curve", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = radius
    curve_data.bevel_resolution = 6
    curve_data.use_fill_caps = True
    spline = curve_data.splines.new("NURBS")
    spline.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        spline.points[i].co = (p[0], p[1], p[2], 1.0)
    spline.use_endpoint_u = True
    obj = bpy.data.objects.new(name, curve_data)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent
    return obj


def create_gear(name, teeth=12, radius=0.55, depth=0.16, loc=(0, 0, 0), mat=None, parent=None):
    """Procedural beveled mechanical gear."""
    holder = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(holder)
    holder.location = loc
    if parent:
        holder.parent = parent

    bpy.ops.mesh.primitive_cylinder_add(vertices=max(16, teeth * 2), radius=radius * 0.84, depth=depth, location=(0, 0, 0))
    hub = bpy.context.active_object
    hub.name = f"{name}_hub"
    add_bevel_smooth(hub, width=0.015, segments=2)
    if mat:
        hub.data.materials.append(mat)
    hub.parent = holder

    tooth_w = (2 * math.pi * radius) / (teeth * 2.2)
    for i in range(teeth):
        ang = (2 * math.pi * i) / teeth
        tx = math.cos(ang) * radius * 0.90
        ty = math.sin(ang) * radius * 0.90
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(tx, ty, 0), rotation=(0, 0, ang))
        t = bpy.context.active_object
        t.name = f"{name}_t{i}"
        t.scale = (radius * 0.24, tooth_w, depth * 0.92)
        add_bevel_smooth(t, width=0.01, segments=1)
        if mat:
            t.data.materials.append(mat)
        t.parent = holder
    return holder


def create_curved_arrow(name, pts, mat, radius=0.045, parent=None):
    curve_data = bpy.data.curves.new(name=f"{name}_curve", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = radius
    curve_data.bevel_resolution = 4
    spline = curve_data.splines.new("POLY")
    spline.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        spline.points[i].co = (p[0], p[1], p[2], 1.0)
    obj = bpy.data.objects.new(name, curve_data)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    if parent:
        obj.parent = parent

    p_end = Vector(pts[-1])
    p_prev = Vector(pts[-2])
    direction = (p_end - p_prev).normalized()
    bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=radius * 2.5, depth=radius * 4.8, location=p_end)
    cone = bpy.context.active_object
    cone.name = f"{name}_tip"
    cone.rotation_mode = "QUATERNION"
    cone.rotation_quaternion = direction.to_track_quat("Z", "Y")
    cone.data.materials.append(mat)
    cone.parent = obj
    return obj


def create_billboard_callout(name, text, loc, cam, accent_mat, bg_mat, txt_mat, size=0.26, parent=None):
    holder = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(holder)
    holder.location = loc
    if parent:
        holder.parent = parent

    # Face camera cleanly
    tr = holder.constraints.new("TRACK_TO")
    tr.target = cam
    tr.track_axis = "TRACK_Z"
    tr.up_axis = "UP_Y"

    bpy.ops.object.text_add(location=(0, 0, 0.04))
    t_obj = bpy.context.active_object
    t_obj.name = f"{name}_txt"
    t_obj.data.body = text
    t_obj.data.align_x = "CENTER"
    t_obj.data.align_y = "CENTER"
    t_obj.data.size = size
    t_obj.data.extrude = 0.012
    t_obj.data.materials.append(txt_mat)
    t_obj.parent = holder

    w = max(1.6, len(text) * size * 0.62 + 0.5)
    h = size * 2.2
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, -0.02))
    bg = bpy.context.active_object
    bg.name = f"{name}_bg"
    bg.scale = (w, h, 0.04)
    bg.data.materials.append(bg_mat)
    bg.parent = holder

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, h * 0.5 + 0.03, 0.0))
    bar = bpy.context.active_object
    bar.name = f"{name}_bar"
    bar.scale = (w, 0.06, 0.05)
    bar.data.materials.append(accent_mat)
    bar.parent = holder
    return holder


def setup_studio_and_render(scene, mats, total_frames, res_scale=100, fps=24):
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = 24
    scene.eevee.use_shadows = True
    try:
        scene.eevee.use_raytracing = True
        scene.eevee.ray_tracing_options.resolution_scale = "2"
    except Exception:
        scene.eevee.use_raytracing = False

    scene.render.resolution_x = 1080
    scene.render.resolution_y = 1920
    scene.render.resolution_percentage = int(res_scale if res_scale > 2 else round(res_scale * 100))
    scene.render.fps = fps
    scene.frame_start = 1
    scene.frame_end = total_frames
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"

    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = 0.05

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.022, 0.030, 0.052, 1.0)
    bg.inputs["Strength"].default_value = 0.45

    scene.use_nodes = True
    ct = scene.node_tree
    rl = ct.nodes["Render Layers"]
    comp = ct.nodes["Composite"]
    glare = ct.nodes.new("CompositorNodeGlare")
    glare.glare_type = "FOG_GLOW"
    glare.quality = "HIGH"
    glare.threshold = 1.35
    glare.size = 7
    glare.mix = -0.55
    ct.links.new(rl.outputs["Image"], glare.inputs["Image"])
    ct.links.new(glare.outputs["Image"], comp.inputs["Image"])

    bpy.ops.mesh.primitive_plane_add(size=70.0, location=(0, 0, -2.2))
    floor = bpy.context.active_object
    floor.name = "StudioFloor"
    floor.data.materials.append(mats["studio"])

    def add_area(name, loc, rot_deg, energy, size, color):
        bpy.ops.object.light_add(type="AREA", location=loc)
        l = bpy.context.active_object
        l.name = name
        l.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        l.data.energy = energy
        l.data.size = size
        l.data.color = color
        return l

    add_area("KeyLight", (8.5, -8.0, 10.5), (46, 0, 44), 1600, 4.5, (1.0, 0.95, 0.88))
    add_area("FillLight", (-9.0, -4.5, 5.5), (62, 0, -60), 480, 7.5, (0.55, 0.78, 1.0))
    add_area("RimLight", (-2.5, 10.0, 8.5), (126, 0, -14), 1400, 4.0, (0.90, 0.96, 1.0))

    target = bpy.data.objects.new("CamTarget", None)
    bpy.context.collection.objects.link(target)
    target.location = (0, 0, 0.6)

    bpy.ops.object.camera_add(location=(8.2, -10.2, 5.8))
    cam = bpy.context.active_object
    cam.name = "MainCamera"
    cam.data.lens = 36.0
    cam.data.dof.use_dof = True
    cam.data.dof.focus_object = target
    cam.data.dof.aperture_fstop = 6.3
    track = cam.constraints.new("TRACK_TO")
    track.target = target
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"
    scene.camera = cam
    return cam, target
