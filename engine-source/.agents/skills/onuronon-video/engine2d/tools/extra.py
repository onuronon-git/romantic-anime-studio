#!/usr/bin/env python3
"""People for the background, drawn by code in seconds, without any picture model.

  extra.py NAME --hair short|updo [--color "#3a2a1e"] [--skin "#eec39a"] [--woman] [clothes options after --: suit|dress ...]
  extra.py clerk --hair short --color "#5b4632" -- suit --color "#4b4a44" --tie "#3c4c3a"
  extra.py lady  --hair updo --woman --color "#4a2d1c" -- dress --color "#5d3140" --vest "#c9a86a"

The face is the pattern character's line drawing with another skull line, jaw, hair, skin and brow. Good for passers-by, an audience, a waiter with one line.
A leading part needs a face of its own: person.py."""
import sys, json, pathlib, argparse, subprocess
import numpy as np, cv2
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); import build_character as B, back_view as BV
HERE = pathlib.Path(__file__).resolve().parent; CH = HERE.parent / 'characters'; VIEWS = ('front', 'three_quarter', 'profile'); H = B.H
KEEP = {'front': [(250, 640), (182, 650), (188, 720), (235, 792), (262, 792), (278, 880), (312, 945), (312, 1100), (235, 1190), (330, 1290), (533, 1368), (740, 1290), (835, 1190), (758, 1100), (758, 945), (798, 880), (812, 792), (837, 792), (888, 720), (896, 655), (850, 630), (830, 500), (800, 300), (533, 230), (270, 300), (240, 500)],
        'three_quarter': [(275, 625), (262, 690), (300, 775), (385, 795), (388, 850), (345, 960), (330, 1080), (200, 1183), (330, 1270), (480, 1330), (607, 1362), (730, 1330), (804, 1217), (757, 1170), (757, 1078), (852, 1056), (908, 960), (930, 840), (958, 650), (962, 520), (948, 420), (925, 300), (780, 225), (560, 240), (470, 400), (410, 560), (330, 600)],
        'profile': [(428, 640), (430, 720), (440, 790), (345, 880), (300, 1000), (258, 1100), (195, 1202), (420, 1292), (560, 1342), (710, 1356), (705, 1280), (766, 1092), (782, 1072), (926, 1080), (1022, 1026), (1045, 900), (1060, 800), (1135, 750), (1042, 570), (1024, 490), (1006, 400), (985, 300), (900, 220), (700, 240), (560, 560)]}
HAIR = {'short': {'front': [(232, 640), (212, 540), (215, 400), (262, 240), (370, 130), (533, 95), (700, 130), (805, 240), (852, 400), (855, 540), (835, 640), (815, 640), (803, 540), (786, 440), (740, 350), (640, 300), (533, 292), (430, 304), (330, 350), (282, 440), (264, 540), (252, 640)],
                  'three_quarter': [(330, 985), (235, 900), (165, 760), (130, 600), (130, 430), (185, 260), (310, 140), (480, 90), (660, 80), (820, 115), (930, 205), (968, 330), (960, 430), (942, 440), (920, 350), (855, 298), (760, 288), (640, 300), (545, 350), (490, 440), (458, 540), (440, 640), (425, 700), (395, 690), (385, 610), (330, 590), (285, 625), (262, 700), (300, 800), (345, 830), (350, 900)],
                  'profile': [(330, 960), (225, 880), (150, 740), (110, 580), (115, 420), (170, 260), (290, 145), (460, 90), (650, 80), (830, 110), (950, 190), (1005, 290), (1008, 360), (985, 370), (930, 330), (850, 330), (780, 380), (730, 460), (700, 560), (685, 680), (650, 700), (620, 650), (590, 600), (500, 588), (440, 615), (420, 700), (440, 800), (430, 880), (400, 960)]},
        'updo': {'front': [(236, 690), (205, 600), (182, 480), (195, 330), (268, 190), (390, 100), (533, 66), (676, 100), (798, 190), (871, 330), (884, 480), (861, 600), (830, 690), (816, 640), (802, 540), (772, 440), (700, 345), (610, 296), (533, 282), (456, 296), (366, 345), (294, 440), (264, 540), (250, 640)],
                 'three_quarter': [(330, 905), (225, 830), (150, 700), (110, 560), (112, 400), (175, 230), (310, 110), (480, 60), (680, 50), (850, 90), (965, 190), (1000, 330), (975, 450), (944, 450), (922, 350), (850, 288), (740, 272), (620, 288), (525, 345), (462, 450), (430, 560), (408, 650), (360, 640), (300, 645), (285, 700), (300, 790), (345, 850)],
                 'profile': [(400, 905), (270, 830), (170, 700), (100, 560), (90, 400), (150, 230), (280, 110), (460, 50), (660, 45), (850, 80), (980, 170), (1045, 290), (1032, 400), (1000, 410), (955, 340), (860, 318), (775, 370), (710, 470), (662, 580), (600, 650), (500, 635), (440, 660), (430, 740), (452, 830), (440, 890)]}}
BUN = {'front': (533, 100), 'three_quarter': (317, 100), 'profile': (190, 105)}


def shape(P, sh): return cv2.fillPoly(np.zeros(sh, np.uint8), [np.round(B.spline(list(P) + [P[0]], 14)[:-1]).astype(np.int32)], 1) > 0


def face(v, o):
    """One new drawing on a plain ground, 1376 px high."""
    im = cv2.imread(str(HERE.parent / 'pattern/art/raw' / f'head_{v}.png'), -1); V = json.loads((HERE.parent / 'pattern/character.json').read_text('utf8'))['head']; lm = V['views'][v]['lm']; col = V['colors']; h, w = im.shape[:2]; pad = 60; bgr = cv2.copyMakeBorder(im, 0, 0, pad, pad, cv2.BORDER_CONSTANT)[..., :3].astype(np.float32); sh = (h, w + 2 * pad); mv = lambda P: [(x + pad, y) for x, y in P]
    keep = cv2.fillPoly(np.zeros(sh, np.uint8), [np.array(mv(KEEP[v]), np.int32)], 1) > 0; a = cv2.copyMakeBorder(im[..., 3], 0, 0, pad, pad, cv2.BORDER_CONSTANT) > 128; keep = keep & (a | (np.mgrid[:h, :sh[1]][0] < 520) | (np.mgrid[:h, :sh[1]][1] < 760 + pad)) if v == 'profile' else keep; keep = cv2.GaussianBlur(keep.astype(np.float32), (0, 0), 9) > .5; hair = shape(mv(HAIR[o.hair][v]), sh); skin0 = BV.bgrof(col['skin'])
    # the pattern's own hair inside the kept part becomes skin; thin ink lines, brows and the ear stay
    dark = cv2.morphologyEx(((bgr.mean(-1) < 105) | ~a).astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(2, (19, 19))); n, L, st, _ = cv2.connectedComponentsWithStats(dark); big = np.isin(L, [i for i in range(1, n) if st[i, 4] > 9000]); big = cv2.dilate(big.astype(np.uint8), np.ones((13, 13))) > 0
    e = lm['earL']; brow = np.zeros(sh, bool); brow[455:640, int(min(lm['eyeL'][0], lm['eyeR'][0])) - 130 + pad:int(max(lm['eyeL'][0], lm['eyeR'][0])) + 130 + pad] = True; jaw = (np.mgrid[:h, :sh[1]][0] > 850) & (np.mgrid[:h, :sh[1]][1] > pad + (300 if v == 'front' else 392)) & (np.mgrid[:h, :sh[1]][1] < pad + (766 if v == 'front' else 2000)); bgr[big & keep & ~brow & ~(jaw & (v != 'profile'))] = skin0
    if v != 'front': q = keep & (np.mgrid[:h, :sh[1]][0] > 800) & (np.mgrid[:h, :sh[1]][1] < (560 if v == 'profile' else 384) + pad) & (bgr.mean(-1) < 150); bgr[q] = skin0
    hm = B.mask(HERE.parent / 'pattern/art/raw', im.shape[:2], V['views'][v]['headMask'], 1) > 127; hm = cv2.copyMakeBorder(hm.astype(np.uint8), 0, 0, pad, pad, cv2.BORDER_CONSTANT) > 0; bgr[keep & ~cv2.dilate(hm.astype(np.uint8), np.ones((9, 9))).astype(bool) & (np.mgrid[:h, :sh[1]][0] > 860)] = skin0      # a plain neck: rig draws its shade, and red hair cannot be mistaken for it
    # skin and brows
    s1 = BV.bgrof(o.skin); m = keep & (bgr.mean(-1) > 95) & (bgr[..., 2] - bgr[..., 0] > 25); bgr[m] = np.clip(bgr[m] * (s1 / skin0), 0, 255); br = np.zeros(sh, bool); br[470:545] = True; hc = BV.bgrof(o.color); m = br & brow & (bgr.mean(-1) < 95) & ~hair; bgr[m] = bgr[m] * .35 + hc * .5
    yy, xx = np.mgrid[:h, :sh[1]].astype(np.float32); Mx, My = xx.copy(), yy.copy()
    if o.woman:      # finer jaw and nose, larger eyes, coloured lips, thinner brows
        c = lm['mouthC'][0] + pad if v == 'front' else (330 if v == 'three_quarter' else 480) + pad; k = np.clip((yy - 740) / 260, 0, 1); k = k * k * (3 - 2 * k) * np.clip((1210 - yy) / 90, 0, 1); Mx = c + (xx - c) * (1 + (.085 if v == 'front' else .05) * k); My = yy + 16 * k * np.clip((1120 - yy) / 90, 0, 1)
        if v != 'front': q = np.exp(-((xx - lm['noseTip'][0] - pad) / 70) ** 2 - ((yy - 730) / 70) ** 2); Mx += q * 20; My += q * 10
        for n_ in ('eyeL', 'eyeR'):
            if v == 'profile' and n_ == 'eyeR': continue
            x0, y0 = lm[n_][0] + pad, lm[n_][1]; q = np.exp(-(((xx - x0) / 105) ** 2 + ((yy - y0) / 62) ** 2) ** 2); Mx += (x0 - xx) * .10 * q; My += (y0 - yy) * .20 * q
        yb = np.where(bgr.mean(-1) < 95, yy, 0); band = brow & (yy > 505) & (yy < 545) & (bgr.mean(-1) < 110); bgr[cv2.dilate(band.astype(np.uint8), np.ones((3, 3))) > 0] = s1 * .97
        ml, mr, mc = lm['mouthL'][0] + pad, lm['mouthR'][0] + pad, lm['mouthC'][1]; q = np.exp(-(((xx - (ml + mr) / 2) / ((mr - ml) * .56)) ** 4) - ((yy - mc - 4) / 27) ** 4) * (bgr.mean(-1) > 100); bgr = bgr * (1 - .5 * q[..., None]) + np.array((92, 84, 178), np.float32) * .5 * q[..., None]
    if o.woman: bgr = cv2.remap(bgr, Mx.astype(np.float32), My.astype(np.float32), cv2.INTER_LINEAR); keep = cv2.remap(keep.astype(np.uint8), Mx.astype(np.float32), My.astype(np.float32), cv2.INTER_NEAREST) > 0
    # the new hair
    Q = type('Q', (), {})(); Q.base = hc; Q.dark = hc * .62; Q.light = np.minimum(255, hc * 1.35 + 14); Q.ink = np.minimum(hc * .25, 26.); Q.rough = .12; solid = keep | hair; solid[:900] = cv2.morphologyEx(solid.astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(2, (61, 61)))[:900] > 0; bgr[solid & ~keep] = s1 * .82; keep = solid & ~hair | keep; out = np.where(keep[..., None], bgr, s1); lobe = lm['lobeL'][1]
    # calm shade on the forehead under the hair
    f = BV.soft(cv2.warpAffine(hair.astype(np.float32), np.float32([[1, 0, 0], [0, 1, 22]]), sh[::-1]), 4) * keep; out = out * (1 - .16 * f[..., None])
    out = BV.comb(out, hair, Q, ((533 if v == 'front' else 440 if v == 'three_quarter' else 330) + pad, 130), 5 + VIEWS.index(v), lobe); line = lambda m, w: cv2.GaussianBlur((BV.outline(m, 0, w) * 255).astype(np.uint8), (0, 0), .9).astype(np.float32)[..., None] / 255
    if o.hair == 'updo':
        cx, cy = BUN[v]; bun = shape([(cx + pad + 138 * np.cos(t) * (1 + .03 * np.cos(5 * t)), cy + 86 * np.sin(t)) for t in np.linspace(0, 2 * np.pi, 13)[:-1]], sh); b = np.zeros_like(out) + hc; b = BV.comb(b, bun, Q, (cx + pad, cy - 60), 9, lobe); l = line(bun, 7); b = b * (1 - l) + Q.ink * l; bb = cv2.dilate((bun).astype(np.uint8), np.ones((7, 7))) > 0; put = bb & ~hair if v == 'front' else bb; out = np.where(put[..., None], b, out); solid |= bb; hair = hair | bun
    l = line(hair, 6) * BV.soft(solid, 1)[..., None]; out = out * (1 - l) + Q.ink * l; l = line(solid, 8); out = out * (1 - l) + np.array((8, 11, 23)) * l; al = np.clip(BV.soft(cv2.dilate(solid.astype(np.uint8), np.ones((5, 5))), 1), 0, 1)[..., None]; out = out * al + 210 * (1 - al)
    return np.clip(cv2.copyMakeBorder(out.astype(np.float32), 40, 0, 0, 0, cv2.BORDER_CONSTANT, value=(210, 210, 210)), 0, 255).astype(np.uint8)


def call(c, d, o):
    for v in VIEWS: cv2.imwrite(str(d / 'drawings' / f'head_{v}.png'), face(v, o))
    r = subprocess.run([str(q) for q in c], capture_output=True, text=True, encoding='utf8')
    if r.returncode: sys.exit((r.stderr or r.stdout)[-1500:])


def pin_bun(s, d):
    """The knot of hair becomes a point of its own, so it moves along in a turn instead of fading from one place to another."""
    def box(m): y, x = np.where(m); return x.min(), y.min(), x.max()
    for v in VIEWS:
        a, b = cv2.imread(str(d / 'drawings' / f'head_{v}.png')).astype(int), cv2.imread(str(d / 'art' / 'raw' / f'head_{v}.png'), -1)[..., 3]; x0, y0, x1 = box((np.abs(a - 210).max(-1) > 24)[:900]); u0, w0, u1 = box(b[:860] > 128); k = (u1 - u0) / (x1 - x0)
        s['head']['views'][v]['lm']['bun'] = [round(u0 + (BUN[v][0] + 60 - x0) * k), round(w0 + (BUN[v][1] + 40 - y0) * k)]
    for v, q in {'back_quarter': 'three_quarter', 'back': 'front'}.items():
        if v in s['head']['views']: s['head']['views'][v]['lm']['bun'] = s['head']['views'][q]['lm']['bun']


def main():
    av = sys.argv[1:]; i = av.index('--') if '--' in av else len(av); p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('name'); p.add_argument('--hair', choices=[*HAIR], default='short'); p.add_argument('--color', default='#4b3525'); p.add_argument('--skin', default='#efc49b'); p.add_argument('--woman', action='store_true'); p.add_argument('--hat'); o = p.parse_args(av[:i])
    d = CH / o.name; (d / 'drawings').mkdir(parents=True, exist_ok=True); (d / 'person.json').write_text(json.dumps({'title': o.name, 'extra': True, 'heightCm': 172}), 'utf8')
    # rig twice: with the real hair for the colours, then with ash brown hair, which is never mistaken for skin, for the outlines
    call([sys.executable, HERE / 'person.py', 'rig', o.name], d, o); raw = d / 'art' / 'raw'; real = {v: (raw / f'head_{v}.png').read_bytes() for v in VIEWS}; cols = json.loads((d / 'character.json').read_text('utf8'))['head']['colors']
    call([sys.executable, HERE / 'person.py', 'rig', o.name], d, argparse.Namespace(**{**vars(o), 'color': '#5b4a3a'})); f = d / 'character.json'; s = json.loads(f.read_text('utf8')); s['head']['colors'] = cols; f.write_text(json.dumps(s, indent=1, ensure_ascii=False), 'utf8'); [(raw / f'head_{v}.png').write_bytes(q) for v, q in real.items()]
    for v in VIEWS: cv2.imwrite(str(d / 'drawings' / f'head_{v}.png'), face(v, o))
    for c in ([sys.executable, HERE / 'clothes.py', o.name, *(av[i + 1:] or (['dress', '--color', '#5d3140'] if o.woman else ['suit']))],):
        r = subprocess.run([str(q) for q in c], capture_output=True, text=True, encoding='utf8')
        if r.returncode: sys.exit((r.stderr or r.stdout)[-1500:])
    f = d / 'character.json'; s = json.loads(f.read_text('utf8')); s['extra'] = True
    if o.hair == 'updo': pin_bun(s, d)
    if o.hat: s['hat'] = o.hat
    f.write_text(json.dumps(s, indent=1, ensure_ascii=False), 'utf8'); (d / 'credits.md').write_text('Drawn by code: tools/extra.py. No photo, no picture model.\n', 'utf8'); print(f'{o.name}: ready')


if __name__ == '__main__': main()
