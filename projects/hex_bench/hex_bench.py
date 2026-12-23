"""Hex-grid bench for hardware hacking: a thin panel of hex sockets and
device holders that drop into it (cadlib.hexbench).

Brainstorm stage: the panel, a fit coupon and one example holder, for a
SEGGER J-Link (BASE/EDU housing), and a jumper-comb stand. Holders sit in
6 orientations (60° steps) at any cell. The demo layout: the Saleae Logic
Pro 8 case (projects/saleae_pro8_case) wired to a dummy target board
through a comb stand, and two J-Links at different angles.
"""

import importlib.util
from functools import cached_property
from pathlib import Path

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

# Demo only (not exported): the Saleae case, wired to a dummy target board
# through a comb stand, 8 jumpers.
DUMMY_TARGET = Device("target (dummy)", (50.0, 35.0, 10.0), open_side="+y")


def saleae_case():
    """The Saleae Logic Pro 8 case project, loaded from its own directory."""
    path = Path(__file__).resolve().parents[1] / "saleae_pro8_case" / "saleae_pro8_case.py"
    spec = importlib.util.spec_from_file_location("saleae_pro8_case", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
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
    def saleae_module(self):
        return saleae_case()

    @cached_property
    def saleae(self):
        return self.saleae_module.SaleaePro8Case()

    @cached_property
    def demo_stand(self) -> CombStand:
        """Wires along Y: in line with the Saleae's probe face, whatever its turn."""
        return CombStand(GRID, COMB, WIRE_Z, along_y=True)

    @cached_property
    def target(self) -> DeviceHolder:
        return DeviceHolder(GRID, DUMMY_TARGET)

    # The Saleae, the comb stand and the target in a line along the Saleae's
    # probe direction, all turned 60° (cell steps of (2, -1), 34.6 mm): found by
    # searching the joined panels for a free line.
    SALEAE_AT, TURN, STAND_STEPS, TARGET_STEPS = (-1, 7), 1, 2, 3

    def along(self, steps: int):
        dq, dr = 2, -1  # (1, -2), the probe direction at turn 0, turned once
        return self.SALEAE_AT[0] + steps * dq, self.SALEAE_AT[1] + steps * dr

    @cached_property
    def layout(self) -> Layout:
        # Two panels side by side (the second starts at cell (10, 0)); J-Links at
        # 120° (across the seam) and 0°.
        t = self.TURN
        return Layout(GRID, 2 * PANEL[0], PANEL[1], [
            (self.saleae, self.SALEAE_AT, t), (self.demo_stand, self.along(self.STAND_STEPS), t),
            (self.target, self.along(self.TARGET_STEPS), t),
            (self.jlink, (10, 3), 2), (self.jlink, (15, 4), 0),
        ])

    @cached_property
    def panels(self) -> list[Part]:
        right, _ = GRID.panel_shift(*PANEL)
        return [self.part, Pos(*GRID.centre(right)) * self.part]

    @cached_property
    def wires(self) -> list[Part]:
        """Jumpers from the Saleae's probe header, up into the comb, down into
        the target. Built in the Saleae's frame (everything in the line shares
        its turn, so the stand and target sit on its -Y axis), then placed."""
        m, step = self.saleae_module, 2 * GRID.pitch * 3 ** 0.5 / 2
        y_probe = m.DEV_Y0 - m.CENTRE[1]  # the device's probe face
        z_probe = GRID.foot_h + m.CASE_FLOOR + m.DEV_H - m.PROBE_TOP_OFF - m.PROBE_H / 2
        y_stand = -self.STAND_STEPS * step
        y_target = -self.TARGET_STEPS * step + DUMMY_TARGET.size[1] / 2  # its open side
        z_target = self.target.z_floor + DUMMY_TARGET.size[2] / 2
        zw, span = self.demo_stand.z_wire, COMB.thickness / 2 + 4
        frame = GRID.location(self.SALEAE_AT, self.TURN)
        out = []
        for x in self.demo_stand.wire_ys():
            pts = [Vector(x, y_probe, z_probe), Vector(x, y_stand + span, zw), Vector(x, y_stand - span, zw),
                   Vector(x, y_target, z_target)]
            segs = [Solid.make_cylinder(WIRE_D / 2, (q - p).length, Plane(origin=p, z_dir=q - p))
                    for p, q in zip(pts, pts[1:])]
            joints = [Pos(p) * Sphere(WIRE_D / 2) for p in pts[1:-1]]
            out.append(frame * (Part() + segs + joints))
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
        stand = GRID.place(self.demo_stand.part(), *self.layout.items[1][1:])
        for w in self.wires:
            if (c := w & stand) is not None and c.volume > 1e-3:
                problems.append("demo jumpers don't pass through the comb's pockets")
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

        def hits(a: Part, b: Part) -> bool:
            c = a & b
            return c is not None and c.volume > 1e-3

        # A two-cell holder held by one clip, on webs at 0°, 60° and 120° of the coupon.
        for pair in (((0, 0), (1, 0)), ((1, 0), (1, 1)), ((1, 0), (0, 1))):
            held, clip = GRID.place(GRID.base(list(pair)), (0, 0)), GRID.web(*pair) * GRID.clip()
            if hits(clip, self.coupon) or hits(clip, held) or hits(held, self.coupon):
                out.append(f"U-clip on the web {pair} doesn't fit the panel and holder")
            if not hits(Pos(0, 0, -0.3) * clip, held):
                out.append(f"U-clip on the web {pair} pulls out of the holder")
            if not hits(Pos(0, 0, 0.3) * held, clip):
                out.append(f"holder held by a U-clip on the web {pair} still lifts off")
        # Clips next to the panel's edges must stay clear of the neighbours' tabs.
        right, up = GRID.panel_shift(3, 2)
        neighbours = [Pos(*GRID.centre((sx * d[0], sx * d[1]))) * self.coupon for d in (right, up) for sx in (-1, 1)]
        for pair in GRID.webs(GRID.rows_cells(3, 2)):
            clip = GRID.web(*pair) * GRID.clip()
            if any(hits(clip, n) for n in neighbours):
                out.append(f"U-clip on the web {pair} hits the next panel's tab")
        return out

    @cached_property
    def clip_section(self) -> list[Part]:
        """Coupon with a two-cell holder held by a clip, cut through the clip's plane."""
        pair = ((0, 0), (1, 0))
        web = GRID.web(*pair)
        shapes = [self.coupon, GRID.place(GRID.base(list(pair)), (0, 0)), web * GRID.clip()]
        half = web * Pos(0, 15, 0) * Box(40, 30, 20, align=(Align.CENTER, Align.CENTER, Align.MIN))
        return [web.inverse() * (s & half) for s in shapes]

    @cached_property
    def scene(self) -> tuple[list[Part], list[Part]]:
        sal = self.saleae
        parts = {id(self.jlink): self.jlink_part, id(sal): sal.bottom}
        cache = {}
        placed = []
        for h, c, t in self.layout.items:
            part = parts.get(id(h)) or cache.setdefault(id(h), h.part())
            placed.append(GRID.place(part, c, t))
        at = self.layout.items[0]
        placed.append(GRID.place(sal.to_holder(sal.top), *at[1:]))
        devices = [GRID.location(c, t) * h.device_at() for h, c, t in self.layout.items
                   if isinstance(h, DeviceHolder)]
        devices += [GRID.place(sal.to_holder(x), *at[1:]) for x in (sal.device, sal.plug(), sal.relief)]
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
            Render("render_clip.svg", self.clip_section, direction=(0.15, -1, 0.12), width_px=640),
            Render("render_clip_part.svg", GRID.clip(), direction=(0.6, -1, 0.5), width_px=320),
            Render("render_underside.svg", self.coupon, direction=(0.5, -0.7, -1.2), width_px=480),
            Render("render_stand.svg", self.stand.part(), direction=(1.2, -1.0, 0.9)),
            Render("render_holder.svg", self.jlink_part, direction=(1.0, -1.4, 1.0)),
            Render("render_bottom.svg", self.jlink_part, direction=(0.8, -1.0, -1.4)),
        ]


if __name__ == "__main__":
    HexBenchProject.main()
