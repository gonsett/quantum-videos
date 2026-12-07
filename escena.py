"""Cornisa · escena de la torre demo en su barrio (laguna, calles, vecinos, árboles).
Uso:  blender -b --python escena.py -- --assets assets --out render/ --cuadros 0,18 --pct 100 --muestras 96
      blender -b --python escena.py -- --assets assets --poligonos salida.json
Todo en metros, Z arriba, norte = +Y. La laguna está al norte."""
import bpy, bmesh, math, random, json, os, sys, time
from mathutils import Vector

A = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def arg(n, d=None):
    return A[A.index(n) + 1] if n in A else d
ASSETS = os.path.abspath(arg('--assets', 'assets'))
OUT = arg('--out', 'render/')
N = int(arg('--n', '72'))
CUADROS = [int(x) for x in arg('--cuadros', '0').split(',') if x != '']
PCT = int(arg('--pct', '100'))
MUESTRAS = int(arg('--muestras', '96'))
POLI = arg('--poligonos')
GUARDA = arg('--blend')
NOCHE = arg('--noche') or (json.load(open('params.json')).get('noche') if os.path.exists('params.json') else None)
PANO = arg('--pano')   # p. ej. 8A: panorámica 360 desde el estar de esa unidad
random.seed(7)

# ---------------------------------------------------------------- base
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
S.unit_settings.system = 'METRIC'
S.render.engine = 'CYCLES'
C = S.cycles
C.device = 'CPU'
C.samples = MUESTRAS
C.use_adaptive_sampling = True
C.adaptive_threshold = 0.02
C.use_denoising = True
try:
    C.denoiser = 'OPENIMAGEDENOISE'
except Exception:
    pass
C.max_bounces = 8; C.diffuse_bounces = 3; C.glossy_bounces = 4
C.transmission_bounces = 8; C.transparent_max_bounces = 16
C.caustics_reflective = False; C.caustics_refractive = False
C.sample_clamp_indirect = 6
S.render.resolution_x = 1920; S.render.resolution_y = 1080
S.render.resolution_percentage = PCT
S.render.use_persistent_data = True
S.render.image_settings.file_format = 'JPEG'
S.render.image_settings.quality = 93
S.view_settings.view_transform = 'AgX'
for look in ('AgX - Medium High Contrast', 'Medium High Contrast', 'None'):
    try:
        S.view_settings.look = look; break
    except Exception:
        pass
S.view_settings.exposure = 0.15

def T(*p):
    return os.path.join(ASSETS, *p)

# ---------------------------------------------------------------- cielo
W = bpy.data.worlds.new('cielo'); S.world = W; W.use_nodes = True
wn = W.node_tree.nodes; wl = W.node_tree.links; wn.clear()
tc = wn.new('ShaderNodeTexCoord'); mp = wn.new('ShaderNodeMapping'); env = wn.new('ShaderNodeTexEnvironment')
bg = wn.new('ShaderNodeBackground'); wo = wn.new('ShaderNodeOutputWorld')
env.image = bpy.data.images.load(T('cielo.exr'))
wl.new(tc.outputs['Generated'], mp.inputs['Vector']); wl.new(mp.outputs['Vector'], env.inputs['Vector'])
wl.new(env.outputs['Color'], bg.inputs['Color']); wl.new(bg.outputs['Background'], wo.inputs['Surface'])
bg.inputs['Strength'].default_value = 1.0
if NOCHE:
    # hora azul: degradé de cielo sin sol, horizonte apenas tibio y cénit azul profundo
    for l in list(wl):
        if l.to_node == bg: wl.remove(l)
    sx_ = wn.new('ShaderNodeSeparateXYZ'); rp = wn.new('ShaderNodeValToRGB')
    wl.new(tc.outputs['Generated'], sx_.inputs[0]); wl.new(sx_.outputs['Z'], rp.inputs['Fac'])
    e = rp.color_ramp.elements
    e[0].position = 0.0; e[0].color = (0.30, 0.16, 0.11, 1)
    e[1].position = 0.45; e[1].color = (0.010, 0.016, 0.045, 1)
    m_ = e.new(0.10); m_.color = (0.075, 0.075, 0.15, 1)
    wl.new(rp.outputs['Color'], bg.inputs['Color'])

# sol: buscar el pixel más brillante del HDRI y rotarlo para que venga del oeste-noroeste
try:
    import numpy as np
    im = env.image; w, h = im.size
    px = np.empty(w * h * 4, dtype=np.float32); im.pixels.foreach_get(px)
    lum = px.reshape(h, w, 4)[:, :, :3].sum(2)
    iy, ix = np.unravel_index(np.argmax(lum), lum.shape)
    u = (ix + .5) / w; v = (iy + .5) / h
    phi = (u - .5) * 2 * math.pi  # atan2(y,-x)
    a_img = math.atan2(math.sin(phi), -math.cos(phi))
    elev = (v - .5) * math.pi
    a_w = math.radians(158)   # sol desde el oeste-noroeste (tarde en Buenos Aires)
    mp.inputs['Rotation'].default_value[2] = a_img - a_w
    SOL = (a_w, elev)
    print('SOL elev', math.degrees(elev), flush=True)
except Exception as e:
    print('sin numpy', e); SOL = (math.radians(158), math.radians(20))

W.mist_settings.start = 140; W.mist_settings.depth = 1400; W.mist_settings.falloff = 'QUADRATIC'

# ---------------------------------------------------------------- materiales
MAT = {}
def nodos(m):
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new('ShaderNodeOutputMaterial'); return nt, o

def pbr(nombre, tex, escala=2.0, tinte=(1, 1, 1), rug=None, bump=0.25, metal=0.0, bump_dist=0.02, solo_relieve=False):
    m = bpy.data.materials.new(nombre); nt, o = nodos(m); N_ = nt.nodes; L = nt.links
    p = N_.new('ShaderNodeBsdfPrincipled'); L.new(p.outputs[0], o.inputs[0])
    tc = N_.new('ShaderNodeTexCoord'); mp = N_.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1 / escala,) * 3
    L.new(tc.outputs['Object'], mp.inputs['Vector'])
    def img(n, color=True):
        f = T('tex', tex, n + '.jpg')
        if not os.path.exists(f):
            return None
        t = N_.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f, check_existing=True)
        if not color:
            t.image.colorspace_settings.name = 'Non-Color'
        t.projection = 'BOX'; t.projection_blend = 0.3
        L.new(mp.outputs['Vector'], t.inputs['Vector']); return t
    # solo_relieve: de la textura se toma el relieve y la rugosidad; el color es liso (telas sin estampado)
    d = None if solo_relieve else img('diff')
    if d:
        mx = N_.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
        mx.inputs['Factor'].default_value = 1.0
        L.new(d.outputs['Color'], mx.inputs['A']); mx.inputs['B'].default_value = (*tinte, 1)
        L.new(mx.outputs['Result'], p.inputs['Base Color'])
    else:
        p.inputs['Base Color'].default_value = (*tinte, 1)
    r = img('rough', False)
    if rug is not None:
        p.inputs['Roughness'].default_value = rug
    elif r:
        L.new(r.outputs['Color'], p.inputs['Roughness'])
    hgt = img('disp', False) or img('ao', False)
    if hgt and bump > 0:
        b = N_.new('ShaderNodeBump'); b.inputs['Strength'].default_value = bump
        b.inputs['Distance'].default_value = bump_dist
        L.new(hgt.outputs['Color'], b.inputs['Height']); L.new(b.outputs['Normal'], p.inputs['Normal'])
    p.inputs['Metallic'].default_value = metal
    MAT[nombre] = m; return m

def liso(nombre, color, rug=0.5, metal=0.0, emis=None, fuerza=0.0, coat=0.0):
    m = bpy.data.materials.new(nombre); nt, o = nodos(m)
    p = nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(p.outputs[0], o.inputs[0])
    p.inputs['Base Color'].default_value = (*color, 1); p.inputs['Roughness'].default_value = rug
    p.inputs['Metallic'].default_value = metal
    p.inputs['Coat Weight'].default_value = coat
    if emis:
        p.inputs['Emission Color'].default_value = (*emis, 1); p.inputs['Emission Strength'].default_value = fuerza
    MAT[nombre] = m; return m

def vidrio(nombre, tinte=(0.78, 0.86, 0.86), refl=0.10, rug=0.0):
    m = bpy.data.materials.new(nombre); nt, o = nodos(m); N_ = nt.nodes; L = nt.links
    tr = N_.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (*tinte, 1)
    gl = N_.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = rug
    fr = N_.new('ShaderNodeFresnel'); fr.inputs['IOR'].default_value = 1.52
    mm = N_.new('ShaderNodeMath'); mm.operation = 'MULTIPLY_ADD'
    mm.inputs[1].default_value = 1 - refl; mm.inputs[2].default_value = refl
    L.new(fr.outputs[0], mm.inputs[0])
    mx = N_.new('ShaderNodeMixShader'); L.new(mm.outputs[0], mx.inputs[0])
    L.new(tr.outputs[0], mx.inputs[1]); L.new(gl.outputs[0], mx.inputs[2])
    lp = N_.new('ShaderNodeLightPath'); tr2 = N_.new('ShaderNodeBsdfTransparent')
    mx2 = N_.new('ShaderNodeMixShader'); L.new(lp.outputs['Is Shadow Ray'], mx2.inputs[0])
    L.new(mx.outputs[0], mx2.inputs[1]); L.new(tr2.outputs[0], mx2.inputs[2])
    L.new(mx2.outputs[0], o.inputs[0]); MAT[nombre] = m; return m

def agua():
    m = bpy.data.materials.new('agua'); nt, o = nodos(m); N_ = nt.nodes; L = nt.links
    p = N_.new('ShaderNodeBsdfPrincipled'); L.new(p.outputs[0], o.inputs[0])
    p.inputs['Base Color'].default_value = (0.012, 0.035, 0.04, 1)
    p.inputs['Roughness'].default_value = 0.035; p.inputs['IOR'].default_value = 1.33
    tc = N_.new('ShaderNodeTexCoord')
    n1 = N_.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 0.35; n1.inputs['Detail'].default_value = 6
    n2 = N_.new('ShaderNodeTexWave'); n2.inputs['Scale'].default_value = 0.08; n2.inputs['Distortion'].default_value = 6
    n2.inputs['Detail'].default_value = 4
    L.new(tc.outputs['Object'], n1.inputs['Vector']); L.new(tc.outputs['Object'], n2.inputs['Vector'])
    ad = N_.new('ShaderNodeMath'); ad.operation = 'ADD'
    L.new(n1.outputs['Fac'], ad.inputs[0]); L.new(n2.outputs['Fac'], ad.inputs[1])
    b = N_.new('ShaderNodeBump'); b.inputs['Strength'].default_value = 0.08; b.inputs['Distance'].default_value = 0.1
    L.new(ad.outputs[0], b.inputs['Height']); L.new(b.outputs['Normal'], p.inputs['Normal'])
    MAT['agua'] = m; return m

def pasto():
    m = pbr('pasto', 'leafy_grass', 2.6, (0.8, 0.95, 0.62), bump=0.4)
    nt = m.node_tree; N_ = nt.nodes; L = nt.links
    mx = [n for n in N_ if n.bl_idname == 'ShaderNodeMix'][0]
    tc = [n for n in N_ if n.bl_idname == 'ShaderNodeTexCoord'][0]
    no = N_.new('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 0.025; no.inputs['Detail'].default_value = 3
    L.new(tc.outputs['Object'], no.inputs['Vector'])
    cr = N_.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (0.34, 0.54, 0.2, 1)
    cr.color_ramp.elements[1].color = (0.66, 0.86, 0.38, 1)
    L.new(no.outputs['Fac'], cr.inputs['Fac']); L.new(cr.outputs['Color'], mx.inputs['B'])
    return m

pasto()
pbr('asfalto', 'asphalt_02', 3.0, (0.55, 0.55, 0.56), bump=0.2)
pbr('vereda', 'concrete_pavement', 2.0, (0.92, 0.9, 0.86), bump=0.2)
pbr('adoquin', 'rectangular_paving', 2.2, (0.82, 0.81, 0.79), bump=0.3)
pbr('revoque', 'white_plaster_02', 2.0, (0.93, 0.91, 0.87), bump=0.12)
pbr('revoque_calido', 'white_plaster_02', 2.0, (1.08, 1.0, 0.88), bump=0.12)
pbr('revoque_casa', 'white_plaster_02', 2.0, (1.22, 1.2, 1.15), bump=0.12)
pbr('piedra', 'white_sandstone_blocks_02', 2.4, (0.98, 0.94, 0.88), bump=0.35)
pbr('roble', 'white_oak_veneer', 1.4, (0.92, 0.82, 0.68), bump=0.05)
pbr('parquet', 'herringbone_parquet', 2.0, (0.9, 0.8, 0.68), rug=0.52, bump=0.05)
pbr('deck', 'wood_floor_deck', 2.0, (0.66, 0.58, 0.5), bump=0.2)
pbr('teja', 'grey_roof_tiles', 1.6, (0.36, 0.35, 0.35), rug=0.6, bump=0.5)
pbr('teja_roja', 'grey_roof_tiles', 1.6, (1.25, 0.62, 0.44), rug=0.6, bump=0.5)
pbr('teja_negra', 'grey_roof_tiles', 1.6, (0.2, 0.2, 0.21), rug=0.45, bump=0.5)
pbr('revoque_arena', 'white_plaster_02', 2.0, (1.1, 0.98, 0.82), bump=0.12)
pbr('seto', 'leafy_grass', 0.9, (0.32, 0.46, 0.24), rug=0.9, bump=0.9)
pbr('hormigon', 'smooth_concrete_floor', 2.5, (0.97, 0.96, 0.93), rug=0.42, bump=0.06)
pbr('porcelanato', 'large_grey_tiles', 2.4, (0.95, 0.93, 0.9), bump=0.05)
pbr('fachada_vecina', 'concrete_tile_facade', 3.0, (0.92, 0.9, 0.86), bump=0.15)
pbr('madera_vecina', 'exterior_wall_cladding', 2.0, (0.8, 0.68, 0.55), bump=0.2)
pbr('piedra_borde', 'stacked_stone_wall', 1.5, (0.8, 0.78, 0.74), bump=0.5)
pbr('cantero', 'brown_mud_leaves_01', 2.0, (0.6, 0.55, 0.5), bump=0.4)
pbr('lino', 'rough_linen', 0.8, (0.72, 0.62, 0.49), rug=0.9, bump=0.3, bump_dist=0.003, solo_relieve=True)
pbr('boucle', 'wool_boucle', 0.35, (0.84, 0.79, 0.71), rug=0.95, bump=0.6, bump_dist=0.004, solo_relieve=True)
pbr('lana_oscura', 'wool_boucle', 0.3, (0.3, 0.22, 0.17), rug=0.95, bump=0.6, bump_dist=0.004, solo_relieve=True)
liso('travertino', (0.80, 0.74, 0.65), 0.55)
vidrio('vidrio', (0.80, 0.87, 0.86), 0.025 if PANO else 0.11)   # adentro, el reflejo del cuarto tapaba la vista real
liso('vidrio_vecino', (0.035, 0.04, 0.045), 0.04)  # opaco: de afuera, de día, una ventana se lee oscura con el cielo reflejado
vidrio('baranda', (0.86, 0.92, 0.92), 0.06)
liso('aluminio', (0.12, 0.11, 0.10), 0.35, 0.8)
liso('bronce', (0.32, 0.24, 0.16), 0.3, 1.0)
liso('blanco', (0.58, 0.56, 0.52), 0.6)
liso('techo_int', (0.85, 0.84, 0.8), 0.7)
liso('luz', (1, 1, 1), 0.5, 0, (1.0, 0.72, 0.42), 28.0)
liso('luz_unidad', (1, 1, 1), 0.5, 0, (1.0, 0.70, 0.40), 40.0)
liso('techo_noche', (0.85, 0.84, 0.8), 0.7, 0, (1.0, 0.74, 0.46), 2.2)
liso('luz_suave', (1, 1, 1), 0.5, 0, (1.0, 0.78, 0.55), 4.0)
liso('cortina', (0.9, 0.87, 0.82), 0.9)
liso('pintura_vial', (0.95, 0.95, 0.92), 0.5)
liso('cordon', (0.75, 0.74, 0.72), 0.7)
liso('oscuro', (0.03, 0.03, 0.03), 0.6)
liso('pileta', (0.18, 0.52, 0.56), 0.04, coat=1.0)
agua()
# cortina translúcida
cm = MAT['cortina']; p = cm.node_tree.nodes['Principled BSDF']
p.inputs['Subsurface Weight'].default_value = 0.0
p.inputs['Transmission Weight'].default_value = 0.45

# ---------------------------------------------------------------- interiorismo: un estilo por unidad
pbr('nogal', 'american_walnut_veneer', 1.4, (0.95, 0.9, 0.85), bump=0.05)
pbr('roble_gris', 'grey_oak_veneer_01', 1.4, (1.0, 1.0, 1.0), bump=0.05)
pbr('roble_claro', 'oak_veneer_01', 1.4, (1.0, 0.95, 0.88), bump=0.05)
pbr('piso_nogal', 'american_walnut_veneer', 3.0, (0.72, 0.66, 0.6), rug=0.42, bump=0.05)
pbr('piso_gris', 'grey_oak_veneer_01', 3.0, (0.72, 0.68, 0.62), rug=0.5, bump=0.05)
pbr('microcemento', 'smooth_concrete_floor', 3.0, (1.08, 0.98, 0.86), rug=0.5, bump=0.04)
pbr('marmol', 'marble_01', 1.2, (1.0, 1.0, 1.0), rug=0.12, bump=0.0)
pbr('marmol_oscuro', 'marble_01', 1.2, (0.2, 0.19, 0.18), rug=0.1, bump=0.0)
pbr('piedra_gris', 'marble_01', 1.4, (0.42, 0.42, 0.43), rug=0.35, bump=0.0)
pbr('travertino_m', 'marble_01', 1.6, (0.95, 0.84, 0.7), rug=0.45, bump=0.0)
pbr('cuero', 'brown_leather', 0.6, (1.0, 1.0, 1.0), rug=0.45, bump=0.3, bump_dist=0.003)
pbr('terciopelo', 'velour_velvet', 0.5, (0.1, 0.16, 0.14), rug=0.75, bump=0.3, bump_dist=0.003, solo_relieve=True)
pbr('lino_blanco', 'rough_linen', 0.8, (0.86, 0.84, 0.8), rug=0.9, bump=0.3, bump_dist=0.003, solo_relieve=True)
pbr('lino_arena', 'rough_linen', 0.8, (0.72, 0.62, 0.5), rug=0.9, bump=0.3, bump_dist=0.003, solo_relieve=True)
pbr('lino_gris', 'rough_linen', 0.8, (0.42, 0.41, 0.39), rug=0.9, bump=0.3, bump_dist=0.003, solo_relieve=True)
pbr('lana_gris', 'wool_boucle', 0.3, (0.52, 0.5, 0.47), rug=0.95, bump=0.6, bump_dist=0.004, solo_relieve=True)
pbr('azulejo_blanco', 'long_white_tiles', 1.2, (1.0, 1.0, 1.0), rug=0.15, bump=0.2)
pbr('azulejo_arena', 'long_white_tiles', 1.2, (1.05, 0.95, 0.82), rug=0.2, bump=0.2)
pbr('azulejo_marmol', 'marble_tiles', 1.6, (0.9, 0.9, 0.9), rug=0.15, bump=0.1)
pbr('azulejo_gris', 'grey_tiles', 1.4, (1.0, 1.0, 1.0), rug=0.3, bump=0.2)
liso('pared_c', (0.86, 0.8, 0.71), 0.85)
pbr('piso_claro', 'oak_veneer_01', 3.0, (0.98, 0.9, 0.8), rug=0.45, bump=0.05)
liso('laca_blanca', (0.78, 0.77, 0.74), 0.35)
liso('laca_negra', (0.02, 0.02, 0.02), 0.35, coat=0.3)
liso('laca_salvia', (0.28, 0.33, 0.27), 0.45)
liso('laca_arena', (0.6, 0.52, 0.42), 0.45)
liso('acero', (0.62, 0.62, 0.6), 0.22, 1.0)
liso('negro_mate', (0.03, 0.03, 0.03), 0.45, 0.6)
liso('ceramica', (0.86, 0.86, 0.84), 0.08, coat=0.5)
liso('espejo', (0.92, 0.92, 0.92), 0.0, 1.0)
liso('terracota', (0.5, 0.22, 0.13), 0.8)
liso('pantalla', (0.012, 0.012, 0.014), 0.06)
liso('vitro', (0.015, 0.015, 0.016), 0.28, coat=0.25)
liso('colchon', (0.85, 0.84, 0.8), 0.9)
liso('pantalla_luz', (0.9, 0.85, 0.75), 0.8, 0, (1.0, 0.78, 0.52), 3.0)
liso('pared_a', (0.80, 0.78, 0.74), 0.85)
liso('pared_b', (0.50, 0.46, 0.41), 0.85)
liso('pared_d', (0.72, 0.71, 0.67), 0.85)
vidrio('vidrio_ducha', (0.9, 0.94, 0.93), 0.08)

def obra(nombre, c1, c2, c3, escala=1.2):
    """Cuadro abstracto: campos de color planos, como una pintura de autor."""
    m = bpy.data.materials.new(nombre); nt, o = nodos(m); N_ = nt.nodes; L = nt.links
    p = N_.new('ShaderNodeBsdfPrincipled'); L.new(p.outputs[0], o.inputs[0]); p.inputs['Roughness'].default_value = 0.85
    tc = N_.new('ShaderNodeTexCoord'); no = N_.new('ShaderNodeTexNoise')
    no.inputs['Scale'].default_value = escala; no.inputs['Detail'].default_value = 1.5
    no.inputs['Distortion'].default_value = 1.2
    L.new(tc.outputs['Object'], no.inputs['Vector'])
    cr = N_.new('ShaderNodeValToRGB'); r = cr.color_ramp; r.interpolation = 'CONSTANT'
    r.elements[0].position = 0.0; r.elements[0].color = (*c1, 1)
    r.elements[1].position = 0.48; r.elements[1].color = (*c2, 1)
    e = r.elements.new(0.6); e.color = (*c3, 1)
    L.new(no.outputs['Fac'], cr.inputs['Fac']); L.new(cr.outputs['Color'], p.inputs['Base Color'])
    MAT[nombre] = m; return m

obra('obra_a', (0.78, 0.74, 0.66), (0.42, 0.33, 0.24), (0.12, 0.11, 0.1))
obra('obra_b', (0.05, 0.05, 0.05), (0.35, 0.22, 0.12), (0.62, 0.58, 0.5))
obra('obra_c', (0.82, 0.74, 0.6), (0.55, 0.24, 0.13), (0.2, 0.26, 0.32))
obra('obra_d', (0.7, 0.69, 0.64), (0.25, 0.28, 0.22), (0.06, 0.06, 0.06))
liso('libro_a', (0.62, 0.55, 0.45), 0.7)
liso('libro_b', (0.16, 0.2, 0.22), 0.7)
liso('libro_c', (0.48, 0.2, 0.12), 0.7)

# ---------------------------------------------------------------- malla acumulada
class Malla:
    def __init__(s): s.v = []; s.f = []; s.m = []; s.mats = []
    def mi(s, nombre):
        if nombre not in s.mats: s.mats.append(nombre)
        return s.mats.index(nombre)
    def cara(s, pts, mat):
        b = len(s.v); s.v += [tuple(p) for p in pts]; s.f.append(tuple(range(b, b + len(pts)))); s.m.append(s.mi(mat))
    def caja(s, x0, x1, y0, y1, z0, z1, mat, tapas=True):
        P = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        b = len(s.v); s.v += P; i = s.mi(mat)
        F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        if not tapas: F = F[2:]
        for q in F: s.f.append(tuple(b + k for k in q)); s.m.append(i)
    def prisma(s, poly, z0, z1, mat, mat_lado=None):
        n = len(poly); b = len(s.v)
        s.v += [(x, y, z0) for x, y in poly] + [(x, y, z1) for x, y in poly]
        i = s.mi(mat); j = s.mi(mat_lado or mat)
        s.f.append(tuple(b + k for k in reversed(range(n)))); s.m.append(i)
        s.f.append(tuple(b + n + k for k in range(n))); s.m.append(i)
        for k in range(n):
            k2 = (k + 1) % n; s.f.append((b + k, b + k2, b + n + k2, b + n + k)); s.m.append(j)
    def cinta(s, loop, z0, z1, mat, cerrada=True):
        n = len(loop); b = len(s.v); i = s.mi(mat)
        s.v += [(x, y, z0) for x, y in loop] + [(x, y, z1) for x, y in loop]
        for k in range(n if cerrada else n - 1):
            k2 = (k + 1) % n; s.f.append((b + k, b + k2, b + n + k2, b + n + k)); s.m.append(i)
    def crear(s, nombre, bisel=0.0, solid=0.0):
        me = bpy.data.meshes.new(nombre); me.from_pydata(s.v, [], s.f)
        for k in s.mats: me.materials.append(MAT[k])
        me.polygons.foreach_set('material_index', s.m); me.update()
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(nombre, me); S.collection.objects.link(ob)
        if solid:
            md = ob.modifiers.new('s', 'SOLIDIFY'); md.thickness = solid; md.offset = 0
        if bisel:
            md = ob.modifiers.new('b', 'BEVEL'); md.width = bisel; md.segments = 2; md.limit_method = 'ANGLE'
            md.harden_normals = False
        return ob

def rrect(cx, cy, hx, hy, r, seg=10):
    pts = []
    for (sx, sy, a0) in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        ccx = cx + sx * (hx - r); ccy = cy + sy * (hy - r)
        for k in range(seg + 1):
            a = math.radians(a0 + 90 * k / seg); pts.append((ccx + r * math.cos(a), ccy + r * math.sin(a)))
    return pts

# ---------------------------------------------------------------- biblioteca de modelos (instancias)
LIB = bpy.data.collections.new('LIB'); S.collection.children.link(LIB)
MOD = {}
def modelo(mid):
    if mid in MOD: return MOD[mid]
    f = T('mod', mid, mid + '.gltf')
    if not os.path.exists(f): MOD[mid] = None; return None
    col = bpy.data.collections.new('M_' + mid); LIB.children.link(col)
    lc = bpy.context.view_layer.layer_collection.children['LIB'].children[col.name]
    bpy.context.view_layer.active_layer_collection = lc
    bpy.ops.import_scene.gltf(filepath=f)
    obs = list(col.all_objects)
    mn = Vector((1e9,) * 3); mx = Vector((-1e9,) * 3)
    for o in obs:
        if o.type == 'MESH':
            for c in o.bound_box:
                w = o.matrix_world @ Vector(c); mn = Vector(map(min, mn, w)); mx = Vector(map(max, mx, w))
    col.instance_offset = ((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z)
    MOD[mid] = (col, mx.z - mn.z, max(mx.x - mn.x, mx.y - mn.y), mx.x - mn.x, mx.y - mn.y); return MOD[mid]

def poner(mid, x, y, z=0.0, rot=None, alto=None, escala=1.0):
    d = modelo(mid)
    if not d: return None
    col, h, ancho = d[:3]
    e = bpy.data.objects.new(mid, None); e.instance_type = 'COLLECTION'; e.instance_collection = col
    e.location = (x, y, z); e.rotation_euler[2] = random.uniform(0, 6.283) if rot is None else rot
    k = (alto / h) if alto else escala; e.scale = (k, k, k)
    S.collection.objects.link(e); return e

MURO = 'techo_int' if PANO else 'revoque'

HUELLAS = []  # (nombre, x0, x1, y0, y1, grupo) en coordenadas locales de la unidad, para el control de choques

def huella(nombre, x, y, dx, dy, rot, grupo=None):
    c, s_ = abs(math.cos(rot)), abs(math.sin(rot))
    w, d = dx * c + dy * s_, dx * s_ + dy * c
    HUELLAS.append((nombre, x - w / 2, x + w / 2, y - d / 2, y + d / 2, grupo))

def control_choques(cam, muros):
    """Frena el render si dos muebles se tocan, si no queda paso o si algo pisa un tabique o la cámara.
    Muebles del mismo grupo (mesa y sus sillas, sofá y su mesa) pueden estar cerca pero nunca superponerse."""
    def sep(a, b):
        gx = max(a[1], b[1]) - min(a[2], b[2]); gy = max(a[3], b[3]) - min(a[4], b[4])
        return max(gx, gy) if (gx > 0 or gy > 0) else min(gx, gy)
    malos = []
    for i, a in enumerate(HUELLAS):
        for b in HUELLAS[i + 1:]:
            d = sep(a, b)
            minimo = 0.05 if (a[5] and a[5] == b[5]) else 0.6
            if d < minimo: malos.append(f'{a[0]} y {b[0]}: {d:.2f} m (mínimo {minimo})')
        for m in muros:
            d = sep(a, tuple(m) + (None,))
            if d < 0.03: malos.append(f'{a[0]} pisa {m[0]}: {d:.2f} m')
        cx, cy = cam
        d = math.hypot(max(a[1] - cx, 0, cx - a[2]), max(a[3] - cy, 0, cy - a[4]))
        if d < 0.3: malos.append(f'{a[0]} a {d:.2f} m de la cámara')
    for m in malos: print('CHOQUE', m)
    if malos:
        for h in HUELLAS: print('HUELLA', h[0], 'x %.2f-%.2f y %.2f-%.2f' % h[1:5])
    if malos: raise SystemExit('control de choques: ' + str(len(malos)) + ' problemas, no se renderiza')
    print('control de choques OK:', len(HUELLAS), 'muebles')

# generador de unidades completas (tabiques, ambientes y muebles por estilo)
_aqui = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else os.getcwd()
exec(open(os.path.join(_aqui, 'unidad.py'), encoding='utf-8').read())

def amueblar(sx, sy, z0, z1):
    """Estar comedor de la unidad de la panorámica, con muebles reales de Poly Haven."""
    HUELLAS.clear()
    def P(mid, x, y, z=None, rot=0.0, alto=None, escala=1.0, grupo=None, piso=True, k=1.0):
        # rot en coordenadas locales de la unidad; se espeja según el cuadrante
        r = rot if sx > 0 else math.pi - rot
        r = r if sy > 0 else -r
        e = poner(mid, sx * x, sy * y, z0 if z is None else z, r, alto, escala)
        d = MOD.get(mid)
        if e and d and piso and z is None:
            huella(mid, x, y, d[3] * e.scale[0] * k, d[4] * e.scale[0] * k, rot, grupo)  # k<1: plantas, cuenta la maceta y no el follaje
        return e
    # tabiques del estar: dormitorios al costado, suite y pasillo atrás
    inter.caja(*sorted((sx * 7.88, sx * 8.0)), *sorted((sy * 5.4, sy * (GY - 0.1))), z0, z1, MURO)
    inter.caja(*sorted((sx * 4.5, sx * (GX - 0.1))), *sorted((sy * 5.28, sy * 5.4)), z0, z1, MURO)
    inter.caja(*sorted((sx * 7.88, sx * 8.0)), *sorted((sy * 5.4, sy * 6.6)), z0, z0 + 0.0, 'revoque')
    # zócalo de roble
    inter.caja(*sorted((sx * 8.0, sx * 8.03)), *sorted((sy * 5.4, sy * (GY - 0.1))), z0, z0 + 0.08, 'roble')
    inter.caja(*sorted((sx * 8.0, sx * (GX - 0.1))), *sorted((sy * 5.4, sy * 5.43)), z0, z0 + 0.08, 'roble')
    # living hacia la esquina vidriada
    # sofá de bouclé tapizado: cada pieza es un volumen con cantos redondeados y sombreado suave,
    # almohadones separados por su costura, zócalo de bronce retirado y almohadones sueltos de lino
    def B(x0, x1, y0, y1, za, zb, mat):
        a, b = sorted((sx * x0, sx * x1)); c, d = sorted((sy * y0, sy * y1))
        inter.caja(a, b, c, d, z0 + za, z0 + zb, mat)
    def blando(x0, x1, y0, y1, za, zb, mat, r, giro=0.0, incl=0.0):
        cx, cy = sx * (x0 + x1) / 2, sy * (y0 + y1) / 2
        hx, hy, hz = abs(x1 - x0) / 2, abs(y1 - y0) / 2, (zb - za) / 2
        m = Malla(); m.caja(-hx, hx, -hy, hy, -hz, hz, mat)
        ob = m.crear('tapizado', bisel=r)
        md = ob.modifiers['b']; md.segments = 6; md.limit_method = 'NONE'; md.profile = 0.62
        for p in ob.data.polygons: p.use_smooth = True
        ob.location = (cx, cy, z0 + za + hz)
        ob.rotation_euler = (sy * incl, 0.0, (giro if sx * sy > 0 else -giro))
        return ob
    B(11.06, 13.34, 6.11, 6.89, 0.0, 0.1, 'bronce'); HUELLAS.append(('sofá', 11.0, 13.4, 6.05, 6.95, 'living'))
    blando(11.0, 13.4, 6.05, 6.95, 0.1, 0.26, 'boucle', 0.05)                         # bastidor
    for k in range(3):                                                                   # tres almohadones de asiento
        x0 = 11.22 + k * 0.653
        blando(x0 + 0.006, x0 + 0.647, 6.36, 6.93, 0.26, 0.43, 'boucle', 0.07)
    blando(11.0, 13.4, 6.05, 6.3, 0.26, 0.74, 'boucle', 0.07)                          # respaldo
    for k in range(3):                                                                   # almohadones de respaldo, apenas reclinados
        x0 = 11.22 + k * 0.653
        blando(x0 + 0.008, x0 + 0.645, 6.3, 6.5, 0.43, 0.8, 'boucle', 0.08, incl=0.1)
    blando(11.0, 11.22, 6.05, 6.95, 0.26, 0.6, 'boucle', 0.08)                         # brazos
    blando(13.18, 13.4, 6.05, 6.95, 0.26, 0.6, 'boucle', 0.08)
    blando(11.3, 11.74, 6.5, 6.64, 0.44, 0.86, 'lino', 0.1, giro=0.12, incl=0.2)       # almohadones sueltos
    blando(12.82, 13.2, 6.5, 6.63, 0.44, 0.8, 'lana_oscura', 0.09, giro=-0.18, incl=0.22)
    # mesa ratona redonda: tapa de roble sobre tambor de bronce oscuro
    cx, cy = sx * 12.2, sy * 7.8
    def circ(r, n=72): return [(cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
    mm = Malla()
    mm.prisma(circ(0.36), z0, z0 + 0.3, 'bronce')
    mm.prisma(circ(0.5), z0 + 0.3, z0 + 0.36, 'roble')
    ob = mm.crear('mesa ratona', bisel=0.008)
    for p in ob.data.polygons: p.use_smooth = p.area < 0.05
    HUELLAS.append(('mesa ratona', 11.7, 12.7, 7.3, 8.3, 'living'))
    P('ceramic_vase_03', 12.05, 7.72, z=z0 + 0.36, alto=0.34, piso=False)
    P('modern_arm_chair_01', 12.2, 9.15, rot=math.pi, grupo='living')
    P('mid_century_lounge_chair', 14.0, 9.4, rot=math.pi * 0.75, grupo='living')
    P('side_table_01', 10.65, 6.5, grupo='living')
    P('pachira_aquatica_01', 14.3, 5.95, alto=2.1, grupo='living', k=0.15)
    P('potted_plant_02', 14.45, 10.5, alto=1.3, grupo='living', k=0.4)
    # comedor junto al tabique
    # mesa de roble macizo a medida, patas de bronce oscuro
    xa, xb = sorted((sx * 8.95, sx * 9.85)); ya, yb = sorted((sy * 8.6, sy * 10.6))
    inter.caja(xa, xb, ya, yb, z0 + 0.71, z0 + 0.755, 'roble')
    HUELLAS.append(('mesa comedor', 8.95, 9.85, 8.6, 10.6, 'comedor'))
    for (lx, ly) in ((8.98, 8.63), (9.76, 8.63), (8.98, 10.51), (9.76, 10.51)):
        qa, qb = sorted((sx * lx, sx * (lx + 0.06))); ra, rb = sorted((sy * ly, sy * (ly + 0.06)))
        inter.caja(qa, qb, ra, rb, z0, z0 + 0.71, 'bronce')
    for (x, y, r) in ((8.5, 9.1, -math.pi / 2), (8.5, 10.1, -math.pi / 2), (10.3, 9.1, math.pi / 2), (10.3, 10.1, math.pi / 2)):
        P('dining_chair_02', x, y, rot=r, grupo='comedor')
    P('modern_ceiling_lamp_01', 9.4, 9.6, z=z1 - 0.7, alto=0.7, piso=False)
    P('modern_wooden_cabinet', 8.35, 6.75, rot=math.pi / 2, grupo='aparador')
    # balcón
    P('outdoor_table_chair_set_01', 11.5, GY + 1.1, z=zp(PF), rot=0.0)
    for k in range(3):
        P('planter_box_01', GX + 1.4, 2.5 + k * 2.6, z=zp(PF), rot=math.pi / 2)
    # nada se toca, queda paso y nada pisa tabiques, vidrio ni la cámara: si falla, no se renderiza
    control_choques((11.2, 8.3), [('tabique dormitorios', 7.88, 8.0, 5.4, GY - 0.1), ('tabique suite', 4.5, GX - 0.1, 5.28, 5.4),
                                  ('vidrio lateral', GX, GX + 0.2, 0.0, GY), ('vidrio frente', 0.0, GX, GY, GY + 0.2)])
    # luz cálida suave de cielorraso para equilibrar con el exterior
    ld = bpy.data.lights.new('estar', 'AREA'); ld.shape = 'RECTANGLE'; ld.size = 5.5; ld.size_y = 4.0
    ld.energy = 320; ld.color = (1.0, 0.93, 0.84)
    lo = bpy.data.objects.new('estar', ld); lo.location = (sx * 11.5, sy * 8.2, z1 - 0.05); S.collection.objects.link(lo)

PUNI = PANO.split(':')[0] if PANO else ''
PAMB = (PANO.split(':')[1].split(',') if ':' in PANO else ['estar']) if PANO else []
PF = int(PUNI[:-1]) if PANO else 0
PU = PUNI[-1] if PANO else ''

ARBOLES = ['island_tree_01', 'island_tree_02', 'island_tree_03', 'jacaranda_tree', 'tree_small_02']
def arbol(x, y, alto=None, cual=None):
    m = cual or random.choice(ARBOLES)
    return poner(m, x, y, 0, None, alto or random.uniform(7, 12))

# ---------------------------------------------------------------- la torre
GX, GY = 15.0, 11.0          # línea de vidrio
SX, SY = 17.2, 13.2          # borde de losa (balcón corrido)
RAD = 2.6
PB = 5.0; H = 3.2; PISOS = 10
def zp(f): return PB + (f - 1) * H     # nivel de piso terminado del piso f (1..10); f=11 es la azotea
LOSA = 0.34
UNIDADES = {'A': (1, 1), 'B': (-1, 1), 'C': (-1, -1), 'D': (1, -1)}   # signo x, signo y

t = Malla(); vd = Malla(); bar = Malla(); mo = Malla(); inter = Malla(); luces = Malla(); cort = Malla()
# losas con borde redondeado, cielorraso de roble y piso
for f in range(1, PISOS + 2):
    z = zp(f)
    grueso = LOSA if f <= PISOS else 0.9
    t.prisma(rrect(0, 0, SX, SY, RAD), z - grueso, z, 'porcelanato' if f <= PISOS else 'hormigon', 'hormigon')
    t.prisma(rrect(0, 0, SX - 0.06, SY - 0.06, RAD - 0.06), z - grueso - 0.025, z - grueso, 'techo_int' if PANO and f == PF + 1 else 'roble')
    if f <= PISOS:
        inter.caja(-GX + 0.05, GX - 0.05, -GY + 0.05, GY - 0.05, z, z + 0.012, 'parquet')
# baranda de vidrio con pasamanos
for f in range(1, PISOS + 2):
    z = zp(f); loop = rrect(0, 0, SX - 0.12, SY - 0.12, RAD - 0.12, 14)
    bar.cinta(loop, z + 0.06, z + 1.08, 'baranda')
    mo.cinta(loop, z + 1.08, z + 1.13, 'aluminio')
    mo.cinta(loop, z, z + 0.06, 'aluminio')
# muro cortina por piso con parantes cada 1,5 m
for f in range(1, PISOS + 1):
    z0 = zp(f) + 0.012; z1 = zp(f + 1) - LOSA - 0.025
    vd.cinta([(GX, -GY), (GX, GY), (-GX, GY), (-GX, -GY)], z0, z1, 'vidrio')
    for lado in range(4):
        L_ = GX if lado < 2 else GY; n = int(round(2 * (GY if lado < 2 else GX) / 1.5))
        for k in range(n + 1):
            u = -(GY if lado < 2 else GX) + k * 2 * (GY if lado < 2 else GX) / n
            if lado == 0: mo.caja(GX - 0.04, GX + 0.08, u - 0.03, u + 0.03, z0, z1, 'aluminio')
            if lado == 1: mo.caja(-GX - 0.08, -GX + 0.04, u - 0.03, u + 0.03, z0, z1, 'aluminio')
            if lado == 2: mo.caja(u - 0.03, u + 0.03, GY - 0.04, GY + 0.08, z0, z1, 'aluminio')
            if lado == 3: mo.caja(u - 0.03, u + 0.03, -GY - 0.08, -GY + 0.04, z0, z1, 'aluminio')
    mo.cinta([(GX + 0.08, -GY - 0.08), (GX + 0.08, GY + 0.08), (-GX - 0.08, GY + 0.08), (-GX - 0.08, -GY - 0.08)], z0, z0 + 0.09, 'aluminio')
    # interior: núcleo, tabiques entre unidades, cielorraso con luces
    inter.caja(-4, 4, -4, 4, z0, z1, MURO)
    inter.caja(-0.12, 0.12, 4, GY - 0.04, z0, z1, MURO); inter.caja(-0.12, 0.12, -GY + 0.04, -4, z0, z1, MURO)
    inter.caja(4, GX - 0.04, -0.12, 0.12, z0, z1, MURO); inter.caja(-GX + 0.04, -4, -0.12, 0.12, z0, z1, MURO)
    # el último piso tiene encima la losa gruesa de la azotea (0,9 m): bajar el cielorraso para que no quede adentro
    zc = min(z1, zp(PISOS + 1) - 0.9 - 0.02) if f == PISOS else z1
    inter.caja(-GX + 0.1, GX - 0.1, -GY + 0.1, GY - 0.1, zc - 0.01, zc, 'techo_noche' if NOCHE else 'techo_int')
    for u, (sx, sy) in UNIDADES.items():
        if PANO and f == PF and u == PU:
            unidad_completa(f, u, sx, sy, z0, z1); continue
        prendida = random.random() < 0.55
        if NOCHE: prendida = True
        for k in range(6):
            lx = sx * random.uniform(2.0, GX - 1.2); ly = sy * random.uniform(1.5, GY - 1.0)
            if abs(lx) < 5 and abs(ly) < 4: continue
            if prendida:
                luces.prisma(rrect(lx, ly, 0.09, 0.09, 0.08, 4), zc - 0.02, zc - 0.012, 'luz_unidad' if NOCHE else 'luz')
        # cortinas en algunos paños
        for lado in ('x', 'y'):
            if random.random() < 0.45:
                ancho = random.uniform(1.4, 4.5)
                if lado == 'x':
                    c = sy * random.uniform(1.5 + ancho / 2, GY - ancho / 2 - 0.3); x = sx * (GX - 0.35)
                    cort.caja(x - 0.02, x + 0.02, c - ancho / 2, c + ancho / 2, z0 + 0.05, z1 - 0.05, 'cortina')
                else:
                    c = sx * random.uniform(1.5 + ancho / 2, GX - ancho / 2 - 0.3); y = sy * (GY - 0.35)
                    cort.caja(c - ancho / 2, c + ancho / 2, y - 0.02, y + 0.02, z0 + 0.05, z1 - 0.05, 'cortina')
        # muebles reales en algunas unidades, mirando a la ventana
        if random.random() < 0.6:
            mx_ = sx * random.uniform(5, 11); my_ = sy * (GY - 2.6)
            poner(random.choice(['sofa_03', 'sofa_02']), mx_, my_, z0, math.pi if sy > 0 else 0, escala=1)
            poner(random.choice(['potted_plant_01', 'potted_plant_02', 'pachira_aquatica_01']), sx * (GX - 0.9), sy * (GY - 0.9), z0, None, None, 1)
        if random.random() < 0.45:
            poner('dining_table', sx * (GX - 3.2), sy * random.uniform(2.5, 6), z0, math.pi / 2)
        if random.random() < 0.35:
            poner('outdoor_table_chair_set_01', sx * random.uniform(4, 12), sy * (GY + 1.0), zp(f), None)
        if random.random() < 0.5:
            poner(random.choice(['potted_plant_04', 'planter_box_01']), sx * (GX + 1.4), sy * random.uniform(2, GY), zp(f), None)
# aletas de piedra que separan las unidades, de PB a la azotea
for (x0, x1, y0, y1) in ((-0.45, 0.45, GY, SY + 0.25), (-0.45, 0.45, -SY - 0.25, -GY), (GX, SX + 0.25, -0.45, 0.45), (-SX - 0.25, -GX, -0.45, 0.45)):
    t.caja(x0, x1, y0, y1, 0.0, zp(11) + 0.6, 'piedra')
# planta baja: hall de doble altura retirado, columnas de piedra
vd.cinta([(GX - 1.2, -GY + 1.2), (GX - 1.2, GY - 1.2), (-GX + 1.2, GY - 1.2), (-GX + 1.2, -GY + 1.2)], 0.15, PB - LOSA - 0.03, 'vidrio')
for (x, y) in ((GX - 1.2, GY - 1.2), (-GX + 1.2, GY - 1.2), (-GX + 1.2, -GY + 1.2), (GX - 1.2, -GY + 1.2)):
    t.caja(x - 0.5, x + 0.5, y - 0.5, y + 0.5, 0, PB - LOSA, 'piedra')
inter.caja(-GX + 1.3, GX - 1.3, -GY + 1.3, GY - 1.3, 0.0, 0.16, 'porcelanato')
inter.caja(-4, 4, -4, 4, 0.16, PB - LOSA, 'roble')
inter.caja(-3, 3, 4.6, 5.6, 0.16, 1.1, 'piedra')
for k in range(10):
    luces.prisma(rrect(-10 + k * 2.2, 7.5, 0.12, 0.12, 0.1, 4), PB - LOSA - 0.05, PB - LOSA - 0.04, 'luz')
    luces.prisma(rrect(-10 + k * 2.2, -7.5, 0.12, 0.12, 0.1, 4), PB - LOSA - 0.05, PB - LOSA - 0.04, 'luz')
# azotea: pileta, solárium, pérgola y quincho vidriado
zr = zp(11)
t.caja(-14, 2, 2.0, 7.6, zr, zr + 0.25, 'piedra')
t.caja(-13.6, 1.6, 2.4, 7.2, zr + 0.05, zr + 0.2, 'agua')
t.caja(-14, 14, -10, 1.5, zr, zr + 0.05, 'deck')
t.caja(4, 13, -8, 1.0, zr + 0.05, zr + 3.2, 'revoque')
vd.cinta([(3.6, -8.4), (13.4, -8.4), (13.4, 1.4), (3.6, 1.4)], zr + 0.05, zr + 3.1, 'vidrio')
t.caja(3.2, 13.8, -8.8, 1.8, zr + 3.2, zr + 3.5, 'hormigon')
for k in range(14):
    mo.caja(-14 + k * 1.0, -13.9 + k * 1.0, -9.5, 1.0, zr + 3.0, zr + 3.22, 'roble')
for (x, y) in ((-14, -9.5), (-1, -9.5), (-14, 1), (-1, 1)):
    t.caja(x - 0.12, x + 0.12, y - 0.12, y + 0.12, zr, zr + 3.0, 'aluminio')
for k in range(5):
    poner('mid_century_lounge_chair', -12 + k * 2.4, 9.6, zr + 0.05, math.pi)
poner('outdoor_table_chair_set_01', -7, -5, zr + 0.05, 0)
poner('outdoor_table_chair_set_01', -3, -5, zr + 0.05, 0)
for k in range(6):
    poner('planter_box_01', -15.2 + k * 0.1, -11.5 + k * 4.4, zr, 0)

# ---------------------------------------------------------------- terreno, plaza, laguna, calles
g = Malla()
g.caja(-2500, 2500, -2500, 30, -0.6, -0.02, 'pasto')
g.caja(-2500, 2500, 610, 2500, -0.6, -0.02, 'pasto')
g.caja(-2500, -1400, 30, 610, -0.6, -0.02, 'pasto'); g.caja(1400, 2500, 30, 610, -0.6, -0.02, 'pasto')
g.caja(-2500, 2500, 20, 2500, -0.9, -0.38, 'agua')
# plaza de acceso y senderos
g.caja(-22, 22, -19, 19, -0.02, 0.0, 'adoquin')
g.caja(-4.5, 4.5, -44, -19, -0.02, 0.0, 'adoquin'); g.caja(-3, 3, 19, 36, -0.02, 0.0, 'adoquin')
g.cinta([(-22, -19), (22, -19), (22, 19), (-22, 19)], -0.02, 0.06, 'cordon')
# muelle de madera hacia la laguna
g.caja(-2.2, 2.2, 34, 62, 0.25, 0.45, 'deck')
for k in range(8):
    g.caja(-2.1, -1.8, 36 + k * 3.5, 36.3 + k * 3.5, -1.5, 0.25, 'roble'); g.caja(1.8, 2.1, 36 + k * 3.5, 36.3 + k * 3.5, -1.5, 0.25, 'roble')
# laguna al norte, costa ondulada con borde de piedra
costa = [(x, 38 + 4 * math.sin(x / 37.0) + 2.5 * math.sin(x / 13.0 + 1)) for x in range(-1400, 1401, 8)]
lag = [(1400, 1500), (-1400, 1500)] + costa[::-1]
g.prisma([(-1400, 30), (1400, 30)] + costa[::-1], -0.6, -0.02, 'pasto')
g.cinta(costa, -0.6, 0.12, 'piedra_borde', cerrada=False)
g.prisma(costa[::-1] + [(-1400, 30), (1400, 30)][::-1], -0.02, 0.0, 'pasto') if False else None
# costanera: sendero junto al agua
camino = [(x, y - 3.2) for x, y in costa]
for k in range(len(costa) - 1):
    (xa, ya), (xb, yb) = camino[k], camino[k + 1]
    g.cara([(xa, ya - 1.2, 0.01), (xb, yb - 1.2, 0.01), (xb, yb + 1.2, 0.01), (xa, ya + 1.2, 0.01)], 'vereda')
# calles: sur (y -52..-44) y oeste (x -66..-58), con vereda y cordón
def calle_x(y0, y1, xa, xb):
    g.caja(xa, xb, y0, y1, -0.05, 0.0, 'asfalto')
    g.caja(xa, xb, y1, y1 + 3.5, 0.0, 0.15, 'vereda'); g.caja(xa, xb, y0 - 3.5, y0, 0.0, 0.15, 'vereda')
    for k in range(int((xb - xa) / 9)):
        g.caja(xa + k * 9, xa + k * 9 + 4.5, (y0 + y1) / 2 - 0.07, (y0 + y1) / 2 + 0.07, 0.0, 0.006, 'pintura_vial')
def calle_y(x0, x1, ya, yb):
    g.caja(x0, x1, ya, yb, -0.05, 0.0, 'asfalto')
    g.caja(x1, x1 + 3.5, ya, yb, 0.0, 0.15, 'vereda'); g.caja(x0 - 3.5, x0, ya, yb, 0.0, 0.15, 'vereda')
    for k in range(int((yb - ya) / 9)):
        g.caja((x0 + x1) / 2 - 0.07, (x0 + x1) / 2 + 0.07, ya + k * 9, ya + k * 9 + 4.5, 0.0, 0.006, 'pintura_vial')
calle_x(-54, -46, -900, 900)
calle_y(-68, -60, -900, 33)
calle_y(62, 70, -900, 33)
calle_x(-190, -182, -900, 900)

# ---------------------------------------------------------------- vecinos
vec = Malla(); vv = Malla()
def condominio(cx, cy, hx, hy, pisos, estilo=0):
    hp = 3.0; z = 0
    mat_muro = ['revoque', 'fachada_vecina', 'revoque_calido'][estilo % 3]
    for f in range(pisos):
        z0 = 1.0 + f * hp if f else 0
        vec.caja(cx - hx - 1.3, cx + hx + 1.3, cy - hy - 1.3, cy + hy + 1.3, z0 + hp - 0.3, z0 + hp, 'blanco')
        vv.cinta([(cx - hx, cy - hy), (cx + hx, cy - hy), (cx + hx, cy + hy), (cx - hx, cy + hy)], z0, z0 + hp - 0.3, 'vidrio_vecino')
        # paños ciegos
        for s in (-1, 1):
            vec.caja(cx + s * hx - (0.4 if s > 0 else 0), cx + s * hx + (0.4 if s < 0 else 0), cy - hy, cy + hy, z0, z0 + hp - 0.3, mat_muro)
            if estilo % 2 == 0:
                vec.caja(cx - hx * 0.15, cx + hx * 0.15, cy + s * hy - 0.3, cy + s * hy + 0.3, z0, z0 + hp - 0.3, mat_muro)
        bar.cinta([(cx - hx - 1.2, cy - hy - 1.2), (cx + hx + 1.2, cy - hy - 1.2), (cx + hx + 1.2, cy + hy + 1.2), (cx - hx - 1.2, cy + hy + 1.2)], z0 + hp, z0 + hp + 1.0, 'baranda')
    vec.caja(cx - hx - 0.5, cx + hx + 0.5, cy - hy - 0.5, cy + hy + 0.5, 0, 1.0 + pisos * hp - hp + hp, mat_muro) if False else None
    vec.caja(cx - hx + 1, cx + hx - 1, cy - hy + 1, cy + hy - 1, 0, (pisos - 1) * hp + 1.0 + hp - 0.3, mat_muro)

def techo(m, x0, x1, y0, y1, hz, r, esp, mat):
    """Techo a dos aguas con espesor real: faldones, cielorraso del alero, frentes y cabeceras."""
    cy = (y0 + y1) / 2; e = esp
    m.cara([(x0, y0, hz), (x1, y0, hz), (x1, cy, hz + r), (x0, cy, hz + r)], mat)
    m.cara([(x1, y1, hz), (x0, y1, hz), (x0, cy, hz + r), (x1, cy, hz + r)], mat)
    m.cara([(x0, cy, hz + r - e), (x1, cy, hz + r - e), (x1, y0, hz - e), (x0, y0, hz - e)], 'revoque_casa')
    m.cara([(x1, cy, hz + r - e), (x0, cy, hz + r - e), (x0, y1, hz - e), (x1, y1, hz - e)], 'revoque_casa')
    for (ya, za) in ((y0, hz), (y1, hz)):
        m.cara([(x0, ya, za), (x0, ya, za - e), (x1, ya, za - e), (x1, ya, za)], 'oscuro')
    for x in (x0, x1):
        m.cara([(x, y0, hz), (x, y0, hz - e), (x, cy, hz + r - e), (x, cy, hz + r)], 'oscuro')
        m.cara([(x, cy, hz + r), (x, cy, hz + r - e), (x, y1, hz - e), (x, y1, hz)], 'oscuro')

def ventana(x0, x1, y0, y1, z0, z1, partes=1):
    """Paño vidriado con marco y parantes de aluminio negro; sirve para fachadas en x o en y."""
    vv.caja(x0, x1, y0, y1, z0, z1, 'vidrio_vecino')
    en_x = abs(x1 - x0) > abs(y1 - y0)
    m = 0.06; sal = 0.04
    if en_x:
        ya, yb = y0 - sal, y1 + sal
        vec.caja(x0 - m, x1 + m, ya, yb, z0 - m, z0, 'aluminio'); vec.caja(x0 - m, x1 + m, ya, yb, z1, z1 + m, 'aluminio')
        for k in range(partes + 1):
            x = x0 + (x1 - x0) * k / partes; vec.caja(x - m / 2, x + m / 2, ya, yb, z0, z1, 'aluminio')
    else:
        xa, xb = x0 - sal, x1 + sal
        vec.caja(xa, xb, y0 - m, y1 + m, z0 - m, z0, 'aluminio'); vec.caja(xa, xb, y0 - m, y1 + m, z1, z1 + m, 'aluminio')
        for k in range(partes + 1):
            y = y0 + (y1 - y0) * k / partes; vec.caja(xa, xb, y - m / 2, y + m / 2, z0, z1, 'aluminio')

def casa(cx, cy, rot=0, tipo=0):
    """Casa de barrio cerrado con su lote: frente al sur, pileta y deck atrás, entrada de adoquín y seto."""
    w, d = random.uniform(10, 13.5), random.uniform(9, 11.5)
    x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2
    muro = random.choice(['revoque_casa', 'revoque_casa', 'revoque_calido', 'revoque_arena'])
    cerca = math.hypot(cx, cy) < 420     # de cerca se ve todo; de lejos alcanza con la silueta
    if tipo == 0:   # moderna: planta baja vidriada, planta alta volada con revestimiento, losas finas
        vec.caja(x0, x1, y0, y1, 0, 3.0, muro)
        ventana(x0 + 1.2, x1 - 3.2, y0 - 0.03, y0 + 0.03, 0.15, 2.7, int((w - 4.4) / 1.4) or 1)
        ventana(x0 + 1.5, x1 - 1.5, y1 - 0.03, y1 + 0.03, 0.15, 2.7, int((w - 3) / 1.6) or 1)
        vec.caja(x1 - 2.8, x1 - 0.4, y0 - 0.04, y0 + 0.02, 0.0, 2.5, 'oscuro')          # portón
        vec.caja(x0 - 0.4, x1 + 0.4, y0 - 0.9, y1 + 0.4, 3.0, 3.28, 'revoque_casa')
        ua, ub = x0 + random.uniform(0.6, 2.0), x1 - random.uniform(0.3, 1.0)
        vec.caja(ua, ub, y0 + 0.6, y1 - 0.4, 3.28, 6.1, random.choice(['madera_vecina', muro, 'fachada_vecina']))
        ventana(ua + 0.8, ub - 0.8, y0 + 0.57, y0 + 0.63, 3.7, 5.7, int((ub - ua - 1.6) / 1.5) or 1)
        ventana(ub - 0.03, ub + 0.03, y0 + 1.6, y1 - 1.6, 3.7, 5.7, 2)
        vec.caja(ua - 0.35, ub + 0.35, y0 + 0.25, y1 - 0.05, 6.1, 6.32, 'revoque_casa')
        vec.caja(ua + 1.0, ua + 2.2, y1 - 2.4, y1 - 1.2, 6.32, 6.9, 'fachada_vecina')    # sala de máquinas
    else:           # clásica: muros blancos, techo de pizarra con alero, chimenea
        hz = 5.7; r = random.uniform(2.4, 3.2)
        vec.caja(x0, x1, y0, y1, 0, hz, muro)
        for (xa, xb) in ((x0 + 1.0, x0 + 2.8), (x1 - 2.8, x1 - 1.0)):
            ventana(xa, xb, y0 - 0.03, y0 + 0.03, 0.5, 2.5, 2)
            ventana(xa + 0.2, xb - 0.2, y0 - 0.03, y0 + 0.03, 3.4, 5.0, 2)
        vec.caja(cx - 0.6, cx + 0.6, y0 - 0.05, y0 + 0.01, 0.0, 2.4, 'madera_vecina')    # puerta
        vec.caja(cx - 1.4, cx + 1.4, y0 - 1.6, y0, 2.7, 2.9, 'revoque_casa')                  # galería de entrada
        for xx in (cx - 1.3, cx + 1.2):
            vec.caja(xx, xx + 0.12, y0 - 1.55, y0 - 1.43, 0.0, 2.7, 'aluminio')
        ventana(x0 + 1.2, x1 - 1.2, y1 - 0.03, y1 + 0.03, 0.15, 2.7, int((w - 2.4) / 1.4) or 1)
        for xs in (x0, x1):
            ventana(xs - 0.03, xs + 0.03, y0 + 2.0, y0 + 3.6, 3.4, 5.0, 1)
        vec.cara([(x0, y0, hz), (x0, cy, hz + r - .2), (x0, y1, hz)], muro)
        vec.cara([(x1, y1, hz), (x1, cy, hz + r - .2), (x1, y0, hz)], muro)
        techo(vec, x0 - 0.5, x1 + 0.5, y0 - 0.7, y1 + 0.7, hz - 0.15, r + 0.15, 0.22, random.choice(['teja', 'teja_roja', 'teja_roja', 'teja_negra']))
        ch = x0 + random.uniform(1.5, w - 2.5)
        vec.caja(ch, ch + 0.8, cy + 0.6, cy + 1.4, hz, hz + r + 0.9, 'piedra')
        vec.caja(ch - 0.08, ch + 0.88, cy + 0.52, cy + 1.48, hz + r + 0.9, hz + r + 1.02, 'hormigon')
    # el lote: césped propio, entrada, pileta con solárium de piedra y deck, seto al frente y árbol al fondo
    g.caja(cx - 11, cx + 11, y0 - 6, y1 + 9, 0.0, 0.03, 'pasto')
    ex = x1 - 1.6 if tipo == 0 else cx
    g.caja(ex - 1.5, ex + 1.5, y0 - 6, y0 - (0.9 if tipo == 0 else 1.6), 0.03, 0.05, 'adoquin')
    pw, pd = random.uniform(7, 9.5), random.uniform(3.2, 4.2)
    px = cx + random.uniform(-w / 2 + pw / 2, w / 2 - pw / 2); py = y1 + 2.2 + pd / 2
    g.caja(px - pw / 2 - 1.2, px + pw / 2 + 1.2, py - pd / 2 - 1.2, py + pd / 2 + 1.2, 0.03, 0.07, 'vereda')
    g.caja(px - pw / 2, px + pw / 2, py - pd / 2, py + pd / 2, 0.07, 0.075, 'pileta')
    g.caja(x0 + 0.5, x1 - 0.5, y1, y1 + 2.0, 0.03, 0.18, 'deck')
    # cercos vivos entre lotes: separan las casas y le dan la trama de barrio
    g.caja(cx - 11, cx - 10.4, y0 - 5, y1 + 8.5, 0.03, 1.9, 'seto')
    g.caja(cx - 11, cx + 11, y1 + 8.4, y1 + 9.0, 0.03, 1.9, 'seto')
    if cerca and random.random() < 0.65:
        poner('covered_car', ex, y0 - 3.4, 0, math.pi / 2)
    for k in range(7 if cerca else 0):
        xs = cx - 10 + k * 3.3
        if abs(xs - ex) > 2.2: poner(random.choice(['shrub_01', 'shrub_02', 'shrub_03', 'shrub_04']), xs, y0 - 5.6, 0, None, random.uniform(1.1, 1.6))
    # copa atrás siempre y árbol de vereda al frente: el barrio se ve verde, no un mar de techos
    arbol(cx + random.choice((-8.5, 8.5)), y1 + random.uniform(4, 7.5), random.uniform(8, 12))
    if random.random() < 0.75:
        arbol(cx + random.choice((-7.5, 7.5)), y0 - 7.5, random.uniform(7, 10))

# torres vecinas (más bajas, para que la nuestra sea la protagonista)
condominio(78, 2, 14, 10, 8, 0)
condominio(-112, 6, 12, 16, 7, 1)
condominio(-10, -95, 22, 11, 6, 2)
condominio(70, -100, 13, 13, 9, 1)
condominio(-120, -110, 15, 10, 5, 0)
condominio(150, -60, 12, 18, 6, 2)
condominio(-210, 0, 16, 12, 8, 1)
condominio(200, 20, 10, 10, 11, 0)
# arboledas lejanas: que el horizonte no sea un llano vacío
rs = random.Random(11)
for _ in range(900):
    x = rs.uniform(-1600, 1600); y = rs.uniform(-1600, 25)
    if y > -380 and abs(x) < 600: continue
    poner(rs.choice(ARBOLES), x, y, 0, rs.uniform(0, 6.283), rs.uniform(9, 16))
# casas: manzanas al sur y frente al agua hacia el este y el oeste
for gx in range(-820, 821, 26):
    for gy in (-128, -156, -220, -248, -282, -320, -350, -388, -416, -452, -480, -518, -546, -584):
        if abs(gx) < 40 and gy > -130: continue
        if (gx, gy) in ((-10, -128),): continue
        if random.random() < 0.82 and not (-145 < gx < 175 and gy > -125):
            casa(gx + random.uniform(-2, 2), gy + random.uniform(-2, 2), 0, random.random() < 0.55)
for gx in list(range(-560, -150, 28)) + list(range(240, 561, 28)):
    for gy in (8, -22):
        if random.random() < 0.85: casa(gx + random.uniform(-2, 2), gy, 0, random.random() < 0.5)
# costa de enfrente, lejos
for gx in range(-1300, 1301, 30):
    if random.random() < 0.7: casa(gx, 640 + random.uniform(-6, 6), 0, random.random() < 0.5)

# ---------------------------------------------------------------- vegetación y equipamiento
# plaza: jacarandás y árboles de copa
for (x, y) in ((-24, -26), (24, -26), (-24, 23), (24, 23), (-30, -6), (30, 6), (-30, 8), (30, -8)):
    arbol(x, y, random.uniform(8, 11), random.choice(['jacaranda_tree', 'island_tree_01']))
for k in range(26):
    x = -32 + k * 2.55
    if abs(x) > 5.5: poner(random.choice(['shrub_01', 'shrub_02', 'shrub_03', 'shrub_04']), x, -38.8, 0, None, random.uniform(0.9, 1.3))
for y in range(-42, -20, 3):
    for sx in (-6.2, 6.2):
        poner(random.choice(['shrub_01', 'shrub_02', 'shrub_03', 'shrub_04']), sx, y, 0, None, random.uniform(0.8, 1.1))
for (x, y) in ((-20, -42), (-8, -42), (8, -42), (20, -42), (-35, 28), (35, 28), (-35, -10), (35, -10)):
    poner('street_lamp_01', x, y, 0, 0 if y < 0 else math.pi, 4.5)
poner('modular_street_seating', -14, -30, 0, 0); poner('modular_street_seating', 14, -30, 0, math.pi)
# arbolado de calles
for x in range(-880, 881, 11):
    if abs(x) < 36: continue
    arbol(x + random.uniform(-1, 1), -40.5, random.uniform(7, 11)); arbol(x + random.uniform(-1, 1), -57.2, random.uniform(7, 11))
for y in range(-880, 30, 11):
    arbol(-56.5, y, random.uniform(7, 11)); arbol(-71.5, y, random.uniform(7, 11))
    arbol(58.5, y, random.uniform(7, 11)); arbol(73.5, y, random.uniform(7, 11))
# costanera arbolada y masas de árboles en los lotes
for x in range(-1380, 1381, 9):
    if abs(x) < 9: continue
    y = 38 + 4 * math.sin(x / 37.0) + 2.5 * math.sin(x / 13.0 + 1) - 7
    if random.random() < 0.8: arbol(x + random.uniform(-2, 2), y + random.uniform(-2, 2), random.uniform(6, 12))
for _ in range(500):
    x = random.uniform(-900, 900); y = random.uniform(-700, 25)
    if -80 < x < 80 and -70 < y < 35: continue
    if abs(x) < 830 and -600 < y < -110: continue   # las manzanas ya tienen sus árboles por lote
    arbol(x, y, random.uniform(7, 14))
for _ in range(600):
    x = random.uniform(-1400, 1400); y = random.uniform(615, 720)
    arbol(x, y, random.uniform(8, 16))

# ---------------------------------------------------------------- crear objetos
t.crear('torre', bisel=0.02); vd.crear('vidrios'); bar.crear('barandas'); mo.crear('metal')
inter.crear('interiores'); _r = redondos.crear('torneados')
for _p in _r.data.polygons: _p.use_smooth = True
try: _r.data.set_sharp_from_angle(angle=0.7)
except Exception: pass
luces.crear('luces'); cort.crear('cortinas'); g.crear('suelo'); vec.crear('vecinos', bisel=0.015); vv.crear('vecinos_vidrio')
bpy.context.view_layer.layer_collection.children['LIB'].exclude = True

# ---------------------------------------------------------------- cámara en órbita
mira = bpy.data.objects.new('mira', None); mira.location = (0, 0, 15.5); S.collection.objects.link(mira)
cd = bpy.data.cameras.new('cam'); cd.lens = 35; cd.clip_end = 6000
cam = bpy.data.objects.new('cam', cd); S.collection.objects.link(cam); S.camera = cam
tr = cam.constraints.new('TRACK_TO'); tr.target = mira; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
R, HC, A0 = 118.0, 46.0, math.radians(118)
def poner_cam(i):
    a = A0 + 2 * math.pi * i / N
    cam.location = (R * math.cos(a), R * math.sin(a), HC)
    bpy.context.view_layer.update()

# ---------------------------------------------------------------- polígonos de las unidades
def poligonos():
    from bpy_extras.object_utils import world_to_camera_view as w2c
    Wd = S.render.resolution_x; Hd = S.render.resolution_y
    salida = {'ancho': Wd, 'alto': Hd, 'cuadros': []}
    for i in range(N):
        poner_cam(i); c = cam.location; cuadro = {}
        for f in range(1, PISOS + 1):
            za = zp(f); zb = zp(f + 1) - LOSA
            for u, (sx, sy) in UNIDADES.items():
                ex = sx * SX; ey = sy * SY
                vx = (c.x - ex) * sx > 0   # cara x=ex mira a la cámara
                vy = (c.y - ey) * sy > 0
                if not (vx or vy): continue
                # contorno: base lejana de la cara y, esquina, base lejana de la cara x
                pts3 = []
                if vy and vx:
                    base = [(0, ey), (ex, ey), (ex, 0)]
                elif vy:
                    base = [(0, ey), (ex, ey)]
                else:
                    base = [(ex, ey), (ex, 0)]
                pts3 = [(x, y, za) for x, y in base] + [(x, y, zb) for x, y in reversed(base)]
                pp = []
                for p in pts3:
                    q = w2c(S, cam, Vector(p)); pp.append([round(q.x * Wd, 1), round((1 - q.y) * Hd, 1)])
                cuadro[f'{f}{u}'] = pp
        salida['cuadros'].append(cuadro)
    return salida

if POLI:
    d = poligonos(); os.makedirs(os.path.dirname(os.path.abspath(POLI)), exist_ok=True); json.dump(d, open(POLI, 'w')); print('POLIGONOS listos', POLI); sys.exit(0) if not CUADROS else None

# ---------------------------------------------------------------- composición: bruma de distancia
S.view_layers[0].use_pass_mist = True
S.view_layers[0].use_pass_environment = True
S.render.film_transparent = True   # el cielo se compone aparte, limpio y sin bruma
S.use_nodes = True; ct = S.node_tree; ct.nodes.clear()
rl = ct.nodes.new('CompositorNodeRLayers'); co = ct.nodes.new('CompositorNodeComposite')
mx = ct.nodes.new('CompositorNodeMixRGB'); mx.blend_type = 'MIX'
mm = ct.nodes.new('CompositorNodeMath'); mm.operation = 'MULTIPLY'; mm.inputs[1].default_value = 0.3
ma = ct.nodes.new('CompositorNodeMath'); ma.operation = 'MULTIPLY'
ct.links.new(rl.outputs['Mist'], mm.inputs[0]); ct.links.new(mm.outputs[0], ma.inputs[0]); ct.links.new(rl.outputs['Alpha'], ma.inputs[1])
ct.links.new(ma.outputs[0], mx.inputs[0])
ct.links.new(rl.outputs['Image'], mx.inputs[1]); mx.inputs[2].default_value = (0.035, 0.045, 0.08, 1) if NOCHE else (0.70, 0.78, 0.86, 1)
ao = ct.nodes.new('CompositorNodeAlphaOver')
ct.links.new(rl.outputs['Env'], ao.inputs[1]); ct.links.new(mx.outputs[0], ao.inputs[2])
ct.links.new(ao.outputs[0], co.inputs[0])

if GUARDA:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(GUARDA))
os.makedirs(OUT, exist_ok=True)
if PANO:
    sxp, syp = UNIDADES[PU]
    cam.constraints.clear()
    cd.type = 'PANO'
    try:
        cd.panorama_type = 'EQUIRECTANGULAR'
    except Exception:
        S.cycles.panorama_type = 'EQUIRECTANGULAR'
    S.render.resolution_x = 4096; S.render.resolution_y = 2048; S.render.resolution_percentage = 100
    C.adaptive_threshold = 0.04   # medido: 32 muestras/0.02 = 10,5 min por vista; con limpieza OIDN alcanza menos
    S.view_settings.exposure = {'A': -0.05, 'D': -0.4}.get(UC['estilo']['letra'], 0.15)   # estilos claros: sin quemar blancos
    json.dump(ficha_json(PF, PU), open(os.path.join(OUT, f'ficha-{PUNI}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if os.environ.get('CORNISA_ARMAR'):
        print('ARMADO OK'); sys.exit(0)
    PRUEBA = os.environ.get('CORNISA_PRUEBA')
    if PRUEBA:
        S.render.resolution_x, S.render.resolution_y = 1024, 512; S.cycles.samples = int(PRUEBA)
    for amb in PAMB:
        cx, cy = AMB[amb]['cam']
        zc = zp(PF) + 1.55 if amb == 'balcon' else UC['z'] + 1.55
        cam.location = (sxp * cx, syp * cy, zc)
        # el centro de la imagen mira siempre al frente local (+y de la unidad), espejado según el cuadrante
        cam.rotation_euler = (math.pi / 2, 0, math.atan2(syp, 0) - math.pi / 2)
        t0 = time.time(); S.render.filepath = os.path.join(OUT, f'pano-{PUNI}-{amb}.jpg')
        bpy.ops.render.render(write_still=True); print(f'PANO {PUNI} {amb} en {time.time() - t0:.1f} s', flush=True)
    sys.exit(0)
def emision(nombre, f):
    for n in bpy.data.materials[nombre].node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED': n.inputs['Emission Strength'].default_value = f
if NOCHE:
    S.view_settings.exposure = 0.6
for i in CUADROS:
    poner_cam(i)
    for estado, fu, ft in ((('encendida', 40.0, 2.2), ('apagada', 0.0, 0.10)) if NOCHE else ((None, 0, 0),)):
        t0 = time.time()
        if estado: emision('luz_unidad', fu); emision('techo_noche', ft)
        S.render.filepath = os.path.join(OUT, f'c{i:03d}' + (f'-{estado}' if estado else '') + '.jpg')
        bpy.ops.render.render(write_still=True); print(f'CUADRO {i} {estado or ""} en {time.time() - t0:.1f} s', flush=True)
