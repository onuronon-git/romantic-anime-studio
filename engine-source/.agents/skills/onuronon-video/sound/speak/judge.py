"""Runs inside Colab after worker.py: listens to every try, gives it the finishing step (finish.py) and a score, so that the liveliest clear try is proposed. The untouched sound stays as KEY_TRY.raw.flac."""
import json, os, statistics, sys
import numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import finish, hear, takes
W = os.environ.get('SPEAK_WORK', '/content/work'); OUT = f'{W}/result'; EARS = os.environ.get('SPEAK_EARS', '/content/ears')
QUIET = {**dict.fromkeys('whispers whispering softly crying'.split(), 0.), **dict.fromkeys('sad calm worried tired sighs'.split(), .3), 'serious': .5}      # these feelings lose their mood when they are made lively


def score(r, pace):
    """Clear words first, then likeness, then energy: melody and speed. pace: middle speed of the language."""
    f = r['pace'] / pace; quiet = QUIET.get(r['feeling'], 1.); v = r['like'] + 1.2 * min(r['words'], .97) + quiet * (.06 * min(r['melody'] or 0, 5) + .3 * float(np.clip(f - 1, -.25, .25))); return round(v - (.3 if not .6 < f < 1.7 else 0) - (0 if r['ended'] else .3), 3)
def main():
    J = json.load(open(f'{W}/jobs.json', encoding='utf-8')); P = json.load(open(f'{OUT}/list.json', encoding='utf-8')); own = J.get('finish') or {}; T = [r for r in P['takes'] if r.get('file')]; new = [r for r in T if 'words' not in r]; E = {}; raw = lambda r: f"{OUT}/{r['file'][:-5]}.raw.flac"
    for l in sorted({r['lang'] for r in new}): E[l] = takes.whisper(EARS) if l == 'en' else hear.ear(EARS)
    for n, r in enumerate(new, 1):
        x, _ = sf.read(f"{OUT}/{r['file']}", dtype='float32'); y = hear.decode(f"{OUT}/{r['file']}", 16000); r.update(words=round(hear.alike(takes.flat(E[r['lang']](y), r['lang']), takes.flat(r['text'], r['lang'])), 3), melody=hear.melody(x))
        if not os.path.exists(raw(r)): sf.write(raw(r), x, 24000)
        if n % 10 == 0 or n == len(new): print(f'{n} of {len(new)} listened', flush=True)
    if own.get('on', True) and T:      # one tone for the whole voice, so that later lines fit to the earlier ones
        g = own.get('tone') or P.get('tone') or finish.tone([sf.read(raw(r), dtype='float32')[0] for r in T]).round(1).tolist(); P['tone'] = g
        for r in new:
            try: x = finish.finish([sf.read(raw(r), dtype='float32')[0]], own.get('lively', 1.) * QUIET.get(r['feeling'], 1.), g)[0]
            except Exception as e: print('Without finishing step:', r['file'], type(e).__name__, e, flush=True); continue
            sf.write(f"{OUT}/{r['file']}", x, 24000); r['finished'] = own.get('lively', 1.)
    for l in {r['lang'] for r in T}:
        A = [r for r in T if r['lang'] == l]; m = statistics.median(r['pace'] for r in A)
        for r in A: r['score'] = score(r, m)
    s = [r['score'] for r in T]; P['weak'] = round(statistics.median(s) - .3, 3) if s else 0; tmp = f'{OUT}/list.tmp'
    with open(tmp, 'w', encoding='utf-8') as f: json.dump(P, f, ensure_ascii=False, indent=1)
    os.replace(tmp, f'{OUT}/list.json')
if __name__ == '__main__': main()
