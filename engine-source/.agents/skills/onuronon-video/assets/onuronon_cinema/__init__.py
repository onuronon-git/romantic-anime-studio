"""Onuronon cinema engine: Manim mathematics filmed by a real camera in 3D space. Guide: references/cinema.md
    from onuronon_cinema import *          # brings Manim with it"""
from manim import *
from .camera import Camera
from .moves import EASES, MOVES, Pass, influence, speed_graph
from .solids import (Ball, Box, Car, Drive, Dust, Extrude, Film, Floor, Heights, MATERIALS, Mesh, Model, Reveal, Ring, Rod, Screen, Sheet, Tube, Way, Wheel, lathe, loft)
from .vehicles import Bicycle, Boat, Bus, Coach, Fly, Plane, Rocket, Sail, Steam, Track, Train, Truck, Vehicle, fuse
from .fluids import Fire, Jet, Smoke, Spray, Stream, Water
from .optics import GLASSES, Lens, Ray, index, light, rays, snell, spectrum
from .people import LookAt, Person, PointAt, Relax, Walk, Wave
from .motion import (Blur, Glow, Null, Pulse, Spark, TextIn, TextOut, Trim, Wire, arrive, blend, blurred, curve, glow, grow_from, leave, letters, link, mask, overshoot, repeat, mirrored, shadow, spring, swing, turn_animation_into_updater, turning, unmask, wiggle)
from .appear import Appear, Leave
from .drawing import PEN, Circumscribe, Graph, Vec, around, helper, stacked, support
from .layers import Layer, LayerScene, svg
from .scene import Board, CinemaScene, LOOKS, Stop
