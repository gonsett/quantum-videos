"""Habitación: paredes del color de la marca, ventanal de hierro a la izquierda, piso de madera y escritorio."""
import bpy
from .common import CFG, box, plaster, principled, srgb, wood

X0, X1 = -1.9, 2.3        # pared izquierda (ventana) y derecha
Y0, Y1 = -3.8, 1.25       # pared de atrás de cámara y pared del escritorio
ZC = 2.7
WIN_Y0, WIN_Y1, WIN_Z0, WIN_Z1 = -1.35, 0.55, 0.85, 2.38
DESK_TOP = 0.75
DESK_C = (0.15, 0.86)
DESK_W, DESK_D = 1.6, 0.72
T = 0.15


def _floor_material():
    m = wood('Piso', srgb('#7A5638'), srgb('#9C7450'), grain=6.0, stretch=(12.0, 1.0, 1.0), rough=0.38, bump=0.05)
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N['Principled BSDF']
    tc = N.new('ShaderNodeTexCoord')
    brick = N.new('ShaderNodeTexBrick')
    brick.offset = 0.37
    brick.inputs['Scale'].default_value = 1.0
    brick.inputs['Mortar Size'].default_value = 0.004
    brick.inputs['Brick Width'].default_value = 1.35
    brick.inputs['Row Height'].default_value = 0.13
    brick.inputs['Color1'].default_value = (0.82, 0.82, 0.82, 1)
    brick.inputs['Color2'].default_value = (1.0, 1.0, 1.0, 1)
    brick.inputs['Mortar'].default_value = (0.25, 0.25, 0.25, 1)
    L.new(tc.outputs['Object'], brick.inputs['Vector'])
    src = b.inputs['Base Color'].links[0].from_socket
    mul = N.new('ShaderNodeMix')
    mul.data_type = 'RGBA'
    mul.blend_type = 'MULTIPLY'
    mul.inputs[0].default_value = 1.0
    L.new(src, mul.inputs[6])
    L.new(brick.outputs['Color'], mul.inputs[7])
    L.new(mul.outputs[2], b.inputs['Base Color'])
    return m


def build(col='Set'):
    wall = plaster('Pared', srgb(CFG['marca']['pared']))
    ceil = plaster('Techo', srgb('#EFEAE2'), bump=0.02)
    white = principled('Zocalo', srgb('#EDE8E0'), rough=0.5)
    iron = principled('Hierro', (0.012, 0.012, 0.013, 1), rough=0.45, metallic=0.9)
    desk_wood = wood('MaderaEscritorio', srgb('#6A4630'), srgb('#93653F'), grain=9.0, stretch=(1.0, 14.0, 1.0),
                     rough=0.36, bump=0.06)
    lx, ly, lz = X1 - X0, Y1 - Y0, ZC
    cx, cy = (X0 + X1) / 2, (Y0 + Y1) / 2
    box('Piso', (lx + 2 * T, ly + 2 * T, T), (cx, cy, -T / 2), _floor_material(), bevel=0, col=col)
    box('Techo', (lx + 2 * T, ly + 2 * T, T), (cx, cy, ZC + T / 2), ceil, bevel=0, col=col)
    box('ParedFondo', (lx + 2 * T, T, lz), (cx, Y1 + T / 2, lz / 2), wall, bevel=0, col=col)
    box('ParedCamara', (lx + 2 * T, T, lz), (cx, Y0 - T / 2, lz / 2), wall, bevel=0, col=col)
    box('ParedDer', (T, ly, lz), (X1 + T / 2, cy, lz / 2), wall, bevel=0, col=col)
    xl = X0 - T / 2
    box('ParedIzqBajo', (T, ly, WIN_Z0), (xl, cy, WIN_Z0 / 2), wall, bevel=0, col=col)
    box('ParedIzqAlto', (T, ly, ZC - WIN_Z1), (xl, cy, (ZC + WIN_Z1) / 2), wall, bevel=0, col=col)
    box('ParedIzqA', (T, WIN_Y0 - Y0, WIN_Z1 - WIN_Z0), (xl, (Y0 + WIN_Y0) / 2, (WIN_Z0 + WIN_Z1) / 2), wall, bevel=0,
        col=col)
    box('ParedIzqB', (T, Y1 - WIN_Y1, WIN_Z1 - WIN_Z0), (xl, (Y1 + WIN_Y1) / 2, (WIN_Z0 + WIN_Z1) / 2), wall, bevel=0,
        col=col)
    # ventanal: marco y parteluces de hierro (3 paños de ancho por 2 de alto)
    wy, wz = WIN_Y1 - WIN_Y0, WIN_Z1 - WIN_Z0
    wcy, wcz = (WIN_Y0 + WIN_Y1) / 2, (WIN_Z0 + WIN_Z1) / 2
    bar = 0.032
    for i in range(4):
        box(f'VentV{i}', (0.05, bar, wz), (xl + 0.02, WIN_Y0 + wy * i / 3, wcz), iron, bevel=0.002, col=col)
    for z in (WIN_Z0 + bar / 2, WIN_Z0 + wz * 0.62, WIN_Z1 - bar / 2):
        box(f'VentH{z:.2f}', (0.05, wy, bar), (xl + 0.02, wcy, z), iron, bevel=0.002, col=col)
    box('Alfeizar', (0.22, wy + 0.08, 0.03), (X0 + 0.03, wcy, WIN_Z0 - 0.015), white, bevel=0.004, col=col)
    box('ZocaloFondo', (lx, 0.015, 0.09), (cx, Y1 - 0.0075, 0.045), white, bevel=0.003, col=col)
    box('ZocaloIzq', (0.015, ly, 0.09), (X0 + 0.0075, cy, 0.045), white, bevel=0.003, col=col)
    box('ZocaloDer', (0.015, ly, 0.09), (X1 - 0.0075, cy, 0.045), white, bevel=0.003, col=col)
    # escritorio
    top_t = 0.036
    box('EscritorioTapa', (DESK_W, DESK_D, top_t), (DESK_C[0], DESK_C[1], DESK_TOP - top_t / 2), desk_wood,
        bevel=0.004, segments=4, col=col)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(f'Pata{sx}{sy}', (0.035, 0.035, DESK_TOP - top_t),
                (DESK_C[0] + sx * (DESK_W / 2 - 0.06), DESK_C[1] + sy * (DESK_D / 2 - 0.06), (DESK_TOP - top_t) / 2),
                iron, bevel=0.003, col=col)
        box(f'Travesano{sx}', (0.03, DESK_D - 0.12, 0.03),
            (DESK_C[0] + sx * (DESK_W / 2 - 0.06), DESK_C[1], DESK_TOP - top_t - 0.05), iron, bevel=0.003, col=col)
    box('TravesanoFondo', (DESK_W - 0.12, 0.03, 0.03), (DESK_C[0], DESK_C[1] + DESK_D / 2 - 0.06, DESK_TOP - top_t - 0.05),
        iron, bevel=0.003, col=col)
    return {'desk_top': DESK_TOP, 'desk_c': DESK_C, 'wall_y': Y1, 'win_x': X0}
