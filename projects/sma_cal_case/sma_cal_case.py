"""Screw-on cylinder case for an SMA calibration set: open, short and load
in both genders, a male-male and a female-female thru.

A knurled base with a pocket per piece and a lid that screws down over it
(``cadlib.screw_case``). The pieces stand up above the base, so with the lid
off nothing is in the fingers' way. Males stand nut down in hex pockets;
females stand thread down in narrow ones, on the thread's end. Each pocket is
sunk so that every piece ends at the same height, just under the lid: none
can leave its pocket while the lid is on.

Frame: base's bottom at z = 0, lid closed on it. Base prints as modelled,
lid on its top.
"""

import math
from dataclasses import dataclass
from functools import cached_property

from build123d import *

from cadlib.project import CheckFailed, Project, Render
from cadlib.screw_case import ScrewCase, cyl, label, overlap

# --- Pieces (mm). Heights measured on the owner's kit (2026-12-30). -------------------
# O and S: a nut shape (males: nothing else; females: thread, then the nut shape).
# Thrus: two nut shapes back to back; two threads with a nut shape between.
# Loads: nut or thread, then a 7.4 mm cylinder. All nut shapes are 8 mm hex (owner). Only thread_l is assumed.
NUT_AF = 8.0  # SMA nut, across flats
SMA_THREAD_D = 6.35  # female's outside thread, 1/4-36 UNS


@dataclass(frozen=True)
class Piece:
    letter: str
    gender: str  # "M": stands on its nut; "F": stands on its thread
    height: float  # overall
    body_d: float = 9.3  # widest: an 8 mm hex across its corners is 9.24
    thread_l: float = 0.0  # females: bare thread below the shoulder
    nut_l: float | None = None  # males: the lower nut's length, if another one sits on it

    @property
    def name(self) -> str:
        return f"{self.letter} {self.gender}"


# Counter-clockwise from the back: males on the left half, females on the right.
MALES = [Piece("O", "M", 12.0), Piece("S", "M", 12.0), Piece("L", "M", 17.8), Piece("T", "M", 17.4, nut_l=8.7)]
FEMALES = [Piece("O", "F", 16.2, thread_l=7.0), Piece("S", "F", 16.2, thread_l=7.0),
           Piece("L", "F", 17.82, body_d=7.4, thread_l=7.0), Piece("T", "F", 19.51, thread_l=7.0)]

# --- Pockets ----------------------------------------------------------------------
STICK_OUT = 8.0  # every piece's top above the base: what the fingers grab
POCKET_CLEARANCE = 0.2  # on the diameter; printed at 0.4: fits, a bit loose (owner)
SHOULDER_ROOM = 2.0  # under a female's shoulder: it stands on its thread's end, even if that is this much shorter than thread_l
RING_R = 18.0  # pocket centres
FLOOR = 2.1  # under the deepest pocket
NUT_CLEARANCE = 0.5  # males' hex pockets, across the flats; printed at 0.2: friction fit, hard to pull out (owner)
NUT_ROOM = 0.7  # male thru: its hex pocket ends this much below the upper nut, which can be turned any way
RIM = 1.0  # least wall, pocket to thread root and pocket to pocket

# --- Lid ---------------------------------------------------------------------------
LID_GAP = 1.5  # pieces' tops to the lid; the shortest males stand only 4 mm deep
TITLE = ("SMA", "CAL", "KIT")

# --- Letters ---------------------------------------------------------------------
LETTER_H = 4.0
LETTER_R = 10.2  # letters' centres, inside the ring of pockets
GENDER_X = 3.4  # M and F, either side of the dividing line
TEXT_DEPTH = 0.6  # 3 layers of 0.2: opaque in the second colour
BASE_RGB, TEXT_RGB = (0.12, 0.12, 0.12), (1.0, 1.0, 1.0)  # preview only: filaments are picked in the slicer

EPS = 0.01
UP = (Align.CENTER, Align.CENTER, Align.MIN)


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
    def depth(p: Piece) -> float:
        """Pocket's floor below the base's top; the piece stands on it."""
        return p.height - STICK_OUT

    def seat(self, p: Piece) -> float:
        """How deep the pocket's wide part (the body's) is."""
        return self.depth(p) if p.gender == "M" else max(0.0, self.depth(p) - p.thread_l + SHOULDER_ROOM)

    @property
    def base_h(self) -> float:
        return max(self.depth(p) for p, _, _ in self.slots) + FLOOR

    @cached_property
    def case(self) -> ScrewCase:
        widest = max(p.body_d for p, _, _ in self.slots)
        return ScrewCase(neck_r=RING_R + widest / 2 + POCKET_CLEARANCE / 2 + RIM, base_h=self.base_h,
                         room=STICK_OUT + LID_GAP)

    # --- parts -------------------------------------------------------------------

    @staticmethod
    def nut(x: float, y: float, clearance: float = 0.0, turn: float = 0.0) -> Sketch:
        """SMA nut's hex for the pocket at (x, y), centred at the origin, a flat facing the case's wall."""
        angle = math.degrees(math.atan2(y, x)) + 30 + turn
        return Sketch() + RegularPolygon((NUT_AF + clearance) / 2, 6, major_radius=False, rotation=angle)

    def pocket(self, p: Piece, x: float, y: float) -> Part:
        """Cutter for the pocket at (x, y), centred at the origin, the base's top at z = 0."""
        d = self.depth(p)
        wide = (p.body_d + (NUT_CLEARANCE if p.gender == "M" else POCKET_CLEARANCE)) / 2
        if p.gender == "M" and p.nut_l is None:
            hexagon = self.nut(x, y, NUT_CLEARANCE)
            return Pos(0, 0, -d) * extrude(hexagon, d + 1) + Pos(0, 0, -0.5) * extrude(hexagon, 0.5 + EPS, taper=-45)
        if p.gender == "M":
            hex_h = min(d, p.nut_l - NUT_ROOM)
            cut = Pos(0, 0, -d) * extrude(self.nut(x, y, NUT_CLEARANCE), hex_h) + cyl(wide, hex_h - d - EPS, 1)
        else:
            cut = cyl(wide, -self.seat(p), 1) + cyl((SMA_THREAD_D + POCKET_CLEARANCE) / 2, -d, 1)
        return cut + Pos(0, 0, -0.5) * Cone(wide, wide + 0.5, 0.5 + EPS, align=UP)

    @cached_property
    def title(self) -> Part:
        return self.case.title(*TITLE)

    @cached_property
    def letters(self) -> Sketch:
        k = LETTER_R / RING_R
        out = [label(p.letter, LETTER_H, x * k, y * k) for p, x, y in self.slots]
        out += [label("M", LETTER_H, -GENDER_X, 0), label("F", LETTER_H, GENDER_X, 0)]
        return Sketch() + out + Rectangle(0.6, 2 * RING_R)

    @cached_property
    def base(self) -> Part:
        body = self.case.base
        for p, x, y in self.slots:
            body -= Pos(x, y, self.base_h) * self.pocket(p, x, y)
        return body - self.inlay

    @cached_property
    def inlay(self) -> Part:
        """The letters and the line in the second colour, filling the engraving flush."""
        return Pos(0, 0, self.base_h - TEXT_DEPTH) * extrude(self.letters, TEXT_DEPTH)

    @cached_property
    def lid(self) -> Part:
        """Screwed down. Plain top: the title is only in the two-colour 3MF.
        Engraved, it would be bridged over when printed (the lid's top is on
        the bed), which looks bad."""
        return self.case.lid

    @cached_property
    def lid_titled(self) -> Part:
        """The lid less the title, which fills the gap flush in the second colour."""
        return self.lid - self.title

    def solid(self, p: Piece, x: float, y: float) -> Part:
        """The piece, simplified, standing at z = 0, as it sits at (x, y)."""
        if p.gender == "F":
            return cyl(p.body_d / 2, p.thread_l, p.height) + cyl(SMA_THREAD_D / 2, 0, p.thread_l + EPS)
        if p.nut_l is None:
            return Part() + extrude(self.nut(x, y), p.height)
        # The upper nut turned to the worst angle: corners over the lower one's flats.
        return extrude(self.nut(x, y), p.nut_l + EPS) + Pos(0, 0, p.nut_l) * extrude(self.nut(x, y, turn=30), p.height - p.nut_l)

    @cached_property
    def pieces(self) -> list[Part]:
        return [Pos(x, y, self.base_h - self.depth(p)) * self.solid(p, x, y) for p, x, y in self.slots]

    # --- project -----------------------------------------------------------------

    def build(self) -> Part:
        return self.base

    def extra_parts(self):
        return [("lid", self.case.lid_print * self.lid, 1)]

    def colours(self):
        return [("base", self.base, BASE_RGB), ("letters", self.inlay, TEXT_RGB)]

    def extra_colours(self):
        return {"lid": [("lid", self.case.lid_print * self.lid_titled, BASE_RGB), ("title", self.case.lid_print * self.title, TEXT_RGB)]}

    def check(self) -> None:
        base, lid, case = self.base, self.lid, self.case
        problems = case.problems(base, lid)
        if overlap(self.inlay, base) > 1e-3:
            problems.append("the letters' inlay overlaps the base")
        if abs(overlap(self.inlay, cyl(case.neck_r - case.lead_in, 0, self.base_h)) - self.inlay.volume) > 1e-3 or any(
                overlap(self.inlay, Pos(x, y, self.base_h) * self.pocket(p, x, y)) > 1e-3 for p, x, y in self.slots):
            problems.append("a letter runs into a pocket or off the base")
        gap = 2 * RING_R * math.sin(math.pi / len(self.slots))
        for (p, *_), piece in zip(self.slots, self.pieces):
            if overlap(piece, base) + overlap(piece, lid) > 1e-2:
                problems.append(f"{p.name} doesn't fit")
            lift = LID_GAP
            if lift > self.depth(p) - 2:
                problems.append(f"{p.name} can leave its pocket: lifts {lift:.1f} of {self.depth(p):.1f} mm")
            if p.body_d + POCKET_CLEARANCE + RIM > gap:
                problems.append(f"{p.name} too wide for the ring: raise RING_R")
        if problems:
            raise CheckFailed("; ".join(problems))
        print(f"case Ø{2 * case.outer_r:.1f} x {case.total_h:.1f} mm; base {self.base_h:.1f} mm, "
              f"{case.turns:.1f} turns of thread; {gap - max(p.body_d for p, *_ in self.slots):.1f} mm between pieces; "
              f"sized for the owner's kit")

    def preview(self):
        return [("base", self.base, 1.0), ("letters", self.inlay, 1.0), ("lid", self.lid_titled, 0.3), ("title", self.title, 1.0)] + [
            (p.name, s, 1.0) for (p, *_), s in zip(self.slots, self.pieces)]

    def renders(self) -> list[Render]:
        back = Box(200, 200, 200, align=(Align.CENTER, Align.MIN, Align.CENTER))
        cut = Pos(0, self.slots[1][2], 0) * back  # through the second row's pockets
        view = (0.0, -1.2, 1.3)
        return [
            Render("render.svg", [self.base, *self.pieces, Pos(0, 0, 28) * self.lid_titled], (-0.5, -1.4, 0.7),
                   width_px=520),
            Render("render_top.svg", self.base, (0, 0, 1), (0, 1, 0)),
            Render("render_base.svg", self.base, view),
            Render("render_section.svg", [s & cut for s in (self.base, self.lid_titled)]
                   + [s for s in (p & cut for p in self.pieces) if s], (0, -1, 0), width_px=640),
        ]


if __name__ == "__main__":
    SmaCalCase.main()
