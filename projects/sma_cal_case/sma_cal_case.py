"""Screw-on cylinder case for an SMA calibration set: open, short and load
in both genders, a male-male and a female-female thru.

A round base with a pocket per piece and a thread around its outside; a lid
like a cup screws down over it. The pieces stand up above the base, so with
the lid off nothing is in the fingers' way. Males stand nut down in wide
pockets; females stand thread down in narrow ones, on their shoulder. Each
pocket is sunk so that every piece ends at the same height, just under the
lid: none can leave its pocket while the lid is on.

Frame: base's bottom at z = 0, lid closed on it. Base prints as modelled,
lid on its top; the thread's flanks are 45°, so no supports.
"""

import math
from dataclasses import dataclass
from functools import cached_property

from bd_warehouse.thread import Thread
from build123d import *

from cadlib import fonts
from cadlib.project import CheckFailed, Project, Render

# --- Pieces (mm). Generic sizes (8 mm hex bodies), not measured on a real kit. -------
# LID_GAP takes pieces up to that much taller; for an exact fit, measure and change these.
SMA_THREAD_D = 6.35  # female's outside thread, 1/4-36 UNS


@dataclass(frozen=True)
class Piece:
    letter: str
    gender: str  # "M": stands on its nut; "F": hangs on its shoulder, thread down
    height: float  # overall
    body_d: float = 9.3  # widest: an 8 mm hex across its corners is 9.24
    thread_l: float = 0.0  # females: bare thread below the shoulder

    @property
    def name(self) -> str:
        return f"{self.letter} {self.gender}"


# Counter-clockwise from the back: males on the left half, females on the right.
MALES = [Piece("O", "M", 14.0), Piece("S", "M", 14.0), Piece("L", "M", 17.0), Piece("T", "M", 23.2)]
FEMALES = [Piece("O", "F", 15.0, thread_l=7.0), Piece("S", "F", 15.0, thread_l=7.0),
           Piece("L", "F", 18.0, thread_l=7.0), Piece("T", "F", 18.0, thread_l=7.0)]

# --- Pockets ----------------------------------------------------------------------
STICK_OUT = 8.0  # every piece's top above the base: what the fingers grab
POCKET_CLEARANCE = 0.4  # on the diameter
TIP_ROOM = 0.5  # under a female's thread, so it rests on its shoulder
RING_R = 18.0  # pocket centres
FLOOR = 1.6  # under the deepest pocket
RIM = 1.0  # least wall, pocket to thread root and pocket to pocket

# --- Thread: trapezoid, 45° flanks ---------------------------------------------------
PITCH = 4.0
THREAD_DEPTH = 1.2
THREAD_TIP = 0.8  # crest width
THREAD_CLEARANCE = 0.3  # radial, and along the axis on each flank (uncalibrated)
LEAD_IN = 0.8  # chamfer

# --- Case -------------------------------------------------------------------------
FLANGE_H = 6.0  # the base's grip below the thread; the lid stops on it
LID_WALL = 2.8  # lid's thread root to the knurl's points
LID_TOP = 2.0
LID_GAP = 3.0  # pieces' tops to the lid: room for pieces taller than the generic sizes
KNURLS = 40  # diamonds around, lid and flange; about as tall as they are wide
KNURL_DEPTH = 1.0
KNURL_RIM = 1.0  # plain edge above and below the knurl, chamfered
RIM_CHAMFER = 0.4

# --- Letters ---------------------------------------------------------------------
LETTER_H = 4.0
LETTER_R = 10.2  # letters' centres, inside the ring of pockets
GENDER_X = 3.4  # M and F, either side of the dividing line
TEXT_DEPTH = 0.6  # 3 layers of 0.2: opaque in the second colour
BASE_RGB, TEXT_RGB = (0.12, 0.12, 0.12), (1.0, 1.0, 1.0)  # preview only: filaments are picked in the slicer

EPS = 0.01
UP = (Align.CENTER, Align.CENTER, Align.MIN)


def cyl(r: float, z0: float, z1: float) -> Part:
    return Pos(0, 0, z0) * Cylinder(r, z1 - z0, align=UP)


class SmaCalCase(Project):
    """Screw-on cylinder case for an SMA calibration set (O, S, L and thru, male and female)."""

    # --- sizes -------------------------------------------------------------------

    @cached_property
    def slots(self) -> list[tuple[Piece, float, float]]:
        """(piece, x, y)."""
        angles = [112.5 + 45 * i for i in range(4)] + [67.5 - 45 * i for i in range(4)]
        return [(p, RING_R * math.cos(math.radians(a)), RING_R * math.sin(math.radians(a)))
                for p, a in zip(MALES + FEMALES, angles)]

    @staticmethod
    def seat(p: Piece) -> float:
        """How deep the wide part of the pocket is: the body's bottom below the base's top."""
        return max(0.0, p.height - p.thread_l - STICK_OUT)

    def depth(self, p: Piece) -> float:
        return self.seat(p) + (p.thread_l + TIP_ROOM if p.gender == "F" else 0.0)

    def stands(self, p: Piece) -> float:
        """The piece's top above the base's top."""
        return p.height - p.thread_l - self.seat(p)

    @property
    def base_h(self) -> float:
        return max(self.depth(p) for p, _, _ in self.slots) + FLOOR

    @property
    def root_r(self) -> float:
        """Base's thread root: outside every pocket."""
        return RING_R + max(p.body_d for p, _, _ in self.slots) / 2 + POCKET_CLEARANCE / 2 + RIM

    @property
    def outer_r(self) -> float:
        return self.root_r + THREAD_DEPTH + THREAD_CLEARANCE + LID_WALL

    @property
    def ceiling(self) -> float:
        return self.base_h + max(self.stands(p) for p, _, _ in self.slots) + LID_GAP

    @property
    def total_h(self) -> float:
        return self.ceiling + LID_TOP

    # --- parts -------------------------------------------------------------------

    def knurled(self, z0: float, z1: float) -> Part:
        """Solid cylinder with a diamond knurl: pyramids between two sets of
        crossing grooves. Built as one polyhedron (cutting helical grooves
        is slow and fragile). Its faces are steep, so it prints upright."""
        low, high = self.outer_r - KNURL_DEPTH, self.outer_r
        n = KNURLS
        step = 2 * math.pi / n
        za, zb = z0 + KNURL_RIM, z1 - KNURL_RIM
        rows = max(1, round((zb - za) / (low * step)))
        half = (zb - za) / rows / 2

        def at(i: float, z: float, radius: float) -> Vector:
            a = (i % n) * step
            return Vector(radius * math.cos(a), radius * math.sin(a), z)

        faces = []

        def face(*pts: Vector) -> None:
            faces.append(Face(Wire.make_polygon(pts, close=True)))

        # Plain edges: chamfer and rim, n-sided like the knurl's ends.
        rings = [[(low - RIM_CHAMFER, z0), (low, z0 + RIM_CHAMFER), (low, za)],
                 [(low, zb), (low, z1 - RIM_CHAMFER), (low - RIM_CHAMFER, z1)]]
        for ring in rings:
            for (ra, a), (rb, b) in zip(ring, ring[1:]):
                for i in range(n):
                    face(at(i, a, ra), at(i + 1, a, ra), at(i + 1, b, rb), at(i, b, rb))
        for z in (z0, z1):
            face(*[at(i, z, low - RIM_CHAMFER) for i in range(n)])
        # Diamonds: row k is centred k half-heights up, every other row shifted half a diamond.
        for k in range(1, 2 * rows):
            z, shift = za + k * half, 0 if k % 2 else 0.5
            for i in range(n):
                c = i + shift
                corners = [at(c, z - half, low), at(c + 0.5, z, low), at(c, z + half, low), at(c - 0.5, z, low)]
                for p, q in zip(corners, corners[1:] + corners[:1]):
                    face(p, q, at(c, z, high))
        # Half diamonds at both ends stay flat, down at the grooves.
        for i in range(n):
            face(at(i, za, low), at(i + 1, za, low), at(i + 0.5, za + half, low))
            face(at(i, zb, low), at(i + 1, zb, low), at(i + 0.5, zb - half, low))
        return Part() + Solid(Shell(faces))

    @staticmethod
    def thread(apex_r: float, root_r: float, z0: float, z1: float) -> Part:
        t = Thread(apex_radius=apex_r, apex_width=THREAD_TIP, root_radius=root_r,
                   root_width=THREAD_TIP + 2 * THREAD_DEPTH, pitch=PITCH, length=z1 - z0,
                   end_finishes=("fade", "fade"), mode=Mode.PRIVATE)
        return Pos(0, 0, z0) * t

    def pocket(self, p: Piece) -> Part:
        """Cutter, the base's top at z = 0."""
        r = (p.body_d + POCKET_CLEARANCE) / 2
        cut = Part()
        if self.seat(p) > 0:
            cut += cyl(r, -self.seat(p), 1)
        if p.gender == "F":
            r = (SMA_THREAD_D + POCKET_CLEARANCE) / 2
            cut += cyl(r, -self.depth(p), 1)
        # Lead-in at the top.
        return cut + Pos(0, 0, -0.5) * Cone(r if self.seat(p) == 0 else (p.body_d + POCKET_CLEARANCE) / 2,
                                            (r if self.seat(p) == 0 else (p.body_d + POCKET_CLEARANCE) / 2) + 0.5,
                                            0.5 + EPS, align=UP)

    @cached_property
    def letters(self) -> Sketch:
        def text(s: str, h: float, x: float, y: float) -> Sketch:
            t = Text(s, h * 1.4, font_path=fonts.path("Noto Sans", "Bold"), align=None)
            c = t.bounding_box()  # centre on the ink, cap height = h
            return Pos(x, y) * scale(Pos(-c.center().X, -c.center().Y) * t, h / c.size.Y)

        k = LETTER_R / RING_R
        out = [text(p.letter, LETTER_H, x * k, y * k) for p, x, y in self.slots]
        out += [text("M", LETTER_H, -GENDER_X, 0), text("F", LETTER_H, GENDER_X, 0)]
        return Sketch() + out + Rectangle(0.6, 2 * RING_R)

    @cached_property
    def base(self) -> Part:
        h = self.base_h
        core = chamfer(cyl(self.root_r, FLANGE_H - 1, h).edges().group_by(Axis.Z)[-1], LEAD_IN)
        body = self.knurled(0, FLANGE_H) + core
        body += self.thread(self.root_r + THREAD_DEPTH, self.root_r, FLANGE_H + 0.4, h - LEAD_IN)
        for p, x, y in self.slots:
            body -= Pos(x, y, h) * self.pocket(p)
        return body - Pos(0, 0, h - TEXT_DEPTH) * extrude(self.letters, TEXT_DEPTH + 1)

    @cached_property
    def inlay(self) -> Part:
        """The letters and the line in the second colour, filling the engraving flush."""
        return Pos(0, 0, self.base_h - TEXT_DEPTH) * extrude(self.letters, TEXT_DEPTH)

    @cached_property
    def lid_closed(self) -> Part:
        """The lid screwed down."""
        c, z1 = THREAD_CLEARANCE, self.ceiling
        root = self.root_r + THREAD_DEPTH + c
        body = self.knurled(FLANGE_H, self.total_h)
        # Bore, one revolved profile: lead-in, threaded part, 45° in to the plain bore above.
        crest = self.root_r + c
        z0, top = FLANGE_H, self.base_h
        pts = [(0, z0 - 1), (root + LEAD_IN + 1, z0 - 1), (root, z0 + LEAD_IN), (root, top),
               (crest, top + root - crest), (crest, z1), (0, z1)]
        body -= revolve(Plane.XZ * Polygon(*pts, align=None), Axis.Z)
        thread = self.thread(crest, root, z0 + LEAD_IN, top - 0.4)
        return body + Rot(0, 0, self.phase) * thread

    @property
    def phase(self) -> float:
        """Turn that puts the lid's ridge midway between the base's (both helices start at angle 0)."""
        shift = (LEAD_IN - 0.4) / PITCH  # the lid's thread starts this much higher
        return 360 * (shift + 0.5)

    def solid(self, p: Piece) -> Part:
        """The piece, simplified, body's bottom at z = 0."""
        body = cyl(p.body_d / 2, 0, p.height - p.thread_l)
        return body + cyl(SMA_THREAD_D / 2, -p.thread_l, EPS) if p.gender == "F" else body

    @cached_property
    def pieces(self) -> list[Part]:
        return [Pos(x, y, self.base_h - self.seat(p)) * self.solid(p) for p, x, y in self.slots]

    # --- project -----------------------------------------------------------------

    def build(self) -> Part:
        return self.base

    def extra_parts(self):
        return [("lid", Pos(0, 0, self.total_h) * Rot(180, 0, 0) * self.lid_closed, 1)]

    def colours(self):
        return [("base", self.base, BASE_RGB), ("letters", self.inlay, TEXT_RGB)]

    def check(self) -> None:
        def hits(a: Part, b: Part) -> float:
            c = a & b
            return c.volume if c is not None else 0.0

        problems = []
        lid, base = self.lid_closed, self.base
        if (v := hits(lid, base)) > 1e-2:
            problems.append(f"lid's thread runs into the base's ({v:.2f} mm³)")
        for turn in (90, 360):  # unscrewing: up a lead per turn
            if (v := hits(Pos(0, 0, PITCH * turn / 360) * Rot(0, 0, turn) * lid, base)) > 1e-2:
                problems.append(f"lid jams {turn}° open ({v:.2f} mm³)")
        if hits(Pos(0, 0, 1.0) * lid, base) < 5:
            problems.append("lid pulls straight off: the threads don't engage")
        if hits(self.inlay, base) > 1e-3:
            problems.append("the letters' inlay overlaps the base")
        if abs(hits(self.inlay, cyl(self.root_r, 0, self.base_h)) - self.inlay.volume) > 1e-3 or any(
                hits(self.inlay, Pos(x, y, self.base_h) * self.pocket(p)) > 1e-3 for p, x, y in self.slots):
            problems.append("a letter runs into a pocket or off the base")
        turns = (self.base_h - LEAD_IN - FLANGE_H - 0.4) / PITCH
        if turns < 1.5:
            problems.append(f"only {turns:.1f} turns of thread: raise FLOOR or lower FLANGE_H")
        # Lid's wall at its thinnest: thread root to the grooves, on the flats of the n-sided rim.
        wall = (self.outer_r - KNURL_DEPTH) * math.cos(math.pi / KNURLS) - (self.root_r + THREAD_DEPTH + THREAD_CLEARANCE)
        if wall < 1.6:
            problems.append(f"lid only {wall:.2f} mm thick between thread and knurl: raise LID_WALL")
        gap = 2 * RING_R * math.sin(math.pi / len(self.slots))
        for (p, *_), piece in zip(self.slots, self.pieces):
            if hits(piece, base) + hits(piece, lid) > 1e-2:
                problems.append(f"{p.name} doesn't fit")
            lift = self.ceiling - self.base_h - self.stands(p)
            if lift > self.depth(p) - 2:
                problems.append(f"{p.name} can leave its pocket: lifts {lift:.1f} of {self.depth(p):.1f} mm")
            if p.body_d + POCKET_CLEARANCE + RIM > gap:
                problems.append(f"{p.name} too wide for the ring: raise RING_R")
        if problems:
            raise CheckFailed("; ".join(problems))
        print(f"case Ø{2 * self.outer_r:.1f} x {self.total_h:.1f} mm; base {self.base_h:.1f} mm, "
              f"{turns:.1f} turns of thread; {gap - max(p.body_d for p, *_ in self.slots):.1f} mm between pieces; "
              f"generic piece sizes, up to {LID_GAP:.1f} mm taller fits")

    def preview(self):
        return [("base", self.base, 1.0), ("letters", self.inlay, 1.0), ("lid", self.lid_closed, 0.3)] + [
            (p.name, s, 1.0) for (p, *_), s in zip(self.slots, self.pieces)]

    def renders(self) -> list[Render]:
        back = Box(200, 200, 200, align=(Align.CENTER, Align.MIN, Align.CENTER))
        cut = Pos(0, self.slots[1][2], 0) * back  # through the second row's pockets
        view = (0.0, -1.2, 1.3)
        return [
            Render("render.svg", [self.base, *self.pieces, Pos(0, 0, 28) * self.lid_closed], (-0.5, -1.4, 0.7),
                   width_px=520),
            Render("render_top.svg", self.base, (0, 0, 1), (0, 1, 0)),
            Render("render_base.svg", self.base, view),
            Render("render_section.svg", [s & cut for s in (self.base, self.lid_closed)]
                   + [s for s in (p & cut for p in self.pieces) if s], (0, -1, 0), width_px=640),
        ]


if __name__ == "__main__":
    SmaCalCase.main()
