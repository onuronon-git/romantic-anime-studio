"""People as solid bodies in space, in metres and natural proportions. They walk and run on their own feet: every step is planned, a foot that stands does not
slide, it lands on the heel and leaves over the toes; knees and hips follow from the true lengths of the legs (measured by check feet_hold)."""
import math
import numpy as np
from manim import Animation, Group, linear, smooth
from .solids import Ball, Box, Mesh, Ring, Tube, Way, X, Y, Z, grid_faces, lathe, loft, weld
from .vehicles import O, fuse, turn

unit = lambda v: v / max(np.linalg.norm(v), 1e-12)
soft = lambda x: (lambda t: t * t * (3 - 2 * t))(np.clip(x, 0., 1.))
SKINS = {'light': '#F0C6A4', 'medium': '#C98F66', 'dark': '#7A4B31', 'tan': '#DDA77E'}
LOOKS_ = {'man': dict(height=1.78, shoulder=.190, hip=.158, waist=.146, chest=.116, shirt='#2F6DB5', trousers='#2B3242', hair='#2A1D16', style='short'),
          'woman': dict(height=1.67, shoulder=.166, hip=.166, waist=.122, chest=.112, shirt='#C8453B', trousers='#2A3A57', hair='#3A2318', style='long'),
          'child': dict(height=1.25, shoulder=.158, hip=.150, waist=.142, chest=.110, shirt='#F2B134', trousers='#3A6EA5', hair='#5A3A22', style='short')}


def pch(x, y):
    from scipy.interpolate import PchipInterpolator
    return PchipInterpolator(x, y)


def ring(n, power=2.3):
    a = np.linspace(0, 2 * np.pi, n + 1)
    c, s = np.cos(a), np.sin(a)
    e = 2 / power
    return np.sign(c) * np.abs(c) ** e, np.sign(s) * np.abs(s) ** e


class Skin(Mesh):
    """A closed tube of rows: its points are set anew for every pose, its triangles stay."""

    def __init__(s, rows, n, **k):
        s.shape_ = rows, n + 1
        F = grid_faces(rows + 1, n)
        Q = (rows + 2) * (n + 1)
        super().__init__(np.zeros((Q, 3)), F, np.stack([np.repeat(np.linspace(0, 1, rows + 2), n + 1), np.tile(np.linspace(0, 1, n + 1), rows + 2)], 1), **k)

    def normals(s):
        """The seam of the tube is one line: both sides share their light."""
        fresh = getattr(s, '_n', None) and s._n[0] == hash(s.points.tobytes())
        n = super().normals()
        if not fresh:
            q = n.reshape(-1, s.shape_[1], 3)
            q[:, 0] = q[:, -1] = [unit(v) for v in q[:, 0] + q[:, -1]]
            q[0], q[-1] = unit(q[0].mean(0)), unit(q[-1].mean(0))
        return n

    def rows(s, C, A, B):
        """C: middles, A, B: half axes (rows x 3)."""
        a = np.linspace(0, 2 * np.pi, s.shape_[1])
        Q = C[:, None] + A[:, None] * np.cos(a)[None, :, None] + B[:, None] * np.sin(a)[None, :, None]
        s.points = np.concatenate([np.repeat(C[:1], s.shape_[1], 0)[None], Q, np.repeat(C[-1:], s.shape_[1], 0)[None]]).reshape(-1, 3)


def bent(a, b, c, m, round_=.07):
    """The middle line of a limb: two bones and a joint with a soft bend. Gives points and shares of the length."""
    u, v = b - a, c - b
    l1, l2 = np.linalg.norm(u), np.linalg.norm(v)
    t = np.linspace(0, 1, m) * (l1 + l2)
    r = min(round_, l1 * .45, l2 * .45)
    p, q = b - u / l1 * r, b + v / l2 * r
    w = np.clip((t - (l1 - r)) / (2 * r), 0, 1)[:, None]
    P = np.where((t < l1 - r)[:, None], a + u / l1 * t[:, None], np.where((t > l1 + r)[:, None], c - v / l2 * (l1 + l2 - t)[:, None], (1 - w) ** 2 * p + 2 * w * (1 - w) * b + w * w * q))
    return P, t / (l1 + l2)


def two_bones(a, c, l1, l2, toward):
    """The joint between a and c for bones of these lengths, bent towards a direction. Also moves c if it is out of reach."""
    d = c - a
    l = np.linalg.norm(d)
    m = min(l, (l1 + l2) * .9995)
    d = d / max(l, 1e-9)
    c = a + d * m
    x = (l1 * l1 - l2 * l2 + m * m) / (2 * m)
    h = math.sqrt(max(l1 * l1 - x * x, 0.))
    e = toward - d * (toward @ d)
    return a + d * x + unit(e) * h, c


class Head:
    """The shape of the head: half width, front and back at every height. The middle of the head is (0, 0, 0), it looks along +X."""
    z = np.array([-.118, -.110, -.092, -.065, -.030, .005, .035, .065, .092, .108, .117])
    wide = pch(z, [.004, .026, .042, .056, .066, .0725, .0755, .0735, .058, .036, .004])
    front = pch(z, [.062, .080, .0885, .0885, .0885, .0880, .0925, .0885, .070, .045, .004])
    back = pch(z, [-.030, -.015, .015, .052, .078, .093, .099, .096, .076, .047, .004])

    @classmethod
    def at(s, a, z):
        c, q = np.cos(a), np.sin(a)
        d = np.where(c >= 0, s.front(z), s.back(z))
        e = 2 / 2.25
        return np.stack([d * np.sign(c) * np.abs(c) ** e, s.wide(z) * np.sign(q) * np.abs(q) ** e, z * np.ones_like(c)], -1)

    @classmethod
    def face(s, y, z, out=0.):
        """The point of the face at this side and height."""
        w = float(s.wide(z))
        return np.array([float(s.front(z)) * max(1 - (abs(y) / w) ** 2.25, 0) ** (1 / 2.25) + out, y, z])


def head(skin, hair, style, glasses, lips):
    g, n = Group(), 72
    a = np.linspace(0, 2 * np.pi, n + 1)
    zz = -.118 + .235 * (1 - np.cos(np.linspace(0, np.pi, 80))) / 2
    A, H = np.meshgrid(a, zz, indexing='ij')
    A, H = A.T, H.T
    P = Head.at(A, H)
    F = grid_faces(len(zz) - 1, n)
    g.add(weld(Mesh(P.reshape(-1, 3), F, color=skin, material='satin')))
    nose = [(.012, .0055, .083, .0905), (.0, .0068, .082, .0965), (-.014, .0088, .080, .1035), (-.0245, .0125, .078, .1075), (-.031, .0120, .078, .1035), (-.036, .0060, .080, .0930)]
    t = np.linspace(0, 2 * np.pi, 21)
    Q = [np.stack([(b + f) / 2 + (f - b) / 2 * np.cos(t), w * np.sin(t), np.full(21, z)], 1) for z, w, b, f in nose]
    g.add(weld(Mesh(np.array([np.repeat(Q[0].mean(0)[None], 21, 0), *Q, np.repeat(Q[-1].mean(0)[None], 21, 0)]).reshape(-1, 3), grid_faces(len(Q) + 1, 20), color=skin, material='satin')))
    for y in (-1, 1):
        e = Head.face(y * .0305, .008)
        ball = lambda r, col, at, m='gloss', sq=(1, 1, 1): Ball(r, 24, color=col, material=m).apply_function(lambda p: p * np.array(sq)).shift(at)
        g.add(ball(.0148, '#F7F4EF', e + [-.0068, 0, 0], sq=(.8, 1.08, .74)), ball(.0066, '#3B2A20', e + [.0046, -y * .001, 0], sq=(.35, 1, 1)), ball(.0018, '#FFFFFF', e + [.0068, -y * .001 + .002, .0028]))
        lid = Tube(lambda t, y=y: Head.face(y * (.0145 + .0325 * t), .0085 + .0105 * math.sin(math.pi * (t * .92 + .04)), .0022), .0022, 8, 20, color=skin, material='satin')
        brow = Tube(lambda t, y=y: Head.face(y * (.0125 + .036 * t), .0315 + .0052 * math.sin(math.pi * (.25 + t * .62)), .0012), .0030, 8, 20, color=hair, material='matte')
        g.add(lid, brow)
        g.add(ball(.021, skin, [-.006, y * .0745, -.004], 'satin', (.62, .32, 1.12)))
        if glasses:
            g.add(Ring(.0215, .0016, 40, color='#15171B', material='gloss').rotate(math.pi / 2, axis=Y).move_to(e + [.017, y * .001, 0]), Tube(lambda t, y=y: np.array([e[0] + .017 - t * (e[0] + .017 + .004), y * (.052 + .024 * min(1, t * 3) + .001), .004]), .0015, 6, 16, color='#15171B', material='gloss'))
    if glasses:
        g.add(Tube(lambda t: Head.face(-.0095 + .019 * t, .010 + .003 * math.sin(math.pi * t), .016), .0015, 6, 10, color='#15171B', material='gloss'))
    g.add(Tube(lambda t: Head.face(-.0205 + .041 * t, -.0600 - .0030 * math.sin(math.pi * t) + .0012 * math.cos(4 * math.pi * t), .0008), .0026, 8, 30, color=lips, material='satin'))
    if style != 'bald':                                                     # the hair is the skull itself, a little larger where hair grows
        q = np.abs((A + np.pi) % (2 * np.pi) - np.pi)                       # 0 = nose, pi = back of the head
        long_ = style in ('long', 'bun')
        line = np.interp(q, [0, .55, .95, 1.25, 1.55, 1.8, 2.3, np.pi], [.070, .068, .050, .020 if not long_ else -.02, -.012 if not long_ else -.045, -.035, -.062, -.068])
        k = soft((H - line) / .018)
        t_ = {'short': .013, 'long': .014, 'bun': .010}[style] * k * (1 + .35 * soft((H - .05) / .05)) - .004 * (1 - k)
        t_ = t_ + .0022 * k * np.sin(A * 17 + 2.5 * np.sin(H * 60)) * (H < .105)
        D = P - [0, 0, .01]
        D /= np.linalg.norm(D, axis=-1, keepdims=True)
        g.add(weld(Mesh((P + D * t_[..., None]).reshape(-1, 3), F, color=hair, material='matte')))
        if style == 'long':
            R = np.array([(.05, -.050, .074, .058), (.0, -.058, .086, .062), (-.06, -.064, .088, .055), (-.12, -.072, .086, .044), (-.18, -.080, .078, .036), (-.225, -.084, .060, .026), (-.24, -.084, .034, .014)])
            z = np.linspace(.05, -.24, 30)
            cx, w, d = (pch(R[::-1, 0], R[::-1, i])(z) for i in (1, 2, 3))
            b = np.linspace(0, 2 * np.pi, 49)
            wave = 1 + .035 * np.cos(b * 13)
            Q = np.stack([cx[:, None] + d[:, None] * np.cos(b) * wave, w[:, None] * np.sin(b) * wave, np.repeat(z[:, None], 49, 1)], 2)
            Q = np.concatenate([np.repeat(Q[0].mean(0)[None], 49, 0)[None], Q, np.repeat(Q[-1].mean(0)[None], 49, 0)[None]])
            g.add(weld(Mesh(Q.reshape(-1, 3), grid_faces(len(Q) - 1, 48), color=hair, material='matte')))
        if style == 'bun':
            g.add(Ball(.036, 32, color=hair, material='matte').shift([-.108, 0, .055]))
    return fuse(g)


BAR = np.array([0, -.031, -.086])                                         # where a bar lies in a closed hand (side 1)


def hand(skin, side, closed=False):
    """A relaxed hand below the wrist: palm, four curled fingers, thumb. It hangs along -Z, the palm looks to the body (side -1 = right hand).
    closed: the fingers go round a bar along X."""
    g = Group(loft([(-.004, .026, -.020, .020, 2.2), (.03, .036, -.016, .016, 2.6), (.07, .041, -.014, .014, 2.8), (.088, .038, -.010, .011, 2.6)], 24, color=skin, material='satin').rotate(math.pi / 2, axis=Y, about_point=O).rotate(math.pi / 2, axis=Z, about_point=O))
    g.apply_function(lambda p: np.array([p[1], p[0], p[2]]) if False else p)
    G = Group(*g)
    for i, (x, l) in enumerate(((.029, .062), (.010, .070), (-.010, .066), (-.028, .052))):
        def bend(t, x=x, l=l):
            if closed:
                a, q = -.25 + 3.9 * t * (l / .066), .0262
                return np.array([x, side * (BAR[1] + q * math.cos(a)), BAR[2] - q * math.sin(a)])
            a = 1.05 * t * t
            return np.array([x * (1 - .12 * t), -side * l * .55 * a * t, -.080 - l * t * (1 - .22 * t * t)])
        G.add(Tube(bend, .0086, 10, 12, color=skin, material='satin'), Ball(.0086, 12, color=skin, material='satin').shift(bend(1.)))
    th = (lambda t: np.array([.030 + .008 * math.sin(t * 3), side * (-.006 - .050 * t), -.026 - .046 * t + .010 * t * t])) if closed else lambda t: np.array([.024 + .032 * math.sin(t * 1.5), -side * (.004 + .014 * t), -.022 - .062 * t])
    G.add(Tube(th, .0098, 10, 10, color=skin, material='satin'), Ball(.0098, 12, color=skin, material='satin').shift(th(1.)))
    return fuse(G)


def shoe(color, sole):
    R = [(-.082, .020, .012, .058, 2.2), (-.074, .032, .004, .078, 2.5), (-.045, .038, .001, .100, 2.5), (-.005, .038, .001, .104, 2.4), (.035, .040, .001, .090, 2.4), (.075, .045, .001, .068, 2.5), (.115, .049, .001, .056, 2.6), (.155, .046, .003, .050, 2.5), (.185, .034, .008, .040, 2.3), (.198, .016, .014, .031, 2.1)]
    from .solids import smooth_rows
    top = loft([tuple(r) for r in smooth_rows(R, 4)], 32, color=color, material='satin')
    b = smooth_rows([(x, w + .004, 0., .020, 6.) for x, w, *_ in R], 4)
    return fuse(Group(top, loft([tuple(r) for r in b], 32, color=sole, material='matte')))


class Person(Group):
    """look: 'man', 'woman', 'child'; every colour, the height (m), hair ('short', 'long', 'bun', 'bald'), glasses and dress can be set.
    Stands on z = 0, looks along +X. place(pos, yaw). Animations: Walk, PointAt, LookAt, Wave, Relax."""

    def __init__(s, look='man', height=None, skin='light', shirt=None, trousers=None, hair=None, style=None, shoes='#20242B', glasses=False, dress=None, coat=None, scale=1., **k):
        super().__init__(**k)
        L = LOOKS_[look]
        s.kind = L
        s.size, s.tall = scale, height or L['height']
        s.f = f = s.tall / 1.75                                           # all lengths grow with the height
        skin, hair = SKINS.get(skin, skin), hair or L['hair']
        shirt, trousers = coat or shirt or dress or L['shirt'], trousers or L['trousers']
        child = look == 'child'
        s.kopf = 1.0 if not child else 1.22                                 # a child has a larger head and shorter legs
        s.thigh, s.shin, s.ankle = (.43, .43, .085) if not child else (.395, .395, .085)
        s.hip, s.arm, s.fore = L['hip'] * .52, .285, .255
        s.dress = dress is not None
        lips = {'light': '#B5695C', 'tan': '#A85F50'}.get(skin, None) or shade(skin, .68)
        s.head_ = head(skin, hair, style or L['style'], glasses, lips)
        s.head_.scale(s.kopf, about_point=O)
        s.torso = Skin(40, 48, color=shirt, material='matte')
        s.pelvis = Skin(16, 48, color=trousers, material='matte')
        s.neck = Skin(10, 28, color=skin, material='satin')
        s.legs = [Skin(44, 28, color=trousers if dress is None else skin, material='matte' if dress is None else 'satin') for _ in range(2)]
        s.arms = [Skin(40, 24, color=shirt, material='matte') for _ in range(2)]
        s.hands = [hand(skin, q) for q in (1, -1)]
        s.shoes = [shoe(shoes, '#E9ECF1' if shoes not in ('#FFFFFF', 'white') else '#B9C0CC') for _ in range(2)]
        s.skirt = Skin(30, 56, color=dress, material='matte') if dress else None
        s.coat = Skin(24, 56, color=coat, material='matte') if coat else None
        s.add(s.torso, s.pelvis, s.neck, *s.legs, *s.arms, s.head_, *s.hands, *s.shoes, *([s.skirt] if dress else []), *([s.coat] if coat else []))
        s.fist = [[m.points.copy() for m in hand(skin, q, True).get_family() if len(m.points)] for q in (1, -1)]
        s.rest = [[m.points.copy() for m in q.get_family() if len(m.points)] for q in (s.head_, *s.hands, *s.shoes)]
        s.pos, s.yaw = np.zeros(3), 0.
        s.reach = [None, None]                                              # where a hand points: (place, share, reaches it)
        s.gaze = None                                                       # (place, share)
        s.swing_, s.way = 0., 0.
        s.place((0, 0, 0))

    # ---- standing
    stand_h = property(lambda s: s.thigh + s.shin + s.ankle - .006)

    def feet_at(s, pos, yaw):
        """Both feet beside each other, toes a little outwards."""
        k, out = s.f * s.size, []
        for q in (1, -1):
            out.append(dict(p=pos + turn(yaw, 'z') @ np.array([-.03, q * s.hip * 1.02, 0]) * k, yaw=yaw + q * .12, pitch=0., toe=0., heel=0.))
        return out

    def place(s, pos, yaw=0., way=None, **k):
        """Stands here, yaw in radians (0 = looks along +X)."""
        s.pos, s.yaw = np.asarray(pos, float), yaw
        s.feet = s.feet_at(s.pos, yaw)
        s.body = dict(o=s.pos + [0, 0, 0], h=s.stand_h, yaw=yaw, twist=0., lean=0., roll=0., side=0., arm=[0., 0.], elbow=[.22, .22], turn=0.)
        return s.pose()

    def pose(s):
        """Builds the body from s.body and s.feet."""
        k, b = s.f * s.size, s.body
        R = turn(b['yaw'], 'z')
        Rp = R @ turn(-b['turn'], 'z') @ turn(b['roll'], 'x')               # pelvis
        Rc = R @ turn(b['twist'], 'z') @ turn(b['lean'], 'y') @ turn(b.get('sway', 0.), 'x')      # chest
        P0 = b['o'] + R @ np.array([0, b['side'], 0]) * k + [0, 0, b['h'] * k]
        s.P0, s.Rc = P0, Rc
        V = lambda M, *q: P0 + M @ np.array(q, float) * k
        # legs first: they carry the pelvis
        knees = []
        s.hips = []
        for i, (q, foot) in enumerate(zip((1, -1), s.feet)):
            Rf = turn(foot['yaw'], 'z') @ turn(foot['pitch'], 'y')
            hip = P0 + Rp @ np.array([0, q * s.hip, 0]) * k
            A = s.sole_to_ankle(foot, Rf, k)
            fwd = unit(turn(foot['yaw'], 'z') @ X * .6 + R @ X * .4) + (R @ Y) * q * .10
            knee, A = two_bones(hip, A, s.thigh * k, s.shin * k, fwd)
            s.hips.append((hip, knee, A))
            knees.append((knee, A))
            C, t = bent(hip + [0, 0, .02 * k], knee, A + [0, 0, -.004 * k], 44)
            T = np.gradient(C, axis=0)
            T /= np.linalg.norm(T, axis=1)[:, None]
            e = np.cross(T, fwd)
            e /= np.linalg.norm(e, axis=1)[:, None]
            g = np.cross(e, T)
            if s.dress:
                w = np.interp(t, [0, .2, .44, .52, .66, .85, 1.], [.080, .070, .050, .047, .051, .036, .034])
                d, back = w * np.interp(t, [0, .5, .7, 1], [1., 1.02, 1.12, 1.1]), np.interp(t, [0, .55, .68, .85, 1], [0, 0, .008, .002, 0])
            else:
                w = np.interp(t, [0, .06, .22, .48, .60, .75, 1.], [.074, .083, .080, .064, .063, .060, .058])
                d, back = w * np.interp(t, [0, .3, 1], [1.06, 1.04, 1.1]), 0. * t
            if s.skirt is not None or s.coat is not None:                   # what the cloth hides is drawn thinner, so that it never pokes through
                hide = .35 + .65 * soft((P0[2] - (.38 if s.skirt is not None else .31) * k - C[:, 2]) / (.05 * k))
                w, d = w * hide, d * hide
            s.legs[i].rows(C - g * back[:, None] * k, e * w[:, None] * k, g * d[:, None] * k)
            toe = s.toe_bend(s.rest[3 + i], foot['toe'])
            put(s.shoes[i], [(p * k) @ Rf.T + A - Rf @ np.array([0, 0, s.ankle]) * k for p in toe])
        # pelvis and chest: one spine that bends and twists between both
        H = s.kind
        rows = np.array([(-.075, H['hip'] * .72, .078, 0), (-.03, H['hip'] * .97, .102, -.004), (.02, H['hip'], .108, -.006), (.09, (H['hip'] + H['waist']) / 2 * 1.01, .102, -.002), (.18, H['waist'], .094, .002), (.27, H['waist'] * .45 + H['shoulder'] * .5, .104, .006), (.36, H['shoulder'] * .92, H['chest'], .008), (.42, H['shoulder'] * .985, H['chest'] * .97, .002), (.455, H['shoulder'] * .985, .102, -.003), (.482, H['shoulder'] * .88, .090, -.007), (.508, H['shoulder'] * .66, .076, -.012), (.535, .080, .062, -.012), (.550, .058, .054, -.010)])
        spine = lambda z: soft((z + .02) / .42)

        def body(mesh, z, grow=0.):
            w, d, x = (pch(rows[:, 0], rows[:, i])(z) for i in (1, 2, 3))
            C, A, B = [], [], []
            for zi, wi, di, xi in zip(z, w, d, x):
                M = blend(Rp, Rc, spine(zi))
                m = bow(Rp, Rc, zi)
                C.append(P0 + (m + M @ np.array([xi, 0, 0])) * k)
                A.append(M @ X * (di + grow) * k)
                B.append(M @ Y * (wi + grow) * k)
            mesh.rows(np.array(C), np.array(A), np.array(B))

        def bow(Ra, Rb, z):
            """Where the spine is at this height."""
            u = np.linspace(0, z, 9)
            return sum(blend(Ra, Rb, spine((a + b_) / 2)) @ Z * (b_ - a) for a, b_ in zip(u[:-1], u[1:]))
        body(s.torso, np.linspace(.015 if not s.dress else -.07, .550, 40), .004)
        body(s.pelvis, np.linspace(-.075, .06, 16))
        top = P0 + bow(Rp, Rc, .545) * k
        # head: looks where the gaze goes
        look = R @ X
        if s.gaze:
            g, w = s.gaze
            g = np.asarray(g() if callable(g) else g, float)
            d = unit(g - (top + [0, 0, .16 * k]))
            a, e = math.atan2(*(d @ R)[[1, 0]]), math.asin(np.clip(d[2], -1, 1))
            a, e = np.clip(a, -1.15, 1.15) * w, np.clip(e, -.5, .6) * w
        else:
            a, e = 0., 0.
        Rh = R @ turn(b['twist'] * .35 * (1 - (s.gaze[1] if s.gaze else 0)) + a, 'z') @ turn(b['lean'] * .3 - e, 'y')
        hz = .118 * s.kopf + .040
        mid = top + (blend(Rc, Rh, .5) @ np.array([.006, 0, 0]) + Rh @ np.array([.012, 0, hz])) * k
        s.eyes = mid + Rh @ np.array([.09, 0, .01]) * k * s.kopf
        put(s.head_, [p * k @ Rh.T + mid for p in s.rest[0]])
        t = np.linspace(0, 1, 10)[:, None]
        base = top + Rc @ np.array([-.004, 0, -.035]) * k
        C = base * (1 - t) + (mid + Rh @ np.array([-.018, 0, -.055]) * k * s.kopf) * t
        r = np.interp(t[:, 0], [0, .35, 1], [.064, .052, .053])[:, None] * k * (1 if H['shoulder'] > .17 else .88)
        s.neck.rows(C, Rh @ X * r * 1.06, Rh @ Y * r)
        # arms
        s.wrists = []
        for i, q in enumerate((1, -1)):
            sh = P0 + (bow(Rp, Rc, .428) + Rc @ np.array([-.004, q * (H['shoulder'] - .026), 0])) * k
            a, el = b['arm'][i], b['elbow'][i]
            M = Rc @ turn(q * .10, 'x') @ turn(-a, 'y')
            E = sh + M @ np.array([0, 0, -s.arm]) * k
            W = E + M @ turn(-el, 'y') @ np.array([0, 0, -s.fore]) * k
            palm = M @ turn(-el, 'y')
            if s.reach[i]:
                g, w, grip = s.reach[i]
                g = np.asarray(g() if callable(g) else g, float)
                d = g - sh
                far = np.linalg.norm(d)
                l = (s.arm + s.fore) * k
                if grip == 'grip':                                          # palm on the bar, fingers forward and down
                    f = unit(R @ X * .86 - Z * .51)
                    x_ = np.cross(q * np.cross(f, R @ Y), -f)
                    aim = np.stack([x_, np.cross(-f, x_), -f], 1)
                    d, l_max = g - aim @ (BAR * [1, q, 1]) * k - sh, (s.arm + s.fore) * k * .95
                    far = np.linalg.norm(d)
                    s.short = max(s.short, far - l_max)
                goal = sh + unit(d) * (l * .97 if grip == 'point' else min(far - (0. if grip == 'grip' else .02 * k), l * .995))
                if grip == 'wave':
                    goal = g
                Wn = W * (1 - w) + goal * w                                 # the hand moves on a bow, the bones keep their length
                Wn = sh + unit(Wn - sh) * (np.linalg.norm(W - sh) * (1 - w) + np.linalg.norm(goal - sh) * w)
                E, W = two_bones(sh, Wn, s.arm * k, s.fore * k, unit(-R @ X * .55 - Z * .75 + R @ Y * q * .45))
                if grip != 'grip':
                    f = unit(W - E)
                    x_ = unit(np.cross(R @ Y, -f)) if abs(f @ (R @ Y)) < .95 else R @ X
                    aim = np.stack([x_, np.cross(-f, x_), -f], 1)
                palm = blend(palm, aim, w)
            s.wrists.append(W)
            C, t = bent(sh, E, W, 36, .05)
            q4 = np.array([.099, .092, .07, .035])
            C = np.vstack([sh - unit(E - sh) * q4[:, None] * .52 * k, C])
            t = np.r_[-q4, t]
            T = np.gradient(C, axis=0)
            T /= np.linalg.norm(T, axis=1)[:, None]
            e = T @ (Rc @ Y)
            e = Rc @ Y - T * e[:, None]
            e /= np.linalg.norm(e, axis=1)[:, None]
            g = np.cross(T, e)
            w = np.where(t < 0, .053 * np.sqrt(np.maximum(1 - (t / .1) ** 2, 0)), np.interp(t, [0, .1, .3, .5, .62, .9, 1.], [.053, .056, .048, .041, .041, .034, .034])) * (H['shoulder'] / .19) ** .5
            s.arms[i].rows(C, e * w[:, None] * k, g * w[:, None] * 1.06 * k)
            put(s.hands[i], [(p * k) @ palm.T + W for p in (s.fist[i] if s.reach[i] and s.reach[i][2] == 'grip' and s.reach[i][1] > .5 else s.rest[1 + i])])
        for M, low, wide in ((s.skirt, .47, .055), (s.coat, .40, .02)):
            if M is not None:                                               # hangs from the hips and is pushed outwards by the legs
                u = np.linspace(0, 1, M.shape_[0])
                C, A, B = [], [], []
                for v in u:
                    c = P0 + Rp @ np.array([-.004, 0, (.10 if M is s.coat else .06) - v * (low + .06)]) * k
                    x, y = [], []
                    for hip, knee, an in s.hips:
                        z = c[2]
                        p = hip + (knee - hip) * np.clip((hip[2] - z) / max(hip[2] - knee[2], 1e-6), 0, 1) if z > knee[2] else knee + (an - knee) * np.clip((knee[2] - z) / max(knee[2] - an[2], 1e-6), 0, 1)
                        x.append((p - c) @ (R @ X) / k), y.append((p - c) @ (R @ Y) / k)
                    lo, hi = min(x), max(x)
                    thick = np.interp(z, [knee[2], hip[2]], [.058, .082])
                    d = max(.112 + wide * 1.2 * v, ((hi - lo) / 2 + thick) / .80 * soft(v * 5))
                    C.append(c + R @ X * (hi + lo) / 2 * k)
                    A.append(R @ X * d * k)
                    B.append(R @ Y * (H['hip'] + .010 + wide * 1.1 * v) * k)
                M.rows(np.array(C), np.array(A), np.array(B))
        return s

    def sole_to_ankle(s, foot, Rf, k):
        """The ankle, from the point of the sole that touches the ground: heel, flat foot or ball of the foot."""
        about = {1: np.array([-.080, 0, 0]), -1: np.array([.118, 0, 0]), 0: O}[foot.get('on', 0)]
        flat = turn(foot['yaw'], 'z')
        return foot['p'] + flat @ about * k + Rf @ (np.array([0, 0, s.ankle]) - about) * k + [0, 0, foot['heel'] * k]

    @staticmethod
    def toe_bend(parts, a):
        """The toes stay on the ground while the heel rises."""
        if abs(a) < 1e-4:
            return parts
        out = []
        for P in parts:
            w = soft((P[:, 0] - .108) / .02) * a
            q = P - [.118, 0, .002]
            c, n = np.cos(w), np.sin(w)
            out.append(np.where((P[:, 0] > .108)[:, None], np.stack([q[:, 0] * c - q[:, 2] * n, q[:, 1], q[:, 0] * n + q[:, 2] * c], 1) + [.118, 0, .002], P))
        return out

    # ---- on a bicycle
    def ride(s, bike, steer=0.):
        """Hips on the saddle, hands on the grips, feet on the pedals of a Bicycle."""
        k, F, o = bike.size, bike.frame_ if hasattr(bike, 'frame_') else np.eye(3), bike.pos
        W = lambda p: o + F @ np.asarray(p, float) * k
        a = bike.way / k / .34 / bike.gear
        yaw = math.atan2(F[1, 0], F[0, 0])
        s.pos, s.yaw = o, yaw
        q = s.f * s.size
        sd = W(bike.saddle + [.02, 0, .065])
        roll = math.atan2(F[2, 1], F[2, 2])
        s.body = dict(o=np.array([sd[0], sd[1], sd[2]]), h=0., yaw=yaw, twist=0., lean=.56, roll=roll, sway=0., side=0., arm=[.9, .9], elbow=[.3, .3], turn=0.)
        s.feet = []
        for i, y in enumerate((1, -1)):
            p = bike.hub + turn(a, 'y') @ np.array([0, 0, y * bike.crank]) + [0, y * .135, .012]
            tip = .16 + .22 * math.sin(a + (0 if y > 0 else math.pi))      # the heel sinks and rises with the stroke
            R = turn(yaw, 'z') @ turn(tip, 'y')
            s.feet.append(dict(p=W(p) - R @ np.array([.11, 0, 0]) * q, yaw=yaw, pitch=tip, toe=0., heel=0., on=0))
        c, n = math.cos(steer), math.sin(steer)
        ends = []
        for y in (1, -1):
            g = np.array([.46, y * .22, 1.02]) - [.40, 0, 0]
            ends.append((W(np.array([c * g[0] - n * g[1], n * g[0] + c * g[1], g[2]]) + [.40, 0, 0]), 1., 'grip'))
        s.reach = ends
        s.gaze = (W([8, 0, 1.3]), 1.)
        s.body['lean'] = getattr(s, 'bow_', .40)
        for _ in range(1 if hasattr(s, 'bow_') else 14):                    # once: bends forward until the arms reach the grips
            s.short = -1.
            s.pose()
            if s.short <= 0:
                break
            s.body['lean'] += .045
        s.bow_ = s.body['lean']
        return s


def shade(c, f):
    from manim import ManimColor
    return ManimColor(ManimColor(c).to_rgb() * f).to_hex()


def put(group, L):
    i = 0
    for m in group.get_family():
        if len(m.points):
            m.points = L[i]
            i += 1


def blend(A, B, w):
    """Between two turns."""
    if w <= 0:
        return A
    if w >= 1:
        return B
    if blend.last[0] is not A or blend.last[1] is not B:                    # the same pair is asked for many times in one pose
        D = A.T @ B
        n = np.array([D[2, 1] - D[1, 2], D[0, 2] - D[2, 0], D[1, 0] - D[0, 1]])
        s, c = math.sqrt(n @ n), D[0, 0] + D[1, 1] + D[2, 2] - 1
        if s < 1e-9:
            K, a = np.zeros((3, 3)), 0.
        else:
            n, a = n / s, math.atan2(s, c)
            K = np.array([[0, -n[2], n[1]], [n[2], 0, -n[0]], [-n[1], n[0], 0]])
        blend.last = A, B, K, K @ K, a
    _, _, K, KK, a = blend.last
    return A @ (np.eye(3) + math.sin(a * w) * K + (1 - math.cos(a * w)) * KK)


blend.last = (None, None)


# ---- walking
class Steps:
    """The plan of a walk: where and when every foot lands. Counted in steps u = 0 ... n."""

    def __init__(s, person, way, speed, begin=None):
        k = person.f * person.size
        g = math.sqrt(9.81 * .86 * k)                                       # a natural step grows with speed and leg length
        fr = speed / g
        s.run = fr > .72
        want = (.86 * k * (1.10 * fr ** .5 * 1.27 if not s.run else (.78 + .66 * fr))) * .92
        n = max(1, round(way.L / want))
        l = s.l = way.L / n
        s.duty = .62 if not s.run else .36
        S = [0.] + [(i - .5) * l for i in range(1, n + 1)] + [n * l, n * l]
        s.S, s.n, s.way = S, len(S) - 1, way
        s.amp = min(1.25, l / (.72 * k))
        x = [0.] + [(a + b) / 2 for a, b in zip(S[:-1], S[1:])]
        x[-1] = way.L
        x[1] = max(x[1], .12 * l)
        from scipy.interpolate import PchipInterpolator, make_interp_spline
        s.x = PchipInterpolator(np.arange(len(x)), x)
        # soft: average over one step, so the body never jerks
        u = np.linspace(0, s.n, 80 * s.n + 1)
        v = s.x(np.clip(u, 0, s.n))
        from scipy.ndimage import gaussian_filter1d
        v = gaussian_filter1d(v, 26, mode='nearest')
        v = v + (0 - v[0]) * (1 - soft(u / .8)) + (way.L - v[-1]) * soft((u - s.n + .8) / .8)
        if s.run:                                                           # runners land nearly under the body
            v = v + (.5 - s.duty) * l * soft(u / 1.5) * soft((s.n - u) / 1.5)
        s.u_, s.x_ = u, np.maximum.accumulate(v)

    def body(s, u):
        return float(np.interp(u, s.u_, s.x_))

    def lands(s, foot, k):
        """Where the foot stands after step k (feet take turns: step 1 with foot 0)."""
        while k > 0 and (k - 1) % 2 != foot:
            k -= 1
        return s.S[max(k, 0)], max(k, 0)

    def foot(s, foot, u):
        """share along the way, state of the foot at the moment u."""
        air = 2 * (1 - s.duty)
        for k in range(max(1, math.floor(u) - 1), min(s.n, math.ceil(u) + 2) + 1):
            if (k - 1) % 2 == foot and k - air < u < k:
                return k, (u - (k - air)) / air
        return None, 0.


class Walk(Animation):
    """The person walks along a path on the ground: path = a curve, a function of 0..1, or a point (straight there). It starts and stops as people do.
    speed in m/s (default 1.35; above about 2.1 the person runs), or run_time."""

    def __init__(s, person, path, speed=None, run_time=None, face=None, **k):
        from manim import VMobject
        s.person, s.face, s.given = person, face, path
        if not isinstance(path, (VMobject, Way)) and not callable(path):
            a, b = np.array(person.pos, float), np.asarray(path, float)
            path = lambda t: a + (b - a) * t
        s.w = path if isinstance(path, Way) else Way(path)
        z = s.w.L / person.size
        if run_time is None:
            v = speed or 1.35 * math.sqrt(person.f)
            plan = Steps(person, s.w, v * person.size)
            run_time = s.w.L / (v * person.size) * plan.n / max(plan.n - 1.5, 1)
        else:
            v = z / run_time * 1.15
        s.plan = Steps(person, s.w, v * person.size)
        k.setdefault('rate_func', linear)
        super().__init__(person, run_time=run_time, **k)

    def begin(s):
        m = s.mobject
        s.yaw0, s.from_ = m.yaw, [dict(q) for q in m.feet]
        s.turn0 = (m.yaw - s.w.at(0)[1] + math.pi) % (2 * math.pi) - math.pi
        end = s.w.at(s.w.L)[1]
        s.turn1 = 0. if s.face is None else (s.face - end + math.pi) % (2 * math.pi) - math.pi
        # how high the hips are when a foot lands, and when the other one passes: as high as the length of the leg allows
        P, k = s.plan, m.f * m.size
        s.k, s.r = k, (m.thigh + m.shin) * k * .997
        ahead = (P.duty * P.l if P.run else max(max(np.diff(P.S)) / 2, .42 * P.l if P.n < 5 else 0.)) - .055 * k
        s.land = min(m.stand_h - .012, (math.sqrt(max(s.r ** 2 - ahead ** 2, 0)) + (m.ankle + .02) * k) / k - .012)
        s.top = min(m.stand_h - .010, s.land + .048)
        super().begin()

    def heading(s, x, u):
        return s.w.at(x)[1] + s.turn0 * (1 - soft(u / 1.8)) + s.turn1 * soft((u - s.plan.n + 1.9) / 1.8)

    def stand(s, i, k):
        """The foot i as it stands after step k."""
        m, P = s.mobject, s.plan
        x, k = P.lands(i, k)
        if k == 0:
            return dict(s.from_[i], pitch=0., toe=0., heel=0., on=0)
        p, _ = s.w.at(x)
        end = k >= P.n - 1
        yaw = s.heading(x, k)
        q = 1 if i == 0 else -1
        f = m.f * m.size
        side = m.hip * (1.02 if end or s.plan.n < 3 else .72 if not P.run else .4)
        back = -.03 if end else 0.
        return dict(p=p + turn(yaw, 'z') @ np.array([back, q * side, 0]) * f, yaw=yaw + q * (.12 if end else .08), pitch=0., toe=0., heel=0., on=0)

    def sole(s, i, u, last):
        """The rolling foot on the ground: heel first, flat, then over the ball."""
        P = s.plan
        d, amp = 2 * P.duty, P.amp
        F = s.stand(i, last)
        k0 = P.lands(i, last)[1]
        since = (u - k0) / d if k0 else 1.
        big = min(1., (P.S[k0] - P.S[max(k0 - 1, 0)]) / P.l) * amp if k0 else 0.
        nxt = k0 + 2 if k0 else i + 1
        if since < .16 and k0:                                              # toes come down
            F.update(pitch=-(.36 if not P.run else .10) * big * (1 - soft(since / .16)), on=1)
        t0 = nxt - 2 * (1 - P.duty)                                         # leaves the ground here
        if nxt <= P.n:
            go = min(1., (P.S[nxt] - P.S[k0 if k0 else 0]) / P.l * .8) * amp
            v = (u - (t0 - .42 * d)) / (.42 * d)
            if v > 0:
                a = (.92 if not P.run else 1.0) * go * min(v, 1) ** 1.8
                hip = s.hip_at(i, u)                                        # the heel rises as far as the leg needs it
                for a in np.linspace(a, max(a, 1.45), 40):
                    F.update(pitch=float(a), toe=float(a), on=-1)
                    A = s.mobject.sole_to_ankle(F, turn(F['yaw'], 'z') @ turn(a, 'y'), s.k)
                    if np.linalg.norm(A - hip) < s.r:
                        break
        return F

    def trunk(s, u):
        """The body at the moment u: it is carried by the plan of the steps, the legs reach from it to the ground."""
        m, P, k = s.mobject, s.plan, s.k
        x = P.body(u)
        p, _ = s.w.at(x)
        yaw = s.heading(x, u)
        live, beat = min(1., P.l / (.72 * k)), math.cos(2 * math.pi * u)    # beat: +1 when a foot lands
        calm = soft(u) * soft(P.n - u)
        carry, g = -math.sin(math.pi * u) * calm, -math.cos(math.pi * u) * calm           # weight on the standing foot; which leg is in front
        b = dict(o=np.array(p), yaw=yaw, lean=(.035 if not P.run else .16) * calm, roll=.035 * carry * (1 if not P.run else 1.3), side=(.020 if not P.run else .008) * carry, sway=0.)
        b['turn'], b['twist'] = .085 * g * live, .11 * g * live * (1 if not P.run else 1.5)
        swing, rest = (.40, .03) if not P.run else (.62, -.10)
        b['arm'] = [float(-g * swing * live + rest * calm), float(g * swing * live + rest * calm)]
        base = .22 if not P.run else 1.45
        b['elbow'] = [float(.22 + (base - .22) * calm + (.22 if not P.run else .12) * max(0., q) * live) for q in (-g, g)]
        if P.run:
            b['h'] = m.stand_h + (s.land - .030 - .038 * math.cos(2 * math.pi * (u - P.duty)) - m.stand_h) * calm
        else:
            b['h'] = s.top - (s.top - s.land) * (.5 + .5 * beat) * calm + (m.stand_h - s.top) * (1 - calm)
        return x, p, b

    def hip_at(s, i, u):
        m, (_, _, b) = s.mobject, s.trunk(u)
        R = turn(b['yaw'], 'z')
        return b['o'] + (R @ np.array([0, b['side'], 0]) + [0, 0, b['h']] + R @ turn(-b['turn'], 'z') @ turn(b['roll'], 'x') @ np.array([0, (1 - 2 * i) * m.hip, 0])) * s.k

    def interpolate_mobject(s, a):
        m, P, k = s.mobject, s.plan, s.k
        u = float(np.clip(s.rate_func(min(max(a, 0), 1)), 0, 1)) * P.n
        x, p, b = s.trunk(u)
        yaw = b['yaw']
        R = turn(yaw, 'z')
        feet = []
        for i in (0, 1):
            n, t = P.foot(i, u)
            if n is None:
                feet.append(s.sole(i, u, int(math.floor(u + 1e-9))))
                continue
            air = 2 * (1 - P.duty)
            A, B = s.sole(i, n - air, n - 1), s.sole(i, n + 1e-6, n)
            Ra, Rb = (turn(q['yaw'], 'z') @ turn(q['pitch'], 'y') for q in (A, B))
            pa, pb = m.sole_to_ankle(A, Ra, k), m.sole_to_ankle(B, Rb, k)
            far = np.linalg.norm((pb - pa)[:2]) / k
            e = t * t * t * (10 - 15 * t + 6 * t * t)
            e = .5 * e + .3 * soft(t) + .2 * t
            q = pa + (pb - pa) * e
            up = (.045 if not P.run else .17) * min(1., far / .9)
            q = q + [0, 0, up * k * math.sin(math.pi * t) ** 1.3]
            pitch = A['pitch'] * (1 - soft(t / .62)) + B['pitch'] * soft((t - .45) / .55) + (.55 if P.run else .0) * math.sin(math.pi * min(t * 1.35, 1)) * min(1, far)
            foot = dict(yaw=A['yaw'] + (B['yaw'] - A['yaw']) * soft(t), pitch=pitch, toe=A['toe'] * (1 - soft(t / .3)), heel=0., on=0)
            Rf = turn(foot['yaw'], 'z') @ turn(pitch, 'y')
            # no part of the shoe goes into the ground
            low = float(((m.toe_bend([np.array([(-.080, 0, 0), (.112, 0, 0), (.135, 0, 0), (.165, 0, 0), (.200, 0, 0)])], foot['toe'])[0] - [0, 0, m.ankle]) @ Rf.T)[:, 2].min()) * k + q[2]
            ground = p[2]
            q[2] += max(0., ground + .008 * k * math.sin(math.pi * t) - low)
            foot['p'] = q - Rf @ np.array([0, 0, m.ankle]) * k
            feet.append(foot)
        m.feet = feet
        m.body = b
        # last word of the leg that carries: the hips never stand higher than it reaches
        for i, foot in enumerate(feet):
            n, t = P.foot(i, u)
            if n is None and foot['on'] >= 0 or n is not None and not P.run and t > .8:
                A = m.sole_to_ankle(foot, turn(foot['yaw'], 'z') @ turn(foot['pitch'], 'y'), k)
                h = s.hip_at(i, u)
                top = (A[2] + math.sqrt(max(s.r ** 2 - (A[0] - h[0]) ** 2 - (A[1] - h[1]) ** 2, 0.)) - h[2]) / k + b['h']
                c = .004
                e = np.clip(.5 + (top - b['h']) / (2 * c), 0, 1)
                b['h'] = top * (1 - e) + b['h'] * e - c * e * (1 - e)
        m.pos, m.yaw = np.array(p), yaw
        m.way = x
        m.pose()


class _Arm(Animation):
    """Common part of the gestures. They can run beside Walk only after it; use them while the person stands."""

    def __init__(s, person, run_time=.9, rate_func=smooth, **k):
        super().__init__(person, run_time=run_time, rate_func=rate_func, **k)


class PointAt(_Arm):
    """Points at a place (or a function that gives it) and looks there. hand: 'left', 'right' or the nearer one."""

    def __init__(s, person, where, hand=None, look=True, **k):
        s.where, s.look_, s.hand = where, look, hand
        super().__init__(person, **k)

    def begin(s):
        m = s.mobject
        g = np.asarray(s.where() if callable(s.where) else s.where, float)
        s.i = {'left': 0, 'right': 1}.get(s.hand, 0 if (g - m.pos) @ (turn(m.yaw, 'z') @ Y) > 0 else 1)
        s.gaze0 = m.gaze
        super().begin()

    def interpolate_mobject(s, a):
        m, v = s.mobject, float(s.rate_func(a))
        m.reach[s.i] = (s.where, v, 'point')
        if s.look_:
            m.gaze = (s.where, float(smooth(min(1, a * 1.5))))
        m.pose()


class LookAt(_Arm):
    def __init__(s, person, where, **k):
        s.where = where
        super().__init__(person, **k)

    def interpolate_mobject(s, a):
        s.mobject.gaze = (s.where, float(s.rate_func(a)))
        s.mobject.pose()


class Relax(_Arm):
    """Arms down, eyes forward."""

    def begin(s):
        s.r0, s.g0 = list(s.mobject.reach), s.mobject.gaze
        super().begin()

    def interpolate_mobject(s, a):
        m, v = s.mobject, 1 - float(s.rate_func(a))
        m.reach = [(q[0], q[1] * v, q[2]) if q and v > 0 else None for q in s.r0]
        m.gaze = (s.g0[0], s.g0[1] * v) if s.g0 and v > 0 else None
        m.pose()


class Wave(_Arm):
    """Greets with a raised hand."""

    def __init__(s, person, hand='right', times=3, run_time=2.2, **k):
        s.i, s.times = 0 if hand == 'left' else 1, times
        super().__init__(person, run_time=run_time, **k)

    def interpolate_mobject(s, a):
        m = s.mobject
        w = soft(a / .22) * soft((1 - a) / .22)
        k, q = m.f * m.size, 1 if s.i == 0 else -1
        x = .09 * math.sin(2 * math.pi * s.times * np.clip((a - .15) / .7, 0, 1))
        g = m.P0 + turn(m.yaw, 'z') @ np.array([.16, q * (.36 + x), .72]) * k
        m.reach[s.i] = (g, w, 'wave') if w > 0 else None
        m.pose()
