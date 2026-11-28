"""Pen holder cup that hangs on an IKEA SKÅDIS pegboard.

Open-top rounded box; its back wall carries two rows of hooks (2 slots
wide, rows 40 mm apart) so it hangs straight and doesn't tilt.

Modelled in the cadlib.skadis frame (back face on XY at z=0, +Y up, hooks
along -Z), then rotated upright for printing.
"""

from functools import cached_property

from build123d import *

from cadlib.project import CheckFailed, Project, Render
from cadlib.skadis import (
    MAX_REST_OFFSET, NOMINAL, WORST, Board, Hook, check_mount, panel, slot_positions,
)

WIDTH = 60.0  # along the board (X); 2 slots are 40 mm apart
HEIGHT = 90.0  # (Y)
DEPTH = 45.0  # away from the board (Z)
WALL = 2.0  # walls and floor
CORNER_R = 8.0  # front vertical edges
HOOK_ROWS = 2  # rows 40 mm apart; 1 is enough for light loads
TOP_HOOK_Y = HEIGHT - 10.0  # slot center of the top row of hooks
# Mount checks: a real gap on a nominal board, and at least a fit on a worst-case one.
FIT_CHECKS = [(NOMINAL, 0.2), (WORST, 0.0)]  # (board, clearance mm)


class SkadisPenHolder(Project):
    """SKÅDIS pen holder."""

    @cached_property
    def hooks(self) -> list[Pos]:
        hooks = slot_positions(cols=2, rows=HOOK_ROWS, row_step=2)
        top = max(p.position.Y for p in hooks)
        return [Pos(0, TOP_HOOK_Y - top, 0) * p for p in hooks]

    @cached_property
    def cup(self) -> Part:
        """The part in the board frame (as hung)."""
        with BuildPart() as cup:
            Box(WIDTH, HEIGHT, DEPTH, align=(Align.CENTER, Align.MIN, Align.MIN))
            fillet(cup.edges().filter_by(Axis.Y).group_by(Axis.Z)[-1], CORNER_R)
            offset(amount=-WALL, openings=cup.faces().sort_by(Axis.Y)[-1])
            with Locations(*self.hooks):
                Hook()
        return cup.part

    def panel(self, board: Board = NOMINAL, clearance: float = 0.0, wall: bool = True) -> Part:
        """SKÅDIS board section around the part, slots aligned with its hooks."""
        anchor = self.hooks[0].position
        return panel(WIDTH + 80, HEIGHT + 40, center=(0, HEIGHT / 2), anchor=(anchor.X, anchor.Y),
                     board=board, clearance=clearance, wall=wall)

    @cached_property
    def board(self) -> Part:
        """For preview and renders: nominal board, no wall."""
        return self.panel(wall=False)

    def build(self) -> Part:
        # Print upright: Y (up on the board) becomes Z (up on the bed).
        part = Rot(90, 0, 0) * self.cup
        return part.moved(Pos(0, 0, -part.bounding_box().min.Z))

    def check(self) -> None:
        for board, clearance in FIT_CHECKS:
            result = check_mount(self.cup, self.panel(board, clearance))
            label = f"{'nominal' if board == NOMINAL else 'worst-case'} board, clearance {clearance}"
            print(f"SKÅDIS {label}: {result}")
            # The rest height must match the model on the board it's designed for.
            problems = result.problems(max_rest=MAX_REST_OFFSET if board == NOMINAL else None)
            if problems:
                raise CheckFailed(f"{label}: {'; '.join(problems)}")

    def preview(self):
        return [("pen holder", self.cup, 1.0), ("skadis", self.board, 0.4)]

    def renders(self) -> list[Render]:
        return [
            Render("render.svg", [self.cup, self.board], direction=(0.9, 0.5, 1.6), up=(0, 1, 0)),
            Render("render_back.svg", self.cup, direction=(-1.2, 0.4, -1.4), up=(0, 1, 0)),
        ]


if __name__ == "__main__":
    SkadisPenHolder.main()
