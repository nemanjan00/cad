"""Hex-grid bench: a thin panel of hex sockets and holders that drop into it.

Like Gridfinity, but on a hex lattice: holders don't clip in, their hex feet
just sit in the panel's sockets so they can't slide or turn. A hex lattice
maps onto itself every 60°, so any holder fits in 6 orientations, whatever
its size, and can sit at any cell.

Cells are on axial coordinates (q, r): centre = q * a + r * b with
a = (PITCH, 0) and b = (PITCH / 2, PITCH * sqrt(3) / 2). Cells are
pointy-topped hexagons, PITCH across flats, so neighbours share a flat.

Panel (z = 0 .. skin + depth): a thin solid skin, then sockets with 45°
walls, a flat ridge on top of the webs. Panels join edge to edge (the edge
follows the outer cells, so the lattice runs on) with dovetail tabs in the
skin. Holder: hex feet with 45° sides under a floor slab, cut off at the
holder's outline; the slab rests on the ridges, the feet hang clear of the
skin. Both print as modelled, with no supports.

    grid = HexGrid()
    grid.panel(cols=10, rows=10)
    holder = DeviceHolder(grid, Device("analyzer", (60, 40, 18)))
    holder.part()                      # in print orientation
    grid.place(holder.part(), (3, 2), turns=1)   # on the panel, 60° turned
"""

import math
from dataclasses import dataclass, field
from functools import cached_property

from build123d import (Align, Box, Kind, Location, Part, Plane, Polygon,
                       Pos, Rectangle, RectangleRounded, RegularPolygon, Rot, Sketch, extrude, loft, offset)

from cadlib.jumper_comb import JumperComb

Cell = tuple[int, int]

SQRT3 = math.sqrt(3)


def hexagon(af: float) -> Sketch:
    """Pointy-topped hexagon, ``af`` across flats (flats face ±X)."""
    return Sketch() + RegularPolygon(af / 2, 6, major_radius=False, rotation=30)


def turn_cell(cell: Cell, turns: int) -> Cell:
    """The cell rotated by turns x 60° about cell (0, 0)."""
    q, r = cell
    for _ in range(turns % 6):
        q, r = -r, q + r  # a -> b, b -> b - a
    return q, r


@dataclass(frozen=True)
class HexGrid:
    pitch: float = 20.0  # cell to cell = cell across flats
    depth: float = 3.0  # socket depth
    ridge: float = 0.8  # flat on top of the webs: what holders rest on
    clearance: float = 0.15  # per side, foot to socket (uncalibrated: print the coupon)
    foot_lift: float = 0.4  # feet end this far above the desk: holders rest on the ridges only
    floor: float = 2.0  # holder slab above the feet
    skin: float = 1.6  # solid layer under the sockets: carries the joints and the U-clips
    tab_neck: float = 6.0  # dovetail tabs joining panels: width at the edge
    tab_head: float = 9.0  # width at the tip
    tab_len: float = 5.0  # how far a tab reaches into the next panel
    joint_clearance: float = 0.15  # per side, tab to slot and edge to edge
    # U-clip, pushed up from under the panel through a socket's skin into the
    # holder's foot: two prongs whose barbs catch a ledge in the foot, and a
    # bar in a recess under the skin, so it pulls the holder onto the panel.
    clip_w: float = 3.0  # clip width (print thickness)
    clip_t: float = 0.8  # prong thickness
    clip_gap: float = 2.4  # between the prongs: room to flex in
    clip_barb: float = 0.2  # barb reach, = prong flex when snapping in
    clip_barb_h: float = 0.8  # barb height, catch face to prong tip
    clip_catch: float = 30.0  # catch face, degrees from horizontal (90: permanent, lower: pulls out)
    clip_bar: float = 0.8  # bar thickness = recess depth under the skin
    clip_bar_len: float = 9.0  # keeps clear of the joint slots at the panel edges
    clip_ledge: float = 2.0  # catch ledge in the foot, above the foot's bottom
    clip_play: float = 0.05  # barb above the ledge when seated
    clip_c: float = 0.1  # per side, prong to pocket and clip to panel

    # --- lattice -----------------------------------------------------------

    def centre(self, cell: Cell) -> tuple[float, float]:
        q, r = cell
        return (q + r / 2) * self.pitch, r * self.pitch * SQRT3 / 2

    def cell_at(self, x: float, y: float) -> Cell:
        """Nearest cell centre (cube rounding)."""
        r = y / (self.pitch * SQRT3 / 2)
        q = x / self.pitch - r / 2
        s = -q - r
        rq, rr, rs = round(q), round(r), round(s)
        dq, dr, ds = abs(rq - q), abs(rr - r), abs(rs - s)
        if dq > dr and dq > ds:
            rq = -rr - rs
        elif dr > ds:
            rr = -rq - rs
        return rq, rr

    def location(self, cell: Cell, turns: int = 0) -> Location:
        """Holder frame -> panel frame: holder's cell (0, 0) on ``cell``, turned
        ``turns`` x 60° (counter-clockwise from above), slab on the ridges."""
        x, y = self.centre(cell)
        return Pos(x, y, self.top - self.foot_h) * Rot(0, 0, 60 * turns)

    def place(self, part: Part, cell: Cell, turns: int = 0) -> Part:
        return self.location(cell, turns) * part

    # --- sizes -------------------------------------------------------------

    @property
    def socket_top(self) -> float:
        return self.pitch - self.ridge

    @property
    def top(self) -> float:
        """Panel top (the ridges): skin + sockets."""
        return self.skin + self.depth

    @property
    def socket_bottom(self) -> float:
        return self.socket_top - 2 * self.depth

    @property
    def foot_h(self) -> float:
        return self.depth - self.foot_lift

    @property
    def foot_top(self) -> float:
        return self.socket_top - 2 * self.clearance

    def rows_cells(self, cols: int, rows: int) -> list[Cell]:
        """A rectangular patch: ``rows`` rows of ``cols`` cells, odd rows shifted
        half a pitch right (the panel is cols + 1/2 pitches wide)."""
        return [(c - r // 2, r) for r in range(rows) for c in range(cols)]

    # --- panel -------------------------------------------------------------

    def panel_shift(self, cols: int, rows: int) -> tuple[Cell, Cell]:
        """Cell offsets of the next panel to the right and above; panels join
        on these, and the lattice runs on across the seam. ``rows`` must be
        even, so the next panel up starts with an unshifted row."""
        return (cols, 0), (-(rows // 2), rows)

    def panel_tabs(self, cols: int, rows: int) -> tuple[list[Location], list[Location]]:
        """Dovetail tabs on the right (+x) and top (+y) edges: locations at the
        edge, x pointing out of the panel. The matching slots are at the same
        places moved back by one panel (``panel_shift``)."""
        right, top = [], []
        for r in range(1, rows, 2):  # odd rows: the right-most flats
            x, y = self.centre((cols - 1 - r // 2, r))
            right.append(Location((x + self.pitch / 2, y, 0), (0, 0, 0)))
        r = rows - 1
        for c in range(0, cols - 1):  # pointy tops of the top row, minus the last
            x, y = self.centre((c - r // 2, r))
            top.append(Location((x, y + self.pitch / SQRT3, 0), (0, 0, 90)))
        return right, top

    def tab(self, grow: float = 0.0) -> Sketch:
        """Dovetail outline: neck on the edge (x = 0), head at x = tab_len."""
        n, h, l = self.tab_neck / 2 + grow, self.tab_head / 2 + grow, self.tab_len + grow
        return Sketch() + Polygon((-0.5, -n), (0, -n), (l, -h), (l, h), (0, n), (-0.5, n), align=None)

    def panel_outline(self, cols: int, rows: int) -> Sketch:
        cells = self.rows_cells(cols, rows)
        union = Sketch() + [Pos(*self.centre(c)) * hexagon(self.pitch) for c in cells]
        return offset(union, amount=-self.joint_clearance, kind=Kind.INTERSECTION)

    def panel_size(self, cols: int, rows: int) -> tuple[float, float]:
        bb = self.panel_outline(cols, rows).bounding_box()
        return bb.size.X, bb.size.Y

    def panel(self, cols: int, rows: int) -> Part:
        """Panel of cols x rows sockets, origin at cell (0, 0)'s centre. Its
        edge follows the outer cells, so the next panel (``panel_shift``)
        meets it along a web, half from each; dovetail tabs in the skin join
        them."""
        if rows % 2:
            raise ValueError("panel rows must be even, so panels stack vertically")
        cells = self.rows_cells(cols, rows)
        body = extrude(self.panel_outline(cols, rows), self.top)
        top = Sketch() + [Pos(*self.centre(c)) * hexagon(self.socket_top) for c in cells]
        sockets = extrude(Plane.XY.offset(self.top) * top, amount=self.depth, dir=(0, 0, -1), taper=45)
        body -= sockets
        # U-clip openings in every socket's skin: a slot for the prongs and a
        # recess for the bar, three ways (a holder at any of its 6 turns).
        opening = Part() + [Rot(0, 0, a) * o for a in (0, 60, 120) for o in self.clip_openings()]
        body -= Part() + [Pos(*self.centre(c)) * opening for c in cells]
        right, up = self.panel_tabs(cols, rows)
        (sx, _), (ux, uy) = (self.centre(d) for d in self.panel_shift(cols, rows))
        tab = extrude(self.tab(), self.skin)
        slot = extrude(self.tab(self.joint_clearance), self.skin + 0.01).moved(Location((0, 0, -0.005)))
        for loc in right:
            body = body + loc * tab - Pos(-sx, 0) * loc * slot
        for loc in up:
            body = body + loc * tab - Pos(-ux, -uy) * loc * slot
        return body

    # --- holder base ----------------------------------------------------------

    def cells_under(self, outline: Sketch) -> list[Cell]:
        """Cells whose hexagon overlaps ``outline`` (holder frame, XY)."""
        bb = outline.bounding_box()
        lo = self.cell_at(bb.min.X, bb.min.Y)
        hi = self.cell_at(bb.max.X, bb.max.Y)
        span = max(hi[0] - lo[0], hi[1] - lo[1]) + 4
        cells = []
        for q in range(lo[0] - span, hi[0] + span + 1):
            for r in range(lo[1] - 2, hi[1] + 3):
                hx = Pos(*self.centre((q, r))) * hexagon(self.pitch)
                common = hx & outline
                if common is not None and common.area > 1e-3:
                    cells.append((q, r))
        return cells

    def base(self, cells: list[Cell]) -> Part:
        """Feet + floor slab over whole ``cells``: z = 0 (foot bottoms) ..
        foot_h + floor. The slab is the cells' union shrunk by the clearance."""
        return self.base_in(self.cell_outline(cells), cells)

    def cell_outline(self, cells: list[Cell]) -> Sketch:
        cell_sk = Sketch() + [Pos(*self.centre(c)) * hexagon(self.pitch) for c in cells]
        return offset(cell_sk, amount=-self.clearance, kind=Kind.INTERSECTION)

    def base_in(self, outline: Sketch, cells: list[Cell]) -> Part:
        """Floor slab of ``outline`` with the feet of ``cells`` under it, cut
        off flush with the outline. A cut-off foot is still inside its socket,
        and its cut face is vertical: nothing overhangs."""
        slab = Pos(0, 0, self.foot_h) * extrude(outline, self.floor)
        feet_sk = Sketch() + [Pos(*self.centre(c)) * hexagon(self.foot_top) for c in cells]
        feet = extrude(Plane.XY.offset(self.foot_h) * feet_sk, amount=self.foot_h, dir=(0, 0, -1), taper=45)
        feet = feet & extrude(outline, self.foot_h)
        base = slab + feet
        whole = [c for c in cells if ((Pos(*self.centre(c)) * hexagon(self.foot_top)) - outline).area < 1e-3]
        if whole:
            base -= Part() + [Pos(*self.centre(c)) * self.clip_pocket() for c in whole]
        return base

    # --- U-clip -------------------------------------------------------------

    @property
    def _clip_x(self) -> tuple[float, float]:
        """Prong inner and outer faces (x, from the centre)."""
        return self.clip_gap / 2, self.clip_gap / 2 + self.clip_t

    @property
    def clip_z_ledge(self) -> float:
        """The foot's catch ledge, panel frame."""
        return self.skin + self.foot_lift + self.clip_ledge

    def _profile(self, half: list[tuple[float, float]], width: float) -> Part:
        """Mirror a half profile (x >= 0, XZ plane) and extrude it ``width`` along Y, centred."""
        pts = half + [(-x, z) for x, z in reversed(half)]
        sk = Plane.XZ * (Sketch() + Polygon(*pts, align=None))
        return Pos(0, width / 2, 0) * extrude(sk, width)

    def clip(self) -> Part:
        """The U-clip, seated, panel frame (cell centre, z = 0 the desk)."""
        xi, xo = self._clip_x
        b, rise = self.clip_barb, self.clip_barb * math.tan(math.radians(self.clip_catch))
        zc = self.clip_z_ledge + self.clip_play
        tip = zc + self.clip_barb_h
        outer = [(0, 0), (self.clip_bar_len / 2, 0), (self.clip_bar_len / 2, self.clip_bar), (xo, self.clip_bar),
                 (xo, zc), (xo + b, zc + rise), (xo + b, zc + rise + 0.2), (xo, tip), (xi, tip),
                 (xi, self.clip_bar)]
        # one polygon around the U: right half out and back, then the mirror
        pts = outer + [(-x, z) for x, z in reversed(outer[1:])]
        sk = Plane.XZ * (Sketch() + Polygon(*pts, align=None))
        return Pos(0, self.clip_w / 2, 0) * extrude(sk, self.clip_w)

    def clip_print(self) -> Part:
        """The clip lying flat (profile on the bed)."""
        return Rot(90, 0, 0) * self.clip()

    def clip_openings(self) -> list[Part]:
        """Prong slot through the skin and bar recess under it, along X, panel frame."""
        c, w = self.clip_c, self.clip_w / 2 + self.clip_c
        slot_x = self._clip_x[1] + self.clip_barb + c  # barbs pass it unsqueezed
        slot = Pos(0, 0, -0.01) * Box(2 * slot_x, 2 * w, self.skin + 0.02, align=(Align.CENTER, Align.CENTER, Align.MIN))
        recess = Pos(0, 0, -0.01) * Box(self.clip_bar_len + 2 * c, 2 * w, self.clip_bar + 0.01,
                                        align=(Align.CENTER, Align.CENTER, Align.MIN))
        return [slot, recess]

    def clip_pocket(self) -> Part:
        """Pocket in a foot, holder frame (z = 0 the foot's bottom), along X:
        narrow (squeezes the prongs, lead-in at the bottom), then wider above
        the catch ledge for the barbs."""
        n = self._clip_x[1] + self.clip_c
        w = n + self.clip_barb + self.clip_c
        rise = (w - n) * math.tan(math.radians(self.clip_catch))
        top = self.clip_ledge + self.clip_play + self.clip_barb_h + 0.3
        half = [(0, -0.01), (n + 0.3, -0.01), (n, 0.3), (n, self.clip_ledge), (w, self.clip_ledge + rise),
                (w, top), (0, top)]
        return self._profile(half, self.clip_w + 2 * self.clip_c)

    def clip_strain(self) -> float:
        """Peak strain in a prong snapping in: cantilever from the bar to the
        barb, deflected by the barb's reach (3 t d / 2 L^2)."""
        free = self.clip_z_ledge + self.clip_play - self.clip_bar
        return 1.5 * self.clip_t * self.clip_barb / free ** 2

    def footprint(self, w: float, h: float) -> tuple[Sketch, list[Cell]]:
        """Base outline and the cells it stands in, for a holder w x h
        centred on cell (0, 0): the rectangle itself, with feet cut off at its
        edge. When no whole foot fits inside it (smaller than a cell), the
        rectangle plus cell (0, 0), so it still stands on one full foot."""
        rect = Sketch() + Rectangle(w, h)

        def foot(c: Cell) -> Sketch:
            return Pos(*self.centre(c)) * hexagon(self.foot_top)

        if not any((foot(c) - rect).area < 1e-3 for c in self.cells_under(rect)):
            rect = rect + self.cell_outline([(0, 0)])
        cells = [c for c in self.cells_under(rect)
                 if (common := foot(c) & rect) is not None and common.area > 1e-3]
        return rect, cells


SIDES = {"-x": (-1, 0), "+x": (1, 0), "-y": (0, -1), "+y": (0, 1)}


@dataclass(frozen=True)
class Device:
    name: str
    size: tuple[float, float, float]  # X, Y, Z (height) of the device's box
    open_side: str = "-y"  # no wall here: the device slides in and out this way
    cutouts: tuple = ()  # (side, offset along the wall, width, height above the floor) for cables


@dataclass(frozen=True)
class DeviceHolder:
    """A pocket for a box-shaped device on a hex base: walls on three sides
    with a lip over the device's top edges (45° underneath, no supports), the
    fourth side open. The device slides in under the lips and can't lift."""

    grid: HexGrid
    device: Device
    clearance: float = 0.5  # per side around the device
    wall: float = 2.0
    lip: float = 3.0  # how far the lips reach in from the walls
    lip_t: float = 1.6  # lip thickness above its chamfer
    lip_gap: float = 0.5  # device top to the lip's underside

    @property
    def name(self) -> str:
        return self.device.name

    @property
    def inner(self) -> tuple[float, float]:
        x, y, _ = self.device.size
        return x + 2 * self.clearance, y + 2 * self.clearance

    @property
    def outer(self) -> tuple[float, float]:
        x, y = self.inner
        return x + 2 * self.wall, y + 2 * self.wall

    @property
    def z_floor(self) -> float:
        """Pocket floor, holder frame (the device stands here)."""
        return self.grid.foot_h + self.grid.floor

    @property
    def z_chamfer(self) -> float:
        """Where the lip's chamfer meets the wall: at the device's edge (one
        clearance in) it is lip_gap above the device's top."""
        return self.z_floor + self.device.size[2] + self.lip_gap - self.clearance

    @property
    def z_top(self) -> float:
        return self.z_chamfer + self.lip + self.lip_t

    @cached_property
    def _footprint(self) -> tuple[Sketch, list[Cell]]:
        return self.grid.footprint(*self.outer)

    @property
    def footprint(self) -> Sketch:
        """Base outline, holder frame."""
        return self._footprint[0]

    @property
    def cells(self) -> list[Cell]:
        """Sockets the feet stand in (some only partly)."""
        return self._footprint[1]

    def _open(self, rect: tuple[float, float], extra: float) -> Sketch:
        """``rect`` (centred) stretched out through the open side by ``extra``."""
        sx, sy = SIDES[self.device.open_side]
        w, h = rect[0] + abs(sx) * extra, rect[1] + abs(sy) * extra
        return Pos(sx * extra / 2, sy * extra / 2) * Rectangle(w, h)

    def part(self) -> Part:
        g, (ix, iy), (ox, oy) = self.grid, self.inner, self.outer
        through = self.wall + 1  # past the open side's (missing) wall
        window = (ix - 2 * self.lip, iy - 2 * self.lip)
        walls = Pos(0, 0, g.foot_h) * Box(ox, oy, self.z_top - g.foot_h, align=(Align.CENTER, Align.CENTER, Align.MIN))
        pocket = Pos(0, 0, self.z_floor) * extrude(Sketch() + self._open((ix, iy), 2 * through),
                                                   self.z_chamfer - self.z_floor)
        chamfer = loft([Plane.XY.offset(self.z_chamfer) * self._open((ix, iy), 2 * through),
                        Plane.XY.offset(self.z_chamfer + self.lip) * self._open(window, 2 * through + 2 * self.lip)])
        top = Pos(0, 0, self.z_chamfer + self.lip) * extrude(
            Sketch() + self._open(window, 2 * through + 2 * self.lip), self.lip_t + 1)
        body = walls - pocket - chamfer - top
        for side, along, width, height in self.device.cutouts:
            sx, sy = SIDES[side]
            cut = Box(width if sx == 0 else 2 * self.wall + 2, 2 * self.wall + 2 if sx == 0 else width,
                      self.z_top, align=(Align.CENTER, Align.CENTER, Align.MIN))
            px = sx * (ix + self.wall) / 2 + (along if sx == 0 else 0)
            py = sy * (iy + self.wall) / 2 + (along if sy == 0 else 0)
            body -= Pos(px, py, self.z_floor + height) * cut
        return g.base_in(self.footprint, self.cells) + body

    def device_at(self, lift: float = 0.0, slide: float = 0.0) -> Part:
        """The device's box, in place (holder frame), lifted and/or slid out
        through the open side."""
        x, y, z = self.device.size
        sx, sy = SIDES[self.device.open_side]
        return Pos(sx * slide, sy * slide, self.z_floor + lift) * Box(x, y, z, align=(Align.CENTER, Align.CENTER, Align.MIN))

    def problems(self, part: Part) -> list[str]:
        def hits(shape: Part) -> float:
            common = shape & part
            return common.volume if common is not None else 0.0

        n = self.device.name
        out = []
        if hits(self.device_at()) > 1e-3:
            out.append(f"{n}: device doesn't fit the pocket")
        if hits(self.device_at(lift=self.lip_gap + 0.3)) < 1e-3:
            out.append(f"{n}: device can lift out, the lips don't hold it")
        x, y, z = self.device.size
        sx, sy = SIDES[self.device.open_side]
        reach = max(self.outer) + 1
        swept = Pos(sx * reach / 2, sy * reach / 2, self.z_floor) * Box(
            x + abs(sx) * reach, y + abs(sy) * reach, z, align=(Align.CENTER, Align.CENTER, Align.MIN))
        if hits(swept) > 1e-3:
            out.append(f"{n}: device can't slide out of the open side")
        return out


@dataclass
class Layout:
    """Holders on a panel: (holder, cell, turns). A holder is anything with
    ``name``, ``footprint`` (base outline), ``cells`` and ``part()``
    (DeviceHolder, CombStand). Holders may share a socket (each with a
    cut-off foot in it) as long as their outlines keep ``gap`` apart."""

    grid: HexGrid
    cols: int
    rows: int
    items: list[tuple[object, Cell, int]] = field(default_factory=list)
    gap: float = 0.5

    def outline(self, holder, at: Cell, turns: int) -> Sketch:
        return Pos(*self.grid.centre(at)) * Rot(0, 0, 60 * turns) * holder.footprint

    def problems(self) -> list[str]:
        panel = set(self.grid.rows_cells(self.cols, self.rows))
        out = []
        for holder, at, turns in self.items:
            off = {(q + at[0], r + at[1]) for q, r in (turn_cell(c, turns) for c in holder.cells)} - panel
            if off:
                out.append(f"{holder.name}: off the panel at {sorted(off)}")
        grown = [offset(self.outline(*item), amount=self.gap / 2, kind=Kind.INTERSECTION) for item in self.items]
        for i, a in enumerate(grown):
            for j in range(i + 1, len(grown)):
                common = a & grown[j]
                if common is not None and common.area > 1e-3:
                    out.append(f"{self.items[i][0].name} and {self.items[j][0].name} closer than {self.gap} mm")
        return out


@dataclass(frozen=True)
class CombStand:
    """A jumper comb (cadlib.jumper_comb) on a post on a hex base: holds a
    ribbon of loose jumpers ``wire_z`` above the panel, running along the
    holder's X. Wires press in from the top."""

    grid: HexGrid
    comb: JumperComb
    wire_z: float = 20.0  # wire centres above the panel's top

    @property
    def name(self) -> str:
        return f"comb_{self.comb.n}"

    @property
    def z_wire(self) -> float:
        """Wire centres, holder frame."""
        return self.grid.foot_h + self.wire_z

    @property
    def post_h(self) -> float:
        """Post from the floor to the comb's top edge."""
        return self.z_wire + self.comb.height - self.comb.y_centre - (self.grid.foot_h + self.grid.floor)

    @cached_property
    def _footprint(self) -> tuple[Sketch, list[Cell]]:
        return self.grid.footprint(self.comb.thickness, self.comb.width)

    @property
    def footprint(self) -> Sketch:
        return self._footprint[0]

    @property
    def cells(self) -> list[Cell]:
        return self._footprint[1]

    def wire_ys(self) -> list[float]:
        """Wire positions across the stand (holder frame Y)."""
        return [x - self.comb.width / 2 for x in self.comb.centres()]

    def part(self) -> Part:
        c, h = self.comb, self.post_h
        # In the comb's own frame (profile XY, wires along Z), top edge at y = h.
        post = Pos(c.width / 2, h / 2) * extrude(Sketch() + Rectangle(c.width, h), c.thickness)
        post -= Pos(0, h - c.height) * c.slots()
        # Stand it up: profile y -> Z, wires (comb Z) -> holder X.
        stood = Rot(0, 0, 90) * Rot(90, 0, 0) * Pos(-c.width / 2, 0, -c.thickness / 2) * post
        return self.grid.base_in(self.footprint, self.cells) + Pos(0, 0, self.grid.foot_h + self.grid.floor) * stood
