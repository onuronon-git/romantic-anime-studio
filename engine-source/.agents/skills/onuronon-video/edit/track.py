"""Follows a point of a moving clip, so that a label, an arrow or a drawing can stick to it, like the tracker of After Effects.
follow(clip, second, [x, y]) -> for every picture: place, size, turn and how sure it is. Many small corners round the point are followed together (they are checked forwards and backwards), so one bad corner does no harm; the first sight of the thing corrects slow drifting."""
import hashlib, json, pathlib
import cv2
import numpy as np
from compose import Clip, info
LK = dict(winSize=(21, 21), maxLevel=4, criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, .01)); VERSION = 1


def corners(g, p, r, mask=None):
    m = np.zeros(g.shape, np.uint8); cv2.circle(m, (int(round(p[0])), int(round(p[1]))), int(r), 255, -1)
    if mask is not None and (m & mask).any(): m &= mask
    c = cv2.goodFeaturesToTrack(g, 90, .01, max(3, r / 14), mask=m, blockSize=5); return None if c is None else c.reshape(-1, 2)
def fit(A, B):
    """The move from the points A to B: shift, turn and size in one."""
    if len(A) >= 4: M, ok = cv2.estimateAffinePartial2D(A.astype(np.float32), B.astype(np.float32), method=cv2.RANSAC, ransacReprojThreshold=1.6, maxIters=800, confidence=.995)
    else: M = None
    if M is None: return None, 0.
    return M, float(ok.mean())


def follow(p, t, at, a, b, store, size=.09, mask=None):
    """p clip; t second in the clip at which the thing is at `at` (parts of the picture); a to b seconds to follow; size: how large the followed thing is, part of the width; mask(k) -> gray picture of the cut-out, if there is one."""
    p = str(p); i = info(p); f = i['fps']; k0, k1 = max(0, int(a * f) - 1), min(int(i['dur'] * f) - 1, int(b * f) + 2); kr = min(k1, max(k0, round(t * f)))
    out = pathlib.Path(store) / ('track_' + hashlib.sha256(json.dumps([pathlib.Path(p).name, pathlib.Path(p).stat().st_size, k0, k1, kr, list(at), size, mask is not None, VERSION]).encode()).hexdigest()[:12] + '.json')
    if out.exists(): return dict(json.loads(out.read_text('utf8')), file=str(out))
    w = min(1280, i['w']) // 2 * 2; h = round(i['h'] * w / i['w'] / 2) * 2; c = Clip(p, w, h); G = [cv2.cvtColor(c.go(k), cv2.COLOR_BGR2GRAY) for k in range(k0, k1 + 1)]; c.close(); r = max(14., size * w / 2); n = len(G); z = kr - k0; P0 = np.array([at[0] * w, at[1] * h]); R = [None] * n; R[z] = (P0[0], P0[1], 1., 0., 1.); eye = lambda k: None if mask is None else (cv2.resize(mask(k + k0), (w, h)) > 128).astype(np.uint8) * 255
    q = int(min(r, 60)); y, x = int(P0[1]), int(P0[0]); first = G[z][max(0, y - q):y + q, max(0, x - q):x + q]; off = (x - max(0, x - q), y - max(0, y - q))
    for d in (1, -1):
        pos, s, rot, sure = P0.copy(), 1., 0., 1.; C = corners(G[z], pos, r, eye(z)); k = z; lost = 0; v = np.zeros(2)
        while 0 <= k + d < n:
            k += d; good = 0.; M = None
            if C is not None and len(C):
                g = (C + v).astype(np.float32).reshape(-1, 1, 2); N, st, _ = cv2.calcOpticalFlowPyrLK(G[k - d], G[k], C.astype(np.float32).reshape(-1, 1, 2), g.copy(), flags=cv2.OPTFLOW_USE_INITIAL_FLOW, **LK); Q, st2, _ = cv2.calcOpticalFlowPyrLK(G[k], G[k - d], N, None, **LK)
                e = np.linalg.norm(Q.reshape(-1, 2) - C, axis=1); ok = (st.ravel() > 0) & (st2.ravel() > 0) & (e < 1.); A, B = C[ok], N.reshape(-1, 2)[ok]; M, good = fit(A, B); good *= min(1, len(A) / 8)
                if M is None and len(A): v = np.median(B - A, 0); M = np.array([[1, 0, v[0]], [0, 1, v[1]]]); good = .3
            if M is not None and good > .15:
                new = M @ np.array([*pos, 1.]); v = new - pos; pos = new; ds = float(np.hypot(M[0, 0], M[1, 0])); s = min(6., max(.15, s * ds)); rot += float(np.degrees(np.arctan2(M[1, 0], M[0, 0]))); lost = 0
            else: pos = pos + v; v = v * .85; lost += 1
            # the first sight of the thing, turned and sized as it should look now, pulls the point back
            if first.size > 200 and lost < 12 and .4 < s < 2.5:
                W = 2 * q + 24; T = cv2.getRotationMatrix2D((float(off[0]), float(off[1])), -rot, s); T[:, 2] += np.array([q, q]) - off; look = cv2.warpAffine(first, T, (2 * q, 2 * q), borderMode=cv2.BORDER_REPLICATE)[q // 4:-(q // 4), q // 4:-(q // 4)]; X, Y = int(pos[0]) - W // 2, int(pos[1]) - W // 2
                if X > 0 and Y > 0 and X + W < w and Y + W < h and look.std() > 6:
                    res = cv2.matchTemplate(G[k][Y:Y + W, X:X + W], look, cv2.TM_CCOEFF_NORMED); _, best, _, l = cv2.minMaxLoc(res)
                    if best > .8: u = np.array([X + l[0] + look.shape[1] / 2, Y + l[1] + look.shape[0] / 2]); pos = pos + (u - pos) * (.35 if np.linalg.norm(u - pos) < 6 else 0.); sure = 1.
            inside = -.02 * w < pos[0] < 1.02 * w and -.02 * h < pos[1] < 1.02 * h; sure = min(1., sure * .7 + .3 * min(1, good * 1.6)) if inside else 0.; R[k] = (pos[0], pos[1], s, rot, sure if lost < 5 else 0.)
            if lost > 25 or not inside and np.abs(pos - (w / 2, h / 2)).max() > w: R[k] = (pos[0], pos[1], s, rot, 0.); break
            C = corners(G[k], pos, r * s, eye(k))
    known = [k for k in range(n) if R[k]]; F = np.array([R[k] or (*R[min(known, key=lambda j: abs(j - k))][:4], 0.) for k in range(n)], float)
    g = np.exp(-np.arange(-3, 4) ** 2 / 3.); pad = np.vstack([F[:1]] * 3 + [F] + [F[-1:]] * 3); S = F.copy()      # a calm hand, without hanging behind
    for j in range(4): S[:, j] = np.convolve(pad[:, j], g / g.sum(), 'valid')
    D = dict(fps=f, k0=k0, P=[[round(x / w, 5), round(y / h, 5), round(s, 4), round(r_, 2), round(q_, 2)] for x, y, s, r_, q_ in S]); out.parent.mkdir(parents=True, exist_ok=True); out.write_text(json.dumps(D), 'utf8'); return dict(D, file=str(out))


def outline(path, start, store):
    """The box of a cut-out thing in every picture, for labels at its top, bottom, left, right or middle."""
    out = pathlib.Path(store) / (pathlib.Path(path).stem + '_box.json')
    if out.exists(): return json.loads(out.read_text('utf8'))
    i = info(str(path)); c = Clip(str(path), 480, max(2, round(480 * i['h'] / i['w']))); n = round(i['dur'] * i['fps']); B = []; h = c.h if hasattr(c, 'h') else max(2, round(480 * i['h'] / i['w'])); was = (.4, .4, .6, .6)
    for k in range(max(1, n)):
        m = (c.go(k)[..., 0] > 128).astype(np.uint8); q = cv2.boundingRect(m); ok = q[2] * q[3] > 40; was = (q[0] / 480, q[1] / h, (q[0] + q[2]) / 480, (q[1] + q[3]) / h) if ok else was; B.append([*was, float(ok)])
    c.close(); F = np.array(B); g = np.exp(-np.arange(-4, 5) ** 2 / 8.); pad = np.vstack([F[:1]] * 4 + [F] + [F[-1:]] * 4)
    for j in range(4): F[:, j] = np.convolve(pad[:, j], g / g.sum(), 'valid')
    D = dict(fps=i['fps'], start=start, B=F.round(5).tolist()); out.write_text(json.dumps(D), 'utf8'); return D
def side(b, where): x0, y0, x1, y1 = b[:4]; return dict(top=((x0 + x1) / 2, y0), bottom=((x0 + x1) / 2, y1), left=(x0, (y0 + y1) / 2), right=(x1, (y0 + y1) / 2), middle=((x0 + x1) / 2, (y0 + y1) / 2))[where]


# ---- a flat thing: a screen, a poster, a wall
def order(P):
    """Corners as people give them, in any order, become: top left, top right, bottom right, bottom left."""
    P = np.array(P, float); c = P.mean(0); P = P[np.argsort(np.arctan2(P[:, 1] - c[1], P[:, 0] - c[0]))]; i = int(np.argmin(P.sum(1))); return np.roll(P, -i, 0)
def plane(p, t, quad, a, b, store, rim=.10):
    """Four corners [x, y] of a flat thing at second t of clip p, followed from second a to b. Every small corner on the thing and its rim keeps its place on the surface, so nothing drifts away. -> the four corners for every picture."""
    p = str(p); i = info(p); f = i['fps']; k0, k1 = max(0, int(a * f) - 1), min(int(i['dur'] * f) - 1, int(b * f) + 2); kr = min(k1, max(k0, round(t * f))); q0 = order(quad)
    out = pathlib.Path(store) / ('plane_' + hashlib.sha256(json.dumps([pathlib.Path(p).name, pathlib.Path(p).stat().st_size, k0, k1, kr, q0.tolist(), rim, 2]).encode()).hexdigest()[:12] + '.json')
    if out.exists(): return dict(json.loads(out.read_text('utf8')), file=str(out))
    w = min(1600, i['w']) // 2 * 2; h = round(i['h'] * w / i['w'] / 2) * 2; c = Clip(p, w, h); G = [cv2.cvtColor(c.go(k), cv2.COLOR_BGR2GRAY) for k in range(k0, k1 + 1)]; c.close(); n = len(G); z = kr - k0; Q0 = q0 * (w, h); R = [None] * n; R[z] = (Q0, 1.); mid = Q0.mean(0)
    def fresh(g, H, have=None):
        """New small corners on the surface; their place is kept as it was in the first picture."""
        m = np.zeros((h, w), np.uint8); P = cv2.perspectiveTransform(np.float32([(Q0 - mid) * (1 + 2 * rim) + mid]), H)[0]; cv2.fillConvexPoly(m, np.int32(np.round(P)), 255)
        if have is not None: [cv2.circle(m, (int(x), int(y)), 8, 0, -1) for x, y in have]
        q = cv2.goodFeaturesToTrack(g, 400, .006, 7, mask=m, blockSize=5); return (np.zeros((0, 2), np.float32),) * 2 if q is None else (q.reshape(-1, 2), cv2.perspectiveTransform(q.reshape(1, -1, 2), np.linalg.inv(H))[0])
    for d in (1, -1):
        H = np.eye(3); C, S = fresh(G[z], H); k = z; lost = 0
        while 0 <= k + d < n:
            k += d; good = 0.
            if len(C) >= 4:
                N, st, _ = cv2.calcOpticalFlowPyrLK(G[k - d], G[k], C.reshape(-1, 1, 2), None, **LK); B, st2, _ = cv2.calcOpticalFlowPyrLK(G[k], G[k - d], N, None, **LK); ok = (st.ravel() > 0) & (st2.ravel() > 0) & (np.linalg.norm(B.reshape(-1, 2) - C, axis=1) < .8); X, Y = N.reshape(-1, 2)[ok], S[ok]
                if len(X) >= 6:
                    M, inn = cv2.findHomography(Y, X, cv2.RANSAC, 2., maxIters=2000, confidence=.999)
                    if M is not None:
                        inn = inn.ravel() > 0; good = float(inn.mean()) * min(1, inn.sum() / 14); P = cv2.perspectiveTransform(np.float32([Q0]), M)[0]; area = cv2.contourArea(P.astype(np.float32)); was = cv2.contourArea(R[k - d][0].astype(np.float32))
                        if good > .2 and cv2.isContourConvex(P.astype(np.float32)) and .6 < area / max(1, was) < 1.6: H = M; C, S = X[inn], Y[inn]
                        else: good = 0.
            lost = 0 if good else lost + 1; R[k] = (cv2.perspectiveTransform(np.float32([Q0]), H)[0], good if lost < 6 else 0.)
            if lost > 20: break
            if len(C) < 160 and good: A, B = fresh(G[k], H, C); C, S = np.vstack([C, A]).astype(np.float32), np.vstack([S, B]).astype(np.float32)
    known = [k for k in range(n) if R[k]]; F = np.array([np.append(R[k][0] if R[k] else R[min(known, key=lambda j: abs(j - k))][0], R[k][1] if R[k] else 0.) for k in range(n)]); g = np.exp(-np.arange(-2, 3) ** 2 / 1.6); pad = np.vstack([F[:1]] * 2 + [F] + [F[-1:]] * 2)
    for j in range(8): F[:, j] = np.convolve(pad[:, j], g / g.sum(), 'valid')
    F[:, :8] /= np.tile([w, h], 4); D = dict(fps=f, k0=k0, Q=F.round(6).tolist()); out.parent.mkdir(parents=True, exist_ok=True); out.write_text(json.dumps(D), 'utf8'); return dict(D, file=str(out))
def corners_at(D, a):
    """The four corners at a second of the clip, and how sure."""
    x = min(len(D['Q']) - 1., max(0., a * D['fps'] - D['k0'])); i = int(x); g = x - i; q = np.array(D['Q'][i]) * (1 - g) + np.array(D['Q'][min(len(D['Q']) - 1, i + 1)]) * g; return q[:8].reshape(4, 2), q[8]
