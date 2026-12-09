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
# The owner's case vs the drawing (within its +/-1.5%): the floor ring sat
# loose, and the flexing top frame got within ~1-2 mm of the floor
# transition. Added to the whole cavity's length and width, floor to top
# (total, not per side). drawing_check.py checks the model with these at 0.
CASE_GROW_L = 2.0
CASE_GROW_W = 2.0

# --- Frame -------------------------------------------------------------------
CLEARANCE = 0.3  # per side, so the pieces drop in without force
FRAME_W = 8.0  # ring width
LAYER_H = 0.2  # slicer layer height
LAYERS = 3  # thickness = LAYER_H * LAYERS; 3 so the strips lie flat
TANGENT = 40.0  # straight run on each corner piece past the arc

# --- Floor ring: a thick, interlocking fit test that sits on the floor ----------
RING_H = 8.0  # covers the floor transition (FLOOR_RISE) and the first mm of wall
RING_W = 12.0  # band width, measured in from the walls
RING_CLEARANCE = 0.3  # per side, to the case walls and transition
TAIL_NECK = 3.0  # dovetail width at the joint
TAIL_HEAD = 5.0  # dovetail width at its end
TAIL_DEPTH = 4.0  # how far the dovetail reaches into the corner piece
TAIL_CLEARANCE = 0.05  # per side, dovetail to socket: 0.15 printed loose (PETG HF, X2D)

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


def _section(z: float, inset_l: float = 0.0, inset_w: float = 0.0) -> Sketch:
    """The case's wall-line outline at height z, inset per axis."""
    t = z / WALL_H
    length = FLOOR_L + (OPEN_L - FLOOR_L) * t + CASE_GROW_L - 2 * inset_l
    width = FLOOR_W + (OPEN_W - FLOOR_W) * t + CASE_GROW_W - 2 * inset_w
    radius = CORNER_R - (inset_l + inset_w) / 2
    return Plane.XY.offset(z) * RectangleRounded(length, width, radius)


def _setback(z: float, floor: float) -> float:
    """Inset of the floor transition from the wall line: a straight chamfer
    from (floor, 0) to (0, FLOOR_RISE), bowed by FLOOR_SAG."""
    u = z / FLOOR_RISE
    bow = FLOOR_SAG * math.hypot(floor, FLOOR_RISE) / FLOOR_RISE
    return floor * (1 - u) - bow * math.sin(math.pi * u)


def _cavity(inset: float = 0.0, top: float = DEPTH) -> Part:
    """The base interior shrunk by `inset` all round (sideways), up to `top`."""
    zs = [FLOOR_RISE * i / 6 for i in range(7)]
    part = loft([_section(z, _setback(z, FLOOR_SETBACK_L) + inset, _setback(z, FLOOR_SETBACK_W) + inset)
                 for z in zs])
    wall_top = min(top, WALL_H)
    part += loft([_section(FLOOR_RISE, inset, inset), _section(wall_top, inset, inset)], ruled=True)
    if top > WALL_H:
        part += extrude(_section(WALL_H, inset, inset), amount=top - WALL_H)
    return part


# Floor ring joints, like the frame's: x = +/-RJX on the long sides, y = +/-RJY
RJX = (FLOOR_L + CASE_GROW_L) / 2 - CORNER_R - TANGENT
RJY = (FLOOR_W + CASE_GROW_W) / 2 - CORNER_R - TANGENT
_RING_IN = RING_CLEARANCE + RING_W  # inner edge, in from the wall line at the floor
# dovetails sit mid-band at the floor, where the band is narrowest (the transition)
_TAIL_Y = (FLOOR_W + CASE_GROW_W) / 2 - (FLOOR_SETBACK_W + RING_CLEARANCE + _RING_IN) / 2  # on the long sides
_TAIL_X = (FLOOR_L + CASE_GROW_L) / 2 - (FLOOR_SETBACK_L + RING_CLEARANCE + _RING_IN) / 2  # on the short sides


def _tail(grow: float = 0.0) -> Part:
    """A dovetail pointing +X from the joint plane x = 0, centred on y = 0;
    `grow` widens it all round (the socket)."""
    neck, head = TAIL_NECK / 2 + grow, TAIL_HEAD / 2 + grow
    outline = Polygon((-1, -neck), (0, -neck), (TAIL_DEPTH + grow, -head),
                      (TAIL_DEPTH + grow, head), (0, neck), (-1, neck), align=None)
    return extrude(outline, amount=RING_H + 2).moved(Location((0, 0, -1)))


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
        return _cavity()

    @cached_property
    def ring(self) -> dict[str, Part]:
        """The floor ring's 8 pieces in assembled position, by compass name:
        corners carry sockets, edges carry the dovetails."""
        outer = _cavity(RING_CLEARANCE, top=RING_H)
        inner = extrude(_section(0, _RING_IN, _RING_IN), amount=RING_H)
        if CORNER_R - _RING_IN < 1:  # the inset outline's corners would vanish
            inner = extrude(RectangleRounded(FLOOR_L + CASE_GROW_L - 2 * _RING_IN,
                                             FLOOR_W + CASE_GROW_W - 2 * _RING_IN, 1), amount=RING_H)
        band = outer - inner
        big = FLOOR_L

        def clip(x0, y0, x1, y1):
            return band & Pos((x0 + x1) / 2, (y0 + y1) / 2, RING_H / 2) * Box(x1 - x0, y1 - y0, RING_H + 2)

        pieces = {
            "N": clip(-RJX, RJY, RJX, big), "S": clip(-RJX, -big, RJX, -RJY),
            "E": clip(RJX, -RJY, big, RJY), "W": clip(-big, -RJY, -RJX, RJY),
            "NE": clip(RJX, RJY, big, big), "NW": clip(-big, RJY, -RJX, big),
            "SE": clip(RJX, -big, big, -RJY), "SW": clip(-big, -big, -RJX, -RJY),
        }
        # (edge, corner, where the joint is, direction the tail points)
        joints = [("N", "NE", (RJX, _TAIL_Y), 0), ("N", "NW", (-RJX, _TAIL_Y), 180),
                  ("S", "SE", (RJX, -_TAIL_Y), 0), ("S", "SW", (-RJX, -_TAIL_Y), 180),
                  ("E", "NE", (_TAIL_X, RJY), 90), ("E", "SE", (_TAIL_X, -RJY), -90),
                  ("W", "NW", (-_TAIL_X, RJY), 90), ("W", "SW", (-_TAIL_X, -RJY), -90)]
        for edge, corner, (x, y), angle in joints:
            at = Location((x, y, 0), (0, 0, angle))
            pieces[edge] = pieces[edge] + (outer & _tail().moved(at))
            pieces[corner] = pieces[corner] - _tail(TAIL_CLEARANCE).moved(at)
        return pieces

    def ring_prints(self) -> list[tuple[str, Part, int]]:
        """The distinct ring pieces, upside down for printing (no overhangs):
        NE = SW and NW = SE turned 180 deg, but NE and NW are mirror images."""
        flip = Rotation(180, 0, 0)
        out = []
        for name, key in (("ring_corner_a", "NE"), ("ring_corner_b", "NW"),
                          ("ring_edge_long", "N"), ("ring_edge_short", "E")):
            p = flip * self.ring[key]
            bb = p.bounding_box()
            out.append((name, Pos(-bb.center().X, -bb.center().Y, -bb.min.Z) * p, 2))
        return out

    def extra_parts(self) -> list[tuple[str, Part, int]]:
        return [("edge_long", self.edge_long, 2), ("edge_short", self.edge_short, 2)] + self.ring_prints()

    def export(self) -> None:
        super().export()
        export_step(self.case, self.build_dir / f"{self.name}_case.step")
        print(f"  + {self.name}_case.step (case interior, reference only)")

    def preview(self) -> list[tuple[str, Shape, float]]:
        names = ["corner"] * 4 + ["edge_long"] * 2 + ["edge_short"] * 2
        at_top = [Pos(0, 0, DEPTH - THICKNESS) * s for s in self.assembly]
        ring = [(f"ring_{k}", p, 1.0) for k, p in self.ring.items()]
        return [(n, s, 1.0) for n, s in zip(names, at_top)] + ring + [("case", self.case, 0.25)]

    def renders(self) -> list[Render]:
        return [Render("render.svg", self.assembly), Render("render_ring.svg", list(self.ring.values()))]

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
        self.check_ring()

    def check_ring(self) -> None:
        # narrowest band: at the floor, between the transition and the inner edge
        band = _RING_IN - max(FLOOR_SETBACK_L, FLOOR_SETBACK_W) - RING_CLEARANCE
        if band < TAIL_HEAD + 2 * TAIL_CLEARANCE + 2.0:
            raise CheckFailed(f"ring band {band:.1f} mm at the floor is too narrow for a "
                              f"{TAIL_HEAD} mm dovetail and its socket")
        if RING_H < FLOOR_RISE + 1:
            raise CheckFailed(f"ring {RING_H} mm tall doesn't reach past the floor transition ({FLOOR_RISE})")
        case, pieces = self.case, self.ring
        for name, p in pieces.items():
            if len(p.solids()) != 1:
                raise CheckFailed(f"ring piece {name} is {len(p.solids())} solids")
            out = (p - case).volume
            if out > 0.01:
                raise CheckFailed(f"ring piece {name} sticks out of the case by {out:.2f} mm3")
        names = list(pieces)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                both = (pieces[a] & pieces[b]).volume
                if both > 0.01:
                    raise CheckFailed(f"ring pieces {a} and {b} overlap by {both:.2f} mm3")


if __name__ == "__main__":
    CaseInsert.main()
