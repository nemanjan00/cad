"""IKEA SKÅDIS pegboard: slot grid, hooks, a test panel and mount checks.

Slots are vertical 5 x 15 mm with rounded ends, 40 mm apart along a row;
every other row is shifted 20 mm in X and rows are 20 mm apart, so the
pattern is a diagonal grid on a 20 mm pitch.

Board dimensions live in a ``Board`` (``NOMINAL``, ``WORST``) so checks can
run against several boards.

UNVERIFIED: slot size, pitch, board thickness and wall gap are
community-measured (https://pegboardly.com/skadis/skadis-sizes-and-dimensions,
https://www.printables.com/model/228663); ``WORST`` is a guess. Measure a
real board and fix here.

Coordinates: the back of the part (the face against the board) is the XY
plane at z=0, +Y is up, and hooks stick out along -Z into the board. A part
modelled this way is already in its hung position on ``panel()``.

    with BuildPart() as holder:
        Box(60, 40, 4, align=(Align.CENTER, Align.CENTER, Align.MIN))
        with Locations(*slot_positions(cols=2)):
            Hook()

    result = check_mount(holder.part, panel(120, 80, anchor=(20, 0), clearance=0.2))
    assert result.ok()
"""

from dataclasses import dataclass, replace

from build123d import (
    Align,
    BasePartObject,
    Box,
    BuildPart,
    BuildSketch,
    Locations,
    Mode,
    Part,
    Plane,
    Pos,
    Rectangle,
    SlotOverall,
    extrude,
)


@dataclass(frozen=True)
class Board:
    slot_w: float = 5.0
    slot_h: float = 15.0
    pitch: float = 40.0  # between slots in the same row
    row_pitch: float = 20.0  # between rows (alternate rows offset by pitch / 2)
    thickness: float = 5.0
    wall_gap: float = 20.0  # board back face to wall (IKEA spacers)


NOMINAL = Board()
# Worst case for fit: swollen fibreboard, slots undersized. A guess until measured.
WORST = replace(NOMINAL, slot_w=4.7, slot_h=14.7, thickness=5.3)

TAIL_DROP = 6.0  # default Hook tail drop
MIN_LIFT_WINDOW = 1.5  # mm of lift range that must mount cleanly (usability margin)


def slot_positions(
    cols: int = 2, rows: int = 1, row_step: int = 1, row_offset: bool = False,
    board: Board = NOMINAL,
) -> list[Pos]:
    """Hook positions (slot centers) for a part spanning ``cols`` slots per row
    and ``rows`` rows, centered on the origin. Rows go upward from the bottom,
    ``row_step`` board rows apart: 1 uses every (staggered) row, 2 gives a
    plain rectangular grid with rows 40 mm apart. ``row_offset`` starts with
    an offset row."""
    pts = []
    for r in range(rows):
        board_row = r * row_step
        shift = board.pitch / 2 if (board_row + row_offset) % 2 else 0
        for c in range(cols):
            pts.append((c * board.pitch + shift, board_row * board.row_pitch))
    cx = (max(p[0] for p in pts) + min(p[0] for p in pts)) / 2
    cy = (max(p[1] for p in pts) + min(p[1] for p in pts)) / 2
    return [Pos(x - cx, y - cy, 0) for x, y in pts]


class Hook(BasePartObject):
    """L-shaped hook: a neck through the board and a tail that drops down
    behind it. Located at the slot center; when hung, the neck's rounded
    bottom sits in the rounded bottom of the slot.

    Mounting: lift the part by about ``tail_drop``, push it straight in, drop
    it. Seen from the front, neck and tail are stadiums that pass through the
    slot. Printed upright, the tail starts in mid-air: use supports.

    Args:
        width: across the slot (X), less than the slot width
        neck_h: neck height (Y)
        tail_drop: how far the tail reaches below the neck; shorter widens
            the lift window, longer holds better
        tail_t: tail thickness (Z) behind the board
        clearance: extra neck length beyond the board thickness
        board: board the hook is designed for
    """

    _applies_to = [BuildPart._tag]

    def __init__(
        self,
        width: float | None = None,
        neck_h: float = 5.0,
        tail_drop: float = TAIL_DROP,
        tail_t: float = 2.5,
        clearance: float = 0.4,
        board: Board = NOMINAL,
        mode: Mode = Mode.ADD,
    ):
        width = board.slot_w - 0.6 if width is None else width
        tail_h = neck_h + tail_drop
        if tail_h > board.slot_h - 0.5:
            raise ValueError("hook won't fit through the slot: reduce neck_h or tail_drop")
        if neck_h < width:
            raise ValueError("neck_h must be at least the hook width")
        neck_len = board.thickness + clearance
        bottom = -board.slot_h / 2  # neck bottom rests on the slot bottom
        top = bottom + neck_h

        with BuildPart() as hook:
            with BuildSketch():  # neck: stadium, round bottom matches the slot end
                with Locations((0, bottom + neck_h / 2)):
                    SlotOverall(neck_h, width, rotation=90)
            extrude(amount=-neck_len)
            with BuildSketch(Plane.XY.offset(-neck_len)):  # tail, flush with the neck top
                with Locations((0, top - tail_h / 2)):
                    SlotOverall(tail_h, width, rotation=90)
            extrude(amount=-tail_t)
        super().__init__(part=hook.part, align=None, mode=mode)


def panel(
    width: float = 200,
    height: float = 200,
    center: tuple[float, float] = (0, 0),
    anchor: tuple[float, float] = (0, 0),
    board: Board = NOMINAL,
    clearance: float = 0.0,
    wall: bool = True,
    margin: float = 5.0,
) -> Part:
    """Section of a SKÅDIS board (and the wall behind it) for fit and
    collision checks, in the same frame as hooks: front face at z=0.

    Args:
        width, height: panel size
        center: panel center
        anchor: a slot center the grid passes through; use one of the part's
            hook positions so the slots line up with its hooks
        board: board dimensions
        clearance: grow the obstacles by this much to demand real gaps:
            slots shrink on the sides and top, the board and wall move
            closer at the back. The surfaces the part bears on (slot bottoms,
            board front) stay put, so intended contact still passes.
        wall: include the wall behind the board
        margin: minimum board material between a slot and the panel edge
    """
    cx, cy = center
    ax, ay = anchor
    x_lim = width / 2 - board.slot_w / 2 - margin
    y_lim = height / 2 - board.slot_h / 2 - margin
    slots = []
    j_min = int((cy - height / 2 - ay) // board.row_pitch) - 1
    j_max = int((cy + height / 2 - ay) // board.row_pitch) + 1
    for j in range(j_min, j_max + 1):
        y = ay + j * board.row_pitch
        shift = board.pitch / 2 if j % 2 else 0
        i_min = int((cx - width / 2 - ax - shift) // board.pitch) - 1
        i_max = int((cx + width / 2 - ax - shift) // board.pitch) + 1
        for i in range(i_min, i_max + 1):
            x = ax + shift + i * board.pitch
            if abs(x - cx) <= x_lim and abs(y - cy) <= y_lim:
                slots.append((x, y))

    thickness = board.thickness + clearance
    slot_w = board.slot_w - 2 * clearance
    slot_h = board.slot_h - clearance  # top comes down; bottom stays
    with BuildPart() as obstacles:
        with Locations((cx, cy, 0)):
            Box(width, height, thickness, align=(Align.CENTER, Align.CENTER, Align.MAX))
        with BuildSketch():
            with Locations(*[(x, y - clearance / 2) for x, y in slots]):
                SlotOverall(slot_h, slot_w, rotation=90)
        extrude(amount=-thickness, mode=Mode.SUBTRACT)
        if wall:
            with Locations((cx, cy, -(board.thickness + board.wall_gap - clearance))):
                Box(width, height, 2, align=(Align.CENTER, Align.CENTER, Align.MAX))
    return obstacles.part


def interference(a: Part, b: Part) -> float:
    """Volume (mm³) where two parts overlap; 0 if they only touch."""
    common = a & b
    return 0.0 if common is None else sum(s.volume for s in common.solids())


@dataclass(frozen=True)
class MountCheck:
    """Heights are Y offsets from the modelled (hung) position, in mm."""

    window: tuple[float, float] | None  # lifts from which push-in and drop are clean
    rest: float | None  # where the part actually comes to rest; None: nowhere clean

    @property
    def width(self) -> float:
        return 0.0 if self.window is None else self.window[1] - self.window[0]

    def ok(self, min_window: float = MIN_LIFT_WINDOW) -> bool:
        return self.rest is not None and self.width >= min_window

    def __str__(self) -> str:
        if self.rest is None:
            return "no collision-free position against the board"
        w = "none" if self.window is None else f"{self.window[0]:.2f}..{self.window[1]:.2f} mm"
        return f"lift window {w} (width {self.width:.2f} mm), rests at {self.rest:+.2f} mm"


def check_mount(
    part: Part, obstacles: Part, z_step: float = 1.0, resolution: float = 0.05,
    max_lift: float | None = None, tol: float = 1e-3,
) -> MountCheck:
    """Simulate hanging ``part`` on ``obstacles`` (from ``panel()``): lift to
    L, push straight in, slide down the board face until it rests. Finds the
    range of L for which no step collides, and the rest height (on a
    different board than designed for, the part may rest a bit higher or
    lower than modelled).

    ``z_step`` must stay below the thinnest feature that could slip past an
    obstacle between two steps (tail and board are >= 2.5 mm). The window
    edges are located to ``resolution``.
    """
    bb = part.bounding_box()
    depth = -bb.min.Z + 0.1  # push-in starts with everything clear of the board
    # Only the part's back can reach the obstacles while moving by <= depth.
    with BuildPart() as clip:
        with Locations((bb.center().X, bb.center().Y, bb.min.Z - 1)):
            Box(bb.size.X + 2, bb.size.Y + 2, depth + 1.1,
                align=(Align.CENTER, Align.CENTER, Align.MIN))
    back = part & clip.part
    max_lift = bb.size.Y if max_lift is None else max_lift
    steps = max(2, int(depth / z_step) + 1)

    def free(pos: Pos) -> bool:
        return interference(pos * back, obstacles) < tol

    def insert_free(lift: float) -> bool:
        return all(free(Pos(0, lift, depth * (1 - k / steps))) for k in range(steps + 1))

    def flush_free(lift: float) -> bool:
        return free(Pos(0, lift, 0))

    def edge(ok_at: float, bad_at: float, test) -> float:
        """Bisect the boundary between a passing and a failing value."""
        while abs(bad_at - ok_at) > resolution:
            mid = (ok_at + bad_at) / 2
            ok_at, bad_at = (mid, bad_at) if test(mid) else (ok_at, mid)
        return ok_at

    def last_ok(start: float, test, step: float = 0.5, limit: float = max_lift) -> float:
        """Walk from a passing value in coarse steps (negative step: downward),
        then bisect the edge."""
        x = start
        while abs(x + step) <= limit and test(x + step):
            x += step
        return x if abs(x + step) > limit else edge(x, x + step, test)

    # Rest height: the lowest clean flush position (where the hooks bear on
    # the slot bottoms). Search near the modelled position.
    if flush_free(0.0):
        rest = last_ok(0.0, flush_free, step=-0.5, limit=5.0)
    else:
        rest = next((y for y in (k * 0.5 for k in range(1, 11)) if flush_free(y)), None)
        if rest is not None:
            rest = edge(rest, rest - 0.5, flush_free)
    if rest is None:
        return MountCheck(window=None, rest=None)

    # Sliding down the board face from the lift to the rest height must be
    # clean all the way, which caps the window at the highest clean height.
    drop_max = last_ok(rest, flush_free)

    coarse = [rest + k * 0.5 for k in range(int((max_lift - rest) / 0.5) + 1)]
    seed = next((l for l in coarse if insert_free(l)), None)
    window = None
    if seed is not None:
        lo = edge(seed, seed - 0.5, insert_free) if seed > rest else rest
        hi = min(last_ok(seed, insert_free), drop_max)
        if hi >= lo:
            window = (round(lo, 2), round(hi, 2))
    return MountCheck(window=window, rest=round(rest, 2))
