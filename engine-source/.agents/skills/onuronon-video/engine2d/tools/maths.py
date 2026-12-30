#!/usr/bin/env python3
"""maths.py FILM_FOLDER [--again]      or      maths.py LESSON.py CLASS OUT.json [--fps 30]
Plays a normal Manim 2D scene without making a picture and writes down every line of every moment (Bezier curves, colours, widths), so that
core/maths.js can draw it inside the cartoon scene, sharp at every distance. film.py runs this by itself when a lesson has changed.
Needs Manim (pip install manim, and LaTeX for formulas). If it lives in another Python, name that one in the variable MANIM_PYTHON.
Not possible: photos and 3D scenes, they are no lines."""
import argparse, hashlib, json, os, pathlib, subprocess, sys
HERE = pathlib.Path(__file__).resolve().parent; ENG = HERE.parent; Q = 2000      # steps in one Manim unit


def lessons(P, S):
    """[(name of the thing, lesson file, class or None, output)] of a film folder"""
    return [(n, P / o['maths'], o.get('class'), P / 'assets' / 'maths' / f'{n}.json') for n, o in (S.get('things') or {}).items() if isinstance(o, dict) and isinstance(o.get('maths'), str)]


def digest(f, cls): return hashlib.sha256(f.read_bytes() + str(cls).encode() + pathlib.Path(__file__).read_bytes() + (ENG / 'maths' / 'onuronon_maths.py').read_bytes() + (ENG.parent / 'assets/onuronon_cinema/drawing.py').read_bytes()).hexdigest()[:20]


def make(P, S, again=False):
    """Brings all lessons of a film up to date. Returns lines to print. Raises RuntimeError with plain words."""
    said = []
    for n, f, cls, out in lessons(P, S):
        if not f.exists(): raise RuntimeError(f'things.{n}: the lesson {f.name} does not exist in {P}.')
        d = digest(f, cls)
        if out.exists() and not again and json.loads(out.read_text('utf8')).get('from') == d: continue
        r = subprocess.run([os.environ.get('MANIM_PYTHON') or sys.executable, '-W', 'ignore', str(pathlib.Path(__file__).resolve()), str(f), cls or '-', str(out)], capture_output=True, text=True, encoding='utf8')
        if r.returncode: raise RuntimeError(f'things.{n}: the lesson {f.name} cannot be played. ' + '\n'.join(r.stderr.strip().splitlines()[-6:]))
        said += [f'{n}: ' + x for x in r.stdout.strip().splitlines() if x.startswith(('lesson', 'note'))]
    return said


def export(file, cls, out, fps):
    import numpy as np
    sys.path[:0] = [str(ENG / 'maths'), str(file.parent)]
    import logging, manim as M
    from manim import tempconfig, config; from manim.renderer.cairo_renderer import CairoRenderer as R
    logging.getLogger('manim').setLevel(logging.ERROR); config.progress_bar = 'none'
    paths, pid, styles, sid, frames, tables, tid, names, words, pops, odd, pen = [], {}, [], {}, [], [], {}, {}, {}, [], set(), []; st = dict(ids={}, base=None, ends={}, born={})
    hexa = lambda c: [int(round(255 * float(v))) for v in c[:3]] + [round(float(c[3]), 3)]

    def ink(rgbas, m, o):      # one colour, or a gradient
        q = [hexa(c) for c in np.atleast_2d(rgbas)]
        if all(c == q[0] for c in q): return q[0] if q[0][3] > .004 else 0
        a, b = m.get_gradient_start_and_end_points(); return {'g': [*map(int, np.round((np.array([a, b])[:, :2] - o) * Q).ravel())], 'c': q}

    def look(scene, count=1):
        cam = scene.camera; fr = getattr(cam, 'frame', None); k, mid = 1., np.zeros(2)
        if fr is not None: k = 8. / fr.height; mid = fr.get_center()[:2]
        else: k = 8. / cam.frame_height; mid = np.array(cam.frame_center[:2], float)
        seen, table, ends = {}, [], {}; n = len(frames); top = list(dict.fromkeys([*scene.mobjects, *scene.foreground_mobjects]))
        for m in cam.get_mobjects_to_display(top):
            if not isinstance(m, M.VMobject):
                if type(m).__name__ not in ('Mobject', 'Group', 'ValueTracker', 'ComplexValueTracker') and len(getattr(m, 'points', [])): odd.add(type(m).__name__)
                continue
            p = m.points
            if len(p) < 4: continue
            p = (p[:len(p) // 4 * 4, :2] - mid) * k
            if not np.isfinite(p).all(): continue
            f, s, w = m.get_fill_rgbas(), m.get_stroke_rgbas(), float(m.get_stroke_width()) * k; o = p[0].copy(); fa, sa = float(np.max(f[:, 3])), float(np.max(s[:, 3])) * (w > .01)
            if max(fa, sa) < .004: continue
            i = np.round((p - o) * Q).astype(np.int32); key = i.tobytes()
            if key not in pid:
                pid[key] = len(paths); g = i.reshape(-1, 4, 2); sub, cur = [], None
                for j, c in enumerate(g):
                    if cur is None or np.abs(c[0] - g[j - 1][3]).max() > 2: cur = [*map(int, c[0])]; sub.append(cur)
                    cur += [*map(int, c[1:].ravel())]
                paths.append(sub)
            fo, so = ink(f, m, o), ink(s, m, o) if w > .01 else 0; b = m.get_stroke_rgbas(True); bw = float(m.get_stroke_width(True)) * k
            sty = json.dumps([fo, so, round(w, 2) if so else 0, *([hexa(b[0]), round(bw, 2)] if bw > .01 and b[0][3] > .004 else [])], separators=(',', ':'))
            if sty not in sid: sid[sty] = len(styles); styles.append(json.loads(sty))
            ends[id(m)] = (p[0].copy(), p[-1].copy(), len(ends)); table.append([pid[key], *map(int, np.round(o * Q)), sid[sty]]); lo, hi = p.min(0), p.max(0); seen[id(m)] = (lo, hi, max(fa, sa), m)
        # the point where something is being written or drawn just now: a line whose start stays while its end runs on. Of several the newest one leads
        run = [(st['born'].setdefault(i, n), e[2], e[1]) for i, e in ends.items() if i in st['ends'] and np.abs(e[0] - st['ends'][i][0]).max() < .01 and .003 < np.abs(e[1] - st['ends'][i][1]).max() < 2.5]
        for i in ends: st['born'].setdefault(i, n)
        if run and count == 1: q = max(run, key=lambda r: r[:2])[2]; pen.append([n, round(float(q[0]), 3), round(float(q[1]), 3)])
        st['ends'] = ends
        # what appears at once, without being drawn, faded or grown
        for i, q in seen.items():
            if n and i not in st['ids'] and q[2] > .5 and max(q[1] - q[0]) > .16 and not any(np.abs(np.r_[q[0] - v[0], q[1] - v[1]]).max() < .06 for v in st['ids'].values()): st.setdefault('new', {})[i] = (n, q)
        for i, (k0, q) in list(st.get('new', {}).items()):
            if k0 == n - 1 or (k0 == n and count > 1):
                v = seen.get(i)
                if v and np.abs(np.r_[q[0] - v[0], q[1] - v[1]]).max() < .02 and abs(v[2] - q[2]) < .02: pops.append([k0, type(q[3]).__name__, [round(float(x), 2) for x in (q[0] + q[1]) / 2]])
                del st['new'][i]
        st['ids'] = seen; key = json.dumps(table)
        if key not in tid: tid[key] = len(tables); tables.append([v for r in table for v in r])
        frames.extend([tid[key]] * count)
        for a, m in list(vars(scene).items()):
            if a.startswith('_') or a in st['base'] or not isinstance(m, M.Mobject): continue
            B = [seen[id(q)] for q in m.get_family() if id(q) in seen]; v = [round(float(x), 3) for x in (*np.min([b[0] for b in B], 0), *np.max([b[1] for b in B], 0))] if B and max(b[2] for b in B) > .1 else 0; T = names.setdefault(a, [])
            if not T or T[-1][1:] != ([*v] if v else [0]): T.append([n, *(v or [0])])
        for m in {id(q): q for t in top for q in t.get_family() if isinstance(q, (M.SingleStringMathTex, M.Text))}.values():
            B = [seen[id(q)] for q in m.get_family() if id(q) in seen]
            if B: w = words.setdefault(id(m), [n, n, 0, 0, 0, m]); w[1] = n + count - 1; w[2] = max(w[2], round(float(max(b[1][1] - b[0][1] for b in B)), 3)); w[3:5] = [round(float(x), 2) for x in np.mean([(b[0] + b[1]) / 2 for b in B], 0)]

    def add_frame(self, frame, num_frames=1):
        if self.skip_animations or num_frames < 1: return
        look(self._scene, num_frames); self.time += num_frames / fps

    keep = {k: getattr(R, k) for k in ('update_frame', 'add_frame', 'save_static_frame_data', 'init_scene', 'get_frame')}; init = R.init_scene
    def init_scene(self, scene, *a, **k): self._scene = scene; return init(self, scene, *a, **k)
    R.update_frame = lambda *a, **k: None; R.save_static_frame_data = lambda *a, **k: None; R.get_frame = lambda self: None; R.add_frame = add_frame; R.init_scene = init_scene
    import importlib.util
    spec = importlib.util.spec_from_file_location('lesson', file); mod = importlib.util.module_from_spec(spec); sys.modules['lesson'] = mod
    import tempfile
    with tempconfig(dict(dry_run=True, disable_caching=True, frame_rate=fps, media_dir=tempfile.mkdtemp(), verbosity='ERROR', progress_bar='none')):
        spec.loader.exec_module(mod); C = [c for c in vars(mod).values() if isinstance(c, type) and issubclass(c, M.Scene) and c.__module__ == 'lesson']
        if cls != '-': C = [c for c in C if c.__name__ == cls]
        if len(C) != 1: sys.exit('Which scene? Write "class" beside "maths". Found: ' + ', '.join(c.__name__ for c in C))
        if issubclass(C[0], M.ThreeDScene): sys.exit('This is a 3D scene. Only 2D scenes come through as lines; use the cinema engine for 3D.')
        s = C[0](); st['base'] = set(vars(s)); s.render(); cues = {k: round(v, 3) for k, v in getattr(s, '_cues', {}).items()}
        if len(frames): look(s)      # the last state stays on the board
    if not frames: sys.exit('Nothing is played in this scene.')
    D = dict(fps=fps, q=Q, seconds=round(len(frames) / fps, 3), paths=paths, styles=styles, tables=tables, frames=frames, names={k: v for k, v in names.items() if any(len(x) > 2 for x in v)}, cues=cues, pen=pen, **({'wipes': [[round(a * fps), round(b * fps), w] for a, b, w in s._wipes]} if hasattr(s, '_wipes') else {}), words=[w[:5] for w in words.values()], pops=pops[:40], **{'from': digest(file, None if cls == '-' else cls)})
    out.parent.mkdir(parents=True, exist_ok=True); out.write_text(json.dumps(D, separators=(',', ':')), 'utf8')
    print(f"lesson {file.name}: {D['seconds']} s, {len(paths)} drawings, {out.stat().st_size / 1e6:.1f} MB, names: {', '.join(D['names']) or 'none'}" + (f"; moments: {', '.join(cues)}" if cues else ''))
    if odd: print('note: not shown, because these are no lines:', ', '.join(sorted(odd)))
    for f, what, at in pops[:4]: print(f'note: a {what} at {at} appears suddenly at {f / fps:.2f} s. Let it be drawn, faded in or grown.')


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument('what'); a.add_argument('cls', nargs='?'); a.add_argument('out', nargs='?'); a.add_argument('--fps', type=int, default=30); a.add_argument('--again', action='store_true'); a = a.parse_args(); p = pathlib.Path(a.what).resolve()
    if p.is_dir():
        try: print('\n'.join(make(p, json.loads((p / 'scene.json').read_text('utf-8-sig')), a.again)) or 'All lessons are up to date.')
        except RuntimeError as e: sys.exit(str(e))
    elif a.out: export(p, a.cls or '-', pathlib.Path(a.out).resolve(), a.fps)
    else: sys.exit(__doc__)
