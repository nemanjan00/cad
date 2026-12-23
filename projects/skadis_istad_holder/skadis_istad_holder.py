"""SKÅDIS holder for a box of IKEA ISTAD resealable bags.

An open-top bin for the whole box (200 x 80 x 60 mm, its 200 mm side along
the board). A lip along the front wall reaches over the box's top front
edge, so pulling a bag out doesn't lift the box. To swap the box: slide it
back toward the board (the bin is deeper than the box by the lip), lift it
out, drop a new one in at the back and push it forward under the lip.

Hangs on two T-clips (cadlib.skadis.TClips): turn them to take the bin off
the board. Walls are honeycombed (hex holes) to save filament; the solid
discs around the clip seats stay.

Modelled in the cadlib.skadis frame (back face on XY at z=0, +Y up, the
board behind -Z); printed upright, as hung. Hex holes are flat-topped (a
short bridge, sides at 60°) and the lip's underside is a 45° chamfer: no
supports.
"""

import math
from functools import cached_property

from build123d import *

from cadlib.project import CheckFailed, Render
from cadlib.skadis import SEAT_D, SEAT_DEPTH, TCLIP_HANDLE, SkadisProject, TClips, slot_positions

# --- The box (owner's measurement) -------------------------------------------
BOX = (210.0, 90.0, 60.0)  # along the board (X), depth (Z), height (Y); owner measured 21 x 9 x 6 cm

# --- Bin ---------------------------------------------------------------------
CLEARANCE = 1.0  # per side around the box: cardboard isn't exact
WALL = 2.4
FLOOR = 2.4
CORNER_R = 3.0  # outside vertical corners
BACK_H = 45.0  # back wall; the side walls slope up from it to the front
LIP = 6.0  # front lip reaches this far in from the front wall
LIP_T = 2.0  # lip thickness above its chamfer
LIP_GAP = 1.0  # between the box top and the lip's underside

# --- Honeycomb ---------------------------------------------------------------
HEX_AF = 10.0  # hole across flats (0: solid walls)
HEX_WEB = 2.4  # plastic between holes
HEX_MARGIN = 4.0  # solid frame along every wall edge and around the clip seats

# TClips(): no supports, nothing to glue; clips printed flat, turned to lock.
MOUNT = TClips()
CLIP_Y = BACK_H / 2  # seat centres; the handle sweep (R15.1) must stay inside the back wall
CLIP_SLOTS = 4  # clips in the outer slots of a 4-slot row (120 mm apart)

# --- Derived -----------------------------------------------------------------
SWEEP = TCLIP_HANDLE[1] - TCLIP_HANDLE[0] + MOUNT.handle_clearance
BOX_Z0 = SEAT_DEPTH + SWEEP + 1.0  # the box's back face never goes nearer the board
INNER_W = BOX[0] + 2 * CLEARANCE
FRONT_IN = BOX_Z0 + BOX[1] + LIP + CLEARANCE  # inside face of the front wall (z)
OUTER = (INNER_W + 2 * WALL, FRONT_IN + WALL)  # X, Z
BOX_TOP = FLOOR + BOX[2]
LIP_Y0 = BOX_TOP + LIP_GAP - CLEARANCE  # chamfer foot on the front wall: LIP_GAP above the box's edge
FRONT_H = LIP_Y0 + LIP + LIP_T
SLOPE_END = FRONT_IN - LIP  # side walls reach full height here


def hex_holes(plane: Plane, outline: list[tuple[float, float]], thickness: float,
              keepouts: list[tuple[float, float, float]] = ()) -> Part | None:
    """Flat-topped hex holes through a wall: ``outline`` (polygon in the
    plane's local x, y; local y must be up) shrunk by HEX_MARGIN, minus
    ``keepouts`` circles (x, y, r) grown by HEX_MARGIN. Only whole holes."""
    with BuildSketch() as region:
        Polygon(*outline, align=None)
        offset(amount=-HEX_MARGIN, kind=Kind.INTERSECTION, mode=Mode.REPLACE)
        for x, y, r in keepouts:
            with Locations((x, y)):
                Circle(r + HEX_MARGIN, mode=Mode.SUBTRACT)
    area = region.sketch
    bb = area.bounding_box()
    pitch = HEX_AF + HEX_WEB
    dx, dy = pitch * math.sqrt(3) / 2, pitch  # flat-topped: columns offset by half a pitch
    c = bb.center()  # grid centred on the region, so the margins come out even
    nx, ny = int(bb.size.X / dx / 2) + 1, int(bb.size.Y / dy / 2) + 1
    holes = []
    for i in range(-nx, nx + 1):
        x = c.X + i * dx
        for j in range(-ny, ny + 1):
            y = c.Y + j * dy + (dy / 2 if i % 2 else 0)
            h = Pos(x, y) * RegularPolygon(HEX_AF / 2, 6, major_radius=False)
            if (h - area).area < 1e-3:
                holes.append(h)
    if not holes:
        return None
    cut = extrude(Sketch(holes), amount=thickness / 2 + 0.5, both=True)
    return plane.location * cut


class SkadisIstadHolder(SkadisProject):
    """SKÅDIS bin for a box of IKEA ISTAD bags, with a front lip."""

    MOUNT = MOUNT

    @cached_property
    def hooks(self) -> list[Pos]:
        row = slot_positions(cols=CLIP_SLOTS)
        return [Pos(0, CLIP_Y, 0) * p for p in (row[0], row[-1])]

    @cached_property
    def honeycomb(self) -> list[Part]:
        if not HEX_AF:
            return []
        w = INNER_W / 2
        seats = [(p.position.X, p.position.Y, SEAT_D / 2) for p in self.hooks]
        back = hex_holes(Plane.XY.offset(WALL / 2), [(-w, FLOOR), (w, FLOOR), (w, BACK_H), (-w, BACK_H)],
                         WALL, seats)
        front = hex_holes(Plane.XY.offset(FRONT_IN + WALL / 2),
                          [(-w, FLOOR), (w, FLOOR), (w, LIP_Y0), (-w, LIP_Y0)], WALL)
        # Left wall seen from outside: local x = Z, local y = Y; mirrored for the right.
        left_plane = Plane(origin=(-OUTER[0] / 2 + WALL / 2, 0, 0), x_dir=(0, 0, 1), z_dir=(-1, 0, 0))
        left = hex_holes(left_plane, [(WALL, FLOOR), (FRONT_IN, FLOOR), (FRONT_IN, LIP_Y0), (WALL, BACK_H)], WALL)
        cuts = [c for c in (back, front, left) if c is not None]
        if left is not None:
            cuts.append(mirror(left, about=Plane.YZ))
        return cuts

    @cached_property
    def hung(self) -> Part:
        def level(y: float) -> Plane:
            # Horizontal plane at height y; local x = X, local y = -Z.
            return Plane(origin=(0, y, 0), x_dir=(1, 0, 0), z_dir=(0, 1, 0))

        honeycomb = self.honeycomb  # built outside BuildPart (sketch objects)
        with BuildPart() as h:
            with BuildSketch(level(0)):
                with Locations((0, -OUTER[1] / 2)):
                    RectangleRounded(*OUTER, CORNER_R)
            extrude(amount=FRONT_H)
            # Side walls slope from BACK_H at the back to full height at SLOPE_END.
            # Plane.YZ: local x = Y, local y = Z.
            with BuildSketch(Plane.YZ.offset(-OUTER[0] / 2 - 1)):
                Polygon((BACK_H, -1), (FRONT_H, SLOPE_END), (FRONT_H + 1, SLOPE_END),
                        (FRONT_H + 1, -1), align=None)
            extrude(amount=OUTER[0] + 2, mode=Mode.SUBTRACT)
            with BuildSketch(level(FLOOR)):
                with Locations((0, -(WALL + FRONT_IN) / 2)):
                    Rectangle(INNER_W, FRONT_IN - WALL)
            extrude(amount=FRONT_H, mode=Mode.SUBTRACT)
            add(honeycomb, mode=Mode.SUBTRACT)
            # Lip: 45° chamfer underneath (prints without supports), flat top.
            with BuildSketch(Plane.YZ.offset(-INNER_W / 2)):
                Polygon((LIP_Y0, FRONT_IN), (LIP_Y0 + LIP, FRONT_IN - LIP), (FRONT_H, FRONT_IN - LIP),
                        (FRONT_H, FRONT_IN), align=None)
            extrude(amount=INNER_W)
            self.MOUNT.add(self.hooks)
        return h.part

    def box_at(self, z_back: float, lift: float = 0.0) -> Part:
        """The ISTAD box, centred across the bin, back face at ``z_back``."""
        return Pos(0, FLOOR + lift, z_back) * Box(*(BOX[0], BOX[2], BOX[1]), align=(Align.CENTER, Align.MIN, Align.MIN))

    @cached_property
    def box(self) -> Part:
        """In use: pushed forward under the lip."""
        return self.box_at(FRONT_IN - CLEARANCE - BOX[1])

    def build(self) -> Part:
        # Print as hung: Y (up on the board) becomes Z (up on the bed).
        part = Rot(90, 0, 0) * self.hung
        return part.moved(Pos(0, 0, -part.bounding_box().min.Z))

    def check(self) -> None:
        super().check()  # mounting on SKÅDIS, clip handle sweeps inside the back wall

        def hits(shape: Part) -> float:
            common = shape & self.hung
            return common.volume if common is not None else 0.0

        problems = []
        front_z = FRONT_IN - CLEARANCE - BOX[1]
        if hits(self.box) > 1e-3:
            problems.append("box doesn't fit under the lip")
        if hits(self.box_at(front_z, lift=LIP_GAP + 0.5)) < 1e-3:
            problems.append("box pushed forward can lift: the lip doesn't hold it")
        # Swap: slide back along the floor to BOX_Z0, then lift straight out.
        slide = Pos(0, FLOOR, BOX_Z0) * Box(BOX[0], BOX[2], BOX[1] + (front_z - BOX_Z0),
                                            align=(Align.CENTER, Align.MIN, Align.MIN))
        lift = Pos(0, FLOOR, BOX_Z0) * Box(BOX[0], BOX[2] + FRONT_H, BOX[1], align=(Align.CENTER, Align.MIN, Align.MIN))
        if hits(slide) > 1e-3:
            problems.append("box can't slide back")
        if hits(lift) > 1e-3:
            problems.append("box slid back can't lift out past the lip")
        if problems:
            raise CheckFailed("; ".join(problems))
        holes = sum(len(c.solids()) for c in self.honeycomb)
        print(f"bin: outside {OUTER[0]:.1f} x {OUTER[1]:.1f} x {FRONT_H:.1f} mm, lip over the box "
              f"{LIP - CLEARANCE:.0f} mm, {holes} hex holes, {self.hung.volume / 1000:.0f} cm³")

    def preview(self):
        return super().preview() + [("ISTAD box", self.box, 0.3)]

    def renders(self) -> list[Render]:
        parts = [p for _, p in self.parts]  # bin and clips as separate objects
        return [
            Render("render.svg", [*parts, self.box, self.board],
                   direction=(1.0, 0.8, 1.6), up=(0, 1, 0), width_px=560),
            Render("render_empty.svg", parts, direction=(1.0, 1.2, 1.6), up=(0, 1, 0)),
            Render("render_back.svg", parts, direction=(-1.2, 0.4, -1.4), up=(0, 1, 0)),
            Render("render_side.svg", [*parts, self.box], direction=(1, 0, 0), up=(0, 1, 0)),
        ]


if __name__ == "__main__":
    SkadisIstadHolder.main()
