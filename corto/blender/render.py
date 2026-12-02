"""Renderiza cuadros sueltos o rangos. Saltea los que ya existen y respeta un archivo de límites. Uso:
blender -b escena.blend --python blender/render.py -- --frames 40,300 --pct 25 --samples 64 --jpg --out ensayo/e_
blender -b escena.blend --python blender/render.py -- --range 1 96 --out final/f_"""
import argparse
import os
import sys
import time
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from corto import render_cfg  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--frames', default='')
    ap.add_argument('--range', nargs=2, type=int)
    ap.add_argument('--step', type=int, default=1)
    ap.add_argument('--pct', type=int, default=100)
    ap.add_argument('--samples', type=int, default=0)
    ap.add_argument('--jpg', action='store_true')
    ap.add_argument('--out', required=True)
    ap.add_argument('--limit-file', default='')
    ap.add_argument('--reverse', action='store_true')
    ap.add_argument('--gpu', default='auto', help='auto, OPTIX, CUDA, METAL o CPU')
    args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:])
    if not args.frames and not args.range:
        raise SystemExit('Falta --frames o --range')
    scene = bpy.context.scene
    names = [] if args.gpu == 'CPU' else render_cfg.gpu(args.gpu)
    scene.cycles.device = 'GPU' if names else 'CPU'
    if not names:
        scene.render.compositor_device = 'CPU'
    print('PLACA:', names or 'ninguna, se usa el procesador (lento: solo para cuadros de prueba)')
    scene.render.resolution_percentage = args.pct
    if args.samples:
        scene.cycles.samples = args.samples
    if args.jpg:
        scene.render.image_settings.file_format = 'JPEG'
        scene.render.image_settings.quality = 92
    frames = [int(x) for x in args.frames.split(',') if x] if args.frames else list(
        range(args.range[0], args.range[1] + 1, args.step))
    ext = '.jpg' if args.jpg else '.png'
    if args.reverse:
        frames = frames[::-1]
    for f in frames:
        if args.limit_file and os.path.exists(args.limit_file):
            lo, hi = [int(x) for x in open(args.limit_file).read().split()[:2]]
            if f < lo or f > hi:      # otra máquina tomó esos cuadros
                continue
        path = f'{args.out}{f:04d}{ext}'
        if os.path.exists(path) and os.path.getsize(path) > 0:
            continue
        t = time.time()
        scene.frame_set(f)
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        print(f'CUADRO {f} en {time.time() - t:.1f} s', flush=True)


main()
