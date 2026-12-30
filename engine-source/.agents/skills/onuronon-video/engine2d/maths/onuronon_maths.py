"""For lessons that are shown inside a cartoon scene (board, air). A lesson is a normal Manim 2D scene:

    from onuronon_maths import *

    class Lesson(Scene):
        def construct(self):
            self.law = MathTex('F', '=', 'm', 'a')      # everything stored as self.NAME can be named in scene.json: "board:law"
            self.mass = self.law[2]                      # also a part of a formula: "board:mass"
            self.play(Write(self.law))
            cue(self, 'curve')                           # a moment with a name: ["board:curve", "look", "board:law"]

Graph, Vec, helper, support and PEN are the careful drawings of the cinema engine: arrow heads, book typeface, one width for each kind of line."""
import importlib.util, pathlib
from manim import *
_p = pathlib.Path(__file__).resolve().parents[2] / 'assets' / 'onuronon_cinema' / 'drawing.py'
_s = importlib.util.spec_from_file_location('onuronon_drawing', _p); _d = importlib.util.module_from_spec(_s); _s.loader.exec_module(_d); _d.book_font()
Graph, Vec, PEN, Circumscribe, around, helper, support = _d.Graph, _d.Vec, _d.PEN, _d.Circumscribe, _d.around, _d.helper, _d.support
# chalk on a dark board: five colours that stay apart, also for eyes that see red and green alike
CHALK = '#F4F1E6'; YELLOW_CHALK = '#FFD75E'; BLUE_CHALK = '#8FD0F2'; RED_CHALK = '#FF9C86'; GREEN_CHALK = '#A9DE8C'; PALE_CHALK = '#A9BDB2'


def cue(scene, name):
    """Gives this moment a name, so that people in the scene can act on it."""
    scene.__dict__.setdefault('_cues', {})[name] = scene.renderer.time


def wipe(scene, *what, run_time=None):
    """A sponge passes over these things (or over everything) and they are gone. In a scene somebody does it by hand: ["after", "wipe", "board"]; without a hand the sponge marks go over the board alone."""
    what = [m for m in (what or scene.mobjects) if len(m.get_all_points())]
    if not what: return
    g = Group(*what); a, b = g.get_corner(DL), g.get_corner(UR); box = [max(-7.05, a[0] - .3), max(-3.95, a[1] - .3), min(7.05, b[0] + .3), min(3.95, b[1] + .3)]
    t = scene.renderer.time; scene.wait(run_time or max(2.4, (box[2] - box[0]) * .5)); scene.__dict__.setdefault('_wipes', []).append([t, scene.renderer.time, [round(float(v), 3) for v in box]]); scene.remove(*what); scene.wait(.1)
