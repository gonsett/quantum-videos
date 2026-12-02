"""Objetos del escritorio y de la pared: lámpara, taza, libreta, libros, florero, planta, cuadro y estante."""
import math
import os
import random
import bmesh
import bpy
from mathutils import Matrix, Vector
from .common import ACCENT, CFG, box, cylinder, lathe, link, plane, principled, srgb, wood


def _curve(name, pts, radius, mat, col, parent=None, taper=1.0):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = radius
    cu.bevel_resolution = 3
    cu.use_fill_caps = True
    sp = cu.splines.new('NURBS')
    sp.points.add(len(pts) - 1)
    n = len(pts)
    for i, p in enumerate(pts):
        sp.points[i].co = (p[0], p[1], p[2], 1.0)
        sp.points[i].radius = 1.0 - (1.0 - taper) * i / max(1, n - 1)
    sp.use_endpoint_u = True
    sp.order_u = min(4, n)
    o = bpy.data.objects.new(name, cu)
    cu.materials.append(mat)
    if parent is not None:
        o.parent = parent
    link(o, col)
    return o


# ------------------------------------------------------------------ lámpara
def lamp(loc, col='Props'):
    brass = principled('Laton', srgb('#B08A4A'), rough=0.3, metallic=1.0)
    opal = principled('Opalina', (0.92, 0.9, 0.86, 1), rough=0.35)
    N, L = opal.node_tree.nodes, opal.node_tree.links
    b = N['Principled BSDF']
    b.inputs['Emission Color'].default_value = (1.0, 0.70, 0.40, 1)
    val = N.new('ShaderNodeValue')
    val.name = 'LampGlow'
    val.outputs[0].default_value = 0.0
    L.new(val.outputs[0], b.inputs['Emission Strength'])
    x, y, z = loc
    cylinder('LampBase', 0.062, 0.012, (x, y, z), brass, col=col, bevel=0.003, seg=64)
    cylinder('LampTallo', 0.007, 0.215, (x, y, z + 0.012), brass, col=col, seg=24)
    prof = []
    R, Hh = 0.115, 0.075
    for i in range(25):
        a = math.radians(90 * i / 24)
        prof.append((R * math.cos(a) + 0.0005, Hh * math.sin(a)))
    prof = [(R - 0.004, -0.006), (R, -0.004)] + prof
    lathe('LampPantalla', prof, (x, y, z + 0.215), opal, col=col, seg=96)
    ld = bpy.data.lights.new('LampLuz', 'POINT')
    ld.color = (1.0, 0.66, 0.36)
    ld.energy = 0.0
    ld.shadow_soft_size = 0.035
    lo = bpy.data.objects.new('LampLuz', ld)
    lo.location = (x, y, z + 0.20)
    link(lo, col)
    return {'light': ld, 'glow': val}


# ------------------------------------------------------------------ taza, libreta, libros
def mug(loc, rot_z=0.6, col='Props'):
    cer = principled('Ceramica', srgb('#E9E3D8'), rough=0.16)
    coffee = principled('Cafe', (0.03, 0.015, 0.008, 1), rough=0.05)
    r, h, t = 0.041, 0.092, 0.0035
    prof = [(0.0, 0.0), (r - 0.004, 0.0), (r, 0.004), (r, h - 0.002), (r - t / 2, h), (r - t, h - 0.002),
            (r - t, 0.008), (0.0, 0.006)]
    lathe('Taza', prof, loc, cer, col=col, seg=96, subsurf=1)
    cylinder('TazaCafe', r - t, 0.001, (loc[0], loc[1], loc[2] + h * 0.80), coffee, col=col, seg=64)
    pts = []
    for i in range(9):
        a = math.radians(-80 + 160 * i / 8)
        pts.append((r - 0.004 + 0.030 * math.cos(a), 0.0, h * 0.5 + 0.030 * math.sin(a)))
    hd = _curve('TazaAsa', pts, 0.0052, cer, col)
    hd.location = loc
    hd.rotation_euler = (0, 0, rot_z)


def notebook(loc, rot_z, col='Props'):
    cover = principled('TapaLibreta', (0.018, 0.018, 0.02, 1), rough=0.62)
    pages = principled('Hojas', srgb('#E8E1D2'), rough=0.8)
    strap = principled('Elastico', ACCENT, rough=0.55)
    pen_m = principled('Lapicera', (0.02, 0.02, 0.022, 1), rough=0.28, metallic=0.6)
    w, d, h = 0.145, 0.21, 0.014
    box('Libreta', (w, d, h), (loc[0], loc[1], loc[2] + h / 2), cover, bevel=0.002, col=col, rot=(0, 0, rot_z))
    box('LibretaHojas', (w - 0.004, d - 0.006, h - 0.004), (loc[0] + 0.0015 * math.cos(rot_z), loc[1] + 0.0015 * math.sin(rot_z),
                                                         loc[2] + h / 2), pages, bevel=0.0005, col=col, rot=(0, 0, rot_z))
    ox = (w / 2 - 0.022)
    box('LibretaElastico', (0.0065, d + 0.001, h + 0.001),
        (loc[0] + ox * math.cos(rot_z), loc[1] + ox * math.sin(rot_z), loc[2] + h / 2), strap, bevel=0.0006, col=col,
        rot=(0, 0, rot_z))
    cylinder('Lapicera', 0.0045, 0.14, (loc[0] - 0.105, loc[1] - 0.06, loc[2] + 0.0045), pen_m, col=col, seg=24,
             rot=(math.radians(90), 0, rot_z + 0.35), bevel=0.001)


def book(name, size, loc, color, rot_z=0.0, col='Props', upright=False):
    """Libro acostado (o parado si upright): dos tapas, lomo y bloque de hojas."""
    w, d, h = size
    cover = principled(name + '_tapa', color, rough=0.55)
    pages = principled(name + '_hojas', srgb('#E9E2D3'), rough=0.85)
    rot = (math.radians(90), 0, rot_z) if upright else (0, 0, rot_z)
    cz = loc[2] + (d / 2 if upright else h / 2)
    box(name, (w, d, h), (loc[0], loc[1], cz), cover, bevel=0.0015, col=col, rot=rot)
    inner = box(name + '_h', (w - 0.004, d - 0.008, h - 0.005), (0, 0, 0), pages, bevel=0.0003, col=col)
    inner.parent = bpy.data.objects[name]
    inner.location = (0.0035, 0, 0)


def book_stack(loc, col='Props'):
    specs = [((0.24, 0.17, 0.028), '#2C4638', 0.06), ((0.22, 0.155, 0.022), '#D8CFBF', -0.10),
             ((0.20, 0.145, 0.03), '#1E2A40', 0.14)]
    z = loc[2]
    for i, (size, hx, rz) in enumerate(specs):
        book(f'Libro{i}', size, (loc[0], loc[1], z), srgb(hx), rot_z=rz, col=col)
        z += size[2]
    return z


def shelf(loc, col='Props'):
    wd = wood('MaderaEstante', srgb('#5A3A24'), srgb('#9A6B45'), grain=11.0, stretch=(1.0, 10.0, 1.0))
    box('Estante', (0.78, 0.2, 0.03), loc, wd, bevel=0.003, col=col)
    x = loc[0] - 0.33
    cols = ['#1E2A40', '#D8CFBF', '#2C4638', CFG['marca']['acento'], '#2A2A2D', '#B9A88C', '#40342B']
    rnd = random.Random(3)
    for i, hx in enumerate(cols):
        th = rnd.uniform(0.022, 0.038)
        hh = rnd.uniform(0.19, 0.235)
        book(f'LibroE{i}', (th, hh, 0.15), (x + th / 2, loc[1] - 0.005, loc[2] + 0.015), srgb(hx), col=col,
             upright=True, rot_z=0)
        x += th + 0.0015


# ------------------------------------------------------------------ florero y planta
def vase_with_twigs(loc, col='Props'):
    clay = principled('Florero', srgb('#D9D0C0'), rough=0.75)
    twig = principled('Rama', srgb('#3A2A20'), rough=0.8)
    prof = [(0.0, 0.0), (0.032, 0.0), (0.05, 0.03), (0.055, 0.07), (0.04, 0.115), (0.02, 0.14), (0.019, 0.165),
            (0.023, 0.172), (0.016, 0.168), (0.016, 0.14), (0.0, 0.02)]
    lathe('FloreroM', prof, loc, clay, col=col, seg=72, subsurf=1)
    rnd = random.Random(11)

    def grow(p, d, length, depth, r):
        pts = [p]
        steps = 5
        for _ in range(steps):
            d = (d + Vector((rnd.uniform(-0.25, 0.25), rnd.uniform(-0.25, 0.25), rnd.uniform(-0.05, 0.2)))).normalized()
            p = p + d * (length / steps)
            pts.append(p)
            if depth > 0 and rnd.random() < 0.55:
                nd = (d + Vector((rnd.uniform(-0.8, 0.8), rnd.uniform(-0.8, 0.8), rnd.uniform(0.0, 0.5)))).normalized()
                grow(p, nd, length * 0.6, depth - 1, r * 0.6)
        _curve('Rama', [tuple(q) for q in pts], r, twig, col, taper=0.35)

    base = Vector((loc[0], loc[1], loc[2] + 0.15))
    for i in range(6):
        a = 2 * math.pi * i / 6 + rnd.uniform(-0.3, 0.3)
        d = Vector((math.cos(a) * 0.35, math.sin(a) * 0.35, 1.0)).normalized()
        grow(base, d, rnd.uniform(0.28, 0.42), 2, 0.0022)


def _leaf(bm, origin, yaw, pitch, length, width, droop):
    nu, nv = 10, 5
    rot = Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(pitch, 4, 'X')
    grid = []
    for i in range(nu):
        u = i / (nu - 1)
        hw = width * 0.5 * (math.sin(math.pi * min(1.0, u * 1.02)) ** 0.75) * (1.0 - 0.22 * u) + 0.002
        row = []
        for j in range(nv):
            v = j / (nv - 1) * 2 - 1
            p = Vector((v * hw, u * length, abs(v) * hw * 0.28 - droop * u * u * length))
            row.append(bm.verts.new(origin + rot @ p))
        grid.append(row)
    for i in range(nu - 1):
        for j in range(nv - 1):
            bm.faces.new((grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]))


def plant(loc, col='Props', height=1.45):
    pot_m = principled('Maceta', srgb('#CFC7B8'), rough=0.8)
    soil = principled('Tierra', (0.02, 0.014, 0.01, 1), rough=0.95)
    stem_m = principled('Tallo', srgb('#3B3A26'), rough=0.6)
    leaf_m = principled('Hoja', srgb('#1F3D24'), rough=0.28)
    leaf_m.node_tree.nodes['Principled BSDF'].inputs['Subsurface Weight'].default_value = 0.12
    leaf_m.node_tree.nodes['Principled BSDF'].inputs['Subsurface Radius'].default_value = (0.02, 0.05, 0.01)
    prof = [(0.0, 0.0), (0.13, 0.0), (0.145, 0.02), (0.185, 0.36), (0.19, 0.38), (0.175, 0.38), (0.16, 0.34), (0.0, 0.33)]
    lathe('MacetaM', prof, loc, pot_m, col=col, seg=72, subsurf=1)
    cylinder('TierraM', 0.165, 0.004, (loc[0], loc[1], loc[2] + 0.335), soil, col=col)
    rnd = random.Random(5)
    bm = bmesh.new()
    base = Vector((loc[0], loc[1], loc[2] + 0.33))
    for s in range(4):
        a0 = 2 * math.pi * s / 4 + 0.4
        lean = Vector((math.cos(a0), math.sin(a0), 0.0)) * rnd.uniform(0.10, 0.22)
        h = height * rnd.uniform(0.62, 1.0) - 0.33
        pts = []
        n = 8
        for i in range(n):
            t = i / (n - 1)
            pts.append(base + lean * (t ** 1.6) + Vector((0, 0, h * t)) + Vector((rnd.uniform(-0.01, 0.01), rnd.uniform(-0.01, 0.01), 0)))
        _curve(f'Tallo{s}', [tuple(p) for p in pts], 0.0075, stem_m, col, taper=0.45)
        nl = 9
        for k in range(nl):
            t = 0.28 + 0.72 * k / (nl - 1)
            idx = t * (n - 1)
            i0 = min(n - 2, int(idx))
            p = pts[i0].lerp(pts[i0 + 1], idx - i0)
            yaw = a0 + k * 2.4 + rnd.uniform(-0.3, 0.3)
            pitch = math.radians(rnd.uniform(18, 52)) if k < nl - 1 else math.radians(78)
            _leaf(bm, p, yaw, pitch, rnd.uniform(0.2, 0.3), rnd.uniform(0.10, 0.14), rnd.uniform(0.12, 0.4))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('HojasM')
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(leaf_m)
    o = bpy.data.objects.new('Hojas', me)
    sub = o.modifiers.new('Sub', 'SUBSURF')
    sub.levels = 1
    sub.render_levels = 2
    sol = o.modifiers.new('Grosor', 'SOLIDIFY')
    sol.thickness = 0.0012
    link(o, col)


# ------------------------------------------------------------------ cuadro
def poster(loc, tex_dir, col='Props', w=0.5, h=0.7):
    frame = principled('MarcoCuadro', (0.012, 0.012, 0.013, 1), rough=0.4)
    box('Cuadro', (w + 0.03, 0.022, h + 0.03), loc, frame, bevel=0.002, col=col)
    m = principled('Lamina', srgb(CFG['marca']['fondo_pantalla']), rough=0.6)
    path = os.path.join(tex_dir, 'poster.png')
    if os.path.exists(path):
        N, L = m.node_tree.nodes, m.node_tree.links
        tex = N.new('ShaderNodeTexImage')
        tex.image = bpy.data.images.load(path)
        L.new(tex.outputs['Color'], m.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
    plane('LaminaP', w, h, (loc[0], loc[1] - 0.0115, loc[2]), rot=(math.radians(90), 0, 0), mat=m, col=col)
