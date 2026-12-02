"""Construye toda la escena por código y la guarda. Uso:
blender -b --python blender/build.py -- --tex DIR --frames DIR --typing screen/typing.json --out escena.blend
(--frames puede faltar: la pantalla queda gris hasta que existan los cuadros capturados)"""
import argparse
import os
import sys
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from corto import common, lighting, render_cfg, shots  # noqa: E402
import historia  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tex', default='')
    ap.add_argument('--frames', default='')
    ap.add_argument('--typing', required=True)
    ap.add_argument('--out', required=True)
    args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    # rutas absolutas: las imágenes (teclas, lámina, pantalla) quedan guardadas así dentro del .blend.
    # Por eso la escena se construye en la misma ruta donde se va a renderizar (en las máquinas, /work).
    tex = os.path.abspath(args.tex) if args.tex else ''
    frames = os.path.abspath(args.frames) if args.frames else ''
    if frames and not os.path.exists(os.path.join(frames, 's_0001.jpg')):
        print('AVISO: no hay cuadros de pantalla en', frames, '(la pantalla queda gris)')
    if not os.path.exists(args.typing):
        raise SystemExit(f'No existe {args.typing}: corré antes "node screen/gen-datos.mjs"')

    common.clear_scene()
    scene = bpy.context.scene
    e = historia.escena(tex, frames)
    historia.animar(e, args.typing)
    lighting.build(scene, historia.LUZ, lamp=e.get('lamp'), laptop=e.get('laptop'), actor_mat=e.get('actor_mat'))
    cams = shots.build(scene, historia.tomas(e))
    render_cfg.apply(scene)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args.out))
    print(f'ESCENA GUARDADA {args.out} · {len(cams)} tomas · {common.FRAMES} cuadros · '
          f"{common.CFG['ancho']}x{common.CFG['alto']}")


main()
