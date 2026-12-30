"""depth.py: one photo becomes a room. A model says how near every place is, the photo is taken apart into sheets that go on behind each other, and the camera moves between them.
Model: Depth Anything V2 Small (Apache 2.0). The larger ones may not be used for films that earn money."""
import hashlib, pathlib
import cv2, numpy as np
import compose as C, matte
F4 = np.float32; URL = 'https://github.com/fabio-sim/Depth-Anything-ONNX/releases/download/v2.0.0/depth_anything_v2_vits_dynamic.onnx'


def box(x, r): return cv2.blur(x, (2 * r + 1, 2 * r + 1))
def guided(g, p, r, e):
    """The depth takes its edges from the photo."""
    mg, mp = box(g, r), box(p, r); a = (box(g * p, r) - mg * mp) / (box(g * g, r) - mg * mg + e); b = mp - a * mg; return box(a, r) * g + box(b, r)
def of(p, store):
    """Nearness 0 (far) to 1 (near) of a photo, as a 16 bit picture on the disk."""
    q = pathlib.Path(p); out = pathlib.Path(store) / ('depth_' + hashlib.sha256(f'{q.name} {q.stat().st_size} 2'.encode()).hexdigest()[:12] + '.png')
    if out.exists(): return out
    x = C.picture(str(p))[..., :3]; h, w = x.shape[:2]; k = 770 / max(h, w); mh, mw = max(14, round(h * k / 14) * 14), max(14, round(w * k / 14) * 14); s = matte.session(URL, 'the depth model (95 MB)', 4) if hasattr(matte, 'session') else None; D = 0
    for flip in (0, 1):      # seen twice, also mirrored: calmer edges
        y = cv2.resize(x[:, ::-1] if flip else x, (mw, mh), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)[..., ::-1].astype(F4) / 255; y = ((y - F4((.485, .456, .406))) / F4((.229, .224, .225))).transpose(2, 0, 1)[None]; d = s.run(None, {s.get_inputs()[0].name: y})[0][0]; D = D + (d[:, ::-1] if flip else d)
    a, b = np.percentile(D, [.5, 99.5]); D = np.clip((D - a) / max(1e-6, b - a), 0, 1).astype(F4); K = min(1., 1600 / max(h, w)); g = cv2.cvtColor(cv2.resize(x, (round(w * K), round(h * K)), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY).astype(F4) / 255; D = cv2.resize(D, (g.shape[1], g.shape[0]), interpolation=cv2.INTER_CUBIC); D = np.clip(guided(g, D, max(2, round(5 * K)), 1e-4), 0, 1)
    out.parent.mkdir(parents=True, exist_ok=True); cv2.imencode('.png', (D * 65535).astype(np.uint16))[1].tofile(str(out)); return out
def spread(x, m):
    """Fills what is not known (m = 0) from its surroundings, first closely, then widely."""
    x = x.astype(F4); m = m.astype(F4); X, M = [x * m[..., None]], [m]
    while min(M[-1].shape) > 3: X.append(cv2.resize(X[-1], None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)); M.append(cv2.resize(M[-1], None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA))
    y = X[-1] / np.maximum(M[-1], 1e-4)[..., None]; y = y if y.ndim == 3 else y[..., None]
    for a, b in zip(X[-2::-1], M[-2::-1]): up = cv2.resize(y, (b.shape[1], b.shape[0]), interpolation=cv2.INTER_LINEAR); up = up if up.ndim == 3 else up[..., None]; k = np.clip(b, 0, 1)[..., None]; a = a if a.ndim == 3 else a[..., None]; y = a + up * (1 - k)
    return y


class Deep:
    """x: the photo as it is shown; d: nearness in the same frame."""
    def __init__(s, x, d, sheets=5):
        s.h, s.w = x.shape[:2]; d = cv2.resize(d, (s.w, s.h), interpolation=cv2.INTER_LINEAR); s.mid = float(np.median(d)); e = cv2.GaussianBlur(cv2.morphologyEx(d, cv2.MORPH_GRADIENT, np.ones((5, 5), np.uint8)), (0, 0), 2); hist, _ = np.histogram(d, 64, (0, 1), weights=e); hist = np.convolve(np.pad(hist, 3, 'edge'), np.ones(7) / 7, 'valid'); hist = hist / max(hist.max(), 1e-6); T = []
        for i in np.argsort(-hist):      # sheets part where the photo has its steps in depth
            v = (i + .5) / 64
            if hist[i] < .12 or len(T) >= sheets - 1: break
            if .04 < v < .97 and all(abs(v - u) > .13 for u in T): T.append(v)
        s.T = sorted(T); s.S = []; r = max(2, s.w // 420); K = np.ones((2 * r + 1, 2 * r + 1), np.uint8)
        step = cv2.dilate((cv2.morphologyEx(d, cv2.MORPH_GRADIENT, K) > .055).astype(np.uint8), K, iterations=3)
        for i in range(len(s.T) + 1):
            lo, hi = s.T[i - 1] if i else -1, s.T[i] if i < len(s.T) else 2; far = d < hi
            if i < len(s.T):
                m = np.where(step > 0, cv2.erode(far.astype(np.uint8), K, iterations=2), (d < hi + .07).astype(np.uint8)).astype(F4);      # on a smooth floor the sheets overlap, at a real edge the photo is filled behind it
                q = spread(np.dstack([x, d[..., None] * 255]), m); c = np.where(m[..., None] > .5, x, q[..., :3]); c = np.clip(c, 0, 255).astype(np.uint8); dd = np.where(m > .5, d, np.minimum(q[..., 3] / 255, hi + .07)).astype(F4)
            else: c, dd = x, d
            a = None if not i else cv2.GaussianBlur((d >= lo).astype(F4), (0, 0), max(.8, r * .55))
            s.S.append((c, cv2.GaussianBlur(dd, (0, 0), 1.2), a))
        y, z = np.mgrid[0:s.h, 0:s.w].astype(F4); s.gx, s.gy = z, y
    def at(s, sx, sy, zoom, blur=None):
        """sx, sy: how far the nearest things move against the farthest, part of the width; zoom: the camera goes in; blur: [nearness that is sharp, strength]."""
        X = None; W = s.w
        for c, d, a in s.S:
            mx, my = s.gx, s.gy
            for _ in range(3):
                q = cv2.remap(d, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) - s.mid; k = 1 / (1 + zoom * (.45 + q)); mx = (s.gx - s.w / 2) * k + s.w / 2 - q * sx * W; my = (s.gy - s.h / 2) * k + s.h / 2 - q * sy * W
            y = cv2.remap(c, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
            if blur: f = abs(float(np.median(d[a > .5]) if a is not None and (a > .5).any() else np.median(d)) - blur[0]) * blur[1] * W * .012; y = cv2.GaussianBlur(y, (0, 0), f) if f > .4 else y
            if X is None: X = y; continue
            m = cv2.remap(a, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); m = (cv2.GaussianBlur(m, (0, 0), f) if blur and f > .4 else m); m3 = cv2.merge([(m * 255).astype(np.uint8)] * 3); X = cv2.add(cv2.multiply(X, 255 - m3, scale=1 / 255), cv2.multiply(y, m3, scale=1 / 255))
        return X
