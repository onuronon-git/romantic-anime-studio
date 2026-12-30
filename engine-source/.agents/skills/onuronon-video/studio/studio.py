#!/usr/bin/env python3
"""studio.py: one door to all engines. Run it from the project folder:  python .agents/skills/onuronon-video/studio/studio.py COMMAND

Make a film
  brief ENGINE              the few rules to read before work (all others are checked by the computer)
  api ENGINE [WORD]         function names of an engine, with the line where each begins
  show NAME                 the code of one function, instead of opening a whole file
  check PATH [SCENE]        measures a web scene, Manim file, engine2d film, video, sound, sound.json or .srt and names every fault
Learn from a correction
  learn ID ENGINE CHECK BAD GOOD "rule" [--source "..."]    refused unless the check tells wrong from right
  note ENGINE "rule"        only for a rule that no computer can check
  builtin ID "how"          the engine itself prevents the fault now
  test                      every stored example must still be judged right
  progress                  is it learning? faults at the first check, month by month
  old WORD                  search the old lessons (before 2026-12-23)
Develop an engine
  start ENGINE              backup, then everything needed to go on: files, limits, ideas, last changes
  finish ENGINE "what changed"    tests, no feature lost, lists, size limits, change log
  size                      what an AI reads at the start, and which files are too big to read
  clean [--yes]             lists renders, caches and old engine backups; deletes them only with --yes"""
import argparse, datetime, json, os, pathlib, re, shutil, subprocess, sys
HERE = pathlib.Path(__file__).resolve().parent; SKILL = HERE.parent; ROOT = SKILL.parents[2]; E2 = SKILL / 'engine2d'; E = json.loads((HERE / 'engines.json').read_text('utf8')); LOG = HERE / 'CHANGELOG.md'
sys.path.insert(0, str(HERE))
BUDGET = {'AGENTS.md': 2500, 'SKILL.md': 7000, 'PROJECT.md': 7000, 'other guide': 16000}      # characters; 4 characters are about 1 token
rel = lambda p: os.path.relpath(p, ROOT).replace('\\', '/')


def engine(k):
    if k not in E: raise SystemExit(f'No engine "{k}". Engines: ' + ', '.join(E))
    return E[k]


def code(k):
    L = []
    for f in engine(k)['files']:
        p = (SKILL / f).resolve(); L += [q for q in sorted(p.rglob('*')) if q.suffix in ('.js', '.mjs', '.py') and not {'node_modules', '__pycache__', 'vendor'} & set(q.parts)] if p.is_dir() else [p] if p.suffix in ('.js', '.mjs', '.py') else []
    return L


DEF = re.compile(r'^\s*(?:export\s+)?(?:async\s+)?(?:def|class|function)\s+(\w+)|^\s*(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s*)?(?:\([^)]*\)|\w+)\s*=>|^\s*(?:E|Engine2D)\.(\w+)\s*=|^    (\w+)\([^)]*\)\s*\{')
WORDS = {'if', 'for', 'while', 'switch', 'catch', 'return', 'function'}


def names(p):
    for i, l in enumerate(p.read_text('utf8', errors='replace').splitlines(), 1):
        m = DEF.match(l); n = m and next(x for x in m.groups() if x)
        if n and n not in WORDS: yield i, n, l


def api(k, word=''):
    for p in code(k):
        L = [f'{n}:{i}' for i, n, l in names(p) if word.lower() in n.lower() and not n.startswith('_') and len(n) > 2 and (len(l) - len(l.lstrip())) <= 4]
        if L: print(f'{rel(p)}\n  ' + ' '.join(L))


def show(name):
    hit = 0
    for k in E:
        for p in code(k):
            for i, n, l in names(p):
                if n != name: continue
                T = p.read_text('utf8', errors='replace').splitlines(); ind = len(l) - len(l.lstrip()); j = i
                while j < len(T) and j - i < 160 and (not T[j].strip() or len(T[j]) - len(T[j].lstrip()) > ind or re.match(r'\s*[})\]]', T[j])): j += 1
                hit += 1; print(f'{rel(p)}:{i}\n' + '\n'.join(t[:900] for t in T[i - 1:j]).rstrip()); break
        if hit: break
    if not hit: print('Not found. Try: api ENGINE', name)


def e2(*a): return subprocess.run([sys.executable, str(E2 / 'tools' / a[0]), *map(str, a[1:])]).returncode


def checkit(path, scenes, again):
    if not pathlib.Path(path).exists(): raise SystemExit(f'Not found: {path}')
    import measure
    if measure.kind(path) == 'engine2d': p = pathlib.Path(path); return e2('film.py', path) if (p / 'scene.json').exists() else subprocess.run(['node', str(E2 / 'tools/cinema_check.js'), str(path), str(p / 'renders' / 'check')]).returncode
    import learn; return 0 if learn.look(path, scenes, again) else 1


def brief(k):
    engine(k); import learn
    if k == 'engine2d': e2('learn.py', 'brief', 'engine2d')
    learn.brief(k)


def start(k):
    q = engine(k); B = ROOT / '_Backups'; day = str(datetime.date.today()); n = 1
    while (d := B / f'{day}_{k}_{n}').exists(): n += 1
    for f in [*q['files'], 'SKILL.md', 'studio']:
        s = (SKILL / f).resolve(); t = d / os.path.relpath(s, SKILL.parent); skip = shutil.ignore_patterns('node_modules', '__pycache__', 'characters', 'geo', 'fonts', 'models', 'library')
        if s.is_dir(): shutil.copytree(s, t, ignore=skip)
        elif s.exists(): t.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(s, t)
    (d / 'made_by_studio.txt').write_text('Safe to delete with: studio.py clean --yes', 'utf8')
    print(f"{q['name']}\nBackup: {rel(d)}\nRead: {q['read']}\nFiles: " + ', '.join(f'{rel(p)} ({p.stat().st_size // 1000} KB)' for p in code(k)[:40]))
    if q.get('example'): print('Example:', q['example'])
    if q['limits']: print('Known limits:\n' + '\n'.join('- ' + x for x in q['limits']))
    if q['ideas']: print('Ideas not done yet:\n' + '\n'.join('- ' + x for x in q['ideas']))
    L = [l for l in LOG.read_text('utf8').splitlines() if f'| {k} |' in l][-4:] if LOG.exists() else []
    print('Last changes:\n' + ('\n'.join(L) or '- none')); print('Rules:'); brief(k); print('Now read studio/UPGRADE.md if you have not yet (40 lines).')


def selftest(k):
    import learn; ok = learn.test(quiet=True)
    if k == 'engine2d': ok &= e2('learn.py', 'test') == 0
    elif E[k].get('example') and E[k]['kind'] in ('page', 'manim', 'cinema', 'score'):
        # the example of the engine must not get worse: the known faults of the example are stored
        base = HERE / 'learning' / 'baseline.json'; b = json.loads(base.read_text('utf8')) if base.exists() else {}; M = learn.X.measure(SKILL / E[k]['example']); F = sorted(c for c, v in learn.C.CHECKS.items() if M['kind'] in v['kinds'] and not learn.judge(c, M)[0]); new = [f for f in F if k in b and f not in b[k]]
        if new: ok = False; [print(f'WORSE than before: {f}: {learn.judge(f, M)[2]}') for f in new]
        else: b[k] = F; learn.save(base, b); print(f"example {E[k]['example']}: not worse than before")
    return ok


def size(quiet=False):
    G = [ROOT / 'AGENTS.md', SKILL / 'SKILL.md', HERE / 'PROJECT.md', HERE / 'UPGRADE.md', *sorted((SKILL / 'references').glob('*.md')), E2 / 'README.md', *sorted((E2 / 'docs').glob('*.md'))]; ok = True
    for p in G:
        if not p.exists(): continue
        n = len(p.read_text('utf8')); m = BUDGET.get(p.name, BUDGET['other guide']); over = n > m; ok &= not over
        if over or not quiet: print(f"{'TOO LONG ' if over else ''}{rel(p)}: about {n // 4} tokens (limit {m // 4})")
    if not quiet: print('An AI reads AGENTS.md and SKILL.md at the start: about', sum(len(p.read_text('utf8')) for p in G[:2] if p.exists()) // 4, 'tokens. The rest only when needed.')
    return ok


def kept(k, agreed=False):
    """An upgrade adds and corrects, it never takes a feature away (rule of the owner). Every public name is remembered; a missing one stops finish."""
    F = HERE / 'learning' / 'features.json'; M = json.loads(F.read_text('utf8')) if F.exists() else {}
    now = {n for p in code(k) for i, n, l in names(p) if not n.startswith('_') and len(n) > 2 and (len(l) - len(l.lstrip())) <= 4}; gone = sorted(set(M.get(k, [])) - now)
    if gone and not agreed: print('MISSING since the last upgrade: ' + ', '.join(gone) + '. Bring them back (a renamed one keeps its old name too). Only after a clear yes of the owner: finish ... --owner-agreed'); return False
    M[k] = sorted(now); F.write_text(json.dumps(M, indent=0, ensure_ascii=False) + '\n', 'utf8'); print(f'{len(now)} features, none lost'); return True


def finish(k, what, agreed=False):
    engine(k); ok = kept(k, agreed) and selftest(k)
    if not ok: raise SystemExit('NOT finished: repair the faults above first. Nothing was written.')
    e2('capabilities.py'); LOG.write_text((LOG.read_text('utf8') if LOG.exists() else '# Changes\n\n| Date | Engine | What changed |\n|---|---|---|\n').rstrip() + f"\n| {datetime.date.today()} | {k} | {what.replace('|', '/')} |\n", 'utf8')
    if not size(quiet=True): print('A guide is too long. Shorten it, or move details to a page that is read only when needed.')
    print('Finished. If limits or ideas changed, correct them in studio/engines.json. If the owner corrected something, store it with `learn`.')


def clean(yes):
    B = ROOT / '_Backups'; old = sorted((d for d in B.glob('*') if (d / 'made_by_studio.txt').exists()), key=lambda d: d.stat().st_mtime)[:-3] if B.exists() else []; J = [('older than the last 3 engine backups', old)]
    P = ROOT / 'Projects'; J.append(('renders and caches of films (can be made again)', [d for f in (P.iterdir() if P.exists() else []) if f.is_dir() for d in [*f.rglob('_batch_build'), *f.rglob('renders'), *f.rglob('qa_frames'), *f.rglob('media/Tex'), *f.rglob('media/videos'), *f.rglob('partial_movie_files')] if d.is_dir() and 'node_modules' not in d.parts]))
    J.append(('Python caches', [d for d in ROOT.rglob('__pycache__') if 'node_modules' not in d.parts])); tot = 0
    for what, L in J:
        L = [d for d in L if not any(o != d and o in d.parents for o in L)]; mb = sum(f.stat().st_size for d in L for f in d.rglob('*') if f.is_file()) / 1e6; tot += mb; print(f'{what}: {len(L)} folders, {mb:.0f} MB'); [print('  ', rel(d)) for d in L[:30]]
        if yes: [shutil.rmtree(d, ignore_errors=True) for d in L]
    print(f'{tot:.0f} MB ' + ('deleted.' if yes else 'could be freed. Show this list to the owner and ask. Then: clean --yes. Whole projects and finished films in Export are never touched.'))


def main():
    if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf8', line_buffering=True)
    a = sys.argv[1:]; c = a[0] if a else ''; n = len(a)
    use = {'brief': 2, 'api': 2, 'show': 2, 'check': 2, 'learn': 7, 'note': 3, 'builtin': 3, 'old': 2, 'start': 2, 'finish': 3, 'test': 1, 'progress': 1, 'size': 1, 'clean': 1}
    if c not in use or n < use[c]: print(__doc__); print('\nEngines: ' + ', '.join(E)); return 1 if c else 0
    if c == 'brief': brief(a[1])
    elif c == 'api': api(a[1], a[2] if n > 2 else '')
    elif c == 'show': show(a[1])
    elif c == 'check': return checkit(a[1], [x for x in a[2:] if x != '--again'], '--again' in a)
    elif c == 'old':
        for b in re.split(r'(?m)^(?=### Lesson #)', (SKILL / 'references/archive/lessons-learned.md').read_text('utf8'))[1:]:
            if a[1].lower() in b.lower(): print(b[:900].strip(), '\n')
    elif c == 'start': start(a[1])
    elif c == 'finish': finish(a[1], a[2], '--owner-agreed' in a)
    elif c == 'size': return 0 if size() else 1
    elif c == 'clean': clean('--yes' in a)
    else:
        import learn; src = a[a.index('--source') + 1] if '--source' in a else ''
        if c == 'learn': engine(a[2]); learn.add(a[1], a[2], a[3], a[4], a[5], a[6], src)
        elif c == 'note': engine(a[1]) if a[1] != 'all' else 0; learn.note(a[1], a[2], src)
        elif c == 'builtin': learn.builtin(a[1], a[2])
        elif c == 'test': return 0 if learn.test() else 1
        elif c == 'progress': learn.progress()
    return 0


if __name__ == '__main__': sys.exit(main())
