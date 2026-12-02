"""Lee proyecto.json: todo lo que es de la marca y de la pieza vive ahí, no en el código.
No importa bpy: lo usan también los scripts de la granja y del cierre."""
import json
import os

_DEF = {
    'nombre': 'mi-corto',
    'formato': 'vertical',
    'ancho': 1080,
    'alto': 1920,
    'fps': 24,
    'cuadros': 240,
    'marca': {'acento': '#2EC4B6', 'pared': '#E5DDD1', 'fondo_pantalla': '#0D0D0D', 'logo': '',
              'fuente_titulos': '', 'fuente_texto': ''},
    'personaje': {'piel': '#F1BE96', 'pelo': '#33221A', 'remera': '#1D1D20', 'pantalon': '#17171A',
                  'zapatillas': '#101012', 'barba': False, 'anteojos': True, 'anteojos_brillan': True,
                  'detalle_remera': True, 'cadena': False, 'tatuajes': False},
    'render': {'muestras': 192, 'umbral_ruido': 0.015, 'desenfoque_movimiento': 0.25},
    'granja': {'prefijo': 'corto', 'max_maquinas': 2, 'nube': 'SECURE', 'disco_gb': 40, 'blender': '4.5.16',
               'imagen': 'runpod/pytorch:2.4.0-py3.11-cuda12.4.1-devel-ubuntu22.04',
               'gpus': [['NVIDIA GeForce RTX 4090', 1.0], ['NVIDIA GeForce RTX 5090', 1.7], ['NVIDIA L40S', 0.9]],
               'llave_ssh': '~/.ssh/runpod_ed25519'},
}


def ruta():
    """Dónde está proyecto.json: variable CORTO_PROYECTO o la raíz del proyecto (dos carpetas arriba)."""
    env = os.environ.get('CORTO_PROYECTO')
    if env:
        return os.path.abspath(env)
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.abspath(os.path.join(here, '..', '..', 'proyecto.json'))


def _merge(base, extra):
    out = dict(base)
    for k, v in extra.items():
        out[k] = _merge(base[k], v) if isinstance(v, dict) and isinstance(base.get(k), dict) else v
    return out


def load(path=None):
    path = path or ruta()
    if not os.path.exists(path):
        raise SystemExit(f'No encuentro proyecto.json en {path}')
    with open(path, encoding='utf-8') as fh:
        cfg = _merge(_DEF, json.load(fh))
    validar(cfg)
    cfg['_raiz'] = os.path.dirname(path)
    return cfg


def validar(cfg):
    errores = []
    if cfg['formato'] not in ('vertical', 'horizontal'):
        errores.append('formato tiene que ser "vertical" u "horizontal"')
    for k in ('ancho', 'alto', 'fps', 'cuadros'):
        if not isinstance(cfg[k], int) or cfg[k] <= 0:
            errores.append(f'{k} tiene que ser un entero mayor que cero')
    if not errores:
        if cfg['formato'] == 'vertical' and cfg['ancho'] >= cfg['alto']:
            errores.append('formato vertical pide alto mayor que ancho')
        if cfg['formato'] == 'horizontal' and cfg['alto'] >= cfg['ancho']:
            errores.append('formato horizontal pide ancho mayor que alto')
    for k, v in cfg['marca'].items():
        if k in ('acento', 'pared', 'fondo_pantalla') and not _es_hex(v):
            errores.append(f'marca.{k} tiene que ser un color tipo #RRGGBB')
    if errores:
        raise SystemExit('proyecto.json: ' + '; '.join(errores))


def _es_hex(v):
    if not isinstance(v, str) or len(v) != 7 or v[0] != '#':
        return False
    try:
        int(v[1:], 16)
    except ValueError:
        return False
    return True


def validar_tomas(tomas, total):
    """Las tomas tienen que cubrir del cuadro 1 al último, sin huecos ni superposiciones."""
    esperado = 1
    for t in tomas:
        if t['desde'] != esperado:
            raise SystemExit(f"Toma {t['nombre']}: arranca en {t['desde']} y tenía que arrancar en {esperado}")
        if t['hasta'] < t['desde']:
            raise SystemExit(f"Toma {t['nombre']}: termina antes de empezar")
        if not t['claves']:
            raise SystemExit(f"Toma {t['nombre']}: no tiene claves de cámara")
        esperado = t['hasta'] + 1
    if esperado != total + 1:
        raise SystemExit(f'Las tomas llegan al cuadro {esperado - 1} y la pieza tiene {total}')
    return True
