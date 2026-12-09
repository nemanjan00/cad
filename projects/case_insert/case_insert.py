"""Fit-test frame for a Plastica Panaro MAX300 case: the base opening, in pieces.

Dimensions come from Panaro's official 2D drawing (panarocases.com ->
products/max300 -> MAX300_2D_Draw.pdf, tol +/-1.5%), fitted to and checked
against it by drawing_check.py: sections A-A and B-B (page 1, vector) and
the base's inner view (page 2, raster). The base interior:

- walls tapering 1.4 deg (length) / 2 deg (width) from the floor to the
  wall top 90 mm up: 300.2 x 223.8 there, the narrowest pass-through
  (drawing labels 300 x 225; the drawn walls bow up to ~1 mm outward, and
  the model takes the straight line that stays inside them)
- above the wall top, up to the lid seam at 99 mm, the seal area is wider;
  modelled as the wall top carried straight up (conservative)
- R14 vertical corners
- the floor-to-wall transition: from the flat floor edge (set back 4.7 /
  4.3 mm from the walls) up to the wall 5.6 mm above the floor, nearly a
  chamfer, bowed 0.5 mm toward the corner, with a kink at both ends. At the
  corners it wraps round concentric with them (flat floor corners ~R9.5),
  and the drawing shows a hard cutoff line where each straight run ends.

The lid is wider (303 x 228 at the seam) and 33 mm deep, so it doesn't
limit the insert. Page 2's closure detail (319.1 x 242.1, 312.9 x 235.9,
307 x 230, 304 x 227, 92.8) dimensions the seal groove, not the opening;
reading 307 x 230 as the opening made the first frame too big.

The full ring (299.6 x 223.2 mm) is bigger than the printer's bed, so the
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

The case interior is modelled too (`CaseInsert.case`): the transition
lofted through 7 sections, the walls a ruled loft, the seal area a prism.
It is exported as `case_insert_case.step` (reference, not a print) and
shown translucent in the preview with the frame at the top. When the real
insert is designed, it becomes the boolean fit-check target: the insert
must fit inside this cavity.
"""

import math
from functools import cached_property

from build123d import *
from build123d import Shape

from cadlib.project import CheckFailed, Project, Render

# --- Case base interior (Panaro 2D drawing; drawing_check.py fits and checks) --
# Walls: the straight lines that stay inside the drawn walls (they bow up to
# ~1 mm outward), extrapolated to the floor plane and at the wall top.
FLOOR_L = 295.8
FLOOR_W = 217.4
OPEN_L = 300.2  # wall top (WALL_H): the narrowest pass-through (drawing: 300 x 225)
OPEN_W = 223.8
WALL_H = 90.0  # wall top above the floor; the seal area above it is wider
DEPTH = 99.0  # floor to the lid seam; the lid adds 33
CORNER_R = 14.0  # vertical corners; the floor's corners are concentric with them
FLOOR_SETBACK_L = 4.7  # flat floor edge, inward of the wall line, on the long walls
FLOOR_SETBACK_W = 4.3  # ... on the short walls
FLOOR_RISE = 5.6  # where the floor-to-wall transition meets the wall
FLOOR_SAG = 0.5  # the transition bows this far toward the corner, off a straight chamfer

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
        """The base interior (the empty space), fitted to Panaro's drawing by
        drawing_check.py. Reference/preview only for now; the fit-check
        target for the real insert. Above WALL_H the seal area is wider; it
        is modelled as the wall top carried up to DEPTH (conservative)."""

        def section(z: float, inset_l: float = 0.0, inset_w: float = 0.0) -> Sketch:
            t = z / WALL_H
            length = FLOOR_L + (OPEN_L - FLOOR_L) * t - 2 * inset_l
            width = FLOOR_W + (OPEN_W - FLOOR_W) * t - 2 * inset_w
            radius = CORNER_R - (inset_l + inset_w) / 2
            return Plane.XY.offset(z) * RectangleRounded(length, width, radius)

        def setback(z: float, floor: float) -> float:
            """Inset of the transition from the wall line: a straight chamfer
            from (floor, 0) to (0, FLOOR_RISE), bowed by FLOOR_SAG."""
            u = z / FLOOR_RISE
            bow = FLOOR_SAG * math.hypot(floor, FLOOR_RISE) / FLOOR_RISE
            return floor * (1 - u) - bow * math.sin(math.pi * u)

        zs = [FLOOR_RISE * i / 6 for i in range(7)]
        transition = loft([section(z, setback(z, FLOOR_SETBACK_L), setback(z, FLOOR_SETBACK_W)) for z in zs])
        wall = loft([section(FLOOR_RISE), section(WALL_H)], ruled=True)
        seal = extrude(section(WALL_H), amount=DEPTH - WALL_H)
        return transition + wall + seal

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
