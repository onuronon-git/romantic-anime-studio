#!/usr/bin/env python3
"""new_film.py PROJECT_FOLDER --people clerk,lady --place room --time night --weather storm   (or --background room.jpg for a picture)
Makes a film folder that runs at once: index.html, scene.json, the engine and the chosen characters.
Run it again on the same folder to bring the engine and characters up to date; scene.json, index.html and assets are never overwritten."""
import argparse, json, pathlib, re, shutil
ENG = pathlib.Path(__file__).resolve().parent.parent


def main():
    a = argparse.ArgumentParser(); a.add_argument('folder'); a.add_argument('--people', default='', help='any folders of characters/, the first one leads'); a.add_argument('--crowd', default='', help='people for the background, for example clerk,lady,worker,maid'); a.add_argument('--background'); a.add_argument('--place', choices=['room', 'street', 'country', 'sea']); a.add_argument('--time', default='day'); a.add_argument('--weather', default='clear'); a.add_argument('--cinema', action='store_true', help='film.js with a camera that moves through the place, animals and collisions; starts as the one minute example'); a = a.parse_args(); given = a.people; a.people = a.people or 'clerk,lady'; P = pathlib.Path(a.folder); (P / 'assets').mkdir(parents=True, exist_ok=True)
    put = lambda s, d: (d.parent.mkdir(parents=True, exist_ok=True), shutil.copyfile(s, d))
    if a.cinema or (P / 'film.js').exists():
        for f in (ENG / 'template' / 'cinema').iterdir():
            if not (P / f.name).exists(): put(f, P / f.name)
        F = (P / 'film.js').read_text(encoding='utf-8')
        if given: F = re.sub(r"const LEAD = '[^']*'", f"const LEAD = '{given.split(',')[0]}'", F); (P / 'film.js').write_text(F, encoding='utf-8')
        a.people = ','.join(dict.fromkeys(re.findall(r"const LEAD = '([^']+)'", F) + re.findall(r"'([\w-]+)'", re.search(r'people: \[(.*?)\](?=,)', F).group(1)) + a.people.split(',') * bool(given)))
    cinema = a.cinema or (P / 'film.js').exists(); fresh = not cinema and not (P / 'scene.json').exists()
    for f, src in (('index.html', 'index.html'), ('scene.json', 'scene.json' if a.background else 'scene_drawn.json')):
        if not cinema and not (P / f).exists(): put(ENG / 'template' / src, P / f)
    if fresh and a.background:
        S = json.loads((P / 'scene.json').read_text(encoding='utf-8'))
        for q, n in zip(S['actors'].values(), a.people.split(',')): q['character'] = n
        (P / 'scene.json').write_text(json.dumps(S, indent=1, ensure_ascii=False), encoding='utf-8')
    if fresh and not a.background:
        who = a.people.split(','); S = json.loads((P / 'scene.json').read_text(encoding='utf-8')); S['set'].update(draw=a.place or 'room', time=a.time, weather=a.weather); S['set'].pop('strikes', None)
        if len(who) == 1: S['actors'] = {who[0]: {**next(iter(S['actors'].values())), 'character': who[0]}}; S['shots'] = 'auto'; S['auto'] = True
        else:      # two people talk and one hands something over: change the words and times, the engine plays the rest
            S = {'set': S['set'], 'duration': 'auto', 'auto': True, 'shots': 'auto', 'style': S.get('style', {}),
                 'things': {'table': {'is': 'table', 'at': [-125, 0], 'height': 74, 'r': 26}, 'apple': {'is': 'apple', 'at': [-112, 78.2, 6], 'r': 4.2}},
                 'actors': {who[0]: {'character': who[0], 'at': [-55, 15], 'yaw': 58, 'do': [[0.4, 'pick', 'apple'], ['end 1', 'give', who[1], 'apple']]}, who[1]: {'character': who[1], 'at': [60, 20], 'yaw': -58, 'do': []}},
                 'voice': [{'who': who[0], 'at': 3.5, 'duration': 3.5, 'text': 'Without a sound yet: write "audio": "assets/line1.wav" here instead of the duration.'}, {'who': who[1], 'at': 'after+3.6', 'duration': 5, 'text': 'The mouth, the hands, the nods and the pictures follow the sound.'}]}
        S['duration'] = 'auto'; (P / 'scene.json').write_text(json.dumps(S, indent=1, ensure_ascii=False), encoding='utf-8')
    put(ENG / 'vendor' / 'cannon.js', P / 'engine2d' / 'vendor' / 'cannon.js'); put(ENG / 'vendor' / 'cannon.LICENSE', P / 'engine2d' / 'vendor' / 'cannon.LICENSE')
    put(ENG / 'vendor' / 'nature_fx.js', P / 'engine2d' / 'vendor' / 'nature_fx.js')
    for f in ('pixi.min.js', 'gsap.min.js'): put(ENG / 'vendor' / f, P / f)
    for f in (ENG / 'core').glob('*.js'): put(f, P / 'engine2d' / 'core' / f.name)
    if (ENG / 'learning' / 'learned_params.json').exists(): put(ENG / 'learning' / 'learned_params.json', P / 'engine2d' / 'learning' / 'learned_params.json')
    crowd = [n for n in a.crowd.split(',') if n]
    if fresh and crowd: S = json.loads((P / 'scene.json').read_text(encoding='utf-8')); S['crowd'] = {'n': 12, 'people': crowd, 'area': [-420, 420, -260, -90], 'walk': .5, 'hats': .4}; (P / 'scene.json').write_text(json.dumps(S, indent=1, ensure_ascii=False), encoding='utf-8')
    try: S = json.loads((P / 'scene.json').read_text(encoding='utf-8')); named = [q.get('character') for q in S.get('actors', {}).values()] + [n for c in ([S.get('crowd')] if isinstance(S.get('crowd'), dict) else S.get('crowd') or []) for n in c.get('people', [])]      # everybody the scene names comes along
    except (ValueError, AttributeError, FileNotFoundError): named = []
    for n in dict.fromkeys([*([] if named and not fresh else a.people.split(',')), *crowd, *filter(None, named)]):
        c = ENG / 'characters' / n
        if not (c / 'character.json').exists(): raise SystemExit(f'There is no character "{n}". Known: ' + ', '.join(sorted(q.parent.name for q in (ENG / 'characters').glob('*/character.json'))))
        put(c / 'character.json', P / 'engine2d' / 'characters' / n / 'character.json')
        for f in (c / 'art').glob('*.png'): put(f, P / 'engine2d' / 'characters' / n / 'art' / f.name)
    if a.background: put(a.background, P / 'assets' / ('background' + pathlib.Path(a.background).suffix))
    if cinema: print('ready:', P, '| next: edit film.js (docs/CINEMA.md), then node tools/cinema_check.js', P, 'OUT'); return
    print('ready:', P, '| next: edit scene.json, then python tools/film.py', P, '--pictures')


if __name__ == '__main__': main()
