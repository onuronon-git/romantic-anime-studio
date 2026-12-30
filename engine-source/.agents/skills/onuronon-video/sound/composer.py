"""Music by mood and length. compose(part) returns notes: (instrument, start, length, midi note, loudness 0..1, side -1..1). The bars are stretched a little so that the music ends exactly with its part."""
import numpy as np
MAJ=[0,2,4,5,7,9,11]; MIN=[0,2,3,5,7,8,10]
# chords as scale steps (0 = home). mode, speed, beats in a bar, chords, layers
MOODS={
'calm':   dict(scale=MAJ,bpm=66,beats=4,chords=[0,5,3,4],layers='pad piano'),
'wonder': dict(scale=MAJ,bpm=76,beats=4,chords=[0,4,5,3],layers='pad harp flute'),
'light':  dict(scale=MAJ,bpm=112,beats=4,chords=[0,3,1,4],layers='pizz clarinet'),
'mystery':dict(scale=MIN,bpm=62,beats=4,chords=[0,5,3,0],layers='lowpad piano glock'),
'tension':dict(scale=MIN,bpm=84,beats=4,chords=[0,0,5,1],layers='lowpad pulse'),
'chase':  dict(scale=MIN,bpm=138,beats=4,chords=[0,5,3,4],layers='run stabs timpani'),
'storm':  dict(scale=MIN,bpm=104,beats=4,chords=[0,5,3,4],layers='pad run horns timpani bassdrum'),
'sad':    dict(scale=MIN,bpm=58,beats=4,chords=[0,3,5,4],layers='pad piano'),
'triumph':dict(scale=MAJ,bpm=88,beats=4,chords=[0,4,5,3],layers='pad harp horns violinsong timpani bassdrum'),
}
# melodies as (beats, step above the chord's root); four shapes that answer each other
SHAPES=[[(1.5,0),(.5,1),(2,2)],[(1,4),(1,2),(2,1)],[(1.5,2),(.5,3),(1,4),(1,6)],[(3,2),(1,1)],[(1,4),(.5,3),(.5,2),(2,0)]]
FORM=[0,1,2,3,0,4,2,3]
def compose(p,rng):
    M=MOODS[p['mood']]; L=p['to']-p['from']; key=p.get('key',62); sc=M['scale']; B=M['beats']; bpm=p.get('bpm',M['bpm']); bars=max(1,round(L*bpm/60/B)); bt=L/(bars*B); lay=M['layers'].split(); N=[]; prev=None; rise=p.get('rise',.4 if p['mood'] in ('chase','storm','triumph','tension') else .1); G=p.get('level',1.)
    lift=lambda b: (1-rise)+rise*((b+1)/bars)
    deg=lambda s,oct=0: key-12+sc[s%7]+12*(s//7+oct)
    def add(i,b,d,n,v,pan=0): N.append((i,p['from']+b*bt,d*bt,int(n),float(np.clip(v*G,0.02,1)),pan))
    for b in range(bars):
        t=b*B; c=M['chords'][b%len(M['chords'])]; last=b==bars-1; u=lift(b); 
        if last and p.get('end','open')=='close': c=0
        elif last and bars>1 and p.get('end','open')=='open': c=4
        tri=[c,c+2,c+4]; lead=[sc[(s)%7] for s in tri]; pcs=[(key+x)%12 for x in lead]
        if c==4 and sc is MIN: pcs[1]=(pcs[1]+1)%12          # the bright fifth chord of minor music
        near=lambda pc,tgt: min((n for n in range(tgt-12,tgt+13) if n%12==pc),key=lambda n: abs(n-tgt))
        root=near(pcs[0],40 if 'lowpad' in lay else 43)
        if 'pad' in lay or 'lowpad' in lay:
            tg=prev or ([55,62,66,69] if 'pad' in lay else [50,57,60,62])
            want=[pcs[1],pcs[2],pcs[0],pcs[1] if b%2 else pcs[2]]; best=None      # shortest way for every voice
            for r in range(3):
                v=[near(pcs[(i+r)%3],x) for i,x in enumerate(tg)]; cost=sum(abs(a-x) for a,x in zip(v,tg))+3*sum(v[i+1]-v[i]<3 for i in range(3))+.35*sum(abs(a-x) for a,x in zip(v,[55,62,66,70] if 'pad' in lay else [50,56,60,63]))
                if best is None or cost<best[0]: best=(cost,v)
            v=sorted(best[1]); prev=v; d=B*1.02
            add('basses',t,d,near(pcs[0],38),.42*u,.25); add('cellos',t,d,root,.45*u,.3)
            for i,(ins,pan) in enumerate((('cellos',.2),('violas',.1),('violins',-.25),('violins',-.35))): add(ins if 'pad' in lay else ('cellos' if i<2 else 'violas'),t,d,v[i],(.42 if i<2 else .36)*u,pan)
        if 'harp' in lay:
            up=[root,near(pcs[2],root+7),near(pcs[0],root+12),near(pcs[1],root+16),near(pcs[2],root+19),near(pcs[0],root+24),near(pcs[1],root+28),near(pcs[2],root+31)]
            for k in range(B*2): add('harp',t+k*.5,1.5,up[k%8],(.34+.1*(k==0))*u,-.35+.07*k)
        if 'pizz' in lay:
            add('basses_pizz',t,1,near(pcs[0],38),.6*u,.2); add('basses_pizz',t+2,1,near(pcs[2],38),.5*u,.2)
            for k in (1,3): [add('cellos_pizz',t+k,.8,near(x,60),.36*u,-.1+.15*i) for i,x in enumerate(pcs)]
            add('cellos_pizz',t+3.5,.5,near(pcs[2],62),.3*u,.1)
        if 'run' in lay or 'pulse' in lay:
            q=[0,0,1,0,2,0,1,2] if b%2==0 else [0,0,2,0,1,2,0,1]; low=near(pcs[0],50)
            for k in range(B*2):
                n=[low,near(pcs[1],low+3),near(pcs[2],low+7)][q[k%8]]; a=(1 if k%4==0 else .72)*u; add('cellos_short',t+k*.5,.4,n,(.62 if 'run' in lay else .38)*a,.2)
                if 'run' in lay: add('violas_short',t+k*.5,.4,n+12,.5*a,-.1); 
                if 'run' in lay and u>.72: add('violins_short',t+k*.5,.4,n+(24 if n+24<=86 else 12),.42*a,-.35)
        if 'stabs' in lay and b%2==0: [add('horns',t,B*1.2,near(x,57+3*i),.4*u,.35) for i,x in enumerate(pcs)]
        if 'timpani' in lay:
            add('timpani',t,1,0,.6*u,.1)
            if u>.7: add('timpani',t+2.5,1,0,.38*u,.1); add('timpani',t+3,1,0,.48*u,.1)
        if 'bassdrum' in lay and b%2==0: add('bassdrum',t,1,0,.55*u,0)
        # song: an instrument carries the melody, it rests in the first bar and every eighth
        song=next(((i,o,g) for w,i,o,g in (('flute','flute',1,.42),('clarinet','clarinet',1,.5),('violinsong','violins',1,.55),('horns','horns',0,.5),('piano','piano',1,.5)) if w in lay),None)
        if song and (b>0 or bars<4 or 'pizz' in lay) and b%8!=7 or (song and last):
            ins,o,g=song; sh=[(B,0)] if last else SHAPES[FORM[b%8]]; x=t
            if M['bpm']>95 and not last and b%4==3: sh=[(2,2),(1,1)]
            base=c if c<4 else c-7
            for d,s in sh:
                n=deg(base+s,o+1)
                while n>(88 if ins!='horns' else 74): n-=12
                while n<(60 if ins in('flute','violins') else 50): n+=12
                add(ins,x,d*(1.0 if ins!='piano' else 2),n,g*u*(1.08 if x==t else .95),-.1 if ins!='horns' else .35)
                if ins=='violins' and u>.75 and n-12>=50: add('horns',x,d,n-12,g*.6*u,.35)
                x+=d
        if 'glock' in lay and b%2==1: add('glock',t+2,2,near(pcs[2],91),.2,-.3); add('glock',t+3,2,near(pcs[1],88),.15,-.2)
        if 'piano' in lay and 'glock' not in lay: [add('piano',t+k,3,x,.3*u,-.1) for k,x in ((0,root),(1,near(pcs[2],root+7)),(2,near(pcs[1],root+16)))]
    return N
