"""jarlib: the 3D engine for the jar presentation video (Blender 4.5, EEVEE Next, run headless).

Scenes import this module, build their objects and keyframes in local time (frame 1 = 0 s, 30 fps), then call render().
Everything is procedural: no downloaded assets. Fonts are macOS system fonts; reflections come from Blender's bundled
studio light (studiolights/world/studio.exr), which the camera never sees directly.
"""
import math
import os
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

FPS = 30
C = dict(amber=(1.0, 0.50, 0.05), gold=(1.0, 0.72, 0.25), cyan=(0.0, 0.62, 1.0), green=(0.12, 1.0, 0.36),
         magenta=(1.0, 0.10, 0.48), ice=(0.86, 0.93, 1.0), red=(1.0, 0.08, 0.05), steel=(0.55, 0.58, 0.64),
         gunmetal=(0.11, 0.12, 0.14), white=(1.0, 1.0, 1.0), dim=(0.05, 0.06, 0.08))
FONT_TITLE = "/System/Library/Fonts/Supplemental/Arial Black.ttf"
FONT_BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
FONT_MONO = "/System/Library/Fonts/SFNSMono.ttf"
HDRI = "/Applications/Blender.app/Contents/Resources/4.5/datafiles/studiolights/world/studio.exr"
_fonts = {}
COUNTERS = []


def f(t):
    """Frame number of time t seconds (frame 1 is t = 0)."""
    return int(round(t * FPS)) + 1


def rad(v):
    return tuple(math.radians(a) for a in v)


# ------------------------------------------------------------------------------------------------ scene
def setup(seconds, pct=100, samples=24, blur=True, world=0.45, bg=(0.003, 0.005, 0.011), transparent=False,
          bloom=0.55):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    COUNTERS.clear()
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE_NEXT"
    sc.render.fps = FPS
    sc.frame_start, sc.frame_end = 1, int(round(seconds * FPS))
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 1080, pct
    ee = sc.eevee
    ee.taa_render_samples = samples
    ee.use_raytracing = True
    try:
        ee.ray_tracing_options.resolution_scale = "2"
    except Exception:
        pass
    ee.use_shadows = True
    sc.render.use_motion_blur = blur
    sc.render.motion_blur_shutter = 0.35
    sc.render.film_transparent = transparent
    sc.view_settings.view_transform = "AgX"
    looks = [l.identifier for l in bpy.types.ColorManagedViewSettings.bl_rna.properties["look"].enum_items]
    for want in ("AgX - Punchy", "Punchy", "AgX - Medium High Contrast", "Medium High Contrast"):
        if want in looks:
            sc.view_settings.look = want
            break
    # world: studio light for reflections, a dark void for the camera
    w = bpy.data.worlds.new("world")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(HDRI)
    lit = nt.nodes.new("ShaderNodeBackground")
    lit.inputs["Strength"].default_value = world
    nt.links.new(env.outputs["Color"], lit.inputs["Color"])
    void = nt.nodes.new("ShaderNodeBackground")
    void.inputs["Color"].default_value = (*bg, 1)
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(lit.outputs[0], mix.inputs[1])
    nt.links.new(void.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    # compositor: bloom
    sc.use_nodes = True
    tree = sc.node_tree
    tree.nodes.clear()
    rl = tree.nodes.new("CompositorNodeRLayers")
    comp = tree.nodes.new("CompositorNodeComposite")
    if bloom:
        gl = tree.nodes.new("CompositorNodeGlare")
        gl.glare_type = "BLOOM"
        for k, v in (("quality", "HIGH"),):
            try:
                setattr(gl, k, v)
            except Exception:
                pass
        _set_input(gl, ("Threshold",), 0.85)
        _set_input(gl, ("Strength",), bloom)
        _set_input(gl, ("Size",), 0.6)
        tree.links.new(rl.outputs["Image"], gl.inputs["Image"])
        tree.links.new(gl.outputs["Image"], comp.inputs["Image"])
    else:
        tree.links.new(rl.outputs["Image"], comp.inputs["Image"])
    if transparent and "Alpha" in comp.inputs:
        tree.links.new(rl.outputs["Alpha"], comp.inputs["Alpha"])
    bpy.app.handlers.frame_change_pre.clear()
    bpy.app.handlers.frame_change_pre.append(_counter_handler)
    return sc


def _set_input(node, names, value):
    for n in names:
        if n in node.inputs:
            node.inputs[n].default_value = value
            return True
        attr = n.lower()
        if hasattr(node, attr):
            try:
                setattr(node, attr, value)
                return True
            except Exception:
                pass
    return False


def link(obj, parent=None):
    bpy.context.scene.collection.objects.link(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def empty(name, loc=(0, 0, 0), parent=None, rot=(0, 0, 0)):
    o = bpy.data.objects.new(name, None)
    o.location = loc
    o.rotation_euler = rad(rot)
    return link(o, parent)


# ------------------------------------------------------------------------------------------------ keyframes
def fcurves_of(idblock):
    ad = idblock.animation_data
    if ad is None or ad.action is None:
        return []
    act = ad.action
    try:
        return list(act.fcurves)
    except Exception:
        out = []
        for layer in act.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    out.extend(bag.fcurves)
        return out


def key(idblock, path, frame, value=None, interp="BEZIER", easing="AUTO", index=-1):
    """Set (optionally) and keyframe idblock.path at frame; the segment that STARTS here uses interp/easing."""
    if value is not None:
        target, attr = _resolve(idblock, path)
        cur = getattr(target, attr)
        if hasattr(cur, "__len__") and not isinstance(value, (int, float)):
            setattr(target, attr, value)
        elif hasattr(cur, "__len__") and index >= 0:
            cur[index] = value
        else:
            setattr(target, attr, value)
    idblock.keyframe_insert(data_path=path, frame=frame, index=index)
    for fc in fcurves_of(idblock if not isinstance(idblock, bpy.types.NodeSocket) else idblock.id_data):
        if fc.data_path.endswith(path.split(".")[-1]) or fc.data_path == path:
            for kp in fc.keyframe_points:
                if abs(kp.co[0] - frame) < 0.5:
                    kp.interpolation = interp
                    if easing != "AUTO":
                        kp.easing = easing


def _resolve(idblock, path):
    parts = path.split(".")
    target = idblock
    for p in parts[:-1]:
        target = getattr(target, p)
    return target, parts[-1]


def move(obj, frames_values, interp="BEZIER", easing="AUTO", path="location"):
    """frames_values: [(frame, value), ...]."""
    for fr, v in frames_values:
        key(obj, path, fr, v, interp, easing)


def socket_key(sock, frame, value, interp="BEZIER", easing="AUTO"):
    sock.default_value = value
    sock.keyframe_insert("default_value", frame=frame)
    mat = sock.id_data
    for fc in fcurves_of(mat):
        for kp in fc.keyframe_points:
            if abs(kp.co[0] - frame) < 0.5 and fc.data_path.startswith('nodes["') and sock.identifier in fc.data_path or (
                    abs(kp.co[0] - frame) < 0.5 and fc.data_path.endswith("default_value")):
                kp.interpolation = interp
                if easing != "AUTO":
                    kp.easing = easing


def appear(obj, frame, dur=8, scale=1.0, interp="BACK"):
    """Pop in by scale (0 before frame)."""
    s = obj.scale.copy() if scale is None else Vector((scale, scale, scale))
    key(obj, "scale", max(1, frame - 1), (0.0001, 0.0001, 0.0001), "CONSTANT")
    key(obj, "scale", frame, (0.0001, 0.0001, 0.0001), interp, "EASE_OUT")
    key(obj, "scale", frame + dur, tuple(s), "BEZIER")


def vanish(obj, frame, dur=8, scale=1.0):
    s = (scale, scale, scale)
    key(obj, "scale", frame, s, "EXPO", "EASE_IN")
    key(obj, "scale", frame + dur, (0.0001, 0.0001, 0.0001), "CONSTANT")


# ------------------------------------------------------------------------------------------------ materials
def metal(name, color=C["steel"], rough=0.26, metallic=1.0, emit=None, strength=0.0, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    if coat:
        b.inputs["Coat Weight"].default_value = coat
    if emit is not None:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = strength
    return m


def glow(name, color, strength=6.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1)
    em.inputs["Strength"].default_value = strength
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if alpha < 1.0:
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        mix.inputs["Fac"].default_value = alpha
        nt.links.new(tr.outputs[0], mix.inputs[1])
        nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs["Surface"])
        m.surface_render_method = "BLENDED"
    else:
        nt.links.new(em.outputs[0], out.inputs["Surface"])
    return m


def glow_strength(m):
    return m.node_tree.nodes["Emission"].inputs["Strength"]


def glow_color(m):
    return m.node_tree.nodes["Emission"].inputs["Color"]


def holo(name, color, alpha=0.18, edge=4.0):
    """Translucent glowing glass (for the transformer blocks)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1)
    em.inputs["Strength"].default_value = edge
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    ramp = nt.nodes.new("ShaderNodeMath")
    ramp.operation = "MULTIPLY_ADD"
    ramp.inputs[1].default_value = 1.0 - alpha
    ramp.inputs[2].default_value = alpha
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(lw.outputs["Facing"], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], mix.inputs["Fac"])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    m.surface_render_method = "BLENDED"
    return m


def assign(obj, mat):
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
    return obj


def bevel(obj, width=0.012, segments=2):
    mod = obj.modifiers.new("bevel", "BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    return obj


def smooth(obj):
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


# ------------------------------------------------------------------------------------------------ primitives
def mesh_from_bm(name, bm, mat=None, parent=None, loc=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    o.location = loc
    link(o, parent)
    if mat:
        assign(o, mat)
    return o


def box(name, size=(1, 1, 1), loc=(0, 0, 0), mat=None, parent=None, base=False, bev=0.0, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]
        v.co.y *= size[1]
        v.co.z *= size[2]
        if base:
            v.co.z += size[2] / 2
    o = mesh_from_bm(name, bm, mat, parent, loc)
    o.rotation_euler = rad(rot)
    if bev:
        bevel(o, bev)
    return o


def cylinder(name, r=1.0, depth=1.0, loc=(0, 0, 0), mat=None, parent=None, verts=64, base=False, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=verts, radius1=r, radius2=r, depth=depth)
    if base:
        for v in bm.verts:
            v.co.z += depth / 2
    o = mesh_from_bm(name, bm, mat, parent, loc)
    o.rotation_euler = rad(rot)
    return smooth(o)


def torus(name, R=1.0, r=0.05, loc=(0, 0, 0), mat=None, parent=None, rot=(0, 0, 0), seg=96, rseg=12):
    bm = bmesh.new()
    verts = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        ring = []
        for j in range(rseg):
            b = 2 * math.pi * j / rseg
            x = (R + r * math.cos(b)) * math.cos(a)
            y = (R + r * math.cos(b)) * math.sin(a)
            z = r * math.sin(b)
            ring.append(bm.verts.new((x, y, z)))
        verts.append(ring)
    for i in range(seg):
        for j in range(rseg):
            bm.faces.new((verts[i][j], verts[(i + 1) % seg][j], verts[(i + 1) % seg][(j + 1) % rseg],
                          verts[i][(j + 1) % rseg]))
    o = mesh_from_bm(name, bm, mat, parent, loc)
    o.rotation_euler = rad(rot)
    return smooth(o)


def sphere(name, r=0.1, loc=(0, 0, 0), mat=None, parent=None, seg=24):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(8, seg // 2), radius=r)
    o = mesh_from_bm(name, bm, mat, parent, loc)
    return smooth(o)


def beam(name, p0, p1, color=None, mat=None, r=0.018, parent=None, f0=None, f1=None):
    """A glowing rod from p0 to p1; if f0/f1 are given it grows from p0 to p1 over that time."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    o = cylinder(name, r, 1.0, p0, mat or glow(name + "_m", color or C["ice"], 8), parent, verts=12, base=True)
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    L = d.length
    if f0 is not None:
        key(o, "scale", max(1, f0 - 1), (1, 1, 0.0001), "CONSTANT")
        key(o, "scale", f0, (1, 1, 0.0001), "EXPO", "EASE_OUT")
        key(o, "scale", f1, (1, 1, L))
    else:
        o.scale = (1, 1, L)
    return o


# ------------------------------------------------------------------------------------------------ text
def font(path):
    if path not in _fonts:
        _fonts[path] = bpy.data.fonts.load(path)
    return _fonts[path]


def text(body, size=0.5, loc=(0, 0, 0), rot=(90, 0, 0), fnt=FONT_TITLE, mat=None, align="CENTER", extrude=0.02,
         bev=0.004, parent=None, name=None, valign="CENTER"):
    cu = bpy.data.curves.new(name or ("t_" + body[:12]), "FONT")
    cu.body = body
    cu.font = font(fnt)
    cu.size = size
    cu.align_x = align
    cu.align_y = valign
    cu.extrude = extrude
    cu.bevel_depth = bev
    cu.bevel_resolution = 2
    o = bpy.data.objects.new(name or ("t_" + body[:12]), cu)
    o.location = loc
    o.rotation_euler = rad(rot)
    link(o, parent)
    if mat:
        cu.materials.append(mat)
    return o


def letters(txt):
    """Split a text object into one mesh object per connected piece (per glyph), parented to an empty that takes the
    text's transform; returns (root, pieces sorted left to right)."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = txt.evaluated_get(dg)
    me = ev.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    ev.to_mesh_clear()
    root = empty(txt.name + "_root", tuple(txt.location), txt.parent)
    root.rotation_euler = txt.rotation_euler.copy()
    root.scale = txt.scale.copy()
    mats = list(txt.data.materials)
    bm.faces.ensure_lookup_table()
    seen, comps = set(), []
    for fc in bm.faces:
        if fc.index in seen:
            continue
        stack, comp = [fc], []
        seen.add(fc.index)
        while stack:
            g = stack.pop()
            comp.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen:
                        seen.add(h.index)
                        stack.append(h)
        comps.append(comp)
    pieces = []
    for k, comp in enumerate(comps):
        verts = {v for g in comp for v in g.verts}
        c = sum((v.co for v in verts), Vector()) / len(verts)
        nb = bmesh.new()
        vmap = {v: nb.verts.new(v.co - c) for v in verts}
        for g in comp:
            try:
                nb.faces.new([vmap[v] for v in g.verts])
            except ValueError:
                pass
        p = mesh_from_bm(f"{txt.name}_{k}", nb, None, root, tuple(c))
        for m in mats:
            p.data.materials.append(m)
        pieces.append(p)
    bm.free()
    bpy.data.objects.remove(txt, do_unlink=True)
    pieces.sort(key=lambda p: p.location.x)
    return root, pieces


def flip_in(pieces, f0, stagger=1.0, dur=12, angle=-100, lift=0.0):
    """Mechanical per-letter reveal: each glyph rotates up from edge-on with an overshoot."""
    for i, p in enumerate(pieces):
        s = f0 + int(round(i * stagger))
        p.rotation_mode = "XYZ"
        key(p, "rotation_euler", max(1, s - 1), (math.radians(angle), 0, 0), "CONSTANT")
        key(p, "scale", max(1, s - 1), (0.0001, 0.0001, 0.0001), "CONSTANT")
        key(p, "rotation_euler", s, (math.radians(angle), 0, 0), "BACK", "EASE_OUT")
        key(p, "scale", s, (1, 1, 1), "CONSTANT")
        key(p, "rotation_euler", s + dur, (0, 0, 0))
        if lift:
            z = p.location.z
            key(p, "location", s, (p.location.x, p.location.y, z - lift), "BACK", "EASE_OUT")
            key(p, "location", s + dur, (p.location.x, p.location.y, z))
    return f0 + int(round(len(pieces) * stagger)) + dur


def flip_out(pieces, f0, stagger=0.6, dur=9, angle=100):
    for i, p in enumerate(pieces):
        s = f0 + int(round(i * stagger))
        key(p, "rotation_euler", s, (0, 0, 0), "EXPO", "EASE_IN")
        key(p, "rotation_euler", s + dur, (math.radians(angle), 0, 0), "CONSTANT")
        key(p, "scale", s + dur, (1, 1, 1), "CONSTANT")
        key(p, "scale", s + dur + 1, (0.0001, 0.0001, 0.0001), "CONSTANT")


def title(body, size, loc, mat, f0, rot=(90, 0, 0), fnt=FONT_TITLE, stagger=1.0, dur=12, extrude=0.03, align="CENTER",
          parent=None):
    """Text that flips in letter by letter at frame f0; returns (root, pieces, end frame)."""
    t = text(body, size, loc, rot, fnt, mat, align=align, extrude=extrude, parent=parent)
    root, pieces = letters(t)
    end = flip_in(pieces, f0, stagger, dur)
    return root, pieces, end


def counter(txt, f0, f1, fmt):
    """fmt(t) -> string for t in [0, 1]; text changes every frame between f0 and f1 (ease out)."""
    COUNTERS.append((txt.name, f0, f1, fmt))
    txt.data.body = fmt(0.0)


def _counter_handler(scene, *args):
    fr = scene.frame_current
    for name, f0, f1, fmt in COUNTERS:
        ob = bpy.data.objects.get(name)
        if ob is None:
            continue
        t = min(1.0, max(0.0, (fr - f0) / max(1, f1 - f0)))
        t = 1 - (1 - t) ** 3
        ob.data.body = fmt(t)


# ------------------------------------------------------------------------------------------------ set pieces
def floor(size=160, spacing=1.0, color=C["cyan"], strength=0.55, fade=22.0, width=0.012, z=0.0, wall=True):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=size / 2)
    o = mesh_from_bm("floor", bm, None, None, (0, 0, z))
    m = bpy.data.materials.new("floor")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.004, 0.005, 0.008, 1)
    b.inputs["Roughness"].default_value = 0.34
    b.inputs["Metallic"].default_value = 0.0
    b.inputs["Specular IOR Level"].default_value = 0.3
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])

    def line(axis):
        d = nt.nodes.new("ShaderNodeMath")
        d.operation = "DIVIDE"
        d.inputs[1].default_value = spacing
        nt.links.new(sep.outputs[axis], d.inputs[0])
        a = nt.nodes.new("ShaderNodeMath")
        a.operation = "ADD"
        a.inputs[1].default_value = 0.5
        nt.links.new(d.outputs[0], a.inputs[0])
        fr = nt.nodes.new("ShaderNodeMath")
        fr.operation = "FRACT"
        nt.links.new(a.outputs[0], fr.inputs[0])
        s = nt.nodes.new("ShaderNodeMath")
        s.operation = "SUBTRACT"
        s.inputs[1].default_value = 0.5
        nt.links.new(fr.outputs[0], s.inputs[0])
        ab = nt.nodes.new("ShaderNodeMath")
        ab.operation = "ABSOLUTE"
        nt.links.new(s.outputs[0], ab.inputs[0])
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.interpolation_type = "SMOOTHSTEP"
        mr.inputs["From Min"].default_value = 0.0
        mr.inputs["From Max"].default_value = width
        mr.inputs["To Min"].default_value = 1.0
        mr.inputs["To Max"].default_value = 0.0
        nt.links.new(ab.outputs[0], mr.inputs["Value"])
        return mr.outputs["Result"]

    mx = nt.nodes.new("ShaderNodeMath")
    mx.operation = "MAXIMUM"
    nt.links.new(line("X"), mx.inputs[0])
    nt.links.new(line("Y"), mx.inputs[1])
    ln = nt.nodes.new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    nt.links.new(tc.outputs["Object"], ln.inputs[0])
    fd = nt.nodes.new("ShaderNodeMapRange")
    fd.inputs["From Min"].default_value = 0.0
    fd.inputs["From Max"].default_value = fade
    fd.inputs["To Min"].default_value = 1.0
    fd.inputs["To Max"].default_value = 0.0
    nt.links.new(ln.outputs["Value"], fd.inputs["Value"])
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    nt.links.new(mx.outputs[0], mul.inputs[0])
    nt.links.new(fd.outputs["Result"], mul.inputs[1])
    mul2 = nt.nodes.new("ShaderNodeMath")
    mul2.operation = "MULTIPLY"
    mul2.inputs[1].default_value = strength
    nt.links.new(mul.outputs[0], mul2.inputs[0])
    b.inputs["Emission Color"].default_value = (*color, 1)
    nt.links.new(mul2.outputs[0], b.inputs["Emission Strength"])
    assign(o, m)
    if wall:
        void_wall()
    return o


def camera(loc, target=(0, 0, 0), lens=35, dof=None):
    cd = bpy.data.cameras.new("cam")
    cd.lens = lens
    cd.clip_end = 400
    cam = link(bpy.data.objects.new("cam", cd))
    cam.location = loc
    tgt = empty("cam_target", target)
    con = cam.constraints.new("TRACK_TO")
    con.target = tgt
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"
    bpy.context.scene.camera = cam
    if dof:
        cd.dof.use_dof = True
        cd.dof.focus_object = tgt
        cd.dof.aperture_fstop = dof
    return cam, tgt


def light(kind="AREA", loc=(0, 0, 5), energy=500, color=(1, 1, 1), size=3.0, target=(0, 0, 0), name="light",
          specular=1.0):
    ld = bpy.data.lights.new(name, kind)
    ld.energy = energy
    ld.color = color
    ld.specular_factor = specular
    if kind == "AREA":
        ld.size = size
    if kind == "SPOT":
        ld.spot_size = math.radians(50)
        ld.spot_blend = 0.6
    o = link(bpy.data.objects.new(name, ld))
    o.location = loc
    if target is not None:
        t = empty(name + "_t", target)
        con = o.constraints.new("TRACK_TO")
        con.target = t
        con.track_axis = "TRACK_NEGATIVE_Z"
        con.up_axis = "UP_Y"
    return o


def studio(key=900, rim=600, rim_color=C["cyan"], fill=150, target=(0, 0, 1)):
    light("AREA", (4, -5, 6), key, (1, 0.97, 0.92), 4, target, "key", specular=0.6)
    light("AREA", (-5, 3, 4), rim, rim_color, 3, target, "rim", specular=0.0)
    light("AREA", (0, -8, 1.5), fill, (0.8, 0.85, 1), 6, target, "fill", specular=0.0)


def void_wall(radius=45.0, height=40.0):
    """A dark cyclorama around the set, so glossy surfaces reflect darkness at the horizon, not the studio light."""
    m = metal("void", (0.002, 0.0025, 0.004), 0.6, 0.0)
    m.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.0
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=False, segments=64, radius1=radius, radius2=radius, depth=height)
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    return mesh_from_bm("void_wall", bm, m, None, (0, 0, height / 2 - 1))


def _panel(name, a0, a1, z0, z1, R0, R1, thick, seg=6):
    """A curved panel of a jar wall: angles a0..a1, heights z0..z1, outer radius R0 (bottom) .. R1 (top)."""
    bm = bmesh.new()
    rows = []
    for zi, z in enumerate((z0, z1)):
        R = R0 if zi == 0 else R1
        outer = [bm.verts.new((R * math.cos(a), R * math.sin(a), z)) for a in
                 [a0 + (a1 - a0) * i / seg for i in range(seg + 1)]]
        inner = [bm.verts.new(((R - thick) * math.cos(a), (R - thick) * math.sin(a), z)) for a in
                 [a0 + (a1 - a0) * i / seg for i in range(seg + 1)]]
        rows.append((outer, inner))
    (ob, ib), (ot, it) = rows
    for i in range(seg):
        bm.faces.new((ob[i], ob[i + 1], ot[i + 1], ot[i]))
        bm.faces.new((ib[i + 1], ib[i], it[i], it[i + 1]))
        bm.faces.new((ob[i + 1], ob[i], ib[i], ib[i + 1]))
        bm.faces.new((ot[i], ot[i + 1], it[i + 1], it[i]))
    bm.faces.new((ob[0], ot[0], it[0], ib[0]))
    bm.faces.new((ib[seg], it[seg], ot[seg], ob[seg]))
    c = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
    for v in bm.verts:
        v.co -= c
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm, c


PROFILE = (0.84, 0.99, 1.0, 0.91, 0.7)   # outer radius at ring boundaries (bottom .. top), times the jar radius


def jar(name, color, loc=(0, 0, 0), R=1.0, H=2.2, sectors=12, rings=4, window=(4, 5, 6), window_rings=(1, 2),
        cells=5, parent=None, tint=0.35, seed=0):
    """A segmented metal jar: sectors x rings of curved panels with glowing seams, a front window showing cells inside,
    a lid. Returns a dict with the parts (panels carry their final transform in ['home'])."""
    rng = random.Random(seed)
    root = empty(name, loc, parent)
    steel = tuple(C["steel"][i] * (1 - tint) + color[i] * tint for i in range(3))
    m_panel = metal(name + "_panel", steel, 0.24)
    m_edge = metal(name + "_edge", C["gunmetal"], 0.35)
    m_glow = glow(name + "_glow", color, 5.0)
    parts = dict(root=root, panels=[], glow_mat=m_glow, color=color)
    gap = 0.012
    for r in range(rings):
        z0, z1 = H * r / rings + gap * H, H * (r + 1) / rings - gap * H
        R0 = R * (PROFILE[r] + (PROFILE[r + 1] - PROFILE[r]) * (gap * rings))
        R1 = R * (PROFILE[r + 1] - (PROFILE[r + 1] - PROFILE[r]) * (gap * rings))
        for s in range(sectors):
            if r in window_rings and s in window:
                continue
            da = 2 * math.pi / sectors
            ac = -math.pi / 2 + (s - 5) * da              # sector 5 faces the camera (-Y)
            a0, a1 = ac - da / 2 + 0.018, ac + da / 2 - 0.018
            bm, c = _panel(f"{name}_p{r}_{s}", a0, a1, z0, z1, R0, R1, 0.07)
            p = mesh_from_bm(f"{name}_p{r}_{s}", bm, m_panel, root, tuple(c))
            bevel(p, 0.008, 2)
            p["home"] = tuple(c)
            p["ring"], p["sector"] = r, s
            parts["panels"].append(p)
    # inner core glow (seen through the seams and the window)
    core = cylinder(name + "_core", R * 0.8, H * 0.94, (0, 0, H * 0.03), glow(name + "_coreglow", color, 0.6), root,
                    base=True)
    parts["core"] = core
    # rims (top and bottom bands)
    parts["rims"] = [torus(name + "_rim0", R * PROFILE[0] + 0.01, 0.045, (0, 0, 0.02), m_edge, root),
                     torus(name + "_rim1", R * PROFILE[-1] + 0.01, 0.05, (0, 0, H - 0.01), m_edge, root),
                     torus(name + "_seam", R * PROFILE[2] + 0.012, 0.018, (0, 0, H * 0.5), m_glow, root)]
    # lid
    lid = empty(name + "_lid", (0, 0, H), root)
    cylinder(name + "_lidplate", R * 0.8, 0.12, (0, 0, 0.06), m_edge, lid, base=False)
    cylinder(name + "_lidtop", R * 0.42, 0.16, (0, 0, 0.2), m_panel, lid)
    torus(name + "_lidring", R * 0.44, 0.03, (0, 0, 0.29), m_glow, lid)
    cylinder(name + "_knob", R * 0.12, 0.12, (0, 0, 0.34), m_glow, lid)
    parts["lid"] = lid
    # cells inside (small rings with 16 ticks), visible through the window
    parts["cells"] = []
    for k in range(cells):
        cz = H * (0.32 + 0.36 * (k % 3) / 2)
        cx = (k - (cells - 1) / 2) * 0.28 * R
        c = cell(f"{name}_cell{k}", color, (cx, -0.05 * R, cz), 0.16 * R, parent=root, ticks=16, tick_len=0.05)
        parts["cells"].append(c)
    return parts


def assemble(parts, f0, dur=34, spread=6.0, stagger=26, seed=1, lid_delay=10):
    """Panels fly in from scattered positions (spinning) and lock into place with an overshoot; the lid drops last."""
    rng = random.Random(seed)
    end = f0
    for p in parts["panels"]:
        home = Vector(p["home"])
        d = Vector((home.x, home.y, 0)).normalized() if home.length > 0.01 else Vector((0, -1, 0))
        start = home + d * spread * (0.7 + 0.6 * rng.random()) + Vector((rng.uniform(-2, 2), rng.uniform(-2, 2),
                                                                         rng.uniform(1, 5)))
        s = f0 + int(p["ring"] * stagger / 4 + rng.uniform(0, stagger * 0.5))
        rot0 = (rng.uniform(-3, 3), rng.uniform(-3, 3), rng.uniform(-3, 3))
        key(p, "location", 1, tuple(start), "CONSTANT")
        key(p, "rotation_euler", 1, rot0, "CONSTANT")
        key(p, "scale", 1, (0.0001,) * 3, "CONSTANT")
        key(p, "scale", s, (1, 1, 1), "CONSTANT")
        key(p, "location", s, tuple(start), "BACK", "EASE_OUT")
        key(p, "rotation_euler", s, rot0, "QUART", "EASE_OUT")
        key(p, "location", s + dur, tuple(home))
        key(p, "rotation_euler", s + dur, (0, 0, 0))
        end = max(end, s + dur)
    lid = parts["lid"]
    lz = lid.location.z
    key(lid, "location", 1, (0, 0, lz + 4), "CONSTANT")
    key(lid, "scale", 1, (0.0001,) * 3, "CONSTANT")
    key(lid, "scale", end + lid_delay - 12, (1, 1, 1), "CONSTANT")
    key(lid, "location", end + lid_delay - 12, (0, 0, lz + 4), "BOUNCE", "EASE_OUT")
    key(lid, "location", end + lid_delay + 8, (0, 0, lz))
    for o in [parts["core"]] + parts["rims"]:
        key(o, "scale", 1, (0.0001,) * 3, "CONSTANT")
        key(o, "scale", end - 8, (0.0001,) * 3, "BACK", "EASE_OUT")
        key(o, "scale", end + 4, (1, 1, 1))
    core = glow_strength(parts["core"].data.materials[0])
    socket_key(core, 1, 0.0, "CONSTANT")
    socket_key(core, end - 6, 0.0, "QUAD", "EASE_OUT")
    socket_key(core, end + 14, 0.18)
    for c in parts["cells"]:
        appear(c["root"], end + 4, 10)
    return end + lid_delay + 8


def scatter(parts, f0, dur=26, spread=7.0, seed=2):
    """The reverse: the jar breaks into flying panels."""
    rng = random.Random(seed)
    for p in parts["panels"]:
        home = Vector(p["home"])
        d = Vector((home.x, home.y, 0)).normalized() if home.length > 0.01 else Vector((0, -1, 0))
        out = home + d * spread * (0.7 + 0.6 * rng.random()) + Vector((0, 0, rng.uniform(0, 4)))
        s = f0 + int(rng.uniform(0, 10))
        key(p, "location", s, tuple(home), "EXPO", "EASE_IN")
        key(p, "rotation_euler", s, (0, 0, 0), "QUAD", "EASE_IN")
        key(p, "location", s + dur, tuple(out))
        key(p, "rotation_euler", s + dur, (rng.uniform(-3, 3), rng.uniform(-3, 3), rng.uniform(-3, 3)))


def spin(obj, f0, f1, turns=1.0, axis=2):
    r0 = list(obj.rotation_euler)
    r1 = list(r0)
    r1[axis] += 2 * math.pi * turns
    key(obj, "rotation_euler", f0, tuple(r0), "LINEAR")
    key(obj, "rotation_euler", f1, tuple(r1), "LINEAR")


def cell(name, color, loc=(0, 0, 0), radius=0.5, parent=None, ticks=16, tick_len=0.09, face=(90, 0, 0)):
    """A cell: a glowing ring with 16 tick marks (its phases) and a pointer (its current phase). The ring faces -Y."""
    root = empty(name, loc, parent, face)
    m = glow(name + "_ring", color, 3.0)
    ring = torus(name + "_torus", radius, radius * 0.06, (0, 0, 0), m, root)
    mt = glow(name + "_tick", C["ice"], 2.5)
    for i in range(ticks):
        a = 2 * math.pi * i / ticks
        t = box(f"{name}_tk{i}", (radius * 0.03, radius * 0.03, tick_len * radius / 0.5), (0, 0, 0), mt, root)
        rr = radius * 1.18
        t.location = (rr * math.cos(a), rr * math.sin(a), 0)
        t.rotation_euler = (0, math.pi / 2, a)
    piv = empty(name + "_pivot", (0, 0, 0), root)
    box(name + "_ptr", (radius * 0.8, radius * 0.06, radius * 0.06), (radius * 0.4, 0, 0), glow(name + "_ptrm", C["white"], 6),
        piv)
    sphere(name + "_hub", radius * 0.09, (0, 0, 0), m, root)
    return dict(root=root, ring=ring, mat=m, pivot=piv, radius=radius)


def cell_settle(c, f0, f1, a0, a1):
    """Pointer swings from angle a0 to a1 (degrees) and settles with an overshoot."""
    key(c["pivot"], "rotation_euler", max(1, f0 - 1), (0, 0, math.radians(a0)), "CONSTANT")
    key(c["pivot"], "rotation_euler", f0, (0, 0, math.radians(a0)), "ELASTIC", "EASE_OUT")
    key(c["pivot"], "rotation_euler", f1, (0, 0, math.radians(a1)))


def cell_lock(c, frame, color=None, strength=10.0):
    s = glow_strength(c["mat"])
    socket_key(s, frame, s.default_value, "EXPO", "EASE_OUT")
    socket_key(s, frame + 8, strength)
    if color:
        col = glow_color(c["mat"])
        socket_key(col, frame, tuple(col.default_value), "LINEAR")
        socket_key(col, frame + 8, (*color, 1))


def chip(name, loc, color=C["amber"], parent=None, scale=1.0):
    """A law chip: a metal chip with 8 LEDs on top (the 8 measured facts) and pins."""
    root = empty(name, loc, parent)
    root.scale = (scale, scale, scale)
    box(name + "_body", (2.4, 1.2, 0.25), (0, 0, 0), metal(name + "_m", C["gunmetal"], 0.3), root, bev=0.03)
    box(name + "_inlay", (2.1, 0.9, 0.02), (0, 0, 0.13), metal(name + "_inl", (0.18, 0.19, 0.22), 0.2), root)
    leds = []
    for i in range(8):
        m = glow(f"{name}_led{i}", color, 0.2)
        led = sphere(f"{name}_led{i}", 0.09, (-0.91 + i * 0.26, -0.15, 0.17), m, root, 16)
        leds.append(dict(obj=led, mat=m))
    pins = metal(name + "_pin", (0.8, 0.75, 0.6), 0.2)
    for i in range(10):
        x = -1.08 + i * 0.24
        box(f"{name}_pinf{i}", (0.07, 0.25, 0.04), (x, -0.72, -0.08), pins, root)
        box(f"{name}_pinb{i}", (0.07, 0.25, 0.04), (x, 0.72, -0.08), pins, root)
    return dict(root=root, leds=leds)


def leds_show(ch, frame, bits, on=9.0, off=0.15, dur=3):
    for i, led in enumerate(ch["leds"]):
        s = glow_strength(led["mat"])
        v = on if (bits >> i) & 1 else off
        socket_key(s, frame, s.default_value, "LINEAR")
        socket_key(s, frame + dur, v)


def pedestal(name, loc, color, R=1.45, Hp=0.32, parent=None):
    root = empty(name, loc, parent)
    cylinder(name + "_base", R, Hp, (0, 0, 0), metal(name + "_m", C["gunmetal"], 0.32), root, base=True)
    cylinder(name + "_top", R * 0.92, 0.04, (0, 0, Hp), metal(name + "_t", (0.2, 0.21, 0.24), 0.18), root, base=True)
    torus(name + "_ring", R + 0.01, 0.025, (0, 0, Hp - 0.02), glow(name + "_g", color, 6), root)
    return root


def bar(name, loc, width, height, color, f0, f1, parent=None, depth=None):
    b = box(name, (width, depth or width, 1.0), loc, metal(name + "_m", color, 0.3, 0.6, emit=color, strength=1.2),
            parent, base=True, bev=0.01)
    key(b, "scale", 1, (0.0001, 0.0001, 0.0001), "CONSTANT")
    key(b, "scale", f0, (1, 1, 0.0001), "BACK", "EASE_OUT")
    key(b, "scale", f1, (1, 1, max(0.0001, height)))
    return b


def network(name, loc, layers=(4, 6, 6, 3), dx=0.9, dz=0.55, color=C["green"], parent=None, node_r=0.09):
    """A student network: glowing spheres in layers joined by thin rods (faces -Y)."""
    root = empty(name, loc, parent)
    m_node = glow(name + "_node", C["ice"], 4)
    m_edge = glow(name + "_edge", color, 1.6)
    pos = []
    for li, n in enumerate(layers):
        x = (li - (len(layers) - 1) / 2) * dx
        col = [(x, 0, (k - (n - 1) / 2) * dz) for k in range(n)]
        pos.append(col)
        for k, p in enumerate(col):
            sphere(f"{name}_n{li}_{k}", node_r, p, m_node, root, 16)
    edges = []
    for li in range(len(layers) - 1):
        for a in pos[li]:
            for b in pos[li + 1]:
                edges.append(beam(f"{name}_e{len(edges)}", a, b, mat=m_edge, r=0.008, parent=root))
    return dict(root=root, pos=pos, edge_mat=m_edge, node_mat=m_node)


def transformer(name, loc, layers=6, w=1.9, d=1.1, h=0.24, gap=0.13, color=C["magenta"], parent=None):
    """A transformer: a stack of translucent glowing blocks with a row of tokens and attention arcs on top."""
    root = empty(name, loc, parent)
    blocks = []
    for i in range(layers):
        z = i * (h + gap)
        m = holo(f"{name}_blk{i}", color, 0.12, 2.5)
        b = box(f"{name}_b{i}", (w, d, h), (0, 0, z), m, root, base=True)
        wf = box(f"{name}_bw{i}", (w, d, h), (0, 0, z), glow(f"{name}_edge{i}", color, 3.0), root, base=True)
        mod = wf.modifiers.new("wire", "WIREFRAME")
        mod.thickness = 0.012
        blocks.append(dict(obj=b, mat=m, edge=wf.data.materials[0]))
    top = layers * (h + gap)
    tokens = []
    mt = glow(name + "_tok", C["ice"], 4)
    n = 7
    for k in range(n):
        x = (k - (n - 1) / 2) * (w / n)
        tokens.append(box(f"{name}_t{k}", (0.12, 0.12, 0.12), (x, 0, top + 0.08), mt, root))
    arcs = []
    rng = random.Random(3)
    for a in range(9):
        i, j = sorted(rng.sample(range(n), 2))
        x0 = (i - (n - 1) / 2) * (w / n)
        x1 = (j - (n - 1) / 2) * (w / n)
        cu = bpy.data.curves.new(f"{name}_arc{a}", "CURVE")
        cu.dimensions = "3D"
        cu.bevel_depth = 0.008
        sp = cu.splines.new("BEZIER")
        sp.bezier_points.add(1)
        h0 = top + 0.15
        hh = 0.25 + 0.18 * (j - i)
        p0, p1 = sp.bezier_points
        p0.co, p1.co = (x0, 0, h0), (x1, 0, h0)
        p0.handle_left_type = p0.handle_right_type = "FREE"
        p1.handle_left_type = p1.handle_right_type = "FREE"
        p0.handle_right = (x0, 0, h0 + hh)
        p1.handle_left = (x1, 0, h0 + hh)
        p0.handle_left = (x0, 0, h0 - 0.1)
        p1.handle_right = (x1, 0, h0 - 0.1)
        ob = link(bpy.data.objects.new(f"{name}_arc{a}", cu), root)
        cu.materials.append(glow(f"{name}_arcm{a}", color, 5))
        arcs.append(ob)
    return dict(root=root, blocks=blocks, top=top, tokens=tokens, arcs=arcs)


def transformer_pulse(tf, f0, f1, period=24):
    """Blocks light up bottom to top, again and again."""
    n = len(tf["blocks"])
    for fr in range(f0, f1, period):
        for i, b in enumerate(tf["blocks"]):
            s = glow_strength(b["edge"])
            t = fr + i * 3
            socket_key(s, t, 3.0, "QUAD", "EASE_OUT")
            socket_key(s, t + 4, 12.0, "QUAD", "EASE_IN")
            socket_key(s, t + 12, 3.0)


def stream(name, points, n, f0, f1, travel=36, size=0.07, color_of=None, seed=0, parent=None, jitter=0.12):
    """Cubes flowing along a polyline: n cubes leave between f0 and f1 - travel, each taking `travel` frames.
    color_of(i) -> 'green' / 'red' / 'gap' (gap = no cube: an abstained answer)."""
    rng = random.Random(seed)
    pts = [Vector(p) for p in points]
    seglen = [(pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)]
    total = sum(seglen)
    mats = {}
    meshes = {}
    for k in ("green", "red", "ice", "amber"):
        mats[k] = glow(f"{name}_{k}", C[k], 7)
    span = max(1, f1 - travel - f0)

    def at(u):
        dist = u * total
        for i, L in enumerate(seglen):
            if dist <= L or i == len(seglen) - 1:
                return pts[i] + (pts[i + 1] - pts[i]) * min(1.0, dist / max(L, 1e-6))
            dist -= L

    out = []
    for i in range(n):
        kind = color_of(i) if color_of else "ice"
        if kind == "gap":
            continue
        s = f0 + int(i * span / max(1, n))
        if kind not in meshes:
            bm = bmesh.new()
            bmesh.ops.create_cube(bm, size=size)
            me = bpy.data.meshes.new(f"{name}_{kind}_mesh")
            bm.to_mesh(me)
            bm.free()
            me.materials.append(mats[kind])
            meshes[kind] = me
        o = link(bpy.data.objects.new(f"{name}_{i}", meshes[kind]), parent)
        off = Vector((rng.uniform(-jitter, jitter), rng.uniform(-jitter, jitter), rng.uniform(-jitter, jitter)))
        key(o, "scale", 1, (0.0001,) * 3, "CONSTANT")
        key(o, "scale", s, (1, 1, 1), "CONSTANT")
        steps = 6
        for j in range(steps + 1):
            u = j / steps
            key(o, "location", s + int(travel * u), tuple(at(u) + off), "LINEAR")
        key(o, "rotation_euler", s, (0, 0, 0), "LINEAR")
        key(o, "rotation_euler", s + travel, (rng.uniform(2, 6), rng.uniform(2, 6), 0), "LINEAR")
        key(o, "scale", s + travel, (1, 1, 1), "CONSTANT")
        key(o, "scale", s + travel + 1, (0.0001,) * 3, "CONSTANT")
        out.append(o)
    return out


def tiles(name, n, loc, size=0.06, gap=0.012, parent=None, seed=0, known=0.013, base_color=C["dim"],
          known_color=C["amber"], learned_color=C["green"]):
    """An n x n table of tiles in ONE mesh (faces -Y). Each tile has a random r in [0, 1); tiles with r < known glow as
    taught facts; tiles with r < the material's 'learned' threshold glow as answered. Returns (obj, threshold socket)."""
    rng = random.Random(seed)
    bm = bmesh.new()
    lay = bm.faces.layers.float.new("r")
    step = size + gap
    off = (n - 1) * step / 2
    for i in range(n):
        for j in range(n):
            x, z = i * step - off, j * step - off
            vs = [bm.verts.new((x - size / 2, 0, z - size / 2)), bm.verts.new((x + size / 2, 0, z - size / 2)),
                  bm.verts.new((x + size / 2, 0, z + size / 2)), bm.verts.new((x - size / 2, 0, z + size / 2))]
            fc = bm.faces.new(vs)
            fc[lay] = rng.random()
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = link(bpy.data.objects.new(name, me), parent)
    o.location = loc
    m = bpy.data.materials.new(name + "_m")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_type = "GEOMETRY"
    at.attribute_name = "r"
    thr = nt.nodes.new("ShaderNodeValue")
    thr.name = "learned"
    thr.outputs[0].default_value = 0.0
    lt1 = nt.nodes.new("ShaderNodeMath")
    lt1.operation = "LESS_THAN"
    lt1.inputs[1].default_value = known
    nt.links.new(at.outputs["Fac"], lt1.inputs[0])
    lt2 = nt.nodes.new("ShaderNodeMath")
    lt2.operation = "LESS_THAN"
    nt.links.new(at.outputs["Fac"], lt2.inputs[0])
    nt.links.new(thr.outputs[0], lt2.inputs[1])
    mixA = nt.nodes.new("ShaderNodeMix")
    mixA.data_type = "RGBA"
    mixA.inputs["A"].default_value = (*base_color, 1)
    mixA.inputs["B"].default_value = (*learned_color, 1)
    nt.links.new(lt2.outputs[0], mixA.inputs["Factor"])
    mixB = nt.nodes.new("ShaderNodeMix")
    mixB.data_type = "RGBA"
    mixB.inputs["B"].default_value = (*known_color, 1)
    nt.links.new(mixA.outputs["Result"], mixB.inputs["A"])
    nt.links.new(lt1.outputs[0], mixB.inputs["Factor"])
    st = nt.nodes.new("ShaderNodeMath")
    st.operation = "MAXIMUM"
    nt.links.new(lt1.outputs[0], st.inputs[0])
    nt.links.new(lt2.outputs[0], st.inputs[1])
    sm = nt.nodes.new("ShaderNodeMath")
    sm.operation = "MULTIPLY_ADD"
    sm.inputs[1].default_value = 5.0
    sm.inputs[2].default_value = 0.35
    nt.links.new(st.outputs[0], sm.inputs[0])
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(mixB.outputs["Result"], em.inputs["Color"])
    nt.links.new(sm.outputs[0], em.inputs["Strength"])
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    assign(o, m)
    return o, thr.outputs[0], lt1.inputs[1]


# ------------------------------------------------------------------------------------------------ render
def render(out_dir, frames=None, fmt="JPEG", quality=92):
    """Render the animation (or only the listed frames) into out_dir/####.jpg."""
    sc = bpy.context.scene
    os.makedirs(out_dir, exist_ok=True)
    sc.render.image_settings.file_format = fmt
    if fmt == "JPEG":
        sc.render.image_settings.quality = quality
    else:
        sc.render.image_settings.color_mode = "RGBA"
        sc.render.image_settings.compression = 30
    ext = ".jpg" if fmt == "JPEG" else ".png"
    if frames:
        for fr in frames:
            sc.frame_set(fr)
            sc.render.filepath = os.path.join(out_dir, f"{fr:04d}{ext}")
            bpy.ops.render.render(write_still=True)
    else:
        sc.render.filepath = os.path.join(out_dir, "")
        sc.render.use_overwrite = False          # resume: frames already on disk are skipped
        sc.render.use_placeholder = False
        bpy.ops.render.render(animation=True)


# ------------------------------------------------------------------------------------------------ presentation pieces
HUD_D = 5.0


def hud_root(cam, name="hud"):
    """An empty fixed in front of the camera: children placed at (x, y) on a plane HUD_D in front of it.
    With lens 35, the visible plane is about 5.14 x 2.89 units (x in -2.57..2.57, y in -1.45..1.45)."""
    return empty(name, (0, 0, -HUD_D), cam)


def hud_text(hud, body, x, y, size, mat, f0, fnt=FONT_BOLD, align="CENTER", stagger=0.5, dur=10, extrude=0.008,
             out=None):
    t = text(body, size, (x, y, 0), (0, 0, 0), fnt, mat, align=align, extrude=extrude, bev=0.002, parent=hud)
    root, pieces = letters(t)
    end = flip_in(pieces, f0, stagger, dur)
    if out:
        flip_out(pieces, out)
    return root, pieces, end


def hud_counter(hud, x, y, size, mat, f0, f1, fmt, out=None, fnt=FONT_TITLE, align="CENTER"):
    t = text(fmt(0.0), size, (x, y, 0), (0, 0, 0), fnt, mat, align=align, extrude=0.01, bev=0.002, parent=hud)
    counter(t, f0, f1, fmt)
    appear(t, f0, 6)
    if out:
        vanish(t, out, 6)
    return t


def mats():
    """The text materials used across scenes."""
    return dict(
        gold=metal("t_gold", C["gold"], 0.18, emit=C["amber"], strength=1.2),
        ice=metal("t_ice", C["ice"], 0.3, 0.2, emit=C["ice"], strength=0.9),
        green=metal("t_green", C["green"], 0.25, 0.3, emit=C["green"], strength=1.6),
        cyan=metal("t_cyan", C["cyan"], 0.25, 0.3, emit=C["cyan"], strength=1.6),
        magenta=metal("t_mag", C["magenta"], 0.25, 0.3, emit=C["magenta"], strength=1.6),
        red=metal("t_red", C["red"], 0.25, 0.3, emit=C["red"], strength=1.6),
        foot=metal("t_foot", (0.5, 0.55, 0.62), 0.4, 0.0, emit=(0.5, 0.55, 0.62), strength=0.35),
        grey=metal("t_grey", (0.6, 0.62, 0.66), 0.4, 0.2, emit=(0.6, 0.62, 0.66), strength=0.5),
    )


def plate(name, loc, size=(3.0, 0.08, 0.7), mat=None, edge_color=C["amber"], parent=None, rot=(0, 0, 0)):
    """A dark metal nameplate with a glowing edge (faces -Y)."""
    root = empty(name, loc, parent, rot)
    box(name + "_b", size, (0, 0, 0), mat or metal(name + "_m", C["gunmetal"], 0.3), root, bev=0.02)
    e = box(name + "_e", (size[0] + 0.03, size[1] * 0.5, size[2] + 0.03), (0, 0.02, 0), glow(name + "_g", edge_color, 4),
            root)
    return root


def fade_out_all(frame, dur=10):
    """Black fade via the compositor is not keyable simply; scenes end on the plate wall instead."""
    return frame


def arc(name, p0, p1, height, color, f0=None, f1=None, r=0.014, parent=None, strength=6.0, mat=None):
    """A glowing arc from p0 to p1 bulging `height` upward; grows from p0 to p1 between f0 and f1."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = r
    cu.bevel_resolution = 3
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(1)
    a, b = sp.bezier_points
    p0, p1 = Vector(p0), Vector(p1)
    a.co, b.co = p0, p1
    for q in (a, b):
        q.handle_left_type = q.handle_right_type = "FREE"
    up = Vector((0, 0, height))
    a.handle_right = p0 + (p1 - p0) * 0.25 + up
    b.handle_left = p1 + (p0 - p1) * 0.25 + up
    a.handle_left = p0 - (p1 - p0) * 0.1
    b.handle_right = p1 + (p1 - p0) * 0.1
    ob = link(bpy.data.objects.new(name, cu), parent)
    cu.materials.append(mat or glow(name + "_m", color, strength))
    if f0 is not None:
        key(cu, "bevel_factor_end", 1, 0.0, "CONSTANT")
        key(cu, "bevel_factor_end", f0, 0.0, "QUAD", "EASE_OUT")
        key(cu, "bevel_factor_end", f1, 1.0)
    return ob


def hud_bar(hud, x0, y, length, color, f0, f1, height=0.11, out=None, name="hbar"):
    """A horizontal bar on the HUD growing from x0 to the right to `length` units."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x += 0.5
        v.co.y *= height
        v.co.z *= 0.02
    o = mesh_from_bm(name, bm, metal(name + "_m", color, 0.3, 0.4, emit=color, strength=1.8), hud, (x0, y, 0))
    key(o, "scale", 1, (0.0001, 1, 1), "CONSTANT")
    key(o, "scale", f0, (0.0001, 1, 1), "QUART", "EASE_OUT")
    key(o, "scale", f1, (max(0.0001, length), 1, 1))
    if out:
        key(o, "scale", out, (max(0.0001, length), 1, 1), "EXPO", "EASE_IN")
        key(o, "scale", out + 6, (0.0001, 1, 1), "CONSTANT")
    return o


def card(name, body, loc, color, width=2.2, height=0.42, parent=None, size=0.17, fnt=FONT_BOLD, rot=(0, 0, 0)):
    """A flat card (dark plate, glowing edge, text) facing -Y."""
    root = empty(name, loc, parent, rot)
    box(name + "_b", (width, 0.05, height), (0, 0, 0), metal(name + "_m", (0.05, 0.055, 0.065), 0.3), root, bev=0.015)
    box(name + "_e", (width + 0.03, 0.02, height + 0.03), (0, 0.02, 0), glow(name + "_g", color, 4), root)
    text(body, size, (0, -0.04, 0), (90, 0, 0), fnt, metal(name + "_t", color, 0.3, 0.3, emit=color, strength=1.6),
         extrude=0.004, bev=0.0015, parent=root)
    return root


def storm(name, center, n, f0, f1, radius=2.4, height=2.6, color=C["ice"], seed=0, size=0.035, step=4):
    """Noise: n small specks wandering randomly in a shell around center between f0 and f1."""
    rng = random.Random(seed)
    m = glow(name + "_m", color, 5)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=size)
    me = bpy.data.meshes.new(name + "_mesh")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(m)
    c = Vector(center)
    out = []
    for i in range(n):
        o = link(bpy.data.objects.new(f"{name}_{i}", me))
        a = rng.uniform(0, 2 * math.pi)
        rr = radius * rng.uniform(0.75, 1.25)
        z = rng.uniform(0.2, height)
        key(o, "scale", 1, (0.0001,) * 3, "CONSTANT")
        key(o, "scale", f0 + rng.randint(0, 12), (1, 1, 1), "CONSTANT")
        for fr in range(f0, f1 + 1, step):
            a += rng.uniform(-0.5, 0.5)
            rr = min(radius * 1.35, max(radius * 0.7, rr + rng.uniform(-0.25, 0.25)))
            z = min(height, max(0.1, z + rng.uniform(-0.3, 0.3)))
            key(o, "location", fr, tuple(c + Vector((rr * math.cos(a), rr * math.sin(a), z))), "LINEAR")
        key(o, "scale", f1 - rng.randint(0, 12), (1, 1, 1), "CONSTANT")
        key(o, "scale", f1 + 1, (0.0001,) * 3, "CONSTANT")
        out.append(o)
    return out
