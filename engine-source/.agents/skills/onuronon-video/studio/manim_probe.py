"""manim_probe.py SCENE.py OUT.json [SceneName ...]
Runs a Manim scene without making a video and writes down, after every animation, where each formula and text stands,
how long nothing moves, how far curves leave their axes and how often LaTeX is started while something moves."""
import importlib.util, json, pathlib, sys, os, tempfile, re
import numpy as np


def main():
    src = pathlib.Path(sys.argv[1]).resolve(); want = sys.argv[3:]
    for p in (r'~/AppData/Local/Programs/MiKTeX/miktex/bin/x64',):
        p = os.path.expanduser(p)
        if os.path.isdir(p): os.environ['PATH'] = p + os.pathsep + os.environ['PATH']
    sys.path[:0] = [str(src.parent), str(pathlib.Path(__file__).resolve().parent.parent / 'assets')]
    import manim as M; from manim import tempconfig
    from manim.mobject.text.tex_mobject import SingleStringMathTex
    from manim.mobject.text.text_mobject import Text
    state = {'playing': False, 'tex': 0, 'seen': set()}; init = SingleStringMathTex.__init__

    def tex(self, *a, **k):
        s = re.sub(r'\\special\{(?:[^{}]|\{[^{}]*\})*\}', '', str(a[0] if a else k.get('tex_string', ''))).strip()
        if len(s) > 1 and s not in state['seen']:      # a new string: LaTeX really starts
            state['seen'].add(s); state['tex'] += state['playing']
        return init(self, *a, **k)
    SingleStringMathTex.__init__ = tex; plot = M.CoordinateSystem.plot

    def tagged(self, *a, **k): c = plot(self, *a, **k); c._axes = self; return c
    M.CoordinateSystem.plot = tagged
    spec = importlib.util.spec_from_file_location('scene_under_test', src); mod = importlib.util.module_from_spec(spec); sys.modules['scene_under_test'] = mod
    out = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp, tempconfig({'dry_run': True, 'quality': 'low_quality', 'frame_rate': 4, 'media_dir': tmp, 'verbosity': 'ERROR', 'progress_bar': 'none', 'disable_caching': True}):
        spec.loader.exec_module(mod); keep = {k: M.config[k] for k in ('pixel_width', 'pixel_height', 'frame_width', 'frame_height')}
        K = [c for c in vars(mod).values() if isinstance(c, type) and issubclass(c, M.Scene) and c.__module__ == 'scene_under_test' and 'construct' in vars(c)]
        for C in K:
            if want and C.__name__ not in want: continue
            R = {'scene': C.__name__, 'frames': [], 'curves': [], 'tex_while_moving': 0, 'badtex': []}; state['tex'] = 0; state['seen'] = set(); three = issubclass(C, M.ThreeDScene)

            def box(m): p = m.get_all_points(); return [round(float(v), 3) for v in (p[:, 0].min(), p[:, 1].min(), p[:, 0].max(), p[:, 1].max())] if len(p) else None

            def snap(S, dt):
                fixed = set(getattr(S.camera, 'fixed_in_frame_mobjects', ())); T = []

                def walk(m, inside):
                    fx = inside or m in fixed
                    if isinstance(m, (SingleStringMathTex, Text, M.DecimalNumber)):
                        if three and not fx: return
                        op = max((float(q.get_fill_opacity()) for q in m.family_members_with_points()), default=0) if m.family_members_with_points() else 0; b = box(m)
                        if b and op > .15:
                            s = getattr(m, 'tex_string', None) or getattr(m, 'text', None) or str(getattr(m, 'number', '')); T.append({'s': str(s)[:80], 'b': b, 'k': 'tex' if isinstance(m, SingleStringMathTex) else 'num' if isinstance(m, M.DecimalNumber) else 'text', 'h': round(b[3] - b[1], 3)})
                            if re.search(r'\\mathbb\{[^}]*\d', str(s)): R['badtex'].append(str(s)[:80])
                        return
                    if type(m).__name__ in ('NumberLine', 'Axes', 'NumberPlane', 'ThreeDAxes', 'BarChart', 'Code', 'Table', 'Matrix'): return      # labels these place themselves
                    ax = getattr(m, '_axes', None)
                    if ax is not None and not three:
                        a, c = box(ax), box(m)
                        if a and c and m.get_stroke_opacity() > .1: h = max(a[3] - a[1], .1); w = max(a[2] - a[0], .1); R['curves'].append(round(max(0, a[1] - c[1], c[3] - a[3]) / h + max(0, a[0] - c[0], c[2] - a[2]) / w, 3))
                    for q in m.submobjects: walk(q, fx)
                for m in S.mobjects: walk(m, False)
                fr = getattr(S.camera, 'frame', None); c = box(fr) if fr is not None and not three else [-M.config.frame_width / 2, -M.config.frame_height / 2, M.config.frame_width / 2, M.config.frame_height / 2]
                R['frames'].append({'t': round(float(S.renderer.time), 2), 'dt': round(dt, 2), 'cam': [round(float(v), 3) for v in c], 'texts': T})

            def play(self, *a, **k):
                t0 = self.renderer.time; still = len(a) == 1 and type(a[0]).__name__ == "Wait"
                live = any(m.get_family_updaters() for m in self.mobjects) if hasattr(M.Mobject, 'get_family_updaters') else any(m.has_time_based_updater() for m in self.mobjects)
                state['playing'] = True; r = C0(self, *a, **k); state['playing'] = False; snap(self, float(self.renderer.time - t0)); R['frames'][-1]['still'] = bool(still and not live); return r
            C0 = M.Scene.play; M.Scene.play = play
            try: C().render()
            except Exception as e: R['error'] = f'{type(e).__name__}: {e}'[:300]
            finally: M.Scene.play = C0
            for k, v in keep.items(): M.config[k] = v
            R['tex_while_moving'] = state['tex']; R['curves'] = [max(R['curves'], default=0)]; R['duration'] = R['frames'][-1]['t'] if R['frames'] else 0; out.append(R)
    pathlib.Path(sys.argv[2]).write_text(json.dumps({'kind': 'manim', 'name': src.stem, 'scenes': out}, ensure_ascii=False), 'utf8')


if __name__ == '__main__': main()
