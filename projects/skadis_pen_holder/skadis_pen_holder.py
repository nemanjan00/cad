"""Pen holder cup that hangs on an IKEA SKÅDIS pegboard.

Open-top rounded box; its back wall carries two rows of hooks (2 slots
wide, rows 40 mm apart) so it hangs straight and doesn't tilt.

Modelled in the cadlib.skadis frame (back face on XY at z=0, +Y up, hooks
along -Z), then rotated upright for printing.
"""

from functools import cached_property

from build123d import *

from cadlib.project import Render
from cadlib.skadis import GluedHooks, IntegratedHooks, SkadisProject, TClips, slot_positions

WIDTH = 60.0  # along the board (X); 2 slots are 40 mm apart
HEIGHT = 90.0  # (Y)
DEPTH = 45.0  # away from the board (Z)
WALL = 2.0  # walls and floor
CORNER_R = 8.0  # front vertical edges
HOOK_ROWS = 2  # rows 40 mm apart
# TClips(): no supports, nothing to glue; 2 clips printed flat, turned to lock.
# IntegratedHooks(): one print, supports under the hook tails.
# GluedHooks(): no supports; hooks printed flat and glued in.
MOUNT = TClips()
if isinstance(MOUNT, TClips):
    # A clip's handle sweeps ~30 mm: one centred column fits the 60 mm cup,
    # two columns 40 mm apart would cut its side walls.
    HOOK_COLS, TOP_HOOK_Y = 1, HEIGHT - 20.0
else:
    HOOK_COLS, TOP_HOOK_Y = 2, HEIGHT - 10.0


class SkadisPenHolder(SkadisProject):
    """SKÅDIS pen holder."""

    MOUNT = MOUNT

    @cached_property
    def hooks(self) -> list[Pos]:
        hooks = slot_positions(cols=HOOK_COLS, rows=HOOK_ROWS, row_step=2)
        top = max(p.position.Y for p in hooks)
        return [Pos(0, TOP_HOOK_Y - top, 0) * p for p in hooks]

    @cached_property
    def hung(self) -> Part:
        with BuildPart() as cup:
            Box(WIDTH, HEIGHT, DEPTH, align=(Align.CENTER, Align.MIN, Align.MIN))
            fillet(cup.edges().filter_by(Axis.Y).group_by(Axis.Z)[-1], CORNER_R)
            offset(amount=-WALL, openings=cup.faces().sort_by(Axis.Y)[-1])
            self.MOUNT.add(self.hooks)
        return cup.part

    def build(self) -> Part:
        # Print upright: Y (up on the board) becomes Z (up on the bed).
        part = Rot(90, 0, 0) * self.hung
        return part.moved(Pos(0, 0, -part.bounding_box().min.Z))

    def preview(self):
        return [("pen holder", self.assembled, 1.0), ("skadis", self.board, 0.4)]

    def renders(self) -> list[Render]:
        return [
            Render("render.svg", [self.assembled, self.board], direction=(0.9, 0.5, 1.6), up=(0, 1, 0)),
            Render("render_back.svg", self.assembled, direction=(-1.2, 0.4, -1.4), up=(0, 1, 0)),
        ]


if __name__ == "__main__":
    SkadisPenHolder.main()
