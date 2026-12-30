#!/usr/bin/env python3
"""From real photos to a character the engine can animate. Everything here is free and runs on this computer.

  person.py find NAME "search words"        download free-to-use portraits (scripts/scout_media.py) and scan them
  person.py scan NAME PHOTO_VIDEO_OR_FOLDER ...   find the face in every photo and video, choose the best picture per angle, measure
                                            the face (a side view the detector cannot see: put "profile" or "side" in the file name)
  person.py draw NAME [--with local|antigravity] [--parts head,torso] [--clothes "..."] [--tries 3]
                                            local: the free model on this computer (tools/draw_model.py)
                                            antigravity: writes the exact orders for its image tool, you save the results
  person.py pick NAME                       judge all drawings by angle, likeness and framing, keep the best of each view
  person.py rig NAME                        cut out, place all face points, write character.json and the clean plates
The folder pattern/ gives framing and line style, and its points show where points belong. It is no character of a film, so any folder in characters/ may be deleted."""
import sys, json, pathlib, argparse, subprocess, shutil
import numpy as np, cv2
HERE = pathlib.Path(__file__).resolve().parent; ENG = HERE.parent; CH = ENG / 'characters'; BASE = ENG / 'pattern'
VIEWS = ('front', 'three_quarter', 'profile'); H = 1376
LM = None; EARS = {}; FACE_CM = 12.0


def face_mesh(bgr):
    """478 face points in pixels (x, y, z) and the turn angle, or None. Small faces are searched for in enlarged parts."""
    global LM
    import mediapipe as mp
    from mediapipe.tasks import python as P
    from mediapipe.tasks.python import vision as V
    if LM is None:
        LM = V.FaceLandmarker.create_from_options(V.FaceLandmarkerOptions(base_options=P.BaseOptions(model_asset_buffer=(ENG / 'models' / 'face_landmarker.task').read_bytes()), num_faces=4, output_facial_transformation_matrixes=True, min_face_detection_confidence=.3))
    h, w = bgr.shape[:2]; boxes = [(0, 0, w, h)]
    for f in (.6, .4):
        a, b = int(w * f), int(h * f); boxes += [(x, y, a, b) for y in (0, (h - b) // 2, h - b) for x in (0, (w - a) // 2, w - a)]
    for x, y, a, b in boxes:
        part = bgr[y:y + b, x:x + a]; k = min(1, 1400 / max(a, b)); part = cv2.resize(part, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else part
        r = LM.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(part[..., ::-1])))
        if r.face_landmarks:
            i = max(range(len(r.face_landmarks)), key=lambda i: np.ptp([p.y for p in r.face_landmarks[i]])); m = r.facial_transformation_matrixes[i]
            return np.array([[p.x * a + x, p.y * b + y, p.z * a] for p in r.face_landmarks[i]]), float(np.degrees(np.arctan2(m[0, 2], m[2, 2]))), m[:3, :3]
    return None


def view_of(yaw):      # the detector reports about half of a drawn turn; these limits were measured on photos and drawings
    return 'front' if abs(yaw) < 9 else 'three_quarter' if abs(yaw) < 31 else 'profile'


def ratios(mesh):
    """Shape of a face without its size and turn: what makes a person recognisable in a line drawing."""
    p, _, R = mesh; q = (p * [1, -1, -1]) @ R; d = lambda a, b: float(np.linalg.norm(q[a, :2] - q[b, :2])); w = d(234, 454)
    return {'face_height': d(10, 152) / w, 'eye_distance': d(468, 473) / w, 'eye_width': (d(33, 133) + d(263, 362)) / 2 / w, 'nose_length': d(168, 2) / w, 'nose_width': d(98, 327) / w, 'mouth_width': d(61, 291) / w, 'lip_height': d(0, 17) / w, 'jaw_width': d(172, 397) / w, 'chin': d(17, 152) / w, 'brow_height': (d(105, 159) + d(334, 386)) / 2 / w}


def unlike(a, b): return float(np.mean([abs(np.log(a[k] / b[k])) for k in a]))


def read(f, back=(214, 214, 214)):
    im = cv2.imdecode(np.fromfile(str(f), np.uint8), cv2.IMREAD_UNCHANGED)
    if im is None: return None
    if im.ndim == 2: im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGR)
    if im.shape[2] == 4: a = im[..., 3:] / 255.; im = (im[..., :3] * a + np.array(back) * (1 - a)).astype(np.uint8)
    return im


def write(f, im): f = pathlib.Path(f); f.parent.mkdir(parents=True, exist_ok=True); cv2.imencode(f.suffix, im)[1].tofile(str(f))


# ---------------------------------------------------------------- scan
PHOTO = ('.jpg', '.jpeg', '.png', '.webp', '.tif'); VIDEO = ('.mp4', '.mov', '.webm', '.mkv', '.avi', '.m4v', '.ogv'); IDEAL = {'front': 0, 'three_quarter': 21, 'profile': 41}


def pictures(f, most=150):
    """The picture of a photo, or pictures spread evenly over a video."""
    if f.suffix.lower() in PHOTO: yield f.name, read(f); return
    c = cv2.VideoCapture(str(f)); n = int(c.get(cv2.CAP_PROP_FRAME_COUNT)); fps = c.get(cv2.CAP_PROP_FPS) or 25; step = max(1, round(fps / 4), -(-n // most)); i = 0
    while c.grab():
        if i % step == 0:
            ok, im = c.retrieve()
            if ok: yield f'{f.name} at {i / fps:.1f} s', im
        i += 1
    c.release()


def scan(name, sources):
    files = [f for s in map(pathlib.Path, sources) for f in (sorted(s.rglob('*')) if s.is_dir() else [s]) if f.suffix.lower() in PHOTO + VIDEO]
    d = CH / name; found = []; top = {}; side = None; seen = 0
    for f in files:
        for label, im in pictures(f):
            seen += 1; m = im is not None and face_mesh(im)
            if not m:
                if f.suffix.lower() in PHOTO:
                    named = im is not None and any(w in f.stem.lower() for w in ('profile', 'side')); side = im if named and side is None else side; print(f"  {'side view by name' if named else 'no face found    '} {label}")
                continue
            p, yaw, _ = m; h = float(np.ptp(p[:, 1])); x, y = p[:, 0].mean(), p[:, 1].mean(); c = im[int(max(0, y - h * .5)):int(y + h * .5), int(max(0, x - h * .4)):int(x + h * .4)]
            k = 300 / max(1, c.shape[0]); sharp = float(cv2.Laplacian(cv2.cvtColor(cv2.resize(c, None, fx=k, fy=k), cv2.COLOR_BGR2GRAY), cv2.CV_64F).var()); v = view_of(yaw)
            q = {'file': label, 'view': v, 'yaw': round(yaw, 1), 'face_px': round(h), 'sharp': round(sharp), 'score': min(h, 700) / 700 + min(sharp, 800) / 1600 - abs(abs(yaw) - IDEAL[v]) / 40, 'mesh': m, 'im': im}
            if v not in top or q['score'] > top[v]['score']:
                if v in top: top[v]['im'] = None      # keep only the best picture of each angle in memory
                top[v] = q
            else: q['im'] = None
            found.append(q)
            if f.suffix.lower() in PHOTO: print(f"  {v:14s} turn {yaw:4.0f}  face {h:5.0f} px  {label}")
    if not found: sys.exit('No usable face. Add a photo where the face is larger or turned less.')
    best = top
    for v, q in best.items():
        p = q['mesh'][0]; h = np.ptp(p[:, 1]); x, y = p[:, 0].mean(), p[:, 1].mean(); im = q['im']; H0, W0 = im.shape[:2]
        c = im[int(max(0, y - h * 1.15)):int(min(H0, y + h * 1.05)), int(max(0, x - h * .95)):int(min(W0, x + h * .95))]; k = min(1, 1100 / c.shape[0]); c = cv2.resize(c, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else c
        if q['yaw'] < -9 and v != 'front': c = c[:, ::-1]                 # all drawings look to the right
        write(d / 'reference' / f'{v}.png', c)
    if side is not None and 'profile' not in best:
        k = min(1, 1100 / side.shape[0]); side = cv2.resize(side, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); write(d / 'reference' / 'profile.png', side); best = {**best, 'profile': {'file': 'side view by name'}}
    # face shape: middle value over all photos, frontal ones count most
    use = sorted(found, key=lambda q: abs(q['yaw']))[:5]; R = [ratios(q['mesh']) for q in use]; shape = {k: round(float(np.median([r[k] for r in R])), 4) for k in R[0]}
    main_ = next(top[v] for v in VIEWS if v in top); mono = float(cv2.cvtColor(main_['im'], cv2.COLOR_BGR2HSV)[..., 1].std()) < 22
    spec = {'name': name, 'photos': [{k: q[k] for k in ('file', 'view', 'yaw', 'face_px', 'sharp')} for q in sorted(found, key=lambda q: -q['score'])[:40]], 'best': {v: q['file'] for v, q in best.items()}, 'shape': shape, 'black_and_white': bool(mono)}
    old = json.loads((d / 'person.json').read_text('utf8')) if (d / 'person.json').exists() else {}; old.update(spec); (d / 'person.json').write_text(json.dumps(old, indent=1, ensure_ascii=False), 'utf8')
    print(f"{len(found)} of {seen} pictures usable. Reference pictures: {', '.join(best)}. Saved in {d / 'reference'}")


# ---------------------------------------------------------------- draw
WORDS = {'front': 'straight front view', 'three_quarter': 'three-quarter view, turned to the right side of the picture', 'profile': 'exact side profile, facing the right side of the picture'}
STYLE = 'clean graphic novel drawing, flat cel shading with three tones, bold dark brown ink lines, plain light grey background, no text'


def orders(name, parts, clothes, note):
    """Every drawing to make: which reference pictures, which words."""
    d = CH / name; have = {v: d / 'reference' / f'{v}.png' for v in VIEWS if (d / 'reference' / f'{v}.png').exists()}; ref = next(iter(have.values()), None); O = []
    if ref is None: sys.exit('Run scan first.')
    front = d / 'drawings' / 'head_front.png'; col = ' Give natural skin and hair colours, the photo is black and white.' if json.loads((d / 'person.json').read_text('utf8'))['black_and_white'] else ''
    if 'head' in parts:
        # First only the style, then only the turn. Asking for both at once loses the likeness, and so does a drawing of somebody else as style example.
        same = f'Redraw this photograph as a clean graphic novel illustration. Change only the drawing style: bold dark brown ink outlines, flat cel shading with three tones, natural skin colour.{col} Keep everything else exactly the same: the same person, same face proportions, same head angle, same hair shape and hair outline, same facial hair and nothing added to it, same eyes, same framing. Smooth clean skin. Plain light grey background, no dots, no hatching, no text.' + (' ' + note if note else '')
        if len(have) < 3: O.append({'id': 'likeness', 'refs': [str(ref)], 'needs': [], 'prompt': same})
        for v in VIEWS:
            tail = 'Head and bare neck only, no clothes, the whole hair visible with empty space around it, mouth closed, eyes open looking straight ahead, neutral expression, no glasses, no hat, plain light grey background, no text.'
            if v in have and len(have) > 1:      # a real photo of this angle: one picture, and only the style changes. Clothes may stay, the rig leaves them out; asking for more loses the likeness
                O.append({'id': f'head_{v}', 'refs': [str(have[v])], 'needs': [], 'prompt': same}); continue
            O.append({'id': f'head_{v}', 'refs': [str(d / 'drawings' / 'likeness.png')], 'needs': ['likeness'], 'prompt': f'Same drawn person, same face, same hair, same beard, same art style and colours. Only change: the head is turned to {"a " if v == "three_quarter" else "a " if v == "front" else "an "}{WORDS[v]}. {tail}'})
    if 'torso' in parts:
        for v in VIEWS:
            O.append({'id': f'torso_{v}', 'refs': ([str(d / 'drawings' / 'torso_front.png')] if v != 'front' else []) + [str(BASE / 'art' / 'raw' / f'torso_{v}.png')], 'needs': [] if v == 'front' else ['torso_front'], 'prompt': (f'Replace the garment in image 1 with: {clothes}.' if v == 'front' else f'Draw the garment from image 1 ({clothes}) at the angle of image 2.') + f' Same art style, size, framing and angle: an empty garment without a body, without head, without arms and without sleeves, open armholes, collar open at the top, {WORDS[v]}, {STYLE}.'})
    return O


def draw(a):
    d = CH / a.name; O = orders(a.name, a.parts.split(','), a.clothes, a.note)
    if a.engine == 'antigravity':
        t = [f'# Drawings to make for {a.name} with the image tool', '', 'Make them in this order. Attach the pictures named under each one, in that order. Save as PNG under the given name.', '']
        for o in O: t += [f"## {o['id']}", f"Save as: {d / 'drawings' / (o['id'] + '.png')}", 'Attach: ' + ', then '.join(o['refs']), '', '> ' + o['prompt'], '']
        (d / 'ORDERS.md').write_text('\n'.join(t), 'utf8'); print('Orders written:', d / 'ORDERS.md', '\nAfter saving the pictures run: person.py rig', a.name); return
    sys.path.insert(0, str(HERE)); import draw_model as M
    M.ready(); shape = json.loads((d / 'person.json').read_text('utf8'))['shape']
    for o in O:
        out = d / 'drawings' / (o['id'] + '.png')
        if out.exists() and not a.again: print('have', o['id']); continue
        c = []
        for s in range(1, a.tries + 1):
            f = d / 'drawings' / 'tries' / f"{o['id']}_{s}.png"
            if not f.exists() or a.again: M.make(o['prompt'], o['refs'], f, seed=s, size=(640, 736) if o['prompt'].startswith('Redraw this photograph') else (640, 832))
            c.append((judge(o['id'], f, shape), f)); print(f"  {f.name}: fault {c[-1][0][0]:.2f} ({c[-1][0][1]})")
        c.sort(key=lambda q: q[0][0]); shutil.copyfile(c[0][1], out); print('kept', c[0][1].name)


def judge(oid, f, shape):
    """Lower is better: wrong turn, unlike the person, wrong framing, cut off, busy background."""
    im = read(f)
    if oid == 'likeness':
        m = face_mesh(im); u = unlike(ratios(m), shape) if m else 9.; return u, f'unlike {u:.2f}'
    part, v = oid.split('_', 1); al = cut(im); h, w = al.shape; edge = float(max((al[2] > 0).mean(), (al[:h // 2, 2] > 0).mean(), (al[:h // 2, -3] > 0).mean())); s, t = edge * 3, [f'cut at edge {edge:.0%}']
    if part == 'torso': return s, ', '.join(t)
    m = drawn_mesh(im, v)
    if not m: return 9., 'no face found'
    r = face_mesh(read(BASE / 'art' / 'raw' / f'head_{v}.png')); turn = abs(m[1] - r[1]); like = unlike(ratios(m), shape) if v != 'profile' else 0
    return s + turn / 15 + like * 4, f'turn off by {turn:.0f}, unlike {like:.2f}, ' + t[0]


def pick(name):
    d = CH / name; shape = json.loads((d / 'person.json').read_text('utf8'))['shape']
    for o in ('likeness', 'head_front', 'head_three_quarter', 'head_profile'):
        c = sorted((judge(o, f, shape) + (f,) for f in (d / 'drawings' / 'tries').glob(o + '_*.png')), key=lambda q: q[0])
        for s, t, f in c: print(f'{s:5.2f} {f.name}  {t}')
        if c: shutil.copyfile(c[0][2], d / 'drawings' / f'{o}.png')


# ---------------------------------------------------------------- rig
def cut(im):
    """Plain background away: everything of the border colour that is connected to the border."""
    h, w = im.shape[:2]; lab = cv2.cvtColor(cv2.bilateralFilter(im, 7, 30, 7), cv2.COLOR_BGR2LAB).astype(np.int32); b = np.concatenate([lab[:6].reshape(-1, 3), lab[:h * 2 // 3, :6].reshape(-1, 3), lab[:h * 2 // 3, -6:].reshape(-1, 3)]); bg = np.median(b, 0)
    near = (np.abs(lab - bg) * [.6, 1.3, 1.3]).sum(-1) < 24; n, L = cv2.connectedComponents(near.astype(np.uint8), connectivity=4); keep = np.unique(np.concatenate([L[0], L[-1], L[:, 0], L[:, -1]])); back = np.isin(L, keep[keep > 0]) & near
    n, L, st, _ = cv2.connectedComponentsWithStats((near & ~back).astype(np.uint8), connectivity=4)      # background seen through curls and under arms
    for i in range(1, n):
        x, y, bw, bh, area = st[i]
        if area > 25 and np.abs(lab[L == i].mean(0) - bg).max() < 14: back |= L == i
    a = (~back).astype(np.uint8); n, L, st, _ = cv2.connectedComponentsWithStats(a); a = (L == 1 + st[1:, 4].argmax()).astype(np.uint8) * 255 if n > 1 else a * 255
    return cv2.GaussianBlur(cv2.erode(a, np.ones((3, 3))), (0, 0), .9)


def tps(src, dst, lam=2.):
    """Smooth map that carries src points to dst points. Far away it behaves like a plain affine map."""
    s = np.asarray(src, float) / 1000; n = len(s); U = lambda r2: np.where(r2 < 1e-12, 0, r2 * np.log(np.maximum(r2, 1e-12))); K = U(((s[:, None] - s[None]) ** 2).sum(-1)) + lam * 1e-3 * np.eye(n); P = np.c_[np.ones(n), s]; A = np.zeros((n + 3, n + 3)); A[:n, :n] = K; A[:n, n:] = P; A[n:, :n] = P.T; W = np.linalg.solve(A, np.r_[np.asarray(dst, float), np.zeros((3, 2))])
    def f(q): q = np.asarray(q, float).reshape(-1, 2) / 1000; return U(((q[:, None] - s[None]) ** 2).sum(-1)) @ W[:n] + np.c_[np.ones(len(q)), q] @ W[n:]
    return f


OVAL = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]
INNER = ('part', 'templeL', 'templeR', 'earL', 'lobeL', 'earR', 'eyeL', 'eyeR', 'bridge', 'noseTip', 'noseBase', 'mouthL', 'mouthC', 'mouthR', 'lipShadow', 'chinL', 'chin', 'chinR', 'jawL', 'jawR', 'cheekL', 'cheekR')
HAIR = ('hairUL', 'hairUR', 'hairL', 'hairL2', 'hairLB', 'hairR', 'hairR2', 'hairRB')


def palette(im, m, al):
    """Flat colours of this drawing, taken from the drawing itself."""
    hx = lambda c: '#%02x%02x%02x' % tuple(int(round(v)) for v in c[::-1]); L = lambda c: c @ [.11, .59, .3]
    face = np.zeros(al.shape, np.uint8); cv2.fillPoly(face, [m[OVAL, :2].astype(np.int32)], 255); face = cv2.erode(face, np.ones((25, 25))); px = im[face > 0].astype(np.float32); px = px[(px[:, 2] > px[:, 0] + 12) & (L(px) > 95)]
    _, lab, cen = cv2.kmeans(px, 4, None, (3, 30, 1), 3, cv2.KMEANS_PP_CENTERS); n = np.bincount(lab.ravel(), minlength=4) / len(lab); cen = cen[n > .03]; cen = cen[np.argsort(-L(cen))]; skin = cen[0] if n.size else px.mean(0); big = cen[np.argmin([abs(L(c) - np.median(L(px))) for c in cen])]; skin = big if L(big) > L(skin) - 40 else skin
    dark = [c for c in cen if L(c) < L(skin) - 14]; shade = dark[0] if dark else skin * [.72, .78, .88]; deep = shade * [.8, .82, .88]
    return {'skin': hx(skin), 'skinShade': hx(shade), 'skinDark': hx(deep), 'lid': hx(skin * .55 + shade * .45)}, skin, shade


def outline(im):
    """Landmarks of a side view read from its outline (nose to the right): bridge, nose tip, under the nose, front of the chin, under the chin, eye."""
    full = al = cut(im) > 128; lb = cv2.cvtColor(im.astype(np.float32) / 255, cv2.COLOR_BGR2LAB); hue = np.degrees(np.arctan2(lb[..., 2], lb[..., 1]))
    skin = (al & (lb[..., 0] > 58) & (np.hypot(lb[..., 1], lb[..., 2]) > 15) & (hue > 20) & (hue < 85)).astype(np.uint8); u = max(3, len(im) // 90) | 1; skin = cv2.morphologyEx(cv2.morphologyEx(skin, cv2.MORPH_OPEN, np.ones((3, 3))), cv2.MORPH_CLOSE, cv2.getStructuringElement(2, (2 * u + 1, 2 * u + 1)))
    n, G, st, _ = cv2.connectedComponentsWithStats(skin); face = G == 1 + st[1:, 4].argmax(); al = al & (cv2.dilate(face.astype(np.uint8), np.ones((u, u))) > 0)      # the face alone: hair above and a coat below must not count
    ys = np.nonzero(al.any(1))[0]; top, h = ys[0], len(ys); r = np.array([np.nonzero(al[y])[0][-1] if al[y].any() else 0 for y in range(len(al))], float); r = cv2.GaussianBlur(r[:, None].astype(np.float32), (1, 0), 0, sigmaY=max(1., h / 400))[:, 0] if h > 0 else r
    a, b = top + int(h * .2), top + int(h * .8); tip = a + int(r[a:b].argmax()); u = max(4, h // 100)
    low = np.arange(tip + 8 * u, min(len(r) - 3 * u, tip + 45 * u)); drop = np.array([r[y] - r[min(len(r) - 1, y + 2 * u)] for y in low]); chin = int(low[drop.argmax()]) + u      # where the chin falls back to the throat
    L = chin - tip; rf = np.array([np.nonzero(full[y])[0][-1] if full[y].any() else 0 for y in range(len(full))], float); r[tip - int(L * .95):tip + int(L * .4)] = rf[tip - int(L * .95):tip + int(L * .4)]      # brows and moustache belong to the outline too
    up = np.arange(tip - int(L * .95), tip - int(L * .2)); base = np.interp(up, [up[0], tip], [r[up[0]], r[tip]]); bridge = int(up[(r[up] - base).argmin()])
    d = np.arange(tip + 1, tip + int(L * .4)); under = int(d[(r[d] - np.interp(d, [tip, d[-1]], [r[tip], r[d[-1]]])).argmin()]); f = np.arange(chin - int(L * .4), chin - u); front = int(f[(r[f] + (f - f[0]) * .25).argmax()])
    lab = cv2.cvtColor(im, cv2.COLOR_BGR2LAB).astype(int); x0, x1 = int(r[bridge] - L * .62), int(r[bridge] - L * .06); y0, y1 = int(bridge - L * .12), int(bridge + L * .28); box = lab[y0:y1, x0:x1]; white = (box[..., 0] > 205) & (np.abs(box[..., 1:] - 128).sum(-1) < 16)
    n, G, st, c = cv2.connectedComponentsWithStats(white.astype(np.uint8)); eye = None
    if n > 1 and st[1:, 4].max() > 12: i = 1 + int(st[1:, 4].argmax()); eye = [x0 + c[i][0], y0 + c[i][1]]
    return {'bridge': [r[bridge], bridge], 'tip': [r[tip], tip], 'under': [r[under], under], 'front': [r[front], front], 'chin': [r[chin] - L * .22, chin], 'eye': eye}


def drawn_mesh(im, v):
    """Face points of a drawing. An exact side view is not seen by the detector, so there the pattern's points are laid on the outline."""
    m = face_mesh(im)
    if m or v != 'profile': return m
    f = BASE / 'art' / 'raw' / 'head_profile.png'; A, B = outline(read(f)), outline(im); k = [q for q in A if A[q] is not None and B[q] is not None]; a, b = (np.array([o[q] for q in k], float) for o in (A, B))
    ca, cb = a.mean(0), b.mean(0); z = (a - ca) @ [1, 1j]; w = (b - cb) @ [1, 1j]; g = (np.conj(z) @ w) / (np.conj(z) @ z); T = lambda p: np.c_[(((p - ca) @ [1, 1j]) * g).real, (((p - ca) @ [1, 1j]) * g).imag] + cb      # best size and tilt
    far = np.array([[250, 500], [350, 900], [450, 1150], [500, 60], [900, 100]], float); p = tps(np.r_[a, far], np.r_[b, T(far)])(face_mesh(read(f))[0][:, :2])
    return np.c_[p, np.zeros(len(p))], 41., np.eye(3)


def even(items):
    """One skin and one hair colour for all views. Separate drawings of one person come out with different tints and with
    colour drifting across the picture; here the drift is measured on the light skin and on the hair and taken out."""
    W = []
    for im, al, q in items:
        h, w = im.shape[:2]; lab = cv2.cvtColor(im.astype(np.float32) / 255, cv2.COLOR_BGR2LAB); inside = cv2.erode(al, np.ones((9, 9))) > 200; hull = np.zeros((h, w), np.uint8); cv2.fillConvexPoly(hull, cv2.convexHull(q[OVAL].astype(np.int32)), 1)
        face = lab[(hull > 0) & (lab[..., 0] > 60)]; sk = np.median(face[face[:, 0] >= np.percentile(face[:, 0], 40)], 0); warm = np.hypot(lab[..., 1], lab[..., 2]); hue = np.degrees(np.arctan2(lab[..., 2], lab[..., 1])); below = np.arange(h)[:, None] > q[:, 1].min()
        skin = inside & (lab[..., 0] > 45) & (warm > 14) & (np.abs(hue - np.degrees(np.arctan2(sk[2], sk[1]))) < 38) & ((lab[..., 0] > sk[0] - 14) | (hull > 0) | (below & (warm > 20))); light = skin & (np.abs(lab[..., 0] - sk[0]) < 7)
        hair = inside & ~skin & (hull == 0) & (lab[..., 0] > 18) & (lab[..., 0] < sk[0] - 14); yx = np.mgrid[0:h, 0:w].astype(np.float32); X = np.dstack([np.ones((h, w), np.float32), yx[0] / h - .5, yx[1] / w - .5]); o = []
        for m, need in ((light, 3000), (hair, 3000)):
            if m.sum() < need: o.append(None); continue
            P, T = X[m][::7], lab[m][::7]; use = np.ones(len(P), bool)
            for _ in range(3): c = np.linalg.lstsq(P[use], T[use], rcond=None)[0]; e = np.linalg.norm(T - P @ c, axis=1); use = e < np.percentile(e, 80)
            if m is hair: c = np.r_[[np.median(T, 0)], np.zeros((2, 3))]      # light and shadow in hair is drawn, only its tint is matched
            o.append(c)
        W.append((lab, X, skin, hair, o))
    out = []; goal = [np.median([w[4][i][0] for w in W if w[4][i] is not None], 0) if any(w[4][i] is not None for w in W) else None for i in (0, 1)]
    for lab, X, skin, hair, o in W:
        r = lab.copy()
        for m, c, g in ((skin, o[0], goal[0]), (hair, o[1], goal[1])):
            if c is not None: a = cv2.GaussianBlur(cv2.dilate(m.astype(np.float32), np.ones((3, 3))), (0, 0), 1.2)[..., None]; r += (g - X @ c.astype(np.float32)) * a * np.clip(lab[..., :1] / 40, 0, 1)
        out.append(np.clip(cv2.cvtColor(r.astype(np.float32), cv2.COLOR_LAB2BGR) * 255, 0, 255).astype(np.uint8))
    return out


def jawline(lab, new, hairy, lobe_y):
    """The drawn jaw from ear to ear as one smooth line: ink near the expected jaw, seen from the middle of the face."""
    H_, W_ = lab.shape[:2]; oval = np.zeros((H_, W_), np.uint8); cv2.fillPoly(oval, [cv2.convexHull(new[OVAL].astype(np.int32))], 1)
    c = np.array([new[OVAL][:, 0].mean(), new[13][1] - 40]); th = np.radians(np.arange(-12, 193)); r = np.arange(60, 900); R, G = [], []
    for a in th:
        X, Y = np.clip((c[0] + np.cos(a) * r).astype(int), 0, W_ - 1), np.clip((c[1] + np.sin(a) * r).astype(int), 0, H_ - 1); k = np.nonzero(oval[Y, X])[0]; R0 = float(r[k[-1]]) if len(k) else 100.; R.append(R0)
        ink = (lab[Y, X, 0] < 30) & ~hairy[Y, X] & (r > .84 * R0) & (r < 1.16 * R0); d = np.diff(np.r_[0, ink.astype(int), 0]); runs = [(r[p], r[min(q, len(r)) - 1]) for p, q in zip(np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]) if q - p >= 3]
        g = [p + min(q - p, 9) / 2 for p, q in runs]; G.append(min(g, key=lambda x: abs(x - R0)) / R0 if g else np.nan)
    G = np.array(G); ok = ~np.isnan(G); G = np.interp(np.arange(len(G)), np.nonzero(ok)[0], G[ok]) if ok.sum() > 20 else np.ones(len(G)); pad = np.pad(G * R, 12, mode='edge')
    q = np.array([np.median(pad[i:i + 15]) for i in range(5, len(pad) - 19)]); q = np.convolve(np.pad(q, 6, mode='edge'), np.hanning(15)[1:-1] / np.hanning(15).sum(), 'valid')
    P = np.c_[c[0] + np.cos(th) * q, c[1] + np.sin(th) * q]; return P, c


def jawfade(P, v):
    """How strongly the jaw is drawn at each point: full at the chin, fading toward the near ear, where cheek and neck are one skin."""
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; u = 1 - d / d[-1]; s = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
    return .35 + .65 * s(np.minimum(u, 1 - u) / .3) if v == 'front' else s((u - .10) / .42)


def rig(name):
    d = CH / name; base = json.loads((BASE / 'character.json').read_text('utf8')); spec = json.loads(json.dumps(base)); person = json.loads((d / 'person.json').read_text('utf8')) if (d / 'person.json').exists() else {}
    spec.update(name=name, title=person.get('title', name)); raw = d / 'art' / 'raw'; raw.mkdir(parents=True, exist_ok=True); got = {}
    for v in VIEWS:
        im = read(d / 'drawings' / f'head_{v}.png'); m = drawn_mesh(im, v)
        if not m: sys.exit(f'No face found in the {v} drawing. Draw it again.')
        ref = face_mesh(read(BASE / 'art' / 'raw' / f'head_{v}.png'))[0][:, :2]; q = m[0][:, :2]; c0, c1 = q.mean(0), ref.mean(0); s = float(np.sqrt(((ref - c1) ** 2).sum() / ((q - c0) ** 2).sum())); al = cut(im); top = float(np.nonzero((al > 128).any(1))[0][0]); EARS[v] = ref; got[v] = [im, al, q, ref, s, c0, c1, top, m[1]]
    for v, im in zip(VIEWS, even([got[v][:3] for v in VIEWS])): got[v][0] = im
    # one scale for the whole person: heads must not grow or shrink while turning, and tall hair must fit
    sc = float(np.median([g[4] for g in got.values()])); room = min((g[6][1] - 12) / max(1, (g[5][1] - g[7]) * sc) for g in got.values()); f = min(1., room); spec['head']['pxPerCm'] = round(float(np.median([g[2][152][1] - g[2][168][1] for g in list(got.values())[:2]])) * sc * f / FACE_CM, 2)      # real size of a face: bridge of the nose to chin
    cols, sway = None, []
    for v in VIEWS:
        im, al, q, ref, _, c0, c1, _, turn = got[v]; b = base['head']['views'][v]; s = sc * f; an = np.array(b['anchor'], float); W = {'front': 1060, 'three_quarter': 1087, 'profile': 1106}[v]; t = np.array([c1[0] - c0[0] * s, (c1[1] - an[1]) * f + an[1] - c0[1] * s]); x0 = float(np.nonzero((al > 128).any(0))[0][0]) * s + t[0]; x1 = float(np.nonzero((al > 128).any(0))[0][-1]) * s + t[0]; pad = max(0, int(14 - x0)); W2 = max(W + pad, int(x1 + pad + 14)); t[0] += pad; M = np.array([[s, 0, t[0]], [0, s, t[1]]])
        big = cv2.warpAffine(im, M, (W2, H), flags=cv2.INTER_CUBIC if s > 1 else cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE); a2 = cv2.warpAffine(al, M, (W2, H), flags=cv2.INTER_LINEAR); new = q * s + t; R = ref.copy(); F = tps(R, new); mp3 = lambda pts: [[int(round(x)), int(round(y))] for x, y in F(pts)]
        ry = face_mesh(read(BASE / 'art' / 'raw' / f'head_{v}.png'))[1]; yaw = int(np.clip(round(45 + (abs(turn) - ry) * .7), 36, 58)) if v == 'three_quarter' else b['yaw']; out = {'yaw': yaw, 'anchor': [int(an[0] + pad), int(an[1])]}
        if 'skip' in b: out['skip'] = b['skip']
        cset, skin, shade = palette(big, np.c_[new, np.zeros(len(new))], a2); cols = cols or cset
        solid = a2 > 128; lm = {}
        for k in INNER: lm[k] = mp3([b['lm'][k]])[0]
        # skin against hair: which pixels under the jaw belong to the neck
        px = big.astype(np.float32); near = np.minimum(np.linalg.norm(px - skin, axis=-1), np.linalg.norm(px - shade, axis=-1)); tint = px[..., 2] - px[..., 0]; lb = cv2.cvtColor(big.astype(np.float32) / 255, cv2.COLOR_BGR2LAB); hue = np.degrees(np.arctan2(lb[..., 2], lb[..., 1])); hs = float(np.median(hue[near < 25])) if (near < 25).any() else 60.; isskin = ((near < 52) | ((np.abs(hue - hs) < 22) & (lb[..., 0] > 48))) & (tint > max(14, .5 * (skin[2] - skin[0]))) & solid
        jaw = np.array(sorted([p for p in new[OVAL].tolist() if p[1] > new[2][1]], key=lambda p: p[0])); chin = max(p[1] for p in jaw); xs = np.arange(W2); jy = np.interp(xs, jaw[:, 0], jaw[:, 1]) + 30
        if v != 'front':      # a turned chin has a visible lower edge: where the front outline falls back toward the neck
            r = np.array([np.nonzero(solid[y])[0][-1] if solid[y].any() else 0 for y in range(H)], float); y0 = int(b['mouth']['bot'][1][1] * 0 + new[17][1]); y1 = min(H - 20, int(chin + 130)); d8 = r[y0:y1] - r[y0 + 14:y1 + 14]; k = int(d8.argmax()); low_ = y0 + k + 7 if d8[k] > 40 else chin + 30
            if v == 'profile': low_ = outline(im)['chin'][1] * s + t[1] + 6
            cxj = jaw[jaw[:, 1].argmax(), 0]; ramp = np.clip((xs - jaw[0, 0]) / max(1, cxj - jaw[0, 0]), 0, 1) ** 2; jy = jy + ramp * (low_ + 4 - (chin + 30)); jy[int(cxj):] = low_ + 4
        low = np.arange(H)[:, None] > jy[None]
        hairy = cv2.morphologyEx((solid & ~isskin).astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(2, (17, 17))) > 0; n, L, st, _ = cv2.connectedComponentsWithStats(hairy.astype(np.uint8)); hairy = np.isin(L, [i for i in range(1, n) if st[i, 4] > 2500])
        crown = hairy & (np.arange(H)[:, None] < new[33][1]) & (lb[..., 0] > 15); tone = np.median(lb[crown], 0) if crown.sum() > 500 else None
        if tone is not None:      # below the jaw only hair counts as head: a suit or a collar has another colour or another brightness
            soft = cv2.blur(lb, (25, 25)); core = cv2.erode((hairy & (np.arange(H)[:, None] < new[33][1])).astype(np.uint8), np.ones((27, 27))) > 0; core = core if core.sum() > 500 else crown; off = np.linalg.norm(soft[..., 1:] - tone[1:], axis=-1)
            lo, hi = np.percentile(soft[..., 0][core], (1, 99)); under = np.arange(H)[:, None] > new[33][1]; strange = hairy & (low | under) & ((off > np.percentile(off[core], 98) + 4) | (soft[..., 0] < lo - 3) | (soft[..., 0] > hi + 6)); bottom = np.nonzero(solid.any(1))[0][-1]
            n, L, st, _ = cv2.connectedComponentsWithStats(cv2.erode(strange.astype(np.uint8), np.ones((9, 9)))); worn = np.isin(L, [i for i in range(1, n) if st[i, 1] + st[i, 3] > bottom - 60]) & (L > 0); hairy &= ~(strange & (cv2.dilate(worn.astype(np.uint8), np.ones((25, 25))) > 0))      # only what hangs together with the bottom of the picture is clothing
            n, L, st, _ = cv2.connectedComponentsWithStats(hairy.astype(np.uint8)); hairy = np.isin(L, [i for i in range(1, n) if st[i, 4] > 2500 and st[i, 1] < new[33][1]])
        hairy = cv2.dilate(hairy.astype(np.uint8), np.ones((9, 9))) > 0
        # clothes: everything below the nose that is neither skin nor hair and hangs together with the bottom of the picture
        other = solid & ~isskin & ~hairy & (np.arange(H)[:, None] > new[33][1]); n, L, st, _ = cv2.connectedComponentsWithStats(cv2.erode(other.astype(np.uint8), np.ones((9, 9)))); foot = np.nonzero(solid.any(1))[0][-1]
        wear = np.isin(L, [i for i in range(1, n) if st[i, 1] + st[i, 3] > foot - 60 and st[i, 4] > 1500]) & (L > 0); wear = (cv2.dilate(wear.astype(np.uint8), np.ones((21, 21))) > 0) & (other | hairy) & (np.arange(H)[:, None] > new[33][1])
        hairy &= ~(cv2.erode(wear.astype(np.uint8), np.ones((5, 5))) > 0)
        J = new[OVAL].astype(np.int32)
        if v == 'profile':      # the drawn chin may reach further down than the pattern's
            yy, xx = np.nonzero(isskin & solid & (np.arange(W2)[None] > new[152][0] - 10) & (np.arange(H)[:, None] > new[17][1]) & (np.arange(H)[:, None] < low_)); J = cv2.convexHull(np.r_[J, np.c_[xx, yy].astype(np.int32)[::9]])[:, 0]
        lobe = np.zeros((H, W2), np.uint8); cv2.fillPoly(lobe, [J], 1); gap = (lobe > 0) & wear & (np.arange(H)[:, None] > new[17][1] - 40)
        if gap.sum() > 7000:      # a collar in front of the jaw: the jaw is painted in, with its line
            gap = cv2.morphologyEx(cv2.dilate(gap.astype(np.uint8), np.ones((9, 9))), cv2.MORPH_CLOSE, np.ones((25, 25))) * lobe > 0; soft_ = cv2.GaussianBlur(gap.astype(np.float32), (0, 0), 2)[..., None]; tone_ = np.median(big[(lobe > 0) & isskin & (np.arange(H)[:, None] > new[17][1] - 60)], 0)
            big = (big * (1 - soft_) + tone_ * soft_).astype(np.uint8); line = np.zeros((H, W2), np.uint8);  line[~(cv2.dilate(gap.astype(np.uint8), np.ones((15, 15))) > 0)] = 0; line = line[..., None] / 255.; big = (big * (1 - line) + np.array([20, 26, 38]) * line).astype(np.uint8); out['jawPainted'] = True
            low = low | (wear & (cv2.dilate(lobe, np.ones((9, 9))) == 0)); isskin = isskin | gap; wear = wear & (cv2.dilate(lobe, np.ones((9, 9))) == 0)
        yl = np.arange(H)[:, None] > new[17][1]; white = cv2.dilate((yl & (lb[..., 0] > 84) & (np.hypot(lb[..., 1], lb[..., 2]) < 11)).astype(np.uint8), np.ones((9, 9))) > 0      # a collar beside the chin
        body = solid & ~low & ~white; body = np.where(yl, (cv2.dilate(cv2.morphologyEx(body.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(2, (21, 21))), np.ones((19, 19))) > 0) & body, body)
        head = (body | (solid & hairy)) & ~(white & ~hairy) & ~wear; head = cv2.morphologyEx(head.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7))); n, L, st, _ = cv2.connectedComponentsWithStats(head); head = L == 1 + st[1:, 4].argmax()
        # one clean jaw: the head ends exactly on the drawn line, and the line has no gaps
        ly = new[234][1] + np.interp(yaw, (0, 45, 90), [np.subtract(base['head']['views'][u]['lm']['lobeL'], EARS[u][234])[1] for u in VIEWS]) * f; JP, jc = jawline(lb, new, hairy, ly)
        if v == 'profile':      # seen from the side the jaw runs from the ear lobe over the corner of the jaw to under the chin
            yy, xx = np.nonzero(isskin & head & (np.arange(W2)[None] > new[152][0] + 20) & (np.arange(H)[:, None] > new[17][1])); low_y = float(np.percentile(yy, 99.5)) if len(yy) else chin; xe = float(np.median(xx[yy > low_y - 14])) if len(yy) else new[152][0]
            lx = new[234][0] + np.interp(yaw, (0, 45, 90), [np.subtract(base['head']['views'][u]['lm']['lobeL'], EARS[u][234])[0] for u in VIEWS]) * f; wj, hj = xe - lx, low_y + 3 - ly; key = np.array([[-.02, -.12], [.03, .28], [.13, .60], [.34, .84], [.66, .96], [.88, 1.], [1.02, .99]]) * [wj, hj] + [lx, ly]
            from build_character import spline
            JP = spline(key, 24)[::-1]
        inside = np.zeros((H, W2), np.uint8); cv2.fillPoly(inside, [np.r_[JP, [[JP[-1][0], 0], [JP[0][0], 0]]].astype(np.int32)], 1); rows = np.arange(H)[:, None]
        # locks of hair that hang down beside the neck stay with the head. Clothes behind them have another colour
        locks = np.zeros((H, W2), bool)
        if tone is not None:
            sf = cv2.blur(lb, (9, 9)); hue = (np.linalg.norm(sf[..., 1:] - tone[1:], axis=-1) < max(5., .55 * abs(float(tone[2])))) & (sf[..., 0] < 120); lk = solid & hue & (inside == 0) & (rows > ly - 90) & (rows < chin + 70)
            lk = cv2.morphologyEx(cv2.morphologyEx(lk.astype(np.uint8), cv2.MORPH_OPEN, np.ones((7, 7))), cv2.MORPH_CLOSE, np.ones((9, 9))); n, L, st, _ = cv2.connectedComponentsWithStats(lk); up = np.unique(L[(head | hairy) & (rows < ly - 10) & (lk > 0)]); lk = np.isin(L, up[up > 0]).astype(np.uint8)
            locks = (cv2.dilate(lk, np.ones((9, 9))) > 0) & solid & (inside == 0) & (sf[..., 0] < 120)
        far_cheek = head.copy(); front_ = v == 'profile'; keep_front = head & (np.arange(W2)[None] >= JP[0][0] - 8)
        if front_: inside[:, :] &= (cv2.dilate(head.astype(np.uint8), np.ones((3, 3))) > 0) | (np.arange(W2)[None] < JP[0][0] - 8)
        hole = (inside > 0) & (rows > new[17][1] - 60) & ~isskin & (lb[..., 0] > 30) & ((np.hypot(lb[..., 1], lb[..., 2]) < 13) | wear) & (np.arange(W2)[None] < new[61][0] - 150 if v == 'profile' else np.zeros((1, W2), bool))
        if hole.any(): big = big.copy(); big[cv2.dilate(hole.astype(np.uint8), np.ones((9, 9))) > 0] = np.median(big[(inside > 0) & isskin & (rows > new[17][1] - 60)], 0)
        head = (head & ~((inside == 0) & ~hairy & (rows > ly + 6))) | ((inside > 0) & (rows > ly) & (solid | front_)) | (keep_front if front_ else False) | locks; jl_ = JP[(JP[:, 1] > ly - 4)]
        if v == 'three_quarter':      # on the far side the drawn cheek is the outline; the jaw line starts under the mouth
            fy, fx = new[17][1] + 6, new[152][0]; head |= far_cheek & (rows < fy + 8) & (np.arange(W2)[None] > fx); jl_ = jl_[(jl_[:, 0] < fx) | (jl_[:, 1] > fy)]
        if out.get('jawPainted'):      # no trace of the collar on the cheek
            q_ = ((inside > 0) & (rows > ly + 8) & (np.arange(W2)[None] < new[61][0] - 45)).astype(np.float32); q_ = cv2.GaussianBlur(q_, (0, 0), 24)[..., None]; big = (big * (1 - q_) + tone_ * q_).astype(np.uint8)
        n, L, st, _ = cv2.connectedComponentsWithStats((~head).astype(np.uint8)); head |= np.isin(L, [i for i in range(1, n) if st[i, 4] < 4000]); near = jawfade(jl_, v); ys, xs = np.nonzero((cv2.dilate(cv2.polylines(np.zeros((H, W2), np.uint8), [jl_.astype(np.int32)], False, 255, 1), np.ones((61, 61))) > 0)); dist = np.hypot(xs[:, None] - jl_[None, ::3, 0], ys[:, None] - jl_[None, ::3, 1]); at = dist.argmin(1); far = dist.min(1)
        band = np.zeros((H, W2), bool); band[ys, xs] = (near[::3][at] < .25) & (far > 14); band &= (inside > 0) & isskin & (lb[..., 0] > 90); skin_ = np.median(big[band], 0) if band.sum() > 200 else np.median(big[(inside > 0) & isskin & (rows > ly)], 0); out['neckSkin'] = '#%02x%02x%02x' % tuple(int(c) for c in skin_[::-1])
        # toward the ear the jaw has no outline: cheek and neck are one skin there
        if v != 'front':
            w_ = np.zeros((H, W2), np.float32); w_[ys, xs] = (1 - near[::3][at]) * np.clip((24 - far) / 10, 0, 1) * (rows[ys, 0] > ly - 6); w_ = cv2.GaussianBlur(w_ * (inside > 0), (0, 0), 2)[..., None]; big = (big * (1 - w_) + skin_ * w_).astype(np.uint8)
        if v != 'front':      # a broad drawn shadow above the jaw line would be left over as black scraps
            z_ = np.zeros((H, W2), np.uint8); z_[ys, xs] = (far < 30) & (rows[ys, 0] > ly + 14) & (xs < new[61][0] - 60); sl = cv2.cvtColor(np.uint8([[skin_]]), cv2.COLOR_BGR2LAB)[0, 0, 0] / 2.55; z_ = z_ & (inside > 0) & (lb[..., 0] < sl - 12); z_ = cv2.GaussianBlur(cv2.dilate(z_, cv2.getStructuringElement(2, (13, 13))).astype(np.float32), (0, 0), 3)[..., None] * (inside > 0)[..., None]; big = (big * (1 - z_) + skin_ * z_).astype(np.uint8)
        from build_character import taper
        ln = taper((H, W2), jl_, 8 * near)[..., None] / 255.; big = (big * (1 - ln) + np.array([16, 14, 18]) * ln).astype(np.uint8); head |= ln[..., 0] > .5
        out['jaw'] = np.round(jl_[::4]).astype(int).tolist(); long_ = float((hairy & (np.arange(H)[:, None] > chin - 40)).sum()) / 52000; sway.append(min(1., long_))
        mid = new[168] if v != 'profile' else new[OVAL].mean(0); rm = ref[168] if v != 'profile' else ref[OVAL].mean(0)
        def ray(p):      # outermost point of the silhouette in this direction
            g = np.subtract(p, rm); g = g / np.linalg.norm(g); r = np.arange(20, 1300); X, Y = (mid[0] + g[0] * r).astype(int), (mid[1] + g[1] * r).astype(int); ok = (X >= 0) & (X < W2) & (Y >= 0) & (Y < H); hit = np.nonzero(head[Y[ok], X[ok]])[0]; r = hit[-1] if len(hit) else 100; return [int(X[ok][r]), int(Y[ok][r])]
        for k in HAIR: lm[k] = ray(b['lm'][k])
        cx = int(np.clip(mid[0] + (b['lm']['crown'][0] - rm[0]), 0, W2 - 1)); lm['crown'] = [cx, int(np.nonzero(head[:, cx])[0][0]) if head[:, cx].any() else 14]
        # ears sit behind the edge of the face mesh; how far depends on the turn, measured on the three pattern drawings
        for k, e in (('earL', 234), ('lobeL', 234), ('earR', 454)):
            off = [np.subtract(base['head']['views'][u]['lm'][k], EARS[u][e]) for u in VIEWS]; o = [np.interp(yaw, (0, 45, 90), [q[c] for q in off]) for c in (0, 1)]; lm[k] = [int(new[e][0] + o[0] * f), int(new[e][1] + o[1] * f)]
        write(raw / f'mask_head_{v}.png', cv2.GaussianBlur(head.astype(np.uint8) * 255, (0, 0), 1)); out['headMask'] = f'mask_head_{v}.png'; out['hairOnlyBelow'] = H
        bare = cv2.morphologyEx((isskin & low & ~hairy).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9))); n, L, st, _ = cv2.connectedComponentsWithStats(bare); bare = (L == 1 + st[1:, 4].argmax()).astype(np.uint8) * 255 if n > 1 else bare * 0      # only skin is taken from below the jaw, never clothes
        write(raw / f'mask_neck_{v}.png', bare); out['neckMask'] = f'mask_neck_{v}.png' if (bare > 0).sum() > 45000 else None      # too little skin to see: the neck is drawn new
        # neck: the run of skin at the collar
        ny = min(H - 1, 1130); row = cv2.morphologyEx((isskin & ~hairy).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 31)))[ny]; c = int(np.mean(b['neckEdge'])) + pad; idx = np.nonzero(row)[0]
        if len(idx):
            c = int(idx[np.abs(idx - c).argmin()]); l = r = c
            while l > 0 and row[l - 1]: l -= 1
            while r < W2 - 1 and row[r + 1]: r += 1
        ok = len(idx) and 230 < r - l < 520; nc = (out['jaw'][0][0] + out['jaw'][-1][0]) / 2 if v == 'front' else np.mean(b['neckEdge']) + pad; nw = float(person.get('neckWidthCm', 11.2)) * spec['head']['pxPerCm'] / 2; nw = min(nw, slim) if v != 'front' else nw; cm_ = spec['head']['pxPerCm']; lx_ = lm['lobeL'][0]
        if v == 'front':      # a narrow jaw needs a slimmer neck
            jm = int(JP[:, 1].argmax()); yy_ = max(new[61][1] + 30, JP[0, 1], JP[-1, 1]); at_ = lambda q: float(np.interp(yy_, *q[np.argsort(q[:, 1])].T[::-1])); slim = .94 * abs(at_(JP[jm:]) - at_(JP[:jm + 1])) / 2; nw = min(nw, slim)
        nape = head & hairy & (np.arange(W2)[None] < lx_ - .3 * cm_) if v != 'front' else head & hairy; rows_ = np.nonzero(nape.sum(1) > 12)[0]; out['hairBottom'] = hb_ = int(min(rows_[-1], max(p[1] for p in out['jaw']) - 40)) if len(rows_) else lm['lobeL'][1]
        if v == 'three_quarter': nc = lx_ - 1.7 * cm_ + nw      # the neck begins behind the ear
        if v == 'profile' and len(rows_): nc = np.median([np.nonzero(nape[y])[0][0] for y in range(hb_ - int(2.2 * cm_), hb_ - int(.8 * cm_)) if nape[y].any()] or [nc - nw]) + .5 * cm_ + nw      # and seen from the side, just inside the hairline
        ne = [int(nc - nw), int(nc + nw)]; out['neckEdge'] = ne; lm['neckL'] = [ne[0] - 60, 1180]; lm['neckR'] = [ne[1] + 60, 1180]; lm['neckB'] = [int(np.mean(ne)), 1360]
        low_cm = float(person.get('neckCm', .6)); out['anchor'][1] = int(round(max(p[1] for p in out['jaw']) + low_cm * spec['head']['pxPerCm'])); spec['head']['neckBlend'] = 200
        out['lm'] = lm
        for e in ('eyeL', 'eyeR'):
            o = {'up': mp3(b[e]['up']), 'lo': mp3(b[e]['lo'])}; i = mp3([b[e]['iris'][:2]])[0]; k = np.ptp([p[0] for p in o['up']]) / max(1, np.ptp([p[0] for p in b[e]['up']])); o['iris'] = i + [max(4, int(round(b[e]['iris'][2] * k))), max(8, int(round(b[e]['iris'][3] * k)))]
            if 'vis' in b[e]: o['vis'] = b[e]['vis']
            out[e] = o
        out['mouth'] = {'L': mp3([b['mouth']['L']])[0], 'R': mp3([b['mouth']['R']])[0], 'top': mp3(b['mouth']['top']), 'bot': mp3(b['mouth']['bot'])}
        # brows as they are drawn: dark pixels around the expected place
        ink = cv2.cvtColor(big, cv2.COLOR_BGR2GRAY); erase = np.zeros((H, W2), np.uint8)
        for p in b['erase']: cv2.fillPoly(erase, [np.array(mp3(p), np.int32)], 255)
        for e in ('browL', 'browR'):
            P = np.array(mp3(b[e])); z = np.zeros((H, W2), np.uint8); cv2.fillPoly(z, [cv2.convexHull(P.astype(np.int32))], 255); z = cv2.dilate(z, np.ones((34, 22))); z[cv2.dilate((np.array(ink) * 0 + (np.arange(H)[:, None] > min(p[1] for p in out['eye' + e[-1]]['up']) - 8)).astype(np.uint8), np.ones((1, 1))) > 0] = 0
            sk = float(np.median(ink[(z > 0) & isskin])) if ((z > 0) & isskin).any() else 170.; dk = ((ink < sk - 45) & (z > 0) & ~cv2.dilate(hairy.astype(np.uint8), np.ones((3, 3))).astype(bool)).astype(np.uint8); dk = cv2.morphologyEx(dk, cv2.MORPH_CLOSE, np.ones((9, 9))); n, L, st, _ = cv2.connectedComponentsWithStats(dk); w0 = np.ptp(P[:, 0])
            if n > 1 and v != 'profile':
                i = 1 + st[1:, 4].argmax(); X, Y, BW, BH, A = st[i]
                if .6 * w0 < BW < 1.35 * w0 and BH < 90:
                    cc = (L == i); xs2 = [X + 3, X + BW * .15, X + BW * .45, X + BW * .92, X + BW - 3]; up = lambda x: float(np.nonzero(cc[:, int(x)])[0][0]); dn = lambda x: float(np.nonzero(cc[:, int(x)])[0][-1]); Q = [[xs2[0], (up(xs2[0]) + dn(xs2[0])) / 2], [xs2[1], up(xs2[1])], [xs2[2], up(xs2[2])], [xs2[3], up(xs2[3])], [xs2[4], dn(xs2[4])], [X + BW * .7, dn(X + BW * .7)], [X + BW * .35, dn(X + BW * .35)], [X + 6, dn(X + 6)]]
                    if e == 'browR': Q = [[2 * X + BW - x, 0] for x, _ in Q]; Q = [[x, y] for (x, _), y in zip(Q, [(up(X + BW - 4) + dn(X + BW - 4)) / 2, up(Q[1][0]), up(Q[2][0]), up(Q[3][0]), dn(max(X, Q[4][0])), dn(Q[5][0]), dn(Q[6][0]), dn(Q[7][0])])]
                    P = np.array(Q); dk_ = np.median(big[cc], 0); hc = np.median(big[head & hairy & ~low], 0) if (head & hairy & ~low).sum() > 500 else dk_; cols['brow'] = '#%02x%02x%02x' % tuple(int(x) for x in (dk_ * .65 + hc * .35)[::-1])
                erase |= cv2.dilate((L == i).astype(np.uint8) * 255, np.ones((21, 21)))
            out[e] = np.round(P).astype(int).tolist()
        # a moustache stays on top of the live mouth: keep it as its own small layer
        lipz = np.zeros((H, W2), np.uint8); up = np.array([lm['noseBase'], lm['mouthL'], lm['mouthR']]); x0, x1 = sorted((lm['mouthL'][0], lm['mouthR'][0])); cv2.rectangle(lipz, (int(x0 - 50), int(lm['noseBase'][1]) + 6), (int(x1 + 50), int(lm['mouthC'][1]) + 26), 255, -1)
        lz = lb[..., 0][(lipz > 0) & solid]; lit = float(np.median(lb[..., 0][isskin & (lipz > 0)])) if (isskin & (lipz > 0)).any() else 80.; dark = lb[..., 0] < (lit + float(np.percentile(lz, 15))) / 2 - 4      # lips are lighter than a moustache and must stay under it
        hr = cv2.morphologyEx(((~isskin) & dark & (lipz > 0) & solid).astype(np.uint8), cv2.MORPH_OPEN, np.ones((15, 15))); hr = cv2.dilate(hr, np.ones((13, 13))) & (lipz > 0) & ~isskin & (cv2.dilate(dark.astype(np.uint8), np.ones((3, 3))) > 0); share = float(hr.sum()) / max(1, (x1 - x0) * 60)
        if share > .45: write(raw / f'mask_over_{v}.png', cv2.GaussianBlur(hr.astype(np.uint8) * 255, (0, 0), 1)); out['over'] = f'mask_over_{v}.png'; erase[hr > 0] = 0
        write(raw / f'mask_erase_{v}.png', erase); out['erase'] = f'mask_erase_{v}.png'
        if long_ > .5:
            for k in ('backHair', 'backHair2'):
                if k in b: out[k] = mp3(b[k])
        spec['head']['views'][v] = out; write(raw / f'head_{v}.png', np.dstack([big, a2]))
        print(f'{v}: turn {yaw}, points placed, brows measured, long hair {long_:.2f}, moustache {share:.2f}, neck {ne[1] - ne[0]} px')
    if not all('over' in spec['head']['views'][v] for v in VIEWS):
        for v in VIEWS: spec['head']['views'][v].pop('over', None)
    calm(spec['head']['views'])
    spec['head']['colors'].update(cols); spec['head']['sway'] = round(float(np.mean(sway)), 2); torso(d, base, spec); (d / 'character.json').write_text(json.dumps(spec, indent=1, ensure_ascii=False), 'utf8')
    sys.path.insert(0, str(HERE)); import build_character as B; B.main(d)


FACE = {'eyeL', 'eyeR', 'bridge', 'noseTip', 'noseBase', 'mouthL', 'mouthC', 'mouthR', 'lipShadow', 'chin', 'chinL', 'chinR', 'crown', 'neckL', 'neckR', 'neckB'}
def calm(views, limit=1.9):
    """Points on the far side of a turned head lie close together. When the head turns back they run apart and tear the drawing,
    so points whose neighbours move away too fast are left out for that view (the engine then lets the face carry them)."""
    for i, v in enumerate(VIEWS):
        me = views[v]; skip = set(me.get('skip', []))
        while True:
            worst = (limit, None)
            for u in VIEWS[max(0, i - 1):i + 2]:
                if u == v: continue
                A = {k: np.subtract(p, me['anchor']) for k, p in me['lm'].items() if k not in skip}; B = {k: A[k] * .4 + np.subtract(views[u]['lm'][k], views[u]['anchor']) * .6 for k in A}
                for k in A:
                    if k in FACE: continue
                    for q in A:
                        if q == k: continue
                        d0 = np.linalg.norm(A[k] - A[q]); d1 = np.linalg.norm(B[k] - B[q]); flip = (A[k] - A[q]) @ (B[k] - B[q]) < 0 and d0 > 25; r = max(d1 / max(d0, 1), 9 if flip else 0)
                        if d0 < 260 and r > worst[0]: worst = (r, k)
            if worst[1] is None: break
            skip.add(worst[1])
        if skip: me['skip'] = sorted(skip); print(f'{v}: points left out so the turn stays calm:', ', '.join(me['skip']))

def torso(d, base, spec):
    """Garment points from the silhouette; without own drawings the character wears the coat of the pattern."""
    raw = d / 'art' / 'raw'; old = json.loads((d / 'character.json').read_text('utf8')) if (d / 'character.json').exists() else {}
    if old.get('clothes'): spec['torso'], spec['cloth'], spec['clothes'] = old['torso'], old['cloth'], old['clothes']; return      # dressed by clothes.py
    for v in VIEWS:
        f = d / 'drawings' / f'torso_{v}.png'; b = base['torso']['views'][v]; r = cv2.imread(str(BASE / 'art' / 'raw' / f'torso_{v}.png'), -1)
        if not f.exists(): cv2.imwrite(str(raw / f'torso_{v}.png'), r); continue
        im = read(f); al = cut(im); bx = lambda a: (np.nonzero((a > 128).any(0))[0][[0, -1]], np.nonzero((a > 128).any(1))[0][[0, -1]]); (a0, a1), (b0, b1) = bx(al); (r0, r1), (s0, s1) = bx(r[..., 3]); k = (s1 - s0) / (b1 - b0); cx = (a0 + a1) / 2; rx = (r0 + r1) / 2; w = r.shape[1]; pad = max(0, int((a1 - a0) * k / 2 - rx + 8)); W2 = max(w + pad, int(rx + pad + (a1 - a0) * k / 2 + 8)); M = np.array([[k, 0, rx + pad - cx * k], [0, k, s0 - b0 * k]])
        big = cv2.warpAffine(im, M, (W2, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); a2 = cv2.warpAffine(al, M, (W2, H)); R = r[..., 3] > 128; N = a2 > 128
        def move(p):       # same relative place between the left and right outline at this height
            y = int(np.clip(p[1], s0 + 2, s1 - 2)); i, j = np.nonzero(R[y])[0][[0, -1]]; n = np.nonzero(N[y])[0]
            if not len(n): return [p[0] + pad, p[1]]
            return [int(n[0] + (p[0] - i) / max(1, j - i) * (n[-1] - n[0])), p[1]]
        o = {**b, 'anchor': [b['anchor'][0] + pad, 0], 'lm': {q: move(p) for q, p in b['lm'].items()}, 'opening': [move(p) for p in b['opening']]}; spec['torso']['views'][v] = o; write(raw / f'torso_{v}.png', np.dstack([big, a2]))
        if v == 'front':
            z = cv2.erode(N.astype(np.uint8), np.ones((41, 41))) > 0; px = big[z].astype(np.float32); _, lab, c = cv2.kmeans(px[::7], 4, None, (3, 20, 1), 2, cv2.KMEANS_PP_CENTERS); n = np.bincount(lab.ravel()); L = c @ [.11, .59, .3]; m = c[n.argmax()]; hx = lambda q: '#%02x%02x%02x' % tuple(int(np.clip(x, 0, 255)) for x in q[::-1])
            for g in ('sleeve', 'breeches'): spec['cloth'][g].update(base=hx(m), shade=hx(m * .68), light=hx(m * 1.22 + 4))


def main():
    if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf8')
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest='c', required=True)
    a = sp.add_parser('find'); a.add_argument('name'); a.add_argument('words'); a.add_argument('--limit', default='8')
    a = sp.add_parser('scan'); a.add_argument('name'); a.add_argument('sources', nargs='+')
    a = sp.add_parser('draw'); a.add_argument('name'); a.add_argument('--with', dest='engine', choices=('local', 'antigravity'), default='local'); a.add_argument('--parts', default='head'); a.add_argument('--clothes', default='a dark three-piece suit jacket with waistcoat, white shirt collar and tie'); a.add_argument('--note', default=''); a.add_argument('--tries', type=int, default=3); a.add_argument('--again', action='store_true')
    for c in ('pick', 'rig'): sp.add_parser(c).add_argument('name')
    a = ap.parse_args()
    if a.c == 'find':
        out = CH / a.name / 'photos'; subprocess.run([sys.executable, str(ENG.parent / 'scripts' / 'scout_media.py'), '--query', a.words, '--kind', 'image', '--limit', a.limit, '--out-dir', str(out), '--credits', str(CH / a.name / 'credits.md')], check=True); scan(a.name, [out])
    elif a.c == 'scan': scan(a.name, a.sources)
    elif a.c == 'draw': draw(a)
    elif a.c == 'pick': pick(a.name)
    else:
        rig(a.name); import proportions; proportions.report(a.name)


if __name__ == '__main__': main()
