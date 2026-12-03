import sys, bpy
a = sys.argv[sys.argv.index('--') + 1:]; f, i, n, out = int(a[0]), int(a[1]), int(a[2]), a[3]
s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = 64; s.cycles.use_denoising = True
s.render.resolution_percentage = 100; s.render.image_settings.file_format = 'PNG'; s.render.film_transparent = False
s.render.use_border = True; s.render.use_crop_to_border = False
m = 0.02  # solape para que el ruido limpio no deje costura
s.render.border_min_x, s.render.border_max_x = 0, 1
s.render.border_min_y = max(0, i / n - m); s.render.border_max_y = min(1, (i + 1) / n + m)
s.frame_set(f); s.render.filepath = out; bpy.ops.render.render(write_still=True); print('LISTO')
