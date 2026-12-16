"""Showcase of cadlib's mint tin: closed, and open with a slot-plate organiser.

The organiser is the slot_plates system scaled down: a one-piece ring lines
the tin's base and carries a T-slot at every grid line; plates slide into it
from above and meet at stubs. The pitch follows from the tin's inside size.

A demo, not a fitted insert: the tin's inside wasn't scanned (see README).
"""

from dataclasses import replace
from functools import cached_property
from math import floor

from build123d import *
from build123d import Shape

from cadlib.project import CheckFailed, Project, Render
from cadlib.slots import SlotSystem
from cadlib.tins import MINTS

TIN = MINTS
CLEARANCE = 0.5  # per side, ring to the tin's inside
HEIGHT = 18.0  # printed: the lid closes over it (closed tin is 20.7 outside)
NX, NY = 5, 3  # cells
OPEN = 110  # degrees the lid is opened in the pictures
CHAMFER = 0.4  # ring's outer bottom edge: the tin's floor is rounded into its walls

# Walls: (start node), direction, units. Split where another wall meets it.
LAYOUT = [
    ((0, 2), "x", 2), ((2, 2), "x", 2), ((4, 2), "x", 1),
    ((2, 0), "y", 2), ((2, 2), "y", 1), ((4, 0), "y", 2),
]

_MINI = SlotSystem(height=HEIGHT, t=1.2, head_w=3.0, head_d=1.2, lip=0.8, wall=0.8,
                   clearance=0.15)  # 0.05 (full-size slot_plates) needed a mallet here
RING_L = TIN.inner_l - 2 * CLEARANCE
RING_W = TIN.inner_w - 2 * CLEARANCE


def _span(size: float) -> float:
    """Longest node-to-node span in a ring `size` long: the nodes sit past
    the slot faces, so it is a bit more than the ring itself."""
    return size - 2 * _MINI.slot_depth + 2 * _MINI.half


# Largest pitch (to 0.1 mm) that fits both ways; the direction with room to
# spare gets a thicker ring wall.
PITCH = floor(10 * min(_span(RING_L) / NX, _span(RING_W) / NY)) / 10
SLOTS = replace(_MINI, pitch=PITCH)
FACE_X = NX * PITCH / 2 - SLOTS.half  # the ring's inner faces
FACE_Y = NY * PITCH / 2 - SLOTS.half


def node(i: int, j: int) -> tuple[float, float]:
    return (i - NX / 2) * PITCH, (j - NY / 2) * PITCH


def ring() -> Part:
    outline = TIN.insert_outline(CLEARANCE)
    body = chamfer(extrude(outline, amount=HEIGHT).edges().group_by(Axis.Z)[0], CHAMFER)
    r = TIN.inner_r - CLEARANCE - SLOTS.slot_depth  # concentric corners: even wall
    body -= extrude(RectangleRounded(2 * FACE_X, 2 * FACE_Y, r), amount=HEIGHT)
    for j in range(1, NY):
        body -= SLOTS.slot(node(0, j), 0) + SLOTS.slot(node(NX, j), 180)
    for i in range(1, NX):
        body -= SLOTS.slot(node(i, 0), 90) + SLOTS.slot(node(i, NY), -90)
    return body


class MintTin(Project):
    """Mint tin showcase. Main part: the closed tin (solid); the hollow base
    and lid and the organiser's pieces are extra parts."""

    def build(self) -> Part:
        return TIN.closed()

    @cached_property
    def ring(self) -> Part:
        return ring()

    @cached_property
    def layout(self) -> dict[str, Part]:
        return SLOTS.assemble(LAYOUT, node, lambda i, j: 0 < i < NX and 0 < j < NY)

    def extra_parts(self) -> list[tuple[str, Part, int]]:
        stubs = sum(k.startswith("stub") for k in self.layout)
        lengths = [n for *_, n in LAYOUT]
        lid = Pos(0, 0, TIN.height) * Rot(180, 0, 0) * TIN.lid()  # top down
        return ([("base", TIN.base(), 1), ("lid", lid, 1), ("ring", self.ring, 1), ("stub", SLOTS.stub(), stubs)]
                + [(f"plate_{n}", SLOTS.plate(n), lengths.count(n)) for n in sorted(set(lengths))])

    @cached_property
    def organiser(self) -> dict[str, Part]:
        """Ring, plates and stubs standing on the tin's floor."""
        return {k: Pos(0, 0, TIN.sheet) * p for k, p in {"ring": self.ring, **self.layout}.items()}

    def preview(self) -> list[tuple[str, Shape, float]]:
        closed = Pos(-TIN.rim_l - 20, 0, 0) * self.part
        return ([("closed", closed, 1.0), ("base", TIN.base(), 1.0), ("lid", TIN.lid(OPEN), 1.0)]
                + [(k, p, 1.0) for k, p in self.organiser.items()])

    def renders(self) -> list[Render]:
        view = (-0.6, -1.0, 0.9)
        tin = [TIN.base(), TIN.lid(OPEN)]
        return [Render("render_closed.svg", self.part, direction=view),
                Render("render_open.svg", tin, direction=view),
                Render("render_organiser.svg", tin + list(self.organiser.values()), direction=view, width_px=640)]

    def check(self) -> None:
        if min(FACE_X, FACE_Y) <= 0 or PITCH - 2 * SLOTS.half < 5:
            raise CheckFailed(f"{NX} x {NY} cells leave no room between stubs at {PITCH} mm pitch")
        wall = min(RING_L / 2 - FACE_X, RING_W / 2 - FACE_Y) - SLOTS.lip - SLOTS.chamber_d
        if wall < SLOTS.wall - 1e-6:
            raise CheckFailed(f"only {wall:.2f} mm of ring behind the slots")
        # the lid opens without touching the base or the organiser
        still = {"base": TIN.base(), **self.organiser}
        for angle in (0, 5, 10, 20, 40, 70, OPEN):
            lid = TIN.lid(angle)
            for name, p in still.items():
                if (v := _overlap(lid, p)) > 0.01:
                    raise CheckFailed(f"lid at {angle} deg overlaps {name} by {v:.2f} mm3")
        if (v := _overlap(still["base"], self.organiser["ring"])) > 0.01:
            raise CheckFailed(f"ring overlaps the tin's base by {v:.2f} mm3")

        pieces = [("ring", self.ring), *self.layout.items()]
        for k, (a, pa) in enumerate(pieces):
            for b, pb in pieces[k + 1:]:
                if (v := _overlap(pa, pb)) > 0.01:
                    raise CheckFailed(f"{a} and {b} overlap by {v:.2f} mm3")
        for name, p in self.layout.items():
            others = [q for n, q in pieces if n != name]
            if not name.startswith("plate"):
                continue
            for move in ((0.4, 0, 0), (-0.4, 0, 0), (0, 0.4, 0), (0, -0.4, 0)):
                if sum(_overlap(p.moved(Location(move)), q) for q in others) < 0.01:
                    raise CheckFailed(f"{name} isn't held: it can move by {move}")
            if sum(_overlap(p.moved(Location((0, 0, 5))), q) for q in others) > 0.01:
                raise CheckFailed(f"{name} can't slide up out of its slots")
        edge = PITCH - SLOTS.half - SLOTS.t / 2
        print(f"pitch {PITCH} mm; cells {PITCH - SLOTS.t:.1f} mm between plates, {edge:.1f} mm at the ring")


def _overlap(a: Shape, b: Shape) -> float:
    both = a & b
    return sum(s.volume for s in both.solids()) if both else 0.0


if __name__ == "__main__":
    MintTin.main()
