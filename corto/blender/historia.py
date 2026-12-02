"""Prueba Velada, 3 s: de noche, la muñequita salta sobre Enter, la pantalla muestra lo que es suyo y saluda."""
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
    return {'origin': origin, 'laptop': lap, 'lamp': lamp, 'rig': rig, 'actor_mat': rig['mat']}


def animar(e, typing_path):
    lap, (ox, oy, oz) = e['laptop'], e['origin']
    a = anim.Actor(e['rig'])
    top = oz + lap['top_z']
    palm = (ox + 0.108, oy - 0.066, top)
    ret = next(k for k in kb.keys() if k['id'] == 'return')
    enter = (ox + ret['x'], oy + lap['kb_y'] + ret['y'], lap['key_z'] + oz + lp.KEY_H)
    a.full(1, palm, 180, head=(-12, 0, 0))
    a.pose(6, head=(-14, 0, 4))
    land = a.hop(8, palm, enter, height=0.05, air=9, yaw=180)
    lp.press(lap['keys']['return'], land, lap['key_z'], hold=6, depth=0.0015)
    a.place(land + 1, (enter[0], enter[1], enter[2] - 0.0015))
    a.place(land + 6, (enter[0], enter[1], enter[2] - 0.0015))
    a.pose(land + 6, head=(8, 0, 0))
    back = a.hop(land + 8, enter, palm, height=0.035, air=8, yaw=180)
    a.place(back + 3, palm, yaw=180)
    a.place(back + 12, palm, yaw=360)
    a.pose(back + 12)
    for i, f in enumerate(range(back + 16, FRAMES + 1, 6)):
        a.pose(f, arm_l=(10, 150 if i % 2 else 120), head=(0, 5 if i % 2 else -3, 0))


def tomas(e):
    ox, oy, oz = e['origin']
    return [
        dict(nombre='T01_enter', desde=1, hasta=FRAMES, lente=40, f=4.0,
             claves=[(1, (ox + 0.330, oy - 0.380, oz + 0.150), (ox + 0.060, oy + 0.020, oz + 0.085)),
                     (FRAMES, (ox + 0.270, oy - 0.320, oz + 0.125), (ox + 0.060, oy + 0.010, oz + 0.075))],
             foco='objetivo'),
    ]
