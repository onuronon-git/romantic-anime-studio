"""Cuts things out. People in films: RobustVideoMatting (GPL-3.0: free for films, also for earning money; do not build it into closed software). Things and people in photos, and key pictures of moving things: BiRefNet (MIT). The thing under a point: Segment Anything (Apache 2.0). All are loaded once from their GitHub pages."""
import hashlib, os, pathlib, subprocess, time
import cv2
import numpy as np
import words as W
from compose import Clip, info, picture
RVM = 'https://github.com/PeterL1n/RobustVideoMatting/releases/download/v1.0.0/rvm_mobilenetv3_fp32.onnx'; BIREF = 'https://github.com/danielgatis/rembg/releases/download/v0.0.0/BiRefNet-general-bb_swin_v1_tiny-epoch_232.onnx'
FINE = 'https://github.com/ZhengPeng7/BiRefNet/releases/download/v1/BiRefNet-matting-epoch_100.onnx'; SAM = 'https://github.com/danielgatis/rembg/releases/download/v0.0.0/vit_b-'; VERSION = '_2'      # a new way of cutting out gets a new number, old cut-outs are then made again
FLOW = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); F4_ = np.float32
def session(url, say, threads=4):
    try: import onnxruntime as O
    except ImportError: raise SystemExit('For cutting out: python -m pip install onnxruntime')
    o = O.SessionOptions(); o.intra_op_num_threads = threads; o.enable_cpu_mem_arena = o.enable_mem_pattern = False; return O.InferenceSession(str(W.fetch(url, W.MODELS / url.split('/')[-1], say)), o, providers=['CPUExecutionProvider'])
def name(p, *k): p = pathlib.Path(p); return hashlib.sha256(f'{p.name}{p.stat().st_size}{k}'.encode()).hexdigest()[:12]


def place(p, a, b, store): f = info(str(p))['fps']; k0, k1 = max(0, int(a * f) - 2), int(b * f) + 3; return store / f'person_{name(p, k0, k1)}.mkv', k0, k1, f
def kept(p, a, b, store): return place(p, a, b, store)[0].exists()
def models(): W.fetch(RVM, W.MODELS / RVM.split('/')[-1], 'the cut-out model for people (15 MB)')
def person(p, a, b, store, threads=4):
    """The mask of the person from second a to b as a small gray film. Kept, so it is calculated only once."""
    i = info(str(p)); out, k0, k1, f = place(p, a, b, store)
    if out.exists(): return str(out), k0 / f
    w = min(1280, i['w']); h = round(i['h'] * w / i['w'] / 2) * 2; w = w // 2 * 2; S = session(RVM, 'the cut-out model for people (15 MB)', threads); c = Clip(str(p), w, h); r = [np.zeros((1, 1, 1, 1), np.float32)] * 4; ratio = np.array([min(1., 512 / max(w, h))], np.float32); t = out.with_suffix('.part.mkv')
    q = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'gray', '-s', f'{w}x{h}', '-r', str(f), '-i', '-', '-c:v', 'ffv1', str(t)], stdin=subprocess.PIPE)
    for lap in (0, 1):      # the first pictures twice, so that the model knows the person from the start
        for k in range(k0, min(k1, k0 + 12) if lap == 0 else k1):
            x = c.go(k)[..., ::-1].astype(np.float32).transpose(2, 0, 1)[None] / 255; _, pha, *r = S.run(None, dict(src=x, r1i=r[0], r2i=r[1], r3i=r[2], r4i=r[3], downsample_ratio=ratio))
            if lap: m = np.clip((pha[0, 0] - .04) / .92, 0, 1); q.stdin.write((m * 255).astype(np.uint8).tobytes())
    c.close(); q.stdin.close(); q.wait(); t.replace(out); return str(out), k0 / f


def model():
    """The careful model needs 8 GB of free memory and 1 GB on the disk; a small computer takes the small one."""
    try: free = int(next(l for l in open('/proc/meminfo') if 'MemAvailable' in l).split()[1]) / 1e6
    except (OSError, StopIteration):
        try: import ctypes; q = type('M', (ctypes.Structure,), dict(_fields_=[('n', ctypes.c_ulong), ('load', ctypes.c_ulong)] + [(k, ctypes.c_ulonglong) for k in 'abcdefg']))(); q.n = ctypes.sizeof(q); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(q)); free = q.b / 1e9
        except Exception: free = 16
    return FINE if free > 8.2 and os.environ.get('ONURONON_CUT', 'fine') != 'small' else BIREF


class Eye:
    """Finds the main thing of a picture. Opened once for many pictures."""
    def __init__(s, small=False): s.url = BIREF if small else model(); s.S = session(s.url, 'the cut-out model (973 MB)' if s.url == FINE else 'the small cut-out model (214 MB)')
    def __call__(s, x):
        h, w = x.shape[:2]; y = cv2.resize(x, (1024, 1024), interpolation=cv2.INTER_AREA)[..., ::-1].astype(np.float32) / 255; y = ((y - (.485, .456, .406)) / (.229, .224, .225)).astype(np.float32).transpose(2, 0, 1)[None]; m = s.S.run(None, {s.S.get_inputs()[0].name: y})[-1].squeeze().astype(np.float32)
        if m.min() < -.01 or m.max() > 1.01: m = 1 / (1 + np.exp(-m))
        return np.clip(cv2.resize(m, (w, h), interpolation=cv2.INTER_CUBIC), 0, 1)


class Finger:
    """The thing under a point, or inside a box: Segment Anything (Apache 2.0). Points and boxes are parts of the picture, 0 to 1."""
    def __init__(s): s.E = session(SAM + 'encoder-quant.onnx', 'the model for points (100 MB)'); s.D = session(SAM + 'decoder-quant.onnx', 'the model for points (9 MB)')
    def see(s, x):
        s.hw = h, w = x.shape[:2]; s.k = 1024 / max(h, w); y = cv2.resize(x, (round(w * s.k), round(h * s.k)), interpolation=cv2.INTER_AREA)[..., ::-1].astype(np.float32); y = (y - (123.675, 116.28, 103.53)) / (58.395, 57.12, 57.375); q = np.zeros((1024, 1024, 3), np.float32); q[:y.shape[0], :y.shape[1]] = y; s.e = s.E.run(None, {s.E.get_inputs()[0].name: q.transpose(2, 0, 1)[None]})[0]; return s
    def at(s, yes=(), no=(), box=None):
        h, w = s.hw; P = [(x * w * s.k, y * h * s.k, 1) for x, y in yes] + [(x * w * s.k, y * h * s.k, 0) for x, y in no] + ([(box[0] * w * s.k, box[1] * h * s.k, 2), (box[2] * w * s.k, box[3] * h * s.k, 3)] if box else [(0, 0, -1)]); P = np.array(P, np.float32)
        m = s.D.run(['masks'], dict(image_embeddings=s.e, point_coords=P[None, :, :2], point_labels=P[None, :, 2], mask_input=np.zeros((1, 1, 256, 256), np.float32), has_mask_input=np.zeros(1, np.float32), orig_im_size=np.array([h, w], np.float32)))[0]; return (m[0, 0] > 0).astype(np.uint8)
grown = lambda m, r: (cv2.distanceTransform((m == 0).astype(np.uint8), cv2.DIST_L2, 3) <= r).astype(np.uint8)
shrunk = lambda m, r: (cv2.distanceTransform((m > 0).astype(np.uint8), cv2.DIST_L2, 3) > r).astype(np.uint8)
def solid(a, r):
    """Inside a thing nothing is half transparent, far outside nothing is left."""
    m = (a > .5).astype(np.uint8); n, L, S, _ = cv2.connectedComponentsWithStats(m)
    if n > 2: big = S[1:, 4].max(); m = np.isin(L, [i for i in range(1, n) if S[i, 4] > .02 * big]).astype(np.uint8)
    a = np.where(shrunk(m, r) > 0, 1., a); return np.where(grown(m, r) > 0, a, 0.).astype(np.float32)
def doubt(a):
    """How much of the outline is a guess: half transparent area beside the length of the outline, 0 good to 1 bad."""
    m = (a > .5).astype(np.uint8); n = sum(len(c) for c in cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]); return float(((a > .12) & (a < .88)).sum() / max(1, n) / max(1., a.shape[1] / 320))


def holes(m):
    """Closed holes inside a mask, as a part of the thing: a gap under an arm is small, a missing back is not."""
    o = np.pad((m > .5).astype(np.uint8), 1); C_ = cv2.findContours(o, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE); return 0. if C_[1] is None else sum(cv2.contourArea(c) for c, h in zip(C_[0], C_[1][0]) if h[3] >= 0) / max(40., float(o.sum()))
def dark(x):
    """A thing lit in front of black (space, a stage, night): the model gets a brighter copy, or it loses the shadow side."""
    return float(np.median(x)) < 26
def lift(x): return (255 * (np.arange(256) / 255) ** .45).astype(np.uint8)[x]
def body(a):
    """The shadow side of a thing in front of black belongs to it: what the lit parts enclose is filled."""
    h, w = a.shape; r = max(3, w // 70); o = np.pad((a > .2).astype(np.uint8), r + 2); o = 1 - grown(1 - grown(o, r), r); C_ = cv2.findContours(o, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]; big = max(map(cv2.contourArea, C_), default=0); f = np.zeros_like(o)
    for c in C_:
        if cv2.contourArea(c) > .02 * big: cv2.drawContours(f, [c], -1, 1, -1)
    f = f[r + 2:-r - 2, r + 2:-r - 2]; return np.maximum(np.clip(a * 1.6, 0, 1), cv2.GaussianBlur(shrunk(f, 1).astype(np.float32), (0, 0), 1.2))
def photo(p, store=None, trim=False, warn=False, keep=(), drop=(), eye=None):
    """A photo with everything but its main thing made transparent: PNG. keep, drop: points [x, y] or boxes [left, top, right, bottom] on things that must stay or go."""
    p = pathlib.Path(p); keep, drop = list(keep or ()), list(drop or ()); out = (store or p.parent) / f"{p.stem}_cut{'_' + name(p, keep, drop) if keep or drop else ''}{VERSION}.png"
    if out.exists() and out.stat().st_mtime > p.stat().st_mtime: return str(out)
    print(f'  cutting out {p.name} ...', flush=True); x = picture(str(p))[..., :3]; h, w = x.shape[:2]; s = min(1, 2600 / max(h, w)); x = cv2.resize(x, None, fx=s, fy=s, interpolation=cv2.INTER_AREA) if s < 1 else x; h, w = x.shape[:2]; E = eye or Eye(); night = dark(x); y = lift(x) if night else x; a = E(y); sel = None
    if keep or drop:
        F = Finger().see(y)
        if keep:
            sel = np.zeros((h, w), np.uint8)
            for q in keep: sel |= F.at([q], drop) if len(q) == 2 else F.at((), drop, q)
            near = grown(sel, max(4, w // 90)); a = np.where(sel & shrunk(sel, 3), np.maximum(a, .97), a) * near
        for q in drop:
            m = F.at([q], [v for v in keep if len(v) == 2]) if len(q) == 2 else F.at((), (), q)
            if m.mean() < .5: b = cv2.GaussianBlur(grown(m, max(2, w // 500)).astype(np.float32), (0, 0), max(1., w / 1400)); a = a * (1 - np.clip(b * 1.3, 0, 1))
    if (a > .5).mean() < .01: raise SystemExit(f'{p.name}: the cut-out finds no main thing in this photo, nothing would be seen. Name it with a point ("keep": [[x, y]]), use the photo with a frame (torn, border, feather), or take a photo of one person or one object.')
    if s < 1 or max(h, w) > 1300:      # a closer look at the outline, in two or three windows
        X, Y, W_, H_ = cv2.boundingRect((a > .5).astype(np.uint8)); m = round(.06 * max(W_, H_)); X0, Y0, X1, Y1 = max(0, X - m), max(0, Y - m), min(w, X + W_ + m), min(h, Y + H_ + m); tall = Y1 - Y0 > X1 - X0; L = Y1 - Y0 if tall else X1 - X0; b = min(L, round(.62 * L)); r = max(4, w // 130); hard = (a > .5).astype(np.uint8); band = (grown(hard, r) - shrunk(hard, r)) > 0; N, G = np.zeros((h, w), np.float32), np.full((h, w), 1e-4, np.float32)
        for t in (0, L - b):
            v = (slice(Y0 + t, Y0 + t + b), slice(X0, X1)) if tall else (slice(Y0, Y1), slice(X0 + t, X0 + t + b)); q = E(y[v]); f = np.ones(q.shape, np.float32); n = max(8, round(.12 * b)); ramp = np.minimum(np.arange(b) + 1, n) / n; ramp = np.minimum(ramp if t else 1, ramp[::-1] if not t else 1).astype(np.float32); f *= ramp[:, None] if tall else ramp[None]; N[v] += q * f; G[v] += f
        q = N / G; ok = band & (np.abs(q - a) < .6) & (G > .5); a = np.where(ok, q, a)
    if night: a = body(a)
    a = solid(a, max(4, w // 170)); a = np.clip((a - .05) / .9, 0, 1); d = max(doubt(a), 6 * holes(a))
    if d > .9: print(f'  CAREFUL: the outline of {p.name} is a guess in many places, or it has holes ({d:.1f}). Look at {out}; help with points "keep" and "drop", or use a frame.')
    try: from pymatting import estimate_foreground_ml as fore; c = np.clip(fore(x[..., ::-1] / 255., a.astype(np.float64))[..., ::-1] * 255, 0, 255).astype(np.uint8)
    except ImportError: c = clean(x, a)
    cv2.imencode('.png', np.dstack([c, (a * 255).astype(np.uint8)]), [cv2.IMWRITE_PNG_COMPRESSION, 3])[1].tofile(str(out)); return str(out)


def thing_place(p, a, b, store, keep, drop, when): f = info(str(p))['fps']; k0, k1 = max(0, int(a * f) - 2), int(b * f) + 3; return store / f'thing_{name(p, k0, k1, keep, drop, when)}{VERSION}.mkv', k0, k1, f
def flow(A, B): return FLOW.calc(A, B, None)
def moved(m, f):
    h, w = m.shape; g = cv2.resize(f, (w, h)) * F4_(w / f.shape[1]) if f.shape[1] != w else f; y, x = np.mgrid[0:h, 0:w].astype(np.float32); return cv2.remap(m, x + g[..., 0], y + g[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
def way(Q):
    """How far the changing part of the picture travels, counted in its own size: a car that crosses the road 4, a person who walks away from the camera .1 (the back of that person never changes, so stillness says nothing)."""
    c, z = [], []
    for q in Q:
        y, x = np.nonzero(q)
        if len(y) > 50: c.append((np.median(x), np.median(y))); z.append(max(np.ptp(np.percentile(x, (10, 90))), np.ptp(np.percentile(y, (10, 90)))))
    return float(np.hypot(*np.ptp(np.percentile(c, (10, 90), axis=0), axis=0)) / max(4., np.median(z))) if len(c) > 3 else 0.
def thing(p, a, b, store, keep=(), drop=(), when=None, step=.34, say=True):
    """Rotoscoping: the mask of the main thing (or of the thing under the points `keep`, seen at second `when`) in a moving clip, as a small gray film.
    Key pictures are cut out by the model; between them the mask moves with the picture, from both sides, and settles on the edges. For people the outline of the hair comes from the people model."""
    out, k0, k1, f = thing_place(p, a, b, store, list(keep), list(drop), when)
    if out.exists(): return str(out), k0 / f
    cv2.setNumThreads(os.cpu_count() or 4); i = info(str(p)); k1 = min(k1, int(i['dur'] * f)); w = min(1280, i['w']) // 2 * 2; h = round(i['h'] * w / i['w'] / 2) * 2; c = Clip(str(p), w, h); X = [cv2.imencode('.jpg', c.go(k), [1, 95])[1] for k in range(k0, k1)]; c.close(); n = len(X); pic = lambda k: cv2.imdecode(X[k], 1); sw = min(640, w); sh = round(h * sw / w); G = [cv2.resize(cv2.cvtColor(pic(k), cv2.COLOR_BGR2GRAY), (sw, sh), interpolation=cv2.INTER_AREA) for k in range(n)]
    ref = min(n - 1, max(0, round((when if when is not None else (a + b) / 2) * f) - k0)); j = max(2, round(step * f)); K = sorted({ref} | set(range(ref, n, j)) | set(range(ref, -1, -j)) | {0, n - 1})
    if say: T0 = time.time(); print(f'  cutting the moving thing out of {pathlib.Path(p).name}: {n} pictures, {len(K)} of them by the model ...', flush=True)
    # a camera that stands still: what never moves cannot belong to a thing that travels (tracks on the road, a chair)
    t0, t1 = max(0., a - 5), min(i['dur'], b + 5); r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t0), '-t', str(t1 - t0), '-i', str(p), '-vf', f'fps={30 / max(.5, t1 - t0):.4f},scale={sw}:{sh}:flags=area', '-an', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'], capture_output=True).stdout; z = sw * sh * 3; q = list(np.frombuffer(r[:len(r) // z * z], np.uint8).reshape(-1, sh, sw, 3)) or [cv2.resize(pic(0), (sw, sh))]; mid_ = np.median(np.stack(q), 0).astype(np.uint8); far = lambda x: (cv2.absdiff(x, mid_).max(2) > 24).astype(np.uint8); Q_ = [shrunk(far(x), 1) for x in q]; part = float(np.mean([x.mean() for x in Q_])); travels = .0008 < part < .2 and float(np.max(Q_, 0).mean()) > 2.2 * part and way(Q_) > 1.2; del q, Q_, r
    def alive(k, m):
        if not travels: return m
        o = grown(far(cv2.resize(pic(k), (sw, sh), interpolation=cv2.INTER_AREA)), max(2, sw // 100)); o = grown(shrunk(o, max(2, sw // 100) - 1), 1); o = cv2.GaussianBlur(cv2.resize(o.astype(np.float32), (w, h)), (0, 0), 2); return m * np.clip(o * 1.6, 0, 1)
    E, F = Eye(small=len(K) > 6 and not os.environ.get('ONURONON_CUT') == 'fine'), None; M = {}
    def sure(k, m, was):
        """One key mask, held against the mask that came from the neighbour."""
        nonlocal F
        if was is None and not keep:      # the body of the thing, without far thin marks
            o = (m > .5).astype(np.uint8); r = max(3, w // 170); core = grown(shrunk(o, r), r); n, L, S, _ = cv2.connectedComponentsWithStats(core); big = S[1:, 4].max() if n > 1 else 0
            return m * grown(np.isin(L, [i for i in range(1, n) if S[i, 4] > .25 * big]).astype(np.uint8), 4 * r) if big else m
        if was is None and all(len(v) == 2 and m[min(h - 1, int(v[1] * h)), min(w - 1, int(v[0] * w))] > .5 for v in keep):      # the model sees it: only the parts under the points stay
            o = (m > .5).astype(np.uint8); r = max(3, w // 170); core = shrunk(o, r); core = grown(core, r) & o; L = cv2.connectedComponents(core)[1]; ids = {int(L[min(h - 1, int(v[1] * h)), min(w - 1, int(v[0] * w))]) for v in keep} - {0}
            if ids: return m * grown(np.isin(L, list(ids)).astype(np.uint8), 4 * r)
        if F is None: F = Finger()
        if was is None: F.see(pic(k)); q = np.zeros((h, w), np.uint8); [np.bitwise_or(q, F.at([v] if len(v) == 2 else (), drop, None if len(v) == 2 else v), out=q) for v in keep]
        else:
            o = (was > .5).astype(np.uint8); hit = ((m > .5) & (o > 0)).sum() / max(1, o.sum()); extra = ((m > .5) & (grown(o, max(6, w // 30)) == 0)).sum() / max(1, o.sum())
            if hit > .82 and extra < .12: return m * grown(o, max(6, w // 30))
            x, y, bw, bh = cv2.boundingRect(o)
            if bw * bh < 60: return np.zeros_like(m)
            D = cv2.distanceTransform(o, cv2.DIST_L2, 5); _, _, _, mid = cv2.minMaxLoc(D); F.see(pic(k)); g = .04; q = F.at([(mid[0] / w, mid[1] / h)], (), (max(0, x / w - g * bw / w), max(0, y / h - g * bh / h), min(1, (x + bw) / w + g * bw / w), min(1, (y + bh) / h + g * bh / h)))
            if not .55 < (q & o).sum() / max(1, (q | o).sum()): return was
        z = grown(q, max(3, w // 160)); both = m * z; return np.maximum(both, cv2.GaussianBlur(q.astype(np.float32), (0, 0), 1.2)) if (both > .5).sum() < .9 * q.sum() else both
    M[ref] = sure(ref, alive(ref, E(pic(ref))), None)
    for side in ([k for k in K if k > ref], [k for k in K if k < ref][::-1]):
        old = ref
        for k in side:
            m = M[old]; d = 1 if k > old else -1
            for q in range(old + d, k + d, d): m = moved(m, flow(G[q], G[q - d]))
            M[k] = sure(k, alive(k, E(pic(k))), m); old = k
    del E, F; A = [None] * n; say and print(f'    key pictures {time.time() - T0:.0f} s', flush=True)
    for k, k2 in zip(K, K[1:]):
        L, R = {k: M[k]}, {k2: M[k2]}
        for q in range(k + 1, k2): L[q] = moved(L[q - 1], flow(G[q], G[q - 1]))
        for q in range(k2 - 1, k, -1): R[q] = moved(R[q + 1], flow(G[q], G[q + 1]))
        for q in range(k, k2 + 1): u = (q - k) / (k2 - k); A[q] = L[k] if q == k else R[k2] if q == k2 else L[q] * (1 - u) + R[q] * u
    if len(K) == 1: A[0] = M[K[0]]
    hair = None
    try: r, r0 = person(p, a, b, store); hc = Clip(r, w, h); hair = [hc.go(k)[..., 0].astype(np.float32) / 255 for k in range(n)]; hc.close()
    except SystemExit: pass
    if hair:      # is the thing a person? then the people model gives the finer outline
        q = np.mean([((hair[k] > .5) & (M[k] > .5)).sum() / max(1, ((hair[k] > .5) | (M[k] > .5)).sum()) for k in K]); hair = hair if q > .75 else None
    t = out.with_suffix('.part.mkv'); P = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'gray', '-s', f'{w}x{h}', '-r', str(f), '-i', '-', '-c:v', 'ffv1', str(t)], stdin=subprocess.PIPE); was = None; r = max(3, w // 240)
    for k in range(n):
        m = alive(k, A[k]); g = cv2.cvtColor(pic(k), cv2.COLOR_BGR2GRAY).astype(np.float32) / 255; m = np.clip(edge(g, m, r, 4e-4), 0, 1)
        if hair: o = (m > .5).astype(np.uint8); m = np.where(shrunk(o, r) > 0, 1., np.where(grown(o, 3 * r) > 0, np.maximum(hair[k], m * .4 * (hair[k] > .02)), 0)).astype(np.float32)
        m = solid(m, 3 * r); m = np.clip((m - .1) / .8, 0, 1)
        if was is not None: q = np.clip(moved(was, flow(G[k], G[k - 1])), 0, 1); m = np.where(np.abs(q - m) < .45, .62 * m + .38 * q, m)      # a calm outline
        was = m; P.stdin.write((m * 255).astype(np.uint8).tobytes())
    P.stdin.close(); P.wait(); t.replace(out); cv2.setNumThreads(1); say and print(f'    done {time.time() - T0:.0f} s', flush=True); return str(out), k0 / f
def edge(g, a, r, e):
    """The mask follows the edges of the photo (guided filter)."""
    B = lambda q: cv2.blur(q, (2 * r + 1, 2 * r + 1)); mg, ma = B(g), B(a); k = (B(g * a) - mg * ma) / (B(g * g) - mg * mg + e); return B(k) * g + B(ma - k * mg)
def clean(x, a):
    """At a soft edge the colour of the old background is replaced by the colour of the thing, so no light rim stays."""
    s = (a > .92).astype(np.float32); f = x.astype(np.float32); n, d = f * s[..., None], s.copy(); o = f.copy(); todo = a < .92
    for r in (5, 15, 45): q = cv2.blur(n, (r, r)); w = cv2.blur(d, (r, r)); m = todo & (w > .02); o[m] = q[m] / w[m][:, None]; todo &= ~m
    return np.clip(o, 0, 255).astype(np.uint8)
