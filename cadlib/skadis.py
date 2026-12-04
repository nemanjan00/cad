"""IKEA SKÅDIS pegboard: slot grid, hooks, a test panel and mount checks.

Slots are vertical 5 x 15 mm with rounded ends, 40 mm apart along a row;
every other row is shifted 20 mm in X and rows are 20 mm apart, so the
pattern is a diagonal grid on a 20 mm pitch.

Board dimensions live in a ``Board`` (``NOMINAL``, ``WORST``) so checks can
run against several boards.

Sources: IKEA publishes no drawing. Slot size (5 x 15 mm, 2.5 mm end
radius), 40 mm pitch with 20 mm stagger and 5 mm thickness agree across
independent community measurements and compatible designs
(https://pegboardly.com/skadis/skadis-sizes-and-dimensions,
https://www.printables.com/model/228663,
https://github.com/soloh4cker/skadis_pegboard_studio,
https://buildcad.ai/library/skadis-tool-holder: 5 mm +-0.2). Print-tested
(2026-12): ``IntegratedHooks()`` with default ``Hook()`` arguments fits a real
board perfectly (rfid-dispenser, PETG HF). UNVERIFIED: the wall gap (one
source), ``WORST`` (a guess), ``GluedHooks()`` and ``TClips()``.

Coordinates: the back of the part (the face against the board) is the XY
plane at z=0, +Y is up, and hooks stick out along -Z into the board. A part
modelled this way is already in its hung position on ``panel()``.

    with BuildPart() as holder:
        Box(60, 40, 4, align=(Align.CENTER, Align.CENTER, Align.MIN))
        with Locations(*slot_positions(cols=2)):
            Hook()

    result = check_mount(holder.part, panel(120, 80, anchor=(20, 0), clearance=0.2))
    assert result.ok(max_rest=MAX_REST_OFFSET), result.problems()
"""

import math
from dataclasses import dataclass, field, replace
from functools import cache, cached_property

from build123d import (
    Align,
    Axis,
    BasePartObject,
    Box,
    BuildPart,
    BuildLine,
    BuildSketch,
    CenterOf,
    Cone,
    Cylinder,
    Face,
    Line,
    Location,
    Locations,
    Mode,
    Part,
    Plane,
    Polygon,
    Pos,
    Rectangle,
    Rot,
    SlotOverall,
    ThreePointArc,
    Wire,
    add,
    extrude,
    fillet,
    loft,
    make_face,
    revolve,
)

from cadlib.project import CheckFailed, Project


@dataclass(frozen=True)
class Board:
    slot_w: float = 5.0
    slot_h: float = 15.0
    pitch: float = 40.0  # between slots in the same row
    row_pitch: float = 20.0  # between rows (alternate rows offset by pitch / 2)
    thickness: float = 5.0
    wall_gap: float = 20.0  # board back face to wall (IKEA spacers); one source, unverified


NOMINAL = Board()
# Where each Board value comes from: "measured" (calipers on the owner's
# board), "community" (the sources above agree) or "one source". Shown on the
# reference drawing (tools/skadis_drawing.py -> docs/skadis.svg).
SOURCES = {
    "slot_w": "community",
    "slot_h": "community",
    "pitch": "community",
    "row_pitch": "community",
    "thickness": "community",
    "wall_gap": "one source",
}
# Worst case for fit. Evidence: reference T-clips work on real boards, and
# their 5.0 mm stem sits across a slot once turned and their 14.8 mm bar
# passes along it, so real slots are >= 5.0 x 14.8. Thickness: +0.2 (one
# source gives 5 +-0.2; 5.3 would squeeze a T-clip past its working range).
WORST = replace(NOMINAL, slot_w=5.0, slot_h=14.8, thickness=5.2)

TAIL_DROP = 6.0  # default Hook tail drop
MIN_LIFT_WINDOW = 1.5  # mm of lift range that must mount cleanly (usability margin)
MIN_RETENTION = 3.0  # mm of lift before the part can come off (bump resistance)
MAX_REST_OFFSET = 0.5  # mm the rest height may differ from the model on its own board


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
    slot. Print upright (as hung): the neck's bending load then runs along
    the extrusion lines instead of across layers. The tail starts in mid-air,
    so use supports; don't "fix" this by printing on the back.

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


# --- Mount variants ----------------------------------------------------------
#
# How a part attaches to the board. A project picks one and calls, inside its
# BuildPart, ``mount.add(positions)`` with the hook positions (slot centers);
# separate prints (glue-in hooks, clips) come from ``mount.prints()`` and are
# exported by the project. ``mount.assemble()`` gives the part as mounted, for
# check_mount and previews.


class Mount:
    """Base: hooks/clips at slot positions, in the cadlib.skadis frame."""

    # Boards to check against, (board, clearance); None: the project's default.
    fit_checks: list | None = None
    # Name of a separate piece (export file suffix, preview label).
    piece_name = "piece"

    def add(self, positions: list[Pos]) -> None:
        """Add features to the part being built (call inside BuildPart)."""
        raise NotImplementedError

    def loose(self, positions: list[Pos]) -> list[Part]:
        """Separate pieces as mounted (board frame)."""
        return []

    def prints(self, positions: list[Pos]) -> list[tuple[str, Part, int]]:
        """Separate prints: (name, part in print orientation, how many)."""
        return []

    def assemble(self, part: Part, positions: list[Pos]) -> Part:
        """The part with its separate pieces in place."""
        pieces = self.loose(positions)
        return part if not pieces else part.fuse(*pieces).clean()

    def check(self, part: Part, positions: list[Pos], obstacles: Part, board: Board | None = None):
        """Mounting check against ``obstacles`` (from ``panel()`` for
        ``board``); the result has ``problems(**limits)``. Hooks: lift, push
        in, drop (check_mount)."""
        if board is not None:
            board_of(obstacles, board)  # raises on a mismatch
        return check_mount(self.assemble(part, positions), obstacles)

    def problems(self, part: Part, positions: list[Pos], tol: float = 1e-3) -> list[str]:
        """Assembly problems (separate pieces colliding with the part)."""
        out = []
        for i, piece in enumerate(self.loose(positions)):
            if interference(piece, part) > tol:
                out.append(f"piece {i} collides with the part (no room to assemble)")
        return out


@dataclass(frozen=True)
class IntegratedHooks(Mount):
    """Hooks printed as part of the part. No assembly; printed upright the
    hook tails need supports (printed on their side, they don't)."""

    hook: dict = field(default_factory=dict)  # Hook() arguments

    def add(self, positions: list[Pos]) -> None:
        with Locations(*positions):
            Hook(**self.hook)


@dataclass(frozen=True)
class GluedHooks(Mount):
    """Hooks printed separately and glued into sockets in the part's back.

    Each hook is printed lying flat (no supports, bending load along the
    layers) and has a tenon that bottoms out in its socket, so the neck sits
    exactly at the back face. The tenon reaches above the neck, so it only
    fits the right way up. Bosses around the sockets give thin walls enough
    material; they grow into the part's interior.

    Glue with epoxy: cyanoacrylate bonds poorly to PETG. The joint is far
    from its limit (~160 mm² of tenon in shear against tens of N).
    """

    piece_name = "hook"
    hook: dict = field(default_factory=dict)  # Hook() arguments
    socket_depth: float = 6.0
    tenon_h: float = 9.0  # from the neck bottom up; > neck height keys it
    glue_gap: float = 0.15  # per side
    boss_wall: float = 2.0
    boss_floor: float = 1.5
    board: Board = NOMINAL

    @property
    def _width(self) -> float:
        return self.hook.get("width") or self.board.slot_w - 0.6

    @property
    def _bottom(self) -> float:
        return -self.board.slot_h / 2  # neck bottom (see Hook)

    def piece(self) -> Part:
        """One glue-in hook at the origin (board frame)."""
        w = self._width
        with BuildPart() as p:
            Hook(**{"board": self.board, **self.hook})
            with Locations((0, self._bottom, 0)):
                Box(w, self.tenon_h, self.socket_depth, align=(Align.CENTER, Align.MIN, Align.MIN))
        return p.part

    def add(self, positions: list[Pos]) -> None:
        w, g = self._width, self.glue_gap
        boss = (w + 2 * g + 2 * self.boss_wall, self.tenon_h + 2 * g + 2 * self.boss_wall,
                self.socket_depth + self.boss_floor)
        socket = (w + 2 * g, self.tenon_h + 2 * g, self.socket_depth)
        y_mid = self._bottom + self.tenon_h / 2
        at = [p * Pos(0, y_mid, 0) for p in positions]
        with Locations(*at):
            Box(*boss, align=(Align.CENTER, Align.CENTER, Align.MIN))
        with Locations(*at):
            Box(*socket, align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)

    def loose(self, positions: list[Pos]) -> list[Part]:
        piece = self.piece()
        return [p * piece for p in positions]

    def prints(self, positions: list[Pos]) -> list[tuple[str, Part, int]]:
        # Lie on a flat side (x = -width/2): X becomes Z.
        flat = Rot(0, -90, 0) * self.piece()
        flat = flat.moved(Pos(0, 0, -flat.bounding_box().min.Z))
        return [(self.piece_name, flat, len(positions))]


class Panel(Part):
    """A board section (and wall) as built by ``panel()``, carrying the
    ``Board`` it was built for, so checks can't pair it with another board."""

    board: Board = NOMINAL
    clearance: float = 0.0


def board_of(obstacles: Part, board: Board | None = None) -> Board:
    """The board a check should assume: the panel's own; an explicit
    ``board`` must agree with it."""
    own = getattr(obstacles, "board", None)
    if own is None and board is None:
        raise ValueError("obstacles carry no board (not from panel()): pass board=")
    if own is not None and board is not None and own != board:
        raise ValueError(f"board {board} doesn't match the panel's board {own}")
    return own if own is not None else board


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
    result = Panel(obstacles.part.wrapped)
    result.board, result.clearance = board, clearance
    return result


def interference(a: Part, b: Part) -> float:
    """Volume (mm³) where two parts overlap; 0 if they only touch."""
    common = a & b
    return 0.0 if common is None else sum(s.volume for s in common.solids())


@dataclass(frozen=True)
class MountCheck:
    """Heights are Y offsets from the modelled (hung) position, in mm."""

    window: tuple[float, float] | None  # lifts from which push-in and drop are clean
    rest: float | None  # where the part actually comes to rest; None: see reason
    reason: str = ""  # why there is no rest/window

    @property
    def width(self) -> float:
        return 0.0 if self.window is None else self.window[1] - self.window[0]

    @property
    def retention(self) -> float:
        """Lift needed before the part can come off: 0 means a bump knocks it off."""
        return 0.0 if self.window is None or self.rest is None else self.window[0] - self.rest

    def problems(
        self, min_window: float = MIN_LIFT_WINDOW, min_retention: float = MIN_RETENTION,
        max_rest: float | None = None,
    ) -> list[str]:
        """Reasons this mount isn't usable; empty if it is. ``max_rest`` bounds
        how far the rest height may be from the modelled one (use it on the
        board the part was designed for)."""
        if self.rest is None:
            return [self.reason or "no collision-free position"]
        out = []
        if self.width < min_window:
            out.append(f"lift window {self.width:.2f} mm < {min_window} mm")
        if self.retention < min_retention:
            out.append(f"retention {self.retention:.2f} mm < {min_retention} mm (falls off)")
        if max_rest is not None and abs(self.rest) > max_rest:
            out.append(f"rests {self.rest:+.2f} mm from where modelled (max {max_rest})")
        return out

    def ok(self, **limits) -> bool:
        return not self.problems(**limits)

    def __str__(self) -> str:
        if self.rest is None:
            return self.reason or "no collision-free position"
        w = "none" if self.window is None else f"{self.window[0]:.2f}..{self.window[1]:.2f} mm"
        return (f"lift window {w} (width {self.width:.2f} mm), retention "
                f"{self.retention:.2f} mm, rests at {self.rest:+.2f} mm")


def check_mount(
    part: Part, obstacles: Part, z_step: float = 1.0, resolution: float = 0.05,
    max_lift: float | None = None, tol: float = 1e-3,
) -> MountCheck:
    """Simulate hanging ``part`` on ``obstacles`` (from ``panel()``): lift to
    L, push straight in, slide down the board face until it rests. Finds the
    range of L for which no step collides, the rest height (on a different
    board than designed for, the part may rest a bit higher or lower than
    modelled) and the retention (lift needed before it can come off).

    Assumes obstacles lie at z <= 0 (board and wall, as from ``panel()``):
    only the part's features behind its back face (hooks) can hit them, and
    each is checked against a local chunk of the obstacles, which is much
    faster than the whole panel.

    ``z_step`` must stay below the thinnest feature that could slip past an
    obstacle between two steps (tail and board are >= 2.5 mm). The window
    edges are located to ``resolution``.
    """
    bb = part.bounding_box()
    obb = obstacles.bounding_box()
    if obb.max.Z > tol:
        raise ValueError("check_mount expects obstacles at z <= 0 (in front of the board is the part)")
    depth = -bb.min.Z + 0.1  # push-in starts with everything clear of the board
    max_lift = bb.size.Y if max_lift is None else max_lift
    steps = max(2, int(depth / z_step) + 1)

    # Features behind the back face, each with the obstacles it can reach while
    # moving: from 5 mm below (rest search) to max_lift above, depth in front.
    with BuildPart() as behind:
        with Locations((bb.center().X, bb.center().Y, 0)):
            Box(bb.size.X + 2, bb.size.Y + 2, -bb.min.Z + 1, align=(Align.CENTER, Align.CENTER, Align.MAX))
    pieces = [] if bb.min.Z >= -tol else (part & behind.part).solids()
    if not pieces:
        return MountCheck(window=None, rest=None, reason="nothing reaches into the board (no hooks)")
    local = []
    for piece in pieces:
        pb = piece.bounding_box()
        with BuildPart() as region:
            with Locations((pb.center().X, (pb.min.Y - 5 + pb.max.Y + max_lift) / 2, obb.min.Z - 1)):
                Box(pb.size.X + 2, pb.size.Y + max_lift + 7, obb.size.Z + 2 + depth,
                    align=(Align.CENTER, Align.CENTER, Align.MIN))
        local.append((piece, obstacles & region.part))

    # One small boolean per hook beats one boolean against the union of
    # chunks (measured: ~4 ms each vs ~55 ms for the compound).
    def free(pos: Pos) -> bool:
        return all(interference(pos * piece, near) < tol for piece, near in local)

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

    def last_ok(start: float, test, step: float = 0.5, limit: float = max_lift) -> float | None:
        """Walk from a passing value in coarse steps (negative step: downward),
        then bisect the edge. None if the limit is reached without hitting
        anything: unbounded, not a measured edge."""
        x = start
        while abs(x + step) <= limit and test(x + step):
            x += step
        return None if abs(x + step) > limit else edge(x, x + step, test)

    # Rest height: the lowest clean flush position (where the hooks bear on
    # the slot bottoms). Search near the modelled position.
    if flush_free(0.0):
        rest = last_ok(0.0, flush_free, step=-0.5, limit=5.0)
        if rest is None:
            return MountCheck(window=None, rest=None, reason="nothing bears on the board: it falls")
    else:
        rest = next((y for y in (k * 0.5 for k in range(1, 11)) if flush_free(y)), None)
        if rest is None:
            return MountCheck(window=None, rest=None, reason="no collision-free position against the board")
        rest = edge(rest, rest - 0.5, flush_free)

    # Sliding down the board face from the lift to the rest height must be
    # clean all the way, which caps the window at the highest clean height.
    drop_max = last_ok(rest, flush_free)
    drop_max = max_lift if drop_max is None else drop_max

    coarse = [rest + k * 0.5 for k in range(int((max_lift - rest) / 0.5) + 1)]
    seed = next((l for l in coarse if insert_free(l)), None)
    window = None
    if seed is not None:
        lo = edge(seed, seed - 0.5, insert_free) if seed > rest else rest
        hi = last_ok(seed, insert_free)
        hi = min(max_lift if hi is None else hi, drop_max)
        if hi >= lo:
            window = (round(lo, 2), round(hi, 2))
    return MountCheck(window=window, rest=round(rest, 2))


# --- T-clips -----------------------------------------------------------------
#
# Compatible with the popular SKÅDIS T-clip system (Line Arc Line et al.):
# interface dimensions measured from the owner's reference clip and seat
# (not committed: ref/tclip/). Geometry here is our own model of them.
#
# A flat clip (4.8 thick): handle in front, a tapered section that turns in
# the seat's conical recess, a stem through the seat floor and the board, and
# a locking bar behind the board. Push the part flat against the board with
# the clips upright, turn each clip 90 degrees: the bar locks across the slot.
# Two opposite stem corners are rounded (R2.4), so a clip turns one way only;
# the matching edges of the bar's bearing face are ramped to cam it tight.

TCLIP_T = 4.8  # clip thickness (across the slot)
TCLIP_HANDLE_R = 10 * 2 ** 0.5  # handle ends are arcs of this circle (= seat radius)
TCLIP_HANDLE = (3.0, 6.5)  # handle y range above the shoulder
TCLIP_CONE = (8.09, 0.845)  # tapered section: radius a + b*y for y in [0, 3]
TCLIP_STEM_HW = 2.5
TCLIP_BAR = (14.8, 5.0)  # locking bar: length x height
TCLIP_CAM_R = 2.4  # stem cam corners (two opposite quadrants)
TCLIP_RAMP = (1.4, 0.6, 2.0)  # bar bearing-face ramp: start z, drop per mm, blend radius
TCLIP_JUNCTION_R = 1.0  # stem to bar, on the cam (thinner) side
TCLIP_PRELOAD = 0.28  # bar presses this far into the board back (reference: unpainted)
# Working squeeze range: below it the clip rattles, above it it won't turn.
TCLIP_SQUEEZE = (-0.05, 0.5)
SEAT_D = 20 * 2 ** 0.5  # seat disc; seats tile the 20 mm diagonal grid
SEAT_FLOOR = 2.4
SEAT_DEPTH = 5.4
SEAT_SLOT = (5.2, 15.2)
SEAT_CONE = (17.0, 23.0)  # recess diameter at the floor, at the front
SEAT_ROUNDING = 0.75  # slot rim, cone foot and mouth


@cache  # ~1 s to build; Board is frozen (hashable). Callers move copies, never mutate.
def tclip(board: Board = NOMINAL, preload: float = TCLIP_PRELOAD) -> Part:
    """One T-clip in its own frame: profile in XY (Y along the clip, shoulder
    at y=0, handle up), thickness along Z centered on 0.

    Built like the reference: a flat T profile intersected with solids of
    revolution about the clip axis (handle cylinder and tapered cone; the
    stem's cam corners), with planar 0.5 mm chamfers on the handle's top and
    ends and a blended ramp on the bar's bearing face. Matches the reference
    clip to the resolution of its STL (tools/tclip_compat.py).
    """
    grip = SEAT_FLOOR + board.thickness - preload  # shoulder to bar face
    t = TCLIP_T / 2
    hr, (hy0, hy1) = TCLIP_HANDLE_R, TCLIP_HANDLE
    ca, cb = TCLIP_CONE
    cone_top = ca + cb * hy0
    sw = TCLIP_STEM_HW
    bw, bh = TCLIP_BAR[0] / 2, TCLIP_BAR[1]

    def at_x(vertices, x, y=None):
        return [v for v in vertices if abs(abs(v.X) - x) < 0.01 and (y is None or abs(v.Y - y) < 0.01)]

    # 1. Flat T profile.
    right = [(0, hy1), (hr, hy1), (hr, hy0 + 0.5), (hr - 0.5, hy0), (cone_top, hy0), (ca, 0), (sw, 0),
             (sw, -grip), (bw, -grip), (bw, -grip - bh + 1.4), (bw - 1.4, -grip - bh), (0, -grip - bh)]
    outline = right + [(-x, y) for x, y in reversed(right[1:-1])]
    with BuildPart() as flat:
        with BuildSketch(Plane.XY.offset(-t)) as sk:
            Polygon(*outline, align=None)
            fillet(sk.vertices().filter_by_position(Axis.Y, hy1 - 0.01, hy1 + 0.01), 1.5)
            fillet(at_x(sk.vertices(), sw), 1.0)
            fillet(at_x(sk.vertices(), cone_top), 1.1)
            fillet(at_x(sk.vertices(), ca, 0.0), 1.2)
        extrude(amount=TCLIP_T)
    part = flat.part

    # 2. Solid of revolution: handle cylinder and cone; below the shoulder untouched.
    with BuildPart() as outer:
        with BuildSketch(Plane.XY) as prof:
            Polygon((0, -30), (30, -30), (30, 0), (ca, 0), (cone_top, hy0), (hr, hy0),
                    (hr, hy1 + 1), (0, hy1 + 1), align=None)
            fillet([v for v in prof.vertices() if abs(v.X - cone_top) < 0.01], 1.1)
        revolve(axis=Axis.Y)
    part = part & outer.part

    # 3. Handle chamfers (0.5 mm, top and ends, both faces) as an envelope:
    # OCC's chamfer fails on these edges.
    c0 = t - 0.5
    xe0, xe1 = (hr ** 2 - c0 ** 2) ** 0.5, (hr ** 2 - t ** 2) ** 0.5 - 0.5

    def section(z, xe, top, r):
        with BuildSketch(Plane.XY.offset(z)) as sec:
            with Locations((0, (top + 2.0) / 2)):
                Rectangle(2 * xe, top - 2.0)
            fillet(sec.vertices().filter_by_position(Axis.Y, top - 0.01, top + 0.01), r)
        return sec.sketch

    with BuildPart() as envelope:
        for sz in (1, -1):
            loft([section(sz * c0, xe0, hy1, 1.5), section(sz * t, xe1, hy1 - 0.5, 1.0)])
        with Locations((0, (hy1 + 2.0) / 2, 0)):
            Box(2 * hr + 2, hy1 - 2.0, 2 * c0)  # ends: the cylinder decides
        with Locations((0, hy0 + 0.3, 0)):  # below the handle: untouched
            Box(40, 40, TCLIP_T + 2, align=(Align.CENTER, Align.MAX, Align.CENTER))
    part = part & envelope.part

    # 4. Cam: two opposite stem quadrants follow a revolution (R2.4, flaring
    # R1 into the shoulder only), so the clip turns one way only in the slot.
    with BuildPart() as cam:
        with BuildSketch(Plane.XY) as prof:
            Polygon((0, -grip - 1), (TCLIP_CAM_R, -grip - 1), (TCLIP_CAM_R, 0),
                    (6, 0), (6, 1), (0, 1), align=None)
            fillet([v for v in prof.vertices() if abs(v.X - TCLIP_CAM_R) < 0.01 and abs(v.Y) < 0.01], 1.0)
        revolve(axis=Axis.Y)
    for sx in (1, -1):
        quadrant = Box(6, grip, t + 1).located(Location((sx * 3, -grip / 2, sx * (t + 1) / 2)))
        part = part - (quadrant - cam.part)

    # 5. Bar bearing face: ramp on the cam quadrants (lead-in to cam it
    # tight), exact arc + line, around the stem outside its cam surface;
    # then the R1 radius where the cam surface meets the bar face.
    z0, k, r = TCLIP_RAMP
    theta = math.atan(k)
    tlen = r * math.tan(theta / 2)
    za, zb = z0 - tlen, z0 + tlen * math.cos(theta)  # arc's tangent points
    yb = -grip - r + (r * r - (zb - za) ** 2) ** 0.5
    zm = (za + zb) / 2
    ym = -grip - r + (r * r - (zm - za) ** 2) ** 0.5
    zc = t + 0.5
    yc = yb - k * (zc - zb)
    for sx in (1, -1):
        with BuildPart() as ramp:
            with BuildSketch(Plane.YZ):  # local (x, y) = (Y, Z)
                with BuildLine():
                    ThreePointArc((-grip, sx * za), (ym, sx * zm), (yb, sx * zb))
                    Line((yb, sx * zb), (yc, sx * zc))
                    Line((yc, sx * zc), (-grip + 0.01, sx * zc))
                    Line((-grip + 0.01, sx * zc), (-grip + 0.01, sx * za))
                    Line((-grip + 0.01, sx * za), (-grip, sx * za))
                make_face()
            extrude(amount=sx * (bw + 0.5))
            with Locations((0, -grip, 0)):  # don't undercut the stem
                Cylinder(TCLIP_CAM_R, 4, rotation=(90, 0, 0), mode=Mode.SUBTRACT)
        part = part - ramp.part
    junction = [e for e in part.edges()
                if -grip - 0.9 < e.center().Y < -grip + 0.05 and e.center().X * e.center().Z > 0
                and abs((e.center().X ** 2 + e.center().Z ** 2) ** 0.5 - TCLIP_CAM_R) < 0.15]
    part = part.fillet(TCLIP_JUNCTION_R, junction)

    # 6. Bar: chamfered far edges; ends fully rounded across the thickness so
    # the bar passes the slot's rounded ends when upright.
    for sz in (1, -1):
        with BuildPart() as ch:
            with BuildSketch(Plane.YZ.offset(-bw - 1)):
                Polygon((-grip - bh, sz * t), (-grip - bh + 1.5, sz * t), (-grip - bh, sz * (t - 1.5)), align=None)
            extrude(amount=2 * bw + 2)
        part = part - ch.part
    with BuildPart() as keep:
        with Locations((0, -grip, 0)):
            Box(2 * hr + 2, grip + hy1 + 1, TCLIP_T + 2, align=(Align.CENTER, Align.MIN, Align.CENTER))
        with BuildSketch(Plane.XZ.offset(grip)):
            SlotOverall(2 * bw, TCLIP_T)
        extrude(amount=bh + 1)
    part = part & keep.part
    # Bar ends: the R(t) end rounding tapers 45 degrees at the bottom, like a
    # bullet nose (a cone about each end's own axis, x = +-(bw - t), z = 0);
    # at the mid-plane it's the profile's 45-degree corner chamfer.
    ybot = -grip - bh
    end_c = bw - t  # end rounding centre
    for sx in (1, -1):
        with BuildPart() as nose:
            with BuildSketch(Plane.XY.shift_origin((sx * end_c, 0, 0))):
                Polygon((0, ybot - 1), (t - 1.4 - 1, ybot - 1), (t + 1, ybot + 1.4 + 1),
                        (t + 1, ybot + 1.4 + 1.5), (0, ybot + 1.4 + 1.5), align=None)
            revolve(axis=Axis((sx * end_c, 0, 0), (0, 1, 0)))
        with BuildPart() as outside:  # the end region, beyond the end's axis
            with Locations((sx * (end_c + 3), ybot + 1.2, 0)):
                Box(6, 3.4, TCLIP_T + 2)
        part = part - (outside.part - nose.part)
    return part


@cache
def tclip_interface(board: Board = NOMINAL, preload: float = 0.0) -> Part:
    """The clip below its handle: everything that can touch the board or the
    seat while pushing in and turning (the handle turns in its own
    clearance). Far fewer faces than the full clip, so the turn check's
    booleans are much cheaper."""
    hy0 = TCLIP_HANDLE[0]
    with BuildPart() as region:
        with Locations((0, hy0, 0)):
            Box(40, 40, TCLIP_T + 2, align=(Align.CENTER, Align.MAX, Align.CENTER))
    return tclip(board, preload) & region.part

def _seat_cutter() -> Part:
    """What a seat removes (besides the handle clearance), built like the
    reference: a conical recess with a rounded foot (leaves a fillet in the
    seat) and a flared mouth, and a floor slot with a flared rim."""
    rr = SEAT_ROUNDING
    r0, r1 = SEAT_CONE[0] / 2, SEAT_CONE[1] / 2
    with BuildPart() as cut:
        with BuildSketch(Plane.XZ) as prof:  # (r, z) profile; Plane.XZ: local y = Z
            Polygon((0, SEAT_FLOOR), (r0, SEAT_FLOOR), (r1, SEAT_DEPTH), (r1 + 3, SEAT_DEPTH),
                    (r1 + 3, SEAT_DEPTH + 1), (0, SEAT_DEPTH + 1), align=None)
            fillet([v for v in prof.vertices() if abs(v.X - r0) < 0.01], rr)
            fillet([v for v in prof.vertices() if abs(v.X - r1) < 0.01], rr)
        revolve(axis=Axis.Z)
        with BuildSketch():
            SlotOverall(SEAT_SLOT[1], SEAT_SLOT[0], rotation=90)
        extrude(amount=SEAT_FLOOR)
        # Flared rim: sections following a quarter round of radius rr.
        sections = []
        for i in range(7):
            a = math.pi / 2 * i / 6
            z = SEAT_FLOOR - rr + rr * math.sin(a)
            grow = rr - rr * math.cos(a)
            with BuildSketch(Plane.XY.offset(z)) as sec:
                SlotOverall(SEAT_SLOT[1] + 2 * grow, SEAT_SLOT[0] + 2 * grow, rotation=90)
            sections.append(sec.sketch)
        loft(sections)
    return cut.part


def _clip_to_board(angle: float = 0.0) -> Location:
    """Clip frame -> board frame at a slot center: clip axis along -Z with the
    shoulder on the seat floor; angle 0 = upright (bar along the slot)."""
    upright = Location(Plane(origin=(0, 0, SEAT_FLOOR), x_dir=(0, 1, 0), z_dir=(1, 0, 0)))
    return Rot(0, 0, angle) * upright


@dataclass(frozen=True)
class TClipCheck:
    insert_ok: bool  # pushed flat against the board with the clips upright
    turn: str | None  # direction the clips turn 90 degrees freely: "cw", "ccw" or None
    retained: bool  # once turned, pulling the part off hits the bar
    reason: str = ""
    squeeze: float | None = None  # how far the bar presses into the board back (mm)

    def problems(self, **_limits) -> list[str]:
        out = []
        if self.squeeze is not None:
            lo, hi = TCLIP_SQUEEZE
            if self.squeeze < lo:
                out.append(f"clip loose by {lo - self.squeeze:.2f} mm (squeeze {self.squeeze:+.2f}): it rattles")
            elif self.squeeze > hi:
                out.append(f"clip squeezed {self.squeeze:+.2f} mm (> {hi}): it won't turn")
        if not self.insert_ok:
            out.append(self.reason or "clips don't pass through the board when upright")
        if self.turn is None:
            out.append("clips can't turn 90 degrees in either direction")
        if not self.retained:
            out.append("turned clips don't hold the part")
        return out

    def ok(self, **_limits) -> bool:
        return not self.problems()

    def __str__(self) -> str:
        sq = "" if self.squeeze is None else f", squeeze {self.squeeze:+.2f} mm"
        return (f"insert {'ok' if self.insert_ok else 'BLOCKED'}, turn {self.turn or 'BLOCKED'}, "
                f"{'retained' if self.retained else 'NOT retained'}{sq}")


@dataclass(frozen=True)
class TClips(Mount):
    """T-clips (compatible with the SKÅDIS T-clip system): the part gets a
    seat per position, clips are printed flat and separately.

    Each seat needs a clear circle of SEAT_D + 2 * handle_clearance (~30 mm)
    in front of the part's back for the handle to turn, reachable by hand:
    anything there is cut away. Keep positions that far from side walls.
    Verified compatible with the reference clip: tools/tclip_compat.py."""

    piece_name = "tclip"
    preload: float = TCLIP_PRELOAD
    handle_clearance: float = 1.0  # room around the handle's sweep in the part
    board: Board = NOMINAL
    # The clip is 4.8 thick in a ~5 mm slot: no extra clearance. Board
    # thickness is judged as squeeze (TCLIP_SQUEEZE), not as a collision.
    fit_checks: list | None = field(default_factory=lambda: [(NOMINAL, 0.0), (WORST, 0.0)])

    def add(self, positions: list[Pos]) -> None:
        with Locations(*positions):  # seat disc
            Cylinder(SEAT_D / 2, SEAT_DEPTH, align=(Align.CENTER, Align.CENTER, Align.MIN))
        with Locations(*[p * Pos(0, 0, SEAT_DEPTH) for p in positions]):  # handle sweep
            Cylinder(SEAT_D / 2 + self.handle_clearance, TCLIP_HANDLE[1] - TCLIP_HANDLE[0] + self.handle_clearance,
                     align=(Align.CENTER, Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)
        for p in positions:
            add(p * _seat_cutter(), mode=Mode.SUBTRACT)

    def clip(self, preload: float | None = None) -> Part:
        return tclip(self.board, self.preload if preload is None else preload)

    def loose(self, positions: list[Pos], angle: float = 90.0) -> list[Part]:
        clip = self.clip()
        return [p * _clip_to_board(angle) * clip for p in positions]

    def prints(self, positions: list[Pos]) -> list[tuple[str, Part, int]]:
        flat = self.clip()
        return [(self.piece_name, flat.moved(Pos(0, 0, TCLIP_T / 2)), len(positions))]

    def squeeze(self, board: Board) -> float:
        """How far the clip's bar presses into ``board``'s back (analytic)."""
        grip = SEAT_FLOOR + self.board.thickness - self.preload
        return SEAT_FLOOR + board.thickness - grip

    def check(self, part: Part, positions: list[Pos], obstacles: Part, board: Board | None = None,
              clip: Part | None = None, tol: float = 1e-3) -> TClipCheck:
        # The board comes from the panel (an explicit one must match it).
        board = board_of(obstacles, board)
        # Geometry with a clip that just reaches this board's back: the
        # squeeze is elastic and judged on its own (TCLIP_SQUEEZE).
        clip = tclip_interface(board) if clip is None else clip
        result = check_tclips(part, positions, obstacles, clip, tol=tol)
        return replace(result, squeeze=round(self.squeeze(board), 3))

    def problems(self, part: Part, positions: list[Pos], tol: float = 1e-2) -> list[str]:
        """Each handle sweep must stay inside the part's back outline, or
        add() has cut through a side wall."""
        back = [f for f in part.faces()
                if abs(f.center().Z) < 1e-6 and f.normal_at().Z < -0.99]
        if not back:
            return ["part has no back face at z=0"]
        filled = Face(back[0].outer_wire())
        for f in back[1:]:
            filled = filled.fuse(Face(f.outer_wire()))
        out = []
        r = SEAT_D / 2 + self.handle_clearance
        for i, p in enumerate(positions):
            disc = Face(Wire.make_circle(r)).moved(Location((p.position.X, p.position.Y, 0)))
            outside = disc.cut(filled)
            area = sum(f.area for f in outside.faces()) if outside else 0.0
            if area > tol:
                out.append(f"clip {i}: handle sweep (R{r:.1f}) reaches {area:.0f} mm² outside the "
                           f"part's back: it cuts through a wall; move the clip or widen the part")
        return out


TCLIP_TURN_TOL = 2.0  # mm³ per clip while turning: see check_tclips


def check_tclips(part: Part, positions: list[Pos], obstacles: Part, clip: Part,
                 step: float = 7.5, tol: float = 1e-3, turn_tol: float = TCLIP_TURN_TOL) -> TClipCheck:
    """Push the part flat against the board with ``clip`` upright in every
    seat, turn the clips 90 degrees (each direction), and see whether they
    hold. ``clip`` is in the tclip() frame, without preload (the squeeze is
    elastic); pass the reference clip to test compatibility.

    While turning, up to ``turn_tol`` overlap per clip (board and seat
    together) is allowed: the clip's R1 stem fillets bear on the board's slot
    edges, which the board model has perfectly sharp (real fibreboard edges
    aren't). Measured at 90 degrees: the reference clip 1.34 mm³ on the board;
    cadlib's clip 1.03 on the board + 0.13 on the seat (which has the
    reference's 0.75 mm roundings). Pushing in and holding are checked
    strictly."""
    def near(shape: Part, p: Pos, z0: float, z1: float) -> Part:
        with BuildPart() as region:
            with Locations(p * Pos(0, 0, z0)):
                Cylinder(SEAT_D / 2 + 3, z1 - z0, align=(Align.CENTER, Align.CENTER, Align.MIN))
        return shape & region.part

    def clear(a: Part, b: Part) -> bool:
        return interference(a, b) < tol

    bb = clip.bounding_box()
    depth = bb.size.Y  # far enough out to start clear of the board

    # Per position: the board chunk (z < 0) and the seat chunk (z > 0) around
    # it, moved to the origin. Positions with identical surroundings give
    # identical results, so each distinct situation is checked once.
    situations: dict[tuple, tuple[Part, Part]] = {}
    for p in positions:
        back = p.inverse()
        obs = back * near(obstacles, p, -40, 1)
        own = back * near(part, p, -1, 20)
        # Centre of mass too: volume, area and bounding box can't tell mirror
        # images apart, and clips only turn one way.
        key = tuple(round(v, 3) for shape in (obs, own) for v in (
            shape.volume, shape.area, *shape.bounding_box().min, *shape.bounding_box().max,
            *shape.center(CenterOf.MASS)))
        situations.setdefault(key, (obs, own))
    local = list(situations.values())

    insert_ok = all(
        clear(Pos(0, 0, depth * (1 - k / 8)) * _clip_to_board(0) * clip, obs)
        for obs, _ in local for k in range(9)
    )
    if not insert_ok:
        return TClipCheck(False, None, False, "upright clips don't pass through the board")

    # Board and seat chunks never touch (z < 0 vs z > 0): one boolean per pose.
    both = [obs.fuse(own) for obs, own in local]
    turn = None
    for name, sign in (("cw", -1), ("ccw", 1)):  # cw: the design direction
        angles = [sign * step * k for k in range(1, int(90 / step) + 1)]
        if all(interference(_clip_to_board(a) * clip, b) < turn_tol for a in angles for b in both):
            turn = name
            break
    final = -90 if turn != "ccw" else 90
    retained = all(
        interference(Pos(0, 0, 1.0) * _clip_to_board(final) * clip, obs) > tol
        for obs, _ in local
    )
    return TClipCheck(True, turn, retained)


# --- Project base -------------------------------------------------------------


class SkadisProject(Project):
    """Project that hangs on SKÅDIS. Subclasses set ``MOUNT`` and provide
    ``hooks`` (slot positions) and ``hung`` (the part in the board frame,
    built with ``self.MOUNT.add(self.hooks)``). This base checks mounting on
    every ``FIT_CHECKS`` board, exports the mount's separate prints, and
    provides panels for previews and renders."""

    MOUNT: Mount = IntegratedHooks()
    # A real gap on a nominal board, and at least a fit on a worst-case one.
    FIT_CHECKS: list[tuple[Board, float]] = [(NOMINAL, 0.2), (WORST, 0.0)]

    @property
    def hooks(self) -> list[Pos]:
        raise NotImplementedError

    @property
    def hung(self) -> Part:
        raise NotImplementedError

    @cached_property
    def assembled(self) -> Part:
        """``hung`` with the mount's separate pieces fused in place: one
        solid, for checks. For showing, use ``parts``."""
        return self.MOUNT.assemble(self.hung, self.hooks)

    @cached_property
    def parts(self) -> list[tuple[str, Part]]:
        """The part and each separate piece (clip, glue-in hook) as mounted,
        as separate objects: what you'd actually hold in your hand."""
        pieces = self.MOUNT.loose(self.hooks)
        name = self.MOUNT.piece_name
        return [(self.name, self.hung)] + [(f"{name} {i + 1}", p) for i, p in enumerate(pieces)]

    def preview(self):
        return [(n, p, 1.0) for n, p in self.parts] + [("skadis", self.board, 0.4)]

    def panel(self, board: Board = NOMINAL, clearance: float = 0.0, wall: bool = True) -> Part:
        """Board section behind the part, slots aligned with its hooks."""
        bb = self.assembled.bounding_box()
        anchor = self.hooks[0].position
        return panel(bb.size.X + 80, bb.size.Y + 40, center=(bb.center().X, bb.center().Y),
                     anchor=(anchor.X, anchor.Y), board=board, clearance=clearance, wall=wall)

    @cached_property
    def board(self) -> Part:
        """For previews and renders: nominal board, no wall."""
        return self.panel(wall=False)

    def check(self) -> None:
        problems = self.MOUNT.problems(self.hung, self.hooks)
        if problems:
            raise CheckFailed("; ".join(problems))
        for board, clearance in self.MOUNT.fit_checks or self.FIT_CHECKS:
            result = self.MOUNT.check(self.hung, self.hooks, self.panel(board, clearance))
            label = f"{'nominal' if board == NOMINAL else 'worst-case'} board, clearance {clearance}"
            print(f"SKÅDIS {label}: {result}")
            # The rest height must match the model on the board it's designed for.
            problems = result.problems(max_rest=MAX_REST_OFFSET if board == NOMINAL else None)
            if problems:
                raise CheckFailed(f"{label}: {'; '.join(problems)}")

    def extra_parts(self) -> list[tuple[str, Part, int]]:
        return self.MOUNT.prints(self.hooks)
