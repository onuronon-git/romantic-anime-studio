#!/usr/bin/env python3
"""The back of a person, drawn by code from the drawings that exist. No picture model, about ten seconds.

  back_view.py NAME [NAME ...]        makes the views back_quarter (135 degrees) and back (180) of head, neck and coat

How it knows the shape: seen from exactly the opposite side an outline is the same, only mirrored. So the outline of the drawing at 45 degrees
is the outline at 135, and the outline of the front is the outline of the back. Inside it the hair is combed by code from the crown down, in the
colours, with the waves and the length of this person's own hair; ears, nape and coat follow their own colours too.
person.py rig and clothes.py run it by themselves."""
import sys, json, pathlib
import numpy as np, cv2
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); import build_character as B
CH = pathlib.Path(__file__).resolve().parent.parent / 'characters'; H, NECK_H, RAD = B.H, B.NECK_H, np.pi / 180
SRC = {'back_quarter': ('three_quarter', 135), 'back': ('front', 180)}
bgrof = lambda h: np.array(B.hexbgr(h), np.float32)
soft = lambda m, s: cv2.GaussianBlur(m.astype(np.float32), (0, 0), s)
flip = lambda a, ax: np.stack([np.roll(a[:, ::-1], int(round(2 * ax - (a.shape[1] - 1))), 1)], 0)[0]


def biggest(m):
    n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8)); return lab == 1 + st[1:, 4].argmax() if n > 1 else m > 0


def half(m, ax):
    """Both halves alike, so that a turn past 180 degrees never jumps: the right half, mirrored to the left."""
    w = m.shape[1]; x = np.arange(w); src = np.where(x >= ax, x, np.round(2 * ax - x)).astype(int); o = np.zeros_like(m); ok = (src >= 0) & (src < w); o[:, ok] = m[:, src[ok]]; return o


def rows(m):
    """Left and right edge of a shape at every height, without holes."""
    y = np.arange(m.shape[0]); has = m.any(1); l, r = m.argmax(1).astype(float), (m.shape[1] - 1 - m[:, ::-1].argmax(1)).astype(float); return np.interp(y, y[has], l[has]), np.interp(y, y[has], r[has]), y[has][0], y[has][-1]


class Hair:
    """Colours, length and waves, measured on the drawing from the side."""
    def __init__(s, plate, v):
        a = plate[..., 3] > 128; e = v['lm']['earL']; L, R, top, _ = rows(a); box = a.copy(); box[:, int(e[0]) - 50:] = False; box[int(e[1]):] = False
        px = plate[..., :3][box].astype(np.float32); lum = px.mean(1); px = px[np.argsort(lum)]; q = lambda k: np.median(px[int(len(px) * max(0, k - .06)):int(len(px) * (k + .06)) + 1], 0)
        s.base, s.dark, s.light, s.ink = q(.5), q(.17), q(.93), np.minimum(q(.03), 26.)
        if s.light.mean() - s.base.mean() < 22: s.light = s.base + 26          # black hair still shows its shine
        back = a.copy(); back[:, int(e[0] - 30):] = False; s.end = int(np.nonzero(back.any(1))[0][-1]); chin = v['lm']['chin'][1]; s.long = s.end > chin + 20
        y = np.arange(int(top) + 260, min(s.end - 30, int(e[1]) + 120)); s.wave = float(np.std(L[y] - cv2.GaussianBlur(L[y].reshape(-1, 1), (0, 0), 45).ravel())) if len(y) > 60 else 4.
        s.rough = float(np.clip((s.wave - 3) / 9, 0, 1))


def comb(im, m, h, crown, seed, lobe):
    """Comb the shape m: strands run like meridians from the crown to the ends. Light lies in a band over the upper third."""
    rng = np.random.default_rng(seed); L, R, y0, y1 = rows(m); L, R = (cv2.GaussianBlur(q.reshape(-1, 1), (0, 0), 38, borderType=cv2.BORDER_REPLICATE).ravel() for q in (L, R)); k = soft(m, 1.2)[..., None]; sh = m.shape; W = max(1, (R - L).max())
    ys = np.arange(sh[0], dtype=np.float32); X = np.arange(sh[1], dtype=np.float32)[None] ; u = (X - L[:, None]) / np.maximum(1, R - L)[:, None]
    px = np.ones((*sh, 3), np.float32) * h.base
    low = np.clip((ys - (y0 + (y1 - y0) * .62)) / ((y1 - y0) * .3), 0, 1)[:, None]; px += (h.dark - px) * (np.maximum(low * .75, np.clip((np.abs(u - .5) - .4) / .1, 0, 1) * .6))[..., None]
    def strand(q, a, b, th, col, kk=1., amp=1.):
        v = np.linspace(a, b, 60); y = y0 + (y1 - y0) * v; open_ = np.sin(np.clip((y - y0) / max(1, crown[1] - y0 + W * .30), 0, 1) * np.pi / 2) ** .8
        c = L[np.clip(y, 0, sh[0] - 1).astype(int)] * (1 - q) + R[np.clip(y, 0, sh[0] - 1).astype(int)] * q; x = crown[0] + (c - crown[0]) * open_
        ph = rng.uniform(0, 6.28); x = x + np.sin(v * (7 + 9 * h.rough) + ph * .35 + q * 14) * amp * (4 + 20 * h.rough) * np.clip(v * 1.4 - .15, 0, 1)
        w = th * np.clip(np.sin(np.pi * np.linspace(0, 1, 60)) * 1.7, 0, 1); t = B.taper(sh, np.c_[x, y], w).astype(np.float32)[..., None] / 255. * kk; return px * (1 - t) + np.asarray(col, np.float32) * t
    n = 46
    for i in range(n):      # locks: broad, alternately darker
        q = (i + rng.uniform(.1, .9)) / n; a = rng.uniform(.10, .5); px = strand(q, a, min(1., a + rng.uniform(.3, .6)), rng.uniform(10, 26), h.dark, .75)
    for i in range(34): q = (i + rng.uniform(.1, .9)) / 34; a = rng.uniform(.10, .24); px = strand(q, a, a + rng.uniform(.12, .26), rng.uniform(6, 15), h.light, .8)
    for i in range(16): q = (i + rng.uniform(.1, .9)) / 16; a = rng.uniform(.5, .62); px = strand(q, a, a + rng.uniform(.12, .2), rng.uniform(5, 10), (h.light + h.base) / 2, .7)
    for i in range(30): q = (i + rng.uniform(.1, .9)) / 30; a = rng.uniform(.06, .55); px = strand(q, a, min(1.02, a + rng.uniform(.25, .55)), rng.uniform(3, 6.5), h.ink, .95)
    return im * (1 - k) + px * k


def tips(l, r, y, n, deep, rng, sh, up=90):
    """Lower edge of hair: locks that end in points."""
    m = np.zeros(sh, np.uint8); x = np.linspace(l, r, n + 1)
    for i in range(n):
        a, b = x[i] - rng.uniform(16, 40), x[i + 1] + rng.uniform(16, 40); g = 1 if (a + b) / 2 > (l + r) / 2 else -1; c = (a + b) / 2 + g * rng.uniform(.1, .5) * (b - a) * .6; d = deep * rng.uniform(.35, 1.); P = np.r_[B.spline([[a, y - up], [a + 4, y - deep * .5], [(a + c) / 2, y + d * .35], [c, y + d]], 16), B.spline([[c, y + d], [b - 6, y + d * .1], [b, y - deep * .5], [b - 4, y - up]], 16)]; cv2.fillPoly(m, [np.round(P).astype(np.int32)], 1)
    return m > 0


def outline(shape, ink, w=7):
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (w, w)); s = shape.astype(np.uint8); return (cv2.dilate(s, k) - cv2.erode(s, k)) > 0


def head(d, spec, v):
    src, yaw = SRC[v]; V = spec['head']['views']; F, P3, S = V['front'], V['profile'], V[src]; art = d / 'art'; col = spec['head']['colors']; rng = np.random.default_rng(7 + yaw)
    pl = cv2.imread(str(art / f'head_{src}.png'), -1); h = Hair(cv2.imread(str(art / 'head_profile.png'), -1), P3); m = biggest(pl[..., 3] > 128); m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((15, 15))) > 0; m = cv2.drawContours(np.zeros(m.shape, np.uint8), cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], -1, 1, -1) > 0; full = v == 'back'
    ax = float(S['anchor'][0]); 
    if full: ear = (F['lm']['earL'][0] + F['lm']['earR'][0]) / 2; ax = round((ear + ax) / 2); m = half(m, ax)
    L, R, y0, _ = rows(m); sh = m.shape; Y, X = np.mgrid[:sh[0], :sh[1]]
    if not full:      # brow, nose and lips do not show from behind: a calm line of forehead and cheek
        a, b = int(P3['lm']['templeL'][1]), int(F['lm']['chin'][1]); q = cv2.GaussianBlur(R.reshape(-1, 1), (0, 0), 42).ravel() - 4; w = np.interp(np.arange(sh[0]), [a - 60, a + 20], [0, 1]); R = R * (1 - w) + q * w; m &= X <= R[:, None]
    # where a point of the head comes to lie: measured from the front (x) and from the side (depth)
    c, s_ = np.cos(yaw * RAD), np.sin(yaw * RAD)
    def at(k): f, p = F['lm'][k], P3['lm'][k]; return [ax + (f[0] - F['anchor'][0]) * c + (p[0] - P3['anchor'][0]) * s_, (f[1] + p[1]) / 2 if k != 'crown' else y0]
    skin, shade, dark, ink = bgrof(col['skin']), bgrof(col['skinShade']), bgrof(col['skinDark']), bgrof(col['ink']); lobe = F['lm']['lobeL'][1]; ey = F['lm']['earL'][1]; eh = max(150., (lobe - ey) * 1.7); earTop, earLow = ey - eh * .55, lobe + 14
    chin, jaw = F['lm']['chin'][1], F['lm']['jawL'][1]; nk = S.get('neckEdge') or [S['lm']['neckL'][0], S['lm']['neckR'][0]]
    im = np.zeros((*sh, 3), np.float32) + skin
    if h.long:
        # all hair, down to the ends; at 135 degrees a strip of cheek is seen in front of it
        end = min(h.end, sh[0] - 60); l, r = L[int(min(chin, end - 60))], R[int(min(chin, end - 60))]
        body = m & (Y < end - 60); fall = np.zeros(sh, bool); P = np.array([[l + 4, chin - 160], [r - 4, chin - 160], [r - 6, end - 50], [l + 6, end - 50]]); fall = cv2.fillPoly(np.zeros(sh, np.uint8), [P.astype(np.int32)], 1) > 0
        hair = body | (fall if full else fall & (X < nk[1] + 40)) | tips(l + 8, (r - 8) if full else min(r - 8, nk[1] + 40), end - 46, 9 if full else 7, 74, rng, sh) | (m & (Y >= chin - 160) if full else np.zeros(sh, bool)); face = np.zeros(sh, bool)
        if full: hair = half(hair, ax)
        if not full:
            fl = skinmask(pl, col) ; e = at('earL'); q = np.interp(np.arange(sh[0]), [earTop - 130, earTop - 40, ey, lobe + 40, jaw, chin], [R[int(earTop)] + 20, e[0] + 85, e[0] + 48, e[0] + 26, e[0] + 38, e[0] + 10]); q = q + 9 * np.sin(np.arange(sh[0]) / 31.) + 5 * np.sin(np.arange(sh[0]) / 13.); face = fl & (X > q[:, None]) & (Y > earTop - 130); face = biggest(cv2.morphologyEx(face.astype(np.uint8), cv2.MORPH_OPEN, np.ones((9, 9)))) if face.any() else face; hair &= ~face
            hair = (hair | (body & (X <= q[:, None]))) & ~((X > q[:, None]) & (Y > earTop - 60)); face &= Y < chin + 4
        ears = []
    else:
        yn = int(np.clip(P3.get('hairBottom') or h.end, lobe + 95, lobe + 165)); e = at('earL') if not full else [ax + abs(at('earL')[0] - ax), ey]
        side = e[0] - (30 if not full else 18)      # the hair ends behind the ear
        if full: lo = np.interp(X[0], [2 * ax - side, 2 * ax - side + 36, ax - 105, ax - 50, ax + 50, ax + 105, side - 36, side], [ey + 30, lobe + 40, yn - 22, yn, yn, yn - 22, lobe + 40, ey + 30])
        else:      # the back of the head runs in a round line into the nape, and the hair ends there, not at the height of the ear
            A = int(ey - 60); t = np.clip((np.arange(sh[0]) - A) / (yn - A), 0, 1); out_ = L[A] + (nk[0] + 6 - L[A]) * t ** 2; w = side - nk[0]; m = (m & (Y < A)) | (m & (X > side)) | ((X >= out_[:, None]) & (X <= side + 30) & (Y >= A - 2) & (Y < yn + 40)); L = np.where(np.arange(sh[0]) >= A, out_, L)
            lo = np.interp(X[0], [nk[0] - 10, nk[0] + w * .3, nk[0] + w * .6, side - 34, side], [yn - 4, yn + 12, yn - 26, lobe + 30, ey + 20])
        lo = lo + 7 * np.sin(X[0] / 9.) * (1 + h.rough); hair = m & (Y < lo[None])
        if full: hx = np.interp(np.arange(sh[0]), [0, earTop - 81, earTop - 80, earTop - 10, ey + 40], [sh[1], sh[1], R[int(earTop - 80)] + 2, side + 14, side + 4]); hair &= (X < hx[:, None]) & (X > (2 * ax - hx)[:, None])
        else:      # sideburn in front of the ear, then the open cheek
            t = at('templeL'); q = np.interp(np.arange(sh[0]), [t[1] - 60, t[1] + 20, earTop + 40, ey + 20, ey + 40], [sh[1], max(e[0] + 120, min(t[0], R[int(t[1])] - 20)), e[0] + 92, e[0] + 66, side]); hair &= (X < q[:, None])
        jl = S['lm']['jawR'] if not full else [ax + abs(F['lm']['jawR'][0] - F['anchor'][0]), jaw]
        face = m & ~hair & (Y < jaw + 6)
        if full: face &= False
        else: jw = B.spline([[e[0] - 26, lobe - 10], [e[0] - 4, lobe + 70], [e[0] + 46, jaw + 10], [R[int(jaw)] - 40, chin - 40], [R[int(jaw)] + 10, chin - 46]], 20); lim = np.interp(X[0], jw[:, 0], jw[:, 1]); face = m & ~hair & (X > e[0] - 26) & (Y < lim[None])
        ears = [e] if not full else [e, [2 * ax - e[0], e[1]]]
        for q in ears: pass
    n, lab, st, _ = cv2.connectedComponentsWithStats((~(hair | face)).astype(np.uint8), connectivity=4); hair |= np.isin(lab, [i for i in range(1, n) if st[i, 4] < 9000 and st[i, 0] > 0])      # no holes in the hair
    solid = hair | face
    if not h.long and np.nonzero(hair[:, :int(e[0])].any(1))[0][-1] < lobe + 60: raise SystemExit(f'{d.name}, {v}: the hair ends beside the ear, the nape is bare. Look at the line "lo" in back_view.py')
    # skin: calm, darker toward the hair and under the ear
    im += (shade - im) * (np.clip(soft(hair, 26) * 1.5, 0, 1) * .75)[..., None]
    if not full: im += (shade - im) * (soft(face & (X < (at('earL')[0] + 60)) & (Y > lobe), 16) * .8)[..., None]
    cr = [ax if full else ax - (ax - L[int(y0 + 200)]) * .42, y0 + 120]
    im = comb(im, hair, h, cr, 11 + yaw, lobe)
    if full: j = np.arange(sh[1]); im = half(im, ax)
    line = np.zeros(sh, np.uint8); line[outline(hair, 0, 5) & soft(solid, 3).__gt__(.1)] = 255; rim = outline(m if not h.long else solid, 0, 7) & (cv2.dilate(solid.astype(np.uint8), np.ones((9, 9))) > 0); line = np.maximum(line, (rim * 255).astype(np.uint8))
    if not h.long and not full: line = np.maximum(line, B.taper(sh, jw, 6.5 * np.clip(np.linspace(0, 1, len(jw)) * 3, .1, 1)))
    im[~(cv2.erode(solid.astype(np.uint8), np.ones((5, 5))) > 0)] = h.ink; line = cv2.GaussianBlur(line, (0, 0), .9).astype(np.float32)[..., None] / 255.; im = im * (1 - line) + h.ink * line
    alpha = np.clip(soft(cv2.dilate(solid.astype(np.uint8), np.ones((5, 5))), 1.) * 255, 0, 255)
    side_x = ears[0][0] - 24 if ears else 0
    for i, e in enumerate(ears):      # an ear from behind: the shell stands off the head, its back in shade
        sg = 1 if (not full or i == 0) else -1; w = min(84, R[int(ey)] - side_x + 4) if full else 84; x0 = (side_x if sg > 0 else 2 * ax - side_x) if full else e[0] - 40; f = lambda a, b: [x0 + sg * a * w, earTop + b * (earLow - earTop)]
        E = B.spline([f(-.12, .30), f(.10, .06), f(.55, -.02), f(.96, .14), f(1.0, .42), f(.78, .72), f(.50, .98), f(.18, 1.), f(.02, .80), f(-.12, .30)], 14); M = cv2.fillPoly(np.zeros(sh, np.uint8), [np.round(E * 8).astype(np.int32)], 255, cv2.LINE_AA, 3).astype(np.float32)[..., None] / 255.; im = im * (1 - M) + skin * M
        I = B.spline([f(-.12, .30), f(.12, .12), f(.42, .16), f(.58, .42), f(.46, .74), f(.22, .96), f(.02, .80), f(-.12, .30)], 14); Q = soft(cv2.fillPoly(np.zeros(sh, np.uint8), [np.round(I).astype(np.int32)], 1), 1.6)[..., None] * M; im = im * (1 - Q) + shade * Q
        for P, th in ((E, 6.5), (B.spline([f(.42, .16), f(.60, .42), f(.46, .76)], 14), 4)): T = B.taper(sh, P, th).astype(np.float32)[..., None] / 255.; im = im * (1 - T) + ink * T; alpha = np.maximum(alpha, T[..., 0] * 255)
        alpha = np.maximum(alpha, M[..., 0] * 255)
    cv2.imwrite(str(art / f'head_{v}.png'), np.dstack([np.clip(im, 0, 255), alpha]).astype(np.uint8))
    neck(d, S, v, src, col, h, ax, sh[1], hair)
    # points every view shares
    lm = {}; mir = {'hairUL': 'hairUR', 'hairL': 'hairR', 'hairL2': 'hairR2', 'hairLB': 'hairRB', 'jawL': 'jawR', 'neckL': 'neckR'}; mir.update({b: a for a, b in mir.items()}); edge = ['crown', 'hairUL', 'hairUR', 'hairL', 'hairL2', 'hairR', 'hairR2', 'neckL', 'neckR', 'neckB'] + (['hairLB'] if h.long or not full else [])
    for k in F['lm']:
        if k in edge: q = S['lm'][mir.get(k, k)] if full else S['lm'][k]; lm[k] = [2 * float(S['anchor'][0]) - q[0] + (ax - float(S['anchor'][0])), q[1]] if full else list(q)
        else: lm[k] = at(k)
        lm[k] = [round(float(lm[k][0]), 1), round(float(lm[k][1]), 1)]
    if full and ears: q = round(side_x + (R[int(ey)] - side_x) * .5, 1); lm.update(earL=[q, ey], earR=[2 * ax - q, ey], lobeL=[q - 8, lobe])
    if not full: lm['earR'] = [float(L[int(ey)]) + 4, ey]
    if not full and not h.long:      # the edge of the hair: round into the nape on one side, behind the ear on the other
        for k in ('hairL2', 'hairLB'):
            if k in lm: lm[k][0] = round(float(L[int(min(lm[k][1], yn - 4))]), 1); lm[k][1] = float(min(lm[k][1], yn - 4))
        if 'hairR2' in lm: lm['hairR2'] = [round(float(side + 10), 1), lm['hairR2'][1]]; edge.remove('hairR2')
    if full:      # what lies on the edge at 135 degrees goes round with the edge
        for k in ('noseTip', 'chin', 'jawR', 'templeR'):
            if k in lm: i = int(min(lm[k][1], (h.end if h.long else lobe) - 20)); lm[k][0] = float(R[i])
    if 'crown' in lm and full: lm['crown'][0] = ax
    use = [k for k in edge if k in lm] + ['earL', 'lobeL'] + (['earR'] if full else ['noseTip', 'chin', 'jawR', 'templeR'])
    out = dict(yaw=yaw, back=True, anchor=[ax, S['anchor'][1]], neckEdge=[int(2 * ax - nk[1]), int(nk[1])] if full else nk, skip=[k for k in lm if k not in use], lm=lm)
    return out


def skinmask(pl, col):
    c = np.stack([bgrof(col[k]) for k in ('skin', 'skinShade', 'skinDark')]); d = np.linalg.norm(pl[..., None, :3].astype(np.float32) - c, axis=-1).min(-1); m = (d < 62) & (pl[..., 3] > 128); return biggest(cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((41, 41))))


def neck(d, S, v, src, col, h, ax, w, hair):
    n = cv2.imread(str(d / 'art' / f'neck_{src}.png'), -1); a = n[..., 3] > 128; nk = S.get('neckEdge') or [S['lm']['neckL'][0], S['lm']['neckR'][0]]; y = S['anchor'][1]; L, R, _, _ = rows(a); t = (nk[1] - nk[0]) / 2; ys = np.arange(NECK_H); 
    # the column itself, without hair that hangs behind it
    L, R = (np.clip(q, c - lim, c + lim) for q, c, lim in ((L, nk[0], 60), (R, nk[1], 60))); L, R = (cv2.GaussianBlur(q.reshape(-1, 1), (0, 0), 25).ravel() for q in (L, R)); L[y + 140:], R[y + 140:] = L[y + 140] - (ys[y + 140:] - y - 140) * .3, R[y + 140] + (ys[y + 140:] - y - 140) * .3
    if v == 'back': hw = (R - L) / 2; L, R = ax - hw, ax + hw
    X = np.arange(w)[None]; m = (X > L[:, None]) & (X < R[:, None]) & (ys[:, None] > 640); skin, shade, ink = bgrof(S.get('neckSkin', col['skin'])), bgrof(col['skinShade']), bgrof(col['ink']); im = np.zeros((NECK_H, w, 3), np.float32) + skin
    hs = np.zeros((NECK_H, w), np.float32); hs[:H] = hair; hs = cv2.warpAffine(hs, np.float32([[1, 0, 0], [0, 1, 46]]), (w, NECK_H)); im += (shade - im) * np.clip(soft(hs, 9) * .95, 0, 1)[..., None]; u = (X - L[:, None]) / np.maximum(1, R - L)[:, None]; im += (shade - im) * (np.clip((np.abs(u - .5) - .36) / .1, 0, 1) * .7)[..., None]
    c = (L + R) / 2 if v == 'back' else L * .72 + R * .28; line = np.zeros((NECK_H, w), np.uint8); q = np.arange(h.end + 20 if not h.long else y, y + 150, 8)      # two cords and the hollow of the nape
    for s in (-1, 1): P = np.c_[c[q] + s * t * (.26 if v == 'back' else .2), q]; im += (shade - im) * (soft(B.taper(line.shape, P, 26 * np.sin(np.linspace(0, np.pi, len(q)))), 6) / 255 * .6)[..., None] if len(q) > 3 else 0
    for q in (L, R): line = np.maximum(line, B.taper(line.shape, np.c_[q, ys][640:NECK_H - 8:12], 6.5))
    k = line.astype(np.float32)[..., None] / 255; im = im * (1 - k) + ink * k; cv2.imwrite(str(d / 'art' / f'neck_{v}.png'), np.dstack([np.clip(im, 0, 255), np.maximum(m * 255, line)]).astype(np.uint8))


def coat(d, spec, v):
    """The back of the coat: same outline from the other side, seams, collar and folds of a back."""
    src, yaw = SRC[v]; T = spec['torso']; S, art = T['views'][src], d / 'art'; im0 = cv2.imread(str(art / f'torso_{src}.png'), -1); m = biggest(im0[..., 3] > 128); PX = T['pxPerCm']; top = T['topCm']; ax = float(S['anchor'][0]); full = v == 'back'; w = m.shape[1]; hgt = m.shape[0]; doublet = 'btn1' in S['lm']; rng = np.random.default_rng(3)
    y = np.arange(hgt); has = m.any(0); x0, x1 = np.nonzero(has)[0][[0, -1]]; bot = hgt - 1 - m[::-1].argmax(0); hull = cv2.convexHull(np.c_[np.arange(w)[has], bot[has]].astype(np.int32)).reshape(-1, 2)
    P = np.array([[x, bot[x]] for x in range(x0, x1 + 1)], float); hem = np.array([np.max(P[max(0, i - 140):i + 141, 1]) for i in range(len(P))]); hem = cv2.GaussianBlur(hem.reshape(-1, 1), (0, 0), 30).ravel(); Y, X = np.mgrid[:hgt, :w]
    if doublet: fill = np.zeros_like(m); fill[:, x0:x1 + 1] = (Y[:, x0:x1 + 1] <= hem[None]) & (Y[:, x0:x1 + 1] > P[:, 1].min() - 60)      # the back has no opening in front
    else: fill = np.zeros_like(m); fill[:, x0:x1 + 1] = Y[:, x0:x1 + 1] <= hem[None]
    L, R, y0, _ = rows(m); m = (m | (fill & (X > L[:, None]) & (X < R[:, None]))); m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(2, (9, 9))) > 0; m = biggest(m)
    if full: m = half(m, ax); 
    L, R, y0, y1 = rows(m); c = spec['cloth']; J = bgrof(c['sleeve']['base']); base = np.median(im0[int(PX * 25):int(PX * 45)][im0[int(PX * 25):int(PX * 45), :, 3] > 250][:, :3], 0).astype(np.float32); base = J if np.abs(base - J).max() > 60 else base; shirt = bgrof(c.get('shirt') or c['cuff']['base']); ink = np.array([9, 9, 11], np.float32); S2 = m.shape
    im = np.zeros((*S2, 3), np.float32) + base; yp = lambda h: (top - h) * PX; c_, s_ = np.cos(yaw * RAD), np.sin(yaw * RAD)
    def pt(th, h, out=0.):      # a point on the cloth: angle round the body, height above the floor
        i = int(np.clip(yp(h), y0, y1 - 90)); f = np.sin((th + yaw) * RAD); return [(L[i] + R[i]) / 2 + f * ((R[i] - L[i]) / 2 + out * PX), yp(h)]
    def ln(q, th, col=ink, kk=1.): 
        nonlocal im; t = B.taper(S2, B.spline(q, 18), th * np.clip(np.sin(np.pi * np.linspace(0, 1, 18 * (len(q) - 1) + 1)) * 2.6, .3, 1)).astype(np.float32)[..., None] / 255. * kk * m[..., None]; im = im * (1 - t) + np.asarray(col, np.float32) * t
    def area(q, col): 
        nonlocal im; t = cv2.fillPoly(np.zeros(S2, np.uint8), [np.round(np.array(q) * 8).astype(np.int32)], 255, cv2.LINE_AA, 3).astype(np.float32)[..., None] / 255. * m[..., None]; im = im * (1 - t) + np.asarray(col, np.float32) * t; return t
    u = (X - L[:, None]) / np.maximum(1, R - L)[:, None]; sh = soft((u > .80) & m, 3)[..., None]; im *= 1 - .3 * sh if not full else 1 - .26 * soft((np.abs(u - .5) > .39) & m, 3)[..., None]
    B_ = -180; see = [int(-yaw - B_ + a) for a in range(-90, 91, 9)]; cs = lambda a: max(-.25, np.cos(a * RAD))      # the middle of the back, and the angles from it that are seen
    for h_, l in ((134, 9), (120, 12), (108, 9)):      # blades and folds
        for s in (-1, 1): ln([pt(B_ + s * 18, h_), pt(B_ + s * 30, h_ - l * .5), pt(B_ + s * 34, h_ - l)], 7, base * .55)
    for s in (-1, 1): ln([pt(B_ + s * 34, 131), pt(B_ + s * 40, 124), pt(B_ + s * 36, 117)], 9, np.minimum(255, base * 1.25), .8); ln([pt(B_ + s * 52, 126), pt(B_ + s * 44, 112), pt(B_ + s * 40, 101)], 4, base * .45)
    ln([pt(B_, 141), pt(B_, 120), pt(B_, 101)], 4.5, base * .4)
    if doublet:
        wy = 102.; q = [pt(B_ + a, wy - 1.2 * cs(a)) for a in see]; ln(q, 6.5)
        for a in (-52, -18, 18, 52): ln([pt(B_ + a, wy - 1.5), pt(B_ + a * 1.03, wy - 8), pt(B_ + a * 1.06, 84)], 6 if abs(a) > 20 else 4.5, base * .35)
        lo = [pt(B_ + a, 138.4 - 4 * cs(a), .1) for a in see]; hi = [[pt(B_ + a, 146)[0], y0 + 4] for a in see[::-1]]; t = area(lo + hi, shirt); ln(lo, 8)
        for a in (-40, -12, 25): ln([pt(B_ + a, 144), pt(B_ + a * 1.1, 141), pt(B_ + a * 1.15, 138)], 5, shirt * .68)
    elif spec.get('clothes', {}).get('kind') == 'dress':
        yk = [pt(B_ + a, 134.5 - 2.5 * cs(a)) for a in see]; t = area([[p[0], yp(141.5)] for p in yk] + yk[::-1], shirt); im = im * (1 - .2 * sh * t) if not full else im; ln(yk, 6.5); ln([[p[0], p[1] + 24] for p in yk], 5, np.minimum(255, base * 1.4))
        for h_ in np.arange(132, 103, -3.6): q = pt(B_, h_); [area([[q[0] + r * np.cos(a), q[1] + r * np.sin(a)] for a in np.linspace(0, 6.28, 18)], k_) for r, k_ in ((7.5, ink), (5, np.minimum(255, base * 1.5)))]
        lo = [pt(B_ + a, 141.8 - .8 * cs(a), .3) for a in see]; area([[p[0], y0] for p in lo] + lo[::-1], shirt); ln(lo, 6.5)
    else:
        vent = [pt(B_, 97), pt(B_ + .5, 90), pt(B_ + 1, 83)]; ln(vent, 6.5)
        hi = [pt(B_ + a, 146.6 - 1.2 * (1 - cs(a))) for a in see]; mid = [pt(B_ + a, 145.4 - 1.4 * (1 - cs(a))) for a in see]; lo = [pt(B_ + a, 139.4 + 2.6 * (1 - cs(a))) for a in see]
        area([[p[0], y0] for p in hi] + mid[::-1], shirt); area(mid + lo[::-1], np.minimum(255, base * 1.12)); ln(lo, 7); ln(mid, 5)
    if full: im = half(im, ax)
    o = cv2.GaussianBlur((outline(np.pad(m, 6), 0, 9)[6:-6, 6:-6] * 255).astype(np.uint8), (0, 0), .8).astype(np.float32)[..., None] / 255.; im = im * (1 - o) + ink * o
    out = np.dstack([np.clip(im, 0, 255), np.clip(soft(m, 1) * 255, 0, 255)]).astype(np.uint8)
    for n in ('torso', 'torsofront'): cv2.imwrite(str(art / f'{n}_{v}.png'), out)
    # landmarks: only the outline is shared with the side view
    ks = S['lm']; pr = T['views']['profile']; lm, use = {}, []
    if doublet:
        edge = {'shL': 'shR', 'shR': 'shL', 'waistL': 'waistR', 'waistR': 'waistL', 'hemL': 'hemR', 'hemR': 'hemL', 'neckTop': 'neckTop'}
        for k in ks:
            q = ks[edge.get(k, k)] if full else ks[k]; i = int(np.clip(q[1], y0, y1)); 
            if k in edge: lm[k] = [2 * ax - q[0] if full else q[0], q[1]]; use.append(k)
            else: f = pr['lm'][k]; lm[k] = [float(R[i] if f[0] > pr['anchor'][0] else L[i]), q[1]]
    else:
        for k, q in ks.items():
            i = int(np.clip(q[1], y0, y1))
            if k[0] == 'o': lm[k] = [float(L[i] if k[1] == 'L' else R[i]), q[1]]; use.append(k)
            else: lm[k] = [float(R[i]), q[1]]
    return dict(yaw=yaw, back=True, anchor=[ax, 0], skip=[k for k in lm if k not in use], lm={k: [round(float(a), 1) for a in q] for k, q in lm.items()}, opening=[])


def main(d):
    d = pathlib.Path(d); f = d / 'character.json'; spec = json.loads(f.read_text('utf8'))
    for p in ('head', 'torso'): spec[p]['views'] = {k: q for k, q in spec[p]['views'].items() if not q.get('back')}
    H_ = {v: head(d, spec, v) for v in SRC}; T_ = {v: coat(d, spec, v) for v in SRC}; spec['head']['views'].update(H_); spec['torso']['views'].update(T_); f.write_text(json.dumps(spec, indent=1, ensure_ascii=False), 'utf8'); print(f'{d.name}: back views drawn')


if __name__ == '__main__':
    for n in sys.argv[1:]: main(CH / n)
