"""IKEA SKÅDIS pegboard: slot grid and hooks for parts that hang on it.

Slots are vertical 5 x 15 mm, 40 mm apart along a row; every other row is
shifted 20 mm in X and rows are 20 mm apart, so the pattern is a diagonal
grid on a 20 mm pitch.

UNVERIFIED: slot size, pitch and board thickness are community-measured
(https://pegboardly.com/skadis/skadis-sizes-and-dimensions,
https://www.printables.com/model/228663). Measure a real board and fix here.

Coordinates: the back of the part (the face against the board) is the XY
plane at z=0, +Y is up, and hooks stick out along -Z into the board.

    with BuildPart() as holder:
        Box(60, 40, 4, align=(Align.CENTER, Align.CENTER, Align.MIN))
        with Locations(*slot_positions(cols=2)):
            Hook()
"""

from build123d import Align, BasePartObject, Box, BuildPart, Locations, Mode, Pos

SLOT_W = 5.0
SLOT_H = 15.0
PITCH = 40.0  # between slots in the same row
ROW_PITCH = 20.0  # between rows (alternate rows offset by PITCH / 2)
BOARD_T = 5.0


def slot_positions(cols: int = 2, rows: int = 1, row_offset: bool = False) -> list[Pos]:
    """Hook positions (slot centers) for a part spanning ``cols`` slots per row
    and ``rows`` rows, centered on the origin. Rows go upward from the bottom;
    ``row_offset`` starts with an offset row. Only even-row slots line up
    vertically, so for a plain rectangular pattern use rows 2 apart (40 mm)."""
    pts = []
    for r in range(rows):
        shift = PITCH / 2 if (r + row_offset) % 2 else 0
        for c in range(cols):
            pts.append((c * PITCH + shift, r * ROW_PITCH))
    cx = (max(p[0] for p in pts) + min(p[0] for p in pts)) / 2
    cy = (max(p[1] for p in pts) + min(p[1] for p in pts)) / 2
    return [Pos(x - cx, y - cy, 0) for x, y in pts]


class Hook(BasePartObject):
    """L-shaped hook: a neck through the board and a tail that drops down
    behind it. Located at the slot center; when hung, the neck rests on the
    bottom of the slot.

    Insert tilted, tail first, then drop: neck height + tail drop must stay
    below SLOT_H. Printed flat on the back face, the tail is an overhang;
    print the part on its side, or with supports.

    Args:
        width: across the slot (X), less than SLOT_W
        neck_h: neck height (Y)
        tail_drop: how far the tail reaches below the neck
        tail_t: tail thickness (Z) behind the board
        clearance: extra neck length beyond BOARD_T
    """

    _applies_to = [BuildPart._tag]

    def __init__(
        self,
        width: float = SLOT_W - 0.6,
        neck_h: float = 5.0,
        tail_drop: float = 8.0,
        tail_t: float = 2.5,
        clearance: float = 0.4,
        mode: Mode = Mode.ADD,
    ):
        if neck_h + tail_drop > SLOT_H - 0.5:
            raise ValueError("hook won't fit through the slot: reduce neck_h or tail_drop")
        neck_len = BOARD_T + clearance
        # Neck bottom sits at the slot bottom: y = -SLOT_H / 2.
        y0 = -SLOT_H / 2
        top = y0 + neck_h
        with BuildPart() as hook:
            with Locations((0, y0, 0)):
                Box(width, neck_h, neck_len, align=(Align.CENTER, Align.MIN, Align.MAX))
            with Locations((0, top, -neck_len)):
                Box(width, neck_h + tail_drop, tail_t, align=(Align.CENTER, Align.MAX, Align.MAX))
        super().__init__(part=hook.part, align=None, mode=mode)
