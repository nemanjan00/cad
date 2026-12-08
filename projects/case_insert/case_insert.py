"""Fit-test base plate for a Plastica Panaro MAX 235H105S case.

Before designing the real insert, print this plate and drop it into the
case: it confirms the interior length/width, the corner radius and whether
the walls taper, none of which the listing specifies (it gives only the
nominal 235 x 180 x 106 mm interior of the whole case, base + lid).

If the plate doesn't drop flat to the floor: the walls taper inward or the
corners are rounder than CORNER_R. Measure the real floor with calipers,
update the parameters below and reprint. A finger notch in one long edge
lets you pry the plate back out.

To save filament the plate is a solid frame (which carries the exact test
outline) filled with a hex mesh a couple of layers thick.
"""

import math

from build123d import *

from cadlib.project import CheckFailed, Project

# --- Case interior (nominal from the listing; MEASURE the real case) ---------
INNER_L = 235.0  # interior length at floor level
INNER_W = 180.0  # interior width at floor level
CORNER_R = 8.0  # interior corner radius: placeholder, caliper the case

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
