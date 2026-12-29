"""Round case with a screw-on lid: a base that holds things in its top face,
and a cup-shaped lid that screws down over them. Knurled outside.

``ScrewCase`` makes the two shells; a project cuts its pockets into the base
and engraves its labels:

    case = ScrewCase(neck_r=23.85, base_h=16.8, room=11)
    base = case.base - pockets          # base's top at z = base_h
    lid = case.lid - case.title("SMA", "CAL", "KIT")
    problems = case.problems(base, lid)
    case.lid_print * lid                # on its top, to print

Everything within ``neck_r`` of the axis is free for pockets (keep a wall),
from the floor to ``base_h``, and ``room`` above it under the closed lid.

Style and thread follow a bit box the owner printed and likes (MakerWorld
1491936): flat-topped diamond knurl between smooth, slightly proud rims, a
3 mm pitch 60° thread, 0.25 mm radial clearance. The geometry is our own.

Frame: base's bottom at z = 0, lid closed on it.
"""

import math
from dataclasses import dataclass
from functools import cached_property

from bd_warehouse.thread import Thread
from build123d import *

from cadlib import fonts

_UP = (Align.CENTER, Align.CENTER, Align.MIN)


def cyl(r: float, z0: float, z1: float) -> Part:
    return Pos(0, 0, z0) * Cylinder(r, z1 - z0, align=_UP)


def overlap(a: Part, b: Part) -> float:
    c = a & b
    return c.volume if c is not None else 0.0


def label(s: str, h: float, x: float = 0.0, y: float = 0.0) -> Sketch:
    """Bold capitals ``h`` tall, centred on their ink at (x, y)."""
    t = Text(s, h * 1.4, font_path=fonts.path("Noto Sans", "Bold"), align=None)
    c = t.bounding_box()
    return Pos(x, y) * scale(Pos(-c.center().X, -c.center().Y) * t, h / c.size.Y)


@dataclass(frozen=True)
class ScrewCase:
    neck_r: float  # base's thread root: the pockets go inside it
    base_h: float  # base, bottom to top face
    room: float  # above the base's top face, under the closed lid

    # Thread: 60°, like a coarse metric one.
    pitch: float = 3.0
    thread_depth: float = 1.72
    thread_tip: float = 0.42  # crest width
    clearance: float = 0.25  # radial
    neck_h: float = 8.0  # threaded neck above the grip
    lead_in: float = 0.8  # chamfer
    thread_start: float = 0.4  # base's thread above the grip

    # Shell.
    wall: float = 3.1  # lid's thread root to the rims' outside
    lid_top: float = 2.0
    knurls: int | None = None  # diamonds around; None: about 5 mm wide
    knurl_h: float = 2.5  # a diamond's height, about
    knurl_depth: float = 0.75
    knurl_flat: float = 0.55  # flat top, as a share of the diamond
    rim_h: float = 1.5  # smooth rims: both ends and the seam
    rim_proud: float = 0.5  # rims stand out past the knurl
    edge_r: float = 1.0  # rounded outer edges, top and bottom

    text_depth: float = 0.6  # title: 3 layers of 0.2, opaque in a second colour

    # --- sizes -------------------------------------------------------------------

    @property
    def grip_h(self) -> float:
        """The base's knurled part, below the thread; the lid stops on it."""
        return self.base_h - self.neck_h

    @property
    def lid_root_r(self) -> float:
        return self.neck_r + self.thread_depth + self.clearance

    @property
    def outer_r(self) -> float:
        return self.lid_root_r + self.wall

    @property
    def groove_r(self) -> float:
        """Bottom of the knurl's grooves."""
        return self.outer_r - self.rim_proud - self.knurl_depth

    @property
    def n_knurls(self) -> int:
        return self.knurls or round(2 * math.pi * self.outer_r / 5)

    @property
    def ceiling(self) -> float:
        return self.base_h + self.room

    @property
    def total_h(self) -> float:
        return self.ceiling + self.lid_top

    @property
    def turns(self) -> float:
        """Threaded length of the neck, in turns."""
        return (self.neck_h - self.lead_in - self.thread_start) / self.pitch

    @property
    def lid_print(self) -> Location:
        """Closed lid -> print orientation, on its top."""
        return Pos(0, 0, self.total_h) * Rot(180, 0, 0)

    # --- parts -------------------------------------------------------------------

    @cached_property
    def base(self) -> Part:
        """Solid base with the thread round its neck: cut pockets into it."""
        core = chamfer(cyl(self.neck_r, self.grip_h - 1, self.base_h).edges().group_by(Axis.Z)[-1], self.lead_in)
        body = self.grip(0, self.grip_h, round_bottom=True) + core
        return body + self._thread(self.neck_r + self.thread_depth, self.neck_r,
                                   self.grip_h + self.thread_start, self.base_h - self.lead_in)

    @cached_property
    def lid(self) -> Part:
        """The lid, screwed down."""
        z0, top, z1 = self.grip_h, self.base_h, self.ceiling
        root, crest = self.lid_root_r, self.neck_r + self.clearance
        # Bore, one revolved profile: lead-in, threaded part, 45° in to the plain bore above.
        pts = [(0, z0 - 1), (root + self.lead_in + 1, z0 - 1), (root, z0 + self.lead_in), (root, top),
               (crest, top + root - crest), (crest, z1), (0, z1)]
        body = self.grip(z0, self.total_h, round_bottom=False)
        body -= revolve(Plane.XZ * Polygon(*pts, align=None), Axis.Z)
        # Both helices start at angle 0: turn the lid's ridge to midway between the base's.
        phase = 360 * ((self.lead_in - self.thread_start) / self.pitch + 0.5)
        return body + Rot(0, 0, phase) * self._thread(crest, root, z0 + self.lead_in, top - 0.4)

    def title(self, *lines: str, h: float = 9.0, spacing: float = 1.45) -> Part:
        """Text in the closed lid's top face, flush: cut it from the lid, and
        print it as the second colour (or leave it engraved)."""
        n = len(lines)
        sk = Sketch() + [label(s, h, 0, ((n - 1) / 2 - i) * h * spacing) for i, s in enumerate(lines)]
        return Pos(0, 0, self.total_h - self.text_depth) * extrude(sk, self.text_depth)

    def _thread(self, apex_r: float, root_r: float, z0: float, z1: float) -> Part:
        root_w = self.thread_tip + 2 * self.thread_depth * math.tan(math.radians(30))
        return Pos(0, 0, z0) * Thread(
            apex_radius=apex_r, apex_width=self.thread_tip, root_radius=root_r, root_width=root_w,
            pitch=self.pitch, length=z1 - z0, end_finishes=("fade", "fade"), mode=Mode.PRIVATE)

    def grip(self, z0: float, z1: float, round_bottom: bool) -> Part:
        """Solid knurled cylinder with a smooth rim at each end; the rim on
        the outside of the case is rounded, the one on the seam sharp."""
        o, low = self.outer_r, self.groove_r
        slope = o - low + 1  # 45° from the rim into the knurl: no overhanging ledge
        rim = Plane.XZ * Polygon((0, 0), (o, 0), (o, self.rim_h), (o - slope, self.rim_h + slope), (0, self.rim_h + slope), align=None)
        sharp = revolve(rim, Axis.Z)
        rounded = fillet(sharp.edges().group_by(Axis.Z)[0], self.edge_r)
        bottom, top = (rounded, sharp) if round_bottom else (sharp, rounded)
        return self.knurl(z0 + self.rim_h, z1 - self.rim_h) + Pos(0, 0, z0) * bottom + Pos(0, 0, z1) * Rot(180, 0, 0) * top

    def knurl(self, za: float, zb: float) -> Part:
        """Solid cylinder with a diamond knurl: flat-topped diamonds between two
        sets of crossing V grooves. One polyhedron: cutting helical grooves
        is slow and fragile."""
        n, low = self.n_knurls, self.groove_r
        half_a = math.pi / n
        rows = max(1, round((zb - za) / self.knurl_h))
        half_z = (zb - za) / rows / 2

        def at(i: float, z: float) -> Vector:
            """Groove crossing."""
            a = (i % n) * 2 * half_a
            return Vector(low * math.cos(a), low * math.sin(a), z)

        faces = []

        def face(*pts: Vector) -> None:
            faces.append(Face(Wire.make_polygon(pts, close=True)))

        for k in range(1, 2 * rows):  # row k is centred k half-heights up, every other row shifted half a diamond
            z, shift = za + k * half_z, 0 if k % 2 else 0.5
            for i in range(n):
                c = i + shift
                corners = [at(c, z - half_z), at(c + 0.5, z), at(c, z + half_z), at(c - 0.5, z)]
                # The top: the corners shrunk about the axis point on their level and moved out;
                # each flank's two long edges stay parallel, so it is planar.
                out = Vector(math.cos(c * 2 * half_a), math.sin(c * 2 * half_a), 0)
                centre = out * low + Vector(0, 0, z)
                top = [centre + (p - centre) * self.knurl_flat + out * self.knurl_depth for p in corners]
                for j in range(4):
                    m = (j + 1) % 4
                    face(corners[j], corners[m], top[m], top[j])
                face(top[0], top[1], top[2])  # folded along the middle, following the cylinder
                face(top[0], top[2], top[3])
        for i in range(n):  # half diamonds at both ends stay down at the grooves, under the rims' slopes
            face(at(i, za), at(i + 1, za), at(i + 0.5, za + half_z))
            face(at(i, zb), at(i + 1, zb), at(i + 0.5, zb - half_z))
        for z in (za, zb):
            face(*[at(i, z) for i in range(n)])
        return Part() + Solid(Shell(faces))

    # --- check -------------------------------------------------------------------

    def problems(self, base: Part | None = None, lid: Part | None = None) -> list[str]:
        """What makes the case unusable; ``base`` and ``lid`` with the
        project's own cuts (default: the bare shells)."""
        base, lid = base or self.base, lid or self.lid
        out = []
        for turn in (0, 90, 360):  # unscrewing: up a pitch per turn
            if (v := overlap(Pos(0, 0, self.pitch * turn / 360) * Rot(0, 0, turn) * lid, base)) > 1e-2:
                out.append(f"lid jams {turn}° open ({v:.2f} mm³)")
        # Pulled straight up half a pitch, ridge must meet ridge over most of a turn.
        ridge = 2 * math.pi * self.neck_r * (self.thread_depth - self.clearance) * self.thread_tip
        if (v := overlap(Pos(0, 0, self.pitch / 2) * lid, base)) < 0.75 * ridge:
            out.append(f"threads barely engage ({v:.0f} mm³, want {0.75 * ridge:.0f}): raise neck_h")
        if self.grip_h < 2 * self.rim_h + self.knurl_h:
            out.append(f"base's grip only {self.grip_h:.1f} mm high: raise base_h or lower neck_h")
        # Lid's wall at its thinnest: thread root to the grooves, on the flats of the knurl's polygon.
        if (w := self.groove_r * math.cos(math.pi / self.n_knurls) - self.lid_root_r) < 1.6:
            out.append(f"lid only {w:.2f} mm thick between thread and knurl: raise wall")
        return out
