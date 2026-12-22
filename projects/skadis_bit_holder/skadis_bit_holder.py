"""Holder for 64 precision bits (4 mm hex drive) on SKÅDIS.

Four stepped rows of 16, each row higher than the one in front and tilted
toward you, so every bit is visible and can be pinched out while the holder
hangs. Bits are held by crush ribs: three small ribs inside each hex pocket
deform as the bit goes in. The ribs, not the flats, set the fit, so it
stays snug across the range of bit sizes and printer error (checked).

Bits: ISO 1173 style C4 (4 mm across flats), 28 mm long; Wiha System 4,
Facom, iFixit-style precision bits
(https://wihatools.com/products/sys-4-hex-micro-bit-4-0mm-x-28mm,
https://wiha.com/int/en/tools/bits/wiha-micro-bit/1620/micro-bit-28-mm,
https://uk.rs-online.com/web/p/screwdriver-bits/1884027). ISO 1173's
tolerance table isn't public: ``BIT_AF`` is an ASSUMED range.

Modelled in the cadlib.skadis frame (back face on XY at z=0, +Y up, hooks
along -Z); printed upright, as hung (pockets 20° off vertical, no supports).
"""

import math
from functools import cached_property

from build123d import *

from cadlib.project import CheckFailed, Render
from cadlib.skadis import GluedHooks, IntegratedHooks, SkadisProject, slot_positions

# --- Bits ------------------------------------------------------------------
BIT_AF = (3.94, 4.00)  # across flats, min..max. Nominal 4.00 (ISO 1173 C4); min ASSUMED
BIT_L = 28.0

# --- Layout ----------------------------------------------------------------
ROWS, COLS = 4, 16
COL_PITCH = 9.0  # along the board
ROW_PITCH = 12.0  # front to back
STEP_H = 10.0  # each row this much higher than the one in front
TILT = 20.0  # degrees: pockets lean toward you
BASE_H = 15.0  # front row: tread height at the pocket centre
SIDE = 3.0  # beyond the outer pockets
BACK_PAD = 4.0  # solid strip behind the back row: its pockets lean back into it

# --- Pockets (crush ribs) ----------------------------------------------------
POCKET_DEPTH = 11.0  # along the bit; the rest sticks out to grab
POCKET_AF = 4.30  # hex pocket across flats: clears the largest bit, ribs grip
RIB_H = 0.55  # how far each rib stands into the pocket
RIB_R = 0.6  # rib radius (half-round column along the pocket)
LEAD_IN = 0.6  # chamfer at the pocket mouth
# How far a printed hole's size may be off, either way (on the diameter).
# UNCALIBRATED assumption; the design must grip across all of it.
PRINT_ERR = 0.15
GRIP = (0.02, 0.8 * RIB_H)  # rib interference must stay in this range (mm)
WALL_MIN = 1.2  # plastic around and below every pocket
GRIP_MIN = 15.0  # exposed bit length to pinch
COL_GAP_MIN = 4.0  # between neighbouring bits (fingertips)
ROW_GAP_MIN = 6.0

# IntegratedHooks(): one print, supports under the hook tails.
# GluedHooks(): no supports (the holder is solid, the sockets sit inside it).
MOUNT = IntegratedHooks()
HOOK_COLS = 3
HOOK_Y = 28.0  # slot centre of the hook row; low enough that glue-in sockets would stay inside

# --- Derived ---------------------------------------------------------------
T = math.radians(TILT)
N = Vector(0, math.cos(T), math.sin(T))  # pocket axis, out of the tread
WIDTH = COLS * COL_PITCH + 2 * SIDE
DEPTH = ROWS * ROW_PITCH + BACK_PAD
HEX_R = POCKET_AF / math.sqrt(3)  # pocket circumradius
DROP = ROW_PITCH / 2 * math.tan(T)  # tread rise from its centre to its back edge


def tread(r: int) -> tuple[float, float]:
    """(z, y) of row r's tread centre; row 0 is the front (lowest) row."""
    return BACK_PAD + (ROWS - 1 - r + 0.5) * ROW_PITCH, BASE_H + r * STEP_H


def pocket_planes() -> list[Plane]:
    """One plane per pocket: origin on the tread, z along the pocket axis (out)."""
    planes = []
    for r in range(ROWS):
        z, y = tread(r)
        for c in range(COLS):
            x = (c - (COLS - 1) / 2) * COL_PITCH
            planes.append(Plane(origin=(x, y, z), x_dir=(1, 0, 0), z_dir=N))
    return planes


def hex_prism(af: float, length: float, start: float = 0.0) -> Part:
    """Hex prism along local Z from ``start`` to ``start + length``."""
    with BuildPart() as p:
        with BuildSketch(Plane.XY.offset(start)):
            RegularPolygon(af / 2, 6, major_radius=False)
        extrude(amount=length)
    return p.part


def pocket_cutter() -> Part:
    """Hex pocket with three crush ribs (on alternate flats) and a lead-in,
    mouth at the origin, going down -Z."""
    rib_d = POCKET_AF / 2 + RIB_R - RIB_H  # rib centre from the axis
    with BuildPart() as p:
        with BuildSketch():
            RegularPolygon(POCKET_AF / 2, 6, major_radius=False)
            with PolarLocations(rib_d, 3, start_angle=30):  # flat normals at 30, 150, 270
                Circle(RIB_R, mode=Mode.SUBTRACT)
        extrude(amount=-POCKET_DEPTH)
        Cone(HEX_R, HEX_R + LEAD_IN, LEAD_IN, align=(Align.CENTER, Align.CENTER, Align.MAX))
    return p.part


class SkadisBitHolder(SkadisProject):
    """SKÅDIS holder for 64 precision bits (4 mm hex)."""

    MOUNT = MOUNT

    @cached_property
    def hooks(self) -> list[Pos]:
        return [Pos(0, HOOK_Y, 0) * p for p in slot_positions(cols=HOOK_COLS)]

    @cached_property
    def stairs(self) -> Part:
        """The solid stepped block, before pockets and mount."""
        pts = [(0.0, 0.0), (DEPTH, 0.0)]  # (z, y): back bottom, front bottom
        for r in range(ROWS):  # front to back: each tread, front edge then back edge
            z, y = tread(r)
            pts += [(z + ROW_PITCH / 2, y - DROP), (z - ROW_PITCH / 2, y + DROP)]
        pts.append((0.0, pts[-1][1]))  # back strip, level with the last tread's back edge
        with BuildPart() as s:
            # Plane.YZ: local x = Y, local y = Z; profile given as (z, y).
            with BuildSketch(Plane.YZ.offset(-WIDTH / 2)):
                Polygon(*[(y, z) for z, y in pts], align=None)
            extrude(amount=WIDTH)
        return s.part

    @cached_property
    def hung(self) -> Part:
        cutter = pocket_cutter()
        with BuildPart() as h:
            add(self.stairs)
            add([pl.location * cutter for pl in pocket_planes()], mode=Mode.SUBTRACT)
            self.MOUNT.add(self.hooks)
        return h.part

    @cached_property
    def bits(self) -> list[Part]:
        """Largest bits, seated (for previews and checks)."""
        bit = hex_prism(BIT_AF[1], BIT_L, start=-POCKET_DEPTH)
        return [pl.location * bit for pl in pocket_planes()]

    def build(self) -> Part:
        # Print as hung: Y (up on the board) becomes Z (up on the bed).
        part = Rot(90, 0, 0) * self.hung
        return part.moved(Pos(0, 0, -part.bounding_box().min.Z))

    # --- checks ------------------------------------------------------------

    def check(self) -> None:
        if STEP_H <= 2 * DROP:
            raise CheckFailed(f"STEP_H {STEP_H} too low for the tilt: treads would overlap")
        super().check()  # mounting on SKÅDIS
        problems = self.fit_problems() + self.geometry_problems()
        if problems:
            raise CheckFailed("; ".join(problems))

    def fit_problems(self) -> list[str]:
        """Crush-rib fit across bit sizes and printer error. Ribs push the
        bit against the opposite (rib-free) flat: interference = bit AF -
        (pocket AF - rib height), pocket AF off by +-PRINT_ERR."""
        out = []
        loosest = BIT_AF[0] - (POCKET_AF + PRINT_ERR - RIB_H)
        tightest = BIT_AF[1] - (POCKET_AF - PRINT_ERR - RIB_H)
        flats = POCKET_AF - PRINT_ERR - BIT_AF[1]
        print(f"crush ribs: interference {loosest:.2f}..{tightest:.2f} mm "
              f"(allowed {GRIP[0]:.2f}..{GRIP[1]:.2f}), flats clear by {flats:.2f}")
        if loosest < GRIP[0]:
            out.append(f"smallest bit in an oversize pocket grips by only {loosest:.2f} mm: it falls out")
        if tightest > GRIP[1]:
            out.append(f"largest bit in an undersize pocket crushes ribs by {tightest:.2f} mm "
                       f"(> {GRIP[1]:.2f}): too hard to insert")
        if flats <= 0:
            out.append(f"largest bit touches the pocket flats in an undersize pocket ({flats:.2f})")
        return out

    def geometry_problems(self) -> list[str]:
        out = []
        tol = 1e-3
        # Every pocket has WALL_MIN of plastic around and below it.
        shell = hex_prism(POCKET_AF + 2 * WALL_MIN, POCKET_DEPTH + WALL_MIN, start=-POCKET_DEPTH - WALL_MIN)
        shells = Compound([pl.location * shell for pl in pocket_planes()])
        if (shells - self.stairs).volume > tol:
            out.append(f"a pocket has less than {WALL_MIN} mm of wall or floor")
        # Exposed bits clear the holder (rows behind) and each other.
        exposed = hex_prism(BIT_AF[1], BIT_L - POCKET_DEPTH - 0.01, start=0.01)
        bits = [pl.location * exposed for pl in pocket_planes()]
        if (Compound(bits) & self.hung).volume > tol:
            out.append("a bit hits the holder outside its pocket")
        col_gap = bits[0].distance_to(bits[1])
        row_gap = bits[0].distance_to(bits[COLS])
        grip = BIT_L - POCKET_DEPTH
        print(f"bits: {ROWS * COLS}, {grip:.0f} mm to pinch, gaps {col_gap:.1f} mm "
              f"side to side, {row_gap:.1f} mm row to row")
        if grip < GRIP_MIN:
            out.append(f"only {grip:.1f} mm of bit to pinch (need {GRIP_MIN})")
        if col_gap < COL_GAP_MIN:
            out.append(f"bits {col_gap:.1f} mm apart side to side (need {COL_GAP_MIN})")
        if row_gap < ROW_GAP_MIN:
            out.append(f"bits {row_gap:.1f} mm apart row to row (need {ROW_GAP_MIN})")
        return out

    # --- previews ----------------------------------------------------------

    def preview(self):
        return super().preview() + [("bits", Compound(self.bits), 0.9)]

    def renders(self) -> list[Render]:
        parts = [p for _, p in self.parts]
        return [
            Render("render.svg", [*parts, *self.bits, self.board], direction=(1.0, 0.8, 1.6), up=(0, 1, 0)),
            Render("render_side.svg", [*parts, *self.bits], direction=(1, 0, 0), up=(0, 1, 0)),
        ]


if __name__ == "__main__":
    SkadisBitHolder.main()
