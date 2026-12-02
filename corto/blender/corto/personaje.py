"""Personaje voxel como muñeco de colección: cubos finos biselados y resina mate.
Colores y rasgos (barba, anteojos, detalle de la remera, cadena, tatuajes) salen de proyecto.json."""
import random
import zlib
import bmesh
import bpy
import numpy as np
from .common import CFG, empty, link, srgb

V = 0.002  # 2 mm por cubo -> figura de unos 10,6 cm

P = CFG['personaje']


def _mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def _paleta():
    skin, hair = srgb(P['piel'])[:3], srgb(P['pelo'])[:3]
    return {
        'skin': skin, 'skin_d': _mix(skin, (0, 0, 0), 0.12), 'hair': hair, 'beard': _mix(hair, skin, 0.06),
        'fade': _mix(hair, skin, 0.45), 'shirt': srgb(P['remera'])[:3], 'pants': srgb(P['pantalon'])[:3],
        'shoe': srgb(P['zapatillas'])[:3], 'accent': srgb(CFG['marca']['acento'])[:3],
        'silver': srgb('#C4C6CB')[:3], 'teeth': srgb('#F4F2EA')[:3], 'mouth': srgb('#6E2320')[:3],
        'tat': srgb('#2A2C33')[:3], 'frame': srgb('#0C0C0D')[:3], 'blush': srgb('#E8908E')[:3], 'lips': srgb('#B8344A')[:3],
    }


C = _paleta()


def _centers(n):
    return [i - (n - 1) / 2 for i in range(n)]


def _hash(*a):
    return random.Random(zlib.crc32(repr(a).encode())).random()


# ------------------------------------------------------------------ piezas
def is_front_f(x, y, z, front):
    return y <= front.get((x, z), 99) + 1.0


def head_voxels():
    vox = {}
    for zi in range(15):
        z = zi + 0.5
        if zi < 5:
            k = 0.72 + 0.28 * (zi / 5) ** 0.8
        elif zi > 12:
            k = 1.0 - 0.10 * (zi - 12)
        else:
            k = 1.0
        for x in _centers(14):
            for y in _centers(13):
                if (abs(x) / (7.0 * k)) ** 3.2 + (abs(y) / (6.5 * (0.86 + 0.14 * k))) ** 3.2 <= 1.0:
                    vox[(x, y, z)] = ['skin', 0.0]
    front = {}
    for (x, y, z) in vox:
        front[(x, z)] = min(front.get((x, z), 99), y)
    for (x, y, z), v in vox.items():
        zi = int(z)
        is_front = y <= front[(x, z)] + 1.0
        side = abs(x) >= 5.5
        back = y >= 3.0
        if zi >= 13 or (zi >= 11 and not (is_front and y < -3)) or (back and zi >= 9):
            v[0] = 'hair'
        elif (side and 5 <= zi <= 10 and y > -3) or (back and 4 <= zi <= 8):
            v[0] = 'fade'
        if P['barba']:
            if zi <= 3 and y < 3.5:
                v[0] = 'beard'
            if side and zi <= 7 and -4.5 <= y <= 0.5:
                v[0] = 'beard'
            if is_front and zi == 4 and abs(x) <= 3.5:
                v[0] = 'beard'
        if is_front and zi == 3 and abs(x) <= 2.5:
            v[0] = 'teeth'
        if is_front and zi == 2 and abs(x) <= 1.5:
            v[0] = 'mouth'
    if P.get('pelo_largo'):
        for (x, y, z), v in vox.items():
            zi = int(z)
            if v[0] == 'fade' or (abs(x) >= 5.5 and zi >= 4) or (y >= 1.5 and zi >= 2):
                v[0] = 'hair'
            if is_front_f(x, y, z, front) and zi in (2, 3) and abs(x) <= 2.5:
                v[0] = 'skin'
            if is_front_f(x, y, z, front) and zi == 2 and abs(x) <= 1.5:
                v[0] = 'mouth'
        for x in _centers(16):
            for y in (2.5, 3.5, 4.5, 5.5, 6.5, 7.0):
                largo = 8 + int(_hash('pl', x, y) * 3) - (1 if abs(x) > 6.5 else 0)
                for k in range(largo):
                    zz = 4.5 - k
                    if (x, y, zz) not in vox:
                        vox[(x, y, zz)] = ['hair', 0.0]
        for sx in (-7.5, 7.5):
            for y in (-3.5, -2.5, -1.5, -0.5, 0.5, 1.5):
                for z in range(-2, 13):
                    if (sx, y, z + 0.5) not in vox:
                        vox[(sx, y, z + 0.5)] = ['hair', 0.0]
    rnd = random.Random(7)
    top = [(x, y) for (x, y, z) in vox if z == 14.5]
    for (x, y) in top:
        h = 2 + (1 if y < -1 else 0) + rnd.choice((-1, 0, 0, 1))
        for i in range(max(1, min(3, h))):
            vox[(x, y, 15.5 + i)] = ['hair', 0.0]
    for (x, z), yf in list(front.items()):
        zi = int(z)
        if zi == 5 and abs(x) <= 0.5:
            vox[(x, yf - 1, z)] = ['skin_d', 0.0]
        if P.get('pelo_largo'):
            # cara de muñeca: ojos grandes con brillo, pestaña afuera, rubor rosa y sonrisa hacia arriba
            if zi in (7, 8) and 2.5 <= abs(x) <= 3.5:
                vox[(x, yf - 0.2, z)] = ['teeth' if (zi == 8 and abs(x) == 3.5) else 'frame', 0.0]
            if zi == 7 and abs(x) == 4.5:
                vox[(x, yf - 0.2, z)] = ['frame', 0.0]
            if zi == 6 and 3.5 <= abs(x) <= 4.5:
                vox[(x, yf - 0.2, z)] = ['blush', 0.0]
            if (zi == 3 and abs(x) <= 1.5) or (zi == 4 and abs(x) == 2.5):
                vox[(x, yf - 0.2, z)] = ['lips', 0.0]
            continue
        if not P['anteojos']:
            if zi == 8 and 2.5 <= abs(x) <= 3.5:
                vox[(x, yf, z)] = ['frame', 0.0]          # ojos
            if P.get('pelo_largo') and zi == 9 and 2.5 <= abs(x) <= 4.5:
                vox[(x, yf - 0.6, z)] = ['frame', 0.0]    # pestañas
            if P.get('pelo_largo') and zi == 6 and 3.5 <= abs(x) <= 4.5:
                vox[(x, yf - 0.3, z)] = ['mouth', 0.0]    # rubor
            continue
        if zi in (7, 8):
            if 1.5 <= abs(x) <= 5.5:
                vox[(x, yf - 1, z)] = ['accent', 1.0 if P['anteojos_brillan'] else 0.0]
            elif abs(x) <= 0.5 and zi == 8:
                vox[(x, yf - 1, z)] = ['frame', 0.0]
        if zi == 9:
            vox[(x, yf - 1, z)] = ['frame', 0.0]
    for sx in (-7.5, 7.5):
        for y in _centers(13):
            if P['anteojos'] and -6.0 <= y <= 1.0:
                vox[(sx, y, 9.5)] = ['frame', 0.0]
        for y in (-1.0, 0.0, 1.0):
            for z in (5.5, 6.5, 7.5, 8.5):
                vox[(sx, y, z)] = ['skin', 0.0]
    return vox


def torso_voxels():
    vox = {}
    for zi in range(14):
        for x in _centers(14):
            for y in _centers(9):
                if zi == 13 and abs(x) > 6:
                    continue
                if abs(y) > 3.5 and abs(x) > 6:
                    continue
                vox[(x, y, zi + 0.5)] = ['shirt', 0.0]
    if P['detalle_remera']:
        for x, zi in ((3.5, 9), (4.5, 9), (3.5, 10), (4.5, 10)):
            vox[(x, -4.0, zi + 0.5)] = ['accent', 0.6]
    if P['cadena']:
        for x, zi in ((3.5, 13), (2.5, 12), (2.5, 11), (1.5, 10), (0.5, 9)):
            vox[(x, -4.0, zi + 0.5)] = ['silver', 0.0]
            vox[(-x, -4.0, zi + 0.5)] = ['silver', 0.0]
    for zi in (14, 15):
        for x in _centers(6):
            for y in _centers(6):
                vox[(x, y, zi + 0.5)] = ['skin', 0.0]
    return vox


def arm_voxels(seed):
    vox = {}
    for zi in range(15):
        z = -(zi + 0.5)
        for x in _centers(5):
            for y in _centers(6):
                if zi < 5:
                    c = 'shirt'
                elif zi < 12:
                    c = 'tat' if P['tatuajes'] and _hash(seed, x, y, zi) < 0.46 else 'skin'
                else:
                    c = 'skin'
                vox[(x, y, z)] = [c, 0.0]
    return vox


def leg_voxels():
    vox = {}
    for zi in range(19):
        z = -(zi + 0.5)
        for x in _centers(6):
            for y in _centers(7):
                vox[(x, y, z)] = ['shoe' if zi >= 16 else 'pants', 0.0]
            if zi >= 16:
                for y in (-4.0, -5.0, -6.0):
                    if not (zi == 16 and y == -6.0):
                        vox[(x, y, z)] = ['shoe', 0.0]
    return vox


# ------------------------------------------------------------------ malla
def _template():
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=V * 0.985)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=V * 0.085, segments=2, profile=0.5, affect='EDGES')
    bm.verts.ensure_lookup_table()
    verts = np.array([v.co[:] for v in bm.verts], dtype=np.float32)
    faces = [[v.index for v in f.verts] for f in bm.faces]
    bm.free()
    return verts, faces


def _material():
    m = bpy.data.materials.new('PersonajeVoxel')
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.46
    col = N.new('ShaderNodeAttribute')
    col.attribute_name = 'col'
    em = N.new('ShaderNodeAttribute')
    em.attribute_name = 'emit'
    val = N.new('ShaderNodeValue')
    val.name = 'Glow'
    val.label = 'Glow'
    val.outputs[0].default_value = 0.0
    mul = N.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY'
    L.new(col.outputs['Color'], b.inputs['Base Color'])
    L.new(col.outputs['Color'], b.inputs['Emission Color'])
    L.new(em.outputs['Fac'], mul.inputs[0])
    L.new(val.outputs[0], mul.inputs[1])
    L.new(mul.outputs[0], b.inputs['Emission Strength'])
    return m


def _mesh(name, vox, tpl, mat, parent, col):
    tv, tf = tpl
    keys = [k for k in vox if any((k[0] + dx, k[1] + dy, k[2] + dz) not in vox
                                  for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)))]
    n, nv = len(keys), len(tv)
    centers = np.array(keys, dtype=np.float32) * V
    verts = (tv[None, :, :] + centers[:, None, :]).reshape(-1, 3)
    faces = [tuple(i + k * nv for i in f) for k in range(n) for f in tf]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts.tolist(), [], faces)
    me.update()
    cols = np.zeros((n, nv, 4), dtype=np.float32)
    emit = np.zeros((n, nv), dtype=np.float32)
    rnd = random.Random(zlib.crc32(name.encode()))   # igual en todas las máquinas (hash() de un texto cambia por proceso)
    for i, k in enumerate(keys):
        cname, e = vox[k]
        j = 1.0 + (rnd.random() - 0.5) * (0.02 if cname == 'accent' else 0.09)
        cols[i, :, :3] = np.array(C[cname]) * j
        cols[i, :, 3] = 1.0
        emit[i, :] = e
    ca = me.color_attributes.new('col', 'FLOAT_COLOR', 'POINT')
    ca.data.foreach_set('color', cols.reshape(-1))
    ea = me.attributes.new('emit', 'FLOAT', 'POINT')
    ea.data.foreach_set('value', emit.reshape(-1))
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    o.parent = parent
    wn = o.modifiers.new('Normales', 'WEIGHTED_NORMAL')
    wn.keep_sharp = False
    wn.weight = 90
    link(o, col)
    return o


def build(col='Personaje'):
    """Devuelve el rig: dict con root, body, torso, head, armL, armR, legL, legR y el material."""
    tpl = _template()
    mat = _material()
    root = empty('P_root', col=col)
    body = empty('P_body', parent=root, col=col)
    torso = empty('P_torso', (0, 0, 19 * V), parent=body, col=col)
    head = empty('P_head', (0, 0, 16 * V), parent=torso, col=col)
    arm_l = empty('P_armL', (9.5 * V, 0, 14 * V), parent=torso, col=col)
    arm_r = empty('P_armR', (-9.5 * V, 0, 14 * V), parent=torso, col=col)
    leg_l = empty('P_legL', (3.5 * V, 0, 19 * V), parent=body, col=col)
    leg_r = empty('P_legR', (-3.5 * V, 0, 19 * V), parent=body, col=col)
    _mesh('P_torso_m', torso_voxels(), tpl, mat, torso, col)
    _mesh('P_head_m', head_voxels(), tpl, mat, head, col)
    _mesh('P_armL_m', arm_voxels(1), tpl, mat, arm_l, col)
    _mesh('P_armR_m', arm_voxels(2), tpl, mat, arm_r, col)
    _mesh('P_legL_m', leg_voxels(), tpl, mat, leg_l, col)
    _mesh('P_legR_m', leg_voxels(), tpl, mat, leg_r, col)
    return {'root': root, 'body': body, 'torso': torso, 'head': head, 'armL': arm_l, 'armR': arm_r,
            'legL': leg_l, 'legR': leg_r, 'mat': mat, 'height': 53 * V}


HIP = 19 * V          # altura de la cadera con el muñeco parado
SIT_DROP = 15.5 * V   # cuánto baja la raíz al sentarse (la pierna acostada mide 7 cubos de alto)
SIT_TORSO = 3.5 * V   # el torso baja eso mismo para apoyar en el piso
