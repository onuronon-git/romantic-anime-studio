"""Small trained layers (LoRA) for Maya 2 Native: put them in, take them out, and write them into a copy of the model that the normal engine can load."""
import json, os, re
import torch
from torch import nn
WHERE = re.compile(r'^(backbone\.lm\.model\.layers\.\d+\.(self_attn\.[qkvo]_proj|mlp\.(gate|up|down)_proj)|depth\.groups\.\d+\.\d+\.(qkv|o|f1|f2)|depth\.cross\.\d+\.(q|kv|o))$')


class Lora(nn.Module):
    def __init__(s, base, rank, alpha):
        super().__init__(); s.base = base; s.scale = alpha / rank; d = base.weight.device
        s.a = nn.Parameter(torch.empty(rank, base.in_features, device=d)); s.b = nn.Parameter(torch.zeros(base.out_features, rank, device=d)); nn.init.kaiming_uniform_(s.a, a=5 ** .5)
    def forward(s, x): return s.base(x) + (x.to(s.a.dtype) @ s.a.T @ s.b.T * s.scale).to(x.dtype)
def put(model, rank=16, alpha=16):
    for p in model.parameters(): p.requires_grad_(False)
    names = [n for n, m in model.named_modules() if isinstance(m, nn.Linear) and WHERE.match(n)]; out = {}
    for n in names:
        up, last = n.rsplit('.', 1); parent = model.get_submodule(up); out[n] = Lora(getattr(parent, last), rank, alpha); setattr(parent, last, out[n])
    if not out: raise RuntimeError('No place for the trained layers was found: the voice tool has changed.')
    return out
def state(L): return {f'{n}.{k}': getattr(m, k).detach().to(torch.float16).cpu().contiguous() for n, m in L.items() for k in 'ab'}
def write(path, L, meta):
    from safetensors.torch import save_file
    save_file(state(L), path, metadata={k: str(v) for k, v in dict(meta, scale=next(iter(L.values())).scale).items()})


def merge(base, adapter, out, strength=1.):
    """base: folder of the released model. Writes a folder `out` with changed weight files and links to the rest."""
    from safetensors import safe_open
    from safetensors.torch import save_file
    os.makedirs(out, exist_ok=True)
    with safe_open(adapter, 'pt') as f: A = {k: f.get_tensor(k).float() for k in f.keys()}; scale = float(f.metadata()['scale']) * strength
    N = {k[:-2] for k in A}; done = set(); dev = 'cuda' if torch.cuda.is_available() else 'cpu'
    for n in os.listdir(base):
        src, dst = os.path.realpath(os.path.join(base, n)), os.path.join(out, n)
        if os.path.lexists(dst): os.remove(dst)
        if not n.endswith('.safetensors'): os.symlink(src, dst); continue
        T = {}
        with safe_open(src, 'pt') as f:
            meta = f.metadata()
            for k in f.keys():
                t = f.get_tensor(k); m = k[:-7] if k.endswith('.weight') else ''
                if m in N: t = (t.to(dev).float() + scale * (A[m + '.b'].to(dev) @ A[m + '.a'].to(dev))).to(t.dtype).cpu().contiguous(); done.add(m)
                T[k] = t
        save_file(T, dst, metadata=meta)
    if done != N: raise RuntimeError(f'{len(N - done)} trained layers do not fit this version of the model, for example {sorted(N - done)[:2]}')
    return out
