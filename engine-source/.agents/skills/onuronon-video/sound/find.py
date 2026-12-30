"""A sound that the library does not have. The fixed rule of the owner (2026-12-24): library, then free CC0 recordings, then a calculated sound; every new one is stored with its licence and reported.
  python sound.py find KIND [--words "zip,zipper"] [--place] [--tag "Zipper (clothing)"] [--db 3]     searches 19,873 CC0 recordings (FSD50K, from freesound.org), tests the best, stores up to three
  python sound.py find KIND --look            only shows the candidates        |  --take 12345,67890   stores exactly these
  python sound.py recipe KIND '{"layers":[...]}' [--place]     a calculated sound without programming, when no recording fits
`sound.py FILM/sound.json` does the search by itself for a sound it does not know. Everything new is in library/added.json, so an update of the library never deletes it."""
import argparse,collections,concurrent.futures as cf,datetime,gzip,json,os,re,struct,subprocess,sys,tarfile,tempfile,time,urllib.request,zlib
import numpy as np
from scipy.signal import find_peaks,resample_poly
HERE=os.path.dirname(os.path.abspath(__file__)); LIB=os.path.join(HERE,'library'); ADDED=os.path.join(LIB,'added.json'); SR=48000; CC0='CC0 1.0'
ZENODO='https://zenodo.org/records/4060432/files/'; EARS='sherpa-onnx-ced-small-audio-tagging-2024-04-19'; EAR_URL=f'https://github.com/k2-fsa/sherpa-onnx/releases/download/audio-tagging-models/{EARS}.tar.bz2'
# stay calculated: signs of a film, not things of the world; and those for which the search of 2026-12-24 found nothing better. Wind: all free recordings were tested, they are noise in the microphone.
DESIGNED={'boom','impact','count','route','shimmer','slowfall','swell','tick','turn_on','whoosh','pop','soft_hit','step_soft','roll','fruit','paw','heart','laboratory','page','room','space','wind','storm_wind','snow_wind'}
# better words than the name itself, for sounds that this project uses often
WORDS=dict(heart='heartbeat,heart beat',page='page turn,page flip,turning pages',metal='metal clang,metal hit,clank',engine='engine idle,engine running,idling',machine='factory machine,machinery,industrial machine',laboratory='laboratory',paw='dog walking,dog footsteps',fruit='apple drop,fruit drop',splash='splash,water splash',bubbles='bubbles,bubbling')
class NoNet(Exception): pass
def added():
    if os.path.exists(ADDED):
        with open(ADDED,encoding='utf8') as f: return json.load(f)
    return dict(effects={},sources={},recipes={},levels={},searched={},log=[])
def keep(A):
    with open(ADDED+'.tmp','w',encoding='utf8') as f: json.dump(A,f,ensure_ascii=False,indent=1)
    os.replace(ADDED+'.tmp',ADDED)
def shelf():
    with gzip.open(os.path.join(HERE,'free_sounds.json.gz'),'rt',encoding='utf8') as f: return json.load(f)
stem=lambda w: re.sub(r'(ing|ers|er|es|s|ed)$','',w) if len(w)>4 else w
def words(s): return [stem(w) for w in re.findall(r'[a-z]+',re.sub(r'([a-z])([A-Z])',r'\1 \2',s).lower())]
def search(S,phrases):
    """Best text matches first: every word of one phrase must be there; the title counts most, then the labels that people checked, then the tags of the author."""
    O=[]
    for k,(_,title,tags,labels,by,*_z) in S.items():
        T,L,G=set(words(title)),set(words(labels.replace('_',' '))),set(words(tags)); best=0
        for p in phrases:
            if p and all(w in T or w in L or w in G for w in p): best=max(best,sum(3*(w in T)+3*(w in L)+(w in G) for w in p)/len(p))
        if best: O.append((best-.12*max(0,labels.count(',')-3)-(3 if 'Music' in labels.split(',') else 0),k))
    return [k for s,k in sorted(O,key=lambda q: (-q[0],int(q[1]))) if s>=1]
def piece(name,a,n):
    err=None
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(ZENODO+name+'?download=1',headers={'Range':f'bytes={a}-{a+n-1}'}),timeout=40) as r:
                if r.status!=206: raise OSError('the server sent no part of the file')
                return r.read()
        except Exception as e: err=e; time.sleep(1+2*i)
    raise NoNet(f'zenodo.org cannot be reached ({err})')
def fetch(q,path):
    """One clip out of the big archive, without loading the archive (checked against its length)."""
    s,_,_,_,_,m,cs,us,dk,off,n=q; last=(5,1)[s]; f=lambda d: f"FSD50K.{('dev','eval')[s]}_audio."+('zip' if d>=last else f'z{d+1:02d}'); need=30+n+400+cs; b=piece(f(dk),off,need)
    if len(b)<need and dk<last: b+=piece(f(dk+1),0,need-len(b))
    if b[:4]!=b'PK\x03\x04': raise NoNet('the archive has changed')
    x,y=struct.unpack('<HH',b[26:30]); r=b[30+x+y:30+x+y+cs]; w=zlib.decompress(r,-15) if m==8 else r
    if len(w)!=us: raise NoNet('a clip came incomplete')
    with open(path,'wb') as o: o.write(w)
def tagger():
    """The sound recogniser (CED, 23 MB, loaded once). None when sherpa-onnx is not installed or the model cannot be loaded."""
    try: import sherpa_onnx as S
    except ImportError: return None
    d=os.path.join(HERE,'ears'); F=('model.int8.onnx','class_labels_indices.csv')
    if not all(os.path.exists(os.path.join(d,n)) for n in F):
        try:
            os.makedirs(d,exist_ok=True)
            with tempfile.TemporaryDirectory() as t:
                p=os.path.join(t,'e'); urllib.request.urlretrieve(EAR_URL,p)
                with tarfile.open(p) as z:
                    for n in F:
                        with open(os.path.join(d,n+'.tmp'),'wb') as o: o.write(z.extractfile(f'{EARS}/{n}').read())
                        os.replace(os.path.join(d,n+'.tmp'),os.path.join(d,n))
        except Exception as e: print(f'The recogniser could not be loaded ({e}).'); return None
    T=S.AudioTagging(S.AudioTaggingConfig(model=S.AudioTaggingModelConfig(ced=os.path.join(d,F[0]),num_threads=4),labels=os.path.join(d,F[1]),top_k=527))
    def hear(x):
        x=resample_poly(x.mean(1),1,3).astype(np.float32); x=x/(max(1e-6,np.abs(x).max())*1.1); x=np.concatenate([x,np.zeros(1600,np.float32)]*3) if len(x)<16000 else x[:160000]
        s=T.create_stream(); s.accept_waveform(16000,np.ascontiguousarray(x)); return {e.name:e.prob for e in T.compute(s)}
    return hear
def names(t): return set(words(t.replace('_',' ')))
def expected(S,C,phrases,all_tags,tag):
    """(names, exact): what the recogniser should answer. Exact is a name with all searched words in it. Else it is only the label that many matches share: good for sorting, not for deciding ("dog" for "dog walking" would also accept a dog that eats)."""
    if tag: return {tag},True
    E={t for t in all_tags for p in phrases if p and set(p)<=names(t)}
    if E: return E,True
    n=collections.Counter(l for k in C[:12] for l in S[k][3].split(',')); total=collections.Counter(l for q in S.values() for l in q[3].split(',')); G=[l for l,c in n.items() if c>=max(3,.5*min(12,len(C))) and total[l]<900]
    if not G: return set(),False
    w=names(min(G,key=total.get)); return {t for t in all_tags if names(t)==w},False
def env(x): n=SR//200; m=len(x)//n; return 20*np.log10(np.sqrt((x[:m*n]**2).mean(1).reshape(m,n).mean(1))+1e-7),n
def fade(x,i,o): x=x.copy(); i=int(i*SR); o=min(int(o*SR),len(x)//2); x[:i]*=np.linspace(0,1,i)[:,None]; x[len(x)-o:]*=np.cos(np.linspace(0,np.pi/2,o))[:,None]**2; return x
def cut(x,place,snd):
    """The useful part, or None with a reason: the most even part for a place; for a sound its loudest event from beginning to end."""
    if (np.abs(x)>.995).mean()>.004: return None,'broken by loudness'
    x=snd.filt(x,60,'high'); e,h=env(x)
    if len(e)<16: return None,'too short'
    if place:
        if len(x)<7*SR: return None,'too short for a place'
        w=int(min(20*SR,len(x)*.92)//h); st=[(np.std(e[i:i+w])+(e[i:i+w].max()-np.median(e[i:i+w]))*.4,i) for i in range(0,max(1,len(e)-w),20)]; s,i=min(st)
        if s>14: return None,'not even enough for a place'
        y=x[i*h:(i+w)*h]; return np.clip(y*(.05/np.sqrt((y**2).mean())),-1,1),''
    top=int(e.argmax()); on=np.flatnonzero(e>e[top]-32); a=b=top      # the event around the loudest moment; pauses up to 0.35 s belong to it
    for i in on[on<top][::-1]:
        if a-i>70 or top-i>600: break
        a=i
    for i in on[on>top]:
        if i-b>70 or i-a>1200: break
        b=i
    if e[top]-np.percentile(e,5)<14 and len(x)>1.5*SR: return None,'too much noise behind it'
    y=x[max(0,(a-2)*h):(b+6)*h]
    if len(y)<.06*SR: y=x[max(0,(a-2)*h):(a+20)*h]
    return fade(y/np.abs(y).max()*.9,.002,.08 if len(y)<SR else .25),''
def store(kind,G,place,db,why):
    A=added(); d=os.path.join(LIB,kind); os.makedirs(d,exist_ok=True); R=[]
    for k,q,y,sure in G:
        f=f'{kind}/new_{k}.flac'; subprocess.run(['ffmpeg','-y','-v','error','-f','f32le','-ar',str(SR),'-ac','2','-i','-','-sample_fmt','s16',os.path.join(LIB,f)],input=np.asarray(y,np.float32).tobytes(),check=True)
        A['sources'][k]=dict(title=q[1],author=q[4],url=f'https://freesound.org/s/{k}/',licence=CC0); R.append(dict(file=f,source=k,dur=round(len(y)/SR,2),**({'bed':1} if place else {'long':1} if len(y)>3*SR else {})))
        A['log'].append(dict(kind=kind,way='recorded',title=q[1],author=q[4],url=f'https://freesound.org/s/{k}/',licence=CC0,sure=sure,why=why,date=str(datetime.date.today())))
    A['log']=[l for l in A['log'] if l['kind']!=kind or l['date'] and l['url'] in {A['sources'][r['source']]['url'] for r in R}]; A['effects'][kind]=R; A['searched'].pop(kind,None)
    if db is not None: A['levels'][kind]=db
    keep(A)
def find(kind,say='',place=False,tag='',take=(),look=False,db=None,auto=False):
    """Returns 'stored', 'unsure' (candidates are printed, a person or the AI decides), 'nothing' or 'offline'."""
    import sound as snd
    S=shelf(); P=[words(p) for p in (say or WORDS.get(kind) or kind.replace('_',' ')).split(',')]; C=[k for k in take if k in S] if take else search(S,P)[:24]; wrong=[k for k in take if k not in S]
    if wrong: raise SystemExit(f"Not in the list of CC0 recordings: {', '.join(wrong)}. Only recordings of that list have a checked licence.")
    print(f'"{kind}": '+(f'{len(C)} free recordings to test' if C else 'no free recording with these words')+(f' for {say}' if say else ''),flush=True)
    def nothing(r):
        if r!='offline': A=added(); A['searched'][kind]=str(datetime.date.today()); keep(A)
        return r
    if not C: return nothing('nothing')
    hear=tagger(); all_tags=[]
    if hear: all_tags=list(hear(np.random.default_rng(0).standard_normal((SR,2))))
    E,exact=expected(S,C,P,all_tags,tag) if hear else (set(),True); W=[]      # without the recogniser the labels count, which people checked for this collection
    labelled=lambda k: any(p and set(p)<=names(l) for p in P for l in S[k][3].split(',')) and S[k][3].count(',')<5
    with tempfile.TemporaryDirectory() as T:
        def get(k):
            try: fetch(S[k],f'{T}/{k}.wav')
            except NoNet as e: return str(e)
        with cf.ThreadPoolExecutor(8) as p: bad=[r for r in p.map(get,C) if r]
        if len(bad)==len(C): print('No connection:',bad[0]); return 'offline'
        for k in C:
            if not os.path.exists(f'{T}/{k}.wav'): continue
            x=snd.read(f'{T}/{k}.wav'); y,why=cut(x,place,snd); q=S[k]
            if y is None:
                if take: print(f'  {k} left out: {why}')
                continue
            t=hear(y) if hear else {}; top=[n for n in sorted(t,key=t.get,reverse=True) if n!='Sound effect'][:3]; p=max((t.get(n,0) for n in E),default=0) if hear else .5*labelled(k); noise=max(t.get(n,0) for n in ('Speech','Music')) if t else 0; clean=not t or noise<.3 or bool(E&{'Speech','Music'})
            W.append((p,clean,k,y,top,round(len(y)/SR,1)))
    W.sort(key=lambda w: (-w[0]*w[1],C.index(w[2])))
    if E: print('  '+('the recogniser should hear: ' if exact else 'sorted by (not exact enough to decide): ')+', '.join(sorted(E)[:4]))
    for p,ok,k,_,top,d in W[:8]: print(f'  {k:>7} {d:5.1f} s  sure {p:.2f}  hears {", ".join(top) or "-"}  | {S[k][1][:50]}{"" if ok else "  (speech or music in it)"}')
    if look: return 'unsure'
    if take: G=[(k,S[k],y,'chosen by hand') for _,_,k,y,_,_ in W]
    else: G=[(k,S[k],y,f'recogniser {p:.2f}' if hear else 'label checked by people') for p,ok,k,y,_,_ in W if exact and ok and p>=.3][:3]
    if G:
        store(kind,G,place,db,'needed by a film' if auto else 'asked for'); print(f'  STORED as "{kind}": '+'; '.join(f'{q[1]} by {q[4]}, {CC0}, https://freesound.org/s/{k}/' for k,q,_,_ in G)); return 'stored'
    if not W: return nothing('nothing')
    print('  Nothing is sure enough to be used without a person or the AI. '+f'Fits one? sound.py find {kind}{" --place" if place else ""} --take ID. Else other words (--words), or a calculated sound: sound.py recipe {kind} ...'); return nothing('unsure')
# ---- calculated sounds from a recipe
def bake(spec,place=False):
    """A recipe becomes a function like those in calc.py. Layers: noise {band:[lo,hi]} or tone {hz, to, parts:[..], wobble, rate}; all: gain, start, length, attack, decay (how fast it dies, 0 stays), repeat:[shortest, longest pause]."""
    import calc
    def one(R,l,d):
        n=max(64,int(min(l.get('length',d),d)*SR)); t=np.arange(n)/SR
        if 'band' in l: x=calc.bp(R.standard_normal(n),*l['band'],1); x=x/(np.abs(x).max()+1e-9)
        else: f=np.interp(t,[0,t[-1]],[l['hz'],l.get('to',l['hz'])])*(1+l.get('wobble',0)*np.sin(2*np.pi*l.get('rate',5)*t))*R.uniform(.98,1.02); p=2*np.pi*np.cumsum(f)/SR; x=sum(np.sin(p*q)/(1+i) for i,q in enumerate(l.get('parts',[1])) if l['hz']*q<20000)
        x=x*np.minimum(1,t/max(.001,l.get('attack',.002)))*np.exp(-t*l.get('decay',0)); r=min(n//2,int(.01*SR)); x[n-r:]*=np.linspace(1,0,r); return x*l.get('gain',1)
    def f(R,d=0):
        d=d or spec.get('length',1); o=np.zeros(int(d*SR))
        for l in spec['layers']:
            at=l.get('start',0)
            while at<d:
                x=one(R,l,d-at); i=int(at*SR); x=x[:len(o)-i]; o[i:i+len(x)]+=x*(R.uniform(.7,1) if 'repeat' in l else 1)
                if 'repeat' not in l: break
                at+=R.uniform(*l['repeat'])
        return np.stack([o,o],1) if place else o
    return f
def recipe(kind,text,place=False,db=None):
    try: spec=json.loads(text)
    except ValueError as e: raise SystemExit(f'The recipe is no valid JSON: {e}')
    if not spec.get('layers') or any(not ('band' in l or 'hz' in l) for l in spec['layers']): raise SystemExit('A recipe needs "layers"; each one has "band" (noise) or "hz" (tone). See references/sound.md')
    if any(len(l.get('repeat',[1,1]))!=2 or min(l.get('repeat',[1,1]))<.01 for l in spec['layers']): raise SystemExit('"repeat" is [shortest, longest] pause in seconds, at least 0.01')
    if any('band' in l and not 10<=l['band'][0]<l['band'][1]<=20000 for l in spec['layers']): raise SystemExit('"band" is [low, high] between 10 and 20000 Hz')
    x=bake(spec,place)(np.random.default_rng(1),6. if place else 0)
    if not np.isfinite(x).all() or np.abs(x).max()<1e-4: raise SystemExit('This recipe makes no sound.')
    A=added(); A['recipes'][kind]=dict(spec,**({'place':1} if place else {}))
    if db is not None: A['levels'][kind]=db
    A['log'].append(dict(kind=kind,way='calculated',title='made by a formula',author='',url='',licence='OWN',sure='listen to it',why='no recording fitted',date=str(datetime.date.today()))); keep(A); print(f'STORED as "{kind}", calculated, {len(x)/SR:.1f} s. Nobody else has rights in it. Listen: sound.py try {kind} OUT.wav')
def licences():
    import rights,sound
    p=os.path.join(HERE,'SOUND_LICENCES.md')
    with open(p,'w',encoding='utf8') as f: f.write(rights.page(sound.library()))
    g=os.path.abspath(os.path.join(HERE,*['..']*4,'Project_Guide','SOUND_LICENCES.md'))
    if os.path.exists(g):
        with open(p,encoding='utf8') as f, open(g,'w',encoding='utf8') as o: o.write(f.read())
def supply(P,known_s,known_p,lib,mode):
    """Called before a mix. Fills the gaps after the rule and returns (new kinds, problems)."""
    A=added(); want={}
    for e in P['sounds']: want[e['kind']]=want.get(e['kind'],False)
    for p in P['places']:
        for k in p['sounds']: want[k]=True
    import sound; new,bad=[],[]
    for k0,place in sorted(want.items()):
        k=sound.ALIAS.get(k0,k0); known=k in (known_p if place else known_s) or k in lib['effects']; calcd=k in (known_p if place else known_s)
        if k in lib['effects'] or known and (mode=='calculated' or k in DESIGNED or k in A['searched'] or k in A['recipes']): continue
        if not re.fullmatch(r'[a-z][a-z0-9_]*',k): bad.append(f'"{k}": use small letters and _'); continue
        r=find(k,place=place,auto=True)
        if r=='stored': new.append(k)
        elif not known: bad.append(f'"{k}": '+{'offline':'there is no connection to look for a free recording','unsure':'free recordings were found, but none is sure','nothing':'no free recording was found'}[r]+f'. Next: sound.py find {k}{" --place" if place else ""} --words "...", or sound.py recipe {k} ...')
        else: print(f'  "{k}": the calculated sound is used')
    if new: licences()
    return new,bad
def report(kinds,out):
    """new_sounds.md: sounds of this film that the owner was not told about yet, whether found by the mix, by hand or made by a recipe."""
    A=added(); L=[l for l in A['log'] if l['kind'] in kinds and not l.get('told')]; p=os.path.join(out,'new_sounds.md')
    if not L: return []
    with open(p,'w',encoding='utf8') as f: f.write('# New sounds in the library\n\nListen to them once: `sound.py try NAME OUT.wav`. They are stored for all later films.\n\n| Sound | Way | Title | Author | Licence | Link | How sure |\n|---|---|---|---|---|---|---|\n'+''.join(f"| {l['kind']} | {l['way']} | {l['title'].replace('|','/')} | {l['author']} | {l['licence']} | {l['url']} | {l['sure']} |\n" for l in L))
    for l in L: l['told']=os.path.basename(os.path.dirname(os.path.abspath(out)))
    keep(A); K=sorted({l['kind'] for l in L}); print(f'NEW SOUNDS, tell the owner and let them listen: {", ".join(K)}. See {p}'); return K
def main(a):
    p=argparse.ArgumentParser(prog='sound.py '+a[0],description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('kind')
    if a[0]=='recipe': p.add_argument('text')
    else: p.add_argument('--words',default=''); p.add_argument('--tag',default=''); p.add_argument('--take',default=''); p.add_argument('--look',action='store_true')
    p.add_argument('--place',action='store_true'); p.add_argument('--db',type=float); o=p.parse_args(a[1:])
    if not re.fullmatch(r'[a-z][a-z0-9_]*',o.kind): raise SystemExit('The name of a sound has small letters, numbers and _.')
    if a[0]=='recipe': recipe(o.kind,o.text,o.place,o.db); return 0
    import sound
    if o.kind in sound.library()['effects'] and not o.look and not o.take: print(f'The library has "{o.kind}" already. Hear it: sound.py try {o.kind} OUT.wav'); return 0
    r=find(o.kind,o.words,o.place,o.tag,[k for k in o.take.split(',') if k],o.look,o.db)
    if r=='stored': licences()
    return 0 if r=='stored' or o.look else 1
