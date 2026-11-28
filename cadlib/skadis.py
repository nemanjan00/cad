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
https://buildcad.ai/library/skadis-tool-holder: 5 mm +-0.2). UNVERIFIED:
the wall gap (one source) and ``WORST`` (a guess).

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

from dataclasses import dataclass, field, replace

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
    Rot,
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
    wall_gap: float = 20.0  # board back face to wall (IKEA spacers); one source, unverified


NOMINAL = Board()
# Worst case for fit: swollen fibreboard, slots undersized. A guess until measured.
WORST = replace(NOMINAL, slot_w=4.7, slot_h=14.7, thickness=5.3)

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

    def problems(self, part: Part, positions: list[Pos], tol: float = 1e-3) -> list[str]:
        """Assembly problems (separate pieces colliding with the part)."""
        out = []
        for i, piece in enumerate(self.loose(positions)):
            if interference(piece, part) > tol:
                out.append(f"piece {i} collides with the part (no room to assemble)")
        return out


@dataclass
class IntegratedHooks(Mount):
    """Hooks printed as part of the part. No assembly; printed upright the
    hook tails need supports (printed on their side, they don't)."""

    hook: dict = field(default_factory=dict)  # Hook() arguments

    def add(self, positions: list[Pos]) -> None:
        with Locations(*positions):
            Hook(**self.hook)


@dataclass
class GluedHooks(Mount):
    """Hooks printed separately and glued into sockets in the part's back.

    Each hook is printed lying flat (no supports, bending load along the
    layers) and has a tenon that bottoms out in its socket, so the neck sits
    exactly at the back face. The tenon reaches above the neck, so it only
    fits the right way up. Bosses around the sockets give thin walls enough
    material; they grow into the part's interior.
    """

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
        return [("hook", flat, len(positions))]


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


# --- Project base -------------------------------------------------------------

from functools import cached_property  # noqa: E402

from cadlib.project import CheckFailed, Project  # noqa: E402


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
        """``hung`` with the mount's separate pieces in place."""
        return self.MOUNT.assemble(self.hung, self.hooks)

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
        for board, clearance in self.FIT_CHECKS:
            result = check_mount(self.assembled, self.panel(board, clearance))
            label = f"{'nominal' if board == NOMINAL else 'worst-case'} board, clearance {clearance}"
            print(f"SKÅDIS {label}: {result}")
            # The rest height must match the model on the board it's designed for.
            problems = result.problems(max_rest=MAX_REST_OFFSET if board == NOMINAL else None)
            if problems:
                raise CheckFailed(f"{label}: {'; '.join(problems)}")

    def extra_parts(self) -> list[tuple[str, Part, int]]:
        return self.MOUNT.prints(self.hooks)
