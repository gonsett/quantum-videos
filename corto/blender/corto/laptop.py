"""Laptop de aluminio con teclas individuales (para animar cada pulsación) y pantalla emisiva."""
import math
import os
import bpy
from . import kb_layout as kb
from .common import cylinder, empty, plane, principled, rounded_slab

W, D, H = 0.3126, 0.2212, 0.0118
KEY_H = 0.0022
KEY_TRAVEL = 0.0014
KB_Y = 0.0438           # centro del teclado respecto del centro de la base
PAD_Y = -0.0640         # centro del trackpad
PAD_W, PAD_D = 0.130, 0.081
LID_OPEN = math.radians(112)
SCREEN_W, SCREEN_H = 0.2980, 0.1927


def _key_material(tex_path):
    m = principled('Tecla', (0.02, 0.02, 0.022, 1), rough=0.36)
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N['Principled BSDF']
    val = N.new('ShaderNodeValue')
    val.name = 'Backlight'
    val.outputs[0].default_value = 0.0
    if tex_path and os.path.exists(tex_path):
        tex = N.new('ShaderNodeTexImage')
        tex.image = bpy.data.images.load(tex_path)
        tex.image.colorspace_settings.name = 'Non-Color'
        tex.extension = 'CLIP'
        mix = N.new('ShaderNodeMix')
        mix.data_type = 'RGBA'
        mix.inputs[6].default_value = (0.02, 0.02, 0.022, 1)
        mix.inputs[7].default_value = (0.85, 0.85, 0.85, 1)
        L.new(tex.outputs['Color'], mix.inputs[0])
        L.new(mix.outputs[2], b.inputs['Base Color'])
        mul = N.new('ShaderNodeMath')
        mul.operation = 'MULTIPLY'
        L.new(tex.outputs['Color'], mul.inputs[0])
        L.new(val.outputs[0], mul.inputs[1])
        b.inputs['Emission Color'].default_value = (1.0, 0.97, 0.92, 1)
        L.new(mul.outputs[0], b.inputs['Emission Strength'])
    return m


def _screen_material(frames_dir, n_frames):
    m = principled('Pantalla', (0.0, 0.0, 0.0, 1), rough=0.1)
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N['Principled BSDF']
    val = N.new('ShaderNodeValue')
    val.name = 'ScreenPower'
    val.outputs[0].default_value = 3.0
    first = os.path.join(frames_dir or '', 's_0001.jpg')
    if os.path.exists(first):
        tex = N.new('ShaderNodeTexImage')
        img = bpy.data.images.load(first)
        img.source = 'SEQUENCE'
        tex.image = img
        tex.image_user.frame_duration = n_frames
        tex.image_user.frame_start = 1
        tex.image_user.frame_offset = 0
        tex.image_user.use_auto_refresh = True
        tex.extension = 'EXTEND'
        L.new(tex.outputs['Color'], b.inputs['Emission Color'])
    else:
        b.inputs['Emission Color'].default_value = (0.05, 0.05, 0.05, 1)
    L.new(val.outputs[0], b.inputs['Emission Strength'])
    return m


def _uv_from_keyboard(obj, cx, cy):
    """UV planar: cada tecla toma su recorte de la textura de leyendas según su posición en el teclado."""
    me = obj.data
    uv = me.uv_layers.new(name='UVMap')
    for poly in me.polygons:
        for li in poly.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = ((cx + v.x + kb.WIDTH / 2) / kb.WIDTH, (cy + v.y + kb.DEPTH / 2) / kb.DEPTH)


def build(loc, rot_z, tex_dir, frames_dir, n_frames, col='Laptop'):
    root = empty('Laptop', loc, col=col)
    root.rotation_euler = (0, 0, rot_z)
    alu = principled('Aluminio', (0.80, 0.80, 0.815, 1), rough=0.34, metallic=1.0)
    black_glass = principled('VidrioNegro', (0.004, 0.004, 0.004, 1), rough=0.08)
    well = principled('Cuna', (0.008, 0.008, 0.009, 1), rough=0.6)
    pad = principled('Trackpad', (0.74, 0.74, 0.755, 1), rough=0.22, metallic=1.0)
    rounded_slab('L_base', W, D, H, 0.0115, mat=alu, bevel=0.0012, segments=3, col=col, parent=root)
    rounded_slab('L_cuna', kb.WIDTH + 0.0044, kb.DEPTH + 0.0044, 0.0004, 0.004, loc=(0, KB_Y, H - 0.0002), mat=well,
                 bevel=0, col=col, parent=root)
    rounded_slab('L_trackpad', PAD_W, PAD_D, 0.0004, 0.006, loc=(0, PAD_Y, H - 0.00025), mat=pad, bevel=0,
                 col=col, parent=root)
    key_mat = _key_material(os.path.join(tex_dir, 'keys.png'))
    keys = {}
    z0 = H + 0.0001
    for k in kb.keys():
        o = rounded_slab('K_' + k['id'], k['w'], k['d'], KEY_H, 0.0016, loc=(k['x'], KB_Y + k['y'], z0),
                         mat=key_mat, bevel=0.00025, segments=2, corner_seg=5, col=col, parent=root)
        _uv_from_keyboard(o, k['x'], k['y'])
        keys[k['id']] = o
    hinge_y = D / 2 - 0.0045
    cylinder('L_bisagra', 0.0046, 0.262, loc=(-0.131, hinge_y, H + 0.0004), mat=well, col=col,
             rot=(0, math.radians(90), 0), parent=root, seg=24)
    lid = empty('L_tapa', (0, hinge_y, H + 0.0022), parent=root, col=col)
    lid.rotation_euler = (-LID_OPEN, 0, 0)
    rounded_slab('L_tapa_m', W, D, 0.0040, 0.0115, loc=(0, -D / 2, 0), mat=alu, bevel=0.0010, segments=3,
                 col=col, parent=lid)
    rounded_slab('L_marco', W - 0.003, D - 0.003, 0.0004, 0.010, loc=(0, -D / 2, -0.0004), mat=black_glass,
                 bevel=0, col=col, parent=lid)
    screen_mat = _screen_material(frames_dir, n_frames)
    plane('L_pantalla', SCREEN_W, SCREEN_H, loc=(0, -D / 2 - 0.0008, -0.00048), rot=(math.pi, 0, 0),
          mat=screen_mat, col=col, parent=lid)
    rounded_slab('L_notch', 0.021, 0.0062, 0.0001, 0.0022, loc=(0, -D / 2 - 0.0008 - SCREEN_H / 2 + 0.0030, -0.00062),
                 mat=black_glass, bevel=0, col=col, parent=lid)
    sp = bpy.data.lights.new('LuzPantalla', 'AREA')
    sp.shape = 'RECTANGLE'
    sp.size, sp.size_y = SCREEN_W, SCREEN_H
    sp.color = (0.78, 0.88, 1.0)
    sp.energy = 0.0
    spo = bpy.data.objects.new('LuzPantalla', sp)
    spo.parent = lid
    spo.location = (0, -D / 2, -0.003)
    spo.visible_camera = False
    spo.visible_glossy = False
    bpy.data.collections[col].objects.link(spo)
    return {'root': root, 'lid': lid, 'keys': keys, 'spill': sp, 'key_z': z0, 'key_mat': key_mat, 'screen_mat': screen_mat,
            'top_z': H, 'pad_y': PAD_Y, 'kb_y': KB_Y}


def press(key_obj, frame, z0, hold=2, depth=KEY_TRAVEL):
    """Una pulsación: baja en 1 cuadro, sostiene y vuelve en 2."""
    x, y = key_obj.location.x, key_obj.location.y
    for f, z in ((frame - 1, z0), (frame, z0 - depth), (frame + hold, z0 - depth), (frame + hold + 2, z0)):
        key_obj.location = (x, y, z)
        key_obj.keyframe_insert('location', frame=f)
