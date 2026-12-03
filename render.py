import os, sys, time, bpy
a = sys.argv[sys.argv.index('--') + 1:]; frames = [int(x) for x in a[0].split(',')]; out = a[1]
pct, spp, fmt = int(os.environ.get('PCT', 50)), int(os.environ.get('SPP', 12)), os.environ.get('FMT', 'PNG')
s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'
s.render.use_persistent_data = True; s.cycles.samples = spp; s.cycles.use_denoising = True; s.cycles.use_adaptive_sampling = True
s.render.resolution_percentage = pct; s.render.image_settings.file_format = fmt
ext = 'jpg' if fmt == 'JPEG' else 'png'
for f in frames:
    t = time.time(); s.frame_set(f); s.render.filepath = f'{out}{f:04d}.{ext}'
    bpy.ops.render.render(write_still=True); print(f'CUADRO {f} en {time.time()-t:.1f} s', flush=True)
