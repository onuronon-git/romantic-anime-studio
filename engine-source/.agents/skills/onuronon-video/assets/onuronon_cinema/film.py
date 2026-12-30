#!/usr/bin/env python3
"""film.py: makes pictures and films from a CinemaScene.

  python film.py SCENE.py [Name] --still 3.2,8.5 [--out pic.jpg]     single moments as one picture, the fastest way to judge
  python film.py SCENE.py [Name] --strip 4 5 [--fps 8]               a row of pictures between two seconds, to judge movement
  python film.py SCENE.py [Name] --draft [--out film.mp4]            small, quick film
  python film.py SCENE.py [Name] --final [--out film.mp4]            1920x1080, 30 pictures a second
  python film.py SCENE.py [Name] --check                             measures camera path, sharpness, reading size, what stands in the way
A film is kept in parts of 4 seconds (folder FILM.parts): after a correction the same command draws only the parts that changed, also after a stop.
  --plan     says which parts would be drawn, without drawing       --all     draws everything again
Also: --from 12 --to 20 (seconds), --samples 64 (lens points), --fps 24, --size 1920x1080, --workers 2, --sound mix.wav"""
import argparse, importlib.util, json, math, os, pathlib, subprocess, sys, tempfile, time
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
_p = os.path.expanduser('~/AppData/Local/Programs/MiKTeX/miktex/bin/x64')
if os.path.isdir(_p): os.environ['PATH'] = _p + os.pathsep + os.environ['PATH']
import numpy as np


def one_at_a_time():
    """Two programs that write the same formula at the same moment take each other's files away: one waits."""
    import manim.mobject.text.tex_mobject as T
    if getattr(T, 'cinema_lock', 0): return
    from manim import MarkupText, SVGMobject, Text
    lock = pathlib.Path(tempfile.gettempdir()) / 'onuronon_cinema.lock'; T.cinema_lock = 1

    held = [0]

    def alone(make):
        def safe(*a, **k):
            while not held[0]:
                try: os.close(os.open(lock, os.O_CREAT | os.O_EXCL)); break
                except (FileExistsError, PermissionError):
                    try:
                        if time.time() - lock.stat().st_mtime > 40: lock.unlink(missing_ok=True)       # left by a stopped program
                    except OSError: pass
                    time.sleep(.02)
            held[0] += 1
            try: return make(*a, **k)
            finally:
                held[0] -= 1
                try: held[0] or lock.unlink(missing_ok=True)
                except OSError: pass
        return safe
    T.tex_to_svg_file, SVGMobject.generate_mobject = alone(T.tex_to_svg_file), alone(SVGMobject.generate_mobject)
    for C in (Text, MarkupText): C._text2svg = alone(C._text2svg)


def load(path, name=None):
    one_at_a_time()
    path = pathlib.Path(path).resolve()
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location('film_scene', path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules['film_scene'] = mod
    spec.loader.exec_module(mod)
    from onuronon_cinema import CinemaScene
    L = [c for c in vars(mod).values() if isinstance(c, type) and issubclass(c, CinemaScene) and c.__module__ == 'film_scene' and 'construct' in vars(c)]
    if name: L = [c for c in L if c.__name__ == name]
    if not L: raise SystemExit(f'No CinemaScene {name or ""} in {path.name}')
    return L[0]


def settings(W, H, fps, path):
    from manim import tempconfig
    return tempconfig(dict(pixel_width=W, pixel_height=H, frame_rate=fps, progress_bar='none', verbosity='ERROR', write_to_movie=False, format=None, disable_caching=True, media_dir=str(pathlib.Path(tempfile.gettempdir()) / 'onuronon_cinema')))


class Enough(Exception): pass


def run(S, sink):
    S.renderer.sink = sink
    try: S.render()
    except Enough: pass


def stills(C, times, W, H, fps, N, path):
    out, left = [], sorted(times)
    with settings(W, H, fps, path):
        S = C()

        def sink(s, t):
            if not left: raise Enough
            if left[0] - 1.5 / fps <= t < left[0] - .5 / fps: s.prime()
            if t >= left[0] - .5 / fps:
                left.pop(0); out.append((t, s.picture(t, N=N)))
        run(S, sink)
    return out


def sheet(P, out, wide=1920, cols=None):
    if not P:
        sys.exit('No picture: these seconds lie behind the end of the film. --check tells its length.')
    from PIL import Image
    n = len(P); cols = cols or (1 if n == 1 else 2 if n <= 6 else 4 if n <= 16 else 5); h0, w0 = P[0][1].shape[:2]
    w = wide // cols if n > 1 else w0; h = round(w * h0 / w0)
    q = Image.new('RGB', (w * cols, h * math.ceil(n / cols)))
    for i, (t, a) in enumerate(P): q.paste(Image.fromarray(a).resize((w, h), Image.LANCZOS) if n > 1 else Image.fromarray(a), (i % cols * w, i // cols * h))
    q.save(out, quality=92); print(f'{out}: seconds ' + ', '.join(f'{t:.2f}' for t, _ in P))


def part(C, jobs, W, H, fps, N, path, tell=True):
    """Draws the pictures from second a to b into one file, for every (file, a, b) of the list, in one run."""
    jobs = sorted(jobs, key=lambda j: j[1]); n = [0]; t0 = time.time(); now = [None]

    def shut():
        if now[0]: now[0].stdin.close(); now[0].wait(); now[0] = None; f = jobs.pop(0)[0]; os.replace(f'{f}.part.mp4', f)
    with settings(W, H, fps, path):
        S = C()

        def sink(s, t):
            if jobs and jobs[0][2] is not None and t >= jobs[0][2] - .5 / fps: shut()
            if not jobs: raise Enough
            f, a, b = jobs[0]
            if t < a - .5 / fps:
                if t >= a - 1.6 / fps: s.prime()
                return
            if now[0] is None: now[0] = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '15' if H >= 1000 else '19', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', f'{f}.part.mp4'], stdin=subprocess.PIPE)
            now[0].stdin.write(s.picture(t, N=N).tobytes()); n[0] += 1
            if tell and n[0] % (fps * 2) == 0: print(f'  second {t:.1f}, {(time.time() - t0) / n[0]:.2f} s a picture', flush=True)
        run(S, sink); shut()
    return n[0]


def names(C, path, W, H, fps):
    """The film without drawing: the name (fingerprint) of every picture."""
    L = []
    with settings(W, H, fps, path): run(C(), lambda s, t: L.append(s.fingerprint(t)))
    return L


STEP = 4        # seconds in one part


def film(a, C, W, H, fps, N):
    """The film is drawn in parts of 4 seconds that stay in the folder FILM.parts. The next time only the parts whose pictures changed are drawn again."""
    import hashlib
    out = pathlib.Path(a.out or f'{C.__name__}.mp4').resolve(); D = out.with_suffix('.parts'); D.mkdir(parents=True, exist_ok=True); t0 = time.time()
    if a.all:
        for f in D.glob('*.mp4'): f.unlink()
    P = names(C, a.scene, W, H, fps); lo = round(a.frm * fps); hi = min(len(P), round(a.to * fps)) if a.to is not None else len(P)
    engine = ''.join(pathlib.Path(HERE / f).read_text('utf8') for f in ('draw.py', 'shaders.py')) + f'{W}x{H} {fps} {N} {C.samples} {C.shutter} {STEP}'
    J, F = [], []
    for i in range(lo, hi, STEP * fps):
        k = min(hi, i + STEP * fps); h = hashlib.blake2b((engine + ''.join(P[max(0, i - 1):k])).encode(), digest_size=10).hexdigest()
        F.append(D / f'{h}.mp4')
        if not F[-1].exists() and F[-1] not in [j[0] for j in J]: J.append((F[-1], i / fps, k / fps))
    if len(J) < len(F): print(f'{len(F) - len(J)} of {len(F)} parts are unchanged and stay; drawn again: ' + (', '.join(f'{x:g} to {y:.4g} s' for _, x, y in J) or 'none'), flush=True)
    if a.plan: return print(f'{len(J)} of {len(F)} parts would be drawn')
    k = max(1, min(a.workers, len(J)))
    if J and k == 1: part(C, J, W, H, fps, N, a.scene)
    elif J:
        R = []
        for i in range(k):
            q = D / f'jobs{i}.json'; q.write_text(json.dumps([[str(f), x, y] for f, x, y in J[len(J) * i // k:len(J) * (i + 1) // k]]), 'utf8')
            R.append(subprocess.Popen([sys.executable, '-W', 'ignore', __file__, a.scene, C.__name__, '--part', str(q), '--size', f'{W}x{H}', '--fps', str(fps), '--samples', str(N or 0)]))
        if any([r.wait() for r in R]): raise SystemExit('A part failed, see the message above. Finished parts are kept: the same command goes on from there')
        for i in range(k): (D / f'jobs{i}.json').unlink()
    (D / 'list.txt').write_text(''.join(f"file '{f.as_posix()}'\n" for f in F), 'utf8')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(D / 'list.txt')] + (['-i', a.sound, '-map', '0:v', '-map', '1:a', '-c:a', 'aac', '-b:a', '256k'] if a.sound else []) + ['-c:v', 'copy', '-movflags', '+faststart', str(out)], check=True)
    print(f'{out}: {(hi - lo) / fps:.1f} s, {len(J)} of {len(F)} parts drawn, made in {(time.time() - t0) / 60:.1f} min')


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('scene'); p.add_argument('name', nargs='?'); p.add_argument('--still'); p.add_argument('--strip', nargs=2, type=float); p.add_argument('--draft', action='store_true'); p.add_argument('--final', action='store_true'); p.add_argument('--check', action='store_true')
    p.add_argument('--part'); p.add_argument('--out'); p.add_argument('--size'); p.add_argument('--fps', type=int); p.add_argument('--samples', type=int); p.add_argument('--from', dest='frm', type=float, default=0.); p.add_argument('--to', type=float); p.add_argument('--workers', type=int, default=2); p.add_argument('--sound'); p.add_argument('--json'); p.add_argument('--measure'); p.add_argument('--all', action='store_true'); p.add_argument('--plan', action='store_true')
    a = p.parse_args()
    if a.measure:
        from onuronon_cinema.check import measure
        try: C = load(a.scene, a.name); M = measure(C, pathlib.Path(a.scene).stem)
        except Exception as e: M = {'kind': 'cinema', 'name': pathlib.Path(a.scene).stem, 'scenes': [{'scene': a.name or '?', 'error': f'{type(e).__name__}: {e}'[:300]}]}
        return pathlib.Path(a.measure).write_text(json.dumps(M, ensure_ascii=False), 'utf8') and 0
    C = load(a.scene, a.name)
    big = a.final or a.part; W, H = map(int, a.size.split('x')) if a.size else (1920, 1080) if big else (960, 540)
    N = a.samples or None
    if a.still: return sheet(stills(C, [float(x) for x in a.still.split(',')], W, H, a.fps or 24, N, a.scene), a.out or 'still.jpg')
    if a.strip:
        f = a.fps or 8; t0, t1 = a.strip; return sheet(stills(C, np.arange(t0, t1 + 1e-6, 1 / f), min(W, 640), min(H, 360) if W >= H else H, 24, N, a.scene), a.out or 'strip.jpg')
    if a.check:
        from onuronon_cinema.check import look; return look(C, a.scene, a.json)
    if a.part: part(C, json.loads(pathlib.Path(a.part).read_text('utf8')) if a.part.endswith('.json') else [(a.part, a.frm, a.to)], W, H, a.fps or 30, N, a.scene)
    else: film(a, C, W, H, a.fps or (30 if big else 24), N)


if __name__ == '__main__': sys.exit(main())
