"""Las tomas: una cámara por toma, con objetivo y foco animados, atadas a marcadores de la línea de tiempo.
La tabla de tomas la define historia.py. Cada toma es un dict:

    dict(nombre='T01_general', desde=1, hasta=96, lente=32, f=4.0,
         claves=[(1, (x, y, z), (mx, my, mz)), (96, (x, y, z), (mx, my, mz))],   # cuadro, posición, hacia dónde mira
         foco='objetivo')            # o un punto fijo (x, y, z)

Cenital: poner None en «hacia dónde mira» y sumar giro=(grados_inicio, grados_fin).
El lado largo del cuadro equivale siempre a 36 mm de sensor, en vertical y en horizontal."""
import math
import bpy
from . import config
from .common import CFG, FRAMES, empty, link


def build(scene, tomas, col='Camaras'):
    config.validar_tomas(tomas, FRAMES)
    vertical = CFG['formato'] == 'vertical'
    scene.timeline_markers.clear()
    cams = {}
    for t in tomas:
        name, f0, f1, keys = t['nombre'], t['desde'], t['hasta'], t['claves']
        cd = bpy.data.cameras.new(name)
        cd.lens = t['lente']
        if vertical:
            cd.sensor_fit = 'VERTICAL'
            cd.sensor_height = 36.0
        else:
            cd.sensor_fit = 'HORIZONTAL'
            cd.sensor_width = 36.0
        cd.clip_start = 0.01
        cd.clip_end = 60
        cd.dof.use_dof = True
        cd.dof.aperture_fstop = t['f']
        cd.dof.aperture_blades = 7
        cam = bpy.data.objects.new(name, cd)
        link(cam, col)
        tgt = empty(name + '_obj', col=col)
        if keys[0][2] is not None:
            con = cam.constraints.new('TRACK_TO')
            con.target = tgt
            con.track_axis = 'TRACK_NEGATIVE_Z'
            con.up_axis = 'UP_Y'
        else:
            g0, g1 = t.get('giro', (0, 0))
            cam.rotation_euler = (0, 0, math.radians(g0))
            cam.keyframe_insert('rotation_euler', frame=f0)
            cam.rotation_euler = (0, 0, math.radians(g1))
            cam.keyframe_insert('rotation_euler', frame=f1)
        for f, pos, look in keys:
            cam.location = pos
            cam.keyframe_insert('location', frame=f)
            if look is not None:
                tgt.location = look
                tgt.keyframe_insert('location', frame=f)
        focus = t.get('foco', 'objetivo')
        if focus == 'objetivo':
            if keys[0][2] is None:
                raise SystemExit(f'Toma {name}: una cenital necesita un punto de foco fijo')
            cd.dof.focus_object = tgt
        else:
            cd.dof.focus_object = empty(name + '_foco', focus, col=col)
        for ob in (cam, tgt):
            ad = ob.animation_data
            if ad and ad.action:
                for fc in ad.action.fcurves:
                    for kp in fc.keyframe_points:
                        kp.interpolation = 'SINE'
                        kp.easing = 'EASE_IN_OUT'
        mk = scene.timeline_markers.new(name, frame=f0)
        mk.camera = cam
        cams[name] = (cam, f0, f1)
    scene.camera = cams[tomas[0]['nombre']][0]
    return cams
