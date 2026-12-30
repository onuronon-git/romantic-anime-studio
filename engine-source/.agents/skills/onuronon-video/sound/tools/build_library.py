"""Builds the sound library from free (CC0) sources. Needed only to add sounds: python build_library.py SOURCES_FOLDER [--effects | --only NAME,NAME]
--effects keeps the instruments, --only also keeps all other effects. picks.txt says which clip becomes which sound.
Every clip in library/library.json keeps its source, author and licence. A source that is not CC0 is refused."""
import json,re,sys,glob,os,shutil
import numpy as np, soundfile as sf
from scipy.signal import butter,sosfilt,sosfiltfilt,resample_poly,find_peaks
from math import gcd
SR=48000; HERE=os.path.dirname(os.path.abspath(__file__)); OUT=os.path.dirname(HERE)+'/library'
V='vcsl/VCSL-master/'; S='vscogit/'
# name: (glob, seconds kept, velocity words for soft / loud)
INSTR={'piano':(V+'Chordophones/Zithers/Grand Piano, Steinway B/**/*_Sus_Close_*rr1.wav',9,'vl2','vl3'),'harp':(V+'Chordophones/Composite Chordophones/Concert Harp/**/*.wav',5,'mf','f'),
'violins':(S+'Strings/Violin Section/susVib/*.wav',9,'v1','v2'),'violas':(S+'Strings/Viola Section/susvib/*.wav',9,'v1','v2'),'cellos':(S+'Strings/Cello Section/susvib/*.wav',9,'v1','v3'),'basses':(S+'Strings/Solo Contrabass/SusVib/*.wav',9,'v1','v3'),
'violins_short':(S+'Strings/Violin Section/Spic/*.wav',1.2,'v1','v2'),'violas_short':(S+'Strings/Viola Section/spic/*.wav',1.2,'v1','v2'),'cellos_short':(S+'Strings/Cello Section/spic/*.wav',1.2,'v1','v2'),'cellos_pizz':(S+'Strings/Cello Section/pizzT/*.wav',1.6,'v1','v2'),'basses_pizz':(S+'Strings/Solo Contrabass/Pizz/*.wav',1.8,'v1','v3'),
'flute':(S+'Woodwinds/Flute/susvib/*.wav',7,'v1','v1'),'clarinet':(S+'Woodwinds/Clarinet/susLong/*.wav',7,'v1','v2'),'horns':(S+'Brass/F Horn/sus/*.wav',7,'v1','v2'),'glock':(V+'Idiophones/Struck Idiophones/Glockenspiel/*.wav',3,'soft','medium')}
HITS={'timpani':(V+'Membranophones/Struck Membranophones/Timpani 1/**/Timpani[135]_Hit*.wav',4),'bassdrum':(V+'Membranophones/Struck Membranophones/Bass Drum 1/*.wav',4),'cymbal_swell':(S+'VSCO 1 Percussion/varMetal/Cymbals/susp/*roll*.wav',9)}
PC=dict(C=0,D=2,E=4,F=5,G=7,A=9,B=11)
def load(p):
    x,sr=sf.read(p,always_2d=True); g=gcd(sr,SR); x=x[:,:2]
    return resample_poly(x,SR//g,sr//g,axis=0) if sr!=SR else x
def hp(x,f): return sosfiltfilt(butter(2,f,'high',fs=SR,output='sos'),x,axis=0)
def env(x,ms=5): n=SR*ms//1000; m=len(x)//n; return 20*np.log10(np.sqrt((x[:m*n]**2).mean(1).reshape(m,n).mean(1))+1e-7),n
def fade(x,i=.002,o=.05): i=int(i*SR); o=min(int(o*SR),len(x)//2); x=x.copy(); x[:i]*=np.linspace(0,1,i)[:,None]; x[len(x)-o:]*=np.cos(np.linspace(0,np.pi/2,o))[:,None]**2; return x
def f0(x,near):
    a=x[int(.25*SR):int(1.25*SR)].mean(1) if len(x)>SR else x[int(.03*SR):int(.5*SR)].mean(1); n=2**19; w=np.abs(np.fft.rfft(a*np.hanning(len(a)),n)); f=np.fft.rfftfreq(n,1/SR); best=(-1,near)
    for o in (-2,-1,0,1,2):
        c=near*2.**o*2**(np.arange(-60,61,4)/1200)
        for q in c:
            if not 25<q<5000: continue
            idx=[np.searchsorted(f,q*h) for h in range(1,7) if q*h<SR/2.2]; odd=[np.searchsorted(f,q*(h+.5)) for h in range(0,5) if q*(h+.5)<SR/2.2]
            s=sum(np.log(w[max(0,i-2):i+3].max()+1e-6) for i in idx)/len(idx)-.8*sum(np.log(w[max(0,i-2):i+3].max()+1e-6) for i in odd)/len(odd)+.3*np.log(w[max(0,idx[0]-2):idx[0]+3].max()+1e-6)
            if s>best[0]: best=(s,q)
    return best[1]
def main(src):
    os.chdir(src); os.makedirs(OUT,exist_ok=True); lib={'instruments':{},'effects':{},'sources':{}}; cc='CC0 1.0'
    lib['sources']['vsco']=dict(title='VSCO 2 Community Edition',author='Versilian Studios',url='https://github.com/sgossner/VSCO-2-CE',licence=cc); lib['sources']['vcsl']=dict(title='Versilian Community Sample Library',author='Versilian Studios and others',url='https://github.com/sgossner/VCSL',licence=cc)
    old=json.load(open(OUT+'/library.json')) if '--effects' in sys.argv or '--only' in sys.argv else None
    only=sys.argv[sys.argv.index('--only')+1].split(',') if '--only' in sys.argv else None
    if only: lib=old
    for name,(g,sec,lo,hi) in INSTR.items():
        if old: lib['instruments'][name]=old['instruments'][name]; continue
        L=[]; os.makedirs(f'{OUT}/{name}',exist_ok=True)
        for p in sorted(glob.glob(g,recursive=True)):
            b=os.path.basename(p); m=re.search(r'_([A-G]#?)(\d)(?=[_.])',b)
            if not m or not re.search(rf'_({lo}|{hi})\d?(?=[_.])',b): continue
            layer=1 if re.search(rf'_{hi}\d?(?=[_.])',b) and hi!=lo else 0; n=PC[m[1][0]]+('#' in m[1])+12*(int(m[2])+1); x=load(p); e,h=env(x); on=np.argmax(e>e.max()-26)*h; x=x[max(0,on-int(.004*SR)):][:int(sec*SR)]
            if len(x)<SR*.15: continue
            L.append([b,n,layer,x,f0(x,440*2**((n-69)/12))])
        off=[int(np.round(12*np.log2(f/(440*2**((n-69)/12)))/12))*12 for _,n,_,_,f in L]; o=int(np.median(off)); R=[]
        k=1/max(np.abs(x).max() for *_,x,_ in L)
        for b,n,l,x,f in L:
            c=1200*np.log2(f/(440*2**((n+o-69)/12))); c=0 if abs(c)>70 else c; fn=f"{name}/{n+o}_{l}_{sum(r['note']==n+o and r['layer']==l for r in R)}.flac"; sf.write(f'{OUT}/{fn}',fade(x*k*.9,.002,.25 if sec>2 else .08),SR,subtype='PCM_16'); R.append(dict(file=fn,note=n+o,layer=l,cents=round(float(c),1),peak=round(float(np.abs(x).max()*k*.9),3)))
        lib['instruments'][name]=R; src_='vcsl' if g.startswith(V) else 'vsco'
        for r in R: r['source']=src_
        print(f"{name:14s} {len(R):3d} samples, octave {o//12:+d} ({off.count(o)}/{len(off)} agree), notes {min(r['note'] for r in R)}-{max(r['note'] for r in R)}, cents {np.median([abs(r['cents']) for r in R]):.0f}")
    for name,(g,sec) in HITS.items():
        if only: continue
        R=[]; os.makedirs(f'{OUT}/{name}',exist_ok=True)
        for i,p in enumerate(sorted(glob.glob(g,recursive=True))):
            x=load(p); e,h=env(x); on=np.argmax(e>e.max()-(26 if name!='cymbal_swell' else 45))*h; x=x[on:][:int(sec*SR)]; x=x/np.abs(x).max()*.9; f=f'{name}/{i}.flac'; sf.write(f'{OUT}/{f}',fade(x,.002,.3),SR,subtype='PCM_16'); R.append(dict(file=f,source='vcsl' if g.startswith(V) else 'vsco',top=round(float(np.argmax(env(x,50)[0])*.05),2),dur=round(len(x)/SR,2),title=os.path.basename(p)))
            if name=='timpani': a=x[int(.1*SR):int(1.6*SR)].mean(1); w=np.abs(np.fft.rfft(a*np.hanning(len(a)),2**19)); q=np.fft.rfftfreq(2**19,1/SR); w[(q<60)|(q>190)]=0; R[-1]['note']=round(float(69+12*np.log2(q[w.argmax()]/440)),2)
        lib['effects'][name]=R; print(name,len(R),[r['top'] for r in R][:8])
    I={}
    for s in ('dev','eval'): I.update(json.load(open(f'fsd/FSD50K.metadata/{s}_clips_info_FSD50K.json')))
    for l in open(HERE+'/picks.txt'):
        if l[0]=='#': continue
        name,how,sec,cut,most,*ids=l.split()
        if only and name not in only: continue
        sec,cut,most=float(sec),float(cut),int(most); R=[]; shutil.rmtree(f'{OUT}/{name}',ignore_errors=True); os.makedirs(f'{OUT}/{name}')
        for k in ids:
            v=I[k]; assert 'publicdomain/zero' in v['license'],(k,v['license']); lib['sources'][k]=dict(title=v['title'],author=v['uploader'],url=f'https://freesound.org/s/{k}/',licence=cc)
            x=hp(load(f'fsd/wav/{k}.wav'),cut); e,h=env(x); P=[]
            if how=='hits':
                p,_=find_peaks(e,height=e.max()-13,distance=int(.16/.005),prominence=10)
                for j,i in enumerate(p):
                    a=i
                    while a>0 and e[a]>e[i]-22 and i-a<30: a-=1
                    end=min(len(e),a+int(sec/.005),(p[j+1]-6) if j+1<len(p) else 10**9); quiet=e[max(0,a-8):a+1].min() if a else -90
                    if end-a<20 or e[i]-quiet<12: continue
                    b=a+np.argmax(e[a:end]<e[i]-38) if (e[a+4:end]<e[i]-38).any() and (e[a:end]<e[i]-38).argmax()>4 else end; P.append(x[a*h:max(b,a+16)*h])
            elif how=='whole':
                on=np.argmax(e>e.max()-30); P=[x[max(0,on*h-240):][:int(sec*SR)]]
            else:
                w=int(min(sec*SR,len(x)*.92)//h); st=[(np.std(e[i:i+w])+ (e[i:i+w].max()-np.median(e[i:i+w]))*.4,i) for i in range(0,max(1,len(e)-w),20)]; i=min(st)[1]; P=[x[i*h:(i+w)*h]]
            for y in P[:max(2,most//max(1,len(ids)-1)+1) if how=='hits' else 1]:
                rms=np.sqrt((y**2).mean()); y=y*(.05/rms) if how=='bed' else y/np.abs(y).max()*.9; y=y if how=='bed' else fade(y,.001,.06 if how=='hits' else .25); y=np.clip(y,-1,1); f=f'{name}/{len(R)}.flac'; sf.write(f'{OUT}/{f}',y,SR,subtype='PCM_16'); R.append(dict(file=f,source=k,dur=round(len(y)/SR,2),**({'bed':1} if how=='bed' else {'long':1} if len(y)>3*SR else {})))
        lib['effects'][name]=R; print(name,len(R),[r['dur'] for r in R])
    json.dump(lib,open(OUT+'/library.json','w'),indent=0)
if __name__=='__main__': main(sys.argv[1])
