"""Fit-test frame for a Plastica Panaro MAX300 case: the base opening, in pieces.

Dimensions come from Panaro's official 2D drawing (panarocases.com ->
products/max300 -> MAX300_2D_Draw.pdf, tol +/-1.5%), page 1, sections A-A
and B-B. The base interior is a simple taper: 300 x 225 at the top edge
(where the lid closes; the narrowest point, so the binding constraint for
the insert), 296 x 219 at the floor, 99 mm deep. The flat part of the floor
is 286 x 209, so the wall-to-floor fillet is ~5 mm. The lid is wider
(303 x 228 at the seam) and 33 mm deep, so it doesn't limit the insert.

Page 2's closure detail (319.1 x 242.1, 312.9 x 235.9, 307 x 230,
304 x 227, 92.8) dimensions the seal groove, not the opening; reading
307 x 230 as the opening made the first frame too big.

The drawing labels no corner radius for the base (the lid's inner opening
is R24), so CORNER_R is an estimate. Measure the real case with radius
gauges; the corner pieces carry the radius and are separate prints, so a
correction reprints only them.

The full ring (299.4 x 224.4 mm) is bigger than the printer's bed, so the
frame is split into 8 pieces: 4 identical corners (arc + TANGENT of straight
run) and 2+2 identical edges. There are no connectors: the case walls
position the loose pieces. A radius correction moves the joints by the same
amount, so old edge pieces then gap (or overlap) at the joints by that much;
reprint the edges too if the change is large.

The frame is cut to the top opening minus CLEARANCE. Lay the pieces in: they
should pass the top edge with light friction and then wedge partway down the
taper - that wedge is expected (the walls close in ~2-3 mm per side over the
depth). If they stick at the top edge, the real case is off the drawing
(tol +/-1.5% = +/-4.5 mm on 300), so caliper it and update the parameters.

The case interior is modelled too (`CaseInsert.case`): a loft from the
floor outline up to the top opening, with the wall-to-floor fillet. It is
exported as `case_insert_case.step` (reference, not a print) and shown
translucent in the preview with the frame at the top. When the real insert
is designed, it becomes the boolean fit-check target: the insert must fit
inside this cavity.
"""

from functools import cached_property

from build123d import *
from build123d import Shape

from cadlib.project import CheckFailed, Project, Render

# --- Case base interior (Panaro 2D drawing p.1, tol +/-1.5%) -----------------
OPEN_L = 300.0  # top edge (lid seam): the narrowest point
OPEN_W = 225.0
FLOOR_L = 296.0  # at the floor, wall to wall
FLOOR_W = 219.0
FLAT_L = 286.0  # flat part of the floor
DEPTH = 99.0  # floor to top edge; the lid adds 33
CORNER_R = 21.0  # vertical corner radius: ESTIMATE (lid opening is R24), measure
FLOOR_FILLET = (FLOOR_L - FLAT_L) / 2  # wall-to-floor fillet, ~5 mm (209 on W agrees)

# --- Frame -------------------------------------------------------------------
CLEARANCE = 0.3  # per side, so the pieces drop in without force
FRAME_W = 8.0  # ring width
LAYER_H = 0.2  # slicer layer height
LAYERS = 3  # thickness = LAYER_H * LAYERS; 3 so the strips lie flat
TANGENT = 40.0  # straight run on each corner piece past the arc

THICKNESS = LAYER_H * LAYERS
PLATE_L = OPEN_L - 2 * CLEARANCE
PLATE_W = OPEN_W - 2 * CLEARANCE
R = CORNER_R - CLEARANCE
JX = PLATE_L / 2 - R - TANGENT  # joint planes on the long edges: x = +/-JX
JY = PLATE_W / 2 - R - TANGENT  # joint planes on the short edges: y = +/-JY
BIG = PLATE_L  # safely larger than the ring, for the cutting boxes


def _ring() -> Part:
    """The full top-opening frame, centred at the origin."""
    outline = RectangleRounded(PLATE_L, PLATE_W, R)
    return extrude(outline - offset(outline, -FRAME_W), amount=THICKNESS)


def _cut(x0: float, y0: float, x1: float, y1: float) -> Part:
    """The ring clipped to the box x0..x1, y0..y1 (one frame piece)."""
    box = Pos((x0 + x1) / 2, (y0 + y1) / 2, THICKNESS / 2) * Box(x1 - x0, y1 - y0, THICKNESS + 2)
    return _ring() & box


class CaseInsert(Project):
    """Main part: one corner piece (print 4). Edges come as extra parts."""

    def build(self) -> Part:
        corner = _cut(JX, JY, JX + BIG, JY + BIG)  # north-east corner
        print(f"corner {corner.volume / 1000:.1f} cm3 x4, "
              f"edge_long {self.edge_long.volume / 1000:.1f} cm3 x2, "
              f"edge_short {self.edge_short.volume / 1000:.1f} cm3 x2")
        return corner

    @cached_property
    def edge_long(self) -> Part:
        """North edge piece (print 2, one flipped)."""
        return _cut(-JX, JY, JX, JY + BIG)

    @cached_property
    def edge_short(self) -> Part:
        """East edge piece (print 2, one flipped)."""
        return _cut(JX, -JY, JX + BIG, JY)

    @cached_property
    def assembly(self) -> list[Part]:
        """All 8 pieces in assembled position, for render and preview."""
        return [
            self.part, mirror(self.part, about=Plane.YZ),
            mirror(self.part, about=Plane.XZ),
            mirror(mirror(self.part, about=Plane.YZ), about=Plane.XZ),
            self.edge_long, mirror(self.edge_long, about=Plane.XZ),
            self.edge_short, mirror(self.edge_short, about=Plane.YZ),
        ]

    @cached_property
    def case(self) -> Part:
        """The case interior (the empty space), confirmed against the
        physical case. Reference/preview only for now; the fit-check target
        for the real insert. Radii are estimates - see the parameters."""
        with BuildPart() as c:
            with BuildSketch(Plane.XY):
                RectangleRounded(FLOOR_L, FLOOR_W, CORNER_R)
            with BuildSketch(Plane.XY.offset(DEPTH)):
                RectangleRounded(OPEN_L, OPEN_W, CORNER_R)
            loft()
            fillet(c.faces().sort_by(Axis.Z)[0].edges(), FLOOR_FILLET)
        return c.part

    def extra_parts(self) -> list[tuple[str, Part, int]]:
        return [("edge_long", self.edge_long, 2), ("edge_short", self.edge_short, 2)]

    def export(self) -> None:
        super().export()
        export_step(self.case, self.build_dir / f"{self.name}_case.step")
        print(f"  + {self.name}_case.step (case interior, reference only)")

    def preview(self) -> list[tuple[str, Shape, float]]:
        names = ["corner"] * 4 + ["edge_long"] * 2 + ["edge_short"] * 2
        at_top = [Pos(0, 0, DEPTH - THICKNESS) * s for s in self.assembly]
        return [(n, s, 1.0) for n, s in zip(names, at_top)] + [("case", self.case, 0.25)]

    def renders(self) -> list[Render]:
        return [Render("render.svg", self.assembly)]

    def check(self) -> None:
        if CLEARANCE < 0:
            raise CheckFailed("CLEARANCE is negative: the frame is bigger than the case")
        if not 0 < R < min(PLATE_L, PLATE_W) / 2:
            raise CheckFailed(f"corner radius {R} mm is unusable for a {PLATE_L} x {PLATE_W} frame")
        if FRAME_W < 3.0:
            raise CheckFailed(f"frame {FRAME_W} mm is too narrow to test the lip")
        if TANGENT < 2 * FRAME_W:
            raise CheckFailed(f"tangent {TANGENT} mm is too short: the corner piece barely registers on the wall")
        if JX <= 0 or JY <= 0:
            raise CheckFailed("joints overlap: TANGENT + corner radius exceeds half the frame")


if __name__ == "__main__":
    CaseInsert.main()
