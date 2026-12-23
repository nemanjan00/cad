"""Hex-grid bench for hardware hacking: a thin panel of hex sockets and
device holders that drop into it (cadlib.hexbench).

Brainstorm stage: the panel, a fit coupon and one example holder, for a
SEGGER J-Link (BASE/EDU housing), and a jumper-comb stand. Holders sit in
6 orientations (60° steps) at any cell. The demo layout: two J-Links at
different angles, and dummy boxes (a logic analyzer and a target board)
wired through the comb stand.
"""

from functools import cached_property

from build123d import *

from cadlib.hexbench import CombStand, Device, DeviceHolder, HexGrid, Layout
from cadlib.jumper_comb import JumperComb
from cadlib.project import CheckFailed, Project, Render

GRID = HexGrid()
PANEL = (10, 10)  # cols x rows of sockets (rows even, so panels stack); the demo joins two side by side

# J-Link BASE/EDU: 100 x 53 x 27 mm (SEGGER's datasheet size; check with calipers).
# 20-pin JTAG out of the open end (-y), USB out of the far end (+y): a slot in that wall.
JLINK = Device("jlink", (53.0, 100.0, 27.0), open_side="-y",
               cutouts=(("+y", 0.0, 18.0, 3.0),))  # side, offset, width, height above floor

# Demo only (not exported): dummy boxes, a logic analyzer wired to a target
# board through a comb stand, 8 jumpers.
DUMMY_ANALYZER = Device("analyzer (dummy)", (55.0, 32.0, 16.0), open_side="+x")
DUMMY_TARGET = Device("target (dummy)", (50.0, 35.0, 10.0), open_side="-x")
COMB = JumperComb(n=8)
WIRE_Z = 20.0  # comb wire height above the panel
WIRE_D = 1.6

MAX_CLIP_STRAIN = 0.025  # PETG, flexed only when a clip goes in or out (diffuser_clip allows the same)

COUPON_CLEARANCES = (0.10, 0.15, 0.20, 0.25)  # per side; one 1-cell plug each, marked with that many dots




class HexBenchProject(Project):
    """Hex-grid bench panel, J-Link holder and fit coupon."""

    @cached_property
    def jlink(self) -> DeviceHolder:
        return DeviceHolder(GRID, JLINK)

    @cached_property
    def jlink_part(self) -> Part:
        return self.jlink.part()

    @cached_property
    def stand(self) -> CombStand:
        return CombStand(GRID, COMB, WIRE_Z)

    @cached_property
    def stand_part(self) -> Part:
        return self.stand.part()

    @cached_property
    def analyzer(self) -> DeviceHolder:
        return DeviceHolder(GRID, DUMMY_ANALYZER)

    @cached_property
    def target(self) -> DeviceHolder:
        return DeviceHolder(GRID, DUMMY_TARGET)

    @cached_property
    def layout(self) -> Layout:
        # Two panels side by side (the second starts at cell (10, 0)); positions
        # found by searching for free spots: analyzer -> two comb stands ->
        # target in one row, J-Links at 0°, 120° (across the seam) and a
        # second target at 60°.
        return Layout(GRID, 2 * PANEL[0], PANEL[1], [
            (self.analyzer, (-1, 6), 0), (self.stand, (2, 6), 0), (self.stand, (4, 6), 0),
            (self.target, (6, 6), 0),
            (self.jlink, (10, 3), 2), (self.jlink, (15, 4), 0), (self.target, (3, 2), 1),
        ])

    @cached_property
    def panels(self) -> list[Part]:
        right, _ = GRID.panel_shift(*PANEL)
        return [self.part, Pos(*GRID.centre(right)) * self.part]

    @cached_property
    def wires(self) -> list[Part]:
        """Jumpers from the analyzer's open end, up into the comb, down to the target."""
        a, st, st2, t = (GRID.location(c, n) for _, c, n in self.layout.items[:4])
        ax = a.position.X + DUMMY_ANALYZER.size[0] / 2
        tx = t.position.X - DUMMY_TARGET.size[0] / 2
        sx, sx2 = st.position.X, st2.position.X
        za = a.position.Z + self.analyzer.z_floor + DUMMY_ANALYZER.size[2] / 2
        zt = t.position.Z + self.target.z_floor + DUMMY_TARGET.size[2] / 2
        zw = st.position.Z + self.stand.z_wire
        span = COMB.thickness / 2 + 4
        out = []
        for dy in self.stand.wire_ys():
            y = st.position.Y + dy
            pts = [Vector(ax, y, za), Vector(sx - span, y, zw), Vector(sx2 + span, y, zw), Vector(tx, y, zt)]
            segs = [Solid.make_cylinder(WIRE_D / 2, (q - p).length, Plane(origin=p, z_dir=q - p))
                    for p, q in zip(pts, pts[1:])]
            joints = [Pos(p) * Sphere(WIRE_D / 2) for p in pts[1:-1]]
            out.append(Part() + segs + joints)
        return out

    def build(self) -> Part:
        return GRID.panel(*PANEL)

    @cached_property
    def coupon(self) -> Part:
        return GRID.panel(3, 2)  # print two: tests the joint as well

    def plug(self, clearance: float, dots: int) -> Part:
        g = HexGrid(**{**GRID.__dict__, "clearance": clearance})
        part = g.base([(0, 0)])
        top = g.foot_h + g.floor
        for i in range(dots):
            part -= Pos((i - (dots - 1) / 2) * 3.0, 0, top) * Cylinder(0.8, 1.2)
        return part

    def extra_parts(self):
        plugs = [(f"plug_{int(c * 100):02d}", self.plug(c, i + 1), 1) for i, c in enumerate(COUPON_CLEARANCES)]
        return [("jlink", self.jlink_part, 1), (self.stand.name, self.stand_part, 1), ("coupon", self.coupon, 2), *plugs,
                ("uclip", GRID.clip_print(), 6)]

    def check(self) -> None:
        problems = self.jlink.problems(self.jlink_part) + self.layout.problems() + COMB.problems()
        stands = [GRID.place(self.stand_part, *item[1:]) for item in self.layout.items[1:3]]
        for w in self.wires:
            if any((c := w & st) is not None and c.volume > 1e-3 for st in stands):
                problems.append("demo jumpers don't pass through the combs' pockets")
                break
        problems += self.clip_problems()
        # Panels: next to each other without overlap, and the dovetails hold when pulled apart.
        for d in GRID.panel_shift(*PANEL):
            x, y = GRID.centre(d)
            n = (x * x + y * y) ** 0.5
            if (c := self.part & Pos(x, y) * self.part) is not None and c.volume > 1e-3:
                problems.append(f"panels overlap when joined at {d}")
            if (c := self.part & Pos(x * (1 + 0.5 / n), y * (1 + 0.5 / n)) * self.part) is None or c.volume < 1e-3:
                problems.append(f"panels joined at {d} come apart: the dovetails don't hold")
        # Holder on the panel: feet clear of the sockets, slab resting on the ridges.
        placed = GRID.place(self.jlink_part, (2, 4))
        common = placed & self.part
        if common is not None and common.volume > 1e-3:
            problems.append(f"jlink holder overlaps the panel by {common.volume:.2f} mm³")
        lower = Pos(0, 0, -0.05) * placed & self.part
        if lower is None or lower.volume < 1e-3:
            problems.append("jlink holder doesn't rest on the ridges")
        shifted = Pos(GRID.clearance + 0.3, 0, 0) * placed & self.part
        if shifted is None or shifted.volume < 1e-3:
            problems.append("jlink holder can slide sideways on the panel")
        if problems:
            raise CheckFailed("; ".join(problems))
        w, h = GRID.panel_size(*PANEL)
        print(f"panel {w:.1f} x {h:.1f} x {GRID.top:.1f} mm, {len(GRID.rows_cells(*PANEL))} sockets; "
              f"jlink holder {self.jlink.outer[0]:.1f} x {self.jlink.outer[1]:.1f} x {self.jlink.z_top:.1f} mm "
              f"on {len(self.jlink.cells)} cells; U-clip strain {GRID.clip_strain():.1%}")

    def clip_problems(self) -> list[str]:
        out = []
        if (e := GRID.clip_strain()) > MAX_CLIP_STRAIN:
            out.append(f"U-clip prongs strain {e:.1%} snapping in (max {MAX_CLIP_STRAIN:.1%})")
        plug, clip = self.plug(GRID.clearance, 1), GRID.clip()

        def hits(a: Part, b: Part) -> bool:
            c = a & b
            return c is not None and c.volume > 1e-3

        for t in range(3):  # 0°, 60°, 120° (the rest are the same clip turned over)
            held, c = GRID.place(plug, (1, 1), t), Pos(*GRID.centre((1, 1))) * Rot(0, 0, 60 * t) * clip
            if hits(c, self.coupon) or hits(c, held):
                out.append(f"U-clip at {60 * t}° doesn't fit the socket and foot")
            if not hits(Pos(0, 0, -0.3) * c, held):
                out.append(f"U-clip at {60 * t}° pulls out of the foot")
            if not hits(Pos(0, 0, 0.3) * held, c):
                out.append(f"holder held by a U-clip at {60 * t}° still lifts off")
        # Edge sockets: the clip's bar must stay clear of the next panel's tabs in their slots.
        right, up = GRID.panel_shift(*PANEL)
        cols, rows = PANEL
        left_col = [(-(r // 2), r) for r in range(rows)]
        bottom_row = [(c, 0) for c in range(cols)]
        for shift, cells in ((right, left_col), (up, bottom_row)):
            other = Pos(*GRID.centre((-shift[0], -shift[1]))) * self.part
            for cell in cells:
                for t in range(3):
                    if hits(Pos(*GRID.centre(cell)) * Rot(0, 0, 60 * t) * clip, other):
                        out.append(f"U-clip at edge cell {cell}, {60 * t}° hits the next panel's tab")
        return out

    @cached_property
    def clip_section(self) -> list[Part]:
        """Coupon socket with a plug held by a clip, cut through the clip's plane."""
        cell = (1, 1)
        x, y = GRID.centre(cell)
        half = Pos(x, y + 15, 0) * Box(40, 30, 20, align=(Align.CENTER, Align.CENTER, Align.MIN))
        shapes = [self.coupon, GRID.place(self.plug(GRID.clearance, 1), cell), Pos(x, y) * GRID.clip()]
        return [Pos(-x, -y) * (s & half) for s in shapes]

    @cached_property
    def scene(self) -> tuple[list[Part], list[Part]]:
        parts = {id(self.jlink): self.jlink_part, id(self.stand): self.stand_part}
        cache = {}
        placed = []
        for h, c, t in self.layout.items:
            part = parts.get(id(h)) or cache.setdefault(id(h), h.part())
            placed.append(GRID.place(part, c, t))
        devices = [GRID.location(c, t) * h.device_at() for h, c, t in self.layout.items
                   if isinstance(h, DeviceHolder)]
        return placed, devices + self.wires

    def preview(self):
        placed, devices = self.scene
        return ([(f"panel {i}", p, 1.0) for i, p in enumerate(self.panels)] + [(f"holder {i}", p, 1.0) for i, p in enumerate(placed)]
                + [(f"device {i}", d, 0.4) for i, d in enumerate(devices)])

    def renders(self) -> list[Render]:
        placed, devices = self.scene
        return [
            Render("render.svg", [*self.panels, *placed, *devices], direction=(0.6, -1.4, 1.3), width_px=800),
            Render("render_top.svg", [*self.panels, *placed], direction=(0, 0, 1), up=(0, 1, 0), width_px=800),
            Render("render_joint.svg", self.part, direction=(1.0, -0.6, 1.4)),
            Render("render_clip.svg", self.clip_section, direction=(0.25, -1, 0.2), width_px=640),
            Render("render_clip_part.svg", GRID.clip(), direction=(0.6, -1, 0.5), width_px=320),
            Render("render_underside.svg", self.coupon, direction=(0.5, -0.7, -1.2), width_px=480),
            Render("render_stand.svg", self.stand.part(), direction=(1.2, -1.0, 0.9)),
            Render("render_holder.svg", self.jlink_part, direction=(1.0, -1.4, 1.0)),
            Render("render_bottom.svg", self.jlink_part, direction=(0.8, -1.0, -1.4)),
        ]


if __name__ == "__main__":
    HexBenchProject.main()
