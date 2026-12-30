"""Calculated sounds (way B): every noise from mathematics, no recording. make(kind, rng, seconds) returns stereo or mono at 48 kHz."""
import numpy as np
from scipy.signal import butter,sosfilt
SR=48000
def bp(x,a,b,o=2): return sosfilt(butter(o,[a,b],'band',fs=SR,output='sos'),x)
def lp(x,a,o=2): return sosfilt(butter(o,a,'low',fs=SR,output='sos'),x)
T=lambda d: np.arange(int(d*SR))/SR
nz=lambda R,d: R.standard_normal(int(d*SR))
def step(R,d=0,soft=.8): t=T(.09); return bp(nz(R,.09),250,2600)*np.exp(-t*70)*soft+np.sin(2*np.pi*95*t)*np.exp(-t*60)*.8
def hoof(R,d=0): t=T(.12); f=R.uniform(620,860); return np.sin(2*np.pi*f*t)*np.exp(-t*60)+.5*np.sin(2*np.pi*f*1.9*t)*np.exp(-t*85)+bp(nz(R,.12),900,4000)*np.exp(-t*110)*.5
def thud(R,f=62,k=12,d=.6): t=T(d); return np.sin(2*np.pi*(f*t+f*.07*(1-np.exp(-t*30))))*np.exp(-t*k)+lp(nz(R,d),500)*np.exp(-t*k*2)*1.2
def wood(R,d=0): t=T(.3); return sum(np.sin(2*np.pi*f*R.uniform(.92,1.08)*t+R.uniform(0,6))*np.exp(-t*k)*a for f,k,a in [(210,22,1),(430,30,.7),(790,42,.5),(1340,60,.3)])+bp(nz(R,.3),700,5000)*np.exp(-t*55)*.8
def fruit(R,d=0): t=T(.12); f=R.uniform(150,260); return np.sin(2*np.pi*f*t)*np.exp(-t*45)+bp(nz(R,.12),400,2200)*np.exp(-t*90)*.4
def tone(R,f0,f1,d,form,rough=0):
    t=T(d); f=np.interp(t,[0,d*.25,d],[f0*.9,f0,f1]); ph=2*np.pi*np.cumsum(f*(1+rough*lp(R.standard_normal(len(t)),60)*20))/SR; x=sum(np.sin(ph*i)/i**.7 for i in range(1,16)); return sum(bp(x,a*.85,a*1.18)*g for a,g in form)*np.minimum(1,t/.02)*np.minimum(1,(d-t)/(d*.4))
def bark(R,d=0): x=tone(R,430,210,.2,[(700,1),(1300,.7),(2500,.3)],.02); x/=np.abs(x).max(); return (x+bp(nz(R,.2),500,2500)*.25)*np.exp(-T(.2)*9)
def sheep(R,d=0): t=T(.75); return tone(R,330,280,.75,[(650,1),(1500,.8),(2600,.4)],.01)*(.55+.45*np.sin(2*np.pi*8.5*t))
def neigh(R,d=0): d=1.35; t=T(d); f=np.interp(t,[0,.2,.55,d],[620,1050,900,420])*(1+.09*np.sin(2*np.pi*11*t)); ph=2*np.pi*np.cumsum(f)/SR; return (sum(np.sin(ph*i)/i for i in range(1,9))+bp(nz(R,d),900,4000)*.35)*np.sin(np.pi*np.minimum(1,t/d*1.02))**.6
def hey(R,d=0): f=R.uniform(230,290); return tone(R,f,f*.7,.42,[(620,1),(1050,.8),(2500,.3)],.008)
def gasp(R,d=0):
    o=np.zeros(int(.9*SR))
    for f in (300,340,430,260,390): x=tone(R,f,f*1.25,.5,[(500,1),(900,.7),(2600,.2)],.006); i=int(R.uniform(0,.2)*SR); o[i:i+len(x)]+=x/np.abs(x).max()
    return o
def wings(R,d=0):
    o=np.zeros(int(1.6*SR))
    for _ in range(12):
        t0=R.uniform(0,.5); f=R.uniform(8,11)
        for j in range(9): i=int((t0+j/f)*SR); w=bp(nz(R,.05),500,2600)*np.hanning(int(.05*SR))*np.exp(-j/6); w=w[:max(0,len(o)-i)]; o[i:i+len(w)]+=w
    return o
def bell(R,d=0): t=T(3.2); return sum(np.sin(2*np.pi*392*r*t)*np.exp(-t*k)*a for r,k,a in [(.5,.9,.6),(1,1.3,1),(1.19,1.7,.6),(1.5,2,.4),(2,2.4,.5),(2.74,3.6,.25)])
def thunder(R,d=0): d=4; t=T(d); g=np.arange(0,d+.2,.13); return bp(nz(R,d),300,5000)*np.exp(-t*13)*1.3+lp(nz(R,d),130)*4*np.exp(-t*1.1)*(.5+.5*np.interp(t,g,R.uniform(0,1.2,len(g))))
def whoosh(R,d=0): t=T(1.4); return bp(nz(R,1.4),200,2400,1)*np.sin(np.pi*t/1.4)**2
def swell(R,d=0): t=T(2.2); return lp(nz(R,2.2),300)*np.sin(np.pi*t/2.2)**3
def slowfall(R,d=0): return lp(nz(R,3.2),160)*np.hanning(int(3.2*SR))+.25*np.pad(thud(R,42,3.2,1.6),(0,int(3.2*SR)-int(1.6*SR)))
def roll(R,d=3): t=T(d); return bp(nz(R,d),120,700)*(.55+.45*np.sin(2*np.pi*np.cumsum(np.interp(t,[0,d],[7,1.6]))/SR))*np.interp(t,[0,.2,d*.88,d],[0,1,.35,0])
def pen(R,d=1):   # writing: chalk or pen, stroke after stroke
    o=np.zeros(int(d*SR)); t=0
    while t<d-.1: n=R.uniform(.07,.2); w=bp(nz(R,n),1800,7000)*np.hanning(int(n*SR))**.6; i=int(t*SR); w=w[:len(o)-i]; o[i:i+len(w)]+=w*R.uniform(.5,1); t+=n+R.uniform(.02,.09)
    return o
def tick(R,d=0): t=T(.06); return np.sin(2*np.pi*R.uniform(1900,2300)*t)*np.exp(-t*120)+bp(nz(R,.06),2500,9000)*np.exp(-t*220)*.4
def shimmer(R,d=0): t=T(1.6); return sum(np.sin(2*np.pi*f*t+R.uniform(0,6))*np.exp(-t*k)*np.minimum(1,t/.03) for f,k in ((1174.7,2.2),(1760,2.6),(2349.3,3),(3520,4)))
# sound of a place, any length
def gusts(R,d,lo,hi,speed):   # wind: noise whose colour and strength follow slow, irregular gusts
    n=int(d*SR); g=np.arange(0,d+4,1/speed); o=np.zeros((n,2)); t=T(d)[:n]; G=np.interp(t,g,uniform(R.uniform(.25,1,len(g)))); 
    for i,f in enumerate(np.geomspace(lo,hi,6)):
        for c in (0,1): o[:,c]+=bp(R.standard_normal(n),f*.8,f*1.25,1)*np.clip(G+.18*np.interp(t,g,R.uniform(-1,1,len(g)))-.09*i,0,1)**(1.2+.35*i)*(1-.07*i)
    return o
def uniform(x): return np.convolve(np.pad(x,1,'edge'),[.25,.5,.25],'valid')
def wind(R,d): return gusts(R,d,160,1500,.7)
def storm_wind(R,d): return gusts(R,d,110,1100,1.2)
def rain(R,d): return np.stack([bp(nz(R,d),900,9000,1)+.6*lp(nz(R,d),500) for _ in (0,1)],1)
def birds(R,d):
    o=np.zeros((int(d*SR),2))
    for t0 in np.arange(.2,max(.3,d-1),.42):
        f=R.uniform(2700,4800); p=R.uniform(.1,.9)
        for j in range(R.integers(2,6)): n=R.uniform(.05,.11); t=T(n); w=np.sin(2*np.pi*(f*t+R.uniform(-900,900)*np.sin(np.pi*t/n)*n/3))*np.sin(np.pi*t/n)**2; i=int((t0+j*.115)*SR); w=w[:max(0,len(o)-i)]; o[i:i+len(w)]+=w[:,None]*[1-p,p]
    return o
def crowd(R,d):
    o=np.zeros((int(d*SR),2)); t=T(d); g=np.arange(0,d+.2,.17); h=np.arange(0,d+.5,.4)
    for i in range(14): s=np.interp(t,g,R.uniform(0,1,len(g))**2*(R.uniform(0,1,len(g))>.35)); f=R.choice([115,130,200,225])*R.uniform(.9,1.1)*(1+.12*np.interp(t,h,R.uniform(-1,1,len(h)))); ph=2*np.pi*np.cumsum(f)/SR; x=sum(a*np.sin(k*ph) for k,a in ((1,1),(2,.6),(3,.5),(4,.4),(6,.3))); p=R.uniform(.15,.85); o+=(bp(x,*[(300,900),(450,1300),(600,1900)][i%3])*s)[:,None]*[1-p,p]
    return o
def room(R,d): return np.stack([lp(nz(R,d),380,1) for _ in (0,1)],1)
def space(R,d): t=T(d); return np.stack([lp(nz(R,d),140)*(.7+.3*np.sin(2*np.pi*.07*t+c)) for c in (0,1.5)],1)
KIND=dict(step_stone=step,step_grass=lambda R,d=0: lp(step(R),900),step_soft=lambda R,d=0: lp(step(R),700),hoof_stone=hoof,hoof_grass=lambda R,d=0: thud(R,85,40,.2),paw=lambda R,d=0: lp(step(R),1400),wood=wood,fruit=fruit,bodyfall=thud,bark=bark,sheep=sheep,neigh=neigh,hey=hey,gasp=gasp,wings=wings,bell=bell,thunder=thunder,whoosh=whoosh,swell=swell,slowfall=slowfall,roll=roll,pen=pen,tick=tick,shimmer=shimmer)
BED=dict(wind=wind,storm_wind=storm_wind,rain=rain,birds=birds,crowd=crowd,room=room,space=space)
# ---- sounds for documentaries, all from formulas
def hit(R,a,b,k,d=.12,body=0,bk=30): t=T(d); x=bp(nz(R,d),a,b)*np.exp(-t*k); return x/np.abs(x).max()+(np.sin(2*np.pi*body*t)*np.exp(-t*bk)*.7 if body else 0)
def ring(R,freqs,k,d,noise=0): t=T(d); x=sum(np.sin(2*np.pi*f*R.uniform(.995,1.005)*t+R.uniform(0,6))*np.exp(-t*k*(1+.35*i))/(1+.6*i) for i,f in enumerate(freqs)); return x+noise*bp(nz(R,d),2500,12000)*np.exp(-t*60)*8
def many(R,d,times,make):      # the same small sound at many moments
    n=int(d*SR); o=np.zeros(n+SR)
    for t in times:
        x=make(); i=int(t*SR)
        if 0<=i<n: x=x[:len(o)-i]; o[i:i+len(x)]+=x*R.uniform(.5,1)
    return o[:n]
def rhythm(R,d,a,b): return np.cumsum(R.uniform(a,b,int(d/a)+1))-a
def horn(R,f,d,parts=(1,1.19,1.5)): t=T(d); x=sum(np.sin(2*np.pi*f*q*h*t+R.uniform(0,6))/h**1.1 for q in parts for h in range(1,9)); return x*np.minimum(1,t/.12)*np.clip((d-t)/.35,0,1)
def typewriter(R,d=0): return many(R,d or 1.6,rhythm(R,d or 1.6,.09,.24),lambda: hit(R,900,7000,70,.09,190,60))
def keyboard(R,d=0): return many(R,d or 1.6,rhythm(R,d or 1.6,.08,.22),lambda: hit(R,1500,8000,110,.05,300,120))
def camera(R,d=0): x=np.zeros(int(.35*SR)); a=hit(R,1800,9000,95,.08,420,90); b=hit(R,1300,7000,80,.1,330,80); x[:len(a)]+=a; i=int(.11*SR); x[i:i+len(b)]+=b; return x
def paper(R,d=0): d=d or 1.1; return many(R,d,rhythm(R,d,.004,.05),lambda: hit(R,1500,9000,R.uniform(90,400),.05))*np.sin(np.pi*T(d)/d)**.6
def page(R,d=0): d=.6; t=T(d); return bp(nz(R,d),900,7500,1)*(np.sin(np.pi*t/d)**3+.35*np.exp(-((t-.42)/.03)**2))
def door(R,d=0): x=np.zeros(int(.8*SR)); a=hit(R,900,5000,60,.12,240,50); b=hit(R,90,1200,22,.45,85,16); x[:len(a)]+=a*.35; i=int(.12*SR); x[i:i+len(b)]+=b*1.2; return x
def knock(R,d=0): return many(R,.9,(0,.2,.4),lambda: hit(R,150,1500,40,.16,170,38))
def glass(R,d=0): t=rhythm(R,1.1,.008,.09); return many(R,1.4,t,lambda: ring(R,(R.uniform(2300,5200),R.uniform(5200,9000)),R.uniform(12,40),.3,.05))*np.exp(-T(1.4)*3)+np.pad(hit(R,1500,12000,30,.3),(0,int(1.4*SR)-int(.3*SR)))
def clink(R,d=0): return ring(R,(2350,4120,6480,8900),7,1.1,.03)
def coins(R,d=0): return many(R,1.,(0,.09,.21,.27,.33),lambda: ring(R,(R.uniform(3300,4200),R.uniform(6200,7600)),24,.25,.04))
def metal(R,d=0): return ring(R,(410,933,1540,2470,3620),5.5,1.4,.06)
def hammer(R,d=0): return ring(R,(1180,2230,3900),26,.35,.2)+np.pad(hit(R,200,2000,45,.2,160,40),(0,int(.35*SR)-int(.2*SR)))
def saw(R,d=0): d=d or 2.; t=T(d); return bp(nz(R,d),900,6500)*np.abs(np.sin(np.pi*t*1.6))**.7*(.6+.4*np.sin(2*np.pi*95*t))
def boom(R,d=0): d=3.5; t=T(d); return lp(nz(R,d),190)*np.exp(-t*1.5)*5+bp(nz(R,d),200,4000)*np.exp(-t*9)+np.sin(2*np.pi*(38*t+3*(1-np.exp(-t*9))))*np.exp(-t*2.4)
def impact(R,d=0): d=2.2; t=T(d); return np.sin(2*np.pi*(41*t+4*(1-np.exp(-t*14))))*np.exp(-t*2.2)+.3*lp(nz(R,d),420)*np.exp(-t*9)*3
def phone(R,d=0): d=d or 2.; t=T(d); return (np.sin(2*np.pi*1290*t)+np.sin(2*np.pi*1620*t)+.4*np.sin(2*np.pi*3100*t))*(.35+.65*np.exp(-((t*22)%1)*4))*np.clip((d-t)/.3,0,1)
def siren(R,d=0): d=d or 5.; t=T(d); f=650+330*np.sin(2*np.pi*.28*t-1.3); p=2*np.pi*np.cumsum(f)/SR; return sum(np.sin(p*h)/h**1.6 for h in range(1,7))*np.minimum(1,t/.4)*np.clip((d-t)/.6,0,1)
def heart(R,d=0): d=d or 3.; b=np.arange(0,d,.86); return many(R,d,np.sort(np.concatenate([b,b+.3])),lambda: lp(thud(R,48,22,.3),160))
def train_horn(R,d=0): return horn(R,311,d or 2.4,(1,1.19,1.5,1.78))
def steam_whistle(R,d=0): d=d or 1.8; return horn(R,520,d,(1,1.26))+.8*bp(nz(R,d),1500,7000)*np.clip((d-T(d))/.4,0,1)
def ship_horn(R,d=0): return horn(R,92,d or 4.,(1,1.5))
def switch(R,d=0): return hit(R,1500,8000,130,.06,520,110)
def gear(R,d=0): d=d or 1.2; return many(R,d,np.arange(0,d,.085),lambda: ring(R,(2100,3700),110,.06,.1))
def splash(R,d=0): d=1.2; t=T(d); return bp(nz(R,d),350,6000,1)*np.minimum(1,t/.02)*np.exp(-t*4.5)+.4*many(R,d,rhythm(R,d,.02,.09),lambda: drop(R))
def drop(R,d=0): t=T(.09); f=R.uniform(700,1700); return np.sin(2*np.pi*(f*t+f*3.2*t*t))*np.exp(-t*48)
def pour(R,d=0): d=d or 3.; return many(R,d,rhythm(R,d,.004,.02),lambda: drop(R))+.12*bp(nz(R,d),500,5000)
def applause(R,d=0): d=d or 5.; t=T(d); return many(R,d,np.sort(R.uniform(0,d,int(d*110))),lambda: hit(R,700,4200,R.uniform(90,170),.05))*np.minimum(1,t/.5)*np.clip((d-t)/1.6,0,1)
def explosion(R,d=0): return boom(R)
def bicycle(R,d=0): d=d or 2.; return many(R,d,np.arange(0,d,.052),lambda: hit(R,2500,9000,240,.02))
def turn_on(R,d=0): d=1.6; t=T(d); return np.sin(2*np.pi*np.cumsum(np.interp(t,[0,d],[90,260]))/SR)*np.minimum(1,t/1.2)*np.clip((d-t)/.3,0,1)
def pop(R,d=0): t=T(.1); return np.sin(2*np.pi*(330*t+2600*t*t))*np.exp(-t*42)
def soft_hit(R,d=0): t=T(.35); return np.sin(2*np.pi*150*t)*np.exp(-t*20)+lp(nz(R,.35),900)*np.exp(-t*40)
def count(R,d=1.): return many(R,d,np.arange(0,d,.075),lambda: tick(R)*.6)
def route(R,d=1.5): d=d or 1.5; t=T(d); return bp(nz(R,d),1800,6500)*np.sin(np.pi*t/d)**.8*(.6+.4*np.sin(2*np.pi*11*t))
KIND.update(typewriter=typewriter,keyboard=keyboard,camera=camera,paper=paper,page=page,door=door,knock=knock,glass_break=glass,clink=clink,coins=coins,metal=metal,hammer=hammer,saw=saw,boom=boom,impact=impact,phone=phone,siren=siren,heart=heart,train_horn=train_horn,steam_whistle=steam_whistle,ship_horn=ship_horn,switch=switch,gear=gear,splash=splash,drip=drop,pour=pour,applause=applause,explosion=explosion,bicycle=bicycle,turn_on=turn_on,pop=pop,soft_hit=soft_hit,count=count,route=route)
def grit(R,d=0): return many(R,.3,np.sort(R.uniform(0,.2,38)),lambda: hit(R,1200,7000,260,.03))+.5*np.pad(lp(step(R),900),(0,int(.3*SR)-int(.09*SR)))
def snow(R,d=0): t=T(.32); return bp(nz(R,.32),900,5200)*np.sin(np.pi*t/.32)*(.4+.6*np.abs(np.sin(2*np.pi*31*t)))
def gunshot(R,d=0): t=T(1.2); return bp(nz(R,1.2),150,8000,1)*np.exp(-t*38)+.35*lp(nz(R,1.2),700)*np.exp(-t*5)*3
def firework(R,d=0): x=np.pad(boom(R)[:int(1.6*SR)],(int(.9*SR),0)); t=T(.9); f=np.interp(t,[0,.9],[900,2100]); x[:len(t)]+=.12*np.sin(2*np.pi*np.cumsum(f)/SR); c=many(R,1.6,np.sort(R.uniform(.1,1.5,60)),lambda: hit(R,2000,11000,220,.03)); x[int(.9*SR):int(.9*SR)+len(c)]+=c[:len(x)-int(.9*SR)]*.5; return x
def steam(R,d=0): d=d or 3.; t=T(d); return bp(nz(R,d),1800,9500,1)*np.minimum(1,t/.08)*np.clip((d-t)/.8,0,1)
def passing(lo,hi,hum):
    def f(R,d=0):
        d=d or 6.; t=T(d); n=bp(nz(R,d),lo,hi,1); q=1/(1+((t-d/2)/(d*.11))**2); return n*q+sum(np.sin(2*np.pi*np.cumsum(hum*h*(1-.05*np.tanh((t-d/2)*2)))/SR)/h for h in range(1,6))*q*.5
    return f
KIND.update(chalk=pen,writing=pen,step_gravel=grit,step_snow=snow,step_wood=lambda R,d=0: np.pad(step(R),(0,int(.21*SR)))+thud(R,120,34,.3)[:int(.09*SR)+int(.21*SR)]*.5,gunshot=gunshot,fireworks=firework,steam=steam,car_pass=passing(120,2200,62),plane_pass=passing(90,1500,96))
# ---- places
def st(f): return lambda R,d: np.stack([f(R,d),f(R,d)],1)
def sea(R,d): t=T(d); a=np.clip(.45+.55*np.sin(2*np.pi*t/R.uniform(7,9)+R.uniform(0,6)),0,1)**2; return bp(nz(R,d),200,5200,1)*(.12+a)+lp(nz(R,d),260)*.8
def stream(R,d): return bp(nz(R,d),500,5200,1)*.7+.5*many(R,d,rhythm(R,d,.02,.12),lambda: drop(R))
def fire(R,d): return lp(nz(R,d),320)*.9+many(R,d,np.sort(R.exponential(.09,int(d/.09)).cumsum()),lambda: hit(R,900,9000,R.uniform(150,500),.03))*1.5
def clock(R,d): return many(R,d,np.arange(.1,d,.5),lambda: hit(R,1500,7000,150,.05,900,140))+.004*nz(R,d)
def machine(R,d): t=T(d); return sum(np.sin(2*np.pi*49*h*t+h)/h for h in range(1,9))*(.7+.3*np.sin(2*np.pi*3.1*t))+bp(nz(R,d),300,3500)*(.4+.6*np.clip(np.sin(2*np.pi*3.1*t),0,1))
def train(R,d): t=T(d); b=np.arange(0,d,.92); return lp(nz(R,d),420)*2+many(R,d,np.sort(np.concatenate([b,b+.17])),lambda: hit(R,120,1500,38,.2,95,28))*1.6+.2*bp(nz(R,d),1500,5000)*(1+np.sin(2*np.pi*1.1*t))
def traffic(R,d): return gusts(R,d,70,900,.35).mean(1)+.5*lp(nz(R,d),160)*2
def crickets(R,d): t=T(d); return sum(np.sin(2*np.pi*f*t)*(np.sin(2*np.pi*q*t+p)>.55)*np.clip(np.sin(2*np.pi*34*t),0,1)*a for f,q,p,a in ((4350,.9,0,1),(4720,.7,2,.6),(4010,1.1,4,.4)))
def aircraft(R,d): t=T(d); return lp(nz(R,d),700)*1.5+sum(np.sin(2*np.pi*88*h*t*(1+.002*np.sin(t)))/h for h in range(1,7))*.5
def engine(R,d): t=T(d); p=2*np.pi*np.cumsum(32+1.5*np.sin(2*np.pi*.2*t))/SR; return sum(np.sin(p*h+h*h)/h**.7 for h in range(1,14))+lp(nz(R,d),500)*.8
def bubbles(R,d): return many(R,d,rhythm(R,d,.01,.06),lambda: drop(R))+.1*lp(nz(R,d),600)
def laboratory(R,d): t=T(d); return lp(nz(R,d),300)+.05*(np.sin(2*np.pi*100*t)+np.sin(2*np.pi*200*t))+.12*many(R,d,rhythm(R,d,.05,.5),lambda: drop(R))
def helicopter(R,d): t=T(d); return lp(nz(R,d),700)*(np.clip(np.sin(2*np.pi*11*t),0,1)**3*2+.2)+np.sin(2*np.pi*34*t)*.2
def snow_wind(R,d): return gusts(R,d,300,2600,.5).mean(1)
BED.update({k:st(f) for k,f in dict(sea=sea,stream=stream,fire=fire,clock=clock,machine=machine,train=train,traffic=traffic,crickets=crickets,aircraft=aircraft,engine=engine,bubbles=bubbles,laboratory=laboratory,helicopter=helicopter,snow_wind=snow_wind).items()})
# instruments
def note(R,inst,f,d,vel):
    k=inst.split('_')[-1]; m=440
    if inst in ('violins','violas','cellos','basses','horns','flute','clarinet'):
        r=.7; t=T(d+r); a={'horns':.12,'flute':.08,'clarinet':.07}.get(inst,.35); q={'flute':2.4,'clarinet':1.7,'horns':1.5}.get(inst,1.45); o=0
        for dt in ((-.0022,0,.0025) if inst in ('violins','violas','cellos','basses') else (0,)): ph=2*np.pi*f*(1+dt)*t+.35*np.sin(2*np.pi*5.1*t+dt*999)*np.minimum(1,t/1.2); o=o+sum(np.sin(ph*i)/i**q*np.exp(-i*f/5200) for i in range(1,10) if (inst!='clarinet' or i%2))
        return o*np.minimum(1,t/a)*np.clip((d+r-t)/r,0,1)
    if inst in ('piano','harp'): t=T(min(5,d+1.2)); return sum(np.sin(2*np.pi*f*i*np.sqrt(1+.0004*i*i)*t)*np.exp(-t*(1.3+.7*i))/i**1.25 for i in range(1,8) if f*i<16000)*np.minimum(1,t/.004)*np.clip((t[-1]-t)/.3,0,1)
    if inst=='glock': t=T(1.8); return sum(np.sin(2*np.pi*f*r*t)*np.exp(-t*q)*a for r,q,a in ((1,2.4,1),(2.76,5,.35),(5.4,9,.12)) if f*r<18000)
    t=T(.5); return sum(np.sin(2*np.pi*f*i*t)*np.exp(-t*((14 if k=='short' else 7)+3*i))/i for i in range(1,7))*np.minimum(1,t/.004)
def drum(R,kind): return thud(R,44,2.5,2) if kind=='bassdrum' else thud(R,62,6,1.2) if kind=='timpani' else bp(nz(R,3),3000,14000)*np.linspace(0,1,3*SR)**3
