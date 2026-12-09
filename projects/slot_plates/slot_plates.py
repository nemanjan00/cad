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
from cadlib.slots import SlotSystem

# The plate system: its dimensions are cadlib/slots.py's defaults, shared
# with case_insert's perimeter slots, so plates printed here fit there.
SLOTS = SlotSystem()
MAX_UNITS = 5  # longest plate: 5 x pitch
PITCH = SLOTS.pitch


def stub() -> Part:
    return SLOTS.stub()


def plate(units: int) -> Part:
    return SLOTS.plate(units)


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
                    plate(1).moved(Location((0, 0, 0), (0, 0, a))) & Box(2 * PITCH, 2 * PITCH, 2 * SLOTS.height)
                    for a in (0, 90)], direction=(0, 0, 1), up=(0, 1, 0))]

    def check(self) -> None:
        if SLOTS.head_w - SLOTS.t < 2 * SLOTS.clearance + 1.6:
            raise CheckFailed(f"head {SLOTS.head_w} mm barely wider than the plate's {SLOTS.t} mm: "
                              "the lips hold nothing")
        if 2 * SLOTS.half >= PITCH - 10:
            raise CheckFailed(f"stub {2 * SLOTS.half:.1f} mm leaves no plate between stubs at {PITCH} mm pitch")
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
