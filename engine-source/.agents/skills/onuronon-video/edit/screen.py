"""screen.py: a new picture on a flat thing in a clip: the screen of a laptop or phone, a poster, a wall. The place comes from track.plane; light, reflections and hands in front stay."""
import math
import cv2, numpy as np
import compose as C, track
F4 = np.float32


def green(x):
    """The four corners of a green (or blue) screen, as parts of the picture."""
    h, w = x.shape[:2]; b, g, r = [v.astype(np.int16) for v in cv2.split(cv2.GaussianBlur(x, (5, 5), 0))]
    for m in ((g - np.maximum(b, r)) > 50, (b - np.maximum(g, r)) > 60):
        c, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); c = max(c, key=cv2.contourArea, default=None)
        if c is None or cv2.contourArea(c) < .004 * w * h: continue
        P = cv2.convexHull(c)[:, 0].astype(float); on = (P[:, 0] > 2) & (P[:, 0] < w - 3) & (P[:, 1] > 2) & (P[:, 1] < h - 3); q = cv2.convexHull(c); e = .01
        while len(q) > 4 and e < .2: q = cv2.approxPolyDP(cv2.convexHull(c), e * cv2.arcLength(c, True), True); e += .005
        if len(q) != 4: continue
        q = track.order(q[:, 0]); D = c[:, 0].astype(float); L = []      # each side is a line through all its points: corners behind a hand or outside the picture are found too
        for i in range(4):
            a, b_ = q[i], q[(i + 1) % 4]; d = b_ - a; n = np.array([-d[1], d[0]]) / np.hypot(*d); u = (D - a) @ d / (d @ d); near = D[(abs((D - a) @ n) < .012 * w) & (u > .12) & (u < .88)]; near = near[(near[:, 0] > 3) & (near[:, 0] < w - 4) & (near[:, 1] > 3) & (near[:, 1] < h - 4)]
            if len(near) < 20: L.append((a, d)); continue
            vx, vy, X, Y = cv2.fitLine(near.astype(F4), cv2.DIST_HUBER, 0, .01, .01).ravel(); L.append((np.array([X, Y]), np.array([vx, vy])))
        O = []
        for i in range(4): (p, d), (o, e_) = L[i - 1], L[i]; k = np.linalg.solve(np.array([d, -e_]).T, o - p); O.append((p + d * k[0]) / (w, h))
        return [list(map(float, v)) for v in O]
    raise SystemExit('No green screen in this moment of the clip. Give its four corners: "at": [[x, y], ...]')
def find(q, file, a, b, store):
    """Fills "screen" of a clip: its corners through time."""
    t = q.get('t', a)
    if q.get('at', 'green') == 'green':
        i = C.info(file); c = C.Clip(file, min(1920, i['w']) // 2 * 2, round(i['h'] * min(1920, i['w']) / i['w'] / 2) * 2); q['at'] = green(c.at(t)); c.close(); q['key'] = 'green'
    q['track'] = track.plane(file, t, q['at'], a, b, store)['file']; return q


class Screen:
    def __init__(s, q, file, fps):
        import json, pathlib
        s.q, s.file, s.fps = q, file, fps; s.D = json.loads(pathlib.Path(q['track']).read_text('utf8')); s.clip = None; s.plate = None; s.x = None
        if q.get('front') and q.get('key') != 'green': s.clean()
    def clean(s):
        """The thing without what passes in front of it: the middle of many moments, seen straight on."""
        c = C.Clip(s.file, 960, 540); n = len(s.D['Q']); O = []
        for k in np.unique(np.linspace(0, n - 1, 25).astype(int)):
            a = (k + s.D['k0']) / s.D['fps']; Q, sure = track.corners_at(s.D, a)
            if sure > .3: O.append(cv2.warpPerspective(c.at(a), cv2.getPerspectiveTransform(F4(Q * (960, 540)), F4([[0, 0], [240, 0], [240, 150], [0, 150]])), (240, 150)))
        c.close(); s.plate = np.median(np.array(O), 0).astype(np.uint8) if O else None
    def picture(s, u, w, h):
        f = s.q['file']
        if s.clip is None or s.clip.w != w: s.clip = C.Clip(f, w, h)
        return s.clip.at(s.q.get('from', 0.) + u * s.q.get('speed', 1.), s.q.get('speed', 1.), s.fps)
    def put(s, x, a, u, crop):
        """x: the picture of the clip at its second a; u: seconds since the clip began; crop: which part of the whole clip x is."""
        h, w = x.shape[:2]; Q, sure = track.corners_at(s.D, a); A = C.clip01((sure - .15) / .15)
        if A <= 0: return x
        k = np.array([crop[2] - crop[0], crop[3] - crop[1]]); P = (Q - (crop[0], crop[1])) / k * (w, h); P2 = (track.corners_at(s.D, a + .5 / s.fps)[0] - (crop[0], crop[1])) / k * (w, h); cw = int(max(np.hypot(*(P[1] - P[0])), np.hypot(*(P[2] - P[3])))); ch = int(max(np.hypot(*(P[3] - P[0])), np.hypot(*(P[2] - P[1])))); cw, ch = max(16, min(2600, cw // 16 * 16 + 16)), max(16, min(2600, ch // 16 * 16 + 16))
        if s.x is None or s.x[0] != (cw, ch) and abs(s.x[0][0] - cw) < 40: size = s.x[0] if s.x else (cw, ch)      # the size of the inner picture does not change with every step
        else: size = (cw, ch)
        s.x = (size,); cw, ch = size; i = C.info(s.q['file']); r = i['w'] / i['h']; ar = s.q.get('shape') or cw / ch; W, H = (cw, round(cw / r)) if r < ar else (round(ch * r), ch)
        if s.q.get('fit') == 'all': W, H = (cw, round(cw / r)) if r > ar else (round(ch * r), ch)
        W, H = max(16, W // 2 * 2), max(16, H // 2 * 2); p = s.picture(u, W, H)[..., :3]; Z = np.zeros((ch, cw, 3), np.uint8); X0, Y0 = (cw - W) // 2, (ch - H) // 2; sx, sy = max(0, -X0), max(0, -Y0); tw, th = min(cw, W), min(ch, H); Z[max(0, Y0):max(0, Y0) + th, max(0, X0):max(0, X0) + tw] = p[sy:sy + th, sx:sx + tw]
        move = float(np.abs(P2 - P).max()); n = 1 if move < 1.5 else min(5, 2 + int(move / 3)); T = np.zeros((h, w, 3), F4); M = np.zeros((h, w), F4); src = F4([[0, 0], [cw, 0], [cw, ch], [0, ch]])
        for j in range(n):
            q = P + (P2 - P) * j / n; T += cv2.warpPerspective(Z, cv2.getPerspectiveTransform(src, F4(q)), (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); m = np.zeros((h, w), np.uint8); cv2.fillPoly(m, [np.int32(np.round(np.clip(q, -2e4, 2e4) * 16))], 255, cv2.LINE_AA, 4); M += m
        T = np.clip(T / n, 0, 255).astype(np.uint8); m = (M / n).astype(np.uint8); y = x
        soft = s.q.get('soft', 0.)      # a screen that the lens does not see sharply
        if soft: T = cv2.GaussianBlur(T, (0, 0), soft * w / 960); m = cv2.GaussianBlur(m, (0, 0), soft * w / 960)
        if s.q.get('key') == 'green':
            b, g, r_ = [v.astype(F4) for v in cv2.split(x)]; d = g - np.maximum(b, r_) if s.blue(x, P) == 1 else b - np.maximum(g, r_); hard = np.clip((d - 14) / 60, 0, 1); big = cv2.dilate(m, np.ones((5, 5), np.uint8), iterations=max(1, w // 640)); m = (hard * big).astype(np.uint8); m = cv2.max(m, cv2.erode(cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)), np.ones((3, 3), np.uint8)))
            lim = np.maximum(b, r_) if s.blue(x, P) == 1 else np.maximum(g, r_); y = x.copy(); c = 1 if s.blue(x, P) == 1 else 0; near = big > 0; y[..., c] = np.where(near, np.minimum(y[..., c], lim + 4), y[..., c]).astype(np.uint8)      # no green light on hands and edges
        elif s.plate is not None:
            B = cv2.warpPerspective(s.plate, cv2.getPerspectiveTransform(F4([[0, 0], [240, 0], [240, 150], [0, 150]]), F4(P)), (w, h), borderMode=cv2.BORDER_REPLICATE); d = cv2.absdiff(cv2.GaussianBlur(x, (0, 0), 1.6), cv2.GaussianBlur(B, (0, 0), 1.6)).max(2).astype(F4); f = cv2.GaussianBlur(np.clip((d - 26) / 26, 0, 1), (0, 0), 1.4); m = (m * (1 - f)).astype(np.uint8)
        gl = s.q.get('glass', .15)
        if gl and s.q.get('key') != 'green': b = cv2.GaussianBlur(x, (0, 0), w / 160); in_ = b[m > 128]; lo = np.percentile(in_, 30, axis=0) if len(in_) else 0; T = cv2.add(T, np.clip((b.astype(F4) - lo) * gl, 0, 90).astype(np.uint8))      # what the glass mirrors stays on it
        T = cv2.convertScaleAbs(T, alpha=s.q.get('light', .94)); m = cv2.convertScaleAbs(m, alpha=A) if A < 1 else m; m3 = cv2.merge([m] * 3); return cv2.add(cv2.multiply(y, 255 - m3, scale=1 / 255), cv2.multiply(T, m3, scale=1 / 255))
    def blue(s, x, P):
        if not hasattr(s, 'hue'): c = np.clip(P.mean(0), 2, (x.shape[1] - 3, x.shape[0] - 3)).astype(int); v = x[c[1] - 2:c[1] + 3, c[0] - 2:c[0] + 3].reshape(-1, 3).mean(0); s.hue = 1 if v[1] >= v[0] else 0
        return s.hue
    def close(s):
        if s.clip: s.clip.close()
