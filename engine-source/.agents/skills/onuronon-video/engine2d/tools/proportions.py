#!/usr/bin/env python3
"""Body ratios and natural size.

  proportions.py NAME            measure a character against the ranges for its kind
  proportions.py NAME --json     the same as numbers

character.json: "kind" (human if left out) and "heightCm". A creature that is not in KINDS needs its own ranges in
"ratios": {"headHeight": [low, high], ...}, taken from a reference photo or an anatomy source. The same field can widen a range
on purpose, for example for a caricature or a child."""
import sys, json, pathlib
import numpy as np

CH = pathlib.Path(__file__).resolve().parent.parent / 'characters'
# natural height of the whole creature in cm, standing on the floor
KINDS = {'human': (145, 205), 'child': (85, 150), 'horse': (190, 250), 'dog': (25, 100), 'cat': (25, 45), 'cow': (145, 190), 'elephant': (250, 400), 'lion': (100, 135), 'mouse': (3, 7), 'crow': (25, 45)}
# share of the standing height. Lengths follow the usual body segment tables (Drillis and Contini, Winter), widened a little for drawn characters
HUMAN = {'faceHeight': (.062, .080, 'bridge of the nose to chin'), 'faceWidth': (.070, .098, 'ear to ear, seen from the front'), 'neckShown': (-.006, .016, 'chin above the neck joint, looking ahead'), 'neckWidth': (.056, .082, 'neck, seen from the front'),
         'neckToJaw': (.70, 1.0, 'neck width against the jaw at mouth height: a neck as wide as the jaw looks like a post'), 'neckToFace': (.60, .97, 'neck width against the distance between the ears'), 'shoulders': (.17, .25, 'shoulder joint to shoulder joint'), 'shoulderHeight': (.72, .84, 'shoulder joint above the floor'), 'upperArm': (.155, .20, 'shoulder to elbow'), 'foreArm': (.13, .165, 'elbow to wrist'),
         'hand': (.095, .12, 'wrist to fingertip'), 'fingertip': (.33, .42, 'fingertip above the floor, arm hanging'), 'thigh': (.225, .27, 'hip to knee'), 'shin': (.22, .265, 'knee to ankle'), 'foot': (.12, .165, 'heel to toe'), 'standing': (.97, 1.06, 'top of the hair above the floor against heightCm'), 'legs': (.98, 1.07, 'leg length against hip height')}
HAND = 18.5         # length of the drawn hand in core/hand.js, in cm


def measure(s):
    """Reads the finished character: drawings for the head, skeleton for the body."""
    H, K, h = s['heightCm'], s['skeleton'], s['head']; px = h['pxPerCm'] * H; f = h['views']['front']; lm = f['lm']; out = {}
    chin = lambda v: max(p[1] for p in v['jaw']) if v.get('jaw') else v['lm']['chin'][1]
    mid = np.mean([lm['eyeL'], lm['eyeR']], 0); out['faceHeight'] = float(np.hypot(lm['chin'][0] - lm['bridge'][0], chin(f) - lm['bridge'][1])) / px
    if 'earR' in lm: out['faceWidth'] = float(np.hypot(*np.subtract(lm['earR'], lm['earL']))) / px
    out['neckShown'] = max((v['anchor'][1] - chin(v)) for v in h['views'].values()) / px
    out['neckWidth'] = (f['neckEdge'][1] - f['neckEdge'][0]) / px
    if 'faceWidth' in out: out['neckToFace'] = out['neckWidth'] / out['faceWidth']
    out['standing'] = (K['neck'][1] + (f['anchor'][1] - lm['crown'][1]) / h['pxPerCm']) / H
    if f.get('jaw'):
        j = np.array(f['jaw'], float); m = int(j[:, 1].argmax()); y = max(f['mouth']['L'][1] + 30, j[0, 1], j[-1, 1]); at = lambda q: float(np.interp(y, *q[np.argsort(q[:, 1])].T[::-1])); out['neckToJaw'] = (f['neckEdge'][1] - f['neckEdge'][0]) / abs(at(j[:m + 1]) - at(j[m:]))
    hand = HAND * K.get('hand', 1); sh = K['shoulder']
    out.update(shoulders=2 * sh[0] / H, shoulderHeight=sh[1] / H, upperArm=K['upperArm'] / H, foreArm=K['foreArm'] / H, hand=hand / H, fingertip=(sh[1] - K['upperArm'] - K['foreArm'] - hand) / H,
               thigh=K['thigh'] / H, shin=K['shin'] / H, foot=K['foot'] / H, legs=(K['thigh'] + K['shin'] + K['ankleH']) / K['hip'][1])
    return out


def judge(s):
    """[(name, value, low, high, distance outside the range in shares of the range middle, words)]"""
    kind = s.get('kind', 'human'); own = s.get('ratios', {}); base = HUMAN if kind == 'human' else {}; R = []
    if kind in KINDS or 'heightRange' in s:
        lo, hi = s.get('heightRange') or KINDS[kind]; v = s['heightCm']; R.append(('height', v, lo, hi, max(0, lo - v, v - hi) / hi, f'standing height in cm of a {kind}'))
    m = measure(s) if 'skeleton' in s and 'front' in s.get('head', {}).get('views', {}) else s.get('measured', {})
    for k, v in m.items():
        r = own.get(k) or base.get(k)
        if r: R.append((k, v, r[0], r[1], max(0, r[0] - v, v - r[1]) / max(abs(r[0]), abs(r[1])), base.get(k, ('', '', k))[2]))
    return R


def report(name):
    s = json.loads((CH / name / 'character.json').read_text('utf8')); R = judge(s); bad = [r for r in R if r[4] > 0]
    if len(R) < 3: print(f'{name}: no ratios known for a {s.get("kind")}. Add "ratios" to character.json from a reference.'); return False
    print(f'Body ratios of {name}: ' + (f'all {len(R)} natural' if not bad else f'{len(bad)} of {len(R)} wrong'))
    for k, v, lo, hi, _, w in bad: print(f'  WRONG {k} {v:.3f}, natural is {lo} to {hi} ({w})')
    return not bad


if __name__ == '__main__':
    if '--json' in sys.argv: print(json.dumps(measure(json.loads((CH / sys.argv[1] / 'character.json').read_text('utf8'))), indent=1))
    else: sys.exit(0 if report(sys.argv[1]) else 1)
