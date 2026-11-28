"""Pen holder cup that hangs on an IKEA SKÅDIS pegboard.

Open-top rounded box; its back wall carries two rows of hooks (2 slots
wide, rows 40 mm apart) so it hangs straight and doesn't tilt.

Modelled in the cadlib.skadis frame (back face on XY at z=0, +Y up, hooks
along -Z), then rotated upright for printing.
"""

import sys
from pathlib import Path

from build123d import *

from cadlib.preview import show
from cadlib.skadis import Hook, check_mount, panel, slot_positions

WIDTH = 60.0  # along the board (X); 2 slots are 40 mm apart
HEIGHT = 90.0  # (Y)
DEPTH = 45.0  # away from the board (Z)
WALL = 2.0  # walls and floor
CORNER_R = 8.0  # front vertical edges
HOOK_ROWS = 2  # rows 40 mm apart; 1 is enough for light loads
TOP_HOOK_Y = HEIGHT - 10.0  # slot center of the top row of hooks

with BuildPart() as cup:
    Box(WIDTH, HEIGHT, DEPTH, align=(Align.CENTER, Align.MIN, Align.MIN))
    fillet(cup.edges().filter_by(Axis.Y).group_by(Axis.Z)[-1], CORNER_R)
    offset(amount=-WALL, openings=cup.faces().sort_by(Axis.Y)[-1])

    hooks = slot_positions(cols=2, rows=HOOK_ROWS, row_step=2)
    top = max(p.position.Y for p in hooks)
    hooks = [Pos(0, TOP_HOOK_Y - top, 0) * p for p in hooks]
    with Locations(*hooks):
        Hook()

# SKÅDIS board section around the part, slots aligned with its hooks.
board = panel(WIDTH + 80, HEIGHT + 40, center=(0, HEIGHT / 2), anchor=(hooks[0].position.X, hooks[0].position.Y))

# Print upright: Y (up on the board) becomes Z (up on the bed).
part = Rot(90, 0, 0) * cup.part
part = part.moved(Pos(0, 0, -part.bounding_box().min.Z))

if __name__ == "__main__":
    fit = check_mount(cup.part, board)
    print("SKÅDIS fit (overlap mm³ per phase):", fit)
    if any(fit.values()):
        sys.exit("collides with the SKÅDIS board")

    out = Path(__file__).resolve().parents[2] / "build" / "skadis_pen_holder"
    out.mkdir(parents=True, exist_ok=True)
    export_step(part, out / "skadis_pen_holder.step")
    export_stl(part, out / "skadis_pen_holder.stl")
    print(f"exported to {out}")
    # Preview in the board frame, hung on the panel.
    show(cup.part, board, names=["pen holder", "skadis"], alphas=[1.0, 0.4])
