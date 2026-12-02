"""Utilidades compartidas: materiales, primitivas con bisel, tornos y claves de animación."""
import math
import bmesh
import bpy
from mathutils import Vector
from . import config

CFG = config.load()
FPS = CFG['fps']
FRAMES = CFG['cuadros']


def srgb(hexstr):
    """'#RRGGBB' -> tupla lineal RGBA para nodos."""
    h = hexstr.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (out[0], out[1], out[2], 1.0)


ACCENT = srgb(CFG['marca']['acento'])[:3]   # el color de acento de la marca, ya en lineal


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def collection(name):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def link(obj, col_name='Set'):
    collection(col_name).objects.link(obj)
    return obj


def empty(name, loc=(0, 0, 0), parent=None, col='Set'):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = 0.02
    e.location = loc
    if parent is not None:
        e.parent = parent
    link(e, col)
    return e


# ---------------------------------------------------------------- materiales
def principled(name, color, rough=0.5, metallic=0.0, **extra):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = color if len(color) == 4 else (*color, 1.0)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metallic
    for k, v in extra.items():
        b.inputs[k].default_value = v
    return m


def emissive(name, color, strength):
    m = principled(name, (0, 0, 0, 1), rough=0.6)
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Emission Color'].default_value = color if len(color) == 4 else (*color, 1.0)
    b.inputs['Emission Strength'].default_value = strength
    return m


def wood(name, c_dark, c_light, grain=14.0, stretch=(1.0, 9.0, 1.0), rough=0.42, bump=0.12, rot=(0, 0, 0)):
    """Madera procedural: ruido estirado a lo largo de la veta + bandas, con relieve fino."""
    m = principled(name, c_light, rough=rough)
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    b = N['Principled BSDF']
    tc = N.new('ShaderNodeTexCoord')
    mp = N.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = stretch
    mp.inputs['Rotation'].default_value = rot
    L.new(tc.outputs['Object'], mp.inputs['Vector'])
    n1 = N.new('ShaderNodeTexNoise')
    n1.inputs['Scale'].default_value = grain
    n1.inputs['Detail'].default_value = 9.0
    n1.inputs['Roughness'].default_value = 0.62
    L.new(mp.outputs['Vector'], n1.inputs['Vector'])
    wv = N.new('ShaderNodeTexWave')
    wv.wave_type = 'BANDS'
    wv.bands_direction = 'Y'
    wv.inputs['Scale'].default_value = grain * 0.55
    wv.inputs['Distortion'].default_value = 1.4
    wv.inputs['Detail'].default_value = 3.0
    L.new(mp.outputs['Vector'], wv.inputs['Vector'])
    mx = N.new('ShaderNodeMix')
    mx.data_type = 'FLOAT'
    mx.inputs[0].default_value = 0.3
    L.new(n1.outputs['Fac'], mx.inputs[2])
    L.new(wv.outputs['Fac'], mx.inputs[3])
    ramp = N.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.15
    ramp.color_ramp.elements[0].color = c_dark
    ramp.color_ramp.elements[1].position = 0.9
    ramp.color_ramp.elements[1].color = c_light
    L.new(mx.outputs[0], ramp.inputs['Fac'])
    L.new(ramp.outputs['Color'], b.inputs['Base Color'])
    rr = N.new('ShaderNodeMapRange')
    rr.inputs['To Min'].default_value = rough - 0.08
    rr.inputs['To Max'].default_value = rough + 0.1
    L.new(mx.outputs[0], rr.inputs['Value'])
    L.new(rr.outputs['Result'], b.inputs['Roughness'])
    bp = N.new('ShaderNodeBump')
    bp.inputs['Strength'].default_value = bump
    bp.inputs['Distance'].default_value = 0.002
    L.new(mx.outputs[0], bp.inputs['Height'])
    L.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def plaster(name, color, bump=0.05, scale=38.0, rough=0.86):
    m = principled(name, color, rough=rough)
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    b = N['Principled BSDF']
    tc = N.new('ShaderNodeTexCoord')
    n1 = N.new('ShaderNodeTexNoise')
    n1.inputs['Scale'].default_value = scale
    n1.inputs['Detail'].default_value = 8.0
    L.new(tc.outputs['Object'], n1.inputs['Vector'])
    n2 = N.new('ShaderNodeTexNoise')
    n2.inputs['Scale'].default_value = 1.6
    n2.inputs['Detail'].default_value = 3.0
    L.new(tc.outputs['Object'], n2.inputs['Vector'])
    hsv = N.new('ShaderNodeHueSaturation')
    hsv.inputs['Color'].default_value = color
    mr = N.new('ShaderNodeMapRange')
    mr.inputs['To Min'].default_value = 0.93
    mr.inputs['To Max'].default_value = 1.05
    L.new(n2.outputs['Fac'], mr.inputs['Value'])
    L.new(mr.outputs['Result'], hsv.inputs['Value'])
    L.new(hsv.outputs['Color'], b.inputs['Base Color'])
    bp = N.new('ShaderNodeBump')
    bp.inputs['Strength'].default_value = bump
    bp.inputs['Distance'].default_value = 0.004
    L.new(n1.outputs['Fac'], bp.inputs['Height'])
    L.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


# ---------------------------------------------------------------- geometría
def _finish(obj, mat, bevel, segments, col):
    if mat is not None:
        obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    if bevel > 0:
        bv = obj.modifiers.new('Bisel', 'BEVEL')
        bv.width = bevel
        bv.segments = segments
        bv.limit_method = 'ANGLE'
        bv.angle_limit = math.radians(40)
        bv.harden_normals = False
    wn = obj.modifiers.new('Normales', 'WEIGHTED_NORMAL')
    wn.keep_sharp = False
    wn.weight = 80
    link(obj, col)
    return obj


def box(name, size, loc=(0, 0, 0), mat=None, bevel=0.002, segments=3, col='Set', rot=(0, 0, 0), parent=None):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]
        v.co.y *= size[1]
        v.co.z *= size[2]
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    o.location = loc
    o.rotation_euler = rot
    if parent is not None:
        o.parent = parent
    return _finish(o, mat, bevel, segments, col)


def rounded_slab(name, w, d, h, r, loc=(0, 0, 0), mat=None, bevel=0.0008, segments=2, corner_seg=10, col='Set',
                 parent=None):
    """Losa de esquinas redondeadas (laptop, trackpad, teclas grandes). Origen en el centro de la base."""
    pts = []
    for cx, cy, a0 in ((w / 2 - r, d / 2 - r, 0), (-w / 2 + r, d / 2 - r, 90), (-w / 2 + r, -d / 2 + r, 180),
                       (w / 2 - r, -d / 2 + r, 270)):
        for i in range(corner_seg + 1):
            a = math.radians(a0 + 90 * i / corner_seg)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, 0)) for x, y in pts]
    top = [bm.verts.new((x, y, h)) for x, y in pts]
    bm.faces.new(top)
    bm.faces.new(list(reversed(bot)))
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    o.location = loc
    if parent is not None:
        o.parent = parent
    return _finish(o, mat, bevel, segments, col)


def lathe(name, profile, loc=(0, 0, 0), mat=None, seg=72, col='Set', parent=None, subsurf=0):
    """Sólido de revolución alrededor de Z. profile = [(radio, z), ...] de abajo hacia arriba."""
    me = bpy.data.meshes.new(name)
    verts, faces = [], []
    for r, z in profile:
        for i in range(seg):
            a = 2 * math.pi * i / seg
            verts.append((r * math.cos(a), r * math.sin(a), z))
    for k in range(len(profile) - 1):
        for i in range(seg):
            j = (i + 1) % seg
            faces.append((k * seg + i, k * seg + j, (k + 1) * seg + j, (k + 1) * seg + i))
    me.from_pydata(verts, [], faces)
    me.update()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    o.location = loc
    if parent is not None:
        o.parent = parent
    if mat is not None:
        me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    if subsurf:
        s = o.modifiers.new('Sub', 'SUBSURF')
        s.levels = subsurf
        s.render_levels = subsurf
    link(o, col)
    return o


def cylinder(name, r, h, loc=(0, 0, 0), mat=None, seg=48, col='Set', rot=(0, 0, 0), parent=None, bevel=0.0):
    o = lathe(name, [(0.0, 0.0), (r, 0.0), (r, h), (0.0, h)], loc=loc, mat=mat, seg=seg, col=col, parent=parent)
    o.rotation_euler = rot
    if bevel > 0:
        bv = o.modifiers.new('Bisel', 'BEVEL')
        bv.width = bevel
        bv.segments = 3
        bv.limit_method = 'ANGLE'
        bv.angle_limit = math.radians(50)
        wn = o.modifiers.new('Normales', 'WEIGHTED_NORMAL')
        wn.keep_sharp = False
    return o


def plane(name, w, h, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, col='Set', parent=None):
    """Plano en XY con UV 0..1 (u a lo largo de X, v a lo largo de Y)."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name='UVMap')
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[i].uv = c
    me.update()
    o = bpy.data.objects.new(name, me)
    o.location = loc
    o.rotation_euler = rot
    if parent is not None:
        o.parent = parent
    if mat is not None:
        me.materials.append(mat)
    link(o, col)
    return o


# ---------------------------------------------------------------- animación
def key(obj, frame, loc=None, rot=None, scale=None):
    if loc is not None:
        obj.location = loc
        obj.keyframe_insert('location', frame=frame)
    if rot is not None:
        obj.rotation_euler = rot
        obj.keyframe_insert('rotation_euler', frame=frame)
    if scale is not None:
        obj.scale = scale if hasattr(scale, '__len__') else (scale, scale, scale)
        obj.keyframe_insert('scale', frame=frame)


def key_value(owner, path, frame, value, index=-1):
    """Clave sobre cualquier propiedad (socket.default_value, light.energy, etc.)."""
    if index >= 0:
        cur = getattr(owner, path)
        cur[index] = value
    else:
        setattr(owner, path, value)
    owner.keyframe_insert(path, frame=frame, index=index)


def set_interpolation(id_data, mode='BEZIER', easing=None):
    ad = getattr(id_data, 'animation_data', None)
    if not ad or not ad.action:
        return
    for fc in ad.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = mode
            if easing:
                kp.easing = easing


def look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
