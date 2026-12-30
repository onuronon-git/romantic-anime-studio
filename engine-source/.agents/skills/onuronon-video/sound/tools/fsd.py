"""python fsd.py find TAG [TAG]   list CC0 clips   |  python fsd.py get id id ...  fetch single clips by HTTP range out of the split zips"""
import json,os,sys,csv,struct,urllib.request,zlib,os,concurrent.futures as cf,pickle,time
B=os.path.join(os.environ.get('SOUND_SOURCES','sound_sources'),'fsd','')      # folder with FSD50K.metadata and FSD50K.ground_truth from https://zenodo.org/records/4060432
def info():
    o={}
    for s in ('dev','eval'):
        I=json.load(open(f'{B}FSD50K.metadata/{s}_clips_info_FSD50K.json')); L={r['fname']:r['labels'] for r in csv.DictReader(open(f'{B}FSD50K.ground_truth/{s}.csv'))}
        for k,v in I.items():
            if 'zero' in v['license']: o[k]=dict(set=s,title=v['title'],tags=v['tags'],by=v['uploader'],lic=v['license'],labels=L.get(k,''),desc=v['description'][:150])
    return o
def rng(f,a=None,n=None,suf=None):
    for i in range(6):
        try:
            r=urllib.request.Request(f'https://zenodo.org/records/4060432/files/{f}?download=1',headers={'Range':f'bytes=-{suf}' if suf else f'bytes={a}-{a+n-1}'})
            return urllib.request.urlopen(r,timeout=60).read()
        except Exception as e: err=e; time.sleep(2+3*i)
    raise err
def toc(s):
    p=f'{B}{s}.toc'
    if os.path.exists(p): return pickle.load(open(p,'rb'))
    f=f'FSD50K.{s}_audio.zip'; t=rng(f,suf=9_000_000); e=t.rfind(b'PK\x05\x06'); size=struct.unpack('<I',t[e+12:e+16])[0]; c=t[e-size:e] if t[e-size:e-size+4]==b'PK\x01\x02' else None
    if c is None: i=t.rfind(b'PK\x06\x06'); size=struct.unpack('<Q',t[i+40:i+48])[0]; c=t[i-size:i]
    o={};p0=0
    while c[p0:p0+4]==b'PK\x01\x02':
        m,cs,us,n,x,k,dk=*struct.unpack('<H',c[p0+10:p0+12]),*struct.unpack('<II',c[p0+20:p0+28]),*struct.unpack('<HHHH',c[p0+28:p0+36]); off=struct.unpack('<I',c[p0+42:p0+46])[0]; nm=c[p0+46:p0+46+n].decode(); ex=c[p0+46+n:p0+46+n+x]
        o[os.path.basename(nm)[:-4]]=(m,cs,us,dk,off,n); p0+=46+n+x+k
    pickle.dump(o,open(p,'wb')); return o
def one(k,s,T):
    d=f'{B}wav/{k}.wav'
    if os.path.exists(d): return k,'have'
    m,cs,us,dk,off,n=T[k]; last={'dev':5,'eval':1}[s]; f=f'FSD50K.{s}_audio.'+('zip' if dk>=last else f'z{dk+1:02d}'); size=3221225472
    need=30+n+400+cs; b=rng(f,off,need)
    if len(b)<need and dk<last: f2=f'FSD50K.{s}_audio.'+('zip' if dk+1>=last else f'z{dk+2:02d}'); b+=rng(f2,0,need-len(b))
    assert b[:4]==b'PK\x03\x04',(k,b[:4],f); a,x=struct.unpack('<HH',b[26:30]); raw=b[30+a+x:30+a+x+cs]; w=zlib.decompress(raw,-15) if m==8 else raw; assert len(w)==us; open(d,'wb').write(w); return k,len(w)
if __name__=='__main__':
    I=info()
    if sys.argv[1]=='find':
        for t in sys.argv[2:]:
            r=[(k,v) for k,v in I.items() if t.lower() in v['labels'].lower().split(',')]; print('#',t,len(r))
            for k,v in r[:45]: print(k,v['title'][:60],'|',v['labels'][:70])
    elif sys.argv[1]=='labels':
        import collections; print(collections.Counter(l for v in I.values() for l in v['labels'].split(',')))
    else:
        os.makedirs(B+'wav',exist_ok=True); T={s:toc(s) for s in ('dev','eval')}
        with cf.ThreadPoolExecutor(8) as p:
            for r in p.map(lambda k: one(k,I[k]['set'],T[I[k]['set']]),[k for k in sys.argv[2:] if k in I]): print(*r)
