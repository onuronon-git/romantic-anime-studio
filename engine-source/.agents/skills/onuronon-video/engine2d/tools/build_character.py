#!/usr/bin/env python3
"""Turn a character's drawings into clean plates the engine can animate.

  python build_character.py characters/<name>

For every head view it removes the drawn eyes, brows and mouth (the engine
draws live ones), splits the neck from the head, and extends the neck under
the collar. For every torso view it cuts the collar opening so the neck can sit
between the back and the front of the collar.
Landmarks and masks come from character.json. Needs: opencv-python-headless,
numpy, and PNG versions of the drawings in <character>/art/raw/<part>_<view>.png
(transparent background, 1376 px high, see docs/CHARACTER_SHEETS.md).
"""
import json, sys, pathlib, shutil
import numpy as np, cv2

H = 1376          # landmark space
NECK_H = 1760     # neck plates continue below the drawing
SS = 1            # texture scale


def poly(shape, pts, blur=0):
    m = np.zeros(shape[:2], np.uint8)
    if pts:
        cv2.fillPoly(m, [np.array(pts, np.int32)], 255, cv2.LINE_AA)
    return cv2.GaussianBlur(m, (0, 0), blur) if blur else m


def mask(raw, shape, m, blur=0):
    """A mask is a list of outlines (placed by hand) or the name of a picture (placed by person.py)."""
    if isinstance(m, str):
        return cv2.imread(str(raw / m), 0)
    if m and isinstance(m[0][0], list):
        return np.max([poly(shape, p, blur) for p in m], 0)
    return poly(shape, m, blur)


def hexbgr(h):
    return [int(h[i:i + 2], 16) for i in (5, 3, 1)]


def flat_fill(bgr, mask):
    """Fill a hole in flat-shaded art, then snap to the colours around it so
    the result stays cel shaded instead of turning into a smear."""
    out = bgr.copy()
    n, lab = cv2.connectedComponents((mask > 0).astype(np.uint8))
    for k in range(1, n):
        m = (lab == k).astype(np.uint8)
        ring = cv2.dilate(m, np.ones((15, 15))) - cv2.dilate(m, np.ones((5, 5)))
        px = bgr[ring > 0].astype(np.float32)
        lum = px.mean(1)
        px = px[lum > 110]                       # skin only, not ink or hair
        if len(px) < 20:
            continue
        crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1)
        _, _, cen = cv2.kmeans(px, min(3, len(px)), None, crit, 2, cv2.KMEANS_PP_CENTERS)
        src = bgr.copy()
        # ink touching the hole must not bleed into it
        dark = (cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY) < 110) & (cv2.dilate(m, np.ones((21, 21))) > 0)
        hole = np.where((m > 0) | dark, 255, 0).astype(np.uint8)
        filled = cv2.inpaint(src, hole, 7, cv2.INPAINT_TELEA)
        f = cv2.GaussianBlur(filled, (0, 0), 6).astype(np.float32)
        idx = ((f[:, :, None, :] - cen[None, None]) ** 2).sum(-1).argmin(-1)
        idx = cv2.medianBlur(idx.astype(np.uint8), 21)
        snapped = cv2.GaussianBlur(cen[idx].astype(np.uint8), (0, 0), 1.0)
        a = cv2.GaussianBlur((m * 255).astype(np.uint8), (0, 0), 1.2)[..., None] / 255.
        a = np.maximum(a, m[..., None])
        out = (out * (1 - a) + snapped * a).astype(np.uint8)
    return out


def spline(P, n=40):
    """Smooth curve through a few points."""
    P = np.asarray(P, float); P = np.r_[[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]]; o = []
    for a, b, c, d in zip(P, P[1:], P[2:], P[3:]):
        for t in np.linspace(0, 1, n, endpoint=False): o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(o + [P[-2]])


def taper(shape, P, th):
    """An ink line whose width follows th, so it can end in nothing."""
    P = np.asarray(P, float); th = np.broadcast_to(np.asarray(th, float), (len(P),)); im = np.zeros(shape, np.uint8); d = np.gradient(P, axis=0); n = np.c_[-d[:, 1], d[:, 0]] / np.maximum(1e-6, np.hypot(d[:, 0], d[:, 1]))[:, None] * (th / 2)[:, None]; A, B = P + n, P - n
    for i in range(len(P) - 1):
        if max(th[i], th[i + 1]) > .4: cv2.fillConvexPoly(im, np.round(np.array([A[i], A[i + 1], B[i + 1], B[i]]) * 8).astype(np.int32), 255, cv2.LINE_AA, 3)
    return im


def drawn_neck(s, col, v, w, head):
    """A neck that belongs to this jaw: it starts hidden behind the head, narrows a little and opens into the shoulders. The shadow follows the jaw."""
    from person import jawfade
    jaw = np.array(s['jaw'], float); jaw = spline(jaw.tolist(), 24) if len(jaw) < 20 else jaw; ay = s['anchor'][1]; xl, xr = s['neckEdge']; t = (xr - xl) / 2; top = jaw[:, 1].min() - (60 if v == 'front' else 170); low = jaw[:, 1].max(); mid = (ay + low) / 2; end = max(ay + 420, NECK_H + 5); f = v == 'front'; side_ = v == 'profile'
    # nape and throat both lean: seen from the side the neck comes forward as it goes up
    lean = 0 if f else t * (.16 if side_ else .05); hb = s.get('hairBottom', jaw[:, 1].min())
    A = spline([[xl + lean + (t * .10 if f else 0), min(hb - 90, top)], [xl + lean * .8 + (t * .05 if f else 0), hb + 10], [xl + lean * .3, mid - 10], [xl - lean * .3 - t * .03, ay + 70], [xl - lean * .8 - t * .20, ay + 190], [xl - t * .8, end]])
    B = spline([[xr + lean - (t * .10 if f else 0), top], [xr + lean * .8 - (t * .05 if f else 0), low - 90], [xr + lean * .3, mid + 10], [xr - lean * .2 + t * .02, ay + 80], [xr + (t * .05 if side_ else t * .20), ay + 190], [xr + (t * .1 if side_ else t * .8), end]])
    shape = (NECK_H, w); fill = lambda P: cv2.fillPoly(np.zeros(shape, np.uint8), [np.round(P * 8).astype(np.int32)], 255, cv2.LINE_AA, 3); body = fill(np.r_[A, B[::-1]]) / 255.
    skin = np.array(hexbgr(s.get('neckSkin', col['skin'])), float); tone = skin * (.70, .79, .90); px = np.ones((NECK_H, w, 3)) * skin; mix = lambda px, c, m: px * (1 - m[..., None]) + c * m[..., None]
    # the shadow falls from the chin and runs out to nothing at the ear, so neck and cheek meet in one colour
    k = jawfade(jaw, v)[:, None]; under = jaw + np.c_[14 * k, 78 * k]; px = mix(px, tone, cv2.GaussianBlur(fill(np.r_[under, jaw[::-1] - [0, 50 * 1.]]), (0, 0), 2.5) / 255.)
    hair = np.zeros(shape, np.uint8); g = cv2.cvtColor(head[..., :3], cv2.COLOR_BGR2GRAY); hair[:H] = cv2.morphologyEx(((head[..., 3] > 128) & (g < 118)).astype(np.uint8) * 255, cv2.MORPH_OPEN, np.ones((13, 13))); hair[int(low) - 20:] = 0
    px = mix(px, tone, cv2.GaussianBlur(cv2.warpAffine(hair, np.float32([[1, 0, 8], [0, 1, 26]]), (w, NECK_H)), (0, 0), 7) / 255. * .75)
    edge = cv2.GaussianBlur(fill(np.r_[B - [t * .26, 0], B[::-1] + [60, 0]]), (0, 0), 5) / 255.; px = np.minimum(px, mix(px, tone, edge * (.45 if side_ else .8)))      # the side away from the light
    line = np.zeros(shape, np.uint8); u = np.linspace(0, 1, len(A)); line = np.maximum(line, taper(shape, A, 6)); line = np.maximum(line, taper(shape, B, 6))
    # the long neck muscle from behind the ear to the pit of the throat: soft shade, a little ink only near the collar bone
    pit = ay + 150; m = xl + t * (1. if f else 1.3 if not side_ else 1.75)
    for x0, y0, x1 in ([(xl + t * .22, mid - 10, m - t * .12), (xr - t * .22, mid - 10, m + t * .12)] if f else [(s['lm']['lobeL'][0] - 6, s['lm']['lobeL'][1] + 40, m - t * .12)] + ([] if side_ else [(xr - t * .16, mid + 30, m + t * .14)])):
        P = spline([[x0, y0], [x0 + (x1 - x0) * .42, y0 + (pit - y0) * .5], [x1, pit]]); q = np.linspace(0, 1, len(P)); px = mix(px, tone, cv2.GaussianBlur(taper(shape, P, 20 * np.sin(np.pi * np.clip(q, 0, 1)) ** .8), (0, 0), 4) / 255. * .55); line = np.maximum(line, taper(shape, P, 4.5 * np.clip((q - .62) / .25, 0, 1) * np.clip((1 - q) / .1, 0, 1)))
    px = mix(px, np.array(hexbgr(col['ink']), float), line / 255.); im = np.zeros((NECK_H, w, 4), np.uint8); im[..., :3] = np.clip(px, 0, 255); im[..., 3] = np.maximum(body * 255, line * (cv2.dilate((body > .5).astype(np.uint8), np.ones((9, 9))) > 0))
    if side_: im[ay + 190:, int(xl + t * 1.2):] = 0      # the throat ends inside the collar
    return im


def main(folder):
    d = pathlib.Path(folder)
    c = json.loads((d / 'character.json').read_text())
    art, raw = d / 'art', d / 'art' / 'raw'
    col = c['head']['colors']
    for v, s in c['head']['views'].items():
        if s.get('back'): continue      # drawn at the end by back_view.py
        im = cv2.imread(str(raw / f'head_{v}.png'), cv2.IMREAD_UNCHANGED)
        assert im is not None and im.shape[0] == H, f'head_{v}.png must be {H} px high'
        bgr, a = im[..., :3], im[..., 3]
        er = mask(raw, a.shape, s['erase'])
        plate = flat_fill(bgr, (er > 127).astype(np.uint8) * 255)
        hm = mask(raw, a.shape, s['headMask'], 1)
        # near the shoulders the head layer may hold hair only, never scraps of neck skin
        y0 = s.get('hairOnlyBelow', 1075)
        dark = cv2.cvtColor(plate, cv2.COLOR_BGR2GRAY) < 118
        chin = np.zeros_like(dark); chin[:, max(0, s['lm']['chin'][0] - 190):s['lm']['chin'][0] + 190] = True
        hair = cv2.morphologyEx(dark.astype(np.uint8) * 255, cv2.MORPH_CLOSE, np.ones((9, 9)))
        n, lab, st, _ = cv2.connectedComponentsWithStats(hair); big = np.isin(lab, [i for i in range(1, n) if st[i, 4] > 2500])
        low = np.zeros_like(dark); low[y0:] = True
        kill = low & ~chin & ~big
        hm = np.where(kill, 0, hm).astype(np.uint8); hm = np.minimum(hm, cv2.GaussianBlur(hm, (0, 0), 1))
        head = np.dstack([plate, (a.astype(np.float32) * hm / 255).astype(np.uint8)])
        n, lab, st, _ = cv2.connectedComponentsWithStats((head[..., 3] > 40).astype(np.uint8))   # no loose specks
        head[..., 3] = np.where(lab == 1 + st[1:, 4].argmax(), head[..., 3], 0)
        cv2.imwrite(str(art / f'head_{v}.png'), head)
        if 'over' in s:       # moustache or beard edge that lies on top of the live mouth
            cv2.imwrite(str(art / f'over_{v}.png'), np.dstack([bgr, (a.astype(np.float32) * mask(raw, a.shape, s['over']) / 255).astype(np.uint8)]))
        if s.get('jaw'):      # one way to join head and neck for every character
            neck = drawn_neck(s, col, v, a.shape[1], head); bh = (poly(neck.shape, s.get('backHair'), 1) | poly(neck.shape, s.get('backHair2'), 1)) / 255.; k = neck[..., 3:] / 255.      # long hair hangs behind the neck
            neck[..., :3] = (neck[..., :3] * k + np.array(hexbgr(col.get('hairShade', '#2e1d17'))) * (1 - k)).astype(np.uint8); neck[..., 3] = np.maximum(neck[..., 3], bh * 255); cv2.imwrite(str(art / f'neck_{v}.png'), neck); continue
        # neck: original pixels below the jaw, skin added underneath and below
        neck = np.zeros((NECK_H, a.shape[1], 4), np.uint8)
        L, R, B = s['lm']['neckL'], s['lm']['neckR'], s['lm']['neckB']
        chin, jl = s['lm']['chin'], s['lm']['jawL']
        xl, xr = s.get('neckEdge', [int(L[0] + (R[0] - L[0]) * .15), int(R[0] - (R[0] - L[0]) * .15)])   # neck width at y 1130
        cx = (xl + xr) / 2
        t = (xr - xl) / 2
        base = [[int(cx - t), 900], [int(min(cx + t, chin[0] - 40)), 900], [int(min(cx + t, chin[0] - 20)), 1060], [int(cx + t), 1130], [int(cx + t * 1.03), 1230], [int(cx + t * 1.6), NECK_H], [int(cx - t * 1.6), NECK_H], [int(cx - t * 1.03), 1230], [int(cx - t), 1130]]
        auto = isinstance(s['headMask'], str)
        if auto:       # straight neck, and skin right up behind the jaw so nothing opens when the head tilts back
            new = not s.get('neckMask'); J = sorted((s['lm'][k] for k in ('lobeL', 'jawL', 'chinL', 'chin', 'chinR', 'jawR', 'earR')), key=lambda p: p[0])
            yl_, yr_ = (int(np.interp(x, [p[0] for p in J], [p[1] for p in J])) + 6 for x in (cx - t, cx + t)); right = [[int(cx + t), yr_]] if v == 'front' or new else [[int(min(cx + t, chin[0] - 40)), 900], [int(min(cx + t, chin[0] - 20)), 1060]]
            base = [[int(cx - t), (min(1125, yl_) if v == 'front' else s['lm']['lobeL'][1] - 40) if new else 900]] + ([[int(np.clip(chin[0], cx - t, cx + t)), 960]] if new or v == 'front' else []) + right + [[int(cx + t), 1130], [int(cx + t * 1.08), NECK_H], [int(cx - t * 1.08), NECK_H], [int(cx - t), 1130]]
        m = poly(neck.shape, base, 1)
        neck[..., :3] = hexbgr(col['skin'])
        neck[..., 3] = m
        sh = poly(neck.shape, [[cx - t, 880], [chin[0] + 60, 880], [cx + t, 1100], [cx + t * .5, 1175], [cx, 1210], [cx - t * .6, 1160], [cx - t, 1080]], 1)
        neck[..., :3] = np.where(sh[..., None] > 127, hexbgr(col['skinShade']), neck[..., :3])
        if auto and new:      # one clean shadow under the jaw, a little darker than the skin
            tone = [int(c * k) for c, k in zip(hexbgr(col['skin']), (.72, .80, .90))]; edge = [[p[0], p[1] + (75 if v == 'front' else int(np.interp(p[0], [J[0][0], chin[0]], [-40, 75])))] for p in J if cx - t - 200 < p[0] < cx + t + 200]
            sh = poly(neck.shape, [[cx - t - 200, 800], [cx + t + 200, 800], [cx + t + 200, edge[-1][1]]] + edge[::-1] + [[cx - t - 200, edge[0][1]]], 1); neck[..., :3] = np.where(sh[..., None] > 127, tone, np.array(hexbgr(col['skin'])))
        # ink down both sides of the neck, and the dark hair behind it
        for sgn in (-1, 1):
            cv2.polylines(neck, [np.array([[cx + sgn * t, 1010 if v == 'profile' and sgn > 0 else 1100], [cx + sgn * t, 1130], [cx + sgn * t * (1.015 if auto else 1.03), 1230], [cx + sgn * t * (1.08 if auto else 1.6), NECK_H]], np.int32)], False, hexbgr(col['ink']) + [255], 7, cv2.LINE_AA)
        bh = poly(neck.shape, s.get('backHair'), 1) | poly(neck.shape, s.get('backHair2'), 1)
        free = (bh > 127) & ~(np.logical_and(m > 127, np.arange(NECK_H)[:, None] > 960))
        neck[free] = hexbgr(col.get('hairShade', '#2e1d17')) + [255]
        nm = np.zeros((NECK_H, a.shape[1]), np.float32)
        nm[:H] = (a / 255.) * (1 - hm / 255.)
        if auto: nm[:H] *= cv2.imread(str(raw / s['neckMask']), 0) / 255. if s.get('neckMask') else 0
        cut = np.zeros_like(nm); cut[:1250] = 1; cut[1160:] *= (cv2.dilate(m, np.ones((9, 9))) / 255.)[1160:]      # keep the drawing down to here
        cut[1050:, :max(0, xl - 6)] = 0; cut[1050:, xr + 6:] = 0      # shoulder skin outside the neck would peep out under the hair
        if auto and v == 'front': cut[:900] = 0      # no thin trace of the head outline
        # do not keep the drawing's rounded lower border line
        inner = cv2.erode((a > 127).astype(np.uint8), np.ones((25, 25)))
        if not auto: cut *= np.clip((1165 - np.arange(NECK_H)) / 75., 0, 1)[:, None]; cut[1060:, xr - 26:] = 0; cut[1060:, :xl + 26] = 0      # the drawn neck runs softly into the painted one, without scraps of its border ink
        k = np.zeros_like(nm); k[:H] = np.where(np.arange(H)[:, None] > 1165, inner, 1)
        # the jaw's ink belongs to the head: on the neck it becomes plain shadow
        near = np.zeros((H, a.shape[1]), bool); near[:] = cv2.dilate(hm, np.ones((95, 95))) > 127; near[1120:] = False
        dark = cv2.dilate((cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY) < 115).astype(np.uint8), np.ones((7, 7))) > 0
        bgr = bgr.copy(); bgr[near & dark] = hexbgr(col['skinDark'])
        w = (cv2.GaussianBlur(nm * cut * k, (0, 0), 1))[..., None]
        full = np.zeros((NECK_H, a.shape[1], 3), np.uint8); full[:H] = bgr
        neck[..., :3] = (neck[..., :3] * (1 - w) + full * w).astype(np.uint8)
        neck[..., 3] = np.maximum(neck[..., 3], (w[..., 0] * 255).astype(np.uint8))
        if auto and not new:       # let the drawn shading run on below the drawing, so no edge shows in an open collar
            y = 1205; row = cv2.GaussianBlur(neck[y - 6:y + 1, :, :3], (0, 0), 2)[3]; k = np.clip((np.arange(NECK_H) - y) / 30., 0, 1)[:, None, None]
            inside = cv2.erode(m, np.ones((1, 9)))[..., None] / 255. * k; neck[..., :3] = (neck[..., :3] * (1 - inside) + row[None] * inside).astype(np.uint8)
        cv2.imwrite(str(art / f'neck_{v}.png'), neck)
    for v, s in c['torso']['views'].items():
        if s.get('back'): continue
        im = cv2.imread(str(raw / f'torso_{v}.png'), cv2.IMREAD_UNCHANGED)
        cv2.imwrite(str(art / f'torso_{v}.png'), im)
        k = 1 if s.get('lm', {}).get('oL0') else im.shape[0] / H
        o = poly(im.shape, [[p[0] * k, p[1] * k] for p in s['opening']], 1)
        im[..., 3] = (im[..., 3] * (1 - o / 255.)).astype(np.uint8)
        cv2.imwrite(str(art / f'torsofront_{v}.png'), im)
    if {'front', 'three_quarter', 'profile'} <= set(c['head']['views']) & set(c['torso']['views']): import back_view; back_view.main(d)      # seen from behind
    print('plates written to', art)


if __name__ == '__main__':
    main(sys.argv[1])
