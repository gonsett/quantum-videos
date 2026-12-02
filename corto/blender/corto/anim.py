"""Animación: pulsaciones del teclado y un actor con poses nombradas (saltar, caminar, trotar, sentarse, cortar).
Los cuadros son globales (1 al último de la pieza). La coreografía de cada historia va en historia.py."""
import json
import math
from . import kb_layout as kb
from . import laptop as lp
from .common import key
from .personaje import HIP, SIT_DROP, SIT_TORSO

R = math.radians
PARTS = ('root', 'body', 'torso', 'head', 'armL', 'armR', 'legL', 'legR')


def type_text(laptop, typing_path):
    """Baja la tecla de cada carácter en el cuadro que dice typing.json (el mismo archivo que usa la pantalla)."""
    with open(typing_path, encoding='utf-8') as fh:
        data = json.load(fh)
    used = {}
    for item in data:
        kid = kb.key_for_char(item['char'])
        obj = laptop['keys'].get(kid)
        if obj is None:
            continue
        f = int(item['frame'])
        lp.press(obj, f, laptop['key_z'], hold=0 if used.get(kid, -99) >= f - 4 else 1)
        used[kid] = f


def yaw_to(p0, p1):
    """Giro (grados) para mirar de p0 hacia p1. Frente del muñeco = -Y local."""
    return math.degrees(math.atan2(p1[0] - p0[0], -(p1[1] - p0[1])))


def _fcurves(rig):
    for name in PARTS:
        ad = rig[name].animation_data
        if ad and ad.action:
            for fc in ad.action.fcurves:
                yield fc


def bake(rig, f0, f1):
    """Congela: deja una clave por cuadro entre f0 y f1 y borra el resto. Usarlo ANTES de reanimar lo que sigue,
    así los cuadros ya aprobados no cambian y no hay que volver a renderizarlos."""
    for fc in list(_fcurves(rig)):
        vals = [fc.evaluate(f) for f in range(f0, f1 + 1)]
        fc.keyframe_points.clear()
        fc.keyframe_points.add(len(vals))
        for i, v in enumerate(vals):
            kp = fc.keyframe_points[i]
            kp.co = (f0 + i, v)
            kp.interpolation = 'LINEAR'
        fc.update()


class Actor:
    """Envoltorio del rig con poses nombradas. Frente del muñeco = -Y local (yaw 180 mira hacia +Y)."""

    sitting = False

    def __init__(self, rig):
        self.r = rig

    def pose(self, f, arm_l=(0, 0), arm_r=(0, 0), leg_l=0.0, leg_r=0.0, head=(0, 0, 0), lean=0.0):
        """arm = (adelante, al costado) en grados; leg = adelante; head = (cabeceo, ladeo, giro); lean = torso."""
        r = self.r
        base = 90.0 if self.sitting else 0.0
        key(r['armL'], f, rot=(R(-arm_l[0]), R(-arm_l[1]), 0))
        key(r['armR'], f, rot=(R(-arm_r[0]), R(arm_r[1]), 0))
        key(r['legL'], f, rot=(R(-(leg_l + base)), 0, 0))
        key(r['legR'], f, rot=(R(-(leg_r + base)), 0, 0))
        key(r['head'], f, rot=(R(head[0]), R(head[1]), R(head[2])))
        key(r['torso'], f, rot=(R(lean), 0, 0), loc=(0, 0, HIP - (SIT_TORSO if self.sitting else 0.0)))

    def place(self, f, loc, yaw=None, tilt=None):
        root = self.r['root']
        rot = None
        if yaw is not None or tilt is not None:
            cur = root.rotation_euler
            rot = (cur.x, R(tilt) if tilt is not None else cur.y, R(yaw) if yaw is not None else cur.z)
        key(root, f, loc=loc, rot=rot)

    def squash(self, f, s):
        """s<1 aplasta, s>1 estira (conserva volumen a ojo)."""
        k = 1.0 / math.sqrt(s)
        key(self.r['body'], f, scale=(k, k, s))

    def full(self, f, loc, yaw, **pose):
        """Estado completo: todo lo que no se nombra vuelve a neutro."""
        z = loc[2] - (SIT_DROP if self.sitting else 0.0)
        key(self.r['root'], f, loc=(loc[0], loc[1], z), rot=(0, 0, R(yaw)))
        key(self.r['body'], f, scale=(1, 1, 1))
        self.pose(f, **pose)

    def cut(self, f, loc, yaw, sitting=False, **pose):
        """Cambio de toma: el estado viejo se sostiene hasta f-1 (clave CONSTANT) y el nuevo arranca en f-0,5.
        Así el desenfoque de movimiento no dibuja una estela entre las dos posiciones."""
        for fc in list(_fcurves(self.r)):
            kp = fc.keyframe_points.insert(f - 1, fc.evaluate(f - 1))
            kp.interpolation = 'CONSTANT'
        self.sitting = sitting
        self.full(f - 0.5, loc, yaw, **pose)
        self.full(f, loc, yaw, **pose)

    def hop(self, f0, p0, p1, height=0.05, air=10, yaw=None, arms=55, settle=True):
        """Salto con anticipación, estirón en el aire y rebote al caer. Devuelve el cuadro de aterrizaje."""
        self.place(f0 - 6, p0, yaw=yaw)
        self.squash(f0 - 6, 1.0)
        self.squash(f0 - 1, 0.80)
        self.pose(f0 - 6)
        self.pose(f0 - 1, arm_l=(-25, 8), arm_r=(-25, 8), lean=8)
        self.place(f0, p0)
        mid = tuple((p0[i] + p1[i]) / 2 for i in range(3))
        self.place(f0 + air // 2, (mid[0], mid[1], max(p0[2], p1[2]) + height))
        self.squash(f0 + 2, 1.14)
        self.pose(f0 + air // 2, arm_l=(20, arms), arm_r=(20, arms), leg_l=18, leg_r=-12, lean=-4)
        land = f0 + air
        self.place(land, p1)
        self.squash(land - 1, 1.08)
        self.squash(land + 2, 0.78)
        self.squash(land + 6, 1.04)
        self.squash(land + 9, 1.0)
        self.pose(land + 2, arm_l=(-10, 20), arm_r=(-10, 20), lean=6)
        if settle:
            self.pose(land + 9)
        return land

    def walk(self, f0, f1, p0, p1, yaw=None):
        self._steps(f0, f1, p0, p1, yaw, step=4, swing=26, lean=0, up=0.0015)

    def run(self, f0, f1, p0, p1, step=3, swing=34, lean=9):
        """Trote: pasos cada `step` cuadros, con rebote y brazos."""
        self._steps(f0, f1, p0, p1, None, step=step, swing=swing, lean=lean, up=0.003)

    def _steps(self, f0, f1, p0, p1, yaw, step, swing, lean, up):
        yaw = yaw_to(p0, p1) if yaw is None else yaw
        n = max(2, round((f1 - f0) / step))
        for i in range(n + 1):
            t = i / n
            f = f0 + round((f1 - f0) * t)
            lift = up if i % 2 else 0.0
            self.place(f, tuple(p0[k] + (p1[k] - p0[k]) * t + (lift if k == 2 else 0.0) for k in range(3)), yaw=yaw)
            s = 0 if i in (0, n) else (swing if i % 2 else -swing)
            self.pose(f, leg_l=s, leg_r=-s, arm_l=(-s * 0.9, 6), arm_r=(s * 0.9, 6), head=(-4 if lean else 0, 0, 0),
                      lean=0 if i in (0, n) else lean)

    def turn(self, f0, f1, loc, y0, y1):
        self.place(f0, loc, yaw=y0)
        self.place(f1, loc, yaw=y1)

    def sit(self, f, loc, yaw, **pose):
        """Se sienta en `loc` (apoya bien: un muñeco rígido acostado de lado queda con partes flotando)."""
        self.sitting = True
        self.full(f, loc, yaw, **pose)

    def stand(self, f, loc, yaw, **pose):
        self.sitting = False
        self.full(f, loc, yaw, **pose)
