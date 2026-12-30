"""scan_manim.py SCENE.py [SceneName ...] [--out OUT.json] [--fps 30]   (--fps: as many pictures a second as the film, then the times fit exactly)
Runs a Manim scene without making a video, and writes the moments that need a sound (events.json beside the file; with several scenes one after the other, as they stand in the film).
In the scene: self.sound('impact', db=-3) at any moment. Proposals: a formula or text that is written = chalk, a curve or line that is drawn = route, one thing that becomes another = shimmer when it is large. Quiet and few. self.sound(None) before an animation keeps it silent."""
import importlib.util,json,os,pathlib,sys,tempfile
def main():
    a=sys.argv[1:]; out=a[a.index('--out')+1] if '--out' in a else None
    if out: i=a.index('--out'); a=a[:i]+a[i+2:]
    fps=int(a[a.index('--fps')+1]) if '--fps' in a else 30
    if '--fps' in a: i=a.index('--fps'); a=a[:i]+a[i+2:]
    src=pathlib.Path(a[0]).resolve(); want=a[1:]
    p=os.path.expanduser('~/AppData/Local/Programs/MiKTeX/miktex/bin/x64')
    if os.path.isdir(p): os.environ['PATH']=p+os.pathsep+os.environ['PATH']
    sys.path[:0]=[str(src.parent),str(pathlib.Path(__file__).resolve().parent.parent/'assets')]
    import manim as M; from manim import tempconfig
    from manim.mobject.text.tex_mobject import SingleStringMathTex; from manim.mobject.text.text_mobject import Text
    E=[]; hush=[False]; T0=[0.]
    def sound(self,kind=None,**k):
        if kind is None: hush[0]=True
        else: E.append(dict(kind=kind,t=T0[0]+float(self.renderer.time)+k.pop('after',0),**k,by='author'))
    M.Scene.sound=sound; play=M.Scene.play
    def look(self,an,t):
        for x in an.animations if isinstance(an,M.AnimationGroup) else [an]:
            if isinstance(x,M.AnimationGroup): look(self,x,t); continue
            m=getattr(x,'mobject',None); n=type(x).__name__; d=float(getattr(x,'run_time',1) or 1)
            if m is None: continue
            try: c=m.get_center(); pan=round(max(-1,min(1,float(c[0])/7))*.5,2); size=m.width*m.height
            except Exception: pan=0; size=0
            words=any(isinstance(q,(SingleStringMathTex,Text)) for q in m.get_family())
            if n in ('Write','AddTextLetterByLetter','DrawBorderThenFill') and words: E.append(dict(kind='chalk',t=t,dur=round(min(d*.85,3.4),2),pan=pan,db=-4,by='proposal'))
            elif n in ('Create','ShowPassingFlash','GrowArrow') and not words and d>=.5: E.append(dict(kind='route',t=t,dur=round(min(d,3),2),pan=pan,db=-3,by='proposal'))
            elif 'Transform' in n and size>4: E.append(dict(kind='shimmer',t=t+d*.6,pan=pan,db=-6,by='proposal'))
    def played(self,*a,**k):
        t=T0[0]+float(self.renderer.time); r=play(self,*a,**k); d=k.get('run_time')
        if not hush[0]:
            for x in a:
                if isinstance(x,M.Animation) and type(x).__name__!='Wait':
                    if d: x.run_time=d
                    look(self,x,t)
        hush[0]=False; return r
    spec=importlib.util.spec_from_file_location('scene_under_test',src); mod=importlib.util.module_from_spec(spec); sys.modules['scene_under_test']=mod; L=[]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp,tempconfig({'dry_run':True,'quality':'low_quality','frame_rate':fps,'media_dir':tmp,'verbosity':'ERROR','progress_bar':'none','disable_caching':True}):
        spec.loader.exec_module(mod); keep={k:M.config[k] for k in ('pixel_width','pixel_height','frame_width','frame_height')}; B=vars(M.Scene).get('sound')
        for C in [c for c in vars(mod).values() if isinstance(c,type) and issubclass(c,M.Scene) and c.__module__=='scene_under_test' and 'construct' in vars(c)]:
            if want and C.__name__ not in want: continue
            for q in C.__mro__:      # also when the studio base class has its own sound()
                if 'sound' in vars(q) and q is not M.Scene: q.sound=sound
            M.Scene.play=played; S=C()
            try: S.render()
            finally: M.Scene.play=play
            d=float(S.renderer.time); L.append(dict(scene=C.__name__,at=round(T0[0],3),length=round(d,3))); T0[0]+=d
            for k,v in keep.items(): M.config[k]=v
    if not L: raise SystemExit('No scene found in '+str(src))
    E.sort(key=lambda e: e['t']); K=[]
    for e in E:      # chalk that goes on is one sound, proposals keep their distance
        if e['by']=='proposal' and any(abs(q['t']-e['t'])<(.5 if q['by']=='author' else .9) or q.get('dur',0)+q['t']>e['t']+.2 and q['kind']==e['kind'] for q in K+[x for x in E if x['by']=='author']): continue
        e['t']=round(e['t'],3); K.append(e)
    out=out or str(src.parent/'events.json')
    with open(out,'w',encoding='utf8') as f: json.dump(dict(made_by='scan_manim.py',film=src.stem,duration=round(T0[0],3),scenes=L,sounds=K),f,indent=1)
    c={}; [c.__setitem__(f"{e['kind']} ({e['by']})",c.get(f"{e['kind']} ({e['by']})",0)+1) for e in K]; print(f'{out}: {len(K)} sounds in {T0[0]:.1f} s',c,L)
if __name__=='__main__': main()
