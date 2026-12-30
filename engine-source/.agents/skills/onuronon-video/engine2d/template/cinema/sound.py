"""Sound of the film: every noise is calculated (no samples), at the times where the physics says that something hits something. events.json comes from the film itself."""
import numpy as np, json
from scipy.signal import butter, sosfilt, resample_poly, fftconvolve
from scipy.io import wavfile
SR=44100; N=SR*60; R=np.random.default_rng(4); D=__file__.rsplit('/',1)[0]; fx=np.zeros((N+SR*4,2),np.float32); mus=np.zeros_like(fx); vo=np.zeros_like(fx)
bp=lambda x,a,b,o=2: sosfilt(butter(o,[a,b],'band',fs=SR,output='sos'),x)
lp=lambda x,a,o=2: sosfilt(butter(o,a,'low',fs=SR,output='sos'),x)
T=lambda d: np.arange(int(d*SR))/SR
nz=lambda d: R.standard_normal(int(d*SR))
def put(x,t,g=1,pan=0,bus=None):
    b=fx if bus is None else bus; i=int(t*SR); x=np.asarray(x)
    if i<0: x=x[-i:]; i=0
    x=x[:len(b)-i]; p=np.clip(pan,-1,1)*.8; a=(p+1)*np.pi/4; b[i:i+len(x),0]+=x*g*np.cos(a); b[i:i+len(x),1]+=x*g*np.sin(a)
def bed(x,a,b,g,fi=.4,fo=.4,pan=0,bus=None):
    n=int((b-a)*SR); x=x[:n].copy(); e=np.ones(n); f=int(fi*SR); o=int(fo*SR); e[:f]=np.linspace(0,1,f)**2; e[n-o:]*=np.linspace(1,0,o)**2; put(x*e,a,g,pan,bus)
near=lambda d: 1/(1+(d/260)**1.5)
# --- wind, birds
def gust(d,lo,hi,sp): x=bp(nz(d),lo,hi); t=T(d); return x*(.6+.4*np.sin(2*np.pi*sp*t+1)*np.sin(2*np.pi*sp*.37*t))
bed(gust(7,180,700,.3),0,6.6,.11,.8,.8,-.3); bed(gust(7,250,1100,.23),0,6.6,.07,.8,.8,.4)
def chirp(f,d,sw): t=T(d); return np.sin(2*np.pi*(f*t+sw*np.sin(np.pi*t/d)*d/3))*np.sin(np.pi*t/d)**2
for t0 in np.arange(.3,10.5,.42):
    f=R.uniform(2700,4800); p=R.uniform(-.9,.9); g=.02 if t0<6.5 else .009
    for j in range(R.integers(2,6)): put(chirp(f*R.uniform(.93,1.07),R.uniform(.05,.11),R.uniform(-900,900)),t0+j*.115+R.uniform(0,.05),g,p)
# --- crowd murmur: many voices as filtered pulses
def murmur(d,n):
    o=np.zeros(int(d*SR)); t=T(d)
    for i in range(n):
        f=R.choice([115,130,200,225])*R.uniform(.9,1.1); s=np.interp(t,np.arange(0,d+.2,.17),R.uniform(0,1,len(np.arange(0,d+.2,.17)))**2*(R.uniform(0,1,len(np.arange(0,d+.2,.17)))>.35)); fv=f*(1+.12*np.interp(t,np.arange(0,d+.5,.4),R.uniform(-1,1,len(np.arange(0,d+.5,.4)))))
        ph=2*np.pi*np.cumsum(fv)/SR; x=np.sin(ph)+.6*np.sin(2*ph)+.5*np.sin(3*ph)+.4*np.sin(4*ph)+.3*np.sin(6*ph); o+=bp(x,*[(300,900),(450,1300),(600,1900)][i%3])*s
    return o/np.sqrt(n)
M=murmur(26,11); bed(M,6.2,31.6,.085,.8,1,-.2); bed(np.roll(M,SR*9),6.2,31.6,.07,.8,1,.35)
# --- feet, hooves, objects from the physics
def step(soft): d=.09; t=T(d); return (bp(nz(d),250,2600)*np.exp(-t*70)*(.6 if soft else 1)+np.sin(2*np.pi*95*t)*np.exp(-t*60)*.8)
def hoof(): d=.12; t=T(d); f=R.uniform(620,860); return np.sin(2*np.pi*f*t)*np.exp(-t*60)+.5*np.sin(2*np.pi*f*1.9*t)*np.exp(-t*85)+bp(nz(d),900,4000)*np.exp(-t*110)*.5
def thud(f=70,k=16,d=.45): t=T(d); return np.sin(2*np.pi*(f*t+f*.35*(1-np.exp(-t*30))/30*6))*np.exp(-t*k)+lp(nz(d),500)*np.exp(-t*k*2)*1.2
def wood(): d=.3; t=T(d); return sum(np.sin(2*np.pi*f*R.uniform(.92,1.08)*t+R.uniform(0,6))*np.exp(-t*k)*a for f,k,a in [(210,22,1),(430,30,.7),(790,42,.5),(1340,60,.3)])+bp(nz(d),700,5000)*np.exp(-t*55)*.8
def pop(): d=.12; t=T(d); f=R.uniform(150,260); return np.sin(2*np.pi*f*t)*np.exp(-t*45)+bp(nz(d),400,2200)*np.exp(-t*90)*.4
cr=np.cumsum([0]); last={}
for e in json.load(open(D+'/events.json')):
    k,t,d,p=e['kind'],e['t'],e['d'],e['pan']; key=(k,e.get('is'))
    if k=='step' and t<38.6: 
        if t-last.get(key,-1)<.02: continue
        put(step(e['v']<200),t,.16*near(d)*(1+(e['v']>250)),p)
    elif k=='paw':
        if e['is']=='horse': put(hoof(),t,.35*near(d),p)
        elif e['is']=='dog': put(step(1),t,.12*near(d),p)
        else: put(lp(step(1),700),t,.1*near(d),p)
    elif k=='knock':
        a=min(1,e['v']/320)
        if a<.06 or t-last.get(key,-1)<.012: continue
        put(wood() if e['is']!='apple' else pop(),t,(.42 if e['is']!='apple' else .3)*a*near(d*.6),p)
    elif k=='fall': put(thud(62,12),t+1.45,.75,p); put(step(0),t+1.48,.6,p)      # the body lands half a second later, three times as long in slow motion
    elif k=='bump': put(thud(85,18),t,.6,p); put(wood(),t,.7,p); H=t
    last[key]=t
# --- voices of animals and people
def tone(f0,f1,d,form,rough=0):
    t=T(d); f=np.interp(t,[0,d*.25,d],[f0*.9,f0,f1]); ph=2*np.pi*np.cumsum(f*(1+rough*lp(R.standard_normal(len(t)),60)*20))/SR; x=sum(np.sin(ph*i)/i**.7 for i in range(1,16)); o=sum(bp(x,a*.85,a*1.18)*g for a,g in form); return o/np.abs(o).max()*np.minimum(1,t/.02)*np.minimum(1,(d-t)/(d*.4))
def bark(): d=.2; t=T(d); x=tone(430,210,d,[(700,1),(1300,.7),(2500,.3)],.02)+bp(nz(d),500,2500)*.25; return x*np.exp(-t*9)
for t in (11.35,11.62,14.1,14.34,15.3,16.1,16.33,33.3,33.55): put(bark(),t,.24 if t<17 else .12,-.4)
def baa(): d=.75; t=T(d); return tone(330,280,d,[(650,1),(1500,.8),(2600,.4)],.01)*(.55+.45*np.sin(2*np.pi*8.5*t))
for t,p in ((1.9,.6),(3.2,-.5),(4.7,.3)): put(baa(),t,.05,p)
def neigh(d=1.35): t=T(d); f=np.interp(t,[0,.2,.55,d],[620,1050,900,420])*(1+.09*np.sin(2*np.pi*11*t)); ph=2*np.pi*np.cumsum(f)/SR; x=sum(np.sin(ph*i)/i for i in range(1,9))+bp(nz(d),900,4000)*.35; return x*np.sin(np.pi*np.minimum(1,t/d*1.02))**.6
put(neigh(),35.75,.17,.1); put(neigh(1),37.4,.1,.2)
for t,f in ((12.75,250),(13.3,270),(15.1,280)): put(tone(f,f*.7,.42,[(620,1),(1050,.8),(2500,.3)],.008),t,.17,.3)          # "Hey!"
for f in (300,340,430,260,390): put(tone(f,f*1.25,.5,[(500,1),(900,.7),(2600,.2)],.006),18.55+R.uniform(0,.2),.05,R.uniform(-.8,.8))   # the street gasps
# wings of the pigeons
for i in range(16):
    t0=13.05+R.uniform(0,1.1); f=R.uniform(8,11)
    for j in range(12): put(bp(nz(.05),500,2600)*np.hanning(int(.05*SR)),t0+j/f,.05*np.exp(-j/6),-.5+j*.05)
def bell(f,d=3.2): t=T(d); return sum(np.sin(2*np.pi*f*r*t)*np.exp(-t*k)*a for r,k,a in [(.5,.9,.6),(1,1.3,1),(1.19,1.7,.6),(1.5,2,.4),(2,2.4,.5),(2.74,3.6,.25)])
for t in (8,9.7): put(bell(392),t,.05,.3)
# slow motion: the sound goes deep, apples fall like rain
put(lp(nz(3.2),160)*np.hanning(int(3.2*SR)),18.3,.9); put(thud(42,3.2,1.6),H,.7)
# apple rolls and is picked up
t=T(3.4); put(bp(nz(3.4),120,700)*(.55+.45*np.sin(2*np.pi*np.cumsum(np.interp(t,[0,3.4],[7,1.6]))/SR))*np.interp(t,[0,.2,3,3.4],[0,1,.35,0]),24.8,.16,0); put(pop(),29.6,.2)
# --- storm
rn=bp(nz(12.5),900,9000,1)+.6*lp(nz(12.5),500); bed(rn,30.9,43.4,.05,1.1,1.6,-.6); bed(np.roll(rn,SR*5),30.9,43.4,.05,1.1,1.6,.6); bed(gust(12.5,120,520,.5),30.6,43,.22,1,2)
for i in range(420): put(bp(nz(.012),1800,7000)*np.hanning(int(.012*SR)),R.uniform(31.6,41.8),R.uniform(.02,.09),R.uniform(-1,1))
def thunder(d,k): t=T(d); c=bp(nz(d),300,5000)*np.exp(-t*13)*1.3; r=lp(nz(d),130)*4*np.exp(-t*k)*(.5+.5*np.abs(np.interp(t,np.arange(0,d+.2,.13),R.uniform(0,1.2,len(np.arange(0,d+.2,.13)))))); return c+r
for t,g in ((33.65,.55),(36.25,.75),(38.25,.8),(40.55,.45)): put(thunder(3.4,1.1),t+.06,g,R.uniform(-.3,.3))
# --- the throw, the climb, space
w=T(1.6); put(sosfilt(butter(1,[200,2400],'band',fs=SR,output='sos'),nz(1.6))*np.sin(np.pi*w/1.6)**2,41,.4)
bed(gust(4.6,300,1600,.6)*np.interp(T(4.6),[0,1,4.6],[.4,1,.05]),42,46.4,.3,.4,1.5)
for t in (46.2,50.4,54.6): q=T(2.2); put(lp(nz(2.2),300)*np.sin(np.pi*q/2.2)**3,t-1.1,1.0)
# --- music: strings, piano, choir pad, drums; calculated tone by tone
m=lambda n: 440*2**((n-69)/12)
def string(f,d,a=.5,r=.8,br=1.0):
    t=T(d+r); o=0
    for dt in (-.0022,0,.0025): ph=2*np.pi*f*(1+dt)*t+.9*np.sin(2*np.pi*5.1*t+dt*999)*np.minimum(1,t/1.2)*.35; o=o+sum(np.sin(ph*i)/i**1.45*np.exp(-i*f/(5200*br)) for i in range(1,10))
    return o/3*np.minimum(1,t/a)*np.minimum(1,np.maximum(0,(d+r-t)/r))
def piano(f,d=2.4): t=T(d); return sum(np.sin(2*np.pi*f*i*np.sqrt(1+.0004*i*i)*t)*np.exp(-t*(1.3+.7*i))/i**1.25 for i in range(1,8))*np.minimum(1,t/.004)
def pluck(f,d=.5): t=T(d); return sum(np.sin(2*np.pi*f*i*t)*np.exp(-t*(7+3*i))/i for i in range(1,7))
def drum(f=58,k=7): return thud(f,k,.8)
def chord(ns,t,d,g,a=.5,r=.9,br=1): 
    for i,n in enumerate(ns): put(string(m(n),d,a,r,br),t,g,(i/(len(ns)-1 or 1)-.5)*1.1,mus)
# meadow: D major, wide
chord([38,50,57,62,66],0,3.1,.030,1.2); chord([43,50,59,62,67],3,3.1,.030,.6)
for t,n in ((.6,74),(1.2,78),(1.8,81),(2.7,78),(3.3,79),(3.9,83),(4.5,81),(5.1,79),(5.7,78)): put(piano(m(n)),t,.05,.2,mus)
# town: a light walk
for b in range(10):
    t=6.2+b*.48; n=[50,57,54,57,55,59,50,57,52,57][b]; put(pluck(m(n)),t,.08,-.3,mus)
    for q in (62,66,69): put(pluck(m(q+(1 if b in (4,5) else 0))),t+.24,.034,.3,mus)
for t,n in ((6.2,74),(6.68,76),(6.92,78),(7.4,81),(7.88,79),(8.36,78),(8.6,76),(9.08,74),(9.56,76),(10.04,73)): put(piano(m(n),1.4),t,.055,.1,mus)
# chase: fast strings and drums until the bump, then nothing
tt=11.3; i=0; ost=[50,50,53,50,56,50,53,57]
while tt<H-.12:
    put(pluck(m(ost[i%8]),.3)+.5*pluck(m(ost[i%8]-12),.3),tt,.10+.0011*i,-.2 if i%2 else .2,mus)
    if i%4==0: put(drum(60),tt,.20,0,mus)
    if i%8==6: put(drum(82,11),tt,.13,.2,mus)
    if i%16==0: chord([[62,65,69],[63,67,70],[65,69,72],[66,70,74]][min(3,i//16)],tt,1.9,.026,.1,.3)
    tt+=.125; i+=1
chord([33,45,46,52],H+.1,3.6,.03,.6,1.6,.5)
for t,n in ((21.7,81),(22.2,77),(22.7,74),(23.2,72),(23.7,69)): put(piano(m(n),3),t,.045,0,mus)
chord([38,50,57,62],21.6,3,.022,.8)
# the lead and the apple: a question
chord([46,53,58,62],24.5,3.6,.024,1); chord([43,50,58,62],28,3.7,.026,.8)
for t,n in ((25,74),(25.7,77),(26.4,81),(27.5,79),(28.4,77),(29.2,74),(29.7,86),(30.4,82)): put(piano(m(n),3),t,.055,.1,mus)
# storm
chord([38,45,50,53],31.4,3.5,.036,.6); chord([37,44,49,53,56],34.8,3.4,.04,.4); chord([36,43,48,51,55],38.1,2.8,.04,.4); chord([45,52,57,61,64],40.8,1.7,.045,.5,1.2)
for k,t in enumerate(np.arange(31.6,42,.42)): put(drum(52+4*(k%4==3)),t,.13+.004*k,0,mus)
for k,t in enumerate(np.arange(35.2,42,.21)): put(pluck(m([62,65,69,65][k%4]+(0 if t<38 else 1)),.35),t,.045,.4 if k%2 else -.4,mus)
# climb and space: the theme of the meadow, big
put(drum(44,2.5),42.05,.5,0,mus); put(drum(44,2.5),46.2,.5,0,mus)
for c,t,d in (([38,50,57,62,66,74],42,2.2),([43,50,59,62,67,74],44.1,2.2),([45,52,57,61,64,76],46.2,2.1),([47,54,59,62,66,78],48.3,2.2),([43,50,55,59,62,74],50.4,2.1),([40,52,55,59,64,79],52.5,2.2),([38,50,57,62,66,78],54.6,2.3),([38,45,54,62,69,81],56.8,2.2)): chord(c,t,d,.036,.5,1.3,1.2)
for t,n in ((42.2,74),(42.9,78),(43.6,81),(44.3,83),(45.2,81),(46.3,88),(47.3,85),(48.4,86),(49.4,83),(50.5,83),(51.4,79),(52.6,83),(53.6,86),(54.7,90),(55.7,86),(56.8,93)): put(piano(m(n),3.4),t,.06,.15,mus)
for k,t in enumerate(np.arange(46.2,56.6,.262)): put(pluck(m([74,78,81,86,90,86,81,78][k%8]),.6),t,.018,np.sin(k),mus)
# --- room, voice, mix
def hall(x,d,wet):
    t=T(d); o=x.copy()
    for c in (0,1): h=lp(R.standard_normal(len(t)),5200)*np.exp(-t*6.5/d); h/=np.sqrt((h**2).sum()); o[:,c]+=wet*fftconvolve(x[:,c],h)[:len(x)]
    return o
fx=hall(fx,.9,.22); mus=hall(mus,2.6,.5)
for i,(t,d,sr) in enumerate(json.load(open(D+'/voice.json'))): v=resample_poly(np.load(f'{D}/v{i}.npy'),2,1); v=v-lp(v,75); v/=np.sqrt((v[np.abs(v)>.02]**2).mean()); put(v,t,.13*1.3,0,vo)
env=lp(np.abs(vo).sum(1),3); duck=1-.45*np.clip(env/.12,0,1); vo=hall(vo,.5,.06); print('rms',[round(float(np.sqrt((x**2).mean())),4) for x in (fx,mus,vo)])
x=(fx*duck[:,None]*1.0+mus*duck[:,None]*1.15+vo)[:N]; x[-int(1.2*SR):]*=np.linspace(1,0,int(1.2*SR))[:,None]; x=np.tanh(x*1.25)/1.02; x/=max(1,np.abs(x).max()/.97)
wavfile.write(D+'/sound.wav',SR,(x*32767).astype(np.int16)); print('H',round(H,2),'peak',round(float(np.abs(x).max()),2)); print('level per 3 s (dB)',[round(20*np.log10(float(np.sqrt((x[i*SR:(i+3)*SR]**2).mean()))+1e-9)) for i in range(0,60,3)])
