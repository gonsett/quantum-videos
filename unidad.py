# Cornisa · unidad completa amoblada (se ejecuta dentro de escena.py y comparte sus globales).
# Coordenadas locales de la unidad A: x=0 medianera con B, x=15 vidrio lateral, y=0 medianera con D, y=11 vidrio al frente.
# Las otras unidades son espejos: mundo = (sx*x, sy*y). Alturas relativas al piso terminado del departamento.

ESTILOS = {
    'A': dict(nombre='Nórdico cálido', piso='parquet', bano_piso='travertino_m', bano='azulejo_blanco', pared='pared_a',
              madera='roble', mueble='laca_blanca', isla='roble', mesada='marmol', metal='bronce', tela='boucle',
              ropa='lino_blanco', ropa2='lino_blanco', manta='lino', respaldo='boucle', base_cama='boucle',
              alfombra='boucle', puerta='roble', placard='laca_blanca', obra='obra_a', d2='butaca', d3='dos camas'),
    'B': dict(nombre='Contemporáneo oscuro', piso='piso_nogal', bano_piso='marmol_oscuro', bano='marmol', pared='pared_b',
              madera='nogal', mueble='laca_negra', isla='nogal', mesada='marmol_oscuro', metal='bronce', tela='terciopelo',
              ropa='lino_gris', ropa2='lino_blanco', manta='terciopelo', respaldo='cuero', base_cama='cuero',
              alfombra='lana_oscura', puerta='nogal', placard='nogal', obra='obra_b', d2='escritorio', d3='escritorio'),
    'C': dict(nombre='Mediterráneo', piso='piso_claro', bano_piso='travertino_m', bano='azulejo_arena', pared='pared_c',
              madera='roble_claro', mueble='laca_arena', isla='travertino_m', mesada='travertino_m', metal='bronce', tela='lino_arena',
              ropa='lino_blanco', ropa2='lino_arena', manta='terracota', respaldo='lino_arena', base_cama='roble_claro',
              alfombra='lino_arena', puerta='roble_claro', placard='roble_claro', obra='obra_c', d2='butaca', d3='doble'),
    'D': dict(nombre='Japandi', piso='piso_gris', bano_piso='piedra_gris', bano='azulejo_gris', pared='pared_d',
              madera='roble_gris', mueble='roble_gris', isla='laca_negra', mesada='piedra_gris', metal='negro_mate', tela='lana_gris',
              ropa='lino_blanco', ropa2='lino_gris', manta='lana_oscura', respaldo='roble_gris', base_cama='roble_gris',
              alfombra='lana_gris', puerta='roble_gris', placard='roble_gris', obra='obra_d', d2='escritorio', d3='doble'),
}


# Cada unidad de la torre es única: el estilo base se alterna por piso y, dentro de cada estilo,
# cada unidad lleva su propia combinación de telas, alfombra, manta, cuadro, laca, herrajes y armado
# de dormitorios. El piso 6 queda como se aprobó (variante base). Determinista: misma torre en cada render.
VARIA = {
    'A': dict(tela=['boucle', 'lino_blanco', 'lino_arena'], alfombra=['boucle', 'lino', 'lino_arena'],
              manta=['lino', 'terracota', 'lana_gris'], mueble=['laca_blanca', 'laca_salvia', 'roble'],
              obra=['obra_a', 'obra_c', 'obra_d'], metal=['bronce', 'negro_mate'], ropa2=['lino_blanco', 'lino_arena']),
    'B': dict(tela=['terciopelo', 'cuero', 'lana_oscura'], alfombra=['lana_oscura', 'lana_gris'],
              manta=['terciopelo', 'lana_oscura', 'terracota'], mueble=['laca_negra', 'nogal'],
              obra=['obra_b', 'obra_d', 'obra_a'], metal=['bronce', 'acero'], ropa2=['lino_blanco', 'lino_gris']),
    'C': dict(tela=['lino_arena', 'lino_blanco', 'boucle'], alfombra=['lino_arena', 'lino', 'boucle'],
              manta=['terracota', 'lino', 'lana_gris'], mueble=['laca_arena', 'laca_salvia', 'roble_claro'],
              obra=['obra_c', 'obra_a', 'obra_b'], metal=['bronce', 'negro_mate'], ropa2=['lino_arena', 'lino_blanco']),
    'D': dict(tela=['lana_gris', 'lino_gris', 'boucle'], alfombra=['lana_gris', 'lino', 'lana_oscura'],
              manta=['lana_oscura', 'terracota', 'lino'], mueble=['roble_gris', 'laca_negra', 'laca_salvia'],
              obra=['obra_d', 'obra_a', 'obra_c'], metal=['negro_mate', 'acero'], ropa2=['lino_gris', 'lino_blanco']),
}
DORM = [('butaca', 'dos camas'), ('escritorio', 'doble'), ('butaca', 'escritorio'), ('escritorio', 'dos camas'), ('butaca', 'doble')]


def _letra(f, u):
    return 'ABCD'[('ABCD'.index(u) + (f - 6)) % 4]


def _variantes():
    import random
    out = {}
    for L in 'ABCD':
        base = ESTILOS[L]
        claves = list(VARIA[L])
        unis = sorted([(f, u) for f in range(1, 11) for u in 'ABCD' if _letra(f, u) == L], key=lambda x: (x[0] != 6, x))
        vistos = []
        for n, (f, u) in enumerate(unis):
            if f == 6:
                v = {k: base[k] for k in claves}; v['d2'], v['d3'] = base['d2'], base['d3']
            else:
                rng = random.Random(f * 131 + ord(u) * 7 + ord(L))
                while True:
                    v = {k: rng.choice(VARIA[L][k]) for k in claves}
                    v['d2'], v['d3'] = rng.choice(DORM)
                    # distinta de todas las anteriores en al menos 3 rasgos
                    if all(sum(v[k] != w[k] for k in v) >= 3 for w in vistos): break
            vistos.append(v); out[(f, u)] = v
    return out


VARIANTE = _variantes()

# ambientes: rectángulo nominal (a ejes de tabique), interior libre, cámara, si tiene vidrio, nombre
AMB = {
    'estar':     dict(nombre='Estar comedor', r=(8, 15, 5.4, 11), i=(8.05, 14.95, 5.45, 10.95), cam=(11.0, 7.9), vidrio=True),
    'cocina':    dict(nombre='Cocina', r=(6, 10, 2, 5.4), i=(6.05, 9.95, 2.05, 5.35), cam=(8.7, 4.2), vidrio=False),
    'suite':     dict(nombre='Suite principal', r=(10, 15, 0, 5.4), i=(10.05, 14.95, 0.13, 5.35), cam=(12.5, 3.5), vidrio=True),
    'banosuite': dict(nombre='Baño en suite', r=(8, 10, 0, 2), i=(8.05, 9.95, 0.13, 1.95), cam=(9.38, 1.08), vidrio=False),
    'dorm2':     dict(nombre='Dormitorio 2', r=(4, 8, 6.6, 11), i=(4.05, 7.95, 6.65, 10.95), cam=(5.15, 8.0), vidrio=True),
    'dorm3':     dict(nombre='Dormitorio 3', r=(0, 4, 6.6, 11), i=(0.13, 3.95, 6.65, 10.95), cam=(2.8, 7.85), vidrio=True),
    'bano':      dict(nombre='Baño', r=(0, 4, 4, 5.4), i=(0.13, 3.95, 4.01, 5.35), cam=(2.2, 4.97), vidrio=False),
    'lavadero':  dict(nombre='Lavadero', r=(6, 8, 0, 2), i=(6.05, 7.95, 0.13, 1.95), cam=(7.35, 1.3), vidrio=False),
    'hall':      dict(nombre='Recibidor', r=(4, 6, 0, 5.4), i=(4.01, 5.95, 0.13, 5.35), cam=(5.0, 3.4), vidrio=False),
    'pasillo':   dict(nombre='Pasillo', r=(0, 8, 5.4, 6.6), i=(0.13, 7.95, 5.45, 6.55), cam=None, vidrio=False),
    'balcon':    dict(nombre='Balcón', r=(0, 15, 11, 13.2), i=None, cam=(12.5, 12.1), vidrio=True),
}
# pasos para recorrer: desde cada ambiente, hacia qué ambiente y por qué punto (vano) se ve
PASOS = {
    'hall':      [('cocina', 6.0, 3.7), ('estar', 7.6, 6.0), ('bano', 2.0, 5.4), ('dorm3', 3.45, 6.6), ('dorm2', 4.55, 6.6)],
    'estar':     [('cocina', 8.65, 5.4), ('suite', 10.6, 5.4), ('hall', 7.0, 6.0), ('balcon', 12.5, 11.0)],
    'cocina':    [('estar', 8.65, 5.4), ('hall', 6.0, 3.7), ('lavadero', 6.5, 2.0)],
    'lavadero':  [('cocina', 6.5, 2.0)],
    'suite':     [('estar', 10.6, 5.4), ('banosuite', 10.0, 1.1)],
    'banosuite': [('suite', 10.0, 1.1)],
    'bano':      [('hall', 2.0, 5.4)],
    'dorm2':     [('hall', 4.55, 6.6)],
    'dorm3':     [('hall', 3.45, 6.6)],
    'balcon':    [('estar', 12.5, 11.0)],
}

GROSOR = 0.1; DINTEL = 2.1
# tabiques interiores: (eje, coordenada, tramos (desde, hasta, ambiente del lado menor, del lado mayor), vanos)
# vano: (centro, ancho, tipo, bisagra -1/+1, abre hacia -1/+1); tipo: puerta (hoja abierta), corre (corrediza embutida), libre
TABIQUES = [
    ('h', 5.4, [(0.06, 4, 'bano', 'pasillo'), (4, 6, 'hall', 'pasillo'), (6, 8, 'cocina', 'pasillo'), (8, 10, 'cocina', 'estar'),
                (10, 14.97, 'suite', 'estar')],
     [(2.0, 0.8, 'corre'), (5.0, 2.0, 'libre'), (8.65, 1.3, 'libre'), (10.6, 0.9, 'puerta', -1, -1)]),
    ('h', 6.6, [(0.06, 4, 'pasillo', 'dorm3'), (4, 8, 'pasillo', 'dorm2')],
     [(3.45, 0.8, 'puerta', 1, 1), (4.55, 0.8, 'puerta', -1, 1)]),
    ('v', 4.0, [(4.0, 5.4, 'bano', 'hall'), (6.6, 10.97, 'dorm3', 'dorm2')], []),
    ('v', 6.0, [(0.06, 2, 'hall', 'lavadero'), (2, 5.4, 'hall', 'cocina')], [(3.7, 1.4, 'libre')]),
    ('v', 8.0, [(0.06, 2, 'lavadero', 'banosuite'), (6.6, 10.97, 'dorm2', 'estar')], []),
    ('h', 2.0, [(6, 8, 'lavadero', 'cocina'), (8, 10, 'banosuite', 'cocina')], [(6.5, 0.8, 'puerta', -1, -1)]),
    ('v', 10.0, [(0.06, 2, 'banosuite', 'suite'), (2, 5.4, 'cocina', 'suite')], [(1.1, 0.8, 'corre')]),
]
# caras de medianeras y núcleo que se revisten con el material del ambiente: (eje, cara, desde, hasta, ambiente, hacia)
FORROS = [
    ('v', 0.12, 6.6, 10.97, 'dorm3', 1), ('v', 0.12, 5.4, 6.6, 'pasillo', 1), ('v', 0.12, 4.0, 5.4, 'bano', 1),
    ('h', 4.0, 0.12, 4.0, 'bano', 1), ('v', 4.0, 0.12, 4.0, 'hall', 1), ('h', 0.12, 4.0, 6.0, 'hall', 1),
    ('h', 0.12, 6.0, 8.0, 'lavadero', 1), ('h', 0.12, 8.0, 10.0, 'banosuite', 1), ('h', 0.12, 10.0, 14.97, 'suite', 1),
]
HUMEDOS = ('bano', 'banosuite', 'lavadero')
OPUESTO = {'+x': '-x', '-x': '+x', '+y': '-y', '-y': '+y'}
ROT = {'+y': 0.0, '+x': -math.pi / 2, '-y': math.pi, '-x': math.pi / 2}

UC = {}            # unidad en construcción: sx, sy, z (piso terminado), alto, estilo, amb
ZONAS = []         # zonas de paso que ningún mueble puede pisar: (nombre, x0, x1, y0, y1)
redondos = Malla() # piezas torneadas: se suavizan aparte


def W(x, y):
    return (UC['sx'] * x, UC['sy'] * y)


def caja(x0, x1, y0, y1, za, zb, mat, m=None):
    a, b = sorted((UC['sx'] * x0, UC['sx'] * x1)); c, d = sorted((UC['sy'] * y0, UC['sy'] * y1))
    (m or inter).caja(a, b, c, d, UC['z'] + za, UC['z'] + zb, mat)


def hu(nombre, x0, x1, y0, y1, grupo=None):
    HUELLAS.append((nombre, min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), grupo, UC['amb']))


def F(x0, x1, y0, y1, frente):
    """Marco de una pieza apoyada contra una pared: u = profundidad desde la pared, v = a lo ancho."""
    if frente in ('+y', '-y'): Wd, D = x1 - x0, y1 - y0
    else: Wd, D = y1 - y0, x1 - x0
    def R(u0, u1, v0, v1):
        if frente == '+y': return (x0 + v0, x0 + v1, y0 + u0, y0 + u1)
        if frente == '-y': return (x0 + v0, x0 + v1, y1 - u1, y1 - u0)
        if frente == '+x': return (x0 + u0, x0 + u1, y0 + v0, y0 + v1)
        return (x1 - u1, x1 - u0, y0 + v0, y0 + v1)
    return R, Wd, D


def blando(x0, x1, y0, y1, za, zb, mat, r, giro=0.0, incl=0.0, atras=None):
    """Volumen tapizado con cantos redondeados; incl lo recuesta hacia 'atras' (lado local)."""
    sx, sy = UC['sx'], UC['sy']
    hx, hy, hz = abs(x1 - x0) / 2, abs(y1 - y0) / 2, (zb - za) / 2
    m = Malla(); m.caja(-hx, hx, -hy, hy, -hz, hz, mat)
    ob = m.crear('tapizado', bisel=max(0.002, min(r, hx * 0.98, hy * 0.98, hz * 0.98)))
    md = ob.modifiers['b']; md.segments = 6; md.limit_method = 'NONE'; md.profile = 0.62
    for p in ob.data.polygons: p.use_smooth = True
    ob.location = (sx * (x0 + x1) / 2, sy * (y0 + y1) / 2, UC['z'] + za + hz)
    rx = ry = 0.0
    if incl and atras:
        wx = {'+x': sx, '-x': -sx}.get(atras, 0); wy = {'+y': sy, '-y': -sy}.get(atras, 0)
        ry = incl * wx; rx = -incl * wy
    ob.rotation_euler = (rx, ry, giro if sx * sy > 0 else -giro)
    return ob


def cilindro(x, y, r, za, zb, mat, n=48):
    X, Y = W(x, y)
    redondos.prisma([(X + r * math.cos(2 * math.pi * k / n), Y + r * math.sin(2 * math.pi * k / n)) for k in range(n)],
                    UC['z'] + za, UC['z'] + zb, mat)


def P(mid, x, y, za=0.0, frente='+y', alto=None, escala=1.0, grupo=None, piso=True, k=1.0):
    """Modelo real de Poly Haven; 'frente' es hacia dónde mira en coordenadas locales (se espeja bien)."""
    r0 = ROT[frente]
    fx, fy = -math.sin(r0) * UC['sx'], math.cos(r0) * UC['sy']
    X, Y = W(x, y)
    e = poner(mid, X, Y, UC['z'] + za, math.atan2(-fx, fy), alto, escala)
    d = MOD.get(mid)
    if e and d and piso:
        dx, dy = d[3] * e.scale[0] * k, d[4] * e.scale[0] * k
        if frente in ('+x', '-x'): dx, dy = dy, dx
        hu(mid, x - dx / 2, x + dx / 2, y - dy / 2, y + dy / 2, grupo)
    return e


def medida(mid):
    d = modelo(mid)
    return (d[3], d[4]) if d else (0.5, 0.5)


# ---------------------------------------------------------------- obra: tabiques, puertas, pisos, luces
def cj(eje, al0, al1, pe0, pe1, za, zb, mat):
    if eje == 'h': caja(al0, al1, pe0, pe1, za, zb, mat)
    else: caja(pe0, pe1, al0, al1, za, zb, mat)


def obra_gruesa(E):
    alto = UC['alto']
    mats = {a: (E['bano'] if a in HUMEDOS else E['pared']) for a in AMB}
    for (eje, c, tramos, vanos) in TABIQUES:
        for (a, b, sn, sp) in tramos:
            cortes = sorted((v[0] - v[1] / 2, v[0] + v[1] / 2, v[2]) for v in vanos if v[0] + v[1] / 2 > a and v[0] - v[1] / 2 < b)
            pos = a; piezas = []
            for (va, vb, tipo) in cortes:
                va, vb = max(va, a), min(vb, b)
                if va > pos: piezas.append((pos, va, 0.0))
                if tipo != 'libre': piezas.append((va, vb, DINTEL))
                pos = max(pos, vb)
            if pos < b: piezas.append((pos, b, 0.0))
            for (p0, p1, za) in piezas:
                cj(eje, p0, p1, c - GROSOR / 2, c, za, alto, mats[sn])
                cj(eje, p0, p1, c, c + GROSOR / 2, za, alto, mats[sp])
        for v in vanos:
            ce, an, tipo = v[:3]; a, b = ce - an / 2, ce + an / 2
            # zona de paso a ambos lados del vano
            ZONAS.append(('paso ' + tipo, *(_rect(eje, a, b, c - 0.5, c + 0.5))))
            if tipo == 'libre': continue
            e = GROSOR / 2 + 0.012; mj = 0.035; mp = E['puerta']
            cj(eje, a, a + mj, c - e, c + e, 0, DINTEL, mp); cj(eje, b - mj, b, c - e, c + e, 0, DINTEL, mp)
            cj(eje, a, b, c - e, c + e, DINTEL - mj, DINTEL, mp)
            if tipo == 'puerta':
                bis, abre = v[3], v[4]
                hp = a + mj if bis < 0 else b - mj
                h0, h1 = (hp, hp + 0.04) if bis < 0 else (hp - 0.04, hp)
                p0, p1 = sorted((c + abre * e, c + abre * (e + an - 2 * mj)))
                cj(eje, h0, h1, p0, p1, 0.005, DINTEL - mj - 0.004, mp)
                # manija en las dos caras, del lado libre de la hoja
                q0, q1 = sorted((c + abre * (e + an - 2 * mj - 0.09), c + abre * (e + an - 2 * mj - 0.07)))
                for s in (-1, 1):
                    m0 = (h1 if s > 0 else h0 - 0.05); cj(eje, m0, m0 + 0.05, q0, q1, 1.0, 1.02, E['metal'])
                ZONAS.append(('giro de puerta', *(_rect(eje, a, b, *sorted((c, c + abre * (e + an)))))))
    for (eje, c, a, b, amb, hacia) in FORROS:
        cj(eje, a, b, *sorted((c, c + hacia * 0.01)), 0, alto, mats[amb])
    # pisos por ambiente; los húmedos con su piedra o porcelanato
    for k, A_ in AMB.items():
        if k == 'balcon': continue
        x0, x1, y0, y1 = A_['r']
        caja(max(x0, 0.06), min(x1, 14.97), max(y0, 0.06), min(y1, 10.97), -0.006, 0.0, E['bano_piso'] if k in HUMEDOS else E['piso'])
    # puerta de entrada cerrada sobre la cara del núcleo, con marco
    caja(4.0, 4.05, 1.45, 2.55, 0, DINTEL + 0.05, E['puerta']); caja(4.05, 4.1, 1.5, 2.5, 0.005, DINTEL, E['puerta'])
    caja(4.1, 4.13, 2.38, 2.41, 0.95, 1.25, E['metal'])
    ZONAS.append(('puerta de entrada', 4.0, 4.9, 1.5, 2.5))


def _rect(eje, a, b, p0, p1):
    return (a, b, p0, p1) if eje == 'h' else (p0, p1, a, b)


def luces_unidad():
    for k, A_ in AMB.items():
        if k in ('balcon',): continue
        x0, x1, y0, y1 = A_['r']; w, h = x1 - x0, y1 - y0
        ld = bpy.data.lights.new('l_' + k, 'AREA'); ld.shape = 'RECTANGLE'
        ld.size = w * 0.55; ld.size_y = h * 0.55
        ld.energy = w * h * (14 if A_['vidrio'] else 34); ld.color = (1.0, 0.92, 0.82)
        lo = bpy.data.objects.new('l_' + k, ld); X, Y = W((x0 + x1) / 2, (y0 + y1) / 2)
        lo.location = (X, Y, UC['z'] + UC['alto'] - 0.03); S.collection.objects.link(lo)
        try: lo.visible_camera = False
        except Exception: pass
        # spots embutidos visibles en el cielorraso
        nx, ny = max(1, round(w / 1.6)), max(1, round(h / 1.6))
        for i in range(nx):
            for j in range(ny):
                cilindro(x0 + w * (i + .5) / nx, y0 + h * (j + .5) / ny, 0.035, UC['alto'] - 0.016, UC['alto'] - 0.011, 'luz', n=20)


def cortina(eje, c, a, b, hacia):
    """Cortina de lino recogida junto al vidrio, con pliegues reales y riel."""
    n = max(8, int((b - a) / 0.03)); pts = []
    for k in range(n + 1):
        t = a + (b - a) * k / n
        o = c - hacia * (0.11 + 0.04 * (1 + math.sin(2 * math.pi * (t - a) / 0.16)) / 2)
        pts.append(W(t, o) if eje == 'h' else W(o, t))
    cort.cinta(pts, UC['z'] + 0.015, UC['z'] + UC['alto'] - 0.05, 'cortina', cerrada=False)


def riel(eje, c, a, b, hacia):
    p = c - hacia * 0.13
    cj(eje, a, b, *sorted((p - 0.015, p + 0.015)), UC['alto'] - 0.05, UC['alto'] - 0.01, 'negro_mate')


def cuadro(eje, c, hacia, centro, ancho, alto_, zc, obra, marco):
    """Pintura sobre la pared: eje 'v' = pared x=c; hacia = lado al que mira."""
    a, b = centro - ancho / 2, centro + ancho / 2
    cj(eje, a, b, *sorted((c, c + hacia * 0.035)), zc - alto_ / 2, zc + alto_ / 2, marco)
    cj(eje, a + 0.025, b - 0.025, *sorted((c, c + hacia * 0.037)), zc - alto_ / 2 + 0.025, zc + alto_ / 2 - 0.025, obra)


# ---------------------------------------------------------------- muebles a medida
def sofa(x0, x1, y0, y1, frente, tela, base, grupo, n=3, brazo=0.22, cojines=(), nombre='sofá'):
    R, Wd, D = F(x0, x1, y0, y1, frente); at = OPUESTO[frente]
    hu(nombre, x0, x1, y0, y1, grupo)
    caja(*R(0.06, D - 0.06, 0.06, Wd - 0.06), 0.0, 0.1, base)
    blando(*R(0, D, 0, Wd), 0.1, 0.26, tela, 0.05)
    an = (Wd - 2 * brazo) / n
    for k in range(n):
        v0 = brazo + k * an
        blando(*R(0.31, D - 0.02, v0 + 0.006, v0 + an - 0.006), 0.26, 0.43, tela, 0.07)
        blando(*R(0.25, 0.45, v0 + 0.008, v0 + an - 0.008), 0.43, 0.8, tela, 0.08, incl=0.1, atras=at)
    blando(*R(0, 0.25, 0, Wd), 0.26, 0.74, tela, 0.07)
    blando(*R(0, D, 0, brazo), 0.26, 0.6, tela, 0.08); blando(*R(0, D, Wd - brazo, Wd), 0.26, 0.6, tela, 0.08)
    for (v, mat, g) in cojines:
        blando(*R(0.45, 0.59, v, v + 0.42), 0.44, 0.84, mat, 0.1, giro=g, incl=0.2, atras=at)


def cama(x0, x1, y0, y1, frente, E, grupo, simple=False):
    R, Wd, D = F(x0, x1, y0, y1, frente); at = OPUESTO[frente]
    hu('cama', x0, x1, y0, y1, grupo)
    caja(*R(0.12, D - 0.05, 0.05, Wd - 0.05), 0.0, 0.1, 'negro_mate')
    blando(*R(0.1, D, 0.0, Wd), 0.1, 0.32, E['base_cama'], 0.03)
    blando(*R(0.12, D - 0.02, 0.02, Wd - 0.02), 0.32, 0.54, 'colchon', 0.06)
    blando(*R(0.0, 0.1, -0.04, Wd + 0.04), 0.1, 1.12, E['respaldo'], 0.03)
    blando(*R(0.78, D + 0.02, -0.03, Wd + 0.03), 0.38, 0.575, E['ropa'], 0.05)
    blando(*R(0.72, 0.92, -0.025, Wd + 0.025), 0.52, 0.6, E['ropa'], 0.04)
    n = 1 if simple else 2; m = 0.1; an = (Wd - 2 * m - (n - 1) * 0.04) / n
    for k in range(n):
        v0 = m + k * (an + 0.04)
        blando(*R(0.15, 0.55, v0, v0 + an), 0.54, 0.7, E['ropa2'], 0.07, incl=0.28, atras=at)
    if not simple:
        blando(*R(0.42, 0.6, Wd / 2 - 0.25, Wd / 2 + 0.25), 0.56, 0.86, E['manta'], 0.08, incl=0.22, atras=at)
    blando(*R(D - 0.5, D + 0.015, -0.035, Wd + 0.035), 0.57, 0.6, E['manta'], 0.012)


def mesa_luz(x0, x1, y0, y1, frente, E, grupo):
    R, Wd, D = F(x0, x1, y0, y1, frente)
    hu('mesa de luz', x0, x1, y0, y1, grupo)
    caja(*R(0, D, 0, Wd), 0.16, 0.52, E['madera'])
    caja(*R(0.05, D - 0.05, 0.05, Wd - 0.05), 0.0, 0.16, E['metal'])
    caja(*R(D - 0.001, D + 0.002, 0.03, Wd - 0.03), 0.335, 0.345, 'negro_mate')
    cx, cx2, cy, cy2 = R(D / 2, D / 2, Wd / 2, Wd / 2)
    cilindro(cx, cy, 0.06, 0.52, 0.8, 'ceramica')
    cilindro(cx, cy, 0.15, 0.74, 0.98, 'pantalla_luz')


def placard(x0, x1, y0, y1, frente, E, grupo, nombre='placard'):
    R, Wd, D = F(x0, x1, y0, y1, frente); alto = UC['alto']
    hu(nombre, x0, x1, y0, y1, grupo)
    caja(*R(0, D - 0.02, 0, Wd), 0, alto, E['placard'])
    n = max(2, round(Wd / 0.6)); a = Wd / n
    for k in range(n):
        caja(*R(D - 0.02, D, k * a + 0.002, (k + 1) * a - 0.002), 0.002, alto - 0.004, E['placard'])
        if k % 2 == 0 and k + 1 < n:
            v = (k + 1) * a
            caja(*R(D, D + 0.025, v - 0.035, v - 0.02), 0.85, 1.55, E['metal'])
            caja(*R(D, D + 0.025, v + 0.02, v + 0.035), 0.85, 1.55, E['metal'])


def bajo(x0, x1, y0, y1, frente, E, grupo, pileta=None, anafe=None, alacena=True, hueco=None, nombre='mueble cocina'):
    R, Wd, D = F(x0, x1, y0, y1, frente); alto = UC['alto']
    hu(nombre, x0, x1, y0, y1, grupo)
    caja(*R(0, D - 0.07, 0, Wd), 0, 0.1, 'negro_mate')
    n = max(1, round(Wd / 0.6)); a = Wd / n
    for k in range(n):
        v0, v1 = k * a, (k + 1) * a
        if hueco is not None and hueco - 0.01 <= v0 < hueco + 0.6: continue
        caja(*R(0, D - 0.02, v0, v1), 0.1, 0.88, E['mueble'])
        caja(*R(D - 0.02, D, v0 + 0.002, v1 - 0.002), 0.1, 0.835, E['mueble'])
        caja(*R(D - 0.03, D - 0.019, v0, v1), 0.835, 0.88, 'negro_mate')
    if hueco is not None:
        # lavarropas de carga frontal bajo la mesada
        caja(*R(0.03, D - 0.03, hueco + 0.01, hueco + 0.59), 0.02, 0.86, 'laca_blanca')
        cx, _, cy, _ = R(D - 0.03, D - 0.03, hueco + 0.3, hueco + 0.3)
        blando(*R(D - 0.035, D - 0.01, hueco + 0.1, hueco + 0.5), 0.2, 0.6, 'acero', 0.2)
        blando(*R(D - 0.025, D + 0.0, hueco + 0.13, hueco + 0.47), 0.23, 0.57, 'vitro', 0.17)
        caja(*R(D - 0.032, D - 0.028, hueco + 0.05, hueco + 0.55), 0.72, 0.84, 'pantalla')
    caja(*R(0, D + 0.02, 0, Wd), 0.88, 0.92, E['mesada'])
    if alacena:
        caja(*R(0, 0.015, 0, Wd), 0.92, 1.48, E['mesada'])
        caja(*R(0.015, 0.34, 0, Wd), 1.48, alto, E['mueble'])
        for k in range(n):
            caja(*R(0.34, 0.36, k * a + 0.002, (k + 1) * a - 0.002), 1.482, alto - 0.004, E['mueble'])
        caja(*R(0.24, 0.31, 0.05, Wd - 0.05), 1.468, 1.48, 'luz_suave')
    if pileta is not None:
        v = pileta
        caja(*R(0.13, 0.57, v - 0.37, v + 0.37), 0.92, 0.922, 'acero')
        caja(*R(0.16, 0.54, v - 0.34, v + 0.34), 0.922, 0.923, 'negro_mate')
        caja(*R(0.05, 0.085, v - 0.0175, v + 0.0175), 0.92, 1.3, E['metal'])
        caja(*R(0.05, 0.31, v - 0.0175, v + 0.0175), 1.27, 1.3, E['metal'])
        caja(*R(0.275, 0.31, v - 0.0175, v + 0.0175), 1.17, 1.27, E['metal'])
    if anafe is not None:
        caja(*R(0.05, 0.57, anafe - 0.38, anafe + 0.38), 0.92, 0.925, 'vitro')


def columna(x0, x1, y0, y1, frente, E, grupo, tipo):
    R, Wd, D = F(x0, x1, y0, y1, frente); alto = UC['alto']
    hu('columna ' + tipo, x0, x1, y0, y1, grupo)
    caja(*R(0, D - 0.02, 0, Wd), 0, alto, E['mueble'])
    if tipo == 'horno':
        for (za, zb, mat) in ((0.1, 0.8, E['mueble']), (0.82, 1.42, 'vitro'), (1.44, 1.84, 'vitro'), (1.86, alto - 0.004, E['mueble'])):
            caja(*R(D - 0.02, D, 0.003, Wd - 0.003), za, zb, mat)
        caja(*R(D, D + 0.02, 0.08, Wd - 0.08), 1.36, 1.38, E['metal'])
    else:
        for (za, zb) in ((0.1, 0.95), (0.97, alto - 0.004)):
            caja(*R(D - 0.02, D, 0.003, Wd - 0.003), za, zb, E['mueble'])
        caja(*R(D, D + 0.025, Wd - 0.06, Wd - 0.045), 0.98, 1.7, E['metal'])


def silla(x, y, frente, E, grupo):
    """Silla de comedor: modelo real en el nórdico, a medida en los demás estilos."""
    w, d = 0.48, 0.52
    x0, x1, y0, y1 = (x - w / 2, x + w / 2, y - d / 2, y + d / 2) if frente in ('+y', '-y') else (x - d / 2, x + d / 2, y - w / 2, y + w / 2)
    at = OPUESTO[frente]; R, Wd, D = F(x0, x1, y0, y1, frente)
    hu('silla', x0, x1, y0, y1, grupo)
    pata = E['madera'] if E['letra'] != 'B' else 'bronce'
    for (u, v) in ((0.04, 0.03), (0.04, Wd - 0.065), (D - 0.07, 0.03), (D - 0.07, Wd - 0.065)):
        caja(*R(u, u + 0.035, v, v + 0.035), 0, 0.44, pata)
    tela = {'A': 'boucle', 'B': 'cuero', 'C': 'lino_arena', 'D': 'lana_gris'}[E['letra']]
    if E['letra'] == 'B':
        blando(*R(0.02, D, 0.0, Wd), 0.42, 0.5, tela, 0.035)
        blando(*R(0.0, 0.07, 0.01, Wd - 0.01), 0.48, 0.9, tela, 0.03, incl=0.08, atras=at)
    else:
        caja(*R(0.02, D, 0.0, Wd), 0.42, 0.45, E['madera'])
        blando(*R(0.06, D - 0.02, 0.03, Wd - 0.03), 0.45, 0.5, tela, 0.025)
        for v in (0.03, Wd - 0.065):
            caja(*R(0.04, 0.075, v, v + 0.035), 0.44, 0.84, pata)
        caja(*R(0.035, 0.07, 0.03, Wd - 0.03), 0.66, 0.84 if E['letra'] == 'C' else 0.76, E['madera'])


def comedor(E):
    x0, x1, y0, y1 = 8.85, 9.85, 7.1, 9.3
    hu('mesa comedor', x0, x1, y0, y1, 'comedor')
    if E['letra'] == 'A':
        caja(x0, x1, y0, y1, 0.71, 0.755, 'roble')
        for (lx, ly) in ((x0 + 0.03, y0 + 0.03), (x1 - 0.09, y0 + 0.03), (x0 + 0.03, y1 - 0.09), (x1 - 0.09, y1 - 0.09)):
            caja(lx, lx + 0.06, ly, ly + 0.06, 0, 0.71, 'bronce')
    elif E['letra'] == 'B':
        caja(x0, x1, y0, y1, 0.72, 0.76, 'marmol_oscuro')
        for yy in (y0 + 0.35, y1 - 0.55):
            caja(9.2, 9.5, yy, yy + 0.2, 0, 0.72, 'nogal')
    elif E['letra'] == 'C':
        caja(x0, x1, y0, y1, 0.69, 0.76, 'roble_claro')
        for yy in (y0 + 0.25, y1 - 0.33):
            caja(x0 + 0.12, x1 - 0.12, yy, yy + 0.08, 0, 0.69, 'roble_claro')
        caja(9.31, 9.39, y0 + 0.3, y1 - 0.3, 0.2, 0.28, 'roble_claro')
    else:
        caja(x0, x1, y0, y1, 0.72, 0.755, 'roble_gris')
        for (lx, ly) in ((x0 + 0.05, y0 + 0.05), (x1 - 0.09, y0 + 0.05), (x0 + 0.05, y1 - 0.09), (x1 - 0.09, y1 - 0.09)):
            caja(lx, lx + 0.04, ly, ly + 0.04, 0, 0.72, 'negro_mate')
    d = 0.52
    for y in (7.55, 8.2, 8.85):
        silla(x0 - (d / 2 - 0.1), y, '+x', E, 'comedor')
        silla(x1 + (d / 2 - 0.1), y, '-x', E, 'comedor')
    # luz colgante sobre la mesa
    alto = UC['alto']
    if E['letra'] == 'A':
        P('modern_ceiling_lamp_01', 9.35, 8.2, za=alto - 0.7, alto=0.7, piso=False)
    elif E['letra'] == 'B':
        caja(9.31, 9.39, 7.5, 8.9, 1.58, 1.64, 'negro_mate'); caja(9.32, 9.38, 7.55, 8.85, 1.575, 1.58, 'luz_suave')
        for yy in (7.6, 8.8): caja(9.347, 9.353, yy, yy + 0.006, 1.64, alto, 'negro_mate')
    elif E['letra'] == 'C':
        for yy in (7.65, 8.75):
            cilindro(9.35, yy, 0.2, 1.55, 1.85, 'lino_arena'); cilindro(9.35, yy, 0.17, 1.548, 1.552, 'luz_suave')
            caja(9.347, 9.353, yy - 0.003, yy + 0.003, 1.85, alto, 'negro_mate')
    else:
        blando(9.12, 9.58, 7.97, 8.43, 1.45, 1.91, 'pantalla_luz', 0.22)
        caja(9.347, 9.353, 8.197, 8.203, 1.91, alto, 'negro_mate')


def aparador(E):
    R, Wd, D = F(8.05, 8.5, 9.8, 10.9, '+x')
    hu('aparador', 8.05, 8.5, 9.8, 10.9, 'aparador')
    caja(*R(0.02, D - 0.04, 0.04, Wd - 0.04), 0, 0.12, E['metal'])
    caja(*R(0, D, 0, Wd), 0.12, 0.74, E['madera'])
    for k in range(2):
        caja(*R(D - 0.002, D + 0.002, k * Wd / 2 + 0.003, k * Wd / 2 + 0.006), 0.13, 0.73, 'negro_mate')
    P('ceramic_vase_01' if E['letra'] in 'AC' else 'ceramic_vase_04', 8.27, 10.55, za=0.74, alto=0.42, piso=False)
    for k, mat in enumerate(('libro_a', 'libro_b', 'libro_c')):
        caja(8.12, 8.42, 10.0, 10.24, 0.74 + k * 0.035, 0.772 + k * 0.035, mat)
    cuadro('v', 8.05, 1, 10.35, 0.9, 1.15, 1.55, E['obra'], E['madera'])


def mesa_ratona(E):
    L = E['letra']
    if L == 'A':
        P('coffee_table_round_01', 12.7, 7.85, grupo='living')
        P('ceramic_vase_02', 12.62, 7.8, za=0.42, alto=0.28, piso=False)
    elif L == 'B':
        hu('mesa ratona', 12.05, 13.35, 7.45, 8.25, 'living')
        caja(12.05, 13.35, 7.45, 8.25, 0.3, 0.34, 'marmol_oscuro'); caja(12.2, 13.2, 7.6, 8.1, 0, 0.3, 'nogal')
    elif L == 'C':
        hu('mesa ratona', 12.2, 13.2, 7.35, 8.35, 'living')
        cilindro(12.7, 7.85, 0.5, 0, 0.34, 'travertino_m'); cilindro(12.7, 7.85, 0.47, 0.34, 0.345, 'travertino_m')
        P('ceramic_vase_04', 12.55, 7.8, za=0.345, alto=0.3, piso=False)
    else:
        hu('mesa ratona', 12.0, 13.4, 7.5, 8.2, 'living')
        caja(12.0, 13.4, 7.5, 8.2, 0.25, 0.3, 'roble_gris')
        for (lx, ly) in ((12.06, 7.56), (13.3, 7.56), (12.06, 8.1), (13.3, 8.1)): caja(lx, lx + 0.04, ly, ly + 0.04, 0, 0.25, 'negro_mate')
        P('ceramic_vase_02', 12.4, 7.85, za=0.3, alto=0.22, piso=False)


def estar(E):
    L = E['letra']
    tela = E['tela']
    acento = {'A': 'lino', 'B': 'cuero', 'C': 'terracota', 'D': 'lana_oscura'}[L]
    sofa(11.5, 13.9, 6.05, 6.95, '+y', tela, E['metal'], 'living',
         cojines=((0.32, acento, 0.12), (1.72, 'lino_blanco' if L != 'B' else 'terciopelo', -0.16)))
    caja(11.3, 14.3, 6.75, 9.85, 0.0, 0.012, E['alfombra'])
    mesa_ratona(E)
    if L == 'A':
        P('modern_arm_chair_01', 12.7, 9.3, frente='-y', grupo='living')
        P('mid_century_lounge_chair', 14.25, 8.2, frente='-x', grupo='living')
    elif L == 'B':
        P('mid_century_lounge_chair', 12.7, 9.35, frente='-y', grupo='living')
        P('Ottoman_01', 14.25, 8.0, frente='-x', grupo='living')
    elif L == 'C':
        sofa(12.3, 13.1, 8.95, 9.8, '-y', 'lino_blanco', 'roble_claro', 'living', n=1, brazo=0.12, nombre='butaca')
        P('wicker_basket_02', 14.4, 8.0, grupo='living')
    else:
        sofa(12.3, 13.1, 8.95, 9.8, '-y', 'lana_oscura', 'roble_gris', 'living', n=1, brazo=0.12, nombre='butaca')
        P('Ottoman_01', 14.25, 8.0, frente='-x', grupo='living')
    P('side_table_01', 14.2, 6.5, grupo='living')
    P('pachira_aquatica_01' if L in 'AB' else 'potted_plant_04', 14.4, 10.45, alto=1.9 if L in 'AB' else 1.4, grupo='planta', k=0.12)
    comedor(E); aparador(E)


def cocina(E):
    bajo(9.33, 9.95, 2.05, 3.85, '-x', E, 'cocina', pileta=0.9)
    columna(9.33, 9.95, 3.85, 4.6, '-x', E, 'cocina', 'horno')
    columna(9.33, 9.95, 4.6, 5.35, '-x', E, 'cocina', 'heladera')
    bajo(7.3, 9.33, 2.05, 2.67, '+y', E, 'cocina')
    # isla con mesada en cascada y anafe
    x0, x1, y0, y1 = 7.2, 8.1, 3.25, 4.85
    hu('isla', x0, x1, y0, y1, 'isla')
    caja(x0 + 0.05, x1 - 0.05, y0 + 0.03, y1 - 0.03, 0, 0.1, 'negro_mate')
    caja(x0 + 0.02, x1 - 0.02, y0 + 0.03, y1 - 0.03, 0.1, 0.9, E['isla'])
    caja(x0, x1, y0, y1, 0.9, 0.94, E['mesada'])
    caja(x0, x1, y0, y0 + 0.03, 0, 0.9, E['mesada']); caja(x0, x1, y1 - 0.03, y1, 0, 0.9, E['mesada'])
    caja(7.4, 7.92, 3.67, 4.43, 0.94, 0.945, 'vitro')
    for yy in (3.65, 4.45):
        cilindro(7.65, yy, 0.11, 1.7, 1.95, 'negro_mate' if E['letra'] != 'C' else 'bronce')
        cilindro(7.65, yy, 0.09, 1.695, 1.7, 'luz')
        caja(7.647, 7.653, yy - 0.003, yy + 0.003, 1.95, UC['alto'], 'negro_mate')
    P('ceramic_vase_02', 7.5, 4.65, za=0.94, alto=0.24, piso=False)


def lavadero(E):
    bajo(6.05, 7.95, 0.13, 0.73, '+y', E, 'lavadero', pileta=1.45, hueco=0.0, nombre='mueble lavadero')


def bano_piezas(E, vanit, inodoro, ducha, vidrio_ducha, flor, grupo):
    # vanitory flotante con bacha de apoyo y espejo
    (x0, x1, y0, y1, fr) = vanit
    R, Wd, D = F(x0, x1, y0, y1, fr)
    hu('vanitory', x0, x1, y0, y1, grupo)
    caja(*R(0, D - 0.02, 0, Wd), 0.38, 0.82, E['madera'])
    caja(*R(0, D, 0, Wd), 0.82, 0.85, E['mesada'])
    v = Wd / 2
    blando(*R(0.1, 0.45, v - 0.23, v + 0.23), 0.85, 0.99, 'ceramica', 0.08)
    caja(*R(0.03, 0.065, v - 0.0175, v + 0.0175), 0.85, 1.14, E['metal'])
    caja(*R(0.03, 0.2, v - 0.0175, v + 0.0175), 1.11, 1.14, E['metal'])
    caja(*R(0.0, 0.012, 0.05, Wd - 0.05), 1.0, 1.95, 'espejo')
    caja(*R(0.0, 0.01, 0.03, Wd - 0.03), 1.97, 2.0, 'luz_suave')
    # inodoro suspendido con pulsador
    (xi, yi, fr) = inodoro
    w, d = 0.37, 0.54
    x0, x1, y0, y1 = (xi - w / 2, xi + w / 2, yi, yi + d) if fr == '+y' else (xi - w / 2, xi + w / 2, yi - d, yi) if fr == '-y' else (xi, xi + d, yi - w / 2, yi + w / 2) if fr == '+x' else (xi - d, xi, yi - w / 2, yi + w / 2)
    R, Wd, D = F(x0, x1, y0, y1, fr)
    hu('inodoro', x0, x1, y0, y1, grupo)
    blando(*R(0.0, D, 0.0, Wd), 0.27, 0.41, 'ceramica', 0.13)
    blando(*R(0.03, D - 0.01, 0.01, Wd - 0.01), 0.41, 0.44, 'ceramica', 0.12)
    caja(*R(0.0, 0.012, Wd / 2 - 0.11, Wd / 2 + 0.11), 1.0, 1.15, E['metal'])
    # ducha: vidrio fijo, cabezal de lluvia y rejilla lineal
    (dx0, dx1, dy0, dy1, cab) = ducha
    for (a, b, c, d_) in vidrio_ducha:
        caja(a, b, c, d_, 0.0, 2.0, 'vidrio_ducha')
        caja(a, b, c, d_, 2.0, 2.02, E['metal'])
    hx, hy = cab
    cilindro(hx, hy, 0.15, 2.18, 2.2, E['metal'])
    caja(dx0 + 0.1, dx1 - 0.1, (dy0 + dy1) / 2 - 0.02, (dy0 + dy1) / 2 + 0.02, 0.0, 0.003, 'acero')
    ZONAS.append(('ducha', dx0, dx1, dy0, dy1))
    if flor:
        P('ceramic_vase_04', *flor, za=0.85, alto=0.2, piso=False)


def escritorio(x0, x1, y0, y1, frente, E, grupo):
    R, Wd, D = F(x0, x1, y0, y1, frente)
    hu('escritorio', x0, x1, y0, y1, grupo)
    caja(*R(0, D, 0, Wd), 0.72, 0.75, E['madera'])
    for v in (0.02, Wd - 0.06):
        caja(*R(0.03, D - 0.03, v, v + 0.04), 0, 0.72, E['metal'] if E['letra'] != 'C' else E['madera'])
    cx, _, cy, _ = R(0.15, 0.15, Wd - 0.25, Wd - 0.25)
    cilindro(cx, cy, 0.07, 0.75, 0.77, E['metal']); caja(cx - 0.008, cx + 0.008, cy - 0.008, cy + 0.008, 0.77, 1.15, E['metal'])
    cilindro(cx, cy, 0.09, 1.08, 1.2, 'pantalla_luz')
    for k, mat in enumerate(('libro_b', 'libro_a')):
        a, b, c, d = R(0.08, 0.32, 0.2, 0.42); caja(a, b, c, d, 0.75 + k * 0.03, 0.78 + k * 0.03, mat)
    # silla de trabajo, metida a medias bajo la tapa
    fr_silla = OPUESTO[frente]
    a, b, c, d = R(D, D, Wd / 2, Wd / 2)
    dd = 0.52
    off = dd / 2 - 0.1
    sx_, sy_ = {'+x': (a + off, c), '-x': (a - off, c), '+y': (a, c + off), '-y': (a, c - off)}[frente]
    silla(sx_, sy_, fr_silla, E, grupo)


def dormitorios(E):
    al = UC['alto']
    # ---- suite
    cama(11.6, 13.5, 0.13, 2.28, '+y', E, 'cama')
    mesa_luz(11.0, 11.5, 0.13, 0.58, '+y', E, 'cama'); mesa_luz(13.6, 14.1, 0.13, 0.58, '+y', E, 'cama')
    blando(11.85, 13.25, 2.4, 2.8, 0.0, 0.46, E['respaldo'] if E['letra'] != 'D' else 'lana_gris', 0.04); hu('banqueta', 11.85, 13.25, 2.4, 2.8, 'cama')
    caja(11.0, 14.1, 0.9, 3.6, 0.0, 0.012, E['alfombra'])
    placard(10.05, 10.65, 1.7, 4.4, '+x', E, 'placard')
    R, Wd, D = F(11.4, 13.2, 4.95, 5.35, '-y')
    hu('mueble tv', 11.4, 13.2, 4.95, 5.35, 'tv')
    caja(*R(0, D, 0, Wd), 0.18, 0.5, E['madera']); caja(*R(0.05, D - 0.05, 0.05, Wd - 0.05), 0, 0.18, 'negro_mate')
    caja(11.5, 13.1, 5.3, 5.35, 1.0, 1.9, 'pantalla')
    P('mid_century_lounge_chair' if E['letra'] != 'C' else 'modern_arm_chair_01', 14.25, 4.0, frente='-x', grupo='lectura')
    cilindro(14.65, 4.95, 0.12, 0.0, 0.02, E['metal']); caja(14.64, 14.66, 4.94, 4.96, 0.02, 1.45, E['metal'])
    cilindro(14.65, 4.95, 0.2, 1.38, 1.68, 'pantalla_luz'); hu('lámpara de pie', 14.45, 14.85, 4.75, 5.15, 'lectura')
    cuadro('h', 0.13, 1, 12.55, 1.4, 0.9, 1.75, E['obra'], E['madera'])
    for (a, b) in ((0.25, 0.85), (4.65, 5.3)):
        cortina('v', 14.95, a, b, 1)
    riel('v', 14.95, 0.15, 5.33, 1)
    # ---- dormitorio 2: respaldo contra x=8
    cama(5.85, 7.95, 8.25, 9.85, '-x', E, 'cama')
    mesa_luz(7.5, 7.95, 7.75, 8.2, '-x', E, 'cama'); mesa_luz(7.5, 7.95, 9.9, 10.35, '-x', E, 'cama')
    caja(5.4, 7.6, 7.95, 10.15, 0.0, 0.012, E['alfombra'])
    placard(5.3, 7.95, 6.65, 7.25, '+y', E, 'placard')
    cuadro('v', 7.95, -1, 9.05, 1.1, 0.75, 1.65, E['obra'], E['madera'])
    if E['d2'] == 'butaca':
        sofa(4.12, 4.97, 9.6, 10.45, '+x', E['tela'], E['madera'], 'lectura', n=1, brazo=0.12, nombre='butaca')
        cilindro(4.35, 10.75, 0.12, 0, 0.02, E['metal']); caja(4.34, 4.36, 10.74, 10.76, 0.02, 1.4, E['metal'])
        cilindro(4.35, 10.75, 0.18, 1.33, 1.6, 'pantalla_luz'); hu('lámpara de pie', 4.17, 4.53, 10.57, 10.93, 'lectura')
    else:
        escritorio(4.05, 4.65, 9.1, 10.4, '+x', E, 'escritorio')
    for (a, b) in ((4.15, 4.7), (7.35, 7.9)):
        cortina('h', 10.95, a, b, 1)
    riel('h', 10.95, 4.1, 7.93, 1)
    # ---- dormitorio 3
    t = E['d3']
    placard(0.13, 2.0, 6.65, 7.25, '+y', E, 'placard', nombre='biblioteca' if t == 'escritorio' else 'placard')
    if t == 'doble':
        cama(0.13, 2.23, 8.25, 9.85, '+x', E, 'cama')
        mesa_luz(0.13, 0.58, 7.75, 8.2, '+x', E, 'cama'); mesa_luz(0.13, 0.58, 9.9, 10.35, '+x', E, 'cama')
        caja(0.5, 2.6, 7.95, 10.15, 0.0, 0.012, E['alfombra'])
        escritorio(3.4, 3.95, 8.6, 9.8, '-x', E, 'escritorio')
        cuadro('v', 0.13, 1, 9.05, 1.0, 0.7, 1.65, E['obra'], E['madera'])
    elif t == 'dos camas':
        cama(0.13, 2.18, 7.75, 8.7, '+x', E, 'cama', simple=True)
        cama(0.13, 2.18, 9.75, 10.7, '+x', E, 'cama', simple=True)
        mesa_luz(0.13, 0.58, 8.95, 9.5, '+x', E, 'cama')
        caja(0.6, 2.4, 8.85, 9.6, 0.0, 0.012, E['alfombra'])
        escritorio(3.4, 3.95, 8.6, 9.8, '-x', E, 'escritorio')
        cuadro('v', 0.13, 1, 9.22, 0.6, 0.8, 1.6, E['obra'], E['madera'])
    else:
        escritorio(0.13, 0.83, 8.0, 9.8, '+x', E, 'escritorio')
        sofa(3.1, 3.95, 8.4, 10.4, '-x', E['tela'], E['metal'], 'sofá cama', n=2, brazo=0.18)
        caja(1.5, 2.9, 8.2, 10.4, 0.0, 0.012, E['alfombra'])
        cuadro('v', 3.95, -1, 9.4, 1.2, 0.8, 1.55, E['obra'], E['madera'])
    for (a, b) in ((0.2, 0.75), (3.35, 3.9)):
        cortina('h', 10.95, a, b, 1)
    riel('h', 10.95, 0.15, 3.93, 1)


def hall_y_pasillo(E):
    R, Wd, D = F(5.58, 5.95, 0.5, 1.7, '-x')
    hu('consola', 5.58, 5.95, 0.5, 1.7, 'hall')
    caja(*R(0, D, 0, Wd), 0.72, 0.84, E['madera'])
    caja(*R(0.0, 0.012, 0.1, Wd - 0.1), 1.05, 2.0, 'espejo')
    P('ceramic_vase_01', 5.78, 1.3, za=0.84, alto=0.36, piso=False)
    P('wicker_basket_02', 5.75, 0.9, alto=0.36, piso=False)
    P('potted_plant_04', 4.45, 0.6, alto=1.2, grupo='planta hall', k=0.5)
    cuadro('v', 4.01, 1, 3.6, 1.0, 0.75, 1.6, E['obra'], E['madera'])
    cuadro('v', 0.13, 1, 6.0, 0.7, 0.9, 1.6, E['obra'], E['madera'])


def balcon():
    sx, sy = UC['sx'], UC['sy']
    zb = UC['zb'] - UC['z']
    P('outdoor_table_chair_set_01', 8.6, 12.15, za=zb, piso=False)
    for k in range(3):
        P('planter_box_01', 2.5 + k * 1.6, 12.7, za=zb, frente='+y', piso=False)
    for k in range(3):
        P('planter_box_01', 16.3, 2.5 + k * 2.6, za=zb, frente='-x', piso=False)
    P('potted_plant_04', 14.6, 12.6, za=zb, alto=1.3, piso=False)


def control_unidad():
    malos = []
    def sep(a, b):
        gx = max(a[0], b[0]) - min(a[1], b[1]); gy = max(a[2], b[2]) - min(a[3], b[3])
        return max(gx, gy)   # positivo = separación; negativo = cuánto se meten uno en otro
    H = [(h[0], h[1:5], h[5], h[6]) for h in HUELLAS]
    for n, r, g, a in H:
        ix = AMB[a]['i']
        if r[0] < ix[0] - 0.005 or r[1] > ix[1] + 0.005 or r[2] < ix[2] - 0.005 or r[3] > ix[3] + 0.005:
            malos.append(f'{n} ({a}) se sale del ambiente: x {r[0]:.2f}-{r[1]:.2f} y {r[2]:.2f}-{r[3]:.2f}')
        for z in ZONAS:
            if sep(r, z[1:5]) < 0: malos.append(f'{n} ({a}) pisa {z[0]}')
    for i, (n, r, g, a) in enumerate(H):
        for (n2, r2, g2, a2) in H[i + 1:]:
            if a != a2: continue
            d = sep(r, r2); m = -0.16 if (g and g == g2) else 0.45
            if d < m: malos.append(f'{n} y {n2} ({a}): {d:.2f} m (mínimo {m})')
    for k, A_ in AMB.items():
        if not A_['cam'] or not A_['i']: continue
        cx, cy = A_['cam']; ix = A_['i']
        if not (ix[0] + 0.2 < cx < ix[1] - 0.2 and ix[2] + 0.2 < cy < ix[3] - 0.2): malos.append(f'cámara de {k} pegada a la pared')
        for n, r, g, a in H:
            d = math.hypot(max(r[0] - cx, 0, cx - r[1]), max(r[2] - cy, 0, cy - r[3]))
            if d < 0.35: malos.append(f'{n} a {d:.2f} m de la cámara de {k}')
    for m in malos: print('CHOQUE', m)
    if malos:
        raise SystemExit('control de choques: ' + str(len(malos)) + ' problemas, no se renderiza')
    print('control de choques OK:', len(H), 'muebles,', len(ZONAS), 'zonas de paso', flush=True)


def unidad_completa(f, u, sx, sy, z0, z1):
    letra = _letra(f, u)
    E = dict(ESTILOS[letra]); E.update(VARIANTE[(f, u)]); E['letra'] = letra
    HUELLAS.clear(); ZONAS.clear()
    UC.update(sx=sx, sy=sy, z=z0 + 0.006, alto=z1 - (z0 + 0.006), zb=zp(f), estilo=E)
    UC['amb'] = 'estar'; obra_gruesa(E); luces_unidad()
    UC['amb'] = 'estar'; estar(E)
    UC['amb'] = 'cocina'; cocina(E)
    UC['amb'] = 'lavadero'; lavadero(E)
    UC['amb'] = 'banosuite'; bano_piezas(E, (8.1, 9.3, 1.45, 1.95, '-y'), (9.5, 0.13, '+y'),
                                         (8.05, 9.0, 0.13, 1.1, (8.45, 0.45)), [(8.97, 8.98, 0.13, 0.85)], (8.3, 1.65), 'baño')
    UC['amb'] = 'bano'; bano_piezas(E, (2.6, 3.9, 4.01, 4.5, '+y'), (1.58, 4.01, '+y'),
                                    (0.13, 1.05, 4.01, 5.35, (0.55, 4.6)), [(1.04, 1.05, 4.01, 4.95)], (3.6, 4.2), 'baño')
    _dormitorios_por_ambiente(E)
    UC['amb'] = 'hall'; hall_y_pasillo(E)
    balcon()
    control_unidad()
    return E


def _dormitorios_por_ambiente(E):
    # cada mueble queda anotado en su ambiente según dónde cae su centro
    n0 = len(HUELLAS)
    UC['amb'] = 'suite'; dormitorios(E)
    for i in range(n0, len(HUELLAS)):
        h = HUELLAS[i]; cx, cy = (h[1] + h[2]) / 2, (h[3] + h[4]) / 2
        for k in ('suite', 'dorm2', 'dorm3'):
            x0, x1, y0, y1 = AMB[k]['r']
            if x0 <= cx <= x1 and y0 <= cy <= y1:
                HUELLAS[i] = h[:6] + (k,); break


def ficha_json(f, u):
    sx, sy = UNIDADES[u]
    letra = 'ABCD'[('ABCD'.index(u) + (f - 6)) % 4]
    amb = []
    for k, A_ in AMB.items():
        if not A_['cam']: continue
        x0, x1, y0, y1 = A_['r']
        m2 = (x1 - x0) * (y1 - y0) if k != 'balcon' else 15 * 2.2 + 2.2 * 11
        amb.append(dict(id=k, nombre=A_['nombre'], m2=round(m2, 1), cam=list(A_['cam']),
                        pasos=[dict(a=a, x=x, y=y) for (a, x, y) in PASOS[k]]))
    return dict(unidad=f'{f}{u}', estilo=ESTILOS[letra]['nombre'], sx=sx, sy=sy, ambientes=amb)
