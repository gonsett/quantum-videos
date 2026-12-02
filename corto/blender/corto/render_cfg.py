"""Ajustes de render: Cycles con OptiX, limpieza de ruido, desenfoque de movimiento y un resplandor suave."""
import bpy
from .common import CFG


def gpu(kind='auto'):
    """Activa la placa de video. 'auto' prueba OptiX (Nvidia), CUDA, Metal (Mac) y si no hay nada devuelve []."""
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for k in (('OPTIX', 'CUDA', 'METAL', 'HIP', 'ONEAPI') if kind == 'auto' else (kind,)):
        try:
            prefs.compute_device_type = k
        except TypeError:
            continue
        prefs.get_devices()
        names = [d.name for d in prefs.devices if d.type == k]
        if names:
            for d in prefs.devices:
                d.use = (d.type == k)
            return names
    return []


def apply(scene, pct=100):
    samples = CFG['render']['muestras']
    width, height = CFG['ancho'], CFG['alto']
    r = scene.render
    r.engine = 'CYCLES'
    r.resolution_x, r.resolution_y, r.resolution_percentage = width, height, pct
    r.fps = CFG['fps']
    scene.frame_start, scene.frame_end = 1, CFG['cuadros']
    r.use_motion_blur = True
    r.motion_blur_shutter = CFG['render']['desenfoque_movimiento']
    r.use_persistent_data = True
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    r.image_settings.color_depth = '8'
    r.image_settings.compression = 20
    r.dither_intensity = 1.0
    c = scene.cycles
    c.device = 'GPU'
    c.samples = samples
    c.use_adaptive_sampling = True
    c.adaptive_threshold = CFG['render']['umbral_ruido']
    c.use_denoising = True
    c.denoiser = 'OPENIMAGEDENOISE'
    c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    c.denoising_prefilter = 'ACCURATE'
    try:
        c.denoising_use_gpu = True
    except Exception:
        pass
    c.max_bounces = 8
    c.diffuse_bounces = 4
    c.glossy_bounces = 4
    c.transmission_bounces = 6
    c.transparent_max_bounces = 8
    c.sample_clamp_indirect = 6.0
    c.caustics_reflective = False
    c.caustics_refractive = False
    c.blur_glossy = 0.6
    vs = scene.view_settings
    vs.view_transform = 'AgX'
    for look in ('AgX - Medium High Contrast', 'Medium High Contrast'):
        try:
            vs.look = look
            break
        except TypeError:
            continue
    _bloom(scene)


def _bloom(scene):
    try:
        scene.use_nodes = True
        nt = scene.node_tree
        nt.nodes.clear()
        rl = nt.nodes.new('CompositorNodeRLayers')
        gl = nt.nodes.new('CompositorNodeGlare')
        out = nt.nodes.new('CompositorNodeComposite')
        gl.glare_type = 'BLOOM'
        for name, val in (('Threshold', 2.2), ('Strength', 0.14), ('Size', 0.45), ('Saturation', 0.9)):
            if name in gl.inputs:
                gl.inputs[name].default_value = val
        nt.links.new(rl.outputs['Image'], gl.inputs['Image'])
        nt.links.new(gl.outputs['Image'], out.inputs['Image'])
        scene.render.compositor_device = 'GPU'
    except Exception as exc:  # el resplandor es un extra: si la API cambió, se sigue sin él
        print('AVISO: sin resplandor en el compositor:', exc)
        scene.use_nodes = False
