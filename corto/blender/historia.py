"""Reel Velada «Cuánto es tuyo» (21 s, 504 cuadros, voz narradora en tercera persona).
3D: T01 cobra y festeja · T02 gasta saltando sobre el teclado · T03 seis meses después cae la carta ·
T04 inserto: la carta de deuda y el sello «+ MULTA» · T05 nadie le avisó · T06 con Velada sabe cuánto es suyo ·
T07 se da vuelta hacia la pantalla y la cámara entra en ella (firma Velada)."""
import math
import os
import bpy
from corto import anim, kb_layout as kb, laptop as lp, lighting, personaje, props, room
from corto.common import FRAMES, box, cylinder, lathe, wood, principled

NOCHE = dict(el=0.0, az=22, sun=0.0, col=lighting.EMBER, sky=0.0, night=1.0, moon=0.15, lamp=0.9, exp=2.2, scr=1.2, glow=0.3, kb=0.7)
LUZ = [dict(f=1, **NOCHE), dict(f=FRAMES, **NOCHE)]

# cuadros de cada toma (24 fps, atados a la voz)
T1, T2, T3, T4, T5, T6, T7 = (1, 94), (95, 156), (157, 222), (223, 294), (295, 326), (327, 430), (431, FRAMES)
LLEGA = 194   # «llegó» la carta
OCULTO = (0.0, 0.0, -10.0)
GOLPE = 270   # el sello cae sobre la carta
CARTA_REL = (0.36, -0.16)    # centro de la carta respecto del origen de la compu
CARTA_ROT = -0.06
CARTA_W, CARTA_L = 0.17, 0.24
SELLO_UV = (0.66, 0.40)      # dónde queda estampado (u, v) en la textura carta_b
SELLO_GIRO = math.radians(7)


def _mat(nombre, col, rough=0.5, metal=0.0):
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = col
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    return m


def _ob(nombre, me, mat, padre):
    ob = bpy.data.objects.new(nombre, me)
    ob.data.materials.append(mat)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = padre
    return ob


def sobre():
    """Sobre oficial: papel crema, solapa marcada y lacre rojo. 13 x 9 cm, más alto que la muñequita."""
    raiz = bpy.data.objects.new('Sobre', None)
    bpy.context.scene.collection.objects.link(raiz)
    papel = _mat('Papel', (0.86, 0.80, 0.70, 1), 0.75)
    solapa = _mat('Solapa', (0.78, 0.71, 0.60, 1), 0.8)
    lacre = _mat('Lacre', (0.42, 0.03, 0.06, 1), 0.28)
    W, D, H = 0.13, 0.09, 0.003
    bpy.ops.mesh.primitive_cube_add(size=1)
    c = bpy.context.object
    c.scale = (W, D, H)
    bpy.ops.object.transform_apply(scale=True)
    bev = c.modifiers.new('b', 'BEVEL'); bev.width = 0.0008; bev.segments = 2
    c.data.materials.append(papel); c.name = 'Sobre_cuerpo'; c.parent = raiz
    me = bpy.data.meshes.new('solapa')
    z = H / 2 + 0.0003
    me.from_pydata([(-W / 2 + 0.002, D / 2 - 0.002, z), (W / 2 - 0.002, D / 2 - 0.002, z), (0, -0.004, z)], [], [(0, 1, 2)])
    _ob('Sobre_solapa', me, solapa, raiz)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.012, depth=0.0035, vertices=40, location=(0, -0.004, H / 2 + 0.0018))
    s = bpy.context.object; s.data.materials.append(lacre); s.name = 'Sobre_lacre'; s.parent = raiz
    bev = s.modifiers.new('b', 'BEVEL'); bev.width = 0.0012; bev.segments = 3
    raiz.location = OCULTO
    return raiz


def carta(tex_dir):
    """Aviso de deuda: papel crema doblado en tres, apenas levantado en los pliegues. La textura cambia a la
    versión sellada en el cuadro del golpe."""
    nx, ny = 34, 48
    vs, uv = [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            u, v = i / nx, j / ny
            x, y = (u - 0.5) * CARTA_W, (v - 0.5) * CARTA_L
            d = abs(y) - CARTA_L / 6
            z = 0.0005 + (0.0055 * (d / (CARTA_L / 3)) ** 1.3 if d > 0 else 0.0)
            z += 0.0012 * math.exp(-(d / 0.004) ** 2)            # lomo del pliegue
            z += 0.0018 * max(0.0, abs(x) / (CARTA_W / 2) - 0.7) * (1 if y > 0 else 0.6)   # esquinas levantadas
            vs.append((x, y, z)); uv.append((u, v))
    fs = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i)
          for j in range(ny) for i in range(nx)]
    me = bpy.data.meshes.new('carta'); me.from_pydata(vs, [], fs); me.update()
    lay = me.uv_layers.new(name='UV')
    for poly in me.polygons:
        poly.use_smooth = True
        for li in poly.loop_indices:
            lay.data[li].uv = uv[me.loops[li].vertex_index]
    m = bpy.data.materials.new('Carta'); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.78
    ia, ib = nt.nodes.new('ShaderNodeTexImage'), nt.nodes.new('ShaderNodeTexImage')
    ia.image = bpy.data.images.load(os.path.join(tex_dir, 'carta_a.png'))
    ib.image = bpy.data.images.load(os.path.join(tex_dir, 'carta_b.png'))
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.name = 'Sellado'
    nt.links.new(ia.outputs['Color'], mx.inputs[6]); nt.links.new(ib.outputs['Color'], mx.inputs[7])
    nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    fac = mx.inputs['Factor']
    for f, v in ((1, 0.0), (GOLPE - 1, 0.0), (GOLPE, 1.0)):
        fac.default_value = v; fac.keyframe_insert('default_value', frame=f)
    for fc in nt.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'CONSTANT'
    ob = bpy.data.objects.new('Carta', me); me.materials.append(m)
    bpy.context.scene.collection.objects.link(ob)
    sol = ob.modifiers.new('grosor', 'SOLIDIFY'); sol.thickness = 0.0003
    ob.location = OCULTO
    return ob


def sello():
    """Sello de goma de escribanía: goma bordó, base de nogal, aro de bronce y mango torneado.
    El origen queda en la cara de la goma."""
    raiz = bpy.data.objects.new('Sello', None)
    bpy.context.scene.collection.objects.link(raiz)
    goma = principled('SelloGoma', (0.20, 0.02, 0.035, 1), rough=0.55)
    nogal = wood('SelloNogal', (0.10, 0.045, 0.02, 1), (0.26, 0.13, 0.06, 1), grain=22.0, rough=0.28)
    bronce = principled('SelloBronce', (0.80, 0.55, 0.30, 1), rough=0.22, metallic=1.0)
    box('Sello_goma', (0.068, 0.031, 0.004), (0, 0, 0.002), goma, bevel=0.0008, parent=raiz)
    box('Sello_base', (0.074, 0.037, 0.012), (0, 0, 0.010), nogal, bevel=0.0022, parent=raiz)
    cylinder('Sello_aro', 0.0155, 0.004, loc=(0, 0, 0.016), mat=bronce, parent=raiz)
    lathe('Sello_mango', [(0.0, 0.0), (0.0110, 0.0), (0.0112, 0.003), (0.0082, 0.010), (0.0072, 0.030), (0.0080, 0.040),
                          (0.0120, 0.050), (0.0165, 0.060), (0.0172, 0.068), (0.0150, 0.075), (0.0090, 0.080), (0.0, 0.0815)],
          loc=(0, 0, 0.020), mat=nogal, parent=raiz)
    raiz.location = OCULTO
    return raiz


def escena(tex_dir, frames_dir):
    rm = room.build()
    top = rm['desk_top']
    origin = (rm['desk_c'][0], rm['desk_c'][1] - 0.06, top)
    lap = lp.build(origin, 0.0, tex_dir, frames_dir, FRAMES)
    lamp = props.lamp((origin[0] + 0.56, origin[1] + 0.22, top))
    props.mug((origin[0] + 0.30, origin[1] + 0.03, top))
    props.notebook((origin[0] - 0.33, origin[1] - 0.05, top), 0.18)
    stack_top = props.book_stack((origin[0] - 0.47, origin[1] + 0.24, top))
    props.vase_with_twigs((origin[0] - 0.47, origin[1] + 0.25, stack_top))
    props.plant((-1.18, 0.62, 0.0))
    props.shelf((origin[0] - 0.02, rm['wall_y'] - 0.10, 2.16))
    rig = personaje.build()
    palm = (origin[0] + 0.108, origin[1] - 0.066, top + lap['top_z'] - top + 0.03)
    for nom, pos, w, col, size in (('Cara', (origin[0] + 0.05, origin[1] - 0.26, top + 0.15), 1.3, (1.0, 0.82, 0.66), 0.18),
                                   ('Borde', (origin[0] - 0.02, origin[1] + 0.05, top + 0.14), 0.9, (1.0, 0.45, 0.55), 0.10)):
        ld = bpy.data.lights.new(nom, 'AREA'); ld.energy = w; ld.color = col; ld.size = size
        ob = bpy.data.objects.new(nom, ld); bpy.context.scene.collection.objects.link(ob); ob.location = pos
        ob.visible_glossy = False  # que no se refleje como un cuadro blanco en la pantalla
        d = [palm[i] - pos[i] for i in range(3)]
        ob.rotation_euler = (math.atan2(math.hypot(d[0], d[1]), -d[2]), 0, math.atan2(d[1], d[0]) + math.pi / 2)
    # luz cálida de inserto, solo durante la carta (T04)
    cx, cy = origin[0] + CARTA_REL[0], origin[1] + CARTA_REL[1]
    for nom, pos, w, col, size in (('Inserto', (cx - 0.20, cy + 0.10, top + 0.42), 0.65, (1.0, 0.80, 0.60), 0.35),
                                   ('InsertoBorde', (cx + 0.22, cy + 0.30, top + 0.12), 0.35, (1.0, 0.55, 0.45), 0.12)):
        ld = bpy.data.lights.new(nom, 'AREA'); ld.color = col; ld.size = size
        ob = bpy.data.objects.new(nom, ld); bpy.context.scene.collection.objects.link(ob); ob.location = pos
        d = [(cx, cy, top)[i] - pos[i] for i in range(3)]
        ob.rotation_euler = (math.atan2(math.hypot(d[0], d[1]), -d[2]), 0, math.atan2(d[1], d[0]) + math.pi / 2)
        for f, en in ((1, 0.0), (T4[0] - 1, 0.0), (T4[0], w), (T4[1], w), (T4[1] + 1, 0.0)):
            ld.energy = en; ld.keyframe_insert('energy', frame=f)
        for fc in ld.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'CONSTANT'
    return {'origin': origin, 'laptop': lap, 'lamp': lamp, 'rig': rig, 'actor_mat': rig['mat'], 'sobre': sobre(),
            'carta': carta(tex_dir), 'sello': sello()}


def _clave(ob, f, loc, rot=(0, 0, 0), constante=False):
    ob.location = loc; ob.keyframe_insert('location', frame=f)
    ob.rotation_euler = rot; ob.keyframe_insert('rotation_euler', frame=f)
    if constante:
        for fc in ob.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                if abs(kp.co.x - f) < 0.01:
                    kp.interpolation = 'CONSTANT'


def _tecla(ox, oy, ch):
    for k in kb.keys():
        if k['id'] == kb.key_for_char(ch):
            return ox + k['x'], oy + lp.KB_Y + k['y'], k['id']
    raise SystemExit('tecla ' + ch)


def animar(e, typing_path):
    lap, (ox, oy, oz) = e['laptop'], e['origin']
    a = anim.Actor(e['rig'])
    top = oz + lap['top_z']
    palm = (ox + 0.108, oy - 0.066, top)
    CAM = -10  # de frente a cámara

    # ---- T01 (1-94): mira el número subir; en «cobró» se da vuelta; cae del salto cuando llega a 4.820
    a.full(1, palm, CAM, head=(-10, 0, 55), arm_l=(-8, 10), arm_r=(-8, 10))
    a.pose(24, head=(-12, 3, 58), arm_l=(-8, 12), arm_r=(-8, 12))
    a.pose(40, head=(-14, 5, 62), arm_l=(-4, 14), arm_r=(-4, 14))
    a.pose(48, head=(6, -4, 0), arm_l=(30, 40), arm_r=(30, 40), lean=-4)
    land = a.hop(56, palm, palm, height=0.045, air=10, yaw=CAM, arms=165, settle=False)
    for i, f in enumerate(range(land + 3, T1[1] + 1, 5)):
        up = i % 2
        a.pose(f, arm_l=(10, 160 if up else 140), arm_r=(10, 140 if up else 160), head=(8, 6 if up else -6, 0), lean=-3)
        a.place(f, (palm[0], palm[1], palm[2] + (0.006 if up else 0.0)))

    # ---- T02 (95-156): «y los gastó»: salta de tecla en tecla; cada caída es una compra en la pantalla
    kz = top + 0.0016
    saltos = [_tecla(ox, oy, ch) for ch in ('l', 'h', 'f', 's')]
    p0 = (saltos[0][0] + 0.03, oy - 0.03, top)
    a.cut(T2[0], p0, 70, head=(0, 0, 0), arm_l=(20, 30), arm_r=(20, 30))
    prev, f = p0, T2[0] + 4
    for x, y, kid in saltos:
        dst = (x, y, kz)
        ld = a.hop(f + 6, prev, dst, height=0.03, air=8, yaw=anim.yaw_to(prev, dst), arms=120, settle=False)
        lp.press(lap['keys'][kid], ld, lap['key_z'], hold=3)
        a.pose(ld + 3, arm_l=(10, 150), arm_r=(10, 150), head=(10, 0, 0), lean=-4)
        prev, f = dst, ld
    a.pose(T2[1], arm_l=(10, 165), arm_r=(10, 165), head=(14, 0, 0), lean=-6)

    # ---- T03 (157-222): seis meses después; sentada tranquila en el borde, cae la carta y se asusta
    sent = (ox + 0.105, oy - 0.07, top)
    a.cut(T3[0], sent, CAM, sitting=True, head=(4, 6, 0), arm_l=(-15, 20), arm_r=(-15, 20))
    for i, f in enumerate(range(T3[0] + 8, LLEGA - 4, 10)):
        a.pose(f, head=(4, 6 if i % 2 else -2, 0), arm_l=(-15, 20), arm_r=(-15, 20))
    a.pose(LLEGA, head=(-8, 0, 40), arm_l=(40, 60), arm_r=(40, 60), lean=-12)
    a.pose(LLEGA + 3, head=(-6, 0, 50), arm_l=(80, 70), arm_r=(80, 70), lean=-14)
    sz = sent[2] - personaje.SIT_DROP
    a.place(LLEGA - 1, (sent[0], sent[1], sz))
    a.place(LLEGA + 3, (sent[0] + 0.004, sent[1], sz + 0.012))
    a.place(LLEGA + 7, (sent[0], sent[1], sz))
    a.pose(T3[1] - 8, head=(10, 0, 55), arm_l=(10, 25), arm_r=(10, 25), lean=4)
    a.pose(T3[1], head=(16, 0, 55), arm_l=(5, 20), arm_r=(5, 20), lean=6)

    sob = e['sobre']
    ex, ey, ez = ox - 0.005, oy - 0.045, top + 0.0017
    _clave(sob, 1, OCULTO, constante=True)
    _clave(sob, T3[0] - 1, OCULTO, constante=True)
    _clave(sob, T3[0], (ex + 0.03, ey, ez + 0.55), (0.5, 0.3, 0.9), constante=True)
    _clave(sob, LLEGA - 9, (ex + 0.03, ey, ez + 0.55), (0.5, 0.3, 0.9))
    _clave(sob, LLEGA, (ex, ey, ez), (0, 0, 0.18))
    _clave(sob, LLEGA + 3, (ex, ey, ez + 0.004), (0.03, -0.02, 0.16))
    _clave(sob, LLEGA + 6, (ex, ey, ez), (0, 0, 0.15))
    _clave(sob, T5[1], (ex, ey, ez), (0, 0, 0.15), constante=True)
    _clave(sob, T6[0], OCULTO, constante=True)

    # ---- T05 (295-326): «nadie le avisó»: sola sobre la carta, cabeza gacha
    sola = (ex + 0.02, ey - 0.02, ez + 0.0017)
    a.cut(T5[0], sola, CAM + 15, sitting=True, head=(28, 0, 0), arm_l=(-5, 6), arm_r=(-5, 6), lean=10)
    a.pose(T5[1], head=(34, 4, 0), arm_l=(-3, 5), arm_r=(-3, 5), lean=14)

    # ---- T06 (327-430): con Velada: mira cómo se separa lo de impuestos, se da vuelta segura y festeja
    a.cut(T6[0], palm, CAM, head=(-10, 0, 55), arm_l=(-8, 10), arm_r=(-8, 10))
    a.pose(350, head=(-12, 4, 58), arm_l=(-6, 12), arm_r=(-6, 12))
    a.pose(372, head=(-14, -3, 50), arm_l=(-6, 12), arm_r=(-6, 12))
    a.pose(392, head=(4, 0, 0), arm_l=(10, 35), arm_r=(10, 35), lean=-2)
    a.pose(400, head=(10, 6, 0), arm_l=(150, 10), arm_r=(10, 35), lean=-4)   # nos señala: «era suyo»
    a.pose(412, head=(12, -6, 0), arm_l=(150, 12), arm_r=(10, 35), lean=-4)
    a.pose(422, head=(8, 4, 0), arm_l=(10, 160), arm_r=(10, 160), lean=-4)
    a.place(422, palm)
    a.place(426, (palm[0], palm[1], palm[2] + 0.008))
    a.place(430, palm)

    # ---- T04 (223-294): la carta en primer plano; el sello cae en GOLPE y estampa «+ MULTA»
    ca = e['carta']
    cx, cy, cz = ox + CARTA_REL[0], oy + CARTA_REL[1], oz + 0.0003
    rot = (0, 0, CARTA_ROT)
    _clave(ca, 1, OCULTO, constante=True)
    _clave(ca, T4[0] - 1, OCULTO, constante=True)
    _clave(ca, T4[0], (cx, cy, cz), rot)
    _clave(ca, GOLPE, (cx, cy, cz), rot)
    _clave(ca, GOLPE + 1, (cx, cy, cz + 0.0025), (0.012, -0.008, CARTA_ROT + 0.004))
    _clave(ca, GOLPE + 3, (cx, cy, cz), rot)
    _clave(ca, T4[1], (cx, cy, cz), rot, constante=True)
    _clave(ca, T4[1] + 1, OCULTO, constante=True)
    lx, ly = (SELLO_UV[0] - 0.5) * CARTA_W, (SELLO_UV[1] - 0.5) * CARTA_L
    c, s_ = math.cos(CARTA_ROT), math.sin(CARTA_ROT)
    sx, sy, sz = cx + lx * c - ly * s_, cy + lx * s_ + ly * c, cz + 0.0008
    yaw = CARTA_ROT + SELLO_GIRO
    se = e['sello']
    _clave(se, 1, OCULTO, constante=True)
    _clave(se, 255, OCULTO, constante=True)
    _clave(se, 256, (sx + 0.03, sy + 0.04, sz + 0.26), (0.22, -0.14, yaw + 0.25))
    _clave(se, 263, (sx + 0.004, sy + 0.006, sz + 0.075), (0.05, -0.03, yaw + 0.05))
    _clave(se, 267, (sx, sy, sz + 0.088), (0, 0, yaw))
    _clave(se, GOLPE, (sx, sy, sz), (0, 0, yaw))
    _clave(se, GOLPE + 7, (sx, sy, sz), (0, 0, yaw))
    _clave(se, GOLPE + 13, (sx, sy, sz + 0.06), (-0.04, 0.02, yaw - 0.03))
    _clave(se, GOLPE + 19, (sx - 0.01, sy + 0.03, sz + 0.27), (-0.15, 0.08, yaw - 0.12))
    _clave(se, GOLPE + 20, OCULTO, constante=True)
    for fc in se.animation_data.action.fcurves:          # caída que acelera hasta el golpe
        for kp in fc.keyframe_points:
            if abs(kp.co.x - 267) < 0.01:
                kp.interpolation = 'EXPO'; kp.easing = 'EASE_IN'
    for f, k in ((GOLPE, (1, 1, 1)), (GOLPE + 1, (1.035, 1.035, 0.90)), (GOLPE + 3, (0.99, 0.99, 1.02)), (GOLPE + 5, (1, 1, 1))):
        se.scale = k; se.keyframe_insert('scale', frame=f)

    # ---- T07 (431-540): sin corte; se calma, se da vuelta hacia la pantalla y la cámara pasa por encima
    a.pose(438, head=(0, 0, 0), arm_l=(-8, 12), arm_r=(-8, 12))
    a.place(442, palm, yaw=CAM)
    a.place(458, palm, yaw=172)
    a.pose(458, head=(-14, 0, 0), arm_l=(-6, 10), arm_r=(-6, 10), lean=-2)
    a.pose(490, head=(-18, 2, 0), arm_l=(-4, 9), arm_r=(-4, 9), lean=-3)
    a.pose(FRAMES, head=(-20, 0, 0), arm_l=(-4, 9), arm_r=(-4, 9), lean=-3)


def tomas(e):
    ox, oy, oz = e['origin']
    P = lambda x, y, z: (ox + x, oy + y, oz + z)
    return [
        dict(nombre='T01_cobra', desde=T1[0], hasta=T1[1], lente=32, f=5.6, foco='objetivo',
             claves=[(1, P(.025, -.560, .085), P(.030, .000, .095)),
                     (40, P(.025, -.440, .075), P(.030, -.020, .088)),
                     (T1[1], P(.025, -.360, .068), P(.030, -.040, .085))]),
        dict(nombre='T02_gasta', desde=T2[0], hasta=T2[1], lente=35, f=4.0, foco='objetivo',
             claves=[(T2[0], P(.200, -.300, .130), P(.040, .040, .050)),
                     (T2[1], P(.060, -.330, .130), P(-.050, .050, .050))]),
        dict(nombre='T03_carta', desde=T3[0], hasta=T3[1], lente=32, f=5.6, foco='objetivo',
             claves=[(T3[0], P(.025, -.420, .070), P(.030, -.040, .065)),
                     (T3[1], P(.025, -.360, .062), P(.030, -.050, .060))]),
        dict(nombre='T04_carta', desde=T4[0], hasta=T4[1], lente=50, f=4.0, foco='objetivo',
             claves=[(T4[0], P(.300, -.400, .075), P(.335, -.065, .000)),           # rasante, sobre el encabezado
                     (245, P(.340, -.420, .150), P(.358, -.158, .000)),             # baja al número
                     (262, P(.352, -.395, .215), P(.365, -.170, .000)),
                     (GOLPE, P(.354, -.390, .222), P(.366, -.172, .000)),
                     (GOLPE + 1, P(.357, -.387, .215), P(.367, -.170, .000)),       # sacudón del golpe
                     (GOLPE + 2, P(.351, -.392, .226), P(.365, -.173, .000)),
                     (GOLPE + 4, P(.356, -.389, .220), P(.366, -.171, .000)),
                     (GOLPE + 7, P(.354, -.388, .223), P(.366, -.172, .000)),
                     (T4[1], P(.356, -.368, .214), P(.366, -.172, .000))]),
        dict(nombre='T05_nadie', desde=T5[0], hasta=T5[1], lente=35, f=5.6, foco='objetivo',
             claves=[(T5[0], P(.180, -.400, .380), P(.020, -.060, .020)),
                     (T5[1], P(.230, -.520, .480), P(.020, -.060, .020))]),
        dict(nombre='T06_velada', desde=T6[0], hasta=T6[1], lente=32, f=5.6, foco='objetivo',
             claves=[(T6[0], P(.025, -.540, .085), P(.030, .000, .098)),
                     (T6[1], P(.025, -.380, .070), P(.030, -.035, .088))]),
        dict(nombre='T07_cierre', desde=T7[0], hasta=T7[1], lente=32, f=5.6, foco='objetivo',
             claves=[(T7[0], P(.025, -.380, .070), P(.030, -.035, .088)),           # mismo lugar que el final de T06
                     (472, P(.075, -.300, .120), P(.035, .100, .110)),
                     (T7[1], P(.000, -.060, .200), P(.000, .148, .117))]),          # de frente a la pantalla
    ]
