"""Hex-grid bench: a thin panel of hex sockets and holders that drop into it.

Like Gridfinity, but on a hex lattice: holders don't clip in, their hex feet
just sit in the panel's sockets so they can't slide or turn. A hex lattice
maps onto itself every 60°, so any holder fits in 6 orientations, whatever
its size, and can sit at any cell.

Cells are on axial coordinates (q, r): centre = q * a + r * b with
a = (PITCH, 0) and b = (PITCH / 2, PITCH * sqrt(3) / 2). Cells are
pointy-topped hexagons, PITCH across flats, so neighbours share a flat.

Panel (z = 0 .. DEPTH): sockets through the panel with 45° walls, a flat
RIDGE on top of the webs. Holder: hex feet with 45° sides under a floor
slab; the slab rests on the ridges, the feet hang clear of the desk. Both
print as modelled, with no supports (the feet's 45° sides face down).

    grid = HexGrid()
    grid.panel(cols=11, rows=11)
    holder = DeviceHolder(grid, Device("analyzer", (60, 40, 18)))
    holder.part()                      # in print orientation
    grid.place(holder.part(), (3, 2), turns=1)   # on the panel, 60° turned
"""

import math
from dataclasses import dataclass, field
from functools import cached_property

from build123d import (Align, Box, Kind, Location, Part, Plane,
                       Pos, Rectangle, RectangleRounded, RegularPolygon, Rot, Sketch, extrude, loft, offset)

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
    depth: float = 3.0  # panel thickness = socket depth
    ridge: float = 0.8  # flat on top of the webs: what holders rest on
    clearance: float = 0.15  # per side, foot to socket (uncalibrated: print the coupon)
    foot_lift: float = 0.4  # feet end this far above the desk: holders rest on the ridges only
    floor: float = 2.0  # holder slab above the feet
    rim: float = 4.0  # solid border around the panel's sockets
    corner_r: float = 4.0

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
        return Pos(x, y, self.depth - self.foot_h) * Rot(0, 0, 60 * turns)

    def place(self, part: Part, cell: Cell, turns: int = 0) -> Part:
        return self.location(cell, turns) * part

    # --- sizes -------------------------------------------------------------

    @property
    def socket_top(self) -> float:
        return self.pitch - self.ridge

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

    def panel_size(self, cols: int, rows: int) -> tuple[float, float]:
        w = (cols + 0.5) * self.pitch - self.ridge + 2 * self.rim
        h = ((rows - 1) * SQRT3 / 2 * self.pitch + 2 / SQRT3 * self.socket_top) + 2 * self.rim
        return w, h

    def panel(self, cols: int, rows: int, cells: list[Cell] | None = None) -> Part:
        """Panel of cols x rows sockets, origin at cell (0, 0)'s centre."""
        cells = self.rows_cells(cols, rows) if cells is None else cells
        w, h = self.panel_size(cols, rows)
        x0 = -self.socket_top / 2 - self.rim
        y0 = -self.socket_top / SQRT3 - self.rim
        slab = Pos(x0 + w / 2, y0 + h / 2) * extrude(Sketch() + RectangleRounded(w, h, self.corner_r), self.depth)
        top = Sketch() + [Pos(*self.centre(c)) * hexagon(self.socket_top) for c in cells]
        sockets = extrude(Plane.XY.offset(self.depth) * top, amount=self.depth + 0.01, dir=(0, 0, -1), taper=45)
        return slab - sockets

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
        """Feet + floor slab over ``cells``: z = 0 (foot bottoms) .. foot_h + floor.
        The slab is the union of the cells shrunk by the clearance, so holders
        on neighbouring cells don't touch."""
        cell_sk = Sketch() + [Pos(*self.centre(c)) * hexagon(self.pitch) for c in cells]
        slab_sk = offset(cell_sk, amount=-self.clearance, kind=Kind.INTERSECTION)
        slab = Pos(0, 0, self.foot_h) * extrude(slab_sk, self.floor)
        feet_sk = Sketch() + [Pos(*self.centre(c)) * hexagon(self.foot_top) for c in cells]
        feet = extrude(Plane.XY.offset(self.foot_h) * feet_sk, amount=self.foot_h, dir=(0, 0, -1), taper=45)
        return slab + feet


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
    def cells(self) -> list[Cell]:
        grow = self.grid.clearance + 0.05  # the slab is shrunk by the clearance: still under the walls
        return self.grid.cells_under(Sketch() + Rectangle(self.outer[0] + 2 * grow, self.outer[1] + 2 * grow))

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
        return g.base(self.cells) + body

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
    """Holders on a panel: (holder, cell, turns)."""

    grid: HexGrid
    cols: int
    rows: int
    items: list[tuple[DeviceHolder, Cell, int]] = field(default_factory=list)

    def problems(self) -> list[str]:
        panel = set(self.grid.rows_cells(self.cols, self.rows))
        taken: dict[Cell, str] = {}
        out = []
        for holder, at, turns in self.items:
            for c in holder.cells:
                q, r = turn_cell(c, turns)
                cell = (q + at[0], r + at[1])
                if cell not in panel:
                    out.append(f"{holder.device.name}: cell {cell} is off the panel")
                elif cell in taken:
                    out.append(f"{holder.device.name}: cell {cell} already taken by {taken[cell]}")
                else:
                    taken[cell] = holder.device.name
        return out
