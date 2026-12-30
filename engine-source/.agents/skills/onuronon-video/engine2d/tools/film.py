#!/usr/bin/env python3
"""film.py FOLDER [FOLDER ...] [--pictures] [--video movie.mp4] [--fps 30] [--no-check]
One command for a film. For every folder (one scene each) it
  1. reads scene.json and says every mistake in plain words,
  2. makes the mouth movement of each voice file that has none yet (or a newer sound),
  3. mixes the voices at their places into assets/voices_mix.wav and puts it into index.html,
  4. sets the length of the film: the "duration" of scene.json, a number or "auto",
  5. runs all automatic checks.
--pictures  one picture of every shot in FOLDER/renders/shots.jpg
--video     renders the scenes and joins them in the given order. This is the slow part (about 20 to 30 s for one second of film)."""
import argparse, json, pathlib, re, subprocess, sys, tempfile
HERE = pathlib.Path(__file__).resolve().parent


def run(*a): return subprocess.run([str(x) for x in a], capture_output=True, text=True, encoding='utf8')


class Mistake(Exception): pass


def read(P):
    if not (P / 'index.html').exists(): raise Mistake(f'{P} is no film folder. Make one with: python tools/new_film.py {P}')
    try: S = json.loads((P / 'scene.json').read_text(encoding='utf-8-sig'))
    except FileNotFoundError: raise Mistake('scene.json is missing.')
    except json.JSONDecodeError as e:
        row = e.doc.splitlines()[e.lineno - 1].strip() if e.doc.splitlines() else ''; raise Mistake(f'scene.json cannot be read, line {e.lineno}: {e.msg}. Often a comma is missing or too much just before this place:\n    {row[:140]}')
    if not isinstance(S, dict): raise Mistake('scene.json must be one object { ... }.')
    return S


def info(P):
    r = run('node', HERE / 'scene_info.js', P)
    try: d = json.loads(r.stdout.strip().splitlines()[-1])
    except (IndexError, ValueError): raise Mistake('The scene could not be opened: ' + r.stderr[-500:])
    if 'error' in d: raise Mistake(d['error'])
    return d


def voices(P, S):
    """Mouth shapes for every sound that has none, or that was recorded again."""
    for i, v in enumerate(x for x in (S.get('voice') if isinstance(S.get('voice'), list) else []) if isinstance(x, dict) and isinstance(x.get('audio'), str)):
        a = P / v['audio']; c = P / v.get('cues', re.sub(r'\.\w+$', '.json', v['audio']))
        if not a.exists(): raise Mistake(f"voice line {i + 1}: the sound {v['audio']} does not exist in {P}. Without a sound write \"duration\": seconds instead of \"audio\".")
        if c.exists() and c.stat().st_mtime >= a.stat().st_mtime - 2: continue
        r = run('node', HERE / 'lipsync.mjs', a, c, v.get('text', ''))
        if r.returncode or not c.exists(): raise Mistake(f"voice line {i + 1}: no mouth movement could be made from {v['audio']}. {r.stderr[-300:]}")
        print(f"  mouth movement made: {v['audio']}")


def lessons(P, S):
    """Manim lessons on boards: played again only when the lesson has changed."""
    import maths
    try: said = maths.make(P, S)
    except RuntimeError as e: raise Mistake(str(e))
    for x in said: print('  ' + x)


def length(P, D, end):
    h = (P / 'index.html').read_text(encoding='utf8'); new = round(end + 1.2, 1)
    if abs(new - D) < .05: return D
    (P / 'index.html').write_text(re.sub(r'(data-composition-id="[^"]*"[^>]*data-duration=")[\d.]+', lambda m: m[1] + str(new), h, count=1), encoding='utf8'); print(f'  length of the film: {new} s'); return new


def mix(P, S, d, D):
    V = S.get('voice') or []; h = (P / 'index.html').read_text(encoding='utf8'); old = re.search(r'<audio[^>]*src="([^"]*)"', h); name = 'assets/voices_mix.wav'
    if not any(v.get('audio') for v in V) or (old and old[1] != name): return      # an own sound track stays as it is
    out = P / name; L = [(l, V[l['i']]) for l in d['lines'] if V[l['i']].get('audio')]; cmd = ['ffmpeg', '-v', 'error', '-y']
    for _, v in L: cmd += ['-i', P / v['audio']]
    f = ';'.join(f"[{i}]aresample=48000,aformat=channel_layouts=mono,adelay={round(l['t0'] * 1000)}[a{i}]" for i, (l, _) in enumerate(L)) + ';' + ''.join(f'[a{i}]' for i in range(len(L))) + f'amix=inputs={len(L)}:normalize=0,apad,atrim=0:{D}[o]'
    r = run(*cmd, '-filter_complex', f, '-map', '[o]', '-c:a', 'pcm_s16le', out)
    if r.returncode: raise Mistake('The voices could not be mixed: ' + r.stderr[-300:])
    tag = f'<audio id="voices" src="{name}" data-start="0" data-duration="{D}" data-track-index="1" data-volume="1"></audio>'
    new = re.sub(r'<audio[^>]*></audio>', tag, h, count=1) if old else re.sub(r'(<div id="main"[^>]*>)', lambda m: m[1] + '\n  ' + tag, h, count=1)
    if new != h: (P / 'index.html').write_text(new, encoding='utf8')


def one(P, a):
    print(P.name); S = read(P); voices(P, S); lessons(P, S); d = info(P); D = d['duration']
    if S.get('duration') == 'auto':
        n = length(P, D, d['end'])
        if n != D: D = n; d = info(P)
    elif isinstance(S.get('duration'), (int, float)) and S['duration'] != D: D = length(P, D, S['duration'] - 1.2); d = info(P)
    mix(P, S, d, D)
    for n in d['notes']: print('  note:', n)
    print(f"  scene is right: {D} s, {len(d['lines'])} spoken lines, {len(d['shots'])} shots (" + ', '.join(f"{s['id']} from {s['from']:.1f}" for s in d['shots']) + ')')
    if a.pictures:
        (P / 'renders').mkdir(exist_ok=True); r = run('node', HERE / 'shots.js', P, P / 'renders' / 'shots.jpg', ','.join(f"{(s['from'] + s['to']) / 2:.2f}" for s in d['shots'])); print('  pictures:', P / 'renders' / 'shots.jpg' if not r.returncode else 'failed ' + r.stderr[-300:])
    if a.check:
        r = run(sys.executable, HERE / 'learn.py', 'film', P); print('  checks:', (r.stdout.strip() or r.stderr[-400:]).replace('\n', '\n  '))
        return r.returncode == 0 and 'PASS' in r.stdout
    return True


def video(folders, out, fps):
    tmp = pathlib.Path(tempfile.mkdtemp()); parts = []
    for i, P in enumerate(folders):
        v = tmp / f'{i}.mp4'; r = run('node', HERE / 'render.js', P, v, '--fps', fps); print(f'  {P.name}:', (r.stdout.strip().splitlines() or [r.stderr[-300:]])[-1])
        if r.returncode: raise Mistake(f'{P.name} could not be rendered.')
        q = tmp / f'{i}s.mp4'; has = 'audio' in run('ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type', '-of', 'csv=p=0', v).stdout; r = run('ffmpeg', '-v', 'error', '-y', '-i', v, *([] if has else ['-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo']), '-c:v', 'copy', '-c:a', 'aac', '-ar', '48000', '-ac', '2', '-shortest', q)
        if r.returncode: raise Mistake(r.stderr[-300:])
        parts.append(q)
    (tmp / 'list.txt').write_text(''.join(f"file '{p.as_posix()}'\n" for p in parts), encoding='utf8'); r = run('ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', tmp / 'list.txt', '-c', 'copy', '-movflags', '+faststart', out)
    if r.returncode: raise Mistake('The scenes could not be joined: ' + r.stderr[-300:])
    print('video:', out)


def main():
    if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument('folder', nargs='+'); a.add_argument('--pictures', action='store_true'); a.add_argument('--video'); a.add_argument('--fps', type=int, default=30); a.add_argument('--no-check', dest='check', action='store_false'); a = a.parse_args()
    F = [pathlib.Path(f).resolve() for f in a.folder]; good = True
    try:      # the skill always knows what the engine can do
        import capabilities; new = capabilities.main()
        if new: print('The list of what the engine can do was brought up to date:', ', '.join(new))
    except (SystemExit, OSError) as e: print('note:', e)
    for P in F:
        try: good &= one(P, a)
        except Mistake as e: print('  STOP:', str(e).replace('\n', '\n  ')); good = False
    if a.video and good:
        try: video(F, pathlib.Path(a.video).resolve(), a.fps)
        except Mistake as e: print('STOP:', e); good = False
    elif a.video: print('No video: repair the points above first.')
    return 0 if good else 1


if __name__ == '__main__': sys.exit(main())
