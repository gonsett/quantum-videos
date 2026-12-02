"""Distribución del teclado (sin bpy): la usan Blender y el script que dibuja las leyendas."""

PITCH = 0.0190       # distancia entre centros de tecla
GAP = 0.0028         # separación entre teclas
FN_PITCH = 0.0108    # alto de la fila de funciones
WIDTH_U = 14.5

ROWS = [
    ('fn', [('esc', 'esc', 1.5)] + [(f'f{i}', f'F{i}', 1.0) for i in range(1, 13)] + [('touch', '', 1.0)]),
    ('num', [(c, c, 1.0) for c in '`1234567890-='] + [('delete', 'delete', 1.5)]),
    ('top', [('tab', 'tab', 1.5)] + [(c, c.upper(), 1.0) for c in 'qwertyuiop[]\\']),
    ('home', [('caps', 'caps lock', 1.75)] + [(c, c.upper(), 1.0) for c in "asdfghjkl;'"] + [('return', 'return', 1.75)]),
    ('low', [('shiftl', 'shift', 2.25)] + [(c, c.upper(), 1.0) for c in 'zxcvbnm,./'] + [('shiftr', 'shift', 2.25)]),
    ('mod', [('fn', 'fn', 1.0), ('ctrl', 'control', 1.0), ('optl', 'option', 1.0), ('cmdl', 'command', 1.25),
             ('space', '', 5.0), ('cmdr', 'command', 1.25), ('optr', 'option', 1.0),
             ('left', '<', 1.0), ('updown', '^v', 1.0), ('right', '>', 1.0)]),
]

DEPTH = FN_PITCH + 5 * PITCH
WIDTH = WIDTH_U * PITCH


def keys():
    """Lista de teclas con centro (x, y) en metros respecto del centro del teclado; +y hacia la pantalla."""
    out = []
    y_top = DEPTH / 2
    for row_name, row in ROWS:
        h = FN_PITCH if row_name == 'fn' else PITCH
        yc = y_top - h / 2
        x = -WIDTH / 2
        for kid, label, wu in row:
            w = wu * PITCH
            base = {'row': row_name, 'x': x + w / 2, 'w': w - GAP}
            if kid == 'updown':
                out.append({**base, 'id': 'up', 'label': '^', 'y': yc + h / 4, 'd': h / 2 - GAP / 2 - 0.0004})
                out.append({**base, 'id': 'down', 'label': 'v', 'y': yc - h / 4, 'd': h / 2 - GAP / 2 - 0.0004})
            elif kid in ('left', 'right'):
                out.append({**base, 'id': kid, 'label': label, 'y': yc - h / 4, 'd': h / 2 - GAP / 2 - 0.0004})
            else:
                out.append({**base, 'id': kid, 'label': label, 'y': yc, 'd': h - GAP})
            x += w
        y_top -= h
    return out


_ACCENTS = {'á': 'a', 'é': 'e', 'í': 'i', 'ó': 'o', 'ú': 'u', 'ñ': ';'}


def key_for_char(ch):
    """Qué tecla baja para cada carácter del prompt."""
    c = ch.lower()
    c = _ACCENTS.get(c, c)
    if c == ' ':
        return 'space'
    if c == '\n':
        return 'return'
    return c
