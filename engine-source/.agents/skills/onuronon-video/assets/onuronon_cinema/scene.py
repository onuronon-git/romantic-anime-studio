"""CinemaScene: a Manim scene that is filmed. Everything of Manim works: MathTex, Axes, Write, Create, Transform, updaters."""
import math
import os
import random
import re
import sys
from pathlib import Path
import numpy as np
from manim import (DOWN, LEFT, ORIGIN, PI, RIGHT, UP, Animation, Axes, Camera as ManimCamera, DecimalNumber, Group, ManimColor, MathTex, Mobject, Scene, Tex, VGroup, VMobject, Wait,
                   always_redraw, config, tempconfig)
from .camera import Camera, X, Y, Z, unit
from .solids import Dust, Floor, Mesh, Screen, Sheet
from .motion import TextIn, grow_from
from .appear import Appear, Presence
from .drawing import look_at_pens, new_ink

LOOKS = {
    'night': dict(sky=('#03060F', '#0B1C38', '#050B18'), haze=.011, haze_from=26., fill=('#6FA8E8', '#12203A'), sun_color='#FFF1DC', ambient=.5, sun_power=1.5, floor='#0A1830', line='#2A5B92', exposure=1., glow=.25),
    'studio': dict(sky=('#0C0D10', '#1B1D22', '#0F1013'), haze=.012, haze_from=26., fill=('#DDE6F2', '#2A2C33'), sun_color='#FFFFFF', ambient=.55, sun_power=1.6, floor='#17191E', line='#5B626E', exposure=1., glow=.2),
    'dusk': dict(sky=('#0B1030', '#7A3B4E', '#150D1C'), haze=.012, haze_from=24., fill=('#8C7BD0', '#3A2030'), sun_color='#FFB070', ambient=.5, sun_power=1.9, floor='#1B1226', line='#B0607A', exposure=1., glow=.25),
    'day': dict(sky=('#2F78CC', '#C3DDF2', '#93A9BA'), haze=.006, haze_from=40., fill=('#CFE4FA', '#7C8894'), sun_color='#FFF3DC', ambient=.55, sun_power=1.15, floor='#8E9A86', line='#7A8773', exposure=.95, glow=.08),
    'paper': dict(sky=('#C9D6E6', '#EEF1F5', '#D8DEE6'), haze=.014, haze_from=18., fill=('#FFFFFF', '#B9C2CF'), sun_color='#FFF6E8', ambient=.55, sun_power=.62, floor='#CBD3DE', line='#6E86A6', exposure=.95, glow=.05),
}


def numbers(v):
    """Colour names become red, green, blue from 0 to 1; numbers stay."""
    if isinstance(v, str):
        return tuple(float(x) for x in ManimColor(v).to_rgb())
    return tuple(numbers(q) for q in v) if isinstance(v, (tuple, list)) else v


class CinemaRenderer:
    """Takes the place of Manim's Cairo renderer: same orders, other pictures."""

    def __init__(s, file_writer_class=None, camera_class=None, skip_animations=False, **k):
        from manim.renderer.cairo_renderer import CairoRenderer
        from manim.scene.scene_file_writer import SceneFileWriter
        s._cls = file_writer_class or SceneFileWriter
        s.capabilities = CairoRenderer.capabilities
        s.camera = ManimCamera()
        s._original_skipping_status = s.skip_animations = skip_animations
        s.animations_hashes, s.num_plays, s.time, s.static_image, s.sink = [], 0, 0., None, None

    def init_scene(s, scene, session_spec, file_writer_settings):
        s.file_writer = s._cls(file_writer_settings)

    def play(s, scene, *a, **k):
        scene.compile_animation_data(*a, **k)
        scene._playing, before = True, list(scene.mobjects)
        on = not scene.planning and s.sink is None and s.file_writer.output_spec.is_video
        h = f'cinema_{s.num_plays:05}'
        s.file_writer.add_partial_movie_file(h if on else None)
        s.animations_hashes.append(h)
        s.file_writer.begin_animation(on, animation_index=s.num_plays)
        scene.begin_animations()
        scene._begun(before)
        scene._note(scene.animations)
        scene.play_internal()
        scene._playing = False
        s.file_writer.end_animation(on)
        s.num_plays += 1

    def render(s, scene, t, moving=None):
        for c in scene.cameras.values():
            if scene.planning:
                c.sample()
        if scene.planning:
            scene._measure()                    # proofs measure the whole drawing, not the part that is drawn so far
        back = scene._dress()
        if scene.planning:
            scene._watch()
        elif s.sink is not None:
            s.sink(scene, s.time)
        else:
            s.last = scene.picture(s.time)
            f = np.dstack([s.last, np.full(s.last.shape[:2], 255, np.uint8)])
            if s.file_writer.output_spec.enabled and not s.file_writer.output_spec.is_still:
                s.file_writer.write_frame(f)
        back()
        s.time += 1 / config.frame_rate

    def update_frame(s, *a, **k): pass
    def get_frame(s): return np.zeros((2, 2, 4), np.uint8)
    def save_static_frame_data(s, *a): return None
    def clear_screen(s): pass

    def scene_finished(s, scene):
        o = s.file_writer.output_spec
        if scene.planning or s.sink is not None:
            return
        if s.num_plays and (o.is_video or o.is_image_sequence):
            s.file_writer.finish()
        elif o.enabled:
            from PIL import Image
            s.file_writer.save_image(Image.fromarray(scene.picture(s.time)))


class CinemaScene(Presence, Scene):
    """Write construct() as always. self.cam is the camera, self.stand() and self.lay() put things into space, self.pin() fixes them to the picture."""
    look = 'night'            # night, studio, dusk, paper: or a dict with changes
    samples = None            # lens points in a picture: None = as many as the blur needs (up to 14 draft, 32 final)
    shutter = .2              # 0.5 = film camera with strong motion blur, 0 = none
    one_take = True           # the check complains about hard cuts
    seed = 7

    def __init__(s, *a, plan_of=None, **k):
        k.pop('renderer', None)
        s.planning = plan_of is not None or bool(config.dry_run)
        s.watched = plan_of is None                              # the pass that only plans the camera needs no judge
        s._presence()
        s._twin = plan_of
        k.setdefault('random_seed', s.seed)
        super().__init__(renderer=CinemaRenderer(), **k)

    def setup(s):
        super().setup()
        s.pinned, s.events, s.texts, s._frames, s.painter, s.proofs = Group(), [], [], [], None, []
        s.ink_ = new_ink()
        s.cameras = {}
        s.cam = s.camera_named('main')
        s.world = dict(LOOKS['night'], sun=(-.45, -.55, .8), sun_size=.16, contrast=1.04, saturation=1.06, vignette=.3, grain=.05, fringe=0., black=0., tint=(1., 1., 1.), glow_from=1.03)
        s.set_look(s.look)
        s._plan = None
        s.boards = []
        s._reset_chance()
        if not s.planning:
            with tempconfig({'dry_run': True, 'progress_bar': 'none', 'verbosity': 'ERROR'}):
                p = type(s)(plan_of=s)
                p.render()
            s._plan = p
            for k, c in p.cameras.items():
                c.solve(p.renderer.time)
                s.camera_named(k).solved, s.cameras[k].cuts, s.cameras[k].end = c.solved, c.cuts, c.end
            s._reset_chance()

    def _reset_chance(s):
        random.seed(s.seed)
        np.random.seed(s.seed)

    def camera_named(s, name):
        """A second, third ... camera with its own path. Show it with Screen(camera) or switch with cam.cut."""
        if name not in s.cameras:
            s.cameras[name] = Camera(s, name, config.pixel_width / config.pixel_height)
        return s.cameras[name]

    # ---- look
    def set_look(s, look):
        d = dict(LOOKS[look]) if isinstance(look, str) else dict(look)
        if 'base' in d:
            d = {**LOOKS[d.pop('base')], **d}
        s.world.update({k: numbers(v) if k not in ('floor', 'line') else v for k, v in d.items()})
        return s

    def grade(s, time=0., **k):
        """Changes light, haze, colours: grade(exposure=1.2, saturation=.8, black=1, haze=.05, sun=(1,0,1)). With time it runs beside the next animations."""
        s._fades = [f for f in getattr(s, '_fades', []) if f[1] > s.now]
        a = {n: np.array(s.world[n], float) for n in k}
        s._fades.append((s.now, s.now + time, a, {n: np.array(numbers(v), float) for n, v in k.items()}))
        if time <= 0:
            s._light(s.now)
        return s

    def _light(s, t):
        for t0, t1, a, b in getattr(s, '_fades', []):
            e = 1. if t >= t1 else max(0., (t - t0) / (t1 - t0))
            e = e * e * (3 - 2 * e)
            for n in a:
                v = a[n] + (b[n] - a[n]) * e
                s.world[n] = float(v) if v.ndim == 0 else tuple(v)

    now = property(lambda s: float(s.renderer.time))

    def update_mobjects(s, dt):
        """Moving things follow the clock of the film. Manim gives them no time at the first picture of every animation: they would stand still for one picture."""
        dt, s._clock = s.now - getattr(s, '_clock', 0.), s.now
        super().update_mobjects(dt)

    # ---- things in space
    def stand(s, mob, at=(0, 0, 0), turn=0., size=None, tilt=0.):
        """A flat thing stands upright in the ZX plane, its middle at (x, depth, height). turn: degrees to the side."""
        return s._put(mob, at, math.radians(90 - tilt), turn, size)

    def lay(s, mob, at=(0, 0, 0), turn=0., size=None):
        """A flat thing lies in the XY plane, to be seen from above."""
        return s._put(mob, (at[0], at[1], at[2] + .015), 0., turn, size)

    def _put(s, mob, at, up, turn, size):
        c = mob.get_center()
        if size:
            mob.scale(size / max(mob.width, 1e-9))
        mob.shift(-c)
        if up:
            mob.rotate(up, axis=RIGHT, about_point=ORIGIN)
        if turn:
            mob.rotate(math.radians(turn), axis=Z, about_point=ORIGIN)
        mob.shift(np.asarray(at, float))
        R = lambda v: np.array([v[0] * math.cos(math.radians(turn)) - v[1] * math.sin(math.radians(turn)), v[0] * math.sin(math.radians(turn)) + v[1] * math.cos(math.radians(turn)), v[2]])
        face = R(np.array([0, -math.sin(up), math.cos(up)])), R(np.array([0, math.cos(up), math.sin(up)]))
        for m in mob.get_family():
            m.cine_face = face
        return mob

    def board(s, at=(0, 0, 0), plane='stand', turn=0., scale=1., tilt=0.):
        """A drawing board in space for things that change all the time: see Board."""
        b = Board(s, at, plane, turn, scale, tilt)
        s.boards.append(b)
        return b

    def live(s, make):
        """A thing in space that is made anew in every picture: self.live(lambda: Wire(points(t.get_value())))."""
        return Board(s, (0, 0, 0), 'space', 0, 1., 0).live(make)

    def pin(s, mob):
        """Fixed to the picture, always sharp: titles, captions. Coordinates as in a normal Manim scene (14.2 x 8)."""
        s.pinned.add(mob)
        for m in mob.get_family():
            m.cine_pin = True
        return mob

    def floor(s, z=0., **k):
        f = Floor(z, **{'color': s.world['floor'], 'line': s.world['line'], **k})
        s.add(f)
        return f

    def dust(s, n=250, **k):
        d = Dust(n, **k)
        s.add(d)
        return d

    def tag(s, tex, where, color='#FFFFFF', size=.34, off=(0, 0, 0)):
        """The name of a thing, right beside it, turned to the camera: self.tag('h', lambda: point_of_the_line, GOLD).
        Every symbol of a formula needs such a name in the picture, in the same colour (check symbols_shown)."""
        m = MathTex(tex, color=color)
        m.scale(size / max(MathTex('x').height, 1e-6) * .62)
        go = where if callable(where) else lambda: where
        s.stand(m, np.asarray(go(), float) + off)
        m.add_updater(lambda q: q.move_to(np.asarray(go(), float) + off))
        m.cine_live = True
        return s.face_camera(m)

    def prove(s, formula, left, right, tol=.01, what=''):
        """The picture must be true: left() is measured on what is drawn, right() is what the formula says. Both are compared in the
        silent run, four times a second, as long as the formula is in the scene. The film stops at a wrong one (check formulas_proven)."""
        if s.planning:
            s.proofs.append({'of': formula, 'left': left, 'right': right, 'tol': tol, 'what': what or getattr(formula, 'tex_string', str(formula)), 'n': 0, 'worst': 0., 'at': 0.})
        return formula

    def _prove(s):
        F = set(map(id, (q for k in s.mobjects for q in k.get_family())))
        for p in s.proofs:
            if isinstance(p['of'], Mobject) and id(p['of']) not in F:
                continue
            a, b = np.asarray(p['left'](), float), np.asarray(p['right'](), float)
            e = float(np.max(np.abs(a - b)) / max(1., float(np.max(np.abs(b)))))
            p['n'] += 1
            if not e <= p['worst']:
                p['worst'], p['at'] = (e if e == e else 9.), s.now

    def face_camera(s, mob, camera=None):
        """A label that always turns to the camera."""
        for m in mob.get_family():
            m.cine_turns = True
        c = camera or s.cam
        base = {'n': None}

        def go(m):
            if s.planning or not c.solved:
                return
            q = c.at(s.now)
            n0, u0 = m.cine_now if hasattr(m, 'cine_now') else getattr(m.get_family()[-1], 'cine_face', None) or (Z, Y)
            A = np.stack([np.cross(u0, n0), u0, n0], 1)
            n1, u1 = -q['F'], q['U']
            M = np.stack([np.cross(u1, n1), u1, n1], 1) @ A.T
            o = m.get_center()
            for x in m.get_family():
                if len(x.points):
                    x.points = (x.points - o) @ M.T + o
            m.cine_now = n1, u1
        mob.add_updater(go)
        return mob

    # ---- time
    def sync_wait_to(s, t):
        """Wait until this second of the film (for example the begin of a spoken word)."""
        if t - s.now > .03:
            s.wait(t - s.now)

    def play_until_cue(s, t, *a, min_run_time=.35, **k):
        s.play(*a, run_time=max(min_run_time, t - s.now), **k)

    def sound(s, kind=None, **k):
        """Mark for the sound engine, as in the other Manim scenes: self.sound('impact', db=-3)."""

    # ---- one take
    def take(s, stations):
        """A whole lesson in one flight. stations: list of Stop(...). See references/cinema.md."""
        for i, q in enumerate(stations):
            q.run(s, i == 0 and not s.cam.stations if s.planning else i == 0 and s.now == 0)
        return s

    # ---- pictures
    def prime(s):
        """Remembers where everything is now, so the next picture knows how it moved."""
        from .draw import Painter
        s.painter = s.painter or Painter()
        s.painter.pieces([m for m in [*s.mobjects, *s.foreground_mobjects] if not getattr(m, 'cine_pin', False)], True)

    def picture(s, t, W=None, H=None, N=None):
        """One finished picture (height x width x 3)."""
        from .draw import Painter
        s.painter = s.painter or Painter()
        W, H = W or config.pixel_width, H or config.pixel_height
        fix = N or s.samples
        N = fix or (32 if H >= 900 else 26 if H > 600 else 14)
        s._light(t)
        p = s.painter
        dt = 1 / config.frame_rate
        new = any(abs(t - c) < dt * .6 for c in s.cam.cuts) or t < dt * .5
        mobs = [m for m in [*s.mobjects, *s.foreground_mobjects] if not getattr(m, 'cine_pin', False)]
        L = p.pieces(mobs, True)
        A = p.pieces2([m for m in s.pinned if s._shown(m)])
        if not fix:
            N = p.enough(L, s.cam.at, t, dt, W, N, s.shutter)
            if H <= 700:
                N = 8 if N <= 9 else 16
        s.used = N
        for m in s.walk_screens(mobs + list(s.pinned)):
            c = m.source
            w = int(W * m.share) if hasattr(m, 'share') else W // 2
            w -= w % 2
            h = max(2, int(w / m.asp) // 2 * 2)
            T = p.view([q for q in L if not (q.fmt == 'pic' and q.state[2] and q.state[2][1] is m.texture)], [], c.at, t, dt, w, h, max(8, N // 3), s.world, moving=not new, shutter=s.shutter)
            m.texture = T.hdr.color_attachments[0]
        if any(m.texture is not None and not getattr(m, 'drawn', 0) for m in s.walk_screens(mobs + list(s.pinned))):
            for m in s.walk_screens(mobs + list(s.pinned)):
                m.drawn = 1
            L, A = p.pieces(mobs, True), p.pieces2([m for m in s.pinned if s._shown(m)])
        T = p.view(L, A, s.cam.at, t, dt, W, H, N, s.world, moving=not new, shutter=s.shutter)
        return p.finish(T, s.world, t)

    def fingerprint(s, t):
        """A short name of everything this picture shows: equal names mean equal pictures (film.py redraws only the parts that changed)."""
        import hashlib
        s._light(t)
        h, c = hashlib.blake2b(digest_size=12), s.cam.at(t)
        num = lambda v: h.update((np.round(np.asarray(v, float), 4) + 0.).astype('f4').tobytes())
        word = lambda v: h.update(repr(v).encode())
        cam = [c[k] for k in ('p', 'F', 'R', 'U')]
        for v in (*cam, c['w'], c['h'], c['z'], c['a'], s.shutter):
            num(v)
        for k, v in sorted(s.world.items()):
            word(k), word(v) if isinstance(v, str) or any(isinstance(q, str) for q in np.ravel(np.array(v, object))) else num(np.ravel(v))
        glass = next((float(m.points[:, 2].mean()) for k in s.mobjects for m in k.get_family() if isinstance(m, Mesh) and m.mirror > 0), None)

        def out(m):
            """Certainly outside the picture, also in the mirror of the floor and as a shadow."""
            if isinstance(m, Mesh) and m.cast and np.linalg.norm(m.points.mean(0) - c['p'] - c['F'] * c['z']) < 60 + np.ptp(m.points, 0).max():
                return False
            B = box8(m.points) - c['p']
            L = [B] if glass is None else [B, B * [1, 1, -1] + [0, 0, 2 * (glass - c['p'][2])]]
            for Q in L:
                x, y, z = Q @ c['R'], Q @ c['U'], Q @ c['F']
                if not ((z < .05).all() or (x > 1.15 * c['w'] * z + .3).all() or (x < -1.15 * c['w'] * z - .3).all() or (y > 1.15 * c['h'] * z + .3).all() or (y < -1.15 * c['h'] * z - .3).all()):
                    return False
            return True
        pins = set(map(id, (q for m in s.pinned for q in m.get_family())))
        screens = any(True for _ in s.walk_screens(s.mobjects))
        for top in [*s.mobjects, *s.foreground_mobjects]:
            for m in top.get_family():
                if not len(m.points) or not screens and id(m) not in pins and out(m):
                    continue
                word(type(m).__name__), num(m.points)
                for k in ('fill_rgbas', 'stroke_rgbas', 'rgba', 'stroke_width', 'reveal', 'mirror', 'opacity', 'fill_opacity', 'size', 'c'):
                    v = getattr(m, k, None) if k in m.__dict__ else None
                    if v is not None:
                        num(v)
                word([(k, v if isinstance(v, (str, int, bool)) else np.round(np.asarray(v, float), 4).tolist()) for k, v in sorted(m.__dict__.items()) if k.startswith('cine_') and isinstance(v, (str, int, float, bool, tuple, np.ndarray)) and k != 'cine_now'])
                if hasattr(m, 'path_'):                             # a video as a layer
                    word((m.path_, round(float(m.cur.time or 0), 3)))
                elif isinstance(getattr(m, 'pixel_array', None), np.ndarray):
                    h.update(m.pixel_array.tobytes())
                if isinstance(m, Mesh):
                    word(sorted((k, str(v)) for k, v in m.look.items()))
        return h.hexdigest()

    def _shown(s, m):
        F = set(map(id, (q for k in s.mobjects for q in k.get_family())))
        return id(m) in F or any(id(q) in F for q in m.get_family())

    @staticmethod
    def walk_screens(mobs):
        L = []
        for m in mobs:
            L += [q for q in m.get_family() if isinstance(q, Screen) and q.source is not None and q.fill_opacity > .003 and q not in L]
        return L

    # ---- what the checks need to know (only in the silent run)
    def _note(s, anims):
        if s.planning:
            names = []
            for a in anims:
                n = type(a).__name__
                if n != 'Wait':
                    names.append(n)
            s.events.append((s.now, float(s.duration), names))

    def _measure(s):
        if s.now >= len(s._frames) * .25 - 1e-6:
            s._prove()
            look_at_pens(s)

    def _watch(s):
        if s.now >= len(s._frames) * .25 - 1e-6:
            s._frames.append(snapshot(s))


def snapshot(s):
    """Texts and solid bodies at this moment, small enough to keep for the whole film."""
    from manim.mobject.text.tex_mobject import SingleStringMathTex
    from manim.mobject.text.text_mobject import Text
    T, B = [], []
    top = {}

    def go(m, own):
        if getattr(m, 'cine_hidden', False):
            return
        if isinstance(m, (MathTex, SingleStringMathTex, Text, DecimalNumber)) and own is None:
            own = m
            F = [q for q in m.get_family() if len(q.points)]
            if F:
                op = float(np.median([q.fill_rgbas[0][3] if len(q.fill_rgbas) else 0 for q in F]))
                P = np.vstack([q.points for q in F])
                if op > .5:
                    n, u = getattr(F[0], 'cine_face', (-Y, Z))
                    T.append({'id': id(m), 's': str(getattr(m, 'tex_string', None) or getattr(m, 'text', None) or getattr(m, 'number', ''))[:60], 'P': box8(P), 'n': n, 'u': u, 'line': float(np.median([np.ptp(q.points @ u) for q in F])), 'pin': getattr(F[0], 'cine_pin', False), 'turns': getattr(F[0], 'cine_turns', False), 'math': not isinstance(m, Text)})
            return
        if isinstance(m, Mesh) and not getattr(m, 'is_floor', False) and m.rgba[0, 3] > .5 and m.reveal > .3:
            B.append({'id': id(m), 'lo': m.points.min(0), 'hi': m.points.max(0), 'skin': (m.points.astype('f4'), m.faces) if isinstance(m, Sheet) or m.look.get('sheet') else None})
        for q in m.submobjects:
            go(q, own)
    for m in s.mobjects:
        go(m, None)
    # a number that changes when something moves by an updater
    go_ = [q for m in s.mobjects for q in m.get_family() if q.updaters and not isinstance(q, Dust)]
    stir = float(sum(np.abs(x.points[::7]).sum() for q in go_ for x in q.get_family() if len(x.points)))
    # what is drawn: some points of each thing, and how many things glow
    D, G, lines = [], 0, []
    for m in s.mobjects:
        if isinstance(m, Dust) or getattr(m, 'is_floor', False) or getattr(m, 'cine_quiet', False):
            continue
        F = [q for q in m.get_family() if len(q.points) and not getattr(q, 'cine_pin', False) and (isinstance(q, Mesh) or isinstance(q, VMobject) and (q.get_fill_opacity() > .1 or q.get_stroke_opacity() > .1))]
        lines += [(q.points[::max(1, len(q.points) // 48)].astype('f4'), float(np.max(q.stroke_width)) * .005) for q in F if isinstance(q, VMobject) and q.get_stroke_opacity() > .3 and np.size(q.stroke_width) and np.max(q.stroke_width) > 0]
        if F:
            P = np.vstack([q.points[::max(1, len(q.points) // 6)] for q in F[::max(1, len(F) // 12)]])
            D.append(P[::max(1, len(P) // 12)].astype('f4'))
            G += any(getattr(q, 'cine_glow', 1.) > 1.05 for q in F)
    return {'t': s.now, 'texts': T, 'bodies': B, 'stir': stir, 'drawn': D, 'glow': G, 'lines': lines}


def box8(P):
    lo, hi = P.min(0), P.max(0)
    return np.array([[(lo, hi)[a][0], (lo, hi)[b][1], (lo, hi)[c][2]] for a in (0, 1) for b in (0, 1) for c in (0, 1)])


class Board:
    """A flat drawing place in space. board.p(x, y) is a point on it. board.put(mob) brings a normal flat Manim drawing onto it.
    board.live(lambda: ...) draws it again in every picture, for numbers and tangents that change."""

    def __init__(s, scene, at, plane, turn, scale, tilt):
        s.scene, s.o, s.k = scene, np.asarray(at, float), scale
        a = math.radians(turn)
        q = math.radians(0 if plane == 'lay' else 90 - tilt)
        s.r = np.array([math.cos(a), math.sin(a), 0])
        s.u = np.array([-math.sin(a) * math.cos(q), math.cos(a) * math.cos(q), math.sin(q)])
        s.n = np.cross(s.r, s.u)
        s.M = np.stack([s.r, s.u, s.n], 1)
        if plane == 'lay':
            s.o = s.o + [0, 0, .015]
        s.free = plane == 'space'

    def p(s, x, y=0., z=0.):
        return s.o + s.k * (s.r * x + s.u * y + s.n * z)

    def back(s, point):
        """A point of space in the coordinates of this board: to measure what is drawn (scene.prove)."""
        return ((np.asarray(point, float) - s.o) @ s.M) / s.k

    def put(s, mob, lift=0.):
        if s.free:
            return mob
        for m in mob.get_family():
            if len(m.points):
                m.points = (m.points + [0, 0, lift]) @ s.M.T * s.k + s.o
            if isinstance(m, VMobject) and s.k != 1:
                m.set_stroke(width=np.max(m.stroke_width) * s.k if np.size(m.stroke_width) else 0, family=False)
            m.cine_face = s.n, s.u
        return mob

    def live(s, make, lift=0., hold=None):
        def fresh():
            m = s.put(make(), lift)
            if hold:
                hold(m)
            return m
        mob = fresh()

        def go(m):
            n = fresh()
            m.become(n)
            for a, b in zip(m.get_family(), n.get_family()):
                for k in ('cine_face', 'cine_glow', 'cine_soft', 'cine_blend', 'cine_width', 'cine_mirror', 'cine_run_fill', 'cine_run_stroke', 'cine_key_fill', 'cine_key_stroke'):
                    if hasattr(b, k):
                        setattr(a, k, getattr(b, k))
        mob.add_updater(go)
        mob.cine_live = True
        return mob


class Stop:
    """One station of a one-take film.

    look: what the camera flies to (fill, angle, mm, f, face, via, ease ... as in cam.go)
    show: animation(s) that begin while the camera is still arriving, so nothing pops up in a parked picture
    then: a list of animations (or functions of the scene) that play one after the other at the station
    fly: seconds of flight, hold: rest at the end, at: second of the film at which the camera must have arrived (from the narration)
    say: the spoken sentence, only kept for the sound engine and captions"""

    def __init__(s, look=None, show=None, then=(), fly=2.6, hold=.8, early=.45, at=None, say=None, sound=None, **cam):
        s.look, s.show, s.then, s.fly, s.hold, s.early, s.at, s.say, s.sound, s.cam = look, show, then, fly, hold, early, at, say, sound, cam

    def run(s, S, first):
        val = lambda q: q() if callable(q) and not isinstance(q, (Mobject, Animation)) and not hasattr(q, 'build') else q
        many = lambda q: [] if q is None else list(q) if isinstance(q, (list, tuple)) else [q]
        if s.say:
            S.lines = getattr(S, 'lines', []) + [(S.now, s.say)]
        fly = 0. if first else max(.6, s.at - S.now) if s.at is not None else s.fly
        if s.look is not None:
            look = s.look() if callable(s.look) and not isinstance(s.look, Mobject) else s.look
            S.cam.start(look, **s.cam) if first else S.cam.go(look, time=fly, **s.cam)
        A = many(val(s.show))
        before = 0. if first else fly * (1 - s.early)
        if before > .05:
            S.wait(before)
        if s.sound:
            S.sound(s.sound)
        if A:
            S.play(*A)
        rest = 0 if first else S.cam.busy - S.now
        if rest > .05 and not s.then:
            S.wait(rest)
        for q in s.then:
            q = val(q) if not hasattr(q, '__code__') or q.__code__.co_argcount == 0 else q(S)
            if q is not None and many(q):
                S.play(*many(q))
        if s.hold > .05:
            S.wait(s.hold)
