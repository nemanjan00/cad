"""Fit-test frame for a Plastica Panaro MAX 300 case: the rim opening, in pieces.

Dimensions come from Panaro's official 2D drawing (panarocases.com ->
products/max300 -> MAX300_2D_Draw.pdf, tol +/-1.5%). The binding constraint
for the insert is the rim opening (seal lip): 307 x 230 mm. The interior
widens just below it (312.9 x 235.9 at the rim) and tapers back to
304 x 227 at the floor, 92.8 mm down. The lid is 26.5 mm deep.

The drawing labels no radius for the lip itself: R23 is the rim's outer
edge (319.1 x 242.1), R24 the lid opening (312.5 x 235.5). They are not
concentric offsets of each other (R24 sits ~3.3 mm inside R23 and is
LARGER, so corner centres differ), so the lip radius can't be derived -
CORNER_R below is a placeholder in that family. Measure the real case with
radius gauges and set CORNER_R before printing; the corner pieces carry
the radius and are separate prints, so a correction reprints only them.

The full ring (306.4 x 229.4 mm) is bigger than the printer's bed, so the
frame is split into 8 pieces: 4 identical corners (arc + TANGENT of straight
run) and 2+2 identical edges. There are no connectors: the case lip itself
positions the loose pieces - for a fit test the rim is the fixture. A radius
correction moves the joints by the same amount, so old edge pieces then gap
(or overlap) at the joints by that much; the lip still positions everything,
but reprint the edges too if the change is large.

The frame is cut to the rim opening minus CLEARANCE. Lay the pieces in: they
should pass the lip with light friction and then wedge partway down the
taper - that wedge is expected (the walls close in ~4.5 mm/axis over the
depth). What they must NOT do is stick at the lip itself; if they do, the
real case is off the drawing (tol +/-1.5% = +/-4.6 mm on 307), so caliper it
and update the parameters.

The case interior is modelled too (`CaseInsert.case`): a loft from the
floor outline up to just below the lip, the lip ring on top, and the
wall-to-floor fillet - the shape the owner confirmed against the physical
case. It is exported as `case_insert_case.step` (reference, not a print)
and shown translucent in the preview with the frame at the rim. When the
real insert is designed, it becomes the boolean fit-check target: the
insert must fit inside this cavity.
"""

from functools import cached_property

from build123d import *
from build123d import Shape

from cadlib.project import CheckFailed, Project, Render

# --- Case interior (Panaro 2D drawing, tol +/-1.5%) ---------------------------
LIP_L = 307.0  # seal-lip pass-through length: the narrowest point
LIP_W = 230.0  # seal-lip pass-through width
LIP_R = 21.0  # lip corner radius: ESTIMATE (see docstring), measure with gauges
RIM_L = 312.9  # interior just below the lip (widest)
RIM_W = 235.9
FLOOR_L = 304.0  # interior at the flat floor
FLOOR_W = 227.0
DEPTH = 92.8  # floor to rim top; the lid adds 26.5
LIP_H = 6.0  # lip height: ESTIMATE from the drawing detail
CORNER_R = 24.0  # vertical corner radius (lid detail R24): verify on the case
FLOOR_FILLET = 10.0  # wall-to-floor fillet: ESTIMATE, measure with radius gauges

# --- Frame -------------------------------------------------------------------
CLEARANCE = 0.3  # per side, so the pieces drop in without force
FRAME_W = 8.0  # ring width
LAYER_H = 0.2  # slicer layer height
LAYERS = 3  # thickness = LAYER_H * LAYERS; 3 so the strips lie flat
TANGENT = 40.0  # straight run on each corner piece past the arc

THICKNESS = LAYER_H * LAYERS
PLATE_L = LIP_L - 2 * CLEARANCE
PLATE_W = LIP_W - 2 * CLEARANCE
R = LIP_R - CLEARANCE
JX = PLATE_L / 2 - R - TANGENT  # joint planes on the long edges: x = +/-JX
JY = PLATE_W / 2 - R - TANGENT  # joint planes on the short edges: y = +/-JY
BIG = PLATE_L  # safely larger than the ring, for the cutting boxes


def _ring() -> Part:
    """The full rim-opening frame, centred at the origin."""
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
            with BuildSketch(Plane.XY.offset(DEPTH - LIP_H)):
                RectangleRounded(RIM_L, RIM_W, CORNER_R)
            loft()
            with BuildSketch(Plane.XY.offset(DEPTH - LIP_H)):
                RectangleRounded(RIM_L, RIM_W, CORNER_R)
            with BuildSketch(Plane.XY.offset(DEPTH)):
                RectangleRounded(LIP_L, LIP_W, LIP_R)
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
        at_rim = [Pos(0, 0, DEPTH - THICKNESS) * s for s in self.assembly]
        return [(n, s, 1.0) for n, s in zip(names, at_rim)] + [("case", self.case, 0.25)]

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
            raise CheckFailed(f"tangent {TANGENT} mm is too short: the corner piece barely registers on the lip")
        if JX <= 0 or JY <= 0:
            raise CheckFailed("joints overlap: TANGENT + corner radius exceeds half the frame")


if __name__ == "__main__":
    CaseInsert.main()
