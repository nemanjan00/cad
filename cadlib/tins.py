"""Hinged mint tins (Altoids size): outside shape, pockets and insert outlines.

A de facto size, not a standard: makers differ by about a millimetre, so
keep clearance and measure your own tin for a tight fit. ``SOURCES`` says
where each group of numbers comes from; after measuring with calipers,
change the value and its source.

Frame: centred on the base in XY, bottom at z=0, lid up, hinges at +Y,
finger ridge (opening side) at -Y.

    from cadlib.tins import MINTS
    tray = Box(...) - Pos(0, 0, 3) * MINTS.pocket(depth=15)  # tin drops in
    insert = extrude(MINTS.insert_outline(), amount=5)       # goes inside
    MINTS.closed()                                           # solid, for fit checks
    MINTS.base(), MINTS.lid(angle=110)                       # hollow, to show it open
"""

from dataclasses import dataclass

from build123d import (
    Axis,
    Cylinder,
    Part,
    Pos,
    RectangleRounded,
    Rot,
    Sketch,
    SlotOverall,
    extrude,
    fillet,
)

CLEARANCE = 0.5  # per side; covers the scan's precision (~0.3), not every maker's tin


@dataclass(frozen=True)
class Tin:
    # base, outside
    base_l: float
    base_w: float
    base_r: float  # corner radius, seen from above
    base_edge_r: float  # bottom edge
    # lid, closed, outside
    lid_l: float
    lid_w: float
    lid_r: float
    lid_edge_r: float  # top edge
    height: float  # table to the flat part of the lid
    emboss: float  # raised lettering on top of that
    # rolled rim along the lid's lower edge
    rim_l: float
    rim_w: float
    rim_z: tuple[float, float]
    # hinges, on the +Y side
    hinge_x: float  # centres at +-hinge_x
    hinge_w: float
    hinge_y: float  # centre line of the tin to the outside of the hinge
    hinge_z: tuple[float, float]
    # finger ridge pressed into the lid, on the -Y side
    ridge_l: float
    ridge_y: float
    ridge_z: tuple[float, float]
    # inside of the base
    inner_l: float
    inner_w: float
    sheet: float  # metal thickness
    base_h: float  # top of the base's wall, inside the closed lid

    @property
    def inner_r(self) -> float:
        """Corner radius inside: concentric with the base's corners."""
        return self.base_r - max(self.base_l - self.inner_l, self.base_w - self.inner_w) / 2

    @property
    def total_height(self) -> float:
        return self.height + self.emboss

    def base_outline(self, margin: float = 0) -> Sketch:
        return RectangleRounded(self.base_l + 2 * margin, self.base_w + 2 * margin, self.base_r + margin)

    def envelope_outline(self, margin: float = 0) -> Sketch:
        """Everything the closed tin reaches seen from above: rim, hinges, ridge."""
        y0, y1 = -max(self.ridge_y, self.rim_w / 2), max(self.hinge_y, self.rim_w / 2)
        r = self.base_r + (self.rim_l - self.base_l) / 2
        # Hinges and ridge only stick out along the straight sides, but a
        # plain rounded rectangle is simpler to print and to measure.
        return Pos(0, (y0 + y1) / 2) * RectangleRounded(self.rim_l + 2 * margin, y1 - y0 + 2 * margin, r + margin)

    def insert_outline(self, clearance: float = CLEARANCE) -> Sketch:
        """Outline of a part (tray, PCB, foam) that goes inside the base."""
        return RectangleRounded(self.inner_l - 2 * clearance, self.inner_w - 2 * clearance, self.inner_r - clearance)

    def closed(self) -> Part:
        """The closed tin as a solid, outside shape only, without lettering:
        for fit checks and previews."""
        base = extrude(self.base_outline(), amount=self.rim_z[0])
        return fillet(base.edges().group_by(Axis.Z)[0], self.base_edge_r) + self._lid_solid()

    def _lid_solid(self) -> Part:
        z0, z1 = self.rim_z
        lid = Pos(0, 0, z0) * extrude(RectangleRounded(self.lid_l, self.lid_w, self.lid_r), amount=self.height - z0)
        lid = fillet(lid.edges().group_by(Axis.Z)[-1], self.lid_edge_r)
        rim_r = self.lid_r + (self.rim_l - self.lid_l) / 2
        lid += Pos(0, 0, z0) * extrude(RectangleRounded(self.rim_l, self.rim_w, rim_r), amount=z1 - z0)
        for x in (-self.hinge_x, self.hinge_x):
            lid += self._bar(x, self.hinge_w, self.hinge_y, self.hinge_z)
        return lid + Rot(0, 0, 180) * self._bar(0, self.ridge_l, self.ridge_y, self.ridge_z)

    def base(self) -> Part:
        """The base as a thin shell, its top edge rolled inward to the
        inside size. For looks: see SOURCES."""
        shell = extrude(self.base_outline(), amount=self.base_h)
        shell = fillet(shell.edges().group_by(Axis.Z)[0], self.base_edge_r)
        roll = 1.2  # height of the rolled edge
        inside = Pos(0, 0, self.sheet) * extrude(self.base_outline(-self.sheet), amount=self.base_h - roll - self.sheet)
        inside = fillet(inside.edges().group_by(Axis.Z)[0], self.base_edge_r - self.sheet)
        opening = Pos(0, 0, self.base_h - roll - 0.1) * extrude(self.insert_outline(0), amount=roll + 1)
        base = shell - inside - opening
        axis, r = self.hinge_axis.position, (self.hinge_z[1] - self.hinge_z[0]) / 2 + 0.1
        for x in (-self.hinge_x, self.hinge_x):  # slots the hinge barrels turn in
            base -= Pos(x, axis.Y, axis.Z) * Rot(0, 90, 0) * Cylinder(r, self.hinge_w + 0.2)
        return base

    def lid(self, angle: float = 0) -> Part:
        """The lid with the hinge barrels as a thin shell, swung open by
        ``angle`` degrees (0 = closed, in place on the base)."""
        s = self.sheet
        inside = extrude(RectangleRounded(self.lid_l - 2 * s, self.lid_w - 2 * s, self.lid_r - s), amount=self.height - s)
        lid = self._lid_solid() - inside
        return lid.rotate(self.hinge_axis, -angle)

    @property
    def hinge_axis(self) -> Axis:
        z0, z1 = self.hinge_z
        return Axis((0, self.hinge_y - (z1 - z0) / 2, (z0 + z1) / 2), (1, 0, 0))

    def _bar(self, x: float, length: float, y: float, z: tuple[float, float]) -> Part:
        """A half-round-nosed bar along X, its outside at +y, buried in the tin."""
        h, depth = z[1] - z[0], 6
        profile = Pos(x, y - depth / 2, (z[0] + z[1]) / 2) * Rot(0, 90, 0) * Rot(0, 0, 90) * SlotOverall(depth, h)
        return extrude(profile, amount=length / 2, both=True)

    def pocket(self, depth: float, clearance: float = CLEARANCE) -> Part:
        """Cutter for a holder the closed tin drops into from above: pocket
        floor at z=0, open top at z=depth. Follows the base and widens for
        the hinges and rim, if it is deep enough to reach them."""
        step = self.hinge_z[0] - clearance
        cutter = extrude(self.base_outline(clearance), amount=min(depth, step))
        if depth > step:
            cutter += Pos(0, 0, step) * extrude(self.envelope_outline(clearance), amount=depth - step)
        return cutter


# A common "MINTS" tin, scanned closed (2026-12).
MINTS = Tin(
    base_l=93.4, base_w=58.7, base_r=13.2, base_edge_r=1.5,
    lid_l=95.0, lid_w=60.0, lid_r=13.6, lid_edge_r=1.0,
    height=20.7, emboss=0.6,
    rim_l=97.4, rim_w=61.6, rim_z=(12.6, 14.2),
    hinge_x=21.5, hinge_w=12.0, hinge_y=31.2, hinge_z=(11.0, 14.0),
    ridge_l=63.0, ridge_y=31.1, ridge_z=(15.6, 18.4),
    inner_l=91.0, inner_w=56.8, sheet=0.3, base_h=16.0,
)

SOURCES = {
    # Creality Pika, calibrated
    "outside": "scan",
    # Adafruit's blank tin (product 97) lists 93.9 x 58.75 outside and
    # 91.5 x 56.9 inside; the same difference taken off the scanned base
    "inside": "derived from a listing",
    # only for how base() and lid() look; not seen in a scan of the closed tin
    "sheet, base_h": "assumed",
}
