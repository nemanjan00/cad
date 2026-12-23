"""Hex-grid bench for hardware hacking: a thin panel of hex sockets and
device holders that drop into it (cadlib.hexbench).

Brainstorm stage: the panel, a fit coupon and one example holder, for a
SEGGER J-Link (BASE/EDU housing). Holders sit in 6 orientations (60°
steps) at any cell; the example layout shows two J-Links at different
angles on one panel.
"""

from functools import cached_property

from build123d import *

from cadlib.hexbench import Device, DeviceHolder, HexGrid, Layout
from cadlib.project import CheckFailed, Project, Render

GRID = HexGrid()
PANEL = (10, 10)  # cols x rows of sockets: 210 x 186 mm

# J-Link BASE/EDU: 100 x 53 x 27 mm (SEGGER's datasheet size; check with calipers).
# 20-pin JTAG out of the open end (-y), USB out of the far end (+y): a slot in that wall.
JLINK = Device("jlink", (53.0, 100.0, 27.0), open_side="-y",
               cutouts=(("+y", 0.0, 18.0, 3.0),))  # side, offset, width, height above floor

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
    def layout(self) -> Layout:
        return Layout(GRID, *PANEL, [(self.jlink, (0, 3), 0), (self.jlink, (5, 3), 1)])

    def build(self) -> Part:
        return GRID.panel(*PANEL)

    @cached_property
    def coupon(self) -> Part:
        return GRID.panel(3, 2)

    def plug(self, clearance: float, dots: int) -> Part:
        g = HexGrid(**{**GRID.__dict__, "clearance": clearance})
        part = g.base([(0, 0)])
        top = g.foot_h + g.floor
        for i in range(dots):
            part -= Pos((i - (dots - 1) / 2) * 3.0, 0, top) * Cylinder(0.8, 1.2)
        return part

    def extra_parts(self):
        plugs = [(f"plug_{int(c * 100):02d}", self.plug(c, i + 1), 1) for i, c in enumerate(COUPON_CLEARANCES)]
        return [("jlink", self.jlink_part, 1), ("coupon", self.coupon, 1), *plugs]

    def check(self) -> None:
        problems = self.jlink.problems(self.jlink_part) + self.layout.problems()
        # Holder on the panel: feet clear of the sockets, slab resting on the ridges.
        placed = GRID.place(self.jlink_part, (0, 3))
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
        print(f"panel {w:.1f} x {h:.1f} x {GRID.depth} mm, {len(GRID.rows_cells(*PANEL))} sockets; "
              f"jlink holder {self.jlink.outer[0]:.1f} x {self.jlink.outer[1]:.1f} x {self.jlink.z_top:.1f} mm "
              f"on {len(self.jlink.cells)} cells")

    @cached_property
    def scene(self) -> tuple[list[Part], list[Part]]:
        placed = [GRID.place(h.part() if h is not self.jlink else self.jlink_part, c, t)
                  for h, c, t in self.layout.items]
        devices = [GRID.location(c, t) * h.device_at() for h, c, t in self.layout.items]
        return placed, devices

    def preview(self):
        placed, devices = self.scene
        return ([("panel", self.part, 1.0)] + [(f"holder {i}", p, 1.0) for i, p in enumerate(placed)]
                + [(f"jlink {i}", d, 0.3) for i, d in enumerate(devices)])

    def renders(self) -> list[Render]:
        placed, devices = self.scene
        return [
            Render("render.svg", [self.part, *placed, *devices], direction=(1.0, -1.4, 1.2), width_px=600),
            Render("render_holder.svg", self.jlink_part, direction=(1.0, -1.4, 1.0)),
            Render("render_bottom.svg", self.jlink_part, direction=(0.8, -1.0, -1.4)),
        ]


if __name__ == "__main__":
    HexBenchProject.main()
