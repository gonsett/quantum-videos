"""Render rápido con Eevee (sin placa de video dedicada). Uso: blender -b escena.blend --python blender/eevee.py -- 1,22 ensayo/v_ 50"""
import sys, time, bpy
fr, out, pct = sys.argv[sys.argv.index('--') + 1:][:3]
s = bpy.context.scene
s.render.engine = 'BLENDER_EEVEE_NEXT'
e = s.eevee
e.taa_render_samples = 32
e.use_shadows = True
e.use_raytracing = True
e.ray_tracing_method = 'SCREEN'
e.use_fast_gi = True
s.render.resolution_percentage = int(pct)
s.render.image_settings.file_format = 'JPEG'; s.render.image_settings.quality = 92
s.render.use_compositing = False
for f in [int(x) for x in fr.split(',')] if ',' in fr or fr.isdigit() else range(int(fr.split('-')[0]), int(fr.split('-')[1]) + 1):
    t = time.time(); s.frame_set(f); s.render.filepath = f'{out}{f:04d}.jpg'
    bpy.ops.render.render(write_still=True); print(f'CUADRO {f} en {time.time()-t:.1f} s', flush=True)
