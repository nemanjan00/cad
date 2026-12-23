"""PCB clamp for the hex bench: a rail with a dovetail head (like a small
Picatinny rail) on hex feet, and two identical jaws that slide on it.

Each jaw holds a board edge in a notch on top of its inner face: a flat
ledge under the board and a 45° undercut lip over its top corner. A rubber
band in a groove round both jaws, low down where jaw and rail meet, pulls
them together: spread them to put a board in, and the band clamps it. The
lip turns the band's pull into a push down, so the board is pressed flat on
the ledges, whatever its thickness up to the lip's height.

Rail frame: rail along X, cell (0, 0) under its middle; holder frame z (the
hex feet's bottoms at z = 0). Everything prints as modelled: the 45° faces
(head flanks, jaw lips, channel) need no supports.
"""

from functools import cached_property

from build123d import *

from cadlib.hexbench import HexGrid, Layout
from cadlib.project import CheckFailed, Project, Render

GRID = HexGrid()

# --- Rail ----------------------------------------------------------------------
RAIL_CELLS = 7  # length in cells along X (odd: cell (0, 0) in the middle): 140 mm
BASE_W = 22.0  # base strip across the rail: whole hex feet fit in it (21.8 point to point)
# Head profile (Y, Z above the base's top), half: a neck, 45° flanks under a flat-sided head.
NECK = (3.5, 1.5)  # half width, height
HEAD = (5.0, 0.6)  # half width, vertical side above the flanks (low: the band crosses over it)

# --- Jaw -----------------------------------------------------------------------
JAW_L = 14.0  # along the rail
JAW_W = 30.0  # across: the length of board edge it holds
JAW_LIFT = 0.3  # jaw bottom above the base's top
SLIDE = 0.2  # per side, channel to rail head
LEDGE_Z = 6.5  # board underside above the base's top: components underneath need this much
LIP = 3.0  # 45° undercut: taller than the thickest board, so the lip reaches over its corner
LEDGE_OUT = 1.5  # ledge sticks out past the lip's tip (what the board rests on beyond it)
BACK_R = 4.0  # jaw's back corners, round for the band

# --- Rubber band -----------------------------------------------------------------
BAND_W = 2.5  # groove width
BAND_D = 1.2  # groove depth
BAND_R = 0.9  # band cross-section (preview): sits in the groove, 0.6 mm proud

# --- Boards (checks and demo) -------------------------------------------------------
BOARD_T = (0.8, 2.4)  # thinnest and thickest board held
DEMO_BOARD = (70.0, 50.0, 1.6)  # x (between the jaws), y, thickness

# --- Derived -----------------------------------------------------------------------
RAIL_L = RAIL_CELLS * GRID.pitch - 2 * GRID.clearance
S = GRID.foot_h + GRID.floor  # the base's top, holder frame
HEAD_TOP = NECK[1] + (HEAD[0] - NECK[0]) + HEAD[1]  # 45° flanks
JAW_H = LEDGE_Z + LIP
# Behind each jaw the band crosses over the rail: its groove sits just above the head, under the board.
BAND_Z = HEAD_TOP + 0.2 + BAND_R
WALL_X = JAW_L - (LIP + LEDGE_OUT)  # the lip's root, from the jaw's back


def head_profile(grow: float = 0.0, below: float = 0.0) -> Sketch:
    """Rail head cross-section on Plane.YZ (local x = Y, local y = Z, from S),
    grown by ``grow`` and reaching ``below`` under the base's top."""
    (n, nh), (h, hh) = NECK, HEAD
    half = [(0, -below), (n, -below), (n, nh), (h, nh + (h - n)), (h, HEAD_TOP), (0, HEAD_TOP)]
    pts = half + [(-y, z) for y, z in reversed(half[1:-1])]
    sk = Sketch() + Polygon(*pts, align=None)
    return offset(sk, amount=grow, kind=Kind.INTERSECTION) if grow else sk


class PcbClamp(Project):
    """Hex-bench PCB clamp: dovetail rail on hex feet, two jaws, a rubber band."""

    # --- rail (a holder for cadlib.hexbench.Layout) --------------------------------

    @cached_property
    def _footprint(self):
        return GRID.footprint_of(Sketch() + Rectangle(RAIL_L, BASE_W))

    @property
    def footprint(self) -> Sketch:
        return self._footprint[0]

    @property
    def cells(self):
        return self._footprint[1]

    @cached_property
    def rail(self) -> Part:
        head = Plane.YZ.offset(-RAIL_L / 2) * head_profile(below=0.5)
        rail = Pos(0, 0, S) * extrude(head, RAIL_L)
        return GRID.base_in(self.footprint, self.cells) + rail

    # --- jaw -----------------------------------------------------------------------

    @cached_property
    def jaw(self) -> Part:
        """One jaw, back face at x = 0, inner face (the notch) at x = JAW_L, holder frame z."""
        z0 = S + JAW_LIFT
        outline = Sketch() + Pos(JAW_L / 2, 0) * Rectangle(JAW_L, JAW_W)
        outline = fillet(outline.vertices().group_by(Axis.X)[0], BACK_R)  # round back corners
        body = Pos(0, 0, z0) * extrude(outline, S + JAW_H - z0)
        # Channel: the rail head grown by the slide clearance, through the jaw.
        body -= Pos(0, 0, S) * extrude(Plane.YZ.offset(-1) * head_profile(SLIDE, below=1.0), JAW_L + 2)
        # Board notch, in the XZ section: ledge at LEDGE_Z, 45° lip from the wall up to the top.
        # The lip's underside runs (WALL_X, LEDGE_Z) -> (WALL_X + LIP, JAW_H): 45°, facing down and in.
        notch = [(WALL_X, LEDGE_Z), (JAW_L + 1, LEDGE_Z), (JAW_L + 1, JAW_H + 1), (WALL_X + LIP + 1, JAW_H + 1),
                 (WALL_X + LIP, JAW_H)]
        cut = Plane.XZ * (Sketch() + Polygon(*[(x, S + z) for x, z in notch], align=None))
        body -= Pos(0, JAW_W / 2 + 1, 0) * extrude(cut, JAW_W + 2)
        # Band groove round the back and both sides (not the inner face).
        ring = Pos(0, 0, S + BAND_Z - BAND_W / 2) * (
            extrude(outline, BAND_W) - extrude(offset(outline, amount=-BAND_D), BAND_W))
        inner = Pos(JAW_L - 0.01, -JAW_W, 0) * Box(10, 2 * JAW_W, 100, align=(Align.MIN, Align.MIN, Align.MIN))
        body -= ring - inner
        return body

    def jaw_at(self, back_x: float, facing: int) -> Part:
        """A jaw on the rail, back face at ``back_x``, notch facing +X (1) or -X (-1)."""
        return Pos(back_x, 0, 0) * (self.jaw if facing > 0 else Rot(0, 0, 180) * self.jaw)

    # --- a board between the jaws --------------------------------------------------------

    def clamp(self, width: float, t: float) -> tuple[Part, Part, Part]:
        """Jaws closed on a board ``width`` across (X) and ``t`` thick: the board
        rests on both ledges, its top corners against the lips."""
        # A jaw facing +X has its lip's root at back + WALL_X; the lip meets the
        # board's top corner t further in, so that's where the board's edge is.
        back = width / 2 + t + WALL_X
        a, b = self.jaw_at(-back, 1), self.jaw_at(back, -1)
        board = Pos(0, 0, S + LEDGE_Z) * Box(width, DEMO_BOARD[1], t, align=(Align.CENTER, Align.CENTER, Align.MIN))
        return a, b, board

    def band(self, a_back: float, b_back: float) -> Part:
        """The rubber band round both jaws (preview): in the grooves round
        each jaw's back, straight along both sides between them. Its path is
        the outline round both jaws (a rounded rectangle back to back), sunk to
        the grooves' bottom."""
        r = BAND_R
        loop = Sketch() + Pos((a_back + b_back) / 2, 0) * RectangleRounded(b_back - a_back, JAW_W, BACK_R)
        path = offset(loop, amount=-(BAND_D - r), kind=Kind.ARC).wire()
        path = Pos(0, 0, S + BAND_Z) * path
        return sweep(Plane(origin=path @ 0, z_dir=path % 0) * Circle(r), path=path)

    # --- project -------------------------------------------------------------------------

    def build(self) -> Part:
        return self.rail

    def extra_parts(self):
        return [("jaw", self.jaw, 2)]

    def check(self) -> None:
        problems = []

        def hits(a: Part, b: Part) -> float:
            c = a & b
            return c.volume if c is not None else 0.0

        jaw = self.jaw_at(-JAW_L / 2, 1)
        if hits(jaw, self.rail) > 1e-3:
            problems.append("jaw doesn't fit the rail")
        if hits(Pos(0, 0, 0.5) * jaw, self.rail) < 1e-3:
            problems.append("jaw lifts off the rail: the channel doesn't hold the head")
        swept = Pos(-RAIL_L / 2, 0, 0) * self.jaw + Pos(RAIL_L / 2 - JAW_L, 0, 0) * self.jaw
        if hits(swept, self.rail) > 1e-3:
            problems.append("jaw doesn't slide along the whole rail")
        for t in BOARD_T:
            a, b, board = self.clamp(DEMO_BOARD[0], t)
            if hits(board, a) + hits(board, b) > 1e-3:
                problems.append(f"{t} mm board doesn't fit between the jaws")
            if hits(Pos(0, 0, 0.3) * board, a) < 1e-3:
                problems.append(f"{t} mm board lifts out: the lips don't hold it")
        # On the bench: in the sockets, on the ridges, clip holes.
        panel = GRID.panel(8, 2)
        placed = GRID.place(self.rail, (4, 0))
        if hits(placed, panel) > 1e-3:
            problems.append("rail's hex base overlaps the panel")
        if hits(Pos(0, 0, -0.05) * placed, panel) < 1e-3:
            problems.append("rail doesn't rest on the panel's ridges")
        # The band: over the rail head behind the jaws, under the board, in the jaws' grooves.
        rail, a, b, board, band = self.demo
        for name, shape in (("the rail", rail), ("the board", board), ("jaw A", a), ("jaw B", b)):
            if hits(band, shape) > 0.1:
                problems.append(f"rubber band runs through {name}")
        if BAND_Z + BAND_W / 2 > LEDGE_Z - 0.4:
            problems.append("band groove too close under the ledge")
        if problems:
            raise CheckFailed("; ".join(problems))
        print(f"rail {RAIL_L:.1f} x {BASE_W} mm on {len(self.cells)} cells, head {2 * HEAD[0]} mm wide; "
              f"jaw {JAW_L} x {JAW_W} x {JAW_H - JAW_LIFT:.1f} mm; boards {BOARD_T[0]}-{BOARD_T[1]} mm thick, "
              f"underside {LEDGE_Z} mm above the rail's base; band {BAND_Z:.1f} mm up, over the {HEAD_TOP:.1f} mm head")

    @cached_property
    def demo(self) -> list[Part]:
        a, b, board = self.clamp(DEMO_BOARD[0], DEMO_BOARD[2])
        a_back = a.bounding_box().min.X
        b_back = b.bounding_box().max.X
        return [self.rail, a, b, board, self.band(a_back, b_back)]

    @cached_property
    def demo_open(self) -> list[Part]:
        """Before a board goes in: band on, jaws pulled together (one board
        thickness apart, nothing between)."""
        a, b, _ = self.clamp(20.0, 1.6)
        return [self.rail, a, b, self.band(a.bounding_box().min.X, b.bounding_box().max.X)]

    def preview(self):
        names = ["rail", "jaw A", "jaw B", "board", "band"]
        return [(n, p, 0.5 if n == "board" else 1.0) for n, p in zip(names, self.demo)]

    @cached_property
    def section(self) -> list[Part]:
        """The jaw cut through its middle (XZ), showing the notch, channel and groove."""
        half = Box(100, 100, 100, align=(Align.CENTER, Align.MIN, Align.CENTER))
        return [s & half for s in self.demo[:4]]

    def renders(self) -> list[Render]:
        return [
            Render("render.svg", self.demo, direction=(1.0, -1.4, 1.0), width_px=640),
            Render("render_band.svg", self.demo_open, direction=(1.2, -1.0, 0.8), width_px=560),
            Render("render_top.svg", [x for i, x in enumerate(self.demo) if i != 3], direction=(0, 0, 1),
                   up=(0, 1, 0), width_px=640),
            Render("render_jaw.svg", self.jaw, direction=(1.4, -1.0, 0.9), width_px=360),
            Render("render_section.svg", self.section, direction=(0, -1, 0), width_px=640),
        ]


if __name__ == "__main__":
    PcbClamp.main()
