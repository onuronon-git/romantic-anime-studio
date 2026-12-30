"""Finds the best free recordings for a sound: python choose.py SOURCES 'search words (regex)' 'AudioSet name' [how many to test]
Fetches CC0 clips from FSD50K one by one and lets a sound recogniser (CED, runs on this computer) say how much each one sounds like the thing."""
import sys,glob,re,numpy as np,soundfile as sf
from scipy.signal import resample_poly
from math import gcd
import sherpa_onnx as S
def tagger(D):
    T=S.AudioTagging(S.AudioTaggingConfig(model=S.AudioTaggingModelConfig(ced=D+'/model.int8.onnx',num_threads=1),labels=D+'/class_labels_indices.csv',top_k=527))
    def f(x,sr):
        x=x.mean(1) if x.ndim>1 else x; g=gcd(sr,16000); x=resample_poly(x,16000//g,sr//g).astype(np.float32); x/=max(1e-6,np.abs(x).max())*1.1; x=np.concatenate([x,np.zeros(1600,np.float32)]*3) if len(x)<16000 else x[:160000]; s=T.create_stream(); s.accept_waveform(16000,np.ascontiguousarray(x)); return {e.name:e.prob for e in T.compute(s)}
    return f
if __name__=='__main__':
    import os; os.environ['SOUND_SOURCES']=sys.argv[1]; import fsd,concurrent.futures as cf
    src,words,name=sys.argv[1:4]; most=int(sys.argv[4]) if len(sys.argv)>4 else 40; I=fsd.info(); C=[k for k,v in I.items() if re.search(words,(v['title']+' '+' '.join(v['tags'])+' '+v['labels']).lower())][:most]; TT={s:fsd.toc(s) for s in ('dev','eval')}
    with cf.ThreadPoolExecutor(10) as p: list(p.map(lambda k: fsd.one(k,I[k]['set'],TT[I[k]['set']]),C))
    f=tagger(glob.glob(src+'/tag/*ced*')[0]); R=[]
    for k in C:
        x,sr=sf.read(f'{src}/fsd/wav/{k}.wav'); t=f(x,sr); top=max((n for n in t if n!='Sound effect'),key=t.get); R.append((t.get(name,0),k,round(len(x)/sr,1),top,round(t[top],2),I[k]['title'][:40]))
    print('##',name,len(C)); [print(f'{a:.2f}',*r) for a,*r in sorted(R,reverse=True)[:9]]
