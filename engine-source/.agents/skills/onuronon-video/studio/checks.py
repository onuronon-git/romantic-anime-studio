"""Checks for every engine except engine2d (that one has its own in engine2d/tools/checks.py).
A check reads a measurement (numbers written by page.js, manim_probe.py or measure.py) and returns (score, words); a score above the limit is a fault.
A new check is one function here with its kind and limit in the decorator. Prove it with `studio.py learn`."""
import re
CHECKS = {}


def check(kinds, limit, fix):
    def d(f): CHECKS[f.__name__] = {'f': f, 'kinds': kinds.split(), 'limit': limit, 'what': (f.__doc__ or '').strip(), 'fix': fix}; return f
    return d


def worst(L): return max(L, key=lambda q: q[0], default=(0., ''))


def resting(M):
    """Texts that stand still from one moment to the next: only these have to be readable. Yields (time, text, all resting texts)."""
    F = M['frames']
    for i in range(1, len(F)):
        old = {(q['id'], q['s']): q for q in F[i - 1]['texts']}
        T = [q for q in F[i]['texts'] if q['op'] > .55 and q['blur'] < 1.5 and not q.get('hide') and (o := old.get((q['id'], q['s']))) and o['op'] > .55 and max(abs(a - b) for a, b in zip(o['b'], q['b'])) < 6]
        for q in T: yield F[i]['t'], q, T


# ---- HTML scenes: maps, motion graphics, text, photos in depth, SVG places
@check('page', 0, 'read the message; a scene with an error can miss animations')
def page_errors(M):
    """The scene runs without a script error."""
    return float(len(M['errors'])), '; '.join(M['errors'][:2])


@check('page', 0, 'put the file into the project folder')
def files_found(M):
    """Every picture, film, font and script of the scene exists."""
    return float(len(M['missing'])), 'missing: ' + ', '.join(M['missing'][:4])


@check('page', .03, 'move or shrink the text, or make its box larger')
def text_inside(M):
    """No resting text is cut by the picture edge or by its own box."""
    return worst([(q['cut'], f"second {t:.1f}: \"{q['s'][:40]}\" is cut by {q['cut']:.0%}") for t, q, _ in resting(M)])


def cover(a, b):
    w, h = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1]); s = lambda q: max((q[2] - q[0]) * (q[3] - q[1]), 1e-9)
    return w * h / min(s(a), s(b)) if w > 0 and h > 0 else 0.


@check('page', .12, 'give the two texts their own places, or let one leave before the other comes')
def text_apart(M):
    """Two resting texts do not lie on each other."""
    L = []
    for t, q, T in resting(M):
        for r in T:
            if r is not q and r['s'] != q['s'] and r['s'] not in q['s'] and q['s'] not in r['s']: L.append((cover(q['b'], r['b']), f"second {t:.1f}: \"{q['s'][:28]}\" lies on \"{r['s'][:28]}\""))
    return worst(L)


@check('page', 0, 'use at least 18 pixels at 1080 lines, 28 or more for text that matters')
def text_size(M):
    """Resting text is large enough to read on a phone (18 pixels at 1080 lines)."""
    k = min(M['W'], M['H']) / 1080
    return worst([(18 - q['fs'] / k, f"second {t:.1f}: \"{q['s'][:40]}\" is only {q['fs'] / k:.0f} pixels high") for t, q, _ in resting(M) if len(q['s']) > 3])


@check('page', 0, 'show the text longer, or use fewer words')
def text_time(M):
    """A text stands long enough to be read: 0.4 seconds plus 0.28 seconds a word."""
    F, seen = M['frames'], {}
    for f in F:
        for q in f['texts']:
            if q['op'] > .5 and q['blur'] < 2 and q['n'] >= 3 and not q.get('hide'): seen.setdefault((q['id'], q['s']), []).append(f['t'])
    end = F[-1]['t'] if F else 0; same = {}; key = lambda i, s: (i, ''.join(c for c in s if not c.isdigit()) if i.endswith('>') else '')
    for i, s in seen: same[key(i, s)] = same.get(key(i, s), 0) + 1      # captions and running numbers change all the time: not meant here
    return worst([(.4 + .28 * len(s.split()) - (v[-1] - v[0] + 2 * M['step']), f"\"{s[:40]}\" stands {v[-1] - v[0] + M['step']:.1f} s, needs {.4 + .28 * len(s.split()):.1f} s") for (i, s), v in seen.items() if v[-1] < end and same[key(i, s)] < 4])


@check('page', 0, 'use a lighter text colour, or a darker plate behind it')
def text_contrast(M):
    """Resting text stands out from what is behind it (contrast 3 to 1)."""
    return worst([(3 - q['con'], f"second {t:.1f}: \"{q['s'][:40]}\" has contrast {q['con']:.1f} to 1") for t, q, _ in resting(M) if 'con' in q and q['op'] > .85])


@check('page', 0, 'move Bengali text by word or line, and use letter-spacing 0')
def bengali_whole(M):
    """Bengali words are never split into letters or spread apart."""
    B = [(f['t'], q) for f in M['frames'] for q in f['texts'] if q.get('broken')]
    return float(len(B)), B and f"second {B[0][0]:.1f}: \"{B[0][1]['s'][:30]}\" has split or spread letters" or ''


@check('page', 0, 'move the text out of the zones that Facebook and YouTube cover')
def phone_zones(M):
    """In an upright film no text lies under the buttons of the app (top 12 %, bottom 22 %, right column)."""
    W, H = M['W'], M['H']
    if H <= W: return 0., ''
    L = [(1., f"second {t:.1f}: \"{q['s'][:40]}\"") for t, q, _ in resting(M) if (y := (q['b'][1] + q['b'][3]) / 2) < .12 * H or y > .78 * H or (q['b'][2] > .84 * W and .46 * H < y < .78 * H)]
    return worst(L)


@check('page', 3.0, 'let the camera drift, or cut earlier')
def picture_lives(M):
    """The picture never stands completely still for more than 3 seconds."""
    best = run = 0; at = 0
    for i, c in enumerate(M['change']):
        run = run + M['step'] if c < .12 else 0
        if run > best: best, at = run, M['frames'][i + 1]['t']
    return best, f'nothing moves for {best:.1f} s until second {at:.1f}'


@check('page', 1.5, 'draw every moment from the time alone: no random numbers without a seed, no state kept from the frame before')
def same_every_time(M):
    """The same moment always gives the same picture, also after a jump (the renderer works in parallel parts)."""
    return max(M['again'], default=0.), f"a moment looks different after a jump (difference {max(M['again'], default=0.):.1f} of 255)"


# ---- Manim
@check('manim', 0, 'read the message')
def scene_runs(M):
    """Every scene runs to its end."""
    E = [f"{s['scene']}: {s['error']}" for s in M['scenes'] if s.get('error')]; return float(len(E)), '; '.join(E)


@check('manim', .02, 'use place_in_zone, scale_to_fit_width, or a wider camera frame')
def formula_inside(M):
    """Formulas and texts stay inside the camera picture."""
    L = []
    for s in M['scenes']:
        for f in s['frames']:
            c = f['cam']; w = c[2] - c[0]
            for q in f['texts']:
                b = q['b']
                if b[2] < c[0] or b[0] > c[2] or b[3] < c[1] or b[1] > c[3]: continue      # a board the camera is not looking at
                L.append((max(c[0] - b[0], b[2] - c[2], c[1] - b[1], b[3] - c[3]) / w, f"{s['scene']}, second {f['t']:.1f}: \"{q['s'][:40]}\" leaves the picture"))
    return worst(L)


@check('manim', .1, 'use resolve_label_overlaps, or next_to with a larger buff')
def formula_apart(M):
    """Formulas and labels do not lie on each other."""
    L = []
    for s in M['scenes']:
        for f in s['frames']:
            T = f['texts']
            for i in range(len(T)):
                for j in range(i):
                    if T[i]['s'] != T[j]['s']: L.append((cover(T[i]['b'], T[j]['b']), f"{s['scene']}, second {f['t']:.1f}: \"{T[i]['s'][:28]}\" lies on \"{T[j]['s'][:28]}\""))
    return worst(L)


@check('manim', 0, 'make the formula larger (font_size 24 or more), or move the camera closer')
def formula_size(M):
    """Formulas are large enough to read: a line is at least 1.5 % of the picture height."""
    L = []
    for s in M['scenes']:
        for f in s['frames']:
            H = f['cam'][3] - f['cam'][1]
            for q in f['texts']:
                b, c = q['b'], f['cam']
                if len(q['s']) > 3 and b[2] > c[0] and b[0] < c[2] and b[3] > c[1] and b[1] < c[3]: L.append((1.5 - q['h'] / H * 100, f"{s['scene']}, second {f['t']:.1f}: \"{q['s'][:40]}\" is only {q['h'] / H:.1%} of the picture height"))
    return worst(L)


@check('manim', .06, 'use safe_plot, or limit x_range so that the curve stays inside y_range')
def curve_inside(M):
    """A curve does not run out of its axes."""
    return worst([(max(s['curves'], default=0), f"{s['scene']}: a curve leaves its axes by {max(s['curves'], default=0):.0%}") for s in M['scenes']])


@check('manim', 8, 'use DecimalNumber (live_readout_badge) for changing numbers, not MathTex inside always_redraw')
def latex_not_per_frame(M):
    """LaTeX is not started again for every picture (that makes a render 20 times slower)."""
    return worst([(float(s['tex_while_moving']), f"{s['scene']}: LaTeX started {s['tex_while_moving']} times while something moved") for s in M['scenes']])


@check('manim', 0, r'write 3\mathbb{D}, not \mathbb{3D}')
def latex_letters(M):
    r"""No digits inside \mathbb{}: LaTeX draws wrong signs there."""
    B = [b for s in M['scenes'] for b in s['badtex']]; return float(len(B)), B[0] if B else ''


@check('manim', 0, 'write formulas with MathTex')
def latex_for_math(M):
    """Formulas are set with LaTeX, not with plain Text."""
    import re
    B = [(s['scene'], q['s']) for s in M['scenes'] for f in s['frames'] for q in f['texts'] if q['k'] == 'text' and re.search(r'[=^±√∫∑]|\b[a-z]\([a-z]\)', q['s'])]
    return float(len(set(B))), B and f'{B[0][0]}: "{B[0][1][:40]}"' or ''


@check('manim', 3.0, 'add a slow camera move, or cut the wait')
def scene_lives(M):
    """Nothing stands still for more than 3 seconds."""
    L = []
    for s in M['scenes']:
        run = 0
        for f in s['frames']: run = run + f['dt'] if f['still'] else 0; L.append((run, f"{s['scene']}: nothing moves for {run:.1f} s until second {f['t']:.1f}"))
    return worst(L)


# ---- Cinema scenes: Manim filmed in space (assets/onuronon_cinema)
def one(M, f): return worst([f(s) for s in M['scenes'] if not s.get('error')])


@check('cinema', 0, 'read the message')
def film_runs(M):
    """Every scene runs to its end."""
    E = [f"{s['scene']}: {s['error']}" for s in M['scenes'] if s.get('error')]; return float(len(E)), '; '.join(E)


@check('cinema', 0, 'replace cam.cut by cam.go, or write one_take = False into the scene')
def one_take(M):
    """A one-take film has no hard cut."""
    return one(M, lambda s: (float(len(s['cuts'])) if s['one_take'] else 0., f"{s['scene']}: cut at second {', '.join(map(str, s['cuts'][:4]))}"))


@check('cinema', 5.5, 'give this flight more time, or a via point farther from the things it passes')
def camera_soft(M):
    """The camera never jerks: the picture gains or loses speed slowly (picture widths a second, each second)."""
    return one(M, lambda s: (s['jerk'][0], f"{s['scene']}, second {s['jerk'][1]:.1f}: the camera is pushed with {s['jerk'][0]:.1f}"))


@check('cinema', 1.7, 'give this flight more time, or come less close to the thing in focus')
def camera_speed(M):
    """The eye can follow: the picture moves by less than 1.7 picture widths a second."""
    return one(M, lambda s: (s['fastest'][0], f"{s['scene']}, second {s['fastest'][1]:.1f}: the picture runs with {s['fastest'][0]:.1f} widths a second"))


@check('cinema', .5, 'stay longer (hold), come closer (fill), turn the camera to its front (angle), or focus on it')
def formula_gets_its_moment(M):
    """Every formula can be read once: whole, sharp, large, from the front, long enough for its length."""
    L = []
    for s in M['scenes']:
        for q in s.get('texts', []):
            need = min(2., .5 + .035 * len(re.sub(r'\\[a-zA-Z]+|[{}^_ ]', '', q['s']))); L.append((need - q['read'], f"{s['scene']}: \"{q['s'][:40]}\" (from second {q['from']}) can be read for only {q['read']:.1f} s, it needs {need:.1f}"))
    return worst(L)


@check('cinema', .12, 'use a smaller fill, or let the camera look at the formula too: cam.go(VGroup(graph, formula))')
def formula_in_frame(M):
    """While the camera rests, no sharp formula is cut by the edge of the picture."""
    return one(M, lambda s: worst([(q[0], f"{s['scene']}, second {q[2]}: {q[0]:.0%} of \"{q[1][:40]}\" lies outside") for q in s['cut_off']]))


@check('cinema', .3, 'move the thing or choose another angle')
def nothing_in_the_way(M):
    """No solid thing stands between the resting camera and a formula."""
    return one(M, lambda s: worst([(q[0], f"{s['scene']}, second {q[2]}: \"{q[1][:40]}\" is hidden behind a solid thing") for q in s['blocked']]))


@check('cinema', 0, 'lead the flight round it with via=[(x, y, z)]')
def camera_outside(M):
    """The camera never flies through a solid thing."""
    return one(M, lambda s: (float(len(s['inside'])), f"{s['scene']}: the camera is inside a solid thing at second {', '.join(map(str, s['inside'][:3]))}"))


@check('cinema', 2.5, 'begin the next animation or flight earlier, or add cam.orbit or cam.push')
def always_new(M):
    """Something new happens all the time: at most 2.5 seconds without an animation or a flight."""
    return one(M, lambda s: (s['longest_gap'][0], f"{s['scene']}: nothing new for {s['longest_gap'][0]:.1f} s from second {s['longest_gap'][1]:.1f}"))


@check('cinema', 0, 'measure the drawing against the formula: self.prove(formula, lambda: measured, lambda: calculated); if a proof fails, repair the drawing or the formula')
def formulas_proven(M):
    """Every formula in space is true for what is drawn: measured on the drawing and calculated, four times a second."""
    L = []
    for s in M['scenes']:
        L += [f"\"{q['s'][:50]}\" is wrong by {q['worst']:.1%} at second {q['at']}" if q['n'] else f"the proof of \"{q['s'][:50]}\" never ran" for q in s.get('proofs', []) if not q['n'] or q['worst'] > q['tol']]
        L += [f"\"{q['s'][:50]}\" has no proof" for q in s.get('formulas', []) if not q['proven']]
    return float(len(L)), '; '.join(L[:4])


@check('cinema', 0, "name it beside the line, arc or curve that it means: self.tag('h', lambda: point, colour), at the same time as the formula")
def symbols_shown(M):
    """Every symbol of a formula stands at the thing it means, in the same picture, for at least one second."""
    L = [f"{', '.join(q['missing'])} of \"{q['s'][:40]}\" is not shown" for s in M['scenes'] for q in s.get('formulas', []) if q['missing']]; return float(len(L)), '; '.join(L[:5])


@check('cinema', 0, 'let it come with self.add(thing) (draws itself in), Appear, Create or TextIn, and go with self.remove or Leave; for a thing with a condition use self.only_while(thing, lambda: ...); no at_once=True')
def nothing_pops(M):
    """Nothing appears or vanishes from one picture to the next: lines are drawn, letters written, bodies grow, everything leaves softly."""
    return one(M, lambda s: (float(len(s.get('sudden', []))), f"{s['scene']}: " + '; '.join(f'"{n}" {w} suddenly at second {t}' for t, n, w in s.get('sudden', [])[:4])))


@check('cinema', 0, 'Graph(...) for axes, Vec(a, b, colour) for every force or speed, PEN[...] for line widths, no font= in Text')
def drawn_with_care(M):
    """Drawn as a careful person would: axes end in arrow heads, every force is an arrow and slimmer than the rope or rod it acts on, words have the typeface of the formulas."""
    return one(M, lambda s: (float(len(s.get('pens', []))), f"{s['scene']}: " + '; '.join(s.get('pens', [])[:3])))


@check('cinema', 1, 'use only go, visit and push in a LayerScene, tilt at most 4 degrees; give the flight more time so that it has come to rest')
def looks_ahead(M):
    """Flat drawings in space (LayerScene): the camera looks along Y, at most a small tilt while it moves, and exactly straight at rest, so circles stay round and right angles right."""
    def f(s):
        a, ta, b, tb = s.get('ahead') or [0, 0, 0, 0]
        return (a / 5, f"{s['scene']}, second {ta}: the camera is turned away by {a:.1f} degrees") if a / 5 > b / .2 else (b / .2, f"{s['scene']}, second {tb}: the camera rests, but is turned by {b:.2f} degrees")
    return one(M, f)


@check('cinema', .12, 'move the via points away from the line, or let the line leave (Leave) before the camera comes')
def no_line_at_the_lens(M):
    """The camera keeps away from lines and curves: one that is nearer than about eight times its width flashes over the whole picture."""
    return one(M, lambda s: (s.get('at_lens', [0, 0])[0], f"{s['scene']}, second {s.get('at_lens', [0, 0])[1]}: the camera flies through a line"))


@check('cinema', .22, 'close the lens (f=11 to 22). Blur is for one moment with a reason, not for the whole film')
def mostly_sharp(M):
    """Things in the picture are sharp: on average at most about one in five is out of focus."""
    return one(M, lambda s: (s.get('soft', 0.), f"{s['scene']}: {s.get('soft', 0.):.0%} of the things are blurred on average, most at second {s.get('soft_at', 0)}"))


@check('cinema', 1, 'take glow() away; colour and thickness lead the eye')
def glow_is_rare(M):
    """At most one thing glows at a time."""
    return one(M, lambda s: (float(s.get('glows', 0)), f"{s['scene']}: {s.get('glows', 0)} things glow at the same time"))


@check('cinema', .8, 'move one of the two texts, or let the first one leave before the second one comes')
def texts_apart(M):
    """No formula, word or symbol lies on another one."""
    def f(s):
        L = s.get('overlap') or [[0., '', '', 0]]
        return L[0][0], f"{s['scene']}: " + '; '.join(f'"{a[:40]}" and "{b[:40]}" on each other for {d:g} s from second {t}' for d, a, b, t in L[:3])
    return one(M, f)


# ---- Finished videos and sound (from any engine, also cinematic-film, onetake and moneyprinterturbo-video)
@check('video sound', 2, 'master again with scripts/mix_episode_audio.py (-14 LUFS)')
def loudness(M):
    """The film is as loud as YouTube and Facebook expect (-14 LUFS, 2 up or down)."""
    return (abs(M['lufs'] + 14), f"{M['lufs']:.1f} LUFS") if M.get('lufs') is not None else (0., '')


@check('video sound', -.9, 'lower the limiter to -1.5 dBTP')
def no_clipping(M):
    """The loudest point stays under -1 dB."""
    return (M['peak'], f"peak {M['peak']:.1f} dB") if M.get('peak') is not None else (-9., '')


@check('video sound', 5, 'let the music or the sound of the place go on')
def no_dead_sound(M):
    """No hole of silence longer than 5 seconds."""
    return worst([(b - a, f'silent from second {a:.1f} to {b:.1f}') for a, b in M.get('silence', [])])


@check('video', .3, 'cut both to the same length')
def sound_as_long_as_picture(M):
    """Sound and picture end together."""
    return (abs(M['audio'] - M['duration']), f"picture {M['duration']:.2f} s, sound {M['audio']:.2f} s") if M.get('audio') else (0., '')


@check('video', 3.0, 'cut earlier, or let the camera drift')
def film_lives(M):
    """The film never freezes for more than 3 seconds."""
    return worst([(b - a, f'frozen from second {a:.1f} to {b:.1f}') for a, b in M['still']])


@check('video', .8, 'close the gap between the two clips')
def no_black_hole(M):
    """No black gap inside the film (the first and last two seconds may be dark)."""
    return worst([(b - a, f'black from second {a:.1f} to {b:.1f}') for a, b in M['black'] if a > 2 and b < M['duration'] - 2])


@check('video', 3, 'fewer or softer flashes; more than 3 a second can cause seizures')
def no_strobe(M):
    """At most 3 bright flashes in one second (safety rule for viewers)."""
    return float(M['flash'][0]), f"{M['flash'][0]} flashes in the second from {M['flash'][1]:.1f}"


@check('video', 0, 'render at 1920x1080 or 1080x1920, 24 pictures a second or more')
def film_format(M):
    """Full HD and at least 23.9 pictures a second."""
    bad = min(M['W'], M['H']) < 1080 or M['fps'] < 23.9; return float(bad), f"{M['W']}x{M['H']}, {M['fps']:.0f} pictures a second"


# ---- Captions
@check('captions', 21, 'show fewer words, or let the caption stand longer')
def caption_speed(M):
    """A caption can be read in its time: at most 21 characters a second."""
    return worst([(len(s) / max(b - a, .01), f'second {a:.1f}: "{s[:40]}" needs {len(s) / max(b - a, .01):.0f} characters a second') for a, b, s in M['cues'] if len(s) > 12])


@check('captions', .05, 'end a caption before the next one starts')
def caption_order(M):
    """Captions do not overlap in time and end after they begin."""
    C = M['cues']; return worst([(C[i][1] - C[i + 1][0], f'second {C[i + 1][0]:.1f}: two captions at once') for i in range(len(C) - 1)] + [(a - b + .06, f'second {a:.1f}: caption without length') for a, b, _ in C])


@check('captions', 0, 'split it into two captions')
def caption_length(M):
    """A caption has at most 90 characters (two lines)."""
    return worst([(len(s) - 90, f'second {a:.1f}: {len(s)} characters') for a, _, s in M['cues']])


# ---- Sound lists (sound.json of any film)
def busiest(T, span):
    """The most moments inside one stretch of time: (number, begin)."""
    return max(((sum(1 for u in T if t <= u < t + span), t) for t in T), default=(0, 0.))


@check('score', 0, 'use another sound, or fill in licence, credit, proof (sound/SOUND_LICENCES.md)')
def sound_rights(M):
    """Every voice, music file and clip has a licence for films that earn money."""
    B = [r for r in M['rights'] if not r[1]]; return float(len(B)), '; '.join(f'{r[0]}: {r[2]}' for r in B[:3])


@check('score', -8.5, 'lower music, place or effects at this moment ("levels", "db"), then mix again')
def voice_is_clear(M):
    """Every sentence stands at least 8.5 dB above music and sounds."""
    return worst([(-c, f'second {s[0]:.1f}: the voice is only {c:.1f} dB above the rest') for c, s in zip(M.get('clear', []), M.get('said', []))]) if M.get('clear') else (-99., '')


@check('score', 4, 'keep a whoosh only where something really flies past')
def no_whoosh_everywhere(M):
    """At most 4 whooshes or swells in a minute: no whoosh on every cut."""
    n, t = busiest([t for t, k in M['events'] if k in ('whoosh', 'swell')], 60); return float(n), f'{n} whooshes in the minute from second {t:.1f}'


@check('score', 12, 'raise "gap" of the event file, or name the unimportant ones under "without"')
def few_small_sounds(M):
    """At most 12 clicks, pops and ticks in 30 seconds."""
    n, t = busiest([t for t, k in M['events'] if k in ('tick', 'pop', 'soft_hit', 'count', 'route', 'switch', 'shimmer', 'chalk')], 30); return float(n), f'{n} small sounds in the 30 seconds from second {t:.1f}'


@check('score', 90, 'change the mood with the story, or let the music rest for a while')
def music_changes(M):
    """The same mood of music lasts at most 90 seconds."""
    L = []
    for a, b, m in M['music']:
        if L and L[-1][2] == m and a - L[-1][1] < 2: L[-1][1] = b
        else: L.append([a, b, m])
    return worst([(b - a, f'"{m}" from second {a:.0f} to {b:.0f}') for a, b, m in L if m != 'file'])


@check('score', 4, 'put a quiet place under it, for example "room" at -44')
def something_is_heard(M):
    """No hole longer than 4 seconds without place, music, voice or clip."""
    S = sorted([q[:2] for q in M['places'] + M['music'] + M['clips'] + M.get('said', [])]); t, L = 0, []
    for a, b in S + [[M['duration'], M['duration']]]:
        if a > t: L.append((a - t, f'nothing from second {t:.1f} to {a:.1f}'))
        t = max(t, b)
    return worst(L)


@check('score', 0, 'cut the list to the length of the film, or correct "length"')
def sounds_inside_film(M):
    """No sound begins after the end of the film."""
    B = [e for e in M['events'] if e[0] >= M['duration'] or e[0] < 0]; return float(len(B)), f'{len(B)} sounds after the end, first at second {B[0][0]:.1f}' if B else ''


@check('score', 0, 'mix again: sound.py FILM/sound.json')
def mix_is_new(M):
    """The mixed sound was made from the present sound list."""
    return float(M.get('fresh') is False), 'sound.json was changed after the last mix'


# ---- films made of clips, photos and talking heads (edit.json)
@check('edit', 0, 'correct the list where the message points to, then edit.py show FILM')
def edit_is_whole(M):
    """The list has no error and every shot has a picture."""
    B = M['errors'] + [f"shot {s['id']} at second {s['a']:.1f} has no picture" for s in M['shots'] if not s['file'] and not s['made']]; return float(len(B)), '; '.join(B[:3])


@check('edit', 0, 'media.py add FILE --film FILM --licence ..., or take another picture with media.py find')
def picture_rights(M):
    """Every clip, photo and film has a written licence for films that earn money."""
    B = [r for r in M['rights'] if not r[1]]; return float(len(B)), '; '.join(f'{r[0]}: {r[2]}' for r in B[:3])


@check('edit', .05, 'use "until": the next spoken word, or take from and to out of edit.py words FILE')
def cut_between_words(M):
    """No cut bites into a spoken word."""
    return worst([(d, f'shot {i} {side} {d:.2f} s inside the word "{w}"') for i, side, w, d in M['bites']])


@check('edit', 7., 'cut to B-roll, change the size of the picture (zoom), or bring a card on a spoken word')
def something_new(M):
    """At least every 7 seconds something new is seen: a cut, a picture or a card."""
    T = [0.] + [t for t in M['changes'] if t < M['duration']] + [M['duration']]; return worst([(b - a, f'nothing new from second {a:.1f} to {b:.1f}') for a, b in zip(T, T[1:])])


@check('edit', 0, 'use another part ("from") or another file; a photo may come back with another place ("at", "crop")')
def no_picture_twice(M):
    """The same moment of a clip, or the same view of a photo, is not shown twice."""
    B = []; S = [s for s in M['shots'] if s['file']]
    for i, a in enumerate(S):
        for b in S[i + 1:]:
            if a['file'] == b['file'] and (a['at'] == b['at'] if a['still'] else min(a['e'], b['e']) - max(a['s'], b['s']) > .4): B.append(f"{a['file']} at seconds {a['a']:.1f} and {b['a']:.1f}")
    return float(len(B)), '; '.join(B[:3])


@check('edit', .9, 'give the card "on": the spoken word instead of "t"')
def card_on_its_word(M):
    """A card whose words are spoken comes with the voice, at most 0.9 seconds away."""
    return worst([(abs(c['a'] - c['said']), f"\"{c['text'][:40]}\" comes {abs(c['a'] - c['said']):.1f} s {'after' if c['a'] > c['said'] else 'before'} it is said") for c in M['cards'] if c['said'] is not None and not c.get('on')])


@check('edit', 1., 'let the card stand longer ("until", "dur"), or use fewer words')
def card_time(M):
    """A card can be read: 0.5 seconds and 0.2 more for each word, half as much for words that are spoken at the same time."""
    need = lambda c: .5 + (.1 if c['said'] is not None else .2) * c['n']; return worst([(need(c) / max(.05, c['b'] - c['a']), f"\"{c['text'][:40]}\" stands {c['b'] - c['a']:.1f} s, it needs {need(c):.1f} s") for c in M['cards'] if c['n']])


@check('edit', .04, 'move it ("at", "box"), or put it "behind" the person')
def face_is_free(M):
    """No text on the face of the person who speaks."""
    return worst([(c['head'], f"\"{c['text'][:40]}\" covers {c['head']:.0%} of the head") for c in M['cards']])


@check('edit', -3., 'leave "shade" on, choose a calmer place ("at"), a "ground", or a lighter accent')
def text_stands_out(M):
    """The letters of a card stand out from the picture around them, contrast 3 or more."""
    return worst([(-c['con'], f"\"{c['text'][:40]}\" has a contrast of only {c['con']:.1f}") for c in M['cards'] if c.get('con')]) if any(c.get('con') for c in M['cards']) else (-99., '')


@check('edit', 1., 'give both the same "grade", correct one with {"look": ..., "exp": ..., "sat": ...}, or put a real transition between them')
def colours_fit(M):
    """Two clips side by side do not jump in brightness or colour."""
    J = {round(s['a'], 2): s['join'] for s in M['shots']}; F = {s['id']: s['file'] for s in M['shots'] if s['voice']}; k = lambda a, b: 3. if F.get(a) and F.get(a) == F.get(b) else 1.      # pieces of one talk must look the same
    return worst([(k(a, b) * max(l / 32, c / 26), f'at second {t:.1f} from {a} to {b}: brightness {l:.0f}, colour {c:.0f}') for t, l, c, a, b in M['colour'] if not J.get(round(t, 2))])


@check('edit', .34, 'let most cuts be plain cuts; keep a transition for a new chapter or a real jump')
def plain_cuts(M):
    """At most a third of the cuts is a special transition (from 9 shots on)."""
    n = len(M['shots']) - 1; k = sum(bool(s['join']) for s in M['shots']); return (k / n if n >= 8 else 0.), f'{k} of {n} cuts are special transitions'


@check('edit', .2, 'move the person or the text ("at"), make the text smaller, or write "hide": true on a layer that shall be covered')
def letters_free(M):
    """A person or a picture in front of a word of a world hides at most a fifth of its letters, so that the word can be read."""
    return worst([(k / m, f'"{t[:40]}" in station {s}: {k} of {m} letters are hidden') for s, t, k, m in M.get('hidden', []) if m]) if M.get('hidden') else (0., '')


@check('edit', 3.5, 'let another layer come on a spoken word (note, mark, number, picture), or begin the next station earlier')
def world_is_busy(M):
    """In a world something new comes at least every 3.5 seconds; the examples bring it every 0.3 to 0.8 seconds."""
    return worst([(g, f'nothing new comes for {g:.1f} s from second {t:.1f}') for g, t in M.get('calm', [])]) if M.get('calm') else (0., '')


@check('edit', 1, 'give the stations other flights ("fly": left, right, up, down, in, out, far, dive, diagonal)')
def flights_differ(M):
    """The camera does not fly the same way three times in a row."""
    n = best = 0; w = ''
    for s, a, b in M.get('flights', []):
        n = n + 1 if a == b else 0
        if n > best: best, w = n, f'station {s}: "{a}" for the {n + 1}th time in a row'
    return float(best), w


@check('edit', 1., 'help with points: "cut": {"keep": [[x, y]], "drop": [[x, y]]}, or show the photo in a frame (torn, border, feather)')
def cut_outs_clean(M):
    """The outline of a cut-out is sure: no half transparent parts, no mask that jumps from picture to picture."""
    return worst([(d, f'{f} in station {s}: the outline is a guess in many places ({d:.1f})') for s, f, d in M.get('cuts', [])]) if M.get('cuts') else (0., '')


@check('edit', .3, 'choose another point ("at", "t") or a larger "size", end the label earlier ("until"), or move it ("offset")')
def labels_stick(M):
    """A label that follows a thing holds it and stays inside the picture."""
    return worst([(max(a, b), f'"{t[:30]}" in station {s}: ' + (f'the thing is lost for {a:.0%} of the time' if a >= b else f'outside the picture for {b:.0%} of the time')) for s, t, a, b in M.get('follow', [])]) if M.get('follow') else (0., '')


@check('edit', .004, 'write "full": true (or a larger "w") on the layer, or a calmer "drift" and "orbit" on the station')
def picture_is_covered(M):
    """A photo, clip or map that fills the picture never shows its edge while the camera wanders."""
    return worst([(b, f'{f} in station {s}: an edge shows, {b:.1%} of the picture is bare') for s, f, b in M.get('bare', [])]) if M.get('bare') else (0., '')


@check('edit', .12, 'give the words more room ("at"), a smaller "size", or let the first ones leave ("until")')
def words_apart(M):
    """Words of the same size do not lie on each other."""
    return worst([(c, f'"{a[:30]}" and "{b[:30]}" in station {s} lie on each other ({c:.0%})') for s, a, b, c in M.get('clash', [])]) if M.get('clash') else (0., '')


@check('edit', 10, 'choose another "side" for the place, fewer places at the same time, or a closer "span"')
def map_names_free(M):
    """A name on a map does not lie on another name or point and does not leave the map."""
    return worst([(b, f'"{t}" on the map in station {s} lies on something or at the edge') for s, t, h, b in M.get('names', [])]) if M.get('names') else (0., '')


@check('edit', 0, 'give the places a larger "size" (.046 on a full map, .06 or more on a small sheet)')
def map_names_large(M):
    """Names on a map are at least 3 % of the picture high, so that a telephone shows them."""
    T = [(t, h, s) for s, t, h, b in M.get('names', []) if h < .03]; return float(len(T)), ', '.join(f'"{t}" in station {s} ({h:.1%})' for t, h, s in T[:4])


@check('edit', .34, 'let the station begin on a word nearer to the beat, or give "beat" more "snap"')
def cuts_on_beat(M):
    """With "beat", at most a third of the cuts lies more than 0.07 s from a beat."""
    B = M.get('beat') or []; O = [t for t, d in B if d > .07]; return (len(O) / len(B) if len(B) > 3 else 0.), f'{len(O)} of {len(B)} cuts lie beside the beat: ' + ', '.join(f'{t:.1f}' for t in O[:8])
