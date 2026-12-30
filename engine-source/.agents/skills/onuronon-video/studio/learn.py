"""The memory of corrections for all engines except engine2d (which has the same thing, with pictures, in engine2d/tools/learn.py).
A lesson is one rule with one check, one wrong and one right example, stored as numbers. It is refused unless the check tells the two apart."""
import json, pathlib, datetime, hashlib
import checks as C, measure as X
HERE = pathlib.Path(__file__).resolve().parent; L = HERE / 'learning'; BOOK = L / 'lessons.json'; LOG = L / 'history.jsonl'; CACHE = L / 'cache.json'
read = lambda p, d: json.loads(p.read_text('utf8')) if p.exists() else d
def save(p, d): p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(d, indent=1, ensure_ascii=False), 'utf8')
def log(**k): LOG.open('a', encoding='utf8').write(json.dumps({'when': datetime.datetime.now().isoformat(timespec='seconds'), **k}, ensure_ascii=False) + '\n')
def book(): return read(BOOK, {'lessons': []})['lessons']


def judge(check, M, limit=None):
    c = C.CHECKS[check]; s, d = c['f'](M); return float(s) <= (c['limit'] if limit is None else limit), float(s), d


def slim(M, check):
    """Keep only the moments that decide the check, so an example stays small."""
    M = json.loads(json.dumps(M)); base = judge(check, M)
    def cut(F, put):
        n = max(2, len(F) // 2)
        while len(F) > 3 and n >= 1:
            i, done = 0, False
            while i < len(F):
                T = F[:i] + F[i + n:]
                if len(T) >= 2:
                    put(T)
                    if judge(check, M)[0] == base[0] and abs(judge(check, M)[1] - base[1]) < 1e-6: F, done = T, True; continue
                i += n
            put(F)
            if not done: n //= 2
    if M['kind'] == 'page' and check not in ('picture_lives', 'text_time', 'same_every_time'): M['change'] = []; cut(M['frames'], lambda T: M.__setitem__('frames', T))
    elif M['kind'] == 'page':
        for f in M['frames']: f['texts'] = f['texts'] if check == 'text_time' else []
    if M['kind'] == 'manim' and check != 'scene_lives':
        for s in M['scenes']: cut(s['frames'], lambda T, s=s: s.__setitem__('frames', T))
    return M


def add(id, engine, check, bad, good, rule, source, scenes=()):
    was = next((x for x in book() if x['id'] == id and x.get('check') != check), None)
    if was: raise SystemExit(f'REFUSED: the name {id} belongs to another lesson already ({was["rule"]}). Take another name.')
    b, g = X.measure(bad, scenes), X.measure(good, scenes); B, G = judge(check, b), judge(check, g); print(f'wrong example {B[1]:.2f}, right example {G[1]:.2f}, limit {C.CHECKS[check]["limit"]}')
    if B[0] or not G[0]: raise SystemExit('REFUSED: this check does not tell the wrong example from the right one. Improve the check or the example.')
    for k, m in (('bad', b), ('good', g)): (L / 'examples' / id).mkdir(parents=True, exist_ok=True); (L / 'examples' / id / f'{k}.json').write_text(json.dumps(slim(m, check), ensure_ascii=False, separators=(',', ':')), 'utf8')
    b = [x for x in book() if x['id'] != id] + [{'id': id, 'engine': engine, 'check': check, 'rule': rule, 'source': source, 'date': str(datetime.date.today())}]; save(BOOK, {'lessons': b}); log(event='learned', id=id, engine=engine); print('learned:', rule)


def note(engine, rule, source):
    """A rule that no computer can check. It costs reading every time, so it is the second choice."""
    id = '-'.join(''.join(c if c.isalnum() else ' ' for c in rule.lower()).split()[:5]); save(BOOK, {'lessons': book() + [{'id': id, 'engine': engine, 'rule': rule, 'source': source, 'date': str(datetime.date.today())}]}); log(event='noted', id=id, engine=engine); print('noted (no check yet):', rule)


def builtin(id, how):
    b = book(); x = next((x for x in b if x['id'] == id), None)
    if not x: raise SystemExit('No lesson ' + id)
    x['builtin'] = how; save(BOOK, {'lessons': b}); log(event='builtin', id=id, how=how); print(id, 'is now prevented by the engine:', how)


def test(quiet=False):
    bad = 0; proven = set()
    for x in book():
        if 'check' not in x: continue
        b, g = (judge(x['check'], read(L / 'examples' / x['id'] / f'{k}.json', None)) for k in ('bad', 'good')); ok = not b[0] and g[0]; bad += not ok; proven.add(x['check'])
        if not ok or not quiet: print('OK  ' if ok else 'WEAK', x['id'], f'| wrong example {b[1]:.2f} rejected: {not b[0]} | right example {g[1]:.2f} accepted: {g[0]}')
    open_ = sorted(set(C.CHECKS) - proven)
    print(f"{len(proven)} of {len(C.CHECKS)} checks are proven with examples" + (': not yet ' + ', '.join(open_) if open_ else '')); return not bad


def look(path, scenes=(), again=False):
    """Checks one scene, film, sound or caption file. The same file is not measured twice."""
    p = pathlib.Path(path).resolve(); h = hashlib.sha256()
    for f in sorted(p.rglob('*')) if p.is_dir() else [p] + (sorted(p.parent.glob('*.js')) if p.suffix == '.html' else [*sorted(p.parent.glob('events*.json')), *sorted(p.parent.glob('sound_*/report.json'))] if p.name == 'sound.json' else []):
        if f.is_file() and f.suffix in ('.html', '.js', '.css', '.json', '.py', '.mp4', '.wav', '.mp3', '.srt') and 'node_modules' not in f.parts: h.update(f.read_bytes())
    h.update((HERE / 'checks.py').read_bytes()); d = h.hexdigest()[:16]; key = f'{p.parent.name}/{p.name}' + ''.join('#' + s for s in scenes); c = read(CACHE, {})
    if key in c and c[key]['digest'] == d and not again: r = c[key]; print(f"{key}: nothing changed since the last check")
    else:
        M = X.measure(p, scenes); own = {}
        for x in book():
            if 'check' in x: own.setdefault(x['check'], x['rule'])
        F, n = [], 0
        for k, v in C.CHECKS.items():
            if M['kind'] not in v['kinds']: continue
            n += 1; ok, s, w = judge(k, M)
            if not ok: F.append(f"{k}: {w}. Do: {v['fix']}")
        r = {'digest': d, 'faults': F, 'n': n, 'kind': M['kind']}; log(event='check', what=key, kind=M['kind'], first=key not in c, faults=[f.split(':')[0] for f in F], checks=n); c[key] = r; save(CACHE, dict(list(c.items())[-60:]))
    print(f"{'PASS' if not r['faults'] else 'FAULTS'} {key}: {r['n'] - len(r['faults'])} of {r['n']} checks good"); [print('  -', f) for f in r['faults']]; return not r['faults']


def brief(engine, all=False):
    N = [x for x in book() if x['engine'] in (engine, 'all')]
    for x in N:
        if 'check' not in x and not x.get('builtin'): print('-', x['rule'])
    k = json.loads((HERE / 'engines.json').read_text('utf8')).get(engine, {}).get('kind'); c = sum(k in v['kinds'] for v in C.CHECKS.values()); b = sum(bool(x.get('builtin')) for x in N); print(f'({c} things are measured by `studio.py check`, {b} are built into the engine. No need to read them.)')


def progress():
    """Is it learning? Faults found at the FIRST check of every new scene, month by month."""
    T = {}
    for l in LOG.read_text('utf8').splitlines() if LOG.exists() else []:
        q = json.loads(l)
        if q['event'] == 'check' and q.get('first'): T.setdefault((q['when'][:7], q['kind']), []).append(len(q['faults']))
    for (m, k), v in sorted(T.items()): print(f'{m} {k}: {len(v)} new pieces, {sum(v) / len(v):.1f} faults at the first check')
    if not T: print('No checks yet.')
