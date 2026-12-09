"""Slot plates: an organiser of vertical plates that lock into stubs.

Like the dividers of a Parkside organiser box - a thin plate whose ends
thicken, sliding down grooves in the box - except the grooves aren't only in
the box: small **stubs** sit at the points of a PITCH grid, each a short
piece of 4-slot profile like a 2020 aluminium extrusion. A plate's ends are
T-heads that slide down a T-slot the way a bolt head does, so plates join
straight, in an L, a T or a cross, with one plate type and one stub.

- **plate**: n x PITCH long (stub centre to stub centre), a T-head on both
  ends
- **stub**: square, a T-slot on all 4 sides; plates slide in from above and
  rest on the floor

Everything prints standing up, as assembled: heads and slots are vertical
prisms, so nothing overhangs, and the longest piece is MAX_UNITS x PITCH.

Open (decided with the owner after the first look): pitch, plate height,
slots in/along the case walls (instead of stubs at the edge), drawers. No
screws: the T-heads slide in and are held by the slot alone (owner).
"""

from functools import cached_property

from build123d import *
from build123d import Shape

from cadlib.project import CheckFailed, Project, Render

PITCH = 40.0  # grid: stub to stub
HEIGHT = 60.0  # plate and stub height
T = 2.4  # plate thickness: 6 lines of a 0.4 mm nozzle
MAX_UNITS = 5  # longest plate: 5 x PITCH

HEAD_W = 5.5  # T-head width, across the plate
HEAD_D = 2.0  # T-head depth, along the plate
CLEARANCE = 0.05  # per side, head and neck to slot (case_insert: 0.15 dovetails were loose)
LIP = 1.2  # the slot's lips, between the stub face and the head
WALL = 1.2  # material between two neighbouring slots' chambers

_CHAMBER_W = HEAD_W + 2 * CLEARANCE
_CHAMBER_D = HEAD_D + 2 * CLEARANCE
# Half the stub: past the neighbouring slots' chambers by WALL, then a
# chamber, then the lips.
HALF = _CHAMBER_W / 2 + WALL + _CHAMBER_D + LIP
STUB = 2 * HALF  # stub side
HEAD_AT = HALF - LIP - CLEARANCE - HEAD_D  # a head's inner face, from the stub centre


def _t_slot() -> Part:
    """The T-slot on the stub's +X face: a chamber for the head and a mouth
    for the plate, full height plus a margin."""
    inner = HALF - LIP - _CHAMBER_D
    chamber = Pos(inner + _CHAMBER_D / 2, 0) * Rectangle(_CHAMBER_D, _CHAMBER_W)
    mouth = Pos(HALF - LIP / 2 + 0.5, 0) * Rectangle(LIP + 1.01, T + 2 * CLEARANCE)
    return extrude(chamber + mouth, amount=HEIGHT + 2).moved(Location((0, 0, -1)))


def stub() -> Part:
    """A stub centred on the origin, a T-slot on each of its 4 sides."""
    part = extrude(RectangleRounded(STUB, STUB, 1.0), amount=HEIGHT)
    for angle in (0, 90, 180, 270):
        part -= _t_slot().moved(Location((0, 0, 0), (0, 0, angle)))
    return part


def plate(units: int) -> Part:
    """A plate along +X between the stubs on x = 0 and x = units * PITCH,
    centred on y = 0, a T-head on both ends."""
    x0, x1 = HEAD_AT, units * PITCH - HEAD_AT  # outer ends of the heads
    part = Pos((x0 + x1) / 2, 0, HEIGHT / 2) * Box(x1 - x0, T, HEIGHT)
    for x in (x0 + HEAD_D / 2, x1 - HEAD_D / 2):
        part += Pos(x, 0, HEIGHT / 2) * Box(HEAD_D, HEAD_W, HEIGHT)
    return part


class SlotPlates(Project):
    """Main part: the stub. Plates of every length are extra parts."""

    def build(self) -> Part:
        return stub()

    def extra_parts(self) -> list[tuple[str, Part, int]]:
        return [(f"plate_{n}", plate(n), 1) for n in range(1, MAX_UNITS + 1)]

    @cached_property
    def layout(self) -> dict[str, Part]:
        """An example on the MAX300's 7 x 5 floor grid (280 x 200 mm): an
        outer wall, one long wall through the middle, cross walls at mixed
        positions - straight runs, L, T and cross joints (the cross at 4,2)."""
        # A wall is split into plates at every stub it passes that another
        # wall joins: plates join only at stubs, like extrusions at a corner.
        walls = [  # (x, y) of the start node, direction, units
            ((0, 0), "x", 2), ((2, 0), "x", 2), ((4, 0), "x", 3),  # front
            ((0, 2), "x", 1), ((1, 2), "x", 1), ((2, 2), "x", 2), ((4, 2), "x", 2), ((6, 2), "x", 1),
            ((0, 5), "x", 1), ((1, 5), "x", 3), ((4, 5), "x", 2), ((6, 5), "x", 1),  # back
            ((0, 0), "y", 2), ((0, 2), "y", 3), ((7, 0), "y", 2), ((7, 2), "y", 3),  # ends
            ((2, 0), "y", 2), ((4, 0), "y", 2),  # short cross walls at the front
            ((1, 2), "y", 3), ((4, 2), "y", 3), ((6, 2), "y", 3),  # long ones at the back
        ]
        pieces: dict[str, Part] = {}
        nodes = set()
        for (i, j), d, n in walls:
            p = plate(n) if d == "x" else plate(n).moved(Location((0, 0, 0), (0, 0, 90)))
            pieces[f"plate {n} {d} @{i},{j}"] = Pos(i * PITCH, j * PITCH, 0) * p
            nodes |= {(i, j), (i + n, j) if d == "x" else (i, j + n)}
        for i, j in sorted(nodes):
            pieces[f"stub @{i},{j}"] = Pos(i * PITCH, j * PITCH, 0) * stub()
        return pieces

    @cached_property
    def joint(self) -> list[Part]:
        """Close-up: a cross - one stub, four 1-unit plates."""
        return [stub()] + [plate(1).moved(Location((0, 0, 0), (0, 0, a))) for a in (0, 90, 180, 270)]

    def preview(self) -> list[tuple[str, Shape, float]]:
        return [(n, p, 1.0) for n, p in self.layout.items()]

    def renders(self) -> list[Render]:
        layout = list(self.layout.values())
        return [Render("render.svg", layout, width_px=640),
                Render("render_top.svg", layout, direction=(0, 0, 1), up=(0, 1, 0), width_px=640),
                Render("render_joint.svg", self.joint, direction=(-0.7, -1.0, 1.2)),
                Render("render_stub_top.svg", [Pos(0, 0, 0) * stub()] + [
                    plate(1).moved(Location((0, 0, 0), (0, 0, a))) & Box(2 * PITCH, 2 * PITCH, 2 * HEIGHT)
                    for a in (0, 90)], direction=(0, 0, 1), up=(0, 1, 0))]

    def check(self) -> None:
        if HEAD_W - T < 2 * CLEARANCE + 1.6:
            raise CheckFailed(f"head {HEAD_W} mm barely wider than the plate's {T} mm: the lips hold nothing")
        if STUB >= PITCH - 10:
            raise CheckFailed(f"stub {STUB:.1f} mm leaves no plate between stubs at {PITCH} mm pitch")
        pieces = list(self.layout.items())
        for i, (a, pa) in enumerate(pieces):  # nothing in the example overlaps
            for b, pb in pieces[i + 1:]:
                both = (pa & pb).volume
                if both > 0.01:
                    raise CheckFailed(f"{a} and {b} overlap by {both:.2f} mm3")
        # a plate is held: it can't come out of its slots sideways, only upward
        ends = stub() + Pos(PITCH, 0, 0) * stub()
        p = plate(1)
        for name, move in (("pulled out", (0.4, 0, 0)), ("pushed sideways", (0, 0.4, 0))):
            if (p.moved(Location(move)) & ends).volume < 0.01:
                raise CheckFailed(f"a plate can be {name} of its slots: the T-head doesn't hold")
        if (p.moved(Location((0, 0, 5))) & ends).volume > 0.01:
            raise CheckFailed("a plate can't slide up out of its slots")


if __name__ == "__main__":
    SlotPlates.main()
