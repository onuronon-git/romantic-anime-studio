#!/usr/bin/env python3
"""media.py: finds and downloads photos, videos, music and sounds that may be in a film that earns money, and keeps the proof.
  find "WORDS" --film FOLDER [--kind photo|video|music|sound|graphic] [--n 12] [--from nasa,pixabay,...] [--long]
                     searches all free sources, writes a numbered picture sheet and a list. Nothing is downloaded yet
  find "rocket" --kind graphic --film FOLDER [--look line|solid|color] [--ground dark|paper|"#223344"] [--own MINE.svg]
                     SVG, icons and transparent PNG beside our own drawings on one sheet, with points; then choose the better one
  keep MINE.svg --as rocket [--words "rocket,launch"]     your own drawing goes on the shelf, for all later films
  take 3,5,8 --film FOLDER [--as NAME] [--part 60-90]     downloads these numbers of the last search, checks every file, writes the credits
  look FILE [--every 2] [--part 60-90]     one picture with times: what is where in a clip, its cuts, black edges, how much it moves
  add FILE --film FOLDER --licence "OWN" [--credit "Name, title"] [--url LINK] [--proof "where the permission is"]     your own file
  link URL --film FOLDER --proof "why you may use it" [--licence "LICENSED"] [--credit ..] [--part 60-90] [--sound]     one video from a website (yt-dlp)
  rights --film FOLDER    is everything in this film cleared? writes media_rights.md and the credits for the description
Everything lies in FOLDER/media, the list of proofs is FOLDER/media/media.json. A key for Pixabay or Pexels stands in keys.env in the project folder (PIXABAY_API_KEY=...), never in a film."""
import argparse, datetime, html, io, json, os, pathlib, re, subprocess, sys, time, urllib.error, urllib.parse, urllib.request
import concurrent.futures as cf
HERE = pathlib.Path(__file__).resolve().parent; SKILL = HERE.parent; ROOT = SKILL.parents[2]; sys.path.insert(0, str(SKILL / 'sound'))
import rights
UA = 'MediaFinder/1.0 (film making tool)'; PICTURE = ('photo', 'video', 'graphic'); EXT = {'photo': ('.jpg', '.jpeg', '.png', '.webp', '.tif', '.svg'), 'video': ('.mp4', '.webm', '.ogv', '.mov', '.mpeg', '.mkv'), 'music': ('.mp3', '.flac', '.ogg', '.oga', '.wav', '.opus', '.m4a')}
EXT['sound'] = EXT['music']; EXT['graphic'] = ('.svg', '.png'); enc = urllib.parse.quote_plus; plain = lambda s: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', str(s or '')))).strip()
class Busy(Exception): pass


def key(name):
    """From the environment, or from keys.env in the project folder or the home folder. It is never printed."""
    if os.environ.get(name): return os.environ[name].strip()
    for p in (ROOT / 'keys.env', pathlib.Path.home() / '.config/onuronon/keys.env'):
        if p.exists():
            for l in p.read_text('utf8').splitlines():
                if l.split('=')[0].strip() == name and '=' in l: return l.split('=', 1)[1].strip().strip('"\'')
    return ''


def get(url, head=None, timeout=40, again=True):
    q = urllib.request.Request(url, headers={'User-Agent': UA, **(head or {})})
    try:
        with urllib.request.urlopen(q, timeout=timeout) as r: return r.read()
    except urllib.error.HTTPError as e:
        if e.code == 429 and again and int(e.headers.get('Retry-After') or 5) <= 10: time.sleep(int(e.headers.get('Retry-After') or 5)); return get(url, head, timeout, False)
        if e.code == 429: raise Busy('asks for a pause (too many requests from this address), try later')
        if e.code in (401, 403): raise Busy(f'refused ({e.code}); a key may be wrong')
        raise Busy(f'answered with error {e.code}')
    except (urllib.error.URLError, OSError) as e: raise Busy(f'cannot be reached ({getattr(e, "reason", e)})')
def ask(url, head=None): return json.loads(get(url, head).decode('utf8', 'replace'))


# ---- what a licence means for a picture. The words come from sound/rights.json, one law for the whole film.
def verdict(e):
    """'yes', 'ask' (the owner decides) or 'no', with the reason."""
    l = e.get('licence', ''); r = rights.rule(l); w = re.split(r'[^A-Z0-9]+', rights.norm(l))
    if e['kind'] in PICTURE and r and 'SA' in w and 'NC' not in w: return 'ask', 'share alike: if the picture is cut out or changed, some lawyers say that the film must be given away under the same licence. Use it unchanged, or take another'
    if e.get('doubt'): return 'ask', e['doubt']
    ok, why = rights.judge({**e, 'credit': e.get('credit') or e.get('author')}); return ('yes' if ok else 'no'), why


# ---- the sources. Each one returns dicts: title, author, licence, url (page), file, thumb, w, h, dur, mb
def nasa(q, kind, n, long):
    J = ask(f'https://images-api.nasa.gov/search?q={enc(q)}&media_type={dict(photo="image", video="video").get(kind, "audio")}&page_size={min(60, n * 3)}')
    def one(it):
        d = it['data'][0]; text = plain(d.get('description', '')) + ' ' + plain(d.get('description_508', '')); links = it.get('links') or []
        doubt = 'the description names another owner: read it' if re.search(r'copyright|©|\(c\) \d|all rights|courtesy of (?!nasa)|getty|reuters|associated press', text, re.I) else ''
        return dict(source='NASA', id=d['nasa_id'], title=plain(d.get('title')), author='NASA' + (f"/{d['center']}" if d.get('center') else ''), licence='NASA', url='https://images.nasa.gov/details/' + urllib.parse.quote(d['nasa_id']), list=it['href'], thumb=next((l['href'] for l in links if l.get('render') == 'image'), ''), year=str(d.get('date_created', ''))[:4], text=text[:260], doubt=doubt)
    O = [one(i) for i in J['collection']['items'] if i.get('data')][:n * 2]; w = q.split()      # it wants every word: a long question is asked again with fewer
    if len(O) < 4 and len(w) > 2: have = {e['id'] for e in O}; O += [e for x in (' '.join(w[:2]), ' '.join(w[-2:])) for e in nasa(x, kind, n, long) if e['id'] not in have]
    return O
def nasa_file(e, size):
    L = [u.replace('http://', 'https://').replace(' ', '%20') for u in ask(e['list'].replace('http://', 'https://').replace(' ', '%20'))]; want = dict(photo=('~orig.jpg', '~orig.png', '~large.jpg', '~orig.tif', '~medium.jpg', '.jpg'), video=dict(big=('~orig.mp4', '~large.mp4', '~medium.mp4', '.mp4'), small=('~large.mp4', '~medium.mp4', '~orig.mp4', '.mp4'))[size]).get(e['kind'], ('~orig.wav', '~128k.mp3', '.mp3', '.wav', '.m4a'))
    return next((u for w in want for u in L if u.lower().endswith(w)), '')


def pixabay(q, kind, n, long):
    k = key('PIXABAY_API_KEY')
    if not k: raise Busy('needs a free key in keys.env')
    J = ask(f'https://pixabay.com/api/{"videos/" if kind == "video" else ""}?key={k}&q={enc(q[:100])}&per_page={max(3, min(200, n))}&safesearch=true' + {'photo': '&image_type=photo', 'graphic': '&image_type=vector'}.get(kind, '')); O = []
    for h in J['hits']:
        b = dict(source='Pixabay', id=str(h['id']), title=h['tags'], author=h['user'], licence='Pixabay Content License', url=h['pageURL'], doubt='made by a computer (AI), not a real picture' if h.get('isAiGenerated') else '')
        if kind == 'video': V = [v for v in h['videos'].values() if v.get('url')]; v = min(V, key=lambda v: (v['height'] < 1080, abs(v['height'] - 1080))); O.append({**b, 'file': v['url'], 'big': max(V, key=lambda v: v['height'])['url'], 'w': v['width'], 'h': v['height'], 'dur': h['duration'], 'mb': round(v['size'] / 1e6, 1), 'thumb': v.get('thumbnail') or V[-1].get('thumbnail', '')})
        else: O.append({**b, 'file': h.get('fullHDURL') or h['largeImageURL'], 'w': h['imageWidth'], 'h': h['imageHeight'], 'thumb': h['webformatURL']})
    return O


def pexels(q, kind, n, long):
    k = key('PEXELS_API_KEY')
    if not k: raise Busy('needs a free key in keys.env')
    J = ask(f'https://api.pexels.com/{"videos" if kind == "video" else "v1"}/search?query={enc(q)}&per_page={min(80, n)}', {'Authorization': k}); O = []
    for h in J.get('videos', J.get('photos', [])):
        if kind == 'video':
            V = [v for v in h['video_files'] if v['file_type'] == 'video/mp4' and v.get('height')]
            if V: v = min(V, key=lambda v: (v['height'] < 1080, abs(v['height'] - 1080))); O.append(dict(source='Pexels', id=str(h['id']), title=h['url'].rstrip('/').split('/')[-1].rsplit('-', 1)[0].replace('-', ' '), author=h['user']['name'], licence='Pexels License', url=h['url'], file=v['link'], big=max(V, key=lambda v: v['height'])['link'], w=v['width'], h=v['height'], dur=h['duration'], thumb=h['image']))
        else: O.append(dict(source='Pexels', id=str(h['id']), title=h.get('alt') or q, author=h['photographer'], licence='Pexels License', url=h['url'], file=h['src']['original'], w=h['width'], h=h['height'], thumb=h['src']['medium']))
    return O


def wikimedia(q, kind, n, long):
    J = ask(f'https://commons.wikimedia.org/w/api.php?action=query&format=json&generator=search&gsrnamespace=6&gsrlimit={min(50, n * 2)}&gsrsearch={enc(q + " filetype:" + dict(photo="bitmap|drawing", video="video", graphic="drawing").get(kind, "audio"))}&prop=imageinfo&iiprop=url|size|mime|extmetadata&iiurlwidth=640'); O = []
    for p in sorted(J.get('query', {}).get('pages', {}).values(), key=lambda p: p['index']):
        i = p['imageinfo'][0]; m = i.get('extmetadata', {}); g = lambda k: plain(m.get(k, {}).get('value')); lic = g('LicenseShortName'); lic = 'Public domain' if re.match(r'(pd|public domain|no restrictions)', lic, re.I) else lic
        O.append(dict(source='Wikimedia Commons', id=p['title'], title=re.sub(r'^File:|\.\w+$', '', p['title']), author=g('Artist')[:90], licence=lic, url=i['descriptionurl'], file=i['url'], thumb=i.get('thumburl', ''), w=i.get('width'), h=i.get('height'), dur=i.get('duration'), mb=round(i['size'] / 1e6, 1), year=(re.findall(r'\b1[5-9]\d\d|20\d\d', g('DateTimeOriginal')) or [''])[0], text=g('ImageDescription')[:260]))
    return O


def openverse(q, kind, n, long):
    """Only pictures and sound. It collects from many websites; the licence is what the uploader said."""
    J = ask(f'https://api.openverse.org/v1/{"images" if kind == "photo" else "audio"}/?q={enc(q)}&license=cc0,pdm,by&page_size={min(20, n)}' + {'music': '&category=music', 'sound': '&category=sound_effect'}.get(kind, '')); O = []
    for h in J['results']: l = h['license']; O.append(dict(source=f"Openverse ({h.get('source')})", id=h['id'], title=h.get('title') or q, author=h.get('creator') or '', licence={'cc0': 'CC0', 'pdm': 'Public domain'}.get(l, f"CC {l.upper()} {h.get('license_version') or ''}".strip()), url=h.get('foreign_landing_url') or h['url'], file=h['url'], thumb=h.get('thumbnail') or '', w=h.get('width'), h=h.get('height'), dur=round(h['duration'] / 1000, 1) if h.get('duration') else None))
    return O


# at the Internet Archive anybody can write any licence. Only these keepers are believed; all others are shown with a doubt.
KEEPERS = re.compile(r'prelinger|nasa|national aeronautics|national archives|u\.?s\.? (government|army|navy|air force|department)|department of (energy|defense|agriculture)|library of congress|jet propulsion|musopen', re.I)
def archive(q, kind, n, long):
    J = ask(f'https://archive.org/advancedsearch.php?q={enc(f"({q}) AND mediatype:{dict(photo="image", video="movies").get(kind, "audio")} AND (licenseurl:*publicdomain* OR licenseurl:*licenses\\/by\\/* OR collection:prelinger)")}' + ''.join(f'&fl%5B%5D={f}' for f in ('identifier', 'title', 'creator', 'licenseurl', 'year', 'collection')) + f'&rows={min(50, n)}&output=json'); O = []
    for h in J['response']['docs']:
        s = lambda k: ', '.join(h[k]) if isinstance(h.get(k), list) else str(h.get(k, '')); u = s('licenseurl'); lic = 'CC0' if '/zero/' in u else 'CC BY ' + (re.findall(r'/by/([\d.]+)', u) or [''])[0] if '/by/' in u else 'Public domain'; sure = KEEPERS.search(s('creator') + ' ' + s('collection'))
        O.append(dict(source='Internet Archive', id=h['identifier'], title=plain(s('title')), author=plain(s('creator'))[:90], licence=lic, url='https://archive.org/details/' + h['identifier'], thumb='https://archive.org/services/img/' + h['identifier'], year=s('year'), doubt='' if sure else 'only the person who uploaded it says that it is free: look who made it'))
    return O
def archive_file(e, size):
    F = ask(f"https://archive.org/metadata/{e['id']}/files")['result']; G = [f for f in F if f['name'].lower().endswith(EXT[e['kind']]) and '.thumbs/' not in f['name'] and f['name'] != '__ia_thumb.jpg']; mb = lambda f: float(f.get('size') or 0) / 1e6
    G = [f for f in G if mb(f) <= (4000 if size == 'big' else 400)] or G; rank = lambda f: (not f['name'].lower().endswith(('.mp4', '.mp3', '.jpg')), -float(f.get('height') or 0), -mb(f))
    return 'https://archive.org/download/' + e['id'] + '/' + urllib.parse.quote(min(G, key=rank)['name']) if G else ''


def icons(q, kind, n, long): import graphics; return graphics.icons(q, kind, n, long, get, LOOK)
LOOK = ''
SOURCES = {'icons': (icons, 'graphic'), 'nasa': (nasa, 'photo video music sound'), 'pixabay': (pixabay, 'photo video graphic'), 'pexels': (pexels, 'photo video'), 'wikimedia': (wikimedia, 'photo video music sound graphic'), 'openverse': (openverse, 'photo music sound'), 'archive': (archive, 'photo video music sound')}
FILES = {'NASA': nasa_file, 'Internet Archive': archive_file}


def find(q, kind, film, n, only, long=False):
    M = film / 'media'; M.mkdir(parents=True, exist_ok=True); S = [s for s in SOURCES if kind in SOURCES[s][1] and (not only or s in only)]; R = {}
    if kind in ('music', 'sound') and not only: S = [s for s in S if s != 'nasa']      # its sounds are mostly podcasts: only when asked
    if not S: raise SystemExit(f'No source for {kind} with this name. Sources: ' + ', '.join(s for s in SOURCES if kind in SOURCES[s][1]))
    def go(s):
        try: return SOURCES[s][0](q, kind, n, long)
        except Busy as e: return f'{s} {e}'
        except (KeyError, ValueError, TypeError, IndexError) as e: return f'{s} answered in an unknown way ({type(e).__name__}: {e})'
    with cf.ThreadPoolExecutor(6) as P: R = dict(zip(S, P.map(go, S)))
    for s, v in R.items():
        if isinstance(v, str): print('  not used:', v)
    W = [w[:5] for w in re.findall(r'[^\W\d_]{3,}|\d+', q.lower())]; fit = lambda e: sum(w in f"{e['title']} {e.get('text', '')}".lower() for w in W)      # the sources also send things that share no word with the question
    R = {s: sorted(v, key=lambda e: -fit(e)) if isinstance(v, list) else v for s, v in R.items()}; need = -(-len(W) // 2); keep = lambda k: {s: [e for e in v if fit(e) >= k] if isinstance(v, list) else v for s, v in R.items()}
    if sum(len(v) for v in keep(need).values() if isinstance(v, list)) >= 1: R = keep(need)
    elif any(isinstance(v, list) and v for v in R.values()): R = keep(min(1, need)); print('  Weak: nothing shares half of the words. Use the names of things that can be seen.')
    L, seen = [], set(); T = [list(v) for v in R.values() if isinstance(v, list)]
    while any(T) and len(L) < 2 * n:      # one of each source in turn, so that no source fills the list
        for t in T:
            if not t: continue
            e = {**t.pop(0), 'kind': kind}; v, why = verdict(e); k = (e['source'], e['id'])
            if v == 'no' or k in seen or (kind == 'photo' and (e.get('w') or 9999) < 640) or (kind == 'graphic' and (e.get('mb') or 0) > 3): continue
            seen.add(k); L.append({**e, 'may': v, 'why': why})
    L = sorted(L, key=lambda e: e['may'] == 'ask')[:n]; [e.update(no=i) for i, e in enumerate(L, 1)]; (M / 'found.json').write_text(json.dumps({'words': q, 'kind': kind, 'found': L}, indent=1, ensure_ascii=False), 'utf8')
    if not L: print(f'Nothing free was found for "{q}". Try other or fewer words: things that can be seen, not ideas.'); return L
    for e in L if kind != 'graphic' else []: print(f"{e['no']:>3} {'ASK ' if e['may'] == 'ask' else ''}{e['title'][:62]} | {e['source']}{' ' + str(e['year']) if e.get('year') else ''} | {e['licence']}" + (f" | {e['w']}x{e['h']}" if e.get('w') else '') + (f" | {e['dur']:.0f} s" if e.get('dur') else ''))
    if any(e['may'] == 'ask' for e in L): print('ASK = the owner must say yes: ' + '; '.join(sorted({e['why'] for e in L if e['may'] == 'ask'})))
    if kind == 'graphic': return L
    if kind in PICTURE: p = sheet(L, M / 'found.jpg'); print(f'Look at {p} and choose with: media.py take 1,2 --film {film}')
    return L


def sheet(L, out, cols=4, w=400, h=225):
    from PIL import Image, ImageDraw, ImageFont, ImageOps
    def pic(e):
        try: return ImageOps.exif_transpose(Image.open(io.BytesIO(get(e['thumb'], timeout=20)))).convert('RGB') if e.get('thumb') else None
        except Exception: return None
    with cf.ThreadPoolExecutor(8) as P: I = list(P.map(pic, L))
    return tiles([(i, f"{e['no']}  {e['source'][:12]}  {e['title'][:34]}") for i, e in zip(I, L)], out, cols, w, h)
def tiles(I, out, cols, w, h):
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(str(SKILL / 'assets/fonts/Inter-Variable.ttf'), 17); S = Image.new('RGB', (cols * w, -(-len(I) // cols) * (h + 26)), (18, 18, 20)); d = ImageDraw.Draw(S)
    for k, (i, s) in enumerate(I):
        x, y = k % cols * w, k // cols * (h + 26); d.text((x + 6, y + h + 2), s, (240, 240, 240), f)
        if i: i = i.copy(); i.thumbnail((w - 4, h - 2)); S.paste(i, (x + (w - i.width) // 2, y + (h - i.height) // 2))
        else: d.text((x + 20, y + h // 2), 'no small picture', (150, 150, 150), f)
    S.save(out, quality=86); return out


GROUNDS = dict(dark=(24, 20, 18), paper=(200, 226, 234), white=(248, 248, 248), navy=(58, 34, 18))
def drawings(q, film, n, only, want, ground, mine):
    """Found drawings and our own side by side on the ground of the film, each with points."""
    global LOOK
    import graphics as G, cv2, numpy as np
    from PIL import Image
    LOOK = want; L = find(q, 'graphic', film, 60, only) or []; LOOK = ''; g = GROUNDS.get(ground) or tuple(int(ground.strip('#')[k:k + 2], 16) for k in (4, 2, 0)); lum = sum(g) / 765; Own = G.own(q) + [dict(source='Own drawing', id=m, title=pathlib.Path(m).stem, author='', licence='OWN', url='', svg=pathlib.Path(m).read_text('utf8'), fits=3., w=1600, h=1600) for m in mine]; O = []
    def pic(e):
        try:
            if e.get('svg'): return G.raster(e['svg'], 500, '#ffffff' if lum < .5 else '#1b1917')
            b = np.frombuffer(get(e['thumb'], timeout=20), np.uint8); x = cv2.imdecode(b, cv2.IMREAD_UNCHANGED); return x if x is None or x.ndim == 3 and x.shape[2] == 4 else cv2.cvtColor(x, cv2.COLOR_BGR2BGRA if x.ndim == 3 else cv2.COLOR_GRAY2BGRA)
        except Exception: return None
    E_ = [{**e, 'kind': 'graphic', 'may': e.get('may', 'yes')} for e in Own + L]
    with cf.ThreadPoolExecutor(6) as P: I = list(P.map(pic, E_))
    for e, x in zip(E_, I):
        if x is None: continue
        e.setdefault('fits', G.near(q, e['title'])); s, f = G.judge(e, x, want, lum); O.append((s + (8 if e['source'] == 'Own drawing' else 0) - (40 if e['may'] == 'ask' else 0), e, x, f))
    turn, had = [], {}      # the best of every source in turn, so that rich drawings stand beside simple icons
    for v in sorted(O, key=lambda v: -v[0]): k = v[1]['source']; had[k] = had.get(k, 0) + 1; turn.append((had[k] - 1 - (k == 'Own drawing'), -v[0], len(turn), v))
    O = [t[3] for t in sorted(turn)[:n]]; T = []
    for i, (s, e, x, f) in enumerate(O, 1):
        e.update(no=i, points=s, facts=f); k = min(380 / x.shape[1], 215 / x.shape[0]); x = cv2.resize(x, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); a = x[..., 3:] / 255.; y = np.full((225, 400, 3), g, np.uint8); X, Y = (400 - x.shape[1]) // 2, (225 - x.shape[0]) // 2; y[Y:Y + x.shape[0], X:X + x.shape[1]] = (y[Y:Y + x.shape[0], X:X + x.shape[1]] * (1 - a) + x[..., :3] * a).astype(np.uint8); T.append((Image.fromarray(y[..., ::-1]), f"{i}  {s} points  {e['source'][:12]}  {e['title'][:22]}")); print(f"{i:>3} {s:>3} points | {'ASK ' if e['may'] == 'ask' else ''}{e['title'][:46]} | {e['source']} | {e['licence']} | {f['look']}, {f['colours']} colours, {f['free']:.0%} free")
    if not O: print(f'Nothing was found for "{q}": draw it yourself as SVG, look at it, and put it on the shelf with keep.'); return 1
    M = film / 'media'; (M / 'found.json').write_text(json.dumps({'words': q, 'kind': 'graphic', 'found': [o[1] for o in O]}, indent=1, ensure_ascii=False), 'utf8'); p = tiles(T, M / 'found.jpg', 4, 400, 225); print(f'Look at {p}. The points measure words, style and ground, not beauty: the eye decides. If your own drawing is weaker, take the found one, or draw it better with the found one as a pattern. Then: media.py take 1 --film {film}'); return 0


def load(url, path, mb):
    """Downloads in pieces, names the size first, continues after a break."""
    part = path.with_name(path.name + '.part'); last = None
    for i in range(4):
        a = part.stat().st_size if part.exists() else 0
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA, **({'Range': f'bytes={a}-'} if a else {})}), timeout=60) as r, open(part, 'ab' if a and r.status == 206 else 'wb') as o:
                size = int(r.headers.get('Content-Length') or 0) + (a if r.status == 206 else 0)
                if size > mb * 1e6: o.close(); part.unlink(missing_ok=True); raise SystemExit(f'This file has {size / 1e6:.0f} MB, more than {mb:.0f}. Load it with --mb {size / 1e6 + 1:.0f}, or take another.')
                n = a if r.status == 206 else 0
                while b := r.read(1 << 18): o.write(b); n += len(b)
                if size and n < size: raise OSError('the connection broke')
            part.replace(path); return
        except urllib.error.HTTPError as e:
            if e.code == 416: part.unlink(); continue
            if e.code in (403, 404): raise Busy(f'the file was refused ({e.code})')
            last = e; time.sleep(3 + 6 * i)
        except (urllib.error.URLError, OSError) as e: last = e; time.sleep(1 + 2 * i)
    raise Busy(f'the download failed ({last})')


def probe(p):
    r = subprocess.run(['ffprobe', '-v', 'error', '-of', 'json', '-show_streams', '-show_format', str(p)], capture_output=True, text=True, encoding='utf8'); J = json.loads(r.stdout or '{}'); v = next((s for s in J.get('streams', []) if s['codec_type'] == 'video'), None); a = next((s for s in J.get('streams', []) if s['codec_type'] == 'audio'), None); M = {'sound': bool(a)}
    if v:
        w, h = v['width'], v['height']; t = abs(int(next((d.get('rotation', 0) for d in v.get('side_data_list', []) if 'rotation' in d), 0)))
        if t in (90, 270): w, h = h, w
        n, d = (int(x) for x in (v.get('avg_frame_rate') or '0/1').split('/')); M.update(w=w, h=h, fps=round(n / d, 3) if d else 0)
    M['dur'] = round(float(J.get('format', {}).get('duration') or 0), 2); return M if v or a else None
def book(film): p = film / 'media/media.json'; return json.loads(p.read_text('utf8')) if p.exists() else {}
def write(film, B): p = film / 'media/media.json'; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(json.dumps(B, indent=1, ensure_ascii=False), 'utf8'); report(film, quiet=True)
slug = lambda s: re.sub(r'[^a-z0-9]+', '_', s.lower()).strip('_')[:40] or 'media'
def part_of(s): a, b = ((float(x) for x in s.split('-'))) if s else (0, 0); return a, b
def cut_part(p, part):
    a, b = part_of(part); q = p.with_name(p.stem + '_cut' + p.suffix); subprocess.run(['ffmpeg', '-y', '-v', 'error', '-ss', str(a), '-i', str(p), '-t', str(b - a), *(['-c:v', 'libx264', '-crf', '14', '-preset', 'fast', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k'] if (probe(p) or {}).get('w') else []), str(q.with_suffix('.mp4') if (probe(p) or {}).get('w') else q)], check=True)
    n = q.with_suffix('.mp4') if q.with_suffix('.mp4').exists() else q; p.unlink(); r = n.with_name(p.stem + n.suffix); n.replace(r); return r


def put(film, src, e, part=''):
    """Checks a new file and writes it into the list of proofs."""
    if part: src = cut_part(src, part)
    m = {} if src.suffix == '.svg' else probe(src)
    if m is None or (e['kind'] == 'video' and (not m.get('w') or m['dur'] < .4)) or (e['kind'] in ('music', 'sound') and not m['sound']): src.unlink(missing_ok=True); raise Busy('the file is broken or of another kind')
    B = book(film); B[src.name] = {k: v for k, v in {**{k: e.get(k) for k in ('kind', 'title', 'author', 'credit', 'licence', 'url', 'proof', 'source', 'year', 'doubt', 'owner_yes')}, **m, 'part': part, 'date': str(datetime.date.today())}.items() if v not in (None, '')}; write(film, B)
    v, why = verdict(B[src.name]); low = e['kind'] in PICTURE and m.get('h') and min(m['w'], m['h']) < 720; print(f"{'OK ' if v == 'yes' or e.get('owner_yes') else v.upper()} media/{src.name}" + (f" {m['w']}x{m['h']}" if m.get('w') else '') + (f" {m['dur']:.1f} s" if m.get('dur') and e['kind'] != 'photo' else '') + (' | small: show it in a frame, not on the full picture' if low else '') + ('' if v == 'yes' else f' | {why}')); return src


def take(film, nos, name, part, mb, big, yes):
    F = json.loads((film / 'media/found.json').read_text('utf8'))['found']; bad = 0
    for i, no in enumerate(nos):
        e = next((e for e in F if e['no'] == no), None)
        if not e: print(f'{no}: not in the last search'); bad += 1; continue
        if e['may'] == 'ask' and not yes: print(f"{no}: ask the owner first ({e['why']}). After a yes: --owner-yes"); bad += 1; continue
        try:
            if e.get('svg'):
                p = film / 'media' / f"{name or slug(e['title'])}{f'_{i + 1}' if name and len(nos) > 1 else ''}.svg"; p.write_text(e['svg'], 'utf8'); put(film, p, e); continue
            u = FILES[e['source']](e, 'big' if big else 'small') if e['source'] in FILES else (e.get('big') if big else '') or e['file']
            if not u: raise Busy('no usable file')
            x = pathlib.Path(urllib.parse.urlparse(u).path).suffix.lower(); x = x if x in EXT[e['kind']] else EXT[e['kind']][0]; s = name or slug(e['title']); p = film / 'media' / f"{s}{f'_{i + 1}' if name and len(nos) > 1 else ''}{x}"; n = 2
            while p.exists() and book(film).get(p.name, {}).get('url') != e['url']: p = p.with_name(f'{s}_{n}{x}'); n += 1
            load(u, p, mb); put(film, p, {**e, **({'owner_yes': str(datetime.date.today())} if yes and e['may'] == 'ask' else {})}, part)
        except Busy as err: print(f"{no}: {e['source']}: {err}"); bad += 1
    return bad


def link(film, url, a):
    """Websites like YouTube forbid downloading without permission. So this works only with a reason that is stored as proof."""
    if not a.proof or len(a.proof) < 12: raise SystemExit('Write in --proof why you may use this video: "my own channel", "CC BY on the page, checked today", "written yes of NAME on DATE, mail in folder X". Without a permission: search a free source with find, or show it only in your research.')
    if not a.licence: raise SystemExit('Write the licence too: --licence "OWN", "CC BY 4.0" (with --credit) or "LICENSED".')
    v, why = verdict(dict(kind='video', licence=a.licence, credit=a.credit, proof=a.proof))
    if v == 'no': raise SystemExit('Not loaded: ' + why)
    M = film / 'media'; M.mkdir(parents=True, exist_ok=True); s = a.name or 'link_' + slug(urllib.parse.urlparse(url).path + urllib.parse.urlparse(url).query)[-24:]; b, c = part_of(a.part); exe = [sys.executable, '-m', 'yt_dlp']
    if subprocess.run([*exe, '--version'], capture_output=True).returncode: raise SystemExit('yt-dlp is missing: python -m pip install yt-dlp')
    r = subprocess.run([*exe, '--no-playlist', '--no-warnings', '-q', '-o', str(M / f'{s}.%(ext)s'), *(['-x', '--audio-format', 'mp3'] if a.sound else ['-S', 'height:1080,ext:mp4:m4a', '--merge-output-format', 'mp4']), *(['--download-sections', f'*{b}-{c}', '--force-keyframes-at-cuts'] if a.part else []), '--print', 'after_move:%(title)s\t%(uploader)s\t%(license)s\t%(filepath)s', '--no-simulate', url], capture_output=True, text=True, encoding='utf8')
    if r.returncode or '\t' not in r.stdout: raise SystemExit('Not loaded: ' + (r.stderr.strip().splitlines() or ['no answer'])[-1][:300])
    t, who, said, p = r.stdout.strip().splitlines()[-1].split('\t'); print(f'Licence that the page itself names: {said}'); put(film, pathlib.Path(p), dict(kind='music' if a.sound else 'video', title=t, author=who, credit=a.credit or f'{who}: {t}', licence=a.licence, url=url, proof=a.proof, source=urllib.parse.urlparse(url).netloc))


def scan(p, a=0, b=0, fps=8):
    """The clip as small pictures: cuts, movement, black edges."""
    import numpy as np
    m = probe(p); W, H = 128, 72; r = subprocess.run(['ffmpeg', '-v', 'error', *(['-ss', str(a)] if a else []), '-i', str(p), *(['-t', str(b - a)] if b else []), '-vf', f'fps={fps},scale={W}:{H}:flags=area', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout; F = np.frombuffer(r, np.uint8).reshape(-1, H, W, 3).astype(np.int16)
    d = np.abs(np.diff(F, axis=0)).mean((1, 2, 3)); near = np.array([np.median(d[max(0, i - 5):i + 6]) for i in range(len(d))]) if len(d) else d
    hist = [np.concatenate([np.histogram(f[..., c], 16, (0, 256))[0] for c in range(3)]) / (W * H * 3) for f in F]; hd = np.array([np.abs(x - y).sum() for x, y in zip(hist, hist[1:])])
    cuts = [round(a + (i + 1) / fps, 2) for i in range(len(d)) if d[i] > 14 and d[i] > 3 * near[i] + 4 and (hd[i] > .35 or d[i] > 40)]; lum = F.max((0, 3)) if len(F) else np.zeros((H, W)); rows, cols = np.flatnonzero(lum.max(1) > 30), np.flatnonzero(lum.max(0) > 30); crop = [round(float(v), 3) for v in (cols[0] / W, rows[0] / H, (W - 1 - cols[-1]) / W, (H - 1 - rows[-1]) / H)] if len(rows) and len(cols) else [0, 0, 0, 0]
    return dict(m, cuts=cuts, moves=round(float(np.median(d)) if len(d) else 0, 2), light=round(float(F.mean()) if len(F) else 0), edges=[c if c > .02 else 0 for c in crop], change=d, fps_scan=fps, start=a)


def look(p, every, part):
    from PIL import Image
    if not p.exists() or not (probe(p) or {}).get('w'): raise SystemExit(f'{p}: no such film or picture')
    a, b = part_of(part); q = scan(p, a, b); end = b or q['dur']; every = every or max(.5, (end - a) / 24); T = []; t = a + min(.2, every / 2)
    while t < end - .05 and len(T) < 60: T.append(t); t += every
    def one(t): r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.3f}', '-i', str(p), '-frames:v', '1', '-vf', 'scale=400:-2', '-f', 'image2pipe', '-c:v', 'mjpeg', '-'], capture_output=True).stdout; return Image.open(io.BytesIO(r)).convert('RGB') if r else None
    with cf.ThreadPoolExecutor(4) as P: I = list(P.map(one, T))
    out = p.with_name(p.stem + '.look.jpg'); tiles([(i, f'{t:.1f} s') for i, t in zip(I, T)], out, 6, 320, 180); print(f"{p.name}: {q['w']}x{q['h']}, {q['fps']:g} pictures a second, {q['dur']:.1f} s, {'with' if q['sound'] else 'no'} sound, light {q['light']} of 255, movement {q['moves']}" + (' (nearly still)' if q['moves'] < .3 else ''))
    print('Cuts inside: ' + (', '.join(f'{c:.2f}' for c in q['cuts'][:60]) or 'none')); print('Black edges left, top, right, bottom: ' + ', '.join(f'{c:.0%}' for c in q['edges']) if any(q['edges']) else 'No black edges'); print('Look at', out); return q


def report(film, quiet=False):
    """media_rights.md is the proof for the owner, media_credits.txt goes under the film."""
    B = book(film); bad = []; R = []; C = []
    for n, e in sorted(B.items()):
        v, why = verdict(e); ok = v == 'yes' or v == 'ask' and e.get('owner_yes'); bad += [] if ok else [(n, why)]; r = rights.rule(e['licence']) or {}; c = lambda s: str(s or '').replace('|', '/')
        R.append(f"| {'OK' if ok else '**STOP**'} | {n} | {c(e.get('title'))[:70]} | {c(e.get('credit') or e.get('author'))} | {e['licence']} | {e.get('url', '')} | {c(why)}{' Owner said yes on ' + e['owner_yes'] if e.get('owner_yes') else ''}{' Proof: ' + c(e['proof']) if e.get('proof') else ''} |")
        if r.get('credit') or 'SA' in e['licence']: C.append(f"{e.get('credit') or (e.get('title', '')[:70] + ', ' + e.get('author', ''))}, {e.get('url', '')}, licence {e['licence']}" + (', changed' if 'CC' in e['licence'] else ''))
    M = film / 'media'; (M / 'media_rights.md').write_text(f"# Rights of pictures, films and music\n\n**{'NOT CLEARED. Solve the lines marked STOP.' if bad else 'CLEARED for a film that earns money.'}** {datetime.date.today()}. {rights.LAW['note']}\n\n| State | File | Title | Author | Licence | Link | What it means |\n|---|---|---|---|---|---|---|\n" + '\n'.join(R) + '\n', 'utf8'); (M / 'media_credits.txt').write_text(('Pictures, films and music\n' + '\n'.join(dict.fromkeys(C)) + '\n') if C else '', 'utf8')
    loose = [f.name for f in M.iterdir() if f.suffix.lower() in EXT['photo'] + EXT['video'] + EXT['music'] and f.name not in B and f.name != 'found.jpg' and not f.name.endswith('.look.jpg')]
    if not quiet: [print('STOP', n, '|', w) for n, w in bad]; [print('STOP', n, '| no licence is written down. Use: media.py add') for n in loose]; print(f'{len(B)} files, ' + ('NOT CLEARED' if bad or loose else 'CLEARED for a film that earns money') + f'. See {M / "media_rights.md"}')
    return not bad and not loose


def main():
    if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf8', line_buffering=True)
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('do', choices=['find', 'take', 'look', 'add', 'link', 'rights', 'keep']); p.add_argument('what', nargs='?', default=''); p.add_argument('--film', type=pathlib.Path)
    p.add_argument('--kind', default='photo', choices=list(EXT)); p.add_argument('--n', type=int, default=12); p.add_argument('--from', dest='src', default=''); p.add_argument('--as', dest='name', default=''); p.add_argument('--part', default=''); p.add_argument('--every', type=float, default=0); p.add_argument('--mb', type=float, default=600); p.add_argument('--big', action='store_true', help='the largest version, for example 4K'); p.add_argument('--owner-yes', action='store_true'); p.add_argument('--sound', action='store_true'); p.add_argument('--long', action='store_true')
    for k in ('licence', 'credit', 'url', 'proof'): p.add_argument('--' + k, default='')
    p.add_argument('--look', default='', choices=['', 'line', 'solid', 'color']); p.add_argument('--ground', default='dark'); p.add_argument('--own', default=''); p.add_argument('--words', default='')
    a = p.parse_args()
    if a.do == 'keep':
        import graphics as G; s = pathlib.Path(a.what).read_text('utf8'); G.raster(s, 200); n = slug(a.name or pathlib.Path(a.what).stem); G.DRAWN.mkdir(exist_ok=True); b = G.DRAWN / 'drawn.json'; B = json.loads(b.read_text('utf8')) if b.exists() else {}; (G.DRAWN / f'{n}.svg').write_text(s, 'utf8'); B[n] = dict(words=[w.strip() for w in (a.words or n.replace('_', ' ')).split(',')], look=a.look or 'color'); b.write_text(json.dumps(B, indent=1, ensure_ascii=False), 'utf8'); print(f'On the shelf: {n}'); return 0
    if a.do not in ('look', 'keep') and not a.film: p.error('--film FOLDER is missing')
    if a.do == 'find' and a.kind == 'graphic': return drawings(a.what, a.film, a.n, [s.strip() for s in a.src.split(',') if s.strip()], a.look, a.ground, [m for m in a.own.split(',') if m])
    if a.do == 'find': return 0 if find(a.what, a.kind, a.film, a.n, [s.strip() for s in a.src.split(',') if s.strip()], a.long) else 1
    if a.do == 'take': return 1 if take(a.film, [int(x) for x in a.what.split(',')], slug(a.name) if a.name else '', a.part, a.mb, a.big, a.owner_yes) else 0
    if a.do == 'look': look(pathlib.Path(a.what), a.every, a.part); return 0
    if a.do == 'link': link(a.film, a.what, a); return 0
    if a.do == 'rights': return 0 if report(a.film) else 1
    import shutil
    f = pathlib.Path(a.what); x = f.suffix.lower(); kind = next((k for k in ('photo', 'video', 'music') if x in EXT[k]), None) if a.kind == 'photo' else a.kind
    if not f.exists() or not kind: raise SystemExit('No such file, or a kind of file I do not know.')
    if not a.licence: raise SystemExit('Write the licence: --licence "OWN", "CC BY 4.0" with --credit, or "LICENSED" with --proof')
    (a.film / 'media').mkdir(parents=True, exist_ok=True); t = a.film / 'media' / ((slug(a.name) + x) if a.name else f.name)
    if t.resolve() != f.resolve(): shutil.copyfile(f, t)
    put(a.film, t, dict(kind=kind, title=f.stem, author=a.credit, credit=a.credit, licence=a.licence, url=a.url, proof=a.proof, source='own file'), a.part); return 0


if __name__ == '__main__':
    try: sys.exit(main())
    except Busy as e: raise SystemExit(str(e))
