"""LA HISTORIA. Este es el único archivo de blender/ que cambia de un corto a otro.

Ejemplo mínimo (10 segundos, 3 tomas): alguien escribe un pedido en la laptop al atardecer, el muñeco salta sobre
Enter, se hace de noche, se prende la lámpara y el muñeco saluda. Sirve para probar que todo anda; para tu corto,
Claude Code reescribe las cuatro partes de abajo a partir de tu GUION-DE-TOMAS.md:

    escena()  qué hay en el cuadro          LUZ      la luz de toda la pieza, en una tabla
    animar()  qué hace el personaje         tomas()  las cámaras, una por toma
"""
from corto import anim, kb_layout as kb, laptop as lp, lighting, personaje, props, room
from corto.common import FRAMES

# ---------------------------------------------------------------- la luz (cuadro por cuadro, en una sola tabla)
LUZ = [
    dict(f=1,   el=11.0, az=0,  sun=5.0, col=lighting.GOLD,  sky=0.16),
    dict(f=120, el=8.0,  az=4,  sun=4.4, col=lighting.GOLD,  sky=0.14),
    dict(f=160, el=2.0,  az=14, sun=1.6, col=lighting.EMBER, sky=0.05, night=0.3, exp=1.0, scr=2.2, glow=0.2, kb=0.3),
    dict(f=176, el=0.3,  az=19, sun=0.3, col=lighting.EMBER, sky=0.02, night=0.7, moon=0.05, exp=1.8, scr=1.6, glow=0.25, kb=0.5),
    dict(f=180, el=0.0,  az=20, sun=0.0, col=lighting.EMBER, sky=0.0,  night=0.8, moon=0.1, lamp=0.8, exp=2.0, scr=1.4, glow=0.28, kb=0.6),
    dict(f=FRAMES, el=0.0, az=22, sun=0.0, col=lighting.EMBER, sky=0.0, night=1.0, moon=0.2, lamp=0.8, exp=2.4, scr=1.0, glow=0.28, kb=0.7),
]


# ---------------------------------------------------------------- la escena
def escena(tex_dir, frames_dir):
    """Arma el set y devuelve lo que después necesitan la animación, la luz y las cámaras."""
    rm = room.build()
    top = rm['desk_top']
    origin = (rm['desk_c'][0], rm['desk_c'][1] - 0.06, top)      # centro de la base de la laptop sobre la mesa
    lap = lp.build(origin, 0.0, tex_dir, frames_dir, FRAMES)
    lamp = props.lamp((origin[0] + 0.56, origin[1] + 0.22, top))
    props.mug((origin[0] + 0.30, origin[1] + 0.03, top))
    props.notebook((origin[0] - 0.33, origin[1] - 0.05, top), 0.18)
    stack_top = props.book_stack((origin[0] - 0.47, origin[1] + 0.24, top))
    props.vase_with_twigs((origin[0] - 0.47, origin[1] + 0.25, stack_top))
    props.plant((-1.18, 0.62, 0.0))
    props.poster((origin[0] + 0.02, rm['wall_y'] - 0.011, 1.52), tex_dir)
    props.shelf((origin[0] - 0.02, rm['wall_y'] - 0.10, 2.16))
    rig = personaje.build()
    return {'origin': origin, 'laptop': lap, 'lamp': lamp, 'rig': rig, 'actor_mat': rig['mat']}


# ---------------------------------------------------------------- la coreografía
def animar(e, typing_path):
    lap, (ox, oy, oz) = e['laptop'], e['origin']
    anim.type_text(lap, typing_path)                 # las teclas bajan con lo que se escribe en la pantalla
    a = anim.Actor(e['rig'])
    top = oz + lap['top_z']
    palm = (ox + 0.108, oy - 0.066, top)             # apoyamanos derecho
    ret = next(k for k in kb.keys() if k['id'] == 'return')
    enter = (ox + ret['x'], oy + lap['kb_y'] + ret['y'], lap['key_z'] + oz + lp.KEY_H)

    # tarde: mira la pantalla desde el apoyamanos
    a.full(1, palm, 180, head=(-10, 0, 0))
    a.pose(60, head=(-12, 4, 6))
    a.pose(120, head=(-10, -3, -8))
    a.pose(140, head=(-8, 0, 10))
    # salta sobre Enter, la tecla baja con su peso, y vuelve
    land = a.hop(150, palm, enter, height=0.055, air=10, yaw=180)
    lp.press(lap['keys']['return'], land, lap['key_z'], hold=7, depth=0.0015)
    a.place(land + 1, (enter[0], enter[1], enter[2] - 0.0015))
    a.place(land + 7, (enter[0], enter[1], enter[2] - 0.0015))
    back = a.hop(land + 9, enter, palm, height=0.04, air=9, yaw=180)
    # de noche: gira a cámara y saluda
    a.place(back + 12, palm, yaw=180)
    a.place(back + 22, palm, yaw=360)
    a.pose(back + 22)
    for i, f in enumerate(range(back + 28, FRAMES, 8)):
        a.pose(f, arm_l=(10, 150 if i % 2 else 120), head=(0, 5 if i % 2 else -3, 0))


# ---------------------------------------------------------------- las tomas
def tomas(e):
    ox, oy, oz = e['origin']
    kbz = oz + 0.0135                                # altura de las teclas
    return [
        dict(nombre='T01_general', desde=1, hasta=72, lente=32, f=4.0,
             claves=[(1, (ox + 0.12, -1.78, 1.36), (ox, oy + 0.2, 1.13)),
                     (72, (ox + 0.08, -1.42, 1.30), (ox, oy + 0.2, 1.11))],
             foco=(ox, oy, oz + 0.05)),
        # macro: f/9 para que se lean varias teclas (con f/2.2 queda todo borroso)
        dict(nombre='T02_teclas', desde=73, hasta=144, lente=75, f=9.0,
             claves=[(73, (ox - 0.170, oy - 0.075, kbz + 0.085), (ox - 0.030, oy + 0.040, kbz)),
                     (144, (ox - 0.130, oy - 0.085, kbz + 0.090), (ox + 0.000, oy + 0.035, kbz))],
             foco='objetivo'),
        dict(nombre='T03_enter', desde=145, hasta=FRAMES, lente=32, f=5.6,
             claves=[(145, (ox + 0.300, oy - 0.330, oz + 0.120), (ox + 0.060, oy + 0.010, oz + 0.075)),
                     (FRAMES, (ox + 0.270, oy - 0.360, oz + 0.130), (ox + 0.060, oy + 0.010, oz + 0.080))],
             foco='objetivo'),
    ]
