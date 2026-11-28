"""SKÅDIS cradle bracket for an IKEA SOCKERBIT box (26 x 19 x 15 cm).

Two of these hold the box, its 26 cm side along the board: the box stands on
the arms, a lip at the front stops it sliding out. Each bracket hangs from
one slot column on two hooks 40 mm apart; the brackets go 4 columns
(160 mm) apart.

Printed lying on its side: the profile is flat on the bed, the hooks lie in
the layer plane (no supports, bending load along the layers).

Modelled in the cadlib.skadis frame (back on XY at z=0, +Y up, hooks along
-Z); the arm's top surface is at y=0.
"""

import warnings
from functools import cached_property

from build123d import *

from cadlib.project import CheckFailed, Render
from cadlib.skadis import NOMINAL, IntegratedHooks, SkadisProject, panel

# --- The box (IKEA SOCKERBIT 503.161.82) -----------------------------------
# IKEA lists only the outer size (26 x 19 x 15 cm). The sides taper; the
# bottom footprint is an ESTIMATE until measured.
BOX_TOP = (260.0, 190.0)  # width (along the board) x depth, at the rim
BOX_BOTTOM = (245.0, 175.0)  # ESTIMATE: measure the bottom outside
BOX_HEIGHT = 150.0
BOX_MEASURED = False  # set True once BOX_BOTTOM is measured

# --- Bracket ---------------------------------------------------------------
THICKNESS = 10.0  # along the board (X); also the print height
PLATE_T = 6.0  # back plate (Z)
ARM_H = 8.0  # arm height at the front
LIP_H = 10.0  # front lip above the arm
LIP_T = 4.0
GUSSET_REACH = 0.6  # brace meets the arm at this fraction of its length
CLEARANCE = 2.0  # between the box bottom and the lip
COLUMN_SPACING = 4  # slot columns between the two brackets (40 mm each)
HOOK_TOP_Y = -12.0  # slot center of the upper hook, below the arm top
HOOK_ROW_SPAN = 40.0  # second hook this far below (rectangular grid)
HOOK_W = NOMINAL.slot_w - 0.6
# Integrated: printed on its side the hooks need no supports (flush with the
# bed face), so there's no reason to glue them in here.
MOUNT = IntegratedHooks(hook={"width": HOOK_W})

# The box rests with its rim against the board, so its bottom starts
# (top depth - bottom depth) / 2 in front of the board.
BOX_SETBACK = (BOX_TOP[1] - BOX_BOTTOM[1]) / 2
ARM_LEN = BOX_SETBACK + BOX_BOTTOM[1] + CLEARANCE  # board to inside of the lip
SPACING = COLUMN_SPACING * NOMINAL.pitch


class SkadisSockerbitBracket(SkadisProject):
    """SKÅDIS cradle bracket for an IKEA SOCKERBIT box (print 2)."""

    MOUNT = MOUNT

    @cached_property
    def hooks(self) -> list[Pos]:
        return [Pos(0, HOOK_TOP_Y, 0), Pos(0, HOOK_TOP_Y - HOOK_ROW_SPAN, 0)]

    @cached_property
    def hung(self) -> Part:
        """One bracket in the board frame."""
        plate_bottom = HOOK_TOP_Y - HOOK_ROW_SPAN - NOMINAL.slot_h / 2 - 3
        # Side profile in (y, z): Plane.YZ has local x = Y, local y = Z.
        profile = [
            (0, 0), (0, ARM_LEN), (LIP_H, ARM_LEN), (LIP_H, ARM_LEN + LIP_T),
            (-ARM_H, ARM_LEN + LIP_T), (-ARM_H, GUSSET_REACH * ARM_LEN),
            (plate_bottom, PLATE_T), (plate_bottom, 0),
        ]
        with BuildPart() as bracket:
            # Hooks are centered on the slot; the bracket starts flush with
            # their flat side at x = -HOOK_W/2, and that face goes on the bed.
            with BuildSketch(Plane.YZ.offset(-HOOK_W / 2)):
                Polygon(*profile, align=None)
            extrude(amount=THICKNESS)
            self.MOUNT.add(self.hooks)
        return bracket.part

    @cached_property
    def box(self) -> Part:
        """Simplified SOCKERBIT box (solid, tapered) standing on the arms with
        its rim against the board: for previews and the collision check."""

        def level(y: float) -> Plane:
            # Horizontal plane at height y; local x = X, local y = -Z.
            return Plane(origin=(0, y, 0), x_dir=(1, 0, 0), z_dir=(0, 1, 0))

        with BuildPart() as box:
            with BuildSketch(level(0)):
                with Locations((0, -(BOX_SETBACK + BOX_BOTTOM[1] / 2))):
                    Rectangle(*BOX_BOTTOM)
            with BuildSketch(level(BOX_HEIGHT)):
                with Locations((0, -BOX_TOP[1] / 2)):
                    Rectangle(*BOX_TOP)
            loft()
        return box.part

    def assembly(self) -> list[Part]:
        x = SPACING / 2
        return [Pos(-x, 0, 0) * self.assembled, Pos(x, 0, 0) * self.assembled]

    def build(self) -> Part:
        # Lie on the face flush with the hooks (x = -hook_w/2): X becomes Z.
        part = Rot(0, -90, 0) * self.hung
        return part.moved(Pos(0, 0, -part.bounding_box().min.Z))

    def check(self) -> None:
        if not BOX_MEASURED:
            warnings.warn("BOX_BOTTOM is an estimate: measure the box before printing", stacklevel=1)
        super().check()  # mounting on SKÅDIS
        # The box stands on both arms (touching is fine) without hitting the
        # lips, the back plates or the board.
        for b in self.assembly():
            common = b & self.box
            if common is not None and sum(s.volume for s in common.solids()) > 1e-3:
                raise CheckFailed("box collides with a bracket")
        if self.box.bounding_box().min.Z < -1e-6:
            raise CheckFailed("box goes into the board")

    @cached_property
    def wide_panel(self) -> Part:
        """Board behind both brackets, for preview and renders."""
        anchor = self.hooks[0].position
        return panel(SPACING + 120, 140, center=(0, -30), anchor=(SPACING / 2, anchor.Y), wall=False)

    def preview(self):
        left, right = self.assembly()
        return [("bracket L", left, 1.0), ("bracket R", right, 1.0),
                ("box", self.box, 0.3), ("skadis", self.wide_panel, 0.4)]

    def renders(self) -> list[Render]:
        return [
            Render("render.svg", [*self.assembly(), self.box, self.wide_panel],
                   direction=(1.0, -0.5, 1.6), up=(0, 1, 0), width_px=560),  # from below: shows the arms
            Render("render_bracket.svg", self.assembled, direction=(1.4, 0.5, 1.0), up=(0, 1, 0)),
        ]


if __name__ == "__main__":
    SkadisSockerbitBracket.main()
