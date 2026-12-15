"""Slot plates: vertical plates whose T-head ends slide into T-slots.

Like the dividers of a Parkside organiser box, but the slots aren't only in
the box: small **stubs** at the points of a ``pitch`` grid each carry a
T-slot on all 4 sides, like a short piece of 2020 aluminium extrusion, so
plates join straight, in an L, a T or a cross. One plate type (a T-head on
both ends, n x pitch long, stub centre to stub centre) and one stub; no
screws, the heads slide in from above and the plates stand on the floor.

Anything else can carry the same slot - a case insert's perimeter wall -
with ``SlotSystem.slot()``: every slot belongs to a grid point (a "node"),
real (a stub's centre) or virtual (a point beyond a wall), and a plate
n x pitch long always runs node to node.

Everything prints standing up, as assembled: heads and slots are vertical
prisms, so nothing overhangs.

    s = SlotSystem()
    s.stub()                       # at the origin, z = 0 .. height
    Pos(40, 0, 0) * s.plate(2)     # from the node (40, 0) to (120, 0)
    wall - s.slot((40, 100), -90)  # a slot for a plate coming from -Y
"""

from collections.abc import Callable, Iterable
from dataclasses import dataclass

from build123d import Box, Location, Part, Pos, Rectangle, RectangleRounded, extrude


# A wall of a layout: (i, j) of its start node, "x" or "y", length in units.
# Split a wall wherever another one meets it: plates join only at stubs.
Wall = tuple[tuple[int, int], str, int]


@dataclass(frozen=True)
class SlotSystem:
    pitch: float = 40.0  # grid: node to node
    height: float = 60.0  # plates and stubs
    t: float = 2.4  # plate thickness: 6 lines of a 0.4 mm nozzle
    head_w: float = 5.5  # T-head width, across the plate
    head_d: float = 2.0  # T-head depth, along the plate
    clearance: float = 0.05  # per side, head and neck to slot
    lip: float = 1.2  # the slot's lips, between the face and the head
    wall: float = 1.2  # between a stub's neighbouring chambers; behind a wall's chamber

    @property
    def chamber_w(self) -> float:
        return self.head_w + 2 * self.clearance

    @property
    def chamber_d(self) -> float:
        return self.head_d + 2 * self.clearance

    @property
    def half(self) -> float:
        """Node to slot face: past the neighbouring chambers by `wall`, then a
        chamber, then the lips. A stub is 2 x half square."""
        return self.chamber_w / 2 + self.wall + self.chamber_d + self.lip

    @property
    def head_at(self) -> float:
        """Node to the inner face of a plate's head."""
        return self.half - self.lip - self.clearance - self.head_d

    @property
    def slot_depth(self) -> float:
        """Slot face to the back of a wall carrying the slot (lips, chamber,
        `wall` behind it)."""
        return self.lip + self.chamber_d + self.wall

    def slot(self, node: tuple[float, float] = (0, 0), toward: float = 0) -> Part:
        """The T-slot for a plate coming from direction `toward` (degrees
        about Z; 0 = from +X) to the grid point `node`: a cutter, the full
        height plus a margin, reaching 1 mm out past the slot face."""
        inner = self.half - self.lip - self.chamber_d
        chamber = Pos(inner + self.chamber_d / 2, 0) * Rectangle(self.chamber_d, self.chamber_w)
        mouth = Pos(self.half - self.lip / 2 + 0.5, 0) * Rectangle(self.lip + 1.01, self.t + 2 * self.clearance)
        cutter = extrude(chamber + mouth, amount=self.height + 2).moved(Location((0, 0, -1)))
        return cutter.moved(Location((node[0], node[1], 0), (0, 0, toward)))

    def stub(self) -> Part:
        """A stub centred on the origin, a T-slot on each of its 4 sides."""
        part = extrude(RectangleRounded(2 * self.half, 2 * self.half, 1.0), amount=self.height)
        for angle in (0, 90, 180, 270):
            part -= self.slot(toward=angle)
        return part

    def plate(self, units: int) -> Part:
        """A plate along +X from the node at the origin to the node
        units x pitch away, centred on y = 0, a T-head on both ends."""
        x0, x1 = self.head_at, units * self.pitch - self.head_at  # outer ends of the heads
        part = Pos((x0 + x1) / 2, 0, self.height / 2) * Box(x1 - x0, self.t, self.height)
        for x in (x0 + self.head_d / 2, x1 - self.head_d / 2):
            part += Pos(x, 0, self.height / 2) * Box(self.head_d, self.head_w, self.height)
        return part

    def assemble(
        self,
        walls: Iterable[Wall],
        node: Callable[[int, int], tuple[float, float]] | None = None,
        stub_at: Callable[[int, int], bool] = lambda i, j: True,
    ) -> dict[str, Part]:
        """The pieces of a layout in place, by name: a plate per wall, and a
        stub at every wall end where ``stub_at(i, j)`` (not where a slotted
        perimeter takes the plate instead). ``node`` maps grid indices to
        x, y; default: node (0, 0) at the origin."""
        node = node or (lambda i, j: (i * self.pitch, j * self.pitch))
        pieces: dict[str, Part] = {}
        nodes = set()
        for (i, j), d, n in walls:
            p = self.plate(n) if d == "x" else self.plate(n).moved(Location((0, 0, 0), (0, 0, 90)))
            pieces[f"plate {n} {d} @{i},{j}"] = Pos(*node(i, j), 0) * p
            nodes |= {(i, j), (i + n, j) if d == "x" else (i, j + n)}
        for i, j in sorted(nodes):
            if stub_at(i, j):
                pieces[f"stub @{i},{j}"] = Pos(*node(i, j), 0) * self.stub()
        return pieces
