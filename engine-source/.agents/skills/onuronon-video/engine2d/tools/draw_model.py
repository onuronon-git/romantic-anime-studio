#!/usr/bin/env python3
"""The free drawing model on this computer (FLUX.2 klein 4B, Apache 2.0, run by stable-diffusion.cpp, MIT).

  draw_model.py status        what is installed, where, how large
  draw_model.py install       download what is missing (about 9 GB), checked against the published fingerprints
  draw_model.py remove        delete this model folder's program and model files again; characters and drawings stay
Folder: D:\\Onuronon_Models, or set ONURONON_MODELS to another place. Needs no account and no graphics card."""
import sys, os, json, pathlib, subprocess, shutil, hashlib, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
ROOT = pathlib.Path(os.environ.get('ONURONON_MODELS') or ('D:/Onuronon_Models' if os.name == 'nt' and pathlib.Path('D:/').exists() else pathlib.Path.home() / 'Onuronon_Models'))
HF = 'https://huggingface.co/'
FILES = {      # file: (repository, path inside it)
    'flux-2-klein-4b-Q8_0.gguf': ('leejet/FLUX.2-klein-4B-GGUF', 'flux-2-klein-4b-Q8_0.gguf'),
    'flux-2-klein-4b-Q4_0.gguf': ('leejet/FLUX.2-klein-4B-GGUF', 'flux-2-klein-4b-Q4_0.gguf'),
    'Qwen3-4B-Q4_K_M.gguf': ('unsloth/Qwen3-4B-GGUF', 'Qwen3-4B-Q4_K_M.gguf'),
    'flux2-vae.safetensors': ('Comfy-Org/flux2-klein-4B', 'split_files/vae/flux2-vae.safetensors')}
UA = {'User-Agent': 'python-installer'}


def get(url): return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read())


def fetch(url, to, sha=None):
    part = to.with_name(to.name + '.part'); have = part.stat().st_size if part.exists() else 0; to.parent.mkdir(parents=True, exist_ok=True)
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers={**UA, 'Range': f'bytes={have}-'} if have else UA), timeout=120)
        with part.open('ab' if have and r.status == 206 else 'wb') as f: shutil.copyfileobj(r, f, 1 << 20)
    except urllib.error.HTTPError as e:
        if e.code != 416: raise      # 416: the part file is already complete
    if sha:
        h = hashlib.sha256()
        with part.open('rb') as f:
            for b in iter(lambda: f.read(1 << 22), b''): h.update(b)
        if h.hexdigest() != sha: part.unlink(); raise SystemExit(f'{to.name}: the download is damaged, please run install again')
    part.replace(to); print('  ready', to.name, flush=True)


def program(kind='cpu'): return next((ROOT / f'sd-{kind}').rglob('sd-cli.exe' if os.name == 'nt' else 'sd-cli'), None) if (ROOT / f'sd-{kind}').exists() else None


def install():
    if os.name != 'nt': raise SystemExit('The installer is for Windows.')
    jobs = []
    for n, (repo, path) in FILES.items():
        if (ROOT / 'models' / n).exists(): print('  have', n); continue
        tree = get(f"{HF}api/models/{repo}/tree/main/{'/'.join(path.split('/')[:-1])}".rstrip('/')); sha = next(f['lfs']['oid'] for f in tree if f['path'] == path); jobs.append((f'{HF}{repo}/resolve/main/{path}', ROOT / 'models' / n, sha))
    rel = get('https://api.github.com/repos/leejet/stable-diffusion.cpp/releases/latest')
    for kind, mark in (('cpu', 'win-cpu-x64'), ('vulkan', 'win-vulkan-x64')):
        if program(kind): print('  have program', kind); continue
        a = next(a for a in rel['assets'] if mark in a['name'] and a['name'].endswith('.zip')); z = ROOT / a['name']; fetch(a['browser_download_url'], z, (a.get('digest') or '').removeprefix('sha256:') or None); zipfile.ZipFile(z).extractall(ROOT / f'sd-{kind}'); z.unlink()
    with ThreadPoolExecutor(4) as ex: list(ex.map(lambda j: fetch(*j), jobs))
    status()


def status():
    print('Folder', ROOT)
    for n in FILES: f = ROOT / 'models' / n; print(f"  {'installed' if f.exists() else 'missing  '} {n}" + (f' {f.stat().st_size / 1e9:.1f} GB' if f.exists() else ''))
    for k in ('cpu', 'vulkan'): print(f"  {'installed' if program(k) else 'missing  '} program ({k})")


def remove():
    n = 0
    for p in [ROOT / 'models' / f for f in FILES] + [ROOT / 'sd-cpu', ROOT / 'sd-vulkan']:
        if p.is_dir(): shutil.rmtree(p); n += 1
        elif p.exists(): p.unlink(); n += 1
    print(f'Removed {n} items from {ROOT}. "draw_model.py install" brings them back.')


def settings():
    f = ROOT / 'settings.json'; s = {'program': 'vulkan' if program('vulkan') else 'cpu', 'model': 'flux-2-klein-4b-Q4_0.gguf', 'extra': ['--mmap', '--diffusion-fa', '--vae-tiling']}
    if f.exists(): s.update(json.loads(f.read_text('utf8')))
    return s


def ready():
    s = settings()
    if not program(s['program']) or not (ROOT / 'models' / s['model']).exists(): raise SystemExit('The free drawing model is not installed. Run: python tools/draw_model.py install   (about 9 GB), or use person.py draw NAME --with antigravity')


def small(ref):
    """Reference pictures on plain grey, at most 640 wide: every extra pixel in them costs time and memory."""
    import cv2, numpy as np
    im = cv2.imdecode(np.fromfile(str(ref), np.uint8), cv2.IMREAD_UNCHANGED)
    if im.ndim == 3 and im.shape[2] == 4: a = im[..., 3:] / 255.; im = (im[..., :3] * a + 214 * (1 - a)).astype(np.uint8)
    k = 640 / im.shape[1]; im = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else im
    f = ROOT / 'refs' / (hashlib.sha256(im.tobytes()).hexdigest()[:16] + '.png'); f.parent.mkdir(parents=True, exist_ok=True); cv2.imencode('.png', im)[1].tofile(str(f)); return f


def make(prompt, refs, out, seed=7, size=(640, 832), steps=4):
    """One picture from words and reference pictures. Slow without a graphics card; the result stays on this computer."""
    s = settings(); out = pathlib.Path(out); out.parent.mkdir(parents=True, exist_ok=True); M = ROOT / 'models'
    c = [str(program(s['program'])), '--diffusion-model', str(M / s['model']), '--vae', str(M / 'flux2-vae.safetensors'), '--llm', str(M / 'Qwen3-4B-Q4_K_M.gguf'), '-p', prompt, '--cfg-scale', '1.0', '--sampling-method', 'euler', '--steps', str(steps), '-W', str(size[0]), '-H', str(size[1]), '--seed', str(seed), '-o', str(out), *s['extra']]
    for r in refs: c += ['-r', str(small(r))]
    r = subprocess.run(c, capture_output=True, text=True, encoding='utf8', errors='replace')
    if r.returncode or not out.exists(): raise SystemExit('The drawing model failed:\n' + (r.stderr or r.stdout)[-1500:])
    return out


if __name__ == '__main__':
    c = sys.argv[1] if len(sys.argv) > 1 else ''
    {'install': install, 'status': status, 'remove': remove}.get(c, lambda: print(__doc__))()
