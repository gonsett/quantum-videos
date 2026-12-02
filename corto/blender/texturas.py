"""Dibuja las leyendas del teclado y la lámina del cuadro de la pared (con el logo de la marca, si hay).
Corre con el Python del sistema, no con el de Blender (necesita Pillow: python3 -m pip install pillow).
Uso: python3 blender/texturas.py <carpeta_salida>      (lee la fuente y el logo de proyecto.json)"""
import os
import sys
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'corto'))
import config  # noqa: E402
import kb_layout as kb  # noqa: E402

PX = 20000  # píxeles por metro (20 por milímetro)


def keys_texture(font_path: str, out: str) -> None:
    w, h = round(kb.WIDTH * PX), round(kb.DEPTH * PX)
    img = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(img)
    big = ImageFont.truetype(font_path, 92)
    small = ImageFont.truetype(font_path, 40)
    tiny = ImageFont.truetype(font_path, 34)
    for k in kb.keys():
        cx = (k['x'] + kb.WIDTH / 2) * PX
        cy = (kb.DEPTH / 2 - k['y']) * PX
        lab = k['label']
        if not lab:
            continue
        if lab in ('<', '>', '^', 'v'):
            s = 20
            pts = {'<': [(cx + s, cy - s), (cx + s, cy + s), (cx - s, cy)], '>': [(cx - s, cy - s), (cx - s, cy + s), (cx + s, cy)],
                   '^': [(cx - s, cy + s * 0.7), (cx + s, cy + s * 0.7), (cx, cy - s * 0.9)],
                   'v': [(cx - s, cy - s * 0.7), (cx + s, cy - s * 0.7), (cx, cy + s * 0.9)]}[lab]
            d.polygon(pts, fill=235)
            continue
        if len(lab) == 1:
            d.text((cx, cy), lab, font=big, fill=235, anchor='mm')
        elif k['row'] == 'fn':
            d.text((cx, cy), lab, font=tiny, fill=215, anchor='mm')
        else:
            left = k['x'] < 0
            x = cx - k['w'] * PX / 2 + 46 if left else cx + k['w'] * PX / 2 - 46
            y = cy + k['d'] * PX / 2 - 50
            d.text((x, y), lab, font=small, fill=215, anchor='lm' if left else 'rm')
    img.save(out)


def poster(logo_path: str, fondo: str, out: str) -> None:
    w, h = 1500, 2100
    img = Image.new('RGB', (w, h), tuple(int(fondo[i:i + 2], 16) for i in (1, 3, 5)))
    if logo_path and os.path.exists(logo_path):
        logo = Image.open(logo_path).convert('RGBA')
        lw = int(w * 0.62)
        lh = int(logo.height * lw / logo.width)
        logo = logo.resize((lw, lh), Image.LANCZOS)
        img.paste(logo, ((w - lw) // 2, int(h * 0.44) - lh // 2), logo)
    img.save(out)


def fuente(cfg: dict) -> str:
    """La fuente de texto de la marca o, si no hay, una del sistema."""
    propia = cfg['marca'].get('fuente_texto') or ''
    candidatas = [os.path.join(cfg['_raiz'], propia)] if propia else []
    candidatas += ['/System/Library/Fonts/Helvetica.ttc', '/System/Library/Fonts/Supplemental/Arial.ttf',
                   '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', '/usr/share/fonts/dejavu/DejaVuSans.ttf',
                   'C:/Windows/Fonts/arial.ttf']
    for c in candidatas:
        if os.path.exists(c):
            return c
    raise SystemExit('No encontré una fuente para las teclas: poné una .ttf en marca/ y anotala en proyecto.json')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    cfg = config.load()
    out_dir = sys.argv[1]
    os.makedirs(out_dir, exist_ok=True)
    keys_texture(fuente(cfg), os.path.join(out_dir, 'keys.png'))
    logo = cfg['marca'].get('logo') or ''
    poster(os.path.join(cfg['_raiz'], logo) if logo else '', cfg['marca']['fondo_pantalla'], os.path.join(out_dir, 'poster.png'))
    print('texturas listas en', out_dir)
