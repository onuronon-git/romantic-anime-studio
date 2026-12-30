"""Measures a CinemaScene without drawing it: the camera path, what can be read, what stands in the way. The rules are in studio/checks.py (kind cinema)."""
import json, re, sys, tempfile
from pathlib import Path
import numpy as np
from .drawing import pen_faults
from .camera import RATE, unit

HD = 1080


def measure(C, path=''):
    """Numbers for all checks from one silent run (12 pictures a second)."""
    from manim import tempconfig
    with tempconfig(dict(pixel_width=640, pixel_height=360, frame_rate=12, progress_bar='none', verbosity='ERROR', write_to_movie=False, dry_run=True, disable_caching=True, media_dir=str(Path(tempfile.gettempdir()) / 'onuronon_cinema'))):
        S = C()
        R = {'scene': C.__name__, 'one_take': bool(S.one_take)}
        try:
            S.render()
        except Exception as e:
            if __import__('os').environ.get('CINEMA_TRACE'):
                __import__('traceback').print_exc()
            R['error'] = f'{type(e).__name__}: {e}'[:300]
            return {'kind': 'cinema', 'name': str(path), 'scenes': [R]}
        c = S.cam.solve(S.now)
        end = S.now
    R['duration'] = round(end, 2)
    R['cuts'] = [round(x, 2) for x in c.cuts]
    n = int(end * RATE)
    q = q_ = c.solved
    F = unit(q['L'] - q['P'])[:n]
    P, z, fov = q['P'][:n], q['z'][:n], 2 * np.arctan(18 / q['mm'][:n])
    # movement of the picture, in picture widths a second: turning of the camera, and travelling past the thing in focus
    turn = np.gradient(F, axis=0) * RATE
    go = np.gradient(P, axis=0) * RATE / z[:, None]
    flow = (turn + go - (go * F).sum(1)[:, None] * F) / fov[:, None]
    speed = np.linalg.norm(flow, axis=1)
    acc = np.linalg.norm(np.gradient(flow, axis=0) * RATE, axis=1)
    zoom = np.abs((go * F).sum(1))
    keep = np.ones(n, bool)
    for x in c.cuts:
        keep[max(0, int((x - .1) * RATE)):int((x + .1) * RATE)] = False
    k = lambda v: [round(float(np.where(keep, v, 0).max()), 2), round(float(np.where(keep, v, 0).argmax()) / RATE, 2)]
    R['fastest'], R['jerk'], R['dive'] = k(speed), k(acc), k(zoom)
    calm = np.array([speed[max(0, i - 12):i + 12].max() if n else 0 for i in range(0, n, RATE // 20)])
    zoomed = np.array([zoom[max(0, i - 12):i + 12].max() if n else 0 for i in range(0, n, RATE // 20)])
    T, blocked, inside, cutoff, hazy, glows, names, over = {}, [], [], [], [], [], {}, {}
    for f in S._frames:
        t = f['t']
        i = min(int(t * 20), len(calm) - 1)
        if i < 0:
            continue
        rest = calm[i] < .16 and zoomed[i] < .30 and not any(t0 + .05 * T < t < t0 + .95 * T for t0, T, *_ in c.go_t)
        cam = c.at(t)
        for b in f['bodies']:
            m = (b['hi'] - b['lo']) * .08
            if (cam['p'] > b['lo'] + m).all() and (cam['p'] < b['hi'] - m).all():
                inside.append(round(t, 2))
        now, seen, sharp, soft = [], [], 0, 0
        for P in f['drawn']:
            v = c.project(P, t)
            v = v[(v[:, 2] > .3) & (np.abs(v[:, :2]) < 1).all(1)]
            if len(v) > 1:
                b = np.abs(v[:, 2] - cam['z']) / v[:, 2] * cam['a'] / cam['z'] / (2 * cam['w']) * 1920
                sharp, soft = (sharp, soft + 1) if np.median(b) > 5 else (sharp + 1, soft)
        if sharp + soft:
            hazy.append((soft / (sharp + soft), round(t, 2)))
        glows.append(f['glow'])
        for x in f['texts']:
            e = T.setdefault(x['id'], {'s': x['s'], 'from': round(t, 2), 'read': 0., 'seen': 0., 'best': 0.})
            e['s'] = x['s'] or e['s']
            if x['pin']:
                e['read'] += .25
                e['best'] = 9.
                continue
            v = c.project(x['P'], t)
            if v[:, 2].min() < .15:
                continue
            lo, hi = v[:, :2].min(0), v[:, :2].max(0)
            size = np.maximum(hi - lo, 1e-6)
            part = float(np.prod(np.maximum(np.minimum(hi, 1) - np.maximum(lo, -1), 0) / size))
            d = float(v[:, 2].mean())
            high = x['line'] / (2 * d * cam['h']) * 100                                         # percent of the picture height
            front = 1. if x['turns'] else abs(float(unit(cam['p'] - x['P'].mean(0)) @ x['n']))
            blur = abs(d - cam['z']) / d * cam['a'] / cam['z'] / (2 * cam['w']) * 1920
            if part > .5:
                e['seen'] += .25
                if high > 1.2 and blur < 6:
                    seen.append((x['s'], lo, hi))
                if high > 1.2 and blur < 6 and x['math']:
                    now.append(x)
            readable = part > .97 and high * front ** .5 > 1.6 and blur < 3.2 and front > .4 and speed[min(int(t * RATE), n - 1)] < .45
            if readable:
                e['read'] += .25
                e['best'] = max(e['best'], high)
            if rest and .3 < part < .93 and high > 1.6 and blur < 6 and abs(float(np.mean(lo + hi)) / 2) < 1:
                cutoff.append([round(1 - part, 2), x['s'], round(t, 2)])
            if rest and part > .9 and blur < 4:
                hit = 0
                Q = np.vstack([x['P'], x['P'].mean(0)[None]])
                for b in f['bodies']:
                    hit = max(hit, sum(ray(cam['p'], w, b['lo'], b['hi']) and (b['skin'] is None or pierce(cam['p'], w, *b['skin'])) for w in Q) / len(Q))
                if hit > .3:
                    blocked.append([round(hit, 2), x['s'], round(t, 2)])
        for i, (a, l0, h0) in enumerate(seen):
            for b, l1, h1 in seen[i + 1:]:
                if float(np.prod(np.maximum(np.minimum(h0, h1) - np.maximum(l0, l1), 0)) / max(min(np.prod(h0 - l0), np.prod(h1 - l1)), 1e-9)) > .2:
                    o = over.setdefault((a, b), [0., round(t, 2)])
                    o[0] += .25
        for x in now:
            if '=' in x['s'] and not x['pin']:
                near = set().union(*[symbols(y['s']) for y in now if y is not x and '=' not in y['s']] or [set()])
                v = names.setdefault(x['id'], {q: 0. for q in symbols(x['s'])})
                for q in v:
                    v[q] += .25 * (q in near)
    sudden = []
    for q in S.pops:
        if q['P'] is None or not 0 < q['t'] < end - .05:
            continue
        lo, hi = q['P']
        v = c.project(np.array([[(lo, hi)[i][0], (lo, hi)[j][1], (lo, hi)[k][2]] for i in (0, 1) for j in (0, 1) for k in (0, 1)]), q['t'])
        v = v[v[:, 2] > .15]
        if len(v) and (v[:, :2].min(0) < 1).all() and (v[:, :2].max(0) > -1).all() and np.ptp(v[:, :2], axis=0).max() > .02:
            sudden.append([round(q['t'], 2), q['s'], q['way']])
    R['sudden'] = sudden[:8]
    near = []
    for f in S._frames:
        i = np.arange(int(f['t'] * RATE), min(int((f['t'] + .25) * RATE), n), 5)
        for Q, wide in f['lines']:
            if not len(i) or len(Q) < 2:
                continue
            A, B, C_ = Q[None, :-1], Q[None, 1:], q_['P'][i][:, None]
            d = B - A
            x = np.clip(((C_ - A) * d).sum(-1) / np.maximum((d * d).sum(-1), 1e-12), 0, 1)
            g = np.linalg.norm(A + d * x[..., None] - C_, axis=-1).min(1)
            j = int(g.argmin())
            near.append((round(wide / max(float(g[j]), 1e-3), 3), round(float(i[j]) / RATE, 2)))
    if c.forward is not None:
        off = np.degrees(np.arccos(np.clip(F[:, 1], -1, 1)))
        still = np.ones(n, bool)
        for t0, dt, *_ in c.go_t:
            still[int(max(t0 - .6, 0) * RATE):int((t0 + dt + .9) * RATE)] = False
        R['ahead'] = [round(float(off.max()), 3), round(float(off.argmax()) / RATE, 2), round(float(np.where(still, off, 0).max()), 3), round(float(np.where(still, off, 0).argmax()) / RATE, 2)]
    R['pens'] = pen_faults(S.ink_)[:6]
    R['at_lens'] = list(max(near, default=(0., 0.)))
    R['soft'] = round(float(np.mean([a for a, _ in hazy])), 3) if hazy else 0.
    R['soft_at'] = max(hazy, default=(0, 0))[1]
    R['overlap'] = sorted(([d, a, b, at] for (a, b), (d, at) in over.items()), reverse=True)[:6]
    R['glows'] = int(max(glows, default=0))
    R['proofs'] = [{'s': p['what'][:80], 'n': p['n'], 'worst': round(p['worst'], 5), 'at': round(p['at'], 2), 'tol': p['tol']} for p in S.proofs]
    proven = {id(p['of']) for p in S.proofs if p['n']}
    R['formulas'] = [{'s': T[i]['s'], 'proven': i in proven, 'missing': [q for q, d in v.items() if d < 1.]} for i, v in names.items()]
    R['texts'] = [dict(v, read=round(v['read'], 2), best=round(v['best'], 2)) for v in T.values() if len(v['s'].strip()) > 0]
    R['cut_off'], R['blocked'], R['inside'] = sorted(cutoff, reverse=True)[:5], sorted(blocked, reverse=True)[:5], inside[:5]
    # an animation or a flight that goes on is something to see
    busy = [(t, t + min(d, 6)) for t, d, names in S.events if names] + [(t, t + min(T, 6)) for t, T, *_ in c.go_t] + [(o[0], o[0] + min(o[1], 6)) for s in c.stations for o in s.orbit + s.push]
    F = S._frames
    busy += [(a['t'], b['t']) for a, b in zip(F, F[1:]) if abs(a['stir'] - b['stir']) > .02]
    gaps, now = [], 0.
    for x, y in sorted(busy) + [(end, end)]:
        gaps.append((round(x - now, 2), round(now, 2)))
        now = max(now, y)
    R['longest_gap'] = list(max(gaps, default=(0, 0)))
    return {'kind': 'cinema', 'name': str(path), 'scenes': [R]}


WORDS = r'\\(?:text|mathrm|operatorname)\{[^}]*\}'
GREEK = 'alpha beta gamma delta epsilon varepsilon zeta eta theta vartheta iota kappa lambda mu nu xi rho sigma tau phi varphi chi psi omega Gamma Delta Theta Lambda Xi Sigma Phi Psi Omega'.split()


def symbols(tex):
    """The quantities of a formula: letters and Greek letters, without words, functions, pi, e and the d of dx."""
    t = re.sub(r'\\(?:begin|end)\{[^}]*\}(?:\{[^}]*\})?', ' ', re.sub(WORDS, ' ', tex))
    t = re.sub(r'(?<![A-Za-z\\])d(?=\\?[A-Za-z])', '', t)
    G = {q for q in re.findall(r'\\([A-Za-z]+)', t) if q in GREEK}
    return G | {q for q in re.sub(r'\\[A-Za-z]+', ' ', t) if q.isalpha() and q != 'e'}


def pierce(p, q, P, F):
    """Does the straight line from p to q go through one of the triangles? For open surfaces, whose box is mostly air."""
    a, e1, e2 = P[F[:, 0]], P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]
    d = np.asarray(q - p, 'f4')
    h = np.cross(d, e2)
    k = (e1 * h).sum(1)
    k = np.where(np.abs(k) < 1e-9, np.inf, k)
    s = np.asarray(p, 'f4') - a
    u = (s * h).sum(1) / k
    c = np.cross(s, e1)
    v, t = (c @ d) / k, (e2 * c).sum(1) / k
    return bool(((u >= 0) & (v >= 0) & (u + v <= 1) & (t > .01) & (t < .985)).any())


def ray(p, q, lo, hi):
    """Does the straight line from p to q pass through the box?"""
    d = q - p
    with np.errstate(divide='ignore', invalid='ignore'):
        a, b = (lo + .04 - p) / d, (hi - .04 - p) / d
    lo, hi = -1e9, 1e9
    for u, v in zip(a.tolist(), b.tolist()):
        if u == u and v == v:                                               # not a number: the line runs inside this pair of walls
            lo, hi = max(lo, min(u, v)), min(hi, max(u, v))
    return lo < min(hi, .985) and hi > .02


def look(C, path, out=None):
    M = measure(C, path)
    if out:
        open(out, 'w', encoding='utf8').write(json.dumps(M, ensure_ascii=False, indent=1))
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'studio'))
    import checks
    bad = 0
    for n, k in checks.CHECKS.items():
        if 'cinema' in k['kinds']:
            v, words = k['f'](M)
            if v > k['limit']:
                bad += 1
                print(f"FAULT {n}: {words}. Do: {k['fix']}")
    R = M['scenes'][0]
    print(f"{R['scene']}: {R.get('duration', 0)} s, {bad} faults. Fastest picture movement {R.get('fastest')}, hardest push {R.get('jerk')}")
    return 1 if bad else 0
