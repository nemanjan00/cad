"""IKEA SKÅDIS pegboard: slot grid, hooks, and a test panel for fit checks.

Slots are vertical 5 x 15 mm with rounded ends, 40 mm apart along a row;
every other row is shifted 20 mm in X and rows are 20 mm apart, so the
pattern is a diagonal grid on a 20 mm pitch.

UNVERIFIED: slot size, pitch and board thickness are community-measured
(https://pegboardly.com/skadis/skadis-sizes-and-dimensions,
https://www.printables.com/model/228663). Measure a real board and fix here.

Coordinates: the back of the part (the face against the board) is the XY
plane at z=0, +Y is up, and hooks stick out along -Z into the board. A part
modelled this way is already in its hung position on ``panel()``.

    with BuildPart() as holder:
        Box(60, 40, 4, align=(Align.CENTER, Align.CENTER, Align.MIN))
        with Locations(*slot_positions(cols=2)):
            Hook()

    board = panel(120, 80, anchor=(20, 0))
    assert not any(check_mount(holder.part, board).values())
"""

from build123d import (
    Align,
    BasePartObject,
    Box,
    BuildPart,
    BuildSketch,
    Circle,
    Locations,
    Mode,
    Part,
    Plane,
    Pos,
    Rectangle,
    SlotOverall,
    extrude,
)

SLOT_W = 5.0
SLOT_H = 15.0
PITCH = 40.0  # between slots in the same row
ROW_PITCH = 20.0  # between rows (alternate rows offset by PITCH / 2)
BOARD_T = 5.0

TAIL_DROP = 8.0  # default Hook tail drop; also how far a part is lifted to insert it


def slot_positions(
    cols: int = 2, rows: int = 1, row_step: int = 1, row_offset: bool = False
) -> list[Pos]:
    """Hook positions (slot centers) for a part spanning ``cols`` slots per row
    and ``rows`` rows, centered on the origin. Rows go upward from the bottom,
    ``row_step`` board rows apart: 1 uses every (staggered) row, 2 gives a
    plain rectangular grid with rows 40 mm apart. ``row_offset`` starts with
    an offset row."""
    pts = []
    for r in range(rows):
        board_row = r * row_step
        shift = PITCH / 2 if (board_row + row_offset) % 2 else 0
        for c in range(cols):
            pts.append((c * PITCH + shift, board_row * ROW_PITCH))
    cx = (max(p[0] for p in pts) + min(p[0] for p in pts)) / 2
    cy = (max(p[1] for p in pts) + min(p[1] for p in pts)) / 2
    return [Pos(x - cx, y - cy, 0) for x, y in pts]


class Hook(BasePartObject):
    """L-shaped hook: a neck through the board and a tail that drops down
    behind it. Located at the slot center; when hung, the neck's rounded
    bottom sits in the rounded bottom of the slot.

    Mounting: lift the part by ``tail_drop``, push it straight in, drop it.
    Seen from the front, the whole hook is a stadium that passes through the
    slot. Printed upright, the tail starts in mid-air: use supports.

    Args:
        width: across the slot (X), less than SLOT_W
        neck_h: neck height (Y), including its rounded bottom
        tail_drop: how far the tail reaches below the neck
        tail_t: tail thickness (Z) behind the board
        clearance: extra neck length beyond BOARD_T
    """

    _applies_to = [BuildPart._tag]

    def __init__(
        self,
        width: float = SLOT_W - 0.6,
        neck_h: float = 5.0,
        tail_drop: float = TAIL_DROP,
        tail_t: float = 2.5,
        clearance: float = 0.4,
        mode: Mode = Mode.ADD,
    ):
        r = width / 2
        tail_h = neck_h + tail_drop
        if tail_h > SLOT_H - 0.5:
            raise ValueError("hook won't fit through the slot: reduce neck_h or tail_drop")
        if neck_h < width:
            raise ValueError("neck_h must be at least the hook width")
        neck_len = BOARD_T + clearance
        bottom = -SLOT_H / 2  # neck bottom rests on the slot bottom
        top = bottom + neck_h

        with BuildPart() as hook:
            # Neck: flat top, round bottom matching the slot end.
            with BuildSketch():
                with Locations((0, top - (neck_h - r) / 2)):
                    Rectangle(width, neck_h - r)
                with Locations((0, bottom + r)):
                    Circle(r)
            extrude(amount=-neck_len)
            # Tail: stadium behind the board, flush with the neck top.
            with BuildSketch(Plane.XY.offset(-neck_len)):
                with Locations((0, top - tail_h / 2)):
                    SlotOverall(tail_h, width, rotation=90)
            extrude(amount=-tail_t)
        super().__init__(part=hook.part, align=None, mode=mode)


def panel(
    width: float = 200,
    height: float = 200,
    center: tuple[float, float] = (0, 0),
    anchor: tuple[float, float] = (0, 0),
    margin: float = 5.0,
) -> Part:
    """Section of a SKÅDIS board for fit and collision checks. Front face at
    z=0, board behind it (z from -BOARD_T to 0), in the same frame as hooks.

    Args:
        width, height: panel size
        center: panel center
        anchor: a slot center the grid passes through; use one of the part's
            hook positions so the slots line up with its hooks
        margin: minimum board material between a slot and the panel edge
    """
    cx, cy = center
    ax, ay = anchor
    x_lim = width / 2 - SLOT_W / 2 - margin
    y_lim = height / 2 - SLOT_H / 2 - margin
    slots = []
    j_min = int((cy - height / 2 - ay) // ROW_PITCH) - 1
    j_max = int((cy + height / 2 - ay) // ROW_PITCH) + 1
    for j in range(j_min, j_max + 1):
        y = ay + j * ROW_PITCH
        shift = PITCH / 2 if j % 2 else 0
        i_min = int((cx - width / 2 - ax - shift) // PITCH) - 1
        i_max = int((cx + width / 2 - ax - shift) // PITCH) + 1
        for i in range(i_min, i_max + 1):
            x = ax + shift + i * PITCH
            if abs(x - cx) <= x_lim and abs(y - cy) <= y_lim:
                slots.append((x, y))

    with BuildPart() as board:
        with Locations((cx, cy, 0)):
            Box(width, height, BOARD_T, align=(Align.CENTER, Align.CENTER, Align.MAX))
        with BuildSketch() as cutouts:
            with Locations(*slots):
                SlotOverall(SLOT_H, SLOT_W, rotation=90)
        extrude(amount=-BOARD_T, mode=Mode.SUBTRACT)
    return board.part


def interference(a: Part, b: Part) -> float:
    """Volume (mm³) where two parts overlap; 0 if they only touch."""
    common = a & b
    return 0.0 if common is None else sum(s.volume for s in common.solids())


def check_mount(
    part: Part, board: Part, lift: float = TAIL_DROP, steps: int = 6, tol: float = 1e-3
) -> dict[str, float]:
    """Simulate hanging ``part`` on ``board`` and report the worst overlap
    (mm³) in each phase; all zeros means it mounts without collision.

    Phases: ``insert`` (lifted by ``lift``, pushed straight in from in front
    of the board), ``drop`` (flush against the board, lowered by ``lift``),
    and ``hung`` (final position, as modelled).
    """
    depth = -part.bounding_box().min.Z + 0.1  # start with hooks clear of the board
    phases = {
        "insert": [Pos(0, lift, depth * (1 - k / steps)) for k in range(steps + 1)],
        "drop": [Pos(0, lift * (1 - k / steps), 0) for k in range(steps + 1)],
        "hung": [Pos(0, 0, 0)],
    }
    result = {}
    for name, poses in phases.items():
        worst = max(interference(pose * part, board) for pose in poses)
        result[name] = 0.0 if worst < tol else round(worst, 3)
    return result
