"""The sound engine for every film: 2D cartoon, Manim, maps, motion graphics, photos, archive clips, simple figures.
  python sound.py new FOLDER [--video FILM.mp4] [--voice VOICE.mp3 --licence "OWN"]   writes a first sound.json
  python sound.py scan PATH [SceneName]      finds the moments that need a sound in a web scene, a Manim file or an engine2d film, writes events.json
  python sound.py join episode_manifest.json puts the sound lists of all scenes at their right times
  python sound.py FILM/sound.json [--mode recorded|calculated] [--video FILM.mp4] [--out FOLDER] [--draft]     makes voice, music, effects, place, mix, rights, credits
  python sound.py rights FILM/sound.json     only the licence check
  python sound.py find KIND [--words "..."]  a sound the library lacks: searches free CC0 recordings and stores it; `recipe` makes a calculated one (see find.py)
  python sound.py list [WORD]                every sound, mood and place, and in which ways it exists
  python sound.py try KIND OUT.wav           hear one sound: first recorded (A), then calculated (B)
Words of sound.json: references/sound.md"""
import json,sys,os,subprocess,re,argparse,hashlib,wave,shutil,datetime
import numpy as np
from scipy.signal import butter,sosfilt,sosfiltfilt,resample_poly,oaconvolve
from scipy.ndimage import minimum_filter1d,maximum_filter1d,uniform_filter1d
from math import gcd
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
import calc,composer,find as finder,rights as LAW
SR=48000; dB=lambda x: 10**(x/20); F4=np.float32
def jread(p):
    with open(p,encoding='utf8') as f: return json.load(f)
def jwrite(p,d):
    with open(p,'w',encoding='utf8') as f: json.dump(d,f,indent=1,ensure_ascii=False)
def ffread(p,a=0,n=0):      # any sound or film file, also mp3, m4a and mp4
    r=subprocess.run(['ffmpeg','-v','error',*(['-ss',str(a)] if a else []),'-i',p,*(['-t',str(n)] if n else []),'-map','0:a:0','-ac','2','-ar',str(SR),'-f','f32le','-'],capture_output=True)
    if r.returncode or not r.stdout: raise SystemExit(f'No sound could be read from {p}: '+r.stderr.decode(errors='replace')[-200:])
    return np.frombuffer(r.stdout,F4).reshape(-1,2).copy()
try: import soundfile as sf
except ImportError: sf=None
def read(p,a=0,n=0):
    if not os.path.exists(p): raise SystemExit(f'File not found: {p}')
    if sf is None or a or n or os.path.splitext(p)[1].lower() not in ('.wav','.flac'): return ffread(p,a,n)
    x,sr=sf.read(p,always_2d=True,dtype='float32'); g=gcd(sr,SR); x=resample_poly(x,SR//g,sr//g,axis=0) if sr!=SR else x
    return np.repeat(x,2,1) if x.shape[1]==1 else x[:,:2]
def write(p,x):      # 24 bit, piece by piece, so long films need little memory
    with wave.open(p,'wb') as w:
        w.setnchannels(2); w.setsampwidth(3); w.setframerate(SR)
        for i in range(0,len(x),SR*20): y=np.round(np.clip(x[i:i+SR*20],-1,1).astype(np.float64)*8388607).astype('<i4'); w.writeframes(y.reshape(-1,1).view(np.uint8).reshape(-1,4)[:,:3].tobytes())
def run(sos,x):      # exact filter in small memory
    sos=np.atleast_2d(sos); z=np.zeros((len(sos),2)+x.shape[1:]); o=np.empty(x.shape,F4)
    for i in range(0,len(x),1<<20): o[i:i+(1<<20)],z=sosfilt(sos,x[i:i+(1<<20)].astype(np.float64),axis=0,zi=z)
    return o
def filt(x,a,kind='low',o=2): return run(butter(o,a,kind,fs=SR,output='sos'),x)
def pitch(x,r):   # play faster or slower
    if abs(r-1)<1e-4: return x
    n=int(len(x)/r); t=np.arange(n)*r; i=np.minimum(t.astype(int),len(x)-2); f=(t-i)[:,None].astype(F4); return x[i]*(1-f)+x[i+1]*f
class Bank:
    """Gives any sound in both ways; a missing one falls back to the other way and is reported."""
    def __init__(s,mode,seed,modes=None): s.mode=mode; s.R=np.random.default_rng(seed); s.lib=library(); s.mem={}; s.last={}; s.used={}; s.notes=set(); s.own=modes or {}
    def file(s,f):
        if f not in s.mem: s.mem[f]=read(f'{HERE}/library/{f}')
        return s.mem[f]
    def tell(s,source,kind): s.used.setdefault(source,set()).add(kind)
    def way(s,kind,mode): return mode or s.own.get(kind) or s.mode
    def fx(s,kind,mode=None,dur=0):
        kind=ALIAS.get(kind,kind); mode=s.way(kind,mode); L=s.lib['effects'].get(kind)
        if mode=='recorded' and L:
            c=[i for i in range(len(L)) if i not in s.last.get(kind,[])] or list(range(len(L))); i=int(s.R.choice(c)); s.last[kind]=(s.last.get(kind,[])+[i])[-max(1,len(L)//2):]; s.tell(L[i]['source'],kind); x=s.file(L[i]['file']); x=x if L[i].get('long') else pitch(x,s.R.uniform(.955,1.045)); return cutto(x,dur) if dur else x
        if mode=='recorded' and kind in calc.KIND: s.notes.add(f'{kind}: no recording yet, calculated sound used')
        if kind not in calc.KIND:
            if L: s.notes.add(f'{kind}: cannot be calculated, left out in way B'); return None
            raise SystemExit(f'Sound "{kind}" is unknown. '+('It is a place sound: write it under "places". ' if kind in calc.BED else '')+'See: python sound.py list')
        x=np.asarray(calc.KIND[kind](s.R,dur) if dur else calc.KIND[kind](s.R)); x=x/np.abs(x).max()*.9; return np.stack([x,x],1)
    def bed(s,kind,d,mode=None):
        kind=ALIAS.get(kind,kind); mode=s.way(kind,mode); L=s.lib['effects'].get(kind); n=int(d*SR); X=int(1.5*SR)
        if L and not L[0].get('bed'): raise SystemExit(f'"{kind}" is a single sound, not a place: write it under "sounds".')
        if mode=='recorded' and L:
            o=np.zeros((n,2),F4); at=0; k=int(s.R.integers(len(L)))
            while at<n:      # pieces melt into each other at equal strength, so no seam is heard
                r=L[k%len(L)]; k+=1; s.tell(r['source'],kind); x=s.file(r['file'])
                if len(x)<3*X: continue
                y=x.copy(); w=np.sin(np.linspace(0,np.pi/2,X))[:,None]
                if at: y[:X]*=w
                y[-X:]*=w[::-1]; m=min(len(y),n-at); o[at:at+m]+=y[:m]; at+=len(y)-X
            return o
        if mode=='recorded' and kind not in ('room','space','wind','storm_wind','snow_wind'): s.notes.add(f'{kind}: no recording yet, calculated sound used')
        if kind not in calc.BED:
            if L: s.notes.add(f'{kind}: cannot be calculated, left out in way B'); return np.zeros((n,2),F4)
            raise SystemExit(f'Place sound "{kind}" is unknown. See: python sound.py list')
        o=np.zeros((n,2),F4); at=0
        while at<n:      # pieces of at most 40 seconds, so an hour of rain needs little memory
            m=min(n-at,40*SR); m=max(m,2*X); x=calc.BED[kind](s.R,m/SR)[:m].astype(F4); w=np.sin(np.linspace(0,np.pi/2,X))[:,None]; x*=.05/np.sqrt((x**2).mean())
            if at: x[:X]*=w
            last=at+m>=n
            if not last: x[-X:]*=w[::-1]
            q=min(len(x),n-at); o[at:at+q]+=x[:q]
            if last: break
            at+=m-X
        return o
    def note(s,inst,n,d,v,mode=None):
        mode=mode or s.own.get('music') or s.mode
        if inst in ('timpani','bassdrum','cymbal_swell'):
            if mode=='calculated': x=calc.drum(s.R,inst); x=x/np.abs(x).max(); return np.stack([x,x],1)*v
            L=s.lib['effects'][inst]; r=L[int(s.R.integers(len(L)))]; s.tell(r['source'],'music'); x=s.file(r['file'])
            if inst=='timpani' and n: k=n-r['note']; k-=12*round(k/12); x=pitch(x,2**(k/12))
            return x*v
        if mode=='calculated': x=calc.note(s.R,inst,440*2**((n-69)/12),d,v); x=x/np.abs(x).max(); return np.stack([x,x],1)*v**1.3
        L=s.lib['instruments'][inst]; lay=1 if v>.5 and any(r['layer'] for r in L) else 0; C=[r for r in L if r['layer']==lay] or L; m=min(abs(r['note']-n) for r in C); C=[r for r in C if abs(r['note']-n)==m]
        r=C[int(s.R.integers(len(C)))]; s.tell(r['source'],'music'); sus=inst in ('violins','violas','cellos','basses','horns','flute','clarinet'); rel=.55 if sus else (.5 if inst in ('piano','harp') else .2); k=int((d+rel)*SR); q=2**((n-r['note']-r['cents']/100)/12); x=pitch(s.file(r['file'])[:int(k*q)+9],q)[:k]*F4(.9/max(.05,r['peak']))
        if sus: a=int((.12 if inst not in ('flute','clarinet','horns') else .03)*SR); x[:a]*=np.linspace(0,1,a)[:,None]
        q=min(len(x),int(rel*SR)); x[len(x)-q:]*=np.cos(np.linspace(0,np.pi/2,q))[:,None]**2; return x*v**1.3
def hall(x,sec,seed=3,bright=6000):
    R=np.random.default_rng(seed); n=int(sec*1.3*SR); t=np.arange(n)/SR; o=np.zeros_like(x)
    for c in (0,1):
        w=R.standard_normal(n).astype(F4); lo=filt(w,900)*np.exp(-t*6.9/sec); mi=filt(w,[900,bright],'band')*np.exp(-t*6.9/(sec*.7)); h=(lo+mi)*np.minimum(1,t/.012); h=np.concatenate([np.zeros(int(.018*SR)),h/np.sqrt((h**2).sum())]); o[:,c]=oaconvolve(x[:,c],h.astype(F4))[:len(x)]
    return o
def loud(x):      # loudness as television and YouTube measure it (ITU-R BS.1770), whole film
    y=run([[1.53512485958697,-2.69169618940638,1.19839281085285,1,-1.69065929318241,.73248077421585],[1,-2,1,1,-1.99004745483398,.99007225036621]],x); h=SR//10; m=len(y)//h
    if m<4: y=np.concatenate([y,np.zeros((4*h,2),F4)]); m=len(y)//h
    e=np.array([(y[i*h:(i+1)*h].astype(np.float64)**2).sum()/h for i in range(m)]); z=np.convolve(e,np.ones(4)/4,'valid')+1e-12; l=-.691+10*np.log10(z); g=z[l>-70]
    if not len(g): return -99.
    g=g[-.691+10*np.log10(g)>-.691+10*np.log10(g.mean())-10]; return float(-.691+10*np.log10(g.mean()))
def tops(x):      # true peak of every sample, measured between the samples too
    o=np.empty(len(x),F4); C=SR*10
    for i in range(0,len(x),C): a=max(0,i-32); b=min(len(x),i+C+32); q=np.abs(resample_poly(x[a:b],4,1,axis=0)).max(1).reshape(-1,4).max(1); o[i:i+C]=q[i-a:i-a+min(C,len(x)-i)]
    return o
def limit(x,top=-1.6):
    g=np.minimum(1,dB(top)/np.maximum(tops(x),1e-9)).astype(F4); n=int(.004*SR)|1; g=minimum_filter1d(g,2*n+1); r=int(.12*SR)|1
    g=np.minimum(g,uniform_filter1d(minimum_filter1d(g,r),r)); return x*uniform_filter1d(g,n)[:,None]
def cutto(x,d):
    n=int(d*SR); x=x[:n].copy(); r=min(len(x)//2,int(.25*SR)); x[len(x)-r:]*=np.cos(np.linspace(0,np.pi/2,r))[:,None]**2; return x
def put(b,x,t,pan=0,g=1.):
    i=int(round(t*SR)); x=x[-i:] if i<0 else x; i=max(0,i); x=x[:max(0,len(b)-i)]
    if len(x): a=(np.clip(pan,-1,1)*.75+1)*np.pi/4; b[i:i+len(x)]+=(x*(g*1.414*np.array([np.cos(a),np.sin(a)],F4))).astype(F4)
# how loud each sound is when it happens 2 metres away (dB); how much of the hall it gets
LEVEL=dict(step_stone=-22,step_grass=-27,step_soft=-30,hoof_stone=-13,hoof_grass=-15,paw=-31,wood=-9,fruit=-17,bodyfall=-6,bark=-9,sheep=-13,neigh=-9,snort=-18,hey=-11,gasp=-13,wings=-17,bell=-20,thunder=-3,whoosh=-13,swell=-21,slowfall=-8,roll=-20,pen=-27,tick=-24,shimmer=-26,
 typewriter=-19,keyboard=-26,camera=-18,paper=-22,page=-23,door=-14,knock=-14,glass_break=-13,clink=-22,coins=-20,metal=-15,hammer=-13,saw=-18,boom=-7,impact=-15,phone=-17,siren=-17,heart=-18,train_horn=-13,steam_whistle=-14,ship_horn=-13,
 switch=-22,gear=-24,splash=-15,drip=-22,pour=-20,applause=-15,explosion=-6,bicycle=-24,turn_on=-22,pop=-27,soft_hit=-24,count=-32,route=-31,laughter=-15,children=-18,rooster=-13,cat=-18,cow=-14,writing=-25,chalk=-23,steam=-20,gunshot=-9,fireworks=-13,wolf=-16,lion=-13,gulls=-19,car_start=-16,car_pass=-14,plane_pass=-13)
# other names for the same sound; the old names of mix_episode_audio.py are among them
ALIAS=dict(whoosh_soft='whoosh',ui_glass_tick='tick',chalk_stroke='chalk',quill_write='writing',pencil='writing',impact_sub='impact',gear_tick='gear',reveal_shimmer='shimmer',transition_swell='swell',ocean='sea',waves='sea',river='stream',forest='birds',night='crickets',factory='machine',street='crowd',lab='laboratory',seagulls='gulls',clapping='applause',horse='neigh',dog='bark',train_whistle='steam_whistle',water='stream',ding='bell',click='switch',book='page',letter='paper',photo='camera',bang='wood',thud='bodyfall',step='step_stone')
def build(P,mode):
    L=P['length']; n=int(round(L*SR)); B=Bank(mode,P.get('seed',1),P.get('ways')); bus={k:np.zeros((n+4*SR,2),F4) for k in ('voice','music','effects','place')}; send=np.zeros((n+4*SR,2),F4); log=dict(events=[],voice=[],parts=[])
    # ---- effects
    E=[e for e in P['sounds'] if 'file' not in e]; E.sort(key=lambda e: e['t']); last={}
    for e in E:
        k=e['kind']; near=last.get(k,-9)
        if e['t']>=L or e['t']-near<e.get('gap',.018) and e.get('auto'): continue
        last[k]=e['t']; d=max(1.,e.get('m',2.)); x=B.fx(k,e.get('mode'),e.get('dur',0))
        if x is None: continue
        far=np.clip((d-6)/60,0,1)
        if d>8: x=filt(x,max(1500,16000/(1+d/12)),o=1)
        if 'until' in e: q=max(1,int((e['until']-e['t'])*SR)); r=int(1.2*SR); w=np.ones(len(x)); w[q:q+r]=np.cos(np.linspace(0,np.pi/2,len(w[q:q+r])))**2; w[q+r:]=0; x=x*w[:,None]
        g=dB(LEVEL.get(ALIAS.get(k,k),-18)+e.get('db',0)+B.R.uniform(-1.6,1.6))*(2/d)**.85*e.get('force',1.)*e.get('gain',1.); put(bus['effects'],x,e['t']-(.005 if B.mode=='recorded' else 0),e.get('pan',0),g); put(send,x,e['t'],e.get('pan',0)*.6,g*(.16+.5*far)); log['events'].append((round(e['t'],3),k,round(20*np.log10(g+1e-9),1)))
    space=P.get('space',.9); bus['effects']+=hall(send,space,5)
    # ---- the place
    for p in P['places']:
        a,b=p['from'],min(L,p['to']); i,o=p.get('in',.8),p.get('out',.8)
        for k,g in p['sounds'].items():
            x=B.bed(k,b-a+o,p.get('mode')); m=len(x); w=np.ones(m,F4); fi=max(1,int(i*SR)); fo=max(1,int(o*SR)); w[:fi]=np.sin(np.linspace(0,np.pi/2,fi)); w[m-fo:]*=np.cos(np.linspace(0,np.pi/2,fo)); put(bus['place'],x*w[:,None]*(dB(g)/.05),a,0,.7071)
    # ---- music
    for q,p in enumerate(P['music']):
        if 'file' in p:
            x=read(p['file'],p.get('start',0),p['to']-p['from']); f=min(len(x)//2,int(p.get('out',1)*SR)); x[-f:]*=np.linspace(1,0,f)[:,None]; put(bus['music'],x*dB(-25+p.get('db',0)-loud(x)),p['from'],0,1); log['parts'].append(dict(file=os.path.basename(p['file']),start=p['from'],to=p['to'])); continue
        if p.get('mood') not in composer.MOODS: raise SystemExit(f"Mood \"{p.get('mood')}\" is unknown. Moods: "+', '.join(composer.MOODS))
        key=p.get('key',P.get('key',62)); N=composer.compose(dict(p,key=key),np.random.default_rng(P.get('seed',1)*100+q)); o=max(0,p['from']-3); ring=p.get('ring',1.6); mus=np.zeros((int((p['to']-o+max(ring,0)+.5)*SR),2),F4)      # only as long as this part
        for ins,t,d,m,v,pan in N: put(mus,B.note(ins,m or key-24,d,v,p.get('mode')),t-o+B.R.uniform(-.006,.006),pan,HEAD.get(ins,.3))
        if p.get('swell'):   # a cymbal grows into the start of this part
            x=B.note('cymbal_swell',0,0,1,p.get('mode')); top=int(np.argmax(uniform_filter1d(np.abs(x).max(1),2400))); x=x[max(0,top-int(2.5*SR)):]; put(mus,x,p['from']-o-min(top,int(2.5*SR))/SR,0,.10)
        a,b=int((p['from']-o)*SR),int((p['to']-o)*SR); y=mus+.42*hall(mus,2.4,9,5000)
        if p.get('stop'): y[b:]=0; y[max(0,b-900):b]*=np.linspace(1,0,min(900,b))[:,None]
        else: r=int(ring*SR); w=np.zeros(len(y),F4); w[:b]=1; w[b:b+r]=np.cos(np.linspace(0,np.pi/2,len(w[b:b+r])))**2; y*=w[:,None]
        put(bus['music'],y*dB(-25+p.get('db',0)-loud(y[a:b])),o,0,1)     # every part has the loudness that its mood asks for
        log['parts'].append(dict(mood=p['mood'],start=p['from'],to=p['to'],notes=len(N)))
    # ---- own sound of archive films, interviews, your own recordings
    for c in P['clips']:
        x=read(c['file'],c.get('start',0),c.get('dur',0) or max(.1,L-c['t'])); r=min(len(x)//2,int(c.get('fade',.15)*SR)); w=np.sin(np.linspace(0,np.pi/2,r))[:,None]; x[:r]*=w; x[len(x)-r:]*=w[::-1]; put(bus[c.get('bus','effects')],x*dB(-26+c.get('db',0)-loud(x)),c['t'],c.get('pan',0),1)
    # ---- voice
    for v in P['voice']:
        x=read(v['file'],v.get('start',0),v.get('dur',0)).mean(1); x=sosfiltfilt(butter(2,75,'high',fs=SR,output='sos'),x).astype(F4); e=np.sqrt(1e-14+uniform_filter1d(x**2,int(.02*SR))); on=e>np.percentile(e,99)*.06
        if not on.any(): raise SystemExit(f"The voice file {v['file']} is silent.")
        x=x/np.sqrt((x[on]**2).mean())*.1*dB(v.get('db',0)); e=np.sqrt(1e-14+uniform_filter1d(x**2,int(.03*SR)))+1e-6; g=np.minimum(1,(.11/e)**.45); x=x*uniform_filter1d(g,int(.01*SR)); put(bus['voice'],np.stack([x,x],1),v['t'],0,.7071)
        i=np.flatnonzero(on); cut=np.flatnonzero(np.diff(i)>.4*SR)      # one long recording is measured sentence by sentence
        for a,b in zip(np.r_[i[0],i[cut+1]],np.r_[i[cut],i[-1]]):
            if b-a>.25*SR and v['t']+a/SR<L: log['voice'].append((round(v['t']+a/SR,2),round(min(L,v['t']+b/SR),2)))
    log['voice'].sort()
    if P['voice']: bus['voice']+=.035*hall(bus['voice'],.45,2).astype(F4)
    for k in bus: bus[k]=bus[k][:n]
    return bus,B,log
HEAD=dict(piano=.42,harp=.3,violins=.30,violas=.28,cellos=.32,basses=.34,violins_short=.26,violas_short=.26,cellos_short=.34,cellos_pizz=.36,basses_pizz=.42,flute=.26,clarinet=.26,horns=.3,glock=.14,timpani=.42,bassdrum=.5)
def events(J,s):
    """Sound list of a scene, written by `scan` or by the physics of engine2d, in the words of this engine.
    Can be changed per film: 'ground', 'from', 'to', 'db', 'only', 'without', 'map' (other sound for a kind), 'gap' (shortest time between two), 'mode'."""
    o=[]; J=J['sounds'] if isinstance(J,dict) else J; last=-9
    for e in sorted(J,key=lambda e: e['t']):
        t=e['t']; k=e['kind']; w=e.get('is'); m=max(1.,e['d']/100) if 'd' in e else e.get('m',2.); v=e.get('v',150)
        if not s.get('from',0)<=t<s.get('to',1e9) or ('only' in s and k not in s['only']) or k in s.get('without',[]): continue
        g=s.get('ground') or e.get('ground','stone')
        if k=='step': n=dict(kind='step_'+g,db=3 if v>250 else 0)
        elif k=='paw': n=dict(kind='hoof_'+('stone' if g in ('stone','wood') else 'grass')) if w=='horse' else dict(kind='paw') if w=='dog' else dict(kind='step_soft')
        elif k=='knock' and 'v' in e:
            f=min(1,v/320)
            if f<.06: continue
            n=dict(kind='wood' if w!='apple' else 'fruit',force=f)
        elif k=='bump': n=dict(kind='soft_hit',db=2)
        elif k=='fall': n=dict(kind='bodyfall',db=-4)
        else: n={q:e[q] for q in ('kind','db','dur','until','gain','force') if q in e}
        n['kind']=s.get('map',{}).get(n['kind'],n['kind'])
        if not n['kind'] or t-last<s.get('gap',0): continue
        last=t; o.append(dict(n,t=t+s.get('at',0),m=m,pan=float(np.clip(e.get('pan',0),-1,1)),auto=True,db=n.get('db',0)+s.get('db',0),mode=s.get('mode')))
    return o
def load(path,at=0,deep=0):
    """Reads a sound list, takes in the lists of its scenes at their times, and makes every file path whole."""
    P=jread(path); base=os.path.dirname(os.path.abspath(path)); O=dict(P); ab=lambda f: f if os.path.isabs(f) else os.path.normpath(os.path.join(base,f)); T=P.get('length',1e9)
    if deep>4: raise SystemExit('The scene lists call each other in a circle: '+path)
    for k in ('sounds','places','music','voice','clips'): O[k]=[dict(e) for e in P.get(k,[])]
    O['clips']+=[e for e in O['sounds'] if 'file' in e]; O['sounds']=[e for e in O['sounds'] if 'file' not in e]
    for v in O['voice']: v['licence']=v.get('licence') or P.get('voice_licence',''); v['credit']=v.get('credit') or P.get('voice_credit',''); v['url']=v.get('url') or P.get('voice_url',''); v['proof']=v.get('proof') or P.get('voice_proof','')
    for e in O['voice']+O['music']+O['clips']:
        if 'file' in e: e['file']=ab(e['file'])
    for s in P.get('event_files',[]):
        J=jread(ab(s['file'])); O['sounds']+=events(J,s); J=J if isinstance(J,dict) else {}; f=os.path.dirname(ab(s['file'])); u=s.get('at',0); lo=s.get('from',0); hi=min(s.get('to',1e9),J.get('duration') or T)
        if J.get('place') and s.get('place',not O['places']): O['places'].append({'from':lo+u,'to':hi+u,'sounds':J['place']})      # weather and place of a drawn scene
        if s.get('voice',not P.get('voice')): O['voice']+=[dict(file=os.path.normpath(os.path.join(f,v['file'])),t=v['t']+u,licence=P.get('voice_licence',''),credit=P.get('voice_credit',''),url=P.get('voice_url',''),proof=P.get('voice_proof','')) for v in J.get('voice',[]) if lo<=v['t']<hi]
    if at:
        for k in ('sounds','voice','clips'):
            for e in O[k]:
                e['t']+=at
                if 'until' in e: e['until']+=at
        for k in ('places','music'):
            for e in O[k]: e['from']+=at; e['to']+=at
    for c in P.get('scenes',[]):
        Q=load(ab(c['file']),at+c.get('at',0),deep+1); end=at+c.get('at',0)+c.get('length',Q.get('length',1e9))
        for k in ('sounds','voice','clips'): O[k]+=[e for e in Q[k] if e['t']<end and k not in c.get('without',[])]
        for k in ('places','music'): O[k]+=[dict(e,to=min(e['to'],end)) for e in Q[k] if e['from']<end and k not in c.get('without',[])]
    if not deep:
        if 'length' not in P: raise SystemExit('sound.json needs "length": the seconds of the film.')
        for k in ('places','music'):
            O[k]=[dict(e,to=min(e['to'],P['length'])) for e in O[k] if e['from']<P['length']]
            for e in O[k]:
                if e['to']-e['from']<.3: raise SystemExit(f'A part under "{k}" at second {e["from"]} is too short or ends before it begins.')
    return O
def mix(P,bus,log):
    n=len(bus['voice']); has=bool(log['voice']); lv=dict(voice=0,music=0,effects=0,place=0); lv.update(P.get('levels',{})); X={}
    for k in list(bus): X[k]=bus.pop(k); X[k]*=F4(dB(lv[k]))
    if has:      # music and sounds step back before the voice begins, most where speech is understood
        e=np.sqrt(1e-14+uniform_filter1d((X['voice']**2).mean(1),int(.05*SR))); on=(e>.012).astype(F4); on=maximum_filter1d(on,int(1.1*SR)); s=uniform_filter1d(on,int(.8*SR))
        band=lambda y: sosfiltfilt(butter(1,[500,4200],'band',fs=SR,output='sos'),y,axis=0)
        for k,all_,mid in (('music',-5,-5),('place',-5,-5),('effects',-4,-3)): y=X[k]; y*=dB(all_*s)[:,None]; y-=(band(y)*(1-dB(mid*s))[:,None]).astype(F4)
        for _ in range(2):      # a sentence that is still hard to follow gets more room, at most 7 dB each time
            w=np.zeros(n,F4)
            for (a,z),c in zip(log['voice'],clear(X,log)): w[int(a*SR):int(z*SR)]=np.clip(11-c,0,7)
            w=uniform_filter1d(maximum_filter1d(w,int(.9*SR)),int(.8*SR))
            for k in ('music','effects','place'): X[k]*=dB(-w)[:,None]
    y=sum(X.values()); f=int(P.get('fade',.8)*SR); y[-f:]*=np.cos(np.linspace(0,np.pi/2,f))[:,None]**2; G=dB(P.get('lufs',-14)-loud(y))
    for _ in range(3): z=limit(y*G); G*=dB(P.get('lufs',-14)-loud(z))
    return limit(y*G),X,G
def digest(path): return hashlib.sha256(open(path,'rb').read()).hexdigest()[:12]
def make(film,mode=None,out=None,video=None,draft=False):
    P=load(film); mode=mode or P.get('mode','recorded'); out=out or os.path.join(os.path.dirname(os.path.abspath(film)),'sound_'+mode); lib=library(); os.makedirs(out,exist_ok=True)
    fresh,bad=finder.supply(P,set(calc.KIND),set(calc.BED),lib,mode)      # library, then free recordings, then calculated
    if bad: raise SystemExit('These sounds are missing:\n- '+'\n- '.join(bad)+'\nAll names: python sound.py list')
    if fresh: lib=library()
    I=LAW.items(P); no=[i for i in I if not i['ok']]
    if no and not draft: LAW.write(I,P,out); raise SystemExit('STOP: not cleared for a film that earns money:\n'+'\n'.join(f"- {i['what']}: {i['why']}" for i in no)+f'\nSee {out}/rights.md. To listen only: --draft')
    bus,B,log=build(P,mode); y,X,G=mix(P,bus,log)
    for k in ('voice','music','effects','place'): write(f'{out}/{k}.wav',X[k]*F4(G))
    I+=LAW.library_items(B.used,lib,P); name='mix_DRAFT_not_cleared.wav' if no else 'mix.wav'; write(f'{out}/{name}',y); LAW.write(I,P,out)
    fresh=finder.report({ALIAS.get(k,k) for k in [e['kind'] for e in P['sounds']]+[k for p in P['places'] for k in p['sounds']]},out); C=clear(X,log); rep=dict(mode=mode,made=datetime.datetime.now().isoformat(timespec='minutes'),list=digest(film),cleared=not no,lufs=round(loud(y),2),peak=round(float(20*np.log10(tops(y).max()+1e-9)),2),length=round(len(y)/SR,3),sounds=len(log['events']),recordings=len(B.used),voice_over_rest=dict(lowest=min(C,default=None),sentences=len(C)),notes=sorted(B.notes),new_sounds=fresh,music=log['parts'],folder=out)
    jwrite(out+'/report.json',dict(rep,kind='mix',clear=C,events=log['events'],voice=log['voice'])); print(json.dumps(rep,indent=1,ensure_ascii=False))
    if video: v=f'{out}/{os.path.splitext(os.path.basename(video))[0]}_{"DRAFT" if no else mode}.mp4'; subprocess.run(['ffmpeg','-v','error','-y','-i',video,'-i',f'{out}/{name}','-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','256k','-movflags','+faststart',v],check=True); print(v); return v
    return out
def library():
    """The library and everything that was added later (library/added.json), also calculated sounds from recipes."""
    L=jread(os.path.join(HERE,'library','library.json')); A=finder.added(); L['effects'].update(A['effects']); L['sources'].update({k:v for k,v in A['sources'].items() if k not in L['sources']}); LEVEL.update(A['levels'])
    for k,r in A['recipes'].items(): (calc.BED if r.get('place') else calc.KIND)[k]=finder.bake(r,bool(r.get('place')))
    return L
def length(p): return float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','default=nw=1:nk=1',p],capture_output=True,text=True).stdout.strip() or 0)
def new(folder,video=None,voice=None,licence=''):
    """A first sound list. The music changes where the film has a long pause in the voice or a new chapter: the author moves these borders."""
    os.makedirs(folder,exist_ok=True); p=os.path.join(folder,'sound.json')
    if os.path.exists(p): raise SystemExit(p+' exists already.')
    rel=lambda f: os.path.relpath(f,folder).replace('\\','/'); L=round(length(video or voice) if video or voice else 60,2); E=[f for f in ('events.json',) if os.path.exists(os.path.join(folder,f))]; q=L/3
    jwrite(p,dict(length=L,mode='recorded',publish=['youtube','facebook'],seed=1,key=62,fade=1.5,voice_licence=licence,voice_credit='',voice=[dict(file=rel(voice),t=0)] if voice else [],event_files=[dict(file=f) for f in E],sounds=[],places=[{'from':0,'to':L,'sounds':{'room':-44}}],music=[{'from':0,'to':round(q,2),'mood':'wonder'},{'from':round(q,2),'to':round(2*q,2),'mood':'calm','db':-2},{'from':round(2*q,2),'to':L,'mood':'triumph','end':'close'}]))
    print('written:',p,'| next: moods, places and sounds that fit the story (references/sound.md)')
def join(manifest):
    """One sound list for a film of many scenes: every scene may have its own sound.json (field "sound", or a file sound.json in its folder)."""
    M=jread(manifest); base=os.path.dirname(os.path.abspath(manifest)); at=0; S=[]; old=None
    for i,s in enumerate(M['scenes']):
        clip=next((q for q in (os.path.join(base,'_batch_build','normalized',s['id']+'_norm.mp4'),os.path.join(base,'_batch_build','renders',s['id']+'.mp4'),s.get('path','')) if q and os.path.exists(q)),None); D=length(clip) if clip else s.get('duration')
        if not D: raise SystemExit(f"Scene {s['id']} is not rendered yet and has no \"duration\".")
        e=f"{s['type']}:{s.get('tier','')}"; tr=s.get('transition_in')
        if tr is None and M.get('default_cross_engine_transition',True) and old and old!=e: tr={'type':'fade','duration':.45}
        S.append([s,D,float(tr.get('duration',.45)) if tr and tr.get('type','none')!='none' else 0.]); old=e
    soft=any(x[2]>.01 for x in S[1:]); R=[]
    for i,(s,D,t) in enumerate(S):
        if i: t=min(t if t>.01 else .04,max(.04,min(at,D)*.4)) if soft else 0; at-=t
        c=s.get('sound') or next((q for q in (os.path.join(s.get('project_dir',''),'sound.json'),) if s.get('project_dir') and os.path.exists(q)),None)
        if c: R.append(dict(file=os.path.relpath(c,base).replace('\\','/'),at=round(at,3),length=round(D,3)))
        print(f"{s['id']:28s} from {at:8.2f} to {at+D:8.2f}  {'sound: '+c if c else 'no sound list'}"); at+=D
    p=os.path.join(base,'sound.json'); P=jread(p) if os.path.exists(p) else dict(mode='recorded',publish=['youtube','facebook'],seed=1,fade=1.5,voice=[],sounds=[],places=[],music=[]); P.update(length=round(at,3),scenes=R)
    a=M.get('audio') or {}
    if a.get('voiceover') and not P.get('voice'): P['voice']=[dict(file=os.path.relpath(a['voiceover'],base).replace('\\','/'),t=0)]; P.setdefault('voice_licence',a.get('voice_licence',''))
    jwrite(p,P); print('written:',p,f'({at:.2f} s). Music, places and voice of the whole film go into this file; times of the scenes are renewed by running join again.')
def show(word=''):
    lib=library()['effects']; w=word.lower()
    for title,K,bed in (('Sounds ("sounds")',calc.KIND,False),('Places ("places")',calc.BED,True)):
        A=sorted(set(K)|{k for k,L in lib.items() if bool(L[0].get('bed'))==bed and k not in ('timpani','bassdrum','cymbal_swell')}); print(title+':  A = recorded, B = calculated'); print('  '+', '.join(f"{k} ({'A' if k in lib else ''}{'B' if k in K else ''})" for k in A if w in k))
    print('Music moods (A and B): '+', '.join(composer.MOODS)); print('Other names: '+', '.join(f'{a} = {b}' for a,b in ALIAS.items() if w in a or w in b))
def main():
    if hasattr(sys.stdout,'reconfigure'): sys.stdout.reconfigure(encoding='utf8')
    a=sys.argv[1:]; c=a[0] if a else ''
    if not a or c in ('-h','--help'): return print(__doc__)
    if c=='list': return show(*a[1:2])
    if c=='scan': return subprocess.run([sys.executable,os.path.join(HERE,'scan_manim.py'),*a[1:]] if a[1].endswith('.py') else ['node',os.path.join(HERE,'scan.js'),*a[1:]]).returncode
    if c in ('find','recipe'): return finder.main(a)
    if c=='join': return join(a[1])
    if c=='rights': P=load(a[1]); return 0 if LAW.report(LAW.items(P)+LAW.library_items(LAW.may_use(P,library()),library(),P)) else 1
    if c=='try':
        o=np.zeros((SR//2,2),F4)
        for m in ('recorded','calculated'):
            B=Bank(m,1); k=ALIAS.get(a[1],a[1]); x=B.bed(k,6) if k in calc.BED or library()['effects'].get(k,[{}])[0].get('bed') else B.fx(k); x=np.zeros((SR,2),F4) if x is None else x; o=np.concatenate([o,x/max(1e-6,np.abs(x).max())*.6,np.zeros((SR//2,2),F4)]); print(m,round(len(x)/SR,2),'s',*B.notes)
        return write(a[2],o)
    p=argparse.ArgumentParser(); p.add_argument('film'); p.add_argument('--mode',choices=('recorded','calculated')); p.add_argument('--out'); p.add_argument('--video'); p.add_argument('--voice'); p.add_argument('--licence',default=''); p.add_argument('--draft',action='store_true')
    if c in ('new','make'): a=a[1:]
    o=p.parse_args(a)
    if c=='new': return new(o.film,o.video,o.voice,o.licence)
    make(o.film,o.mode,o.out,o.video,o.draft)
def clear(X,log):
    """How far the voice stands above everything else where speech is understood (300 to 4000 Hz), for every sentence, in dB."""
    b=butter(2,[300,4000],'band',fs=SR,output='sos'); v=run(b,X['voice'].mean(1)); r=run(b,(X['music']+X['effects']+X['place']).mean(1)); return [round(float(10*np.log10((v[int(a*SR):int(z*SR)]**2).mean()/((r[int(a*SR):int(z*SR)]**2).mean()+1e-12))),1) for a,z in log['voice']]
if __name__=='__main__': sys.exit(main())
