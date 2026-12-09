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
from cadlib.slots import SlotSystem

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

# --- Organiser: slot plates (cadlib/slots.py) in a case-shaped perimeter -----
# Everything goes up to the lid seam: a flat plate in the lid (owner's) then
# closes every cell and holds the drawers in. Same slot profile as
# projects/slot_plates, but this tall: this project exports its own plates.
ORGANISER_TOP_GAP = 0.5  # below the lid seam
SLOTS = SlotSystem(height=DEPTH - ORGANISER_TOP_GAP)
GRID_NX, GRID_NY = 7, 5  # cells: 280 x 200 mm at 40 mm, centred on the flat floor
PERIM_RIB = 2.4  # ribs from the slotted wall out to the case wall
PERIM_JOINT = 10.0  # joint blocks, where the perimeter is split into pieces
# Drawers: each fills a region of the layout, (corner node, opposite corner
# node), sliding out toward the lid; open toward the handle side (+y), which
# is up when the case stands on its side, handle up. The region must be
# empty inside; its shape (minus perimeter, plates, stubs) is the drawer's.
DRAWERS = [((0, 0), (2, 2)), ((2, 0), (4, 2)), ((4, 2), (6, 5))]
DRAWER_CLEARANCE = 0.4  # per side, to the plates, stubs and perimeter
DRAWER_WALL = 1.2  # sides and bottom
DRAWER_END = 1.6  # back (on the case floor) and front (under the lid's plate)
PULL_W = 20.0  # finger notch in the front panel's open edge: width
PULL_D = 12.0  # ... and depth: hook a finger behind the front and pull
# The lid: closes the open side, hinged at the back (the case floor end) on
# a piece of filament through printed knuckles, like a safe deposit box.
LID_T = 1.6  # lid thickness; the drawer's walls stop LID_T + LID_GAP short
LID_GAP = 0.3  # lid to walls, and between knuckles
HINGE_R = 3.0  # knuckle radius
HINGE_PIN_HOLE = 2.0  # for 1.75 mm filament as the pin
HINGE_KNUCKLES = 5  # odd: the drawer gets the outer ones
LID_OPEN = 100  # the check swings the lid this far (degrees)

# The walls inside: (start node (i, j), "x" or "y", length in pitches). Nodes
# run i = 0 .. GRID_NX, j = 0 .. GRID_NY; ends on the outer nodes go into the
# perimeter's slots, every inner end gets a stub. A wall another wall meets
# must be split there (plates join only at stubs).
LAYOUT = [
    ((0, 2), "x", 1), ((1, 2), "x", 1), ((2, 2), "x", 2), ((4, 2), "x", 2), ((6, 2), "x", 1),
    ((2, 0), "y", 2), ((4, 0), "y", 2),
    ((1, 2), "y", 3), ((4, 2), "y", 3), ((6, 2), "y", 3),
]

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


def _tail(grow: float = 0.0, height: float = RING_H) -> Part:
    """A dovetail pointing +X from the joint plane x = 0, centred on y = 0;
    `grow` widens it all round (the socket)."""
    neck, head = TAIL_NECK / 2 + grow, TAIL_HEAD / 2 + grow
    outline = Polygon((-1, -neck), (0, -neck), (TAIL_DEPTH + grow, -head),
                      (TAIL_DEPTH + grow, head), (0, neck), (-1, neck), align=None)
    return extrude(outline, amount=height + 2).moved(Location((0, 0, -1)))


# The organiser grid: nodes every pitch; the outer ones are virtual - their
# slots are in the perimeter's slotted wall, whose face is SLOTS.half in
# from them, like a stub's.
_GX, _GY = GRID_NX * SLOTS.pitch / 2, GRID_NY * SLOTS.pitch / 2
_FX, _FY = _GX - SLOTS.half, _GY - SLOTS.half  # slotted wall: inner face
_BX, _BY = _FX + SLOTS.slot_depth, _FY + SLOTS.slot_depth  # ... and back
# Perimeter joints, mid-cell so they miss the slots and ribs
_PJX = _GX - 1.5 * SLOTS.pitch
_PJY = _GY - 1.5 * SLOTS.pitch


def _node(i: int, j: int) -> tuple[float, float]:
    """Grid node (i, j), i = 0 .. GRID_NX, j = 0 .. GRID_NY, in case coordinates."""
    return (-_GX + i * SLOTS.pitch, -_GY + j * SLOTS.pitch)


def _edge_slots() -> list[tuple[tuple[float, float], float]]:
    """Every slot in the perimeter: (node, direction the plate comes from)."""
    out = []
    for i in range(1, GRID_NX):
        out += [(_node(i, 0), 90), (_node(i, GRID_NY), -90)]
    for j in range(1, GRID_NY):
        out += [(_node(0, j), 0), (_node(GRID_NX, j), 180)]
    return out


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

    @cached_property
    def perimeter(self) -> dict[str, Part]:
        """The organiser's perimeter in assembled position, by compass name:
        a slotted wall on the grid's edge (a T-slot at every grid line),
        ribs out to the case wall, split mid-cell into 8 pieces joined by
        dovetails in joint blocks. Corners carry the sockets."""
        h = SLOTS.height
        outer = _cavity(RING_CLEARANCE, top=h)
        wall = extrude(Rectangle(2 * _BX, 2 * _BY) - Rectangle(2 * _FX, 2 * _FY), amount=h)
        far = FLOOR_L  # past the case wall
        ribs = []
        for (x, y), toward in _edge_slots():  # a rib behind every slot
            if toward in (90, -90):
                y0 = _BY - 0.5 if y > 0 else -far
                ribs.append(Pos(x, (y0 + (far if y > 0 else -_BY + 0.5)) / 2, h / 2)
                            * Box(PERIM_RIB, far - _BY + 0.5, h))
            else:
                x0 = _BX - 0.5 if x > 0 else -far
                ribs.append(Pos((x0 + (far if x > 0 else -_BX + 0.5)) / 2, y, h / 2)
                            * Box(far - _BX + 0.5, PERIM_RIB, h))
        for sx in (1, -1):  # corner ribs, on the diagonal
            for sy in (1, -1):
                ribs.append(Pos(sx * (_BX + 20), sy * (_BY + 20), h / 2)
                            * Rotation(0, 0, 45 * sx * sy) * Box(60, PERIM_RIB, h))
        blocks = []  # joint blocks, across the wall and out to the case wall
        for sx in (1, -1):
            for sy in (1, -1):
                blocks.append(Pos(sx * _PJX, sy * (_FY + far) / 2, h / 2) * Box(PERIM_JOINT, far - _FY, h))
                blocks.append(Pos(sx * (_FX + far) / 2, sy * _PJY, h / 2) * Box(far - _FX, PERIM_JOINT, h))
        whole = (wall + ribs + blocks) & outer
        for node, toward in _edge_slots():
            whole -= SLOTS.slot(node, toward)
        big = FLOOR_L

        def clip(x0, y0, x1, y1):
            return whole & Pos((x0 + x1) / 2, (y0 + y1) / 2, h / 2) * Box(x1 - x0, y1 - y0, h + 2)

        pieces = {
            "N": clip(-_PJX, _PJY, _PJX, big), "S": clip(-_PJX, -big, _PJX, -_PJY),
            "E": clip(_PJX, -_PJY, big, _PJY), "W": clip(-big, -_PJY, -_PJX, _PJY),
            "NE": clip(_PJX, _PJY, big, big), "NW": clip(-big, _PJY, -_PJX, big),
            "SE": clip(_PJX, -big, big, -_PJY), "SW": clip(-big, -big, -_PJX, -_PJY),
        }
        # dovetails mid-block, between the slotted wall's face and the case
        # wall at the floor (the narrowest place, over the floor curve)
        ty = (_FY + (FLOOR_W + CASE_GROW_W) / 2 - FLOOR_SETBACK_W - RING_CLEARANCE) / 2
        tx = (_FX + (FLOOR_L + CASE_GROW_L) / 2 - FLOOR_SETBACK_L - RING_CLEARANCE) / 2
        joints = [("N", "NE", (_PJX, ty), 0), ("N", "NW", (-_PJX, ty), 180),
                  ("S", "SE", (_PJX, -ty), 0), ("S", "SW", (-_PJX, -ty), 180),
                  ("E", "NE", (tx, _PJY), 90), ("E", "SE", (tx, -_PJY), -90),
                  ("W", "NW", (-tx, _PJY), 90), ("W", "SW", (-tx, -_PJY), -90)]
        for edge, corner, (x, y), angle in joints:
            at = Location((x, y, 0), (0, 0, angle))
            pieces[edge] = pieces[edge] + (outer & _tail(height=h).moved(at))
            pieces[corner] = pieces[corner] - _tail(TAIL_CLEARANCE, height=h).moved(at)
        return pieces

    @cached_property
    def layout(self) -> dict[str, Part]:
        """The organiser's walls from LAYOUT: plates, and a stub at every
        inner end (outer ends go into the perimeter's slots)."""
        walls = LAYOUT
        pieces: dict[str, Part] = {}
        nodes = set()
        for (i, j), d, n in walls:
            p = SLOTS.plate(n) if d == "x" else SLOTS.plate(n).moved(Location((0, 0, 0), (0, 0, 90)))
            pieces[f"plate {n} {d} @{i},{j}"] = Pos(*_node(i, j), 0) * p
            nodes |= {(i, j), (i + n, j) if d == "x" else (i, j + n)}
        for i, j in sorted(nodes):
            if 0 < i < GRID_NX and 0 < j < GRID_NY:  # outer nodes are perimeter slots
                pieces[f"stub @{i},{j}"] = Pos(*_node(i, j), 0) * SLOTS.stub()
        return pieces

    def drawer_footprint(self, region) -> Sketch:
        """A region's free space at the floor, from outlines: inside the
        perimeter's face, minus every plate (a strip T wide) and stub (a
        full square) - so empty T-slots leave no recesses - minus
        DRAWER_CLEARANCE, cut below any stub notching its top edge."""
        (i0, j0), (i1, j1) = region
        (x0, y0), (x1, y1) = _node(min(i0, i1), min(j0, j1)), _node(max(i0, i1), max(j0, j1))
        free = Pos((x0 + x1) / 2, (y0 + y1) / 2) * Rectangle(x1 - x0, y1 - y0)
        free &= Rectangle(2 * _FX, 2 * _FY)
        for (i, j), d, n in LAYOUT:
            (ax, ay) = _node(i, j)
            (bx, by) = _node(i + n, j) if d == "x" else _node(i, j + n)
            w, h = (bx - ax, SLOTS.t) if d == "x" else (SLOTS.t, by - ay)
            free -= Pos((ax + bx) / 2, (ay + by) / 2) * Rectangle(w, h)
        for k in self.layout:
            if k.startswith("stub"):
                i, j = map(int, k.split("@")[1].split(","))
                free -= Pos(*_node(i, j)) * Rectangle(2 * SLOTS.half, 2 * SLOTS.half)
        faces = free.faces()
        if len(faces) != 1:
            raise CheckFailed(f"drawer region {region} is split by a wall into {len(faces)} parts")
        foot = offset(faces[0], -DRAWER_CLEARANCE)
        # The lid spans the full width at the top, so the drawer stops below
        # any stub notching its top (+y) edge: a stub runs the full depth.
        bb = foot.bounding_box()
        missing = (Pos(bb.center().X, bb.center().Y) * Rectangle(bb.size.X, bb.size.Y)) - foot
        top_notches = [f for f in missing.faces() if f.bounding_box().max.Y > bb.max.Y - 1e-3]
        if top_notches:
            y = min(f.bounding_box().min.Y for f in top_notches)
            foot &= Pos(bb.center().X, (bb.min.Y + y) / 2) * Rectangle(bb.size.X + 2, y - bb.min.Y)
        return foot

    def drawer(self, region) -> tuple[Part, Part]:
        """A drawer for `region`, in place, and its lid: the drawer is the
        footprint the full organiser height, hollow, open toward +y (the
        handle side) with its walls stopping short of the top; the lid fills
        the top, hinged at the back (z = 0, the case floor end) on knuckles
        with a filament pin. A finger notch in the front panel pulls the
        drawer and pushes the lid up."""
        foot = self.drawer_footprint(region)
        length = SLOTS.height
        bb = foot.bounding_box()
        top = bb.max.Y
        walls_top = top - LID_T - LID_GAP
        body = extrude(foot, amount=length)
        inner = offset(foot, -DRAWER_WALL)
        body -= extrude(inner, amount=length - 2 * DRAWER_END).moved(Location((0, 0, DRAWER_END)))
        body -= Pos(bb.center().X, (walls_top + top + 2) / 2, length / 2) * Box(bb.size.X + 2, top + 2 - walls_top,
                                                                              length + 2)
        # the pull: a U-notch down from the front panel's top
        ibb = inner.bounding_box()
        w = min(PULL_W, ibb.size.X - 4)
        bottom = walls_top - PULL_D + w / 2  # centre of the U's round bottom
        notch = (Pos(ibb.center().X, (bottom + walls_top + 1) / 2, 0) * Rectangle(w, walls_top + 1 - bottom)
                 + Pos(ibb.center().X, bottom, 0) * Circle(w / 2))
        body -= extrude(notch, amount=DRAWER_END + 2).moved(Location((0, 0, length - DRAWER_END - 1)))

        # the lid: the footprint's top strip (narrower if stubs notch the top
        # corners), from the hinge axis to the front
        strip = foot & Pos(bb.center().X, top - LID_T / 2) * Rectangle(bb.size.X + 2, LID_T)
        sx = strip.bounding_box()
        ya, za = top - HINGE_R, HINGE_R  # hinge axis, along X
        lid = Pos(sx.center().X, top - LID_T / 2, (za + length) / 2) * Box(sx.size.X, LID_T, length - za)

        # knuckles across the lid's width; drawer: even (outer), lid: odd
        n = HINGE_KNUCKLES
        seg = (sx.size.X - (n - 1) * LID_GAP) / n
        for k in range(n):
            x0 = sx.min.X + k * (seg + LID_GAP)
            mine = Plane.YZ.offset(x0)
            knuckle = mine * Pos(ya, za) * Circle(HINGE_R)
            clear = Plane.YZ.offset(x0 - LID_GAP) * Pos(ya, za) * Circle(HINGE_R + LID_GAP)
            if k % 2 == 0:  # drawer: knuckle + a 45 deg gusset down to the back wall, so it prints
                gusset = mine * Polygon((ya, 0), (ya, za + 0.7 * HINGE_R),
                                        (ya - za - 0.7 * HINGE_R, 0), align=None)
                body += extrude(knuckle + gusset, amount=seg)
                lid -= extrude(clear, amount=seg + 2 * LID_GAP)
            else:
                lid += extrude(knuckle, amount=seg)
                body -= extrude(clear, amount=seg + 2 * LID_GAP)
        pin = extrude(Plane.YZ.offset(sx.min.X - 1) * Pos(ya, za) * Circle(HINGE_PIN_HOLE / 2), amount=sx.size.X + 2)
        return body - pin, lid - pin

    @cached_property
    def drawers(self) -> dict[str, Part]:
        """Every drawer and its lid, in place, closed."""
        out = {}
        for r in DRAWERS:
            name = f"drawer {r[0][0]},{r[0][1]}-{r[1][0]},{r[1][1]}"
            out[name], out[f"{name} lid"] = self.drawer(r)
        return out

    def drawer_prints(self) -> list[tuple[str, Part, int]]:
        """Each drawer on its bottom, open side up; each lid flat, outside
        face down. Knuckles: the drawer's sit on gussets, the lid's on the bed."""
        out = []
        for (a, b) in DRAWERS:
            body, lid = self.drawer((a, b))
            for name, p in ((f"drawer_{a[0]}{a[1]}_{b[0]}{b[1]}", Rotation(90, 0, 0) * body),  # +y -> +z
                            (f"drawer_{a[0]}{a[1]}_{b[0]}{b[1]}_lid", Rotation(-90, 0, 0) * lid)):  # +y -> -z
                bb = p.bounding_box()
                out.append((name, Pos(-bb.center().X, -bb.center().Y, -bb.min.Z) * p, 1))
        return out

    def perimeter_prints(self) -> list[tuple[str, Part, int]]:
        """The distinct perimeter pieces, upside down (no overhangs):
        NE = SW and NW = SE turned 180 deg; NE and NW are mirror images."""
        flip = Rotation(180, 0, 0)
        out = []
        for name, key in (("perimeter_corner_a", "NE"), ("perimeter_corner_b", "NW"),
                          ("perimeter_edge_long", "N"), ("perimeter_edge_short", "E")):
            p = flip * self.perimeter[key]
            bb = p.bounding_box()
            out.append((name, Pos(-bb.center().X, -bb.center().Y, -bb.min.Z) * p, 2))
        return out

    def extra_parts(self) -> list[tuple[str, Part, int]]:
        return ([("edge_long", self.edge_long, 2), ("edge_short", self.edge_short, 2)]
                + self.ring_prints() + self.perimeter_prints() + self.organiser_prints() + self.drawer_prints())

    def organiser_prints(self) -> list[tuple[str, Part, int]]:
        """Stubs and plates for LAYOUT, standing as assembled (no overhangs)."""
        lengths = sorted({n for _, _, n in LAYOUT})
        stubs = sum(1 for k in self.layout if k.startswith("stub"))
        out = [("stub", SLOTS.stub(), stubs)] if stubs else []
        return out + [(f"plate_{n}", SLOTS.plate(n), sum(1 for *_, m in LAYOUT if m == n)) for n in lengths]

    def export(self) -> None:
        super().export()
        export_step(self.case, self.build_dir / f"{self.name}_case.step")
        print(f"  + {self.name}_case.step (case interior, reference only)")

    def preview(self) -> list[tuple[str, Shape, float]]:
        names = ["corner"] * 4 + ["edge_long"] * 2 + ["edge_short"] * 2
        at_top = [Pos(0, 0, DEPTH - THICKNESS) * s for s in self.assembly]
        organiser = [(f"perimeter_{k}", p, 1.0) for k, p in self.perimeter.items()]
        organiser += [(k, p, 1.0) for k, p in self.layout.items()]
        organiser += [(k, p, 1.0) for k, p in self.drawers.items()]
        return organiser + [("case", self.case, 0.25)]

    def renders(self) -> list[Render]:
        organiser = list(self.perimeter.values()) + list(self.layout.values()) + list(self.drawers.values())
        return [Render("render.svg", self.assembly), Render("render_ring.svg", list(self.ring.values())),
                Render("render_organiser.svg", organiser, width_px=640),
                Render("render_organiser_top.svg", organiser, direction=(0, 0, 1), up=(0, 1, 0), width_px=640),
                Render("render_drawer.svg", self.drawer_open(DRAWERS[-1], 70), direction=(1.0, -1.6, 1.1))]

    def drawer_open(self, region, angle: float) -> list[Part]:
        """A drawer and its lid swung `angle` degrees open, open side up
        (as it sits with the case standing, and as it prints)."""
        body, lid = self.drawer(region)
        top = self.drawer_footprint(region).bounding_box().max.Y
        lid = lid.rotate(Axis((0, top - HINGE_R, HINGE_R), (1, 0, 0)), -angle)
        return [Rotation(90, 0, 0) * p for p in (body, lid)]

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
        self.check_organiser()

    def check_organiser(self) -> None:
        """The perimeter fits the case, nothing in the example overlaps,
        plates are held in the perimeter's slots, and every wall stands on
        the flat floor from z = 0 - no gap for small parts to slip under."""
        case, perimeter, layout = self.case, self.perimeter, self.layout
        if _BX > (FLOOR_L + CASE_GROW_L) / 2 - FLOOR_SETBACK_L or _BY > (FLOOR_W + CASE_GROW_W) / 2 - FLOOR_SETBACK_W:
            raise CheckFailed(f"the slotted wall ({2 * _BX:.1f} x {2 * _BY:.1f}) runs over the floor curve: "
                              "walls wouldn't stand on the flat floor")
        for name, p in perimeter.items():
            if len(p.solids()) != 1:
                raise CheckFailed(f"perimeter piece {name} is {len(p.solids())} solids")
            out = (p - case).volume
            if out > 0.01:
                raise CheckFailed(f"perimeter piece {name} sticks out of the case by {out:.2f} mm3")
        def near(a, b) -> bool:  # bounding boxes meet (a cheap pre-filter)
            return (a.min.X <= b.max.X and b.min.X <= a.max.X and a.min.Y <= b.max.Y
                    and b.min.Y <= a.max.Y and a.min.Z <= b.max.Z and b.min.Z <= a.max.Z)

        pieces = ([(f"perimeter {k}", p) for k, p in perimeter.items()] + list(layout.items())
                  + list(self.drawers.items()))
        boxes = [p.bounding_box() for _, p in pieces]
        for i, (a, pa) in enumerate(pieces):
            for j in range(i + 1, len(pieces)):
                b, pb = pieces[j]
                if not near(boxes[i], boxes[j]):
                    continue
                both = (pa & pb).volume
                if both > 0.01:
                    raise CheckFailed(f"{a} and {b} overlap by {both:.2f} mm3")
        # standing on the floor: each wall's footprint at the bottom is its
        # full cross-section (nothing cut away by the floor curve) and lies
        # on the flat floor
        flat = case & Pos(0, 0, 0.05) * Box(2 * FLOOR_L, 2 * FLOOR_L, 0.1)

        def area(shape, z):
            cut = shape & Pos(0, 0, z) * Box(2 * FLOOR_L, 2 * FLOOR_L, 0.1)
            return cut.volume / 0.1 if cut else 0.0

        band = Pos(0, 0, SLOTS.height / 2) * Box(2 * _BX, 2 * _BY, SLOTS.height + 2)
        walls = [(f"perimeter {k} (slotted wall)", p & band) for k, p in perimeter.items()] + list(layout.items())
        for name, p in walls:
            if p.bounding_box().min.Z > 1e-6:
                raise CheckFailed(f"{name} doesn't reach the floor (bottom at z = {p.bounding_box().min.Z:.2f})")
            bottom, middle = area(p, 0.05), area(p, SLOTS.height / 2)
            if abs(bottom - middle) > 0.5:
                raise CheckFailed(f"{name}: {middle - bottom:.1f} mm2 of its footprint misses the floor")
            off = ((p & Pos(0, 0, 0.05) * Box(2 * FLOOR_L, 2 * FLOOR_L, 0.1)) - flat).volume / 0.1
            if off > 0.5:
                raise CheckFailed(f"{name}: {off:.1f} mm2 of its footprint is off the flat floor")
        # drawer regions: no two share a cell (overlapping drawers that are
        # identical would otherwise collapse into one, unchecked)
        def cells(region):
            (i0, j0), (i1, j1) = region
            return {(i, j) for i in range(min(i0, i1), max(i0, i1)) for j in range(min(j0, j1), max(j0, j1))}
        for a in range(len(DRAWERS)):
            for b in range(a + 1, len(DRAWERS)):
                if cells(DRAWERS[a]) & cells(DRAWERS[b]):
                    raise CheckFailed(f"drawers {DRAWERS[a]} and {DRAWERS[b]} share cells")
        # drawers: inside the case, and really DRAWER_CLEARANCE free all round
        # (nudged just under it, they still touch nothing); everything is a
        # prism along Z, so they slide out toward the lid
        walls_only = [p for k, p in pieces if not k.startswith("drawer")]
        for name, d in self.drawers.items():
            out = (d - case).volume
            if out > 0.01:
                raise CheckFailed(f"{name} sticks out of the case by {out:.2f} mm3")
            nudge = DRAWER_CLEARANCE - 0.05
            for move in ((nudge, 0, 0), (-nudge, 0, 0), (0, nudge, 0), (0, -nudge, 0)):
                moved = d.moved(Location(move))
                hit = sum((moved & w).volume for w in walls_only if near(w.bounding_box(), moved.bounding_box()))
                if hit > 0.01:
                    raise CheckFailed(f"{name} has less than {DRAWER_CLEARANCE} mm clearance ({move})")
        # every lid swings open on its hinge without touching its drawer
        for (a, b) in DRAWERS:
            body, lid = self.drawer((a, b))
            top = self.drawer_footprint((a, b)).bounding_box().max.Y
            axis = Axis((0, top - HINGE_R, HINGE_R), (1, 0, 0))
            for angle in range(10, LID_OPEN + 1, 10):
                hit = (lid.rotate(axis, -angle) & body).volume
                if hit > 0.01:
                    raise CheckFailed(f"lid of drawer {a}-{b} hits the drawer at {angle} deg ({hit:.2f} mm3)")
        # a plate in a perimeter slot is held: only up
        node, toward = _edge_slots()[0]
        plate = Pos(*node, 0) * SLOTS.plate(1).moved(Location((0, 0, 0), (0, 0, toward)))
        held = Compound(children=[p for p in perimeter.values() if near(p.bounding_box(), plate.bounding_box())])
        for what, move in (("pulled out", (0, 0.4, 0)), ("slid along", (0.4, 0, 0))):
            if (plate.moved(Location(move)) & held).volume < 0.01:
                raise CheckFailed(f"a plate in a perimeter slot can be {what}: the slot doesn't hold it")
        if (plate.moved(Location((0, 0, 5))) & held).volume > 0.01:
            raise CheckFailed("a plate can't slide up out of a perimeter slot")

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
