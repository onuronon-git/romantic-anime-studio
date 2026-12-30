#!/usr/bin/env python3
"""The engine's memory of corrections, and the tuner that improves its settings.

Daily use, two commands:
  learn.py brief TOPIC               the few lines to read before work (nothing else has to be read)
  learn.py film PROJECT              checks a film. Movement is read as numbers in seconds; only a few pictures are made,
                                     by the computer, not looked at by the AI. An unchanged film is not checked twice.
When something was corrected:
  learn.py add ID CHECK --limit L --bad DIR --good DIR --rule "..." [--topic T] [--source "..."]
                                     refused unless the check really separates the wrong example from the right one
  learn.py builtin ID "how"          the engine itself now prevents this fault: the rule leaves the brief, the check stays
  learn.py show N                    one full lesson, by number (old ledger) or id
  learn.py prefer KEY VALUE "why"    store what the owner likes; the engine loads it as a default
When the engine changed:
  learn.py test                      every check must still fail its wrong example and pass its right one
  learn.py tune-speech PROJECT       search mouth settings that follow the voice best (judged on speech it did not tune on)
  learn.py tune-look PROJECT --ref film.mp4 [...]   search light settings toward the reference films (same rule)
A setting is kept only if it also scores better on moments that were not used for the search."""
import sys, json, pathlib, shutil, subprocess, datetime, argparse, hashlib, re, tempfile
import numpy as np, cv2, proportions
HERE = pathlib.Path(__file__).resolve().parent; ENG = HERE.parent; L = ENG / 'learning'
sys.path.insert(0, str(HERE)); import checks as C
BOOK = L / 'lessons.json'; PARAMS = L / 'learned_params.json'; LOG = L / 'history.jsonl'; CACHE = L / 'cache.json'; LEDGER = ENG.parent / 'references' / 'archive' / 'lessons-learned.md'


def book(): return json.loads(BOOK.read_text('utf8')) if BOOK.exists() else {'lessons': []}
def save(p, d): p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(d, indent=1, ensure_ascii=False), 'utf8')
def log(**k): L.mkdir(exist_ok=True); LOG.open('a', encoding='utf8').write(json.dumps({'when': datetime.datetime.now().isoformat(timespec='seconds'), **k}, ensure_ascii=False) + '\n')


def digest(*paths):
    h = hashlib.sha256()
    for p in paths:
        for f in sorted(p.rglob('*')) if p.is_dir() else [p]:
            if f.is_file() and 'node_modules' not in f.parts and '__pycache__' not in f.parts: h.update(str(f.name).encode()); h.update(f.read_bytes())
    return h.hexdigest()[:20]


def cache(k=None, v=None):
    c = json.loads(CACHE.read_text('utf8')) if CACHE.exists() else {}
    if k is None: return c
    c[k] = v; save(CACHE, c)


def judge(les, folder):
    folder = pathlib.Path(folder); c = les['check']
    s, d = C.MOTION[c](json.loads((folder / 'motion.json').read_text('utf8'))) if c in C.MOTION else C.CHECKS[c](C.load(folder))
    return float(s) <= les['limit'], float(s), d


def test():
    ok = True
    for les in book()['lessons']:
        b = judge(les, L / 'examples' / les['id'] / 'bad'); g = judge(les, L / 'examples' / les['id'] / 'good'); good = (not b[0]) and g[0]; ok &= good
        print(('OK  ' if good else 'WEAK'), les['id'], f"| wrong example {b[1]:.2f} rejected: {not b[0]} | right example {g[1]:.2f} accepted: {g[0]} | limit {les['limit']}")
    cache('test', digest(HERE / 'checks.py', BOOK) if ok else ''); return ok


SEQUENCE = {'turn_smooth', 'neck_steady', 'no_ghost', 'mouth_follows_voice', 'blink_closes'}      # these need several frames


def store(les, src, dst):
    """Keep only what the check needs: numbers for movement, one or a few small pictures otherwise."""
    if dst.exists(): shutil.rmtree(dst)
    dst.mkdir(parents=True)
    if les['check'] in C.MOTION:
        M = json.loads((pathlib.Path(src) / 'motion.json').read_text('utf8')); M = {'moves': M['moves']} if les['check'] in C.MOVES else M; r = lambda o: round(o, 3) if isinstance(o, float) else [r(x) for x in o] if isinstance(o, list) else {k: r(v) for k, v in o.items()} if isinstance(o, dict) else o
        (dst / 'motion.json').write_text(json.dumps(r(M), separators=(',', ':')), 'utf8'); return
    F = C.load(src); meta = json.loads((pathlib.Path(src) / 'meta.json').read_text('utf8'))['frames']; pick = range(len(F))
    if les['check'] not in SEQUENCE: pick = [max(range(len(F)), key=lambda i: C.CHECKS[les['check']]([F[i]])[0])]
    out = []
    for i in pick:
        im, m = F[i]['img'], meta[i]; f = pathlib.Path(m['file']).stem + '.jpg'
        if les['check'] in ('turn_smooth', 'neck_steady'): im = cv2.resize(im, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA); m['scale'] = m.get('scale', 1) / 2
        cv2.imwrite(str(dst / f), im, [1, 92]); m['file'] = f; out.append(m)
    (dst / 'meta.json').write_text(json.dumps({'frames': out}, separators=(',', ':')), 'utf8')


def add(a):
    les = {'id': a.id, 'topic': a.topic, 'check': a.check, 'limit': a.limit, 'rule': a.rule, 'source': a.source, 'date': datetime.date.today().isoformat()}
    tmp = pathlib.Path(tempfile.mkdtemp())
    for n, src in (('bad', a.bad), ('good', a.good)): store(les, src, tmp / n)
    b, g = judge(les, tmp / 'bad'), judge(les, tmp / 'good')
    if b[0] or not g[0]:
        print(f'REFUSED: this check does not tell them apart. wrong {b[1]:.2f}, right {g[1]:.2f}, limit {a.limit}'); shutil.rmtree(tmp); return False
    d = L / 'examples' / a.id
    if d.exists(): shutil.rmtree(d)
    shutil.copytree(tmp, d); shutil.rmtree(tmp)
    bk = book(); bk['lessons'] = [x for x in bk['lessons'] if x['id'] != a.id] + [les]; save(BOOK, bk); log(event='lesson', id=a.id, rule=a.rule, bad=b[1], good=g[1]); print(f'learned {a.id}: wrong example {b[1]:.2f} rejected, right example {g[1]:.2f} accepted'); return True


def film(project, force=False):
    """The routine check of one film. Prints one line when all is well."""
    pr = pathlib.Path(project).resolve(); key = 'film:' + pr.name; d = digest(*[p for p in pr.iterdir() if p.name not in ('engine2d', 'renders', 'node_modules')], ENG / 'core', *[p for p in [pr / 'engine2d' / 'core', pr / 'engine2d' / 'characters', pr / 'engine2d' / 'learning' / 'learned_params.json'] if p.exists()], HERE / 'checks.py', BOOK)
    old = cache().get(key)
    if old and old['digest'] == d and not force: print(('PASS' if old['ok'] else 'FAIL') + ' (nothing changed since the last check)'); [print('  FAIL', x) for x in old['faults']]; return old['ok']
    if cache().get('test') != digest(HERE / 'checks.py', BOOK):
        print('The checks changed, proving them first.')
        if not test(): return False
    out = pathlib.Path(tempfile.gettempdir()) / ('check_' + pr.name); r = subprocess.run(['node', str(HERE / 'film_check.js'), str(pr), str(out)], capture_output=True, text=True, encoding='utf8')
    if r.returncode: print('The film does not run:', r.stderr[-600:]); return False
    mj = out / 'motion.json'; M = json.loads(mj.read_text('utf8'))
    for p in M.get('people') or []:      # measure the characters of this film
        s = json.loads((pr / p['dir'] / 'character.json').read_text('utf8')); p.update(name=s['name'], ratios=[list(r) for r in proportions.judge(s)])
    save(mj, M); seen, faults, n = set(), [], 0
    for les in book()['lessons'] + [{'id': 'basic:' + k, 'check': k, 'limit': v} for k, v in {**C.BASIC_MOTION, **C.BASIC}.items()]:
        c = les['check']
        if c in seen or (c not in C.MOTION and c not in C.NEEDS): continue
        src = out if c in C.MOTION else out / C.NEEDS[c]
        if not src.exists(): continue
        seen.add(c); n += 1; ok, s, t = judge(les, src)
        if not ok: faults.append(f"{les['id']}: {t}. " + les.get('rule', ''))
    first = not old; cache(key, {'digest': d, 'ok': not faults, 'faults': faults}); log(event='film', project=pr.name, first_check=first, checks=n, faults=len(faults))
    print(f'PASS, {n} checks' if not faults else f'{len(faults)} of {n} checks failed. Pictures are in {out}'); [print('  FAIL', x) for x in faults]; return not faults


def ledger():
    if not LEDGER.exists(): return []
    out = []
    for b in re.split(r'(?m)^### Lesson #', LEDGER.read_text('utf8'))[1:]:
        t = re.match(r'(\d+)\s*\S+\s*(.*?)(?:\s*\(\d{4}-\d\d-\d\d\))?\s*$', b.splitlines()[0]); c = re.search(r'\*\*Category\*\*:\s*`([^`]+)`', b)
        if t: out.append((t[1], c[1] if c else 'other', t[2], '### Lesson #' + b.strip()))
    return out


def brief(topic):
    old = ledger(); topics = sorted({x[1] for x in old} | {x.get('topic', 'engine2d') for x in book()['lessons']})
    if topic not in topics: print('Topics:', ', '.join(topics)); return
    new = [x for x in book()['lessons'] if x.get('topic', 'engine2d') == topic]
    for x in new:
        if not x.get('builtin'): print('-', x['rule'])
    b = sum(1 for x in new if x.get('builtin'))
    if b: print(f'({b} more faults are prevented by the engine itself.)')
    for n, c, t, _ in old:
        if c == topic: print(f'{n} {t}')
    if any(c == topic for _, c, _, _ in old): print('Numbers: read the full lesson only when it fits the task, with learn.py show N')


def show(k):
    for n, _, _, full in ledger():
        if n.lstrip('0') == k.lstrip('0#'): print(full)
    for x in book()['lessons']:
        if x['id'] == k: print(json.dumps(x, indent=1, ensure_ascii=False))


def builtin(k, how):
    b = book(); x = next(x for x in b['lessons'] if x['id'] == k); x['builtin'] = how; save(BOOK, b); log(event='builtin', id=k, how=how); print(k, 'is now prevented by the engine:', how)


def params(): return json.loads(PARAMS.read_text('utf8')) if PARAMS.exists() else {}


def search(space, score, start, rounds=2):
    """Coordinate search with shrinking steps. Every try is a real measurement."""
    best = dict(start); s = score(best); n = 1
    for r in range(rounds):
        for k, (lo, hi, st) in space.items():
            for sg in (1, -1):
                while True:
                    c = dict(best); c[k] = round(float(np.clip(c[k] + sg * st / 2 ** r, lo, hi)), 4)
                    if c[k] == best[k]: break
                    v = score(c); n += 1
                    if v < s - 1e-4: best, s = c, v
                    else: break
    return best, s, n


def keep(group, start, best, t0, t1, h0, h1, n, what):
    better = h1 < h0 - 1e-3
    print(f'{what}: {n} tries. On the moments used for the search {t0:.3f} -> {t1:.3f}. On unseen moments {h0:.3f} -> {h1:.3f}. ' + ('KEPT' if better else 'NOT kept'))
    log(event='tune', group=group, start=start, best=best, search=[t0, t1], unseen=[h0, h1], tries=n, kept=better)
    if better: p = params(); p[group] = best; save(PARAMS, p)
    return better


def node(tool, *a):
    r = subprocess.run(['node', str(HERE / tool), *map(str, a)], capture_output=True, text=True, encoding='utf8')
    if r.returncode: sys.exit(r.stderr[-800:])
    return json.loads(r.stdout.strip().splitlines()[-1])


def main():
    if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf8')
    if sys.argv[1:2] == ['test']: sys.exit(0 if test() else 1)
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest='c', required=True)
    a = sp.add_parser('add'); a.add_argument('id'); a.add_argument('check'); a.add_argument('--limit', type=float, required=True); a.add_argument('--bad', required=True); a.add_argument('--good', required=True); a.add_argument('--rule', required=True); a.add_argument('--source', default=''); a.add_argument('--topic', default='engine2d')
    a = sp.add_parser('film'); a.add_argument('project'); a.add_argument('--again', action='store_true')
    a = sp.add_parser('brief'); a.add_argument('topic', nargs='?', default='')
    a = sp.add_parser('show'); a.add_argument('id')
    a = sp.add_parser('builtin'); a.add_argument('id'); a.add_argument('how')
    a = sp.add_parser('tune-speech'); a.add_argument('project')
    a = sp.add_parser('tune-look'); a.add_argument('project'); a.add_argument('--ref', nargs='+', required=True)
    a = sp.add_parser('prefer'); a.add_argument('key'); a.add_argument('value'); a.add_argument('why')
    a = ap.parse_args()
    if a.c == 'add': sys.exit(0 if add(a) else 1)
    if a.c == 'film': sys.exit(0 if film(a.project, a.again) else 1)
    if a.c == 'brief': return brief(a.topic)
    if a.c == 'show': return show(a.id)
    if a.c == 'builtin': return builtin(a.id, a.how)
    if a.c == 'prefer':
        g, k = a.key.split('.'); p = params(); v = json.loads(a.value); p.setdefault(g, {})[k] = v; save(PARAMS, p); log(event='preference', key=a.key, value=v, why=a.why); print('stored', a.key, v); return
    if a.c == 'tune-speech': tune(a, 'speech')
    if a.c == 'tune-look': tune(a, 'look')


def film_target(refs):
    st = []
    for f in refs:
        c = cv2.VideoCapture(f); n = int(c.get(7))
        for i in np.linspace(n * .08, n * .92, 45).astype(int):
            c.set(1, int(i)); ok, im = c.read()
            if ok: st.append(stats(im))
    return np.median(st, 0), np.percentile(st, 75, 0) - np.percentile(st, 25, 0) + 1e-3


def stats(im):
    im = cv2.resize(im, (320, 180)).astype(np.float32); g = C.lum(im); p = np.percentile(g, [10, 50, 90]) / 255
    return np.array([p[0], p[1], p[2], (g < 28).mean(), ((im.max(-1) - im.min(-1)) / (im.max(-1) + 8)).mean()])


def tune(a, group):
    base = {'speech': {'gain': 1, 'floor': .5, 'lead': .02, 'window': .055}, 'look': {'ambient': 1, 'key': 1, 'rim': 1, 'background': .82, 'vignette': .72}}[group]; base.update(params().get(group, {}))
    srv = subprocess.Popen(['node', str(HERE / 'tune_server.js'), a.project, group], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding='utf8')
    def ask(p, half):
        srv.stdin.write(json.dumps({'params': p, 'half': half}) + '\n'); srv.stdin.flush(); return json.loads(srv.stdout.readline())
    if group == 'speech':
        def sc(p, half):
            v = 0; R = ask(p, half)
            for r in R:
                o, e = np.array(r['open']), np.array(r['voice']); v += 1 - np.corrcoef(o, e)[0, 1]
                # speech that never opens, or always gapes, is wrong too; so is jitter
                v += 2 * float(np.mean(r['shut'] or [0]))      # lips must really close on m, b and p
                v += max(0, .42 - np.percentile(o, 90)) + max(0, np.percentile(o, 90) - .7) + 1.2 * np.abs(np.diff(o, 2)).mean()
            return float(v / len(R))
        space = {'gain': (.7, 2.2, .2), 'floor': (.05, .8, .15), 'lead': (-.04, .08, .02), 'window': (.03, .08, .01)}; what = 'Mouth follows voice (0 is perfect)'
    else:
        tg, sp = film_target(a.ref); print('reference films:', dict(zip(['shadows', 'middle', 'highlights', 'black share', 'colour'], tg.round(3).tolist())))
        def sc(p, half):
            v = np.mean([stats(cv2.imdecode(np.frombuffer(__import__('base64').b64decode(s), np.uint8), 1)) for s in ask(p, half)], 0); q = (v - tg) / sp
            return float(np.abs(q).mean() + .15 * sum(abs(p[k] - 1) for k in ('ambient', 'key', 'rim')))
        space = {'ambient': (.8, 1.25, .1), 'key': (.7, 1.5, .2), 'background': (.6, 1.3, .12), 'vignette': (.3, .9, .15), 'rim': (.7, 1.6, .2)}; what = 'Distance to the look of the reference films'
    t0, h0 = sc(base, 0), sc(base, 1); best, t1, n = search(space, lambda p: sc(p, 0), base); h1 = sc(best, 1); srv.stdin.close(); srv.terminate()
    print('before', base); print('after ', best); keep(group, base, best, t0, t1, h0, h1, n, what)


if __name__ == '__main__': main()
