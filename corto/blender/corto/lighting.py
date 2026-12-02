"""La luz cuenta la historia (por ejemplo tarde dorada -> noche -> amanecer). Todo sale de UNA tabla de claves
que define historia.py: se cambia un número ahí y cambia el corto entero."""
import math
import bpy
from mathutils import Vector
from .common import FRAMES, link

# Cada clave es un dict con f (cuadro) y lo que se quiera mover. Lo que falta toma estos valores:
# el=elevación del sol (grados), az=giro horizontal, sun=fuerza del sol, col=color del sol, sky=fuerza del cielo,
# night=ambiente azul nocturno, moon=luna, lamp=vatios de la lámpara, exp=exposición, scr=potencia de la pantalla,
# glow=brillo de las partes del personaje que emiten, kb=retroiluminación del teclado, dawn=tinte de amanecer
GOLD = (1.0, 0.70, 0.42)
EMBER = (1.0, 0.42, 0.20)
ROSE = (1.0, 0.60, 0.52)
MORN = (1.0, 0.86, 0.70)
DEFAULTS = dict(el=13.0, az=0, sun=5.0, col=GOLD, sky=0.16, night=0.0, moon=0.0, lamp=0.0, exp=0.0, scr=2.6,
                glow=0.0, kb=0.0, dawn=0.0)
NAMES = tuple(DEFAULTS)
KEYS = []
ZEN_N, ZEN_D = (0.006, 0.014, 0.045, 1.0), (0.06, 0.12, 0.34, 1.0)
HOR_N, HOR_D = (0.014, 0.034, 0.085, 1.0), (1.6, 0.55, 0.22, 1.0)
BASE_AZ = (0.80, 0.60)  # hacia dónde viaja la luz en planta: entra por la ventana izquierda y pega en la pared del fondo


def _dir(el_deg, az_deg):
    el, az = math.radians(el_deg), math.radians(az_deg)
    bx, by = BASE_AZ
    dx = bx * math.cos(az) - by * math.sin(az)
    dy = bx * math.sin(az) + by * math.cos(az)
    return Vector((dx * math.cos(el), dy * math.cos(el), -math.sin(el))).normalized()


def _interp(f, name):
    prev = KEYS[0]
    for k in KEYS:
        if k['f'] >= f:
            if k['f'] == prev['f']:
                return k[name]
            t = (f - prev['f']) / (k['f'] - prev['f'])
            a, b = prev[name], k[name]
            if isinstance(a, tuple):
                return tuple(a[i] + (b[i] - a[i]) * t for i in range(len(a)))
            return a + (b - a) * t
        prev = k
    return KEYS[-1][name]


def build(scene, keys, lamp=None, laptop=None, actor_mat=None, col='Luz', step=4):
    """keys = tabla de claves de historia.py. lamp, laptop y actor_mat son opcionales: si no están, se saltean."""
    if not keys:
        raise SystemExit('La tabla de luz está vacía')
    KEYS[:] = sorted(({**DEFAULTS, **k} for k in keys), key=lambda k: k['f'])
    world = bpy.data.worlds.new('Mundo')
    scene.world = world
    world.use_nodes = True
    N, L = world.node_tree.nodes, world.node_tree.links
    N.clear()
    sky = N.new('ShaderNodeTexSky')
    sky.sky_type = 'NISHITA'
    sky.sun_disc = False
    sky.air_density = 1.4
    sky.dust_density = 2.5
    sky.ozone_density = 2.0
    bg1 = N.new('ShaderNodeBackground')
    bg2 = N.new('ShaderNodeBackground')
    tc = N.new('ShaderNodeTexCoord')
    sep = N.new('ShaderNodeSeparateXYZ')
    L.new(tc.outputs['Generated'], sep.inputs[0])
    mr = N.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = -0.03
    mr.inputs['From Max'].default_value = 0.42
    mr.inputs['To Min'].default_value = 1.0
    mr.inputs['To Max'].default_value = 0.0
    L.new(sep.outputs['Z'], mr.inputs['Value'])
    pw = N.new('ShaderNodeMath')
    pw.operation = 'POWER'
    pw.inputs[1].default_value = 1.8
    L.new(mr.outputs['Result'], pw.inputs[0])
    grad = N.new('ShaderNodeMix')
    grad.data_type = 'RGBA'
    grad.name = 'Degrade'
    L.new(pw.outputs[0], grad.inputs[0])
    L.new(grad.outputs[2], bg2.inputs['Color'])
    add = N.new('ShaderNodeAddShader')
    out = N.new('ShaderNodeOutputWorld')
    L.new(sky.outputs['Color'], bg1.inputs['Color'])
    L.new(bg1.outputs[0], add.inputs[0])
    L.new(bg2.outputs[0], add.inputs[1])
    L.new(add.outputs[0], out.inputs['Surface'])

    sd = bpy.data.lights.new('Sol', 'SUN')
    sd.angle = math.radians(1.6)
    sun = bpy.data.objects.new('Sol', sd)
    sun.rotation_mode = 'QUATERNION'
    link(sun, col)
    md = bpy.data.lights.new('Luna', 'SUN')
    md.angle = math.radians(2.5)
    md.color = (0.50, 0.66, 1.0)
    moon = bpy.data.objects.new('Luna', md)
    moon.rotation_mode = 'QUATERNION'
    moon.rotation_quaternion = _dir(30, 8).to_track_quat('-Z', 'Y')
    link(moon, col)

    frames = sorted(set(list(range(1, FRAMES + 1, step)) + [k['f'] for k in KEYS if 1 <= k['f'] <= FRAMES] + [FRAMES]))
    for f in frames:
        v = {n: _interp(f, n) for n in NAMES}
        sun.rotation_quaternion = _dir(max(v['el'], 0.2), v['az']).to_track_quat('-Z', 'Y')
        sun.keyframe_insert('rotation_quaternion', frame=f)
        sd.energy = v['sun']
        sd.keyframe_insert('energy', frame=f)
        sd.color = v['col']
        sd.keyframe_insert('color', frame=f)
        sky.sun_elevation = math.radians(max(v['el'], 0.5))
        sky.keyframe_insert('sun_elevation', frame=f)
        bg1.inputs['Strength'].default_value = v['sky']
        bg1.inputs['Strength'].keyframe_insert('default_value', frame=f)
        bg2.inputs['Strength'].default_value = v['night']
        bg2.inputs['Strength'].keyframe_insert('default_value', frame=f)
        d = v['dawn']
        grad.inputs[6].default_value = tuple(a + (b - a) * d for a, b in zip(ZEN_N, ZEN_D))
        grad.inputs[6].keyframe_insert('default_value', frame=f)
        grad.inputs[7].default_value = tuple(a + (b - a) * d for a, b in zip(HOR_N, HOR_D))
        grad.inputs[7].keyframe_insert('default_value', frame=f)
        md.energy = v['moon']
        md.keyframe_insert('energy', frame=f)
        scene.view_settings.exposure = v['exp']
        scene.view_settings.keyframe_insert('exposure', frame=f)
        if lamp is not None:
            lamp['light'].energy = v['lamp']
            lamp['light'].keyframe_insert('energy', frame=f)
            lamp['glow'].outputs[0].default_value = v['lamp'] * 1.6
            lamp['glow'].outputs[0].keyframe_insert('default_value', frame=f)
        if laptop is not None:
            laptop['spill'].energy = 0.1 * v['night'] * (1.0 - v['dawn'])
            laptop['spill'].keyframe_insert('energy', frame=f)
            for mat, node, name in ((laptop['screen_mat'], 'ScreenPower', 'scr'), (laptop['key_mat'], 'Backlight', 'kb')):
                sock = mat.node_tree.nodes[node].outputs[0]
                sock.default_value = v[name]
                sock.keyframe_insert('default_value', frame=f)
        if actor_mat is not None:
            g = actor_mat.node_tree.nodes['Glow'].outputs[0]
            g.default_value = v['glow']
            g.keyframe_insert('default_value', frame=f)
    # el sol del cielo acompaña al sol real en planta
    sky.sun_rotation = math.atan2(-BASE_AZ[0], -BASE_AZ[1])
    return {'sun': sun, 'moon': moon, 'sky': sky}
