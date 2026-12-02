"""Gancho Velada, 3 s: de noche la muñequita mira la pantalla contar hasta 4.820, gira a cámara y festeja con un salto."""
import math
import bpy
from corto import anim, kb_layout as kb, laptop as lp, lighting, personaje, props, room
from corto.common import FRAMES

NOCHE = dict(el=0.0, az=22, sun=0.0, col=lighting.EMBER, sky=0.0, night=1.0, moon=0.15, lamp=0.9, exp=2.2, scr=1.2, glow=0.3, kb=0.7)
LUZ = [dict(f=1, **NOCHE), dict(f=FRAMES, **NOCHE)]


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
    # luz de cara: suave y cálida, desde el lado de la cámara, para que se le vean ojos y sonrisa
    palm = (origin[0] + 0.108, origin[1] - 0.066, top + lap['top_z'] - top + 0.03)
    for nom, pos, w, col, size in (('Cara', (origin[0] + 0.05, origin[1] - 0.26, top + 0.15), 1.3, (1.0, 0.82, 0.66), 0.18),
                                   ('Borde', (origin[0] - 0.02, origin[1] + 0.05, top + 0.14), 0.9, (1.0, 0.45, 0.55), 0.10)):
        ld = bpy.data.lights.new(nom, 'AREA'); ld.energy = w; ld.color = col; ld.size = size
        ob = bpy.data.objects.new(nom, ld); bpy.context.scene.collection.objects.link(ob); ob.location = pos
        ob.visible_glossy = False  # que no se refleje como un cuadro blanco en la pantalla
        d = [palm[i] - pos[i] for i in range(3)]
        ob.rotation_euler = (math.atan2(math.hypot(d[0], d[1]), -d[2]), 0, math.atan2(d[1], d[0]) + math.pi / 2)
    return {'origin': origin, 'laptop': lap, 'lamp': lamp, 'rig': rig, 'actor_mat': rig['mat']}


def animar(e, typing_path):
    lap, (ox, oy, oz) = e['laptop'], e['origin']
    a = anim.Actor(e['rig'])
    top = oz + lap['top_z']
    palm = (ox + 0.108, oy - 0.066, top)
    CAM = -10  # de frente a cámara
    # 1-12: de frente, la cabeza girada mirando el número que sube
    a.full(1, palm, CAM, head=(-10, 0, 55), arm_l=(-8, 10), arm_r=(-8, 10))
    a.pose(10, head=(-12, 4, 60), arm_l=(-8, 12), arm_r=(-8, 12))
    # 14: se da vuelta hacia nosotras, sorprendida
    a.pose(14, head=(6, -4, 0), arm_l=(30, 40), arm_r=(30, 40), lean=-4)
    # 18-30: salto de festejo, cae justo cuando el número llega a 4.820
    land = a.hop(20, palm, palm, height=0.045, air=10, yaw=CAM, arms=165, settle=False)
    # festejo: brazos arriba, rebotes chicos y saludo
    for i, f in enumerate(range(land + 3, 73, 5)):
        up = i % 2
        a.pose(f, arm_l=(10, 160 if up else 140), arm_r=(10, 140 if up else 160), head=(8, 6 if up else -6, 0), lean=-3)
        a.place(f, (palm[0], palm[1], palm[2] + (0.006 if up else 0.0)))
    a.place(72, palm, yaw=CAM)


def tomas(e):
    ox, oy, oz = e['origin']
    return [
        dict(nombre='T01_gancho', desde=1, hasta=FRAMES, lente=42, f=5.6,
             claves=[(1, (ox + 0.040, oy - 0.530, oz + 0.160), (ox + 0.052, oy - 0.010, oz + 0.074)),
                     (FRAMES, (ox + 0.048, oy - 0.455, oz + 0.142), (ox + 0.058, oy - 0.030, oz + 0.070))],
             foco='objetivo'),
    ]
