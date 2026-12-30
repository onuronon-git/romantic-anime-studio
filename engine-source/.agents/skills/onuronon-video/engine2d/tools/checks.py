"""Picture-based checks. Each looks at the rendered image, not at the numbers the engine
set for itself. A check returns (score, detail); it passes when score <= limit."""
import json, pathlib, hashlib
import numpy as np, cv2


def load(folder):
    folder = pathlib.Path(folder); m = json.loads((folder / 'meta.json').read_text())
    for f in m['frames']:
        f['img'] = cv2.imread(str(folder / f['file']))
    return m['frames']


def region(f, box):
    ox, oy = f.get('origin', [0, 0]); s = f.get('scale', 1); x, y, w, h = box
    a = f['img'][max(0, int((y - oy) * s)):max(0, int((y - oy + h) * s)), max(0, int((x - ox) * s)):max(0, int((x - ox + w) * s))]
    return a


lum = lambda a: a[..., 2] * .3 + a[..., 1] * .59 + a[..., 0] * .11


def mouth_blob(F):
    """Black shape pasted over the mouth: share of the mouth area that is black and colourless."""
    v = []
    for f in F:
        x, y, w, h = f['mouth']; q = f.get('headYaw') or 0; c = w * .42 * min(1, max(0, abs(q) - 20) / 42); x += c if q < 0 else 0; w -= c      # in a turned face the box reaches past the cheek into hair and background
        a = region(f, [x, y + h * .5, w, h * .5] if f.get('moustache') else [x, y, w, h]).astype(np.int32)      # a moustache is allowed to be black
        if a.size and f['headH'] > 200 and abs(f.get('headYaw') or 0) < 62:      # too small, or side view: cannot judge
            v.append(((lum(a) < 48) & (a[..., 2] - a[..., 1] < 20)).mean())
    return (max(v), f'worst {max(v):.1%} of the mouth area is black') if v else (0, 'no close enough view')


def mouth_follows_voice(F):
    """How open the mouth looks must go up and down with the loudness of the voice."""
    op = []
    for f in F:
        a = region(f, f['lips']).astype(np.int32); op.append(((lum(a) < 70) | ((a.max(-1) - a.min(-1) < 58) & (lum(a) > 120))).mean())   # dark inside of the mouth, or teeth
    op = np.array(op); vo = np.array([f['voice'] for f in F]); k = np.ones(3) / 3
    c = max(np.corrcoef(np.convolve(op, k, 'same')[1 + s:len(op) - 1], np.convolve(vo, k, 'same')[1:len(vo) - 1 - s])[0, 1] for s in (0, 1))
    return 1 - c, f'match with the voice {c:.2f} (1 is perfect), {len(F)} frames'


def blink_closes(F):
    """At a blink the white of the eye has to disappear from the picture."""
    white = lambda f: np.mean([((lambda a: (lum(a) > 120) & (a.max(-1).astype(int) - a.min(-1) < np.minimum(45, .2 * a.max(-1))))(region(f, f[e]))).mean() for e in ('eyeR', 'eyeL') if region(f, f[e]).size and not (e == 'eyeR' and f.get('headYaw', 0) < -75 or e == 'eyeL' and f.get('headYaw', 0) > 75)])      # in profile the far eye is hidden: only the background is there
    o = [white(f) for f in F if f['blink'] < .02]; c = [white(f) for f in F if f['blink'] > .97]
    if not o or not c: return 1., 'no blink in the sample'
    r = np.mean(c) / max(1e-4, np.mean(o)); return r, f'{r:.0%} of the eye white is still visible when closed'


def elbow_clean(F):
    """No ring, patch or crossed strokes in the middle of the elbow. Needs flat pictures."""
    v = []
    for f in F:
        for n, T in enumerate(f['tubes']):
            x, y, r = T[len(T) // 2]; a = region(f, [x - r * .5, y - r * .5, r, r])
            if n == f.get('far') and any((x - p) ** 2 + (y - q) ** 2 < (s + r * .7) ** 2 for p, q, s in f['tubes'][1 - n]): continue      # the far elbow is hidden behind the near arm
            if a.shape[0] < 12 or a.shape[1] < 12: continue
            v.append((lum(a) < 34).mean())
    return max(v), f'worst elbow has {max(v):.1%} ink in its centre'


def limbs_solid(F):
    """No see-through gap anywhere along the sleeves. Needs flat pictures (magenta behind)."""
    bad = n = 0
    for f in F:
        H, W = f['img'].shape[:2]
        for T in f['tubes']:
            for x, y, r in T:
                for q in (-.55, 0, .55):
                    X, Y = int(x + q * r), int(y)
                    if 0 <= X < W and 0 <= Y < H and np.hypot(q * r, 0) < r * .7:
                        n += 1; b, g, r_ = f['img'][Y, X].astype(int); bad += (b > 200 and r_ > 200 and g < 90)
    return bad / max(1, n), f'{bad} of {n} points on the sleeves show the background'


def picture_edges(F):
    """The background must reach every edge of the frame (no dark band)."""
    v = []
    for f in F:
        if f.get('drawn'): v.append(0.); continue      # a set drawn by code has no edge
        g = lum(f['img'].astype(np.float32)); H, W = g.shape
        # a missing picture shows as a sudden step; a vignette darkens gradually
        for s in (g[::-1], g):
            p = np.convolve(s[:90, W // 5:4 * W // 5].mean(1), np.ones(3) / 3, 'valid')
            step = p[14:] - p[:-14]; near = p[:40].min() / max(1, p[60:].mean())
            v.append(float(step[:60].max() / max(6, p[60:].mean())) * (near < .6))
    return max(v), f'strongest step at the top or bottom edge: {max(v):.0%}'


def head_in_frame(F):
    F = [f for f in F if not f.get('thing')] or F      # a close-up of hands holds no face
    v = [max(0, (f['headH'] * .035 - f['crown'][1]) / f['headH']) for f in F]
    return max(v), f'worst: {max(v):.1%} of the head is cut or touches the top'


def face_exposure(F):
    F = [f for f in F if not f.get('thing')] or F
    v = []
    for f in F:
        w = f['headH']; a = region(f, [f['mouth'][0], f['crown'][1] + w * .3, f['mouth'][2], w * .6])
        if a.size: v.append(((a[..., 2] >= 253) & (a[..., 1] >= 200)).mean())      # warm skin may be full red and still keep its colour
    return max(v), f'{max(v):.1%} of the face is burnt out'


def light_edge(F):
    """How abruptly the coloured light changes on the skin. The picture holds the face twice: left without, right with that light."""
    v = []
    for f in F:
        im = f['img'].astype(np.float32); n = im.shape[1] // 2; w = f['headH']; ox, oy = f['origin']; a, b = lum(im[:, :n]), lum(im[:, n:2 * n])
        d = max(2, round(w * .02)); k = max(3, round(w * .012) | 1); skin = cv2.erode((a > 110).astype(np.uint8), np.ones((k, k)))
        cx = (f['crown'][0] + f['chin'][0]) / 2 - ox; y0, y1 = f['crown'][1] - oy + w * .3, f['chin'][1] - oy - w * .03; box = np.zeros_like(skin); box[int(max(0, y0)):int(max(0, y1)), int(max(0, cx - w * .3)):int(cx + w * .3)] = 1; skin &= box
        if skin.sum() < 400: continue
        m = skin.astype(np.float32); K = (k, k); r = cv2.blur(b / np.maximum(a, 1) * m, K) / np.maximum(cv2.blur(m, K), 1e-3); top = max(np.percentile(r[skin > 0], 95), .15)
        for ax in (0, 1):
            p, q = np.roll(r, d, ax), np.roll(r, -d, ax); ok = (skin & np.roll(skin, d, ax) & np.roll(skin, -d, ax)) > 0
            if ok.sum() > 300: v.append((np.percentile(np.abs(p - q)[ok], 97) / top, f['t']))
    s, t = max(v, default=(0., 0.)); return float(s), f'the light on the face jumps by {s:.0%} within a twentieth of the head, at {t:.1f} s'


def turn_smooth(F):
    """Head turn without a jump: biggest picture change between neighbours against the usual change."""
    P = [cv2.resize(cv2.GaussianBlur(f['img'], (0, 0), 3), (160, 168)).astype(np.float32) for f in F]
    d = np.array([np.abs(a - b).mean() for a, b in zip(P, P[1:])]); side = [abs((f.get('headYaw', 0) + 180) % 360 - 180) > 110 for f in F]; d = d * np.array([.5 if p != q else 1 for p, q in zip(side, side[1:])]); s = np.sort(d)      # where the face goes out of sight the picture changes twice as much by nature
    r = s[-1] / max(1e-3, s[-6:-1].mean()); return r, f'biggest step is {r:.1f} times its neighbours'


def neck_steady(F):
    """A neck keeps its width and its place in a head turn: no swelling, no jump, no second neck beside the first."""
    N = [f.get('neck') for f in F]; v = []; who = [f.get('who') for f in F]      # the camera may go from one person to another: two necks are not compared
    for a, b, p_, q_ in zip(N, N[1:], who, who[1:]):
        if a and b and p_ == q_: v += [abs(p[s] - q[s]) for p in a for q in b for s in (0, 1)]
    for a in N:
        if a and len(a) > 1: v += [abs(a[0][s] - a[1][s]) for s in (0, 1)]
    w = max(v, default=0.); return float(w), f'a side of the neck moves {w:.1f} cm from one picture to the next'


def no_ghost(F):
    """Two drawings may only be mixed for a few frames of a turn, never while resting."""
    run = best = 0
    for f in F:
        m = any(.05 < f['fade'][p]['b'] < 1 or .05 < f['fade'][p]['a'] < 1 for p in ('head', 'torso')); run = run + 1 if m else 0; best = max(best, run)
    return best, f'longest mix of two drawings: {best} frames in a row'


CHECKS = {k: v for k, v in list(globals().items()) if callable(v) and v.__doc__ or k == 'head_in_frame' or k == 'face_exposure'}
CHECKS = {k: CHECKS[k] for k in ('mouth_blob', 'mouth_follows_voice', 'blink_closes', 'elbow_clean', 'limbs_solid', 'picture_edges', 'head_in_frame', 'face_exposure', 'light_edge', 'turn_smooth', 'neck_steady', 'no_ghost')}

# always checked, although no wrong picture has been stored for them yet
BASIC = {'blink_closes': .25, 'mouth_follows_voice': .5, 'limbs_solid': 0}


# ---- movement checks: read numbers (motion.json), no pictures at all ----
def _runs(M):
    """Frames grouped by shot, because a camera cut may change everything at once."""
    for s, T in [(s, T) for s in M['shots'] for T in (list(M['tracks'].values()) if M.get('tracks') else [M['P']])]:      # every person on their own
        P = [p for p in T if s['from'] - 1e-6 <= p['t'] < s['to'] - 1e-6]
        if len(P) > 2: yield P


def _worst(v): return max(v, default=(0., 0.))


def palm_turn(M):
    """How fast a palm turns. A relaxed person stays under about 900 degrees a second."""
    v = []
    for P in _runs(M):
        for s in 'RL':
            n = np.array([p['arms'][s]['n'] for p in P]); a = np.degrees(np.arccos(np.clip((n[1:] * n[:-1]).sum(1), -1, 1))) / np.diff([p['t'] for p in P]); i = int(a.argmax()); v.append((float(a[i]), P[i]['t']))
    w = _worst(v); return w[0], f'fastest palm turn {w[0]:.0f} degrees a second, at {w[1]:.2f} s'


def finger_detour(M):
    """Fingers go straight from one hand shape to the next. A detour means they pass through a third shape."""
    v = []
    for P in _runs(M):
        for s in 'RL':
            f = np.array([p['arms'][s]['fingers'] for p in P], float); W = min(20, len(P) - 1); tv = np.vstack([np.zeros(f.shape[1]), np.abs(np.diff(f, axis=0)).cumsum(0)])
            for i in range(len(P) - W):
                d = (tv[i + W] - tv[i]) - np.abs(f[i + W] - f[i]); v.append((float(d.max()), P[i]['t']))
    w = _worst(v); return w[0], f'largest finger detour {w[0]:.0f} degrees, near {w[1]:.2f} s'


def wrist_bend(M):
    """A wrist bends to about 70 degrees, not more."""
    v = []
    for P in _runs(M):
        for p in P:
            for s in 'RL':
                a = p['arms'][s]; f = np.subtract(a['wrist'], a['elbow']); f = f / np.linalg.norm(f); v.append((float(np.degrees(np.arccos(np.clip(np.dot(f, a['d']), -1, 1)))), p['t']))
    w = _worst(v); return w[0], f'strongest wrist bend {w[0]:.0f} degrees, at {w[1]:.2f} s'


def hand_step(M):
    """A hand never jumps to a new direction from one frame to the next."""
    v = []
    for P in _runs(M):
        for a, b in zip(P, P[1:]):
            if b.get('hit'): continue      # a fist that strikes is meant to be fast
            for s in 'RL': v.append((float(np.linalg.norm(np.subtract(a['arms'][s]['d'], b['arms'][s]['d']))), b['t']))
    w = _worst(v); return w[0], f'biggest step of hand direction in one frame {w[0]:.2f}, at {w[1]:.2f} s'


def view_rest(M):
    """Never hold a turn where two drawings are mixed."""
    best = (0, 0.)
    for P in _runs(M):
        for k in ('head', 'torso'):
            r = 0
            for p in P: r = r + 1 if p['mix'][k] else 0; best = max(best, (r, p['t']))
    return best[0], f'longest mix of two drawings {best[0]} frames, at {best[1]:.2f} s'


def arm_reach(M):
    """The hand target must be within the length of the arm."""
    w = _worst([(p['arms'][s]['miss'], p['t']) for T in (list(M['tracks'].values()) if M.get('tracks') else [M['P']]) for p in T for s in 'RL']); return w[0], f'worst missed hand target {w[0]:.1f} cm, at {w[1]:.2f} s'


def body_ratios(M):
    """Every body part must have a natural length against the others. The numbers come from proportions.py."""
    R = [(r[4], p['name'], r) for p in M.get('people') or [] for r in p['ratios']]
    if not R: return 1., 'the scene does not name its characters in __people'
    d, n, r = max(R, key=lambda q: q[0]); return d, (f'{n}: {r[0]} is {r[1]:.3f}, natural is {r[2]} to {r[3]}' if d > 0 else f'{len(R)} body ratios natural')


def size_in_scene(M):
    """Size of people and creatures against known objects in the same picture, at the depth where they stand."""
    if 'ground' not in M: return 1., 'the scene does not tell its known objects in __ground (null only for a scene without ground or objects)'
    if not M['ground']: return 0., 'no ground in this scene'
    q = [(g['y'], g['px'] / g['cm']) for g in M['ground']]; a, b = min(q), max(q); h = M.get('horizon')
    if h is None:
        if b[0] - a[0] < 1 or b[1] <= a[1]: return 1., 'two known objects at different depths are needed, or __horizon'
        h = (a[1] * b[0] - b[1] * a[0]) / (a[1] - b[1])
    u = np.mean([s / (y - h) for y, s in q]); w = max(((abs(p['pxPerCm'] / max(1e-6, (p['floor'] - h) * u) - 1), p['name'], p['pxPerCm'] / max(1e-6, (p['floor'] - h) * u)) for p in M['people']), key=lambda r: r[0])
    return float(w[0]), f'{w[1]} is drawn at {w[2]:.0%} of the natural size for this place'


def far_arm_order(M):
    """An arm on the far side of the body must be drawn behind the legs, unless the hand lies on the lap."""
    bad, n, at = 0, 0, 0.
    for P in _runs(M):
        for p in P:
            f = p.get('farArm')
            if not f: continue
            n += 1
            if f['yaw'] > 40 and f['drop'] > 28 and f['hand'] < f['thigh'] - 2 and not f['behind']: bad += 1; at = p['t']
    return bad / max(1, n), f'the far arm lies in front of the legs in {bad} of {n} moments, last at {at:.2f} s'


def feet_slide(M):
    """A foot that stands on the floor must not move. The engine measures it for every person of the scene."""
    q = [(p['slip'][0], p['slip'][1], p['name']) for p in M.get('people') or [] if p.get('slip')]
    if not q: return 0., 'nobody walks'
    w = max(q); return float(w[0]), f'{w[2]}: a standing foot slides {w[0]:.1f} cm, at {w[1]:.2f} s'


def step_length(M):
    """A calm step is about three quarters of a leg long. Longer looks like a lunge."""
    v = [(p['gap'] / p['leg'], p['t']) for P in _runs(M) for p in P if 'gap' in p]
    w = _worst(v); return float(w[0]), f'longest step {w[0]:.2f} of a leg, at {w[1]:.2f} s'


def trunk_back(M):
    """Who walks leans forward a few degrees all the time. The upper body never tips back over a step."""
    v = [(4 - p['bend'], p['t']) for P in _runs(M) for p in P if 'gap' in p and p['gap'] > .35 * p['leg']]
    w = max(v, default=(0., 0.)); return max(0., float(w[0])), f'upper body {4 - w[0]:.1f} degrees forward at its weakest, at {w[1]:.2f} s' if v else 'nobody walks'


def head_rush(M):
    """How fast a head turns. A turn that rushes at its end looks mechanical."""
    v = [(abs(b['head'][0] - a['head'][0]) / (b['t'] - a['t']), b['t']) for P in _runs(M) for a, b in zip(P, P[1:])]
    w = _worst(v); return float(w[0]), f'fastest head turn {w[0]:.0f} degrees a second, at {w[1]:.2f} s'


def head_range(M):
    """Without a drawn back a head may turn about 100 degrees from the camera. With one, only the neck is the limit: 66 degrees from the chest count as 100 here."""
    w = _worst([(abs((p['head'][0] - p['body'] + 180) % 360 - 180) * 100 / 66 if p.get('whole') else abs(p['head'][0]), p['t']) for P in _runs(M) for p in P]); return float(w[0]), f'farthest head turn {w[0]:.0f} degrees, at {w[1]:.2f} s'


def people_apart(M):
    """Two people never stand inside each other."""
    a = M.get('apart')
    if not a or a[0] is None or a[0] > 1e6: return 0., 'one person'
    return max(0., 38 - float(a[0])), f'{a[2]} and {a[3]} are {a[0]:.0f} cm apart at {a[1]:.1f} s'


def grip_true(M):
    """A hand closes round the thing it holds: no finger goes through it, and at least one touches it."""
    G = M.get('grips') or []
    if not G: return 0., 'nothing is held'
    w = max(G, key=lambda q: max(q['into'], q['away'])); return float(max(w['into'], w['away'])), f"{w['who']} with {w['item']}: a finger is {w['into']:.1f} cm inside, the nearest tip {max(0, w['away']):.1f} cm away"


def own_place(M):
    """Everybody has a place of their own: nobody walks through a person, a table or a chair."""
    s = M.get('space')
    if not s or not s.get('a'): return 0., 'nobody touches anybody'
    return float(s['into']), f"{s['a']} stands {s['into']:.0f} cm inside {s['b']} at {s['t']:.1f} s"


def maths_readable(M):
    """Writing on a board is read in a second or two: the largest letter of every word is at least 18 px high in a picture of 1080 px."""
    s = (M.get('maths') or {}).get('small')
    if not s: return 0., 'no writing in the picture'
    return max(0., 18 - float(s[0][0])), f'smallest word on {s[0][2]}: {s[0][0]:.0f} px high, at {s[0][1]:.1f} s. Write it larger or bring the camera nearer'


def maths_free(M):
    """Nobody stands or holds an arm in front of a formula."""
    s = (M.get('maths') or {}).get('hidden')
    if not s: return 0., 'no writing in the picture'
    return float(s[0][0]), f'{s[0][0]:.0%} of the writing on {s[0][2]} is covered by a person at {s[0][1]:.1f} s. Move the person farther to the side, or the writing'


def points_true(M):
    """A finger that points shows exactly at its target: the line through the finger meets it."""
    s = (M.get('maths') or {}).get('aims')
    if not s: return 0., 'nobody points at a place'
    w = max(s, key=lambda q: q['off']); return float(w['off']), f"{w['who']} points {w['off']:.0f} degrees beside the target at {w['t']:.1f} s"


def maths_grows(M):
    """Nothing on a board is suddenly there: it is written, drawn, faded in or grown."""
    s = (M.get('maths') or {}).get('pops') or []
    return float(len(s)), f'a {s[0][2]} on {s[0][0]} is suddenly there at {s[0][1]:.1f} s' if s else 'everything grows'


def writes_true(M):
    """The pen or the chalk in a hand is where the line grows, on paper and on a board."""
    s = (M.get('maths') or {}).get('writes')
    if not s: return 0., 'nobody writes'
    return float(s[0][0]), f'the point {s[0][2]} writes with is {s[0][0]:.1f} cm beside the line at {s[0][1]:.1f} s. Bring the person nearer, or the writing within reach'


def _habit(name, key, limit, text, why):
    """One habit of a real person, measured by E.natural in core/motion.js."""
    def f(M):
        v, t, n = (M.get('moves') or {}).get(key) or (0., 0., ''); return float(v), text.format(n=n, v=v) + f', at {t:.1f} s' if v > limit else 'natural'
    f.__name__, f.__doc__ = name, why; return f, limit


MOVES = {f.__name__: (f, l) for f, l in (
    _habit('turns_needed', 'turn', 35, '{n} turns {v:.0f} degrees more than needed', 'Nobody turns round without a reason: the short way, degrees too many.'),
    _habit('turns_walking', 'spot', 75, '{n} turns {v:.0f} degrees on the spot and only then walks', 'A turn belongs to the first and last steps of a walk, degrees on the spot.'),
    _habit('stands_upright', 'stand', 5, '{n} stands {v:.0f} cm beside the own feet', 'A standing body is over its feet, cm beside them.'),
    _habit('head_first', 'lead', 4, 'the head of {n} is {v:.0f} degrees too late in a turn', 'The head goes into a turn before the body, degrees too late.'),
    _habit('arm_loose', 'front', 1.5, '{n} holds an idle arm stretched out for {v:.1f} s', 'An arm that only carries something small hangs loose, seconds stretched out.'),
    _habit('eyes_on_work', 'eyes', 25, '{n} looks {v:.0f} degrees beside what the hand writes', 'Who writes looks at the point of the pen or the chalk, degrees beside it.'),
    _habit('pen_in_hand', 'pen', 2, 'the pen of {n} is {v:.1f} cm beside the fork of thumb and index finger', 'A pen rests in the fork of thumb and index finger and rises over the hand, cm beside it.'),
    _habit('hands_meet', 'hands', 4, 'the hand of {n} is {v:.0f} cm away from what it holds or touches', 'Two people hand in hand, or a hand on a shoulder, really touch, cm between them.'),
    _habit('load_in_hands', 'load', 2, 'the hands of {n} are {v:.0f} cm away from the load, it floats', 'Whoever carries a box has both hands on its sides, cm between hand and box.'),
    _habit('stays_behind', 'behind', 1, '{n}: {v:.0f} percent of the picture show it in front, but it stands behind', 'What stands behind is never painted over what stands in front, percent of the picture.'))}


MOTION = {f.__name__: f for f in (far_arm_order, feet_slide, palm_turn, finger_detour, wrist_bend, hand_step, view_rest, arm_reach, body_ratios, size_in_scene, step_length, trunk_back, head_rush, head_range, people_apart, grip_true, own_place, maths_readable, maths_free, points_true, maths_grows, writes_true)} | {k: v[0] for k, v in MOVES.items()}
BASIC_MOTION = {'far_arm_order': 0, 'feet_slide': 1.0, 'hand_step': .35, 'view_rest': 4, 'arm_reach': 2.0, 'body_ratios': 0, 'size_in_scene': .12, 'head_rush': 260, 'people_apart': 0, 'grip_true': .6, 'own_place': 5, 'maths_readable': 0, 'maths_free': .04, 'points_true': 8, 'maths_grows': 0, 'writes_true': 3, **{k: v[1] for k, v in MOVES.items()}}
# which pictures each picture check needs, see film_check.js
NEEDS = {'mouth_blob': 'faces', 'picture_edges': 'stills', 'head_in_frame': 'stills', 'face_exposure': 'stills', 'light_edge': 'lit', 'blink_closes': 'blink', 'turn_smooth': 'turn', 'neck_steady': 'turn', 'mouth_follows_voice': 'voice', 'elbow_clean': 'flat', 'limbs_solid': 'flat'}
