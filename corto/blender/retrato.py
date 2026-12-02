"""Retrato de control del personaje: una cámara propia frente al muñeco en el cuadro que se pida.
Uso: blender -b escena.blend --python blender/retrato.py -- CUADRO salida.jpg [distancia]"""
import os
import sys
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from corto import render_cfg  # noqa: E402

a = sys.argv[sys.argv.index('--') + 1:]
frame, out = int(a[0]), a[1]
dist = float(a[2]) if len(a) > 2 else 0.24
s = bpy.context.scene
s.frame_set(frame)
root = bpy.data.objects['P_root']
p = root.matrix_world.translation
cd = bpy.data.cameras.new('retrato')
cd.lens = 60
cd.dof.use_dof = False
cd.clip_start = 0.01
cam = bpy.data.objects.new('retrato', cd)
s.collection.objects.link(cam)
cam.location = (p.x + 0.07, p.y - dist, p.z + 0.075)
d = Vector((p.x, p.y, p.z + 0.055)) - cam.location
cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
s.timeline_markers.clear()
s.camera = cam
s.cycles.device = 'GPU' if render_cfg.gpu('auto') else 'CPU'
s.render.resolution_percentage = 50
s.cycles.samples = 128
s.render.image_settings.file_format = 'JPEG'
s.render.filepath = out
bpy.ops.render.render(write_still=True)
