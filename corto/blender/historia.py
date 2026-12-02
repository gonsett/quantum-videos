"""Reel Velada «Cuánto es tuyo» (21 s, 504 cuadros, voz narradora en tercera persona).
3D: T01 cobra y festeja · T02 gasta saltando sobre el teclado · T03 seis meses después cae la carta ·
T05 nadie le avisó · T06 con Velada sabe cuánto es suyo. T04 (debía) y T07 (cierre) son placas 2D: no se renderizan."""
import math
import bpy
from corto import anim, kb_layout as kb, laptop as lp, lighting, personaje, props, room
from corto.common import FRAMES

NOCHE = dict(el=0.0, az=22, sun=0.0, col=lighting.EMBER, sky=0.0, night=1.0, moon=0.15, lamp=0.9, exp=2.2, scr=1.2, glow=0.3, kb=0.7)
LUZ = [dict(f=1, **NOCHE), dict(f=FRAMES, **NOCHE)]

# cuadros de cada toma (24 fps, atados a la voz)
T1, T2, T3, T4, T5, T6, T7 = (1, 94), (95, 156), (157, 222), (223, 294), (295, 326), (327, 430), (431, FRAMES)
LLEGA = 194   # «llegó» la carta
OCULTO = (0.0, 0.0, -10.0)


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
    return {'origin': origin, 'laptop': lap, 'lamp': lamp, 'rig': rig, 'actor_mat': rig['mat'], 'sobre': sobre()}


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
    a.cut(T7[0], palm, CAM)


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
        dict(nombre='T04_placa', desde=T4[0], hasta=T4[1], lente=32, f=5.6, foco='objetivo',
             claves=[(T4[0], P(.025, -.360, .062), P(.030, -.050, .060))]),
        dict(nombre='T05_nadie', desde=T5[0], hasta=T5[1], lente=35, f=5.6, foco='objetivo',
             claves=[(T5[0], P(.180, -.400, .380), P(.020, -.060, .020)),
                     (T5[1], P(.230, -.520, .480), P(.020, -.060, .020))]),
        dict(nombre='T06_velada', desde=T6[0], hasta=T6[1], lente=32, f=5.6, foco='objetivo',
             claves=[(T6[0], P(.025, -.540, .085), P(.030, .000, .098)),
                     (T6[1], P(.025, -.380, .070), P(.030, -.035, .088))]),
        dict(nombre='T07_cierre', desde=T7[0], hasta=T7[1], lente=32, f=5.6, foco='objetivo',
             claves=[(T7[0], P(.025, -.380, .070), P(.030, -.035, .088))]),
    ]
