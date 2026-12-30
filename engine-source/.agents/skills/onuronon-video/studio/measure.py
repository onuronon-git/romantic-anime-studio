"""Turns a scene, film, sound or caption file into numbers. The kind is recognised from the file itself."""
import json, pathlib, re, subprocess, sys, tempfile
import numpy as np
HERE = pathlib.Path(__file__).resolve().parent


def kind(p):
    p = pathlib.Path(p)
    if p.is_dir():
        if (p / 'scene.json').exists() or (p / 'film.js').exists(): return 'engine2d'
        if (p / 'edit.json').exists(): return 'edit'
        if (p / 'index.html').exists(): return 'page'
        raise SystemExit(f'{p}: no scene.json, film.js, edit.json or index.html in this folder')
    if p.name == 'sound.json': return 'score'
    if p.name == 'edit.json': return 'edit'
    k = {'.html': 'page', '.py': 'manim', '.mp4': 'video', '.mov': 'video', '.webm': 'video', '.wav': 'sound', '.mp3': 'sound', '.m4a': 'sound', '.srt': 'captions', '.json': 'measured'}.get(p.suffix.lower())
    if k == 'manim' and 'onuronon_cinema' in p.read_text('utf8', errors='replace'): return 'cinema'
    if not k: raise SystemExit(f'I cannot measure {p.name}')
    return k


def run(cmd):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding='utf8', errors='replace')
    if r.returncode: raise SystemExit((r.stderr or r.stdout)[-900:])
    return r


def page(p, scenes):
    import cv2
    p = p / 'index.html' if p.is_dir() else p
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        run(['node', HERE / 'page.js', p, f'{t}/m.json', '--pictures', f'{t}/pic']); M = json.loads(pathlib.Path(f'{t}/m.json').read_text('utf8')); M.pop('shots')
        im = [cv2.imread(f'{t}/pic/{i:03d}.jpg') for i in range(len(M['frames']))]; small = [cv2.resize(q, (240, 240), interpolation=cv2.INTER_AREA).astype(np.int16) for q in im]
        M['change'] = [round(float(np.abs(a - b).mean()), 3) for a, b in zip(small, small[1:])]
        M['again'] = [round(float(np.abs(cv2.resize(cv2.imread(str(f)), (240, 240), interpolation=cv2.INTER_AREA).astype(np.int16) - small[int(f.stem[6:])]).mean()), 2) for f in sorted(pathlib.Path(f'{t}/pic').glob('again_*.jpg'))]
        for f, q in zip(M['frames'], im):
            g = cv2.cvtColor(q, cv2.COLOR_BGR2GRAY)
            for x in f['texts']:
                b = [max(0, v // 2) for v in x['b']]; c = g[b[1]:b[3] + 1, b[0]:b[2] + 1]
                if c.size > 60 and x['fs'] >= 14:
                    v = (np.percentile(c, [1.5, 98.5]) / 255) ** 2.2; x['con'] = round(float((v[1] + .05) / (v[0] + .05)), 1)
    return M


def manim(p, scenes):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t: run([sys.executable, HERE / 'manim_probe.py', p, f'{t}/m.json', *scenes]); return json.loads(pathlib.Path(f'{t}/m.json').read_text('utf8'))


def cinema(p, scenes):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t: run([sys.executable, '-W', 'ignore', HERE.parent / 'assets/onuronon_cinema/film.py', p, *scenes[:1], '--measure', f'{t}/m.json']); return json.loads(pathlib.Path(f'{t}/m.json').read_text('utf8'))


def spans(on, step):
    L, a = [], None
    for i, q in enumerate([*on, False]):
        if q and a is None: a = i
        if not q and a is not None: L.append([round(a * step, 2), round(i * step, 2)]); a = None
    return [q for q in L if q[1] - q[0] >= .3]


def sound(p, M):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(p), '-map', '0:a:0', '-af', 'silencedetect=n=-50dB:d=1,ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True, encoding='utf8', errors='replace').stderr
    s = r[r.rfind('Summary:'):]; g = lambda k: float(m[1]) if (m := re.search(k + r':\s+(-?[\d.]+)', s)) else None; M.update(lufs=g('I'), peak=g('Peak'))
    a, b = [float(x) for x in re.findall(r'silence_start: (-?[\d.]+)', r)], [float(x) for x in re.findall(r'silence_end: ([\d.]+)', r)]; M['silence'] = [[x, y] for x, y in zip(a, b + [M['duration']])]
    return M


def video(p, scenes):
    P = json.loads(run(['ffprobe', '-v', 'error', '-of', 'json', '-show_streams', '-show_format', p]).stdout); v = next((s for s in P['streams'] if s['codec_type'] == 'video'), None); a = next((s for s in P['streams'] if s['codec_type'] == 'audio'), None)
    M = {'kind': 'video' if v else 'sound', 'name': p.stem, 'duration': float((v or a).get('duration') or P['format']['duration'])}
    if v:
        n, d = map(int, v['avg_frame_rate'].split('/')); M.update(W=v['width'], H=v['height'], fps=n / max(d, 1), audio=float(a.get('duration') or M['duration']) if a else 0)
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(p), '-vf', 'fps=12,scale=96:96:flags=area,format=gray', '-f', 'rawvideo', '-'], capture_output=True).stdout; F = np.frombuffer(raw, np.uint8).reshape(-1, 96, 96).astype(np.int16)
        ch = np.abs(np.diff(F, axis=0)).mean((1, 2)); lum = F.mean((1, 2)); M['still'] = spans(ch < .05, 1 / 12); M['black'] = spans(np.percentile(F.reshape(len(F), -1), 99, axis=1) < 24, 1 / 12)
        # a flash: a large part of the picture gets much brighter and darker again
        d = np.diff(lum); ev = [i for i in range(1, len(d)) if d[i - 1] > 18 and d[i] < -9 or d[i - 1] > 18 and i + 1 < len(d) and d[i] + d[i + 1] < -18]; c = [(sum(1 for j in ev if i <= j < i + 12), i / 12) for i in ev]; M['flash'] = list(max(c, default=(0, 0.)))
    return sound(p, M) if a else M


def captions(p, scenes):
    T = lambda s: sum(float(x.replace(',', '.')) * k for x, k in zip(s.split(':'), (3600, 60, 1))); C = []
    for m in re.finditer(r'([\d:,.]+)\s*-->\s*([\d:,.]+)[^\n]*\n(.*?)(?:\n\s*\n|\Z)', p.read_text('utf8').replace('\r', ''), re.S): C.append([T(m[1]), T(m[2]), ' '.join(m[3].split())])
    return {'kind': 'captions', 'name': p.stem, 'cues': C}


def score(p, scenes):
    """A sound list (sound.json), with the licences and, if it was mixed already, how well the voice is understood."""
    sys.path.insert(0, str(HERE.parent / 'sound')); import sound as S, rights; P = S.load(str(p)); L = P['length']; R = [q for q in (p.parent / f'sound_{m}' / 'report.json' for m in ('recorded', 'calculated')) if q.exists()]
    M = {'kind': 'score', 'name': p.parent.name, 'duration': L, 'events': [[round(e['t'], 2), S.ALIAS.get(e['kind'], e['kind'])] for e in sorted(P['sounds'], key=lambda e: e['t'])], 'places': [[q['from'], q['to']] for q in P['places']], 'music': [[q['from'], q['to'], q.get('mood', 'file')] for q in P['music']], 'clips': [[c['t'], c['t'] + c.get('dur', 5)] for c in P['clips']], 'voice': len(P['voice']), 'rights': [[f"{i['kind']} {i['what']}", i['ok'], i['why']] for i in rights.items(P)]}
    if R: r = json.loads(max(R, key=lambda q: q.stat().st_mtime).read_text('utf8')); M['clear'] = r['clear']; M['said'] = r['voice']; M['fresh'] = r['list'] == S.digest(str(p))
    return M


def edit(p, scenes):
    """A film made of clips (edit.json). The numbers come from the edit engine itself."""
    r = subprocess.run([sys.executable, '-c', 'import sys, json; sys.path.insert(0, sys.argv[1]); import probe; print("\\n#M#" + json.dumps(probe.measure(sys.argv[2])))', str(HERE.parent / 'edit'), str(p if p.is_dir() else p.parent)], capture_output=True, text=True, encoding='utf8', errors='replace')
    if '#M#' not in r.stdout: raise SystemExit((r.stderr or r.stdout)[-900:])
    return json.loads(r.stdout.split('#M#')[1])


def measure(p, scenes=()):
    p = pathlib.Path(p).resolve(); k = kind(p)
    if k == 'measured': return json.loads(p.read_text('utf8'))
    return {'page': page, 'manim': manim, 'cinema': cinema, 'video': video, 'sound': video, 'captions': captions, 'score': score, 'edit': edit}[k](p, list(scenes))
