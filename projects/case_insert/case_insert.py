"""Fit-test plate for a Plastica Panaro MAX 300 case: the rim opening.

Dimensions come from Panaro's official 2D drawing (panarocases.com ->
products/max300 -> MAX300_2D_Draw.pdf, tol +/-1.5%). The binding
constraint for the insert is the rim opening (seal lip): 307 x 230 mm.
The interior widens just below it (312.9 x 235.9 at the rim) and tapers
back to 304 x 227 at the floor, 92.8 mm down. The lid is 29.5 mm deep.

The drawing labels no radius for the lip itself: R23 is the rim's outer
edge, R24 the lid opening (312.5 x 235.5, sealing against the base). The
base interior just below the rim (312.9 x 235.9) matches the lid opening,
so its corners are ~R24; CORNER_R below is that offset inward to the lip
(concentric: 24 - (312.9-307)/2 ~= 21). The fit test confirms it.

The plate is cut to the rim opening minus CLEARANCE. Drop it in: it should
pass the lip with light friction and then wedge partway down the taper -
that wedge is expected (the walls close in ~4.5 mm/axis over the depth).
What it must NOT do is stick at the lip itself; if it does, the real case
is off the drawing (tol +/-1.5% = +/-4.6 mm on 307), so caliper it and
update the parameters. A finger notch in one long edge pries it out.

To save filament the plate is a solid frame (which carries the exact test
outline) filled with a hex mesh a couple of layers thick.
"""

import math

from build123d import *

from cadlib.project import CheckFailed, Project

# --- Case rim opening (Panaro 2D drawing, tol +/-1.5%) ------------------------
INNER_L = 307.0  # rim opening length (seal lip): the narrowest pass-through
INNER_W = 230.0  # rim opening width
CORNER_R = 21.0  # lip corner radius: ESTIMATE (see docstring), fit test confirms

# --- Plate -------------------------------------------------------------------
CLEARANCE = 0.3  # per side, so the plate drops in without force
LAYER_H = 0.2  # slicer layer height
LAYERS = 2  # plate thickness = LAYER_H * LAYERS
FINGER_NOTCH_R = 10.0  # half-round notch in one long edge, to pry the plate out

# --- Hex mesh ----------------------------------------------------------------
FRAME_W = 8.0  # solid border carrying the test outline
HOLE_R = 10.0  # hex hole circumradius
RIB = 3.0  # material between holes (>= 2 extrusion lines)

THICKNESS = LAYER_H * LAYERS
PLATE_L = INNER_L - 2 * CLEARANCE
PLATE_W = INNER_W - 2 * CLEARANCE

SQRT3 = math.sqrt(3)
PITCH_X = SQRT3 * HOLE_R + RIB  # hole columns: gap between vertical edges = RIB
PITCH_Y = PITCH_X * SQRT3 / 2  # row spacing: diagonal gaps = RIB too


def mesh_centers() -> list[tuple[float, float]]:
    """Centers of full hex holes: pointy-top hexes on a hex grid, kept
    HOLE_R + RIB/2 clear of the frame so every hole is a complete hexagon."""
    hl, hw = PLATE_L / 2 - FRAME_W, PLATE_W / 2 - FRAME_W  # frame inner half-extents
    corner = max(CORNER_R - CLEARANCE - FRAME_W, 0.0)  # frame's inner corner radius
    keep_out = HOLE_R + RIB / 2
    hl, hw, corner = hl - keep_out, hw - keep_out, max(corner - keep_out, 0.0)
    rows = int(2 * hw // PITCH_Y) + 1
    centers = []
    for row in range(rows):
        y = (row - (rows - 1) / 2) * PITCH_Y
        x = -hl + (PITCH_X / 2 if row % 2 else 0)
        while x <= hl:
            # inside the frame's inner rounded rectangle?
            ax, ay = abs(x), abs(y)
            in_corner = (ax - (hl - corner)) ** 2 + (ay - (hw - corner)) ** 2 <= corner**2
            if (ax <= hl - corner or ay <= hw - corner or in_corner) and ax <= hl and ay <= hw:
                centers.append((x, y))
            x += PITCH_X
    return centers


class CaseInsert(Project):
    def build(self) -> Part:
        centers = mesh_centers()
        with BuildPart() as plate:
            with BuildSketch():
                RectangleRounded(PLATE_L, PLATE_W, CORNER_R - CLEARANCE)
                with Locations(*centers):
                    RegularPolygon(HOLE_R, 6, rotation=30, mode=Mode.SUBTRACT)
                # finger notch: half-circle centred on one long edge
                with Locations((0, PLATE_W / 2)):
                    Circle(FINGER_NOTCH_R, mode=Mode.SUBTRACT)
            extrude(amount=THICKNESS)
        solid = PLATE_L * PLATE_W * THICKNESS
        print(f"mesh: {len(centers)} hex holes, {plate.part.volume / 1000:.1f} cm3 "
              f"vs {solid / 1000:.1f} cm3 solid")
        return plate.part

    def check(self) -> None:
        if CLEARANCE < 0:
            raise CheckFailed("CLEARANCE is negative: the plate is bigger than the case")
        if not 0 < CORNER_R - CLEARANCE < min(PLATE_L, PLATE_W) / 2:
            raise CheckFailed(f"corner radius {CORNER_R - CLEARANCE} mm is unusable for a {PLATE_L} x {PLATE_W} plate")
        if FINGER_NOTCH_R >= PLATE_W / 2 - (CORNER_R - CLEARANCE):
            raise CheckFailed("finger notch reaches the corner radius: it would eat the corner")
        if RIB < 1.0:
            raise CheckFailed(f"rib {RIB} mm is under 2 extrusion lines: holes will merge")
        if FRAME_W < 3.0:
            raise CheckFailed(f"frame {FRAME_W} mm is too narrow to carry the outline")
        if PLATE_W - 2 * FRAME_W < PITCH_X:
            raise CheckFailed("no room for a single hex hole: shrink HOLE_R/RIB or FRAME_W")


if __name__ == "__main__":
    CaseInsert.main()
