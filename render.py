import sys, time, bpy
a = sys.argv[sys.argv.index('--') + 1:]; frames = [int(x) for x in a[0].split(',')]; out = a[1]
s = bpy.context.scene; s.cycles.device = 'CPU'
s.render.use_persistent_data = True; s.cycles.samples = 12; s.cycles.use_denoising = True; s.cycles.use_adaptive_sampling = True
s.render.resolution_percentage = 50; s.render.image_settings.file_format = 'PNG'
for f in frames:
    t = time.time(); s.frame_set(f); s.render.filepath = f'{out}{f:04d}.png'
    bpy.ops.render.render(write_still=True); print(f'CUADRO {f} en {time.time()-t:.1f} s', flush=True)
