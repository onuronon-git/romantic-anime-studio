#!/usr/bin/env python3
"""capabilities.py [--check]   writes what this engine can do, read from the engine itself, never from memory.
  docs/CAPABILITIES.md   the full list
  ../SKILL.md            the short block between <!-- engine2d:start --> and <!-- engine2d:end -->, and the table of all engines
                         between <!-- engines:start --> and <!-- engines:end -->
  ../references/engine-capabilities.md   every public function of every other engine in assets/, read from its own file
--check only says whether both are up to date (exit 1 when not). film.py and learn.py test run this check, so a new action, object, place,
garment or character cannot stay unknown to the skill."""
import json, re, subprocess, sys, pathlib
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; START, END = '<!-- engine2d:start -->', '<!-- engine2d:end -->'
JS = r"""
const fs=require('fs'),path=require('path'),vm=require('vm'),R=process.argv[1];
class P2{moveTo(){}lineTo(){}closePath(){}addPath(){}arc(){}ellipse(){}}
const w={console,Math,Path2D:P2,document:{createElement:()=>({getContext:()=>({})})},performance:{now:()=>0}};w.window=w;w.self=w;vm.createContext(w);
for(const f of ['core/math.js','core/ink.js','core/hand.js','core/head.js','core/character.js','core/stage.js','core/light.js','core/props.js','core/wear.js','core/motion.js','vendor/cannon.js','core/physics.js','core/gait.js','core/beasts.js','core/crowd.js','core/maths.js','core/scene.js','core/closeup.js','core/film.js','vendor/nature_fx.js','core/sets.js','core/cinema.js','core/places.js']){try{vm.runInContext(fs.readFileSync(path.join(R,f),'utf8'),w,{filename:f})}catch(e){console.error(f+': '+e.message)}}
const E=w.Engine2D,k=o=>Object.keys(o||{});
console.log(JSON.stringify({actions:k(E.ACTIONS),gestures:k(E.GESTURES).filter(g=>g!=='rest'),feelings:k(E.EXPRESSIONS),objects:Object.fromEntries(k(E.PROPS).map(n=>[n,E.PROPS[n].kind||'round'])),furniture:k(E.FURNITURE),places:k(E.SETS),lights:k(E.LIGHTS),hats:k(E.HATS),sizes:E.SHOT_SIZES,solids:k(E.THINGS),looks:k(E.THINGLOOK),beasts:k(E.beastGait),cinema:k(E.places).filter(n=>['street','meadow','sky','ridge','globe','starry','galaxy','rain','flock','bolt','fountain','house','tower','treeAt','stall','cart'].includes(n))}));
"""


def facts():
    r = subprocess.run(['node', '-e', JS, str(ROOT)], capture_output=True, text=True, encoding='utf8')
    if r.returncode or not r.stdout.strip(): raise SystemExit('capabilities.py cannot read the engine: ' + r.stderr[-400:])
    if r.stderr.strip(): print('note:', r.stderr.strip()[:300], file=sys.stderr)
    F = json.loads(r.stdout); C = {p.parent.name: json.loads(p.read_text(encoding='utf8')) for p in sorted((ROOT / 'characters').glob('*/character.json'))}; F['characters'] = [n for n, q in C.items() if not q.get('extra')]; F['extras'] = [n for n, q in C.items() if q.get('extra')]; F['back'] = [n for n, q in C.items() if 'back' in q['head']['views']]
    s = (HERE / 'clothes.py').read_text(encoding='utf8'); m = re.search(r'^GARMENTS\s*=\s*\{(.*?)\}', s, re.S | re.M); F['clothes'] = re.findall(r"'([\w-]+)'\s*:", m.group(1)) if m else []
    if "'doublet'" in s and 'doublet' not in F['clothes']: F['clothes'].append('doublet')      # drawn from pattern/, not in GARMENTS
    L = json.loads((ROOT / 'learning/lessons.json').read_text(encoding='utf8')); F['lessons'] = len(L if isinstance(L, list) else L.get('lessons', L))
    return F


def pages(F):
    c = ', '.join; kinds = {}
    for n, k in F['objects'].items(): kinds.setdefault(k, []).append(n)
    full = f"""# What engine2d can do

Written by `tools/capabilities.py` from the engine itself. Do not edit by hand; run it after every change in the engine.

| Part | Available now |
|---|---|
| Actions in `do` | {c(F['actions'])} |
| Gestures | {c(F['gestures'])} |
| Feelings | {c(F['feelings'])} |
| Objects a hand can hold | {'; '.join(f'{k}: {c(v)}' for k, v in kinds.items())} |
| Furniture | {c(F['furniture'])} |
| Places drawn by code | {c(F['places'])}, each by day, golden hour, dusk, night and in clear, windy, rain, storm, snow |
| Shot sizes | {c(F['sizes'])}, or cm of picture height; `angle` looks down on a table |
| Lights for a picture background | {c(F['lights'])} |
| Characters | {c(F['characters'])} (more with `person.py`) |
| People for the background | {c(F['extras'])} (more with `extra.py`, about two minutes each) |
| Can be seen from every side, also from behind | {c(F['back'])}; new characters automatically |
| Clothes by code | {c(F['clothes'])} |
| Hats, `"hat"` of an actor | {c(F['hats'])}; each in any colour |
| Ages, coats, glasses | `"age"` 2 to 110, `"height"` 80 to 215, `"coat"` lab, long, travel, rain, `"glasses"` round, gold, horn, half, pincenez, monocle, sun |
| Camera round the people, `"space"` | shots with `round`, `high`, `mm`, `over`; place room, street, meadow, stage |
| Crowds, `"crowd"` | 0 to 120 people who walk, stand, talk or watch, with other clothes colours and hats; same scene, same crowd; they step aside for each other, for actors and furniture, talk, look and greet |
| Physics | people and animals with weight who avoid each other, bump, stagger, fall and get up; loose things that fly, bounce, roll and tip: {c(F['solids'])} |
| Animals by code | {c(F['beasts'])} (walk, trot, gallop, rear), pigeons, butterflies, flocks of birds |
| Film with a moving camera, `new_film.py --cinema` | true 3D camera: flight, crane, handheld, chase, bird's-eye, roll, slow motion, focus and aperture, dissolves; pieces: {c(F['cinema'])}. See [CINEMA.md](CINEMA.md) |
| Lessons with an automatic check | {F['lessons']} |

How to write them: [SCENES.md](SCENES.md).
"""
    short = f"""{START}
**`engine2d` can do now:** actions {c(F['actions'])}; hold {c(F['objects'])}; places {c(F['places'])}, any weather and hour; shots {c(F['sizes'])}, table from above; people {c(F['characters'] + F['extras'])}, any age and height; clothes {c(F['clothes'])}, coats, glasses; hats {c(F['hats'])}; crowds up to 120; physics (bumps, falls, loose {c(F['solids'])}); animals {c(F['beasts'])}, birds; flying camera (`--cinema`) over {c(F['cinema'])}. More: `engine2d/docs/CAPABILITIES.md`.
{END}"""
    return full, short


# What each engine is for stands in studio/engines.json. An engine file in assets/ that no entry names is listed as "not described yet", so nobody can overlook it.
RETIRED = ()      # file names of engines that new films should not use


def engines():
    p = ROOT.parent / 'studio/engines.json'
    return json.loads(p.read_text(encoding='utf8')) if p.exists() else {}


def functions(p):
    s = p.read_text(encoding='utf8', errors='replace')
    if p.suffix == '.py': return [m for m in re.findall(r'^(?:def|class) (\w+)', s, re.M) if not m.startswith('_')]
    out = []
    for m in re.finditer(r'(?:(?:global|window|root)\.Onuronon\w+|C2D\.(?:Nature|Mesh))\s*=\s*\{(.*?)\n\s{0,2}\};?', s, re.S):
        for line in m.group(1).split('\n'):
            q = re.match(r'\s*(?:async\s+)?([A-Za-z_]\w*)\s*(?:,|:|\(|$)', re.sub(r'//.*', '', line))
            if q and q.group(1) not in out + ['version', 'return', 'if', 'const', 'for']: out.append(q.group(1))
    return out


def others():
    A = ROOT.parent / 'assets'; E = [p for p in sorted([*A.glob('onuronon_*.js'), *A.glob('onuronon_*.py')])] if A.exists() else []
    if not E: return None, None
    G = engines(); owner = {pathlib.Path(f).name: (k, g['name']) for k, g in G.items() for f in g['files']}
    lost = [p.name for p in E if p.name not in owner and p.name not in RETIRED]
    rows = [f"| `{k}` | {g['name']}: {g['use']} | {g['not']} | {('`' + g['example'] + '`') if g.get('example') else '`' + g['start'] + '`' if g.get('start') else ''} | {g['read']} |" for k, g in G.items()]
    table = '\n'.join(['<!-- engines:start -->', '| Engine | Use it for | Not for | Start from | Read |', '|---|---|---|---|---|', *rows, *[f'| `assets/{n}` | not described yet: add it to `studio/engines.json` | | | |' for n in lost], '', 'Written from `studio/engines.json`.' + (' Only for finished films: ' + ', '.join(n[9:-3] for n in RETIRED) + '.' if RETIRED else ''), '<!-- engines:end -->'])
    say = lambda n: f"{owner[n][1]} (`{owner[n][0]}`)" if n in owner else 'Retired, finished films only' if n in RETIRED else 'Not described yet'
    doc = '# Public functions of every engine\n\nRead from the files by `engine2d/tools/capabilities.py`. Do not edit by hand. Quicker: `studio.py api ENGINE [WORD]`. For `engine2d` see `engine2d/docs/CAPABILITIES.md`.\n' + ''.join(f"\n## {p.name}\n{say(p.name)}. {', '.join('`%s`' % f for f in functions(p)) or 'No public list found, open the file.'}\n" for p in E)
    return table, doc


def main(check=False):
    full, short = pages(facts()); doc, skill = ROOT / 'docs/CAPABILITIES.md', ROOT.parent / 'SKILL.md'; old = []
    if not doc.exists() or doc.read_text(encoding='utf8') != full:
        old.append('docs/CAPABILITIES.md')
        if not check: doc.write_text(full, encoding='utf8', newline='\n')
    if skill.exists():
        raw = skill.read_bytes().decode('utf8'); nl = '\r\n' if '\r\n' in raw else '\n'; s = raw.replace('\r\n', '\n'); i, j = s.find(START), s.find(END)
        if i < 0 or j < i: old.append('SKILL.md (the engine2d block is missing)')
        new = s[:i] + short + s[j + len(END):] if 0 <= i < j else s; table, doc = others()
        if table:
            i, j, e = new.find('<!-- engines:start -->'), new.find('<!-- engines:end -->'), len('<!-- engines:end -->')
            if i < 0 or j < i: old.append('SKILL.md (the table of engines is missing)')
            else: new = new[:i] + table + new[j + e:]
            ref = ROOT.parent / 'references/engine-capabilities.md'
            if not ref.exists() or ref.read_text(encoding='utf8') != doc:
                old.append('references/engine-capabilities.md')
                if not check: ref.write_text(doc, encoding='utf8', newline='\n')
        if new != s:
            old.append('SKILL.md')
            if not check: skill.write_bytes(new.replace('\n', nl).encode('utf8'))
    return old


if __name__ == '__main__':
    chk = '--check' in sys.argv; old = main(chk)
    print('up to date' if not old else ('OUT OF DATE, run tools/capabilities.py: ' if chk else 'written: ') + ', '.join(old)); sys.exit(1 if chk and old else 0)
