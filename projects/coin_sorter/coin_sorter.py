"""Coin sorter: a stack of sieve trays, largest holes on top.

Pour mixed coins into the top tray and shake. Each tray's holes are halfway
between two coin sizes: the coin it keeps can't pass at any angle (its
diameter is its widest chord), the next smaller one falls through. With the
RSD steps of 2 mm that leaves 1 mm each way. The bottom tray is a solid cup
for the smallest coin. Lift the trays off one by one and tip each into its
trough of the coin tray.

Each tray is one revolved profile (floor, wall, and a collar on top that
the tray above sits in) plus the holes, printed floor down: the collar's
underside is a 45° chamfer, so nothing needs supports. The centre of each
floor is solid and carries the value the tray keeps.
"""

import math
from functools import cached_property

from build123d import *

from cadlib import fonts
from cadlib.coins import RSD, Coin
from cadlib.project import CheckFailed, Project, Render

# --- Coins -------------------------------------------------------------------
COINS = sorted(RSD, key=lambda c: c.dia)  # one tray per coin; smallest is the cup
PASS_MIN = 0.8  # a hole is at least this much wider than the coin that falls through
HOLD_MIN = 0.8  # ...and at least this much narrower than the coin it keeps
HOLE_EXTRA = 0.2  # printed holes come out small. UNCALIBRATED (fastener_test)

# --- Tray --------------------------------------------------------------------
ID = 130.0  # inside diameter
DEPTH_IN = 20.0  # floor to the top of the wall
FLOOR = 2.0  # sieve plate
WALL = 2.0
WEB_MIN = 2.0  # plastic between holes
EDGE = 1.0  # holes stay this far from the wall
LABEL_R = 7.5  # solid disc in the middle of the floor, carries the value
LABEL_H = 7.0
LABEL_DEPTH = 0.6

# --- Stacking ----------------------------------------------------------------
FIT = 0.4  # radial play of a floor in the collar of the tray below. UNCALIBRATED
COLLAR_W = 1.6  # collar thickness
COLLAR_H = 4.0  # how far the collar reaches up the tray above

# --- Derived -----------------------------------------------------------------
R_IN = ID / 2
R_OUT = R_IN + WALL  # also the floor radius, which sits in the collar above
R_COLLAR = R_OUT + FIT + COLLAR_W
TOP = FLOOR + DEPTH_IN  # wall top: where the next tray's floor sits


def hole_dia(i: int) -> float | None:
    """Hole diameter (as modelled) in the tray keeping COINS[i]; None for the cup."""
    if i == 0:
        return None
    return (COINS[i].dia + COINS[i - 1].dia) / 2 + HOLE_EXTRA


def hole_centres(h: float) -> list[tuple[float, float]]:
    """Holes in concentric rings, packed from the wall inward (a hex grid
    leaves a wide empty band at the wall: 6 holes instead of 14 for the
    20s), clear of the label disc in the middle."""
    pitch = h + WEB_MIN
    out = []
    r, ring = R_IN - EDGE - h / 2, 0
    while r - h / 2 >= LABEL_R - 1e-6:
        n = int(math.pi / math.asin(min(1.0, pitch / (2 * r))))  # chord >= pitch
        start = (ring % 2) * math.pi / n  # stagger alternate rings
        out += [(r * math.cos(start + 2 * math.pi * k / n), r * math.sin(start + 2 * math.pi * k / n))
                for k in range(n)]
        r -= pitch
        ring += 1
    return out


def tray(i: int) -> Part:
    """Tray keeping COINS[i], floor bottom on z=0."""
    c = COINS[i]
    chamfer = FIT + COLLAR_W  # 45° under the collar
    profile = [(0, 0), (R_OUT, 0), (R_OUT, TOP - chamfer), (R_COLLAR, TOP), (R_COLLAR, TOP + COLLAR_H),
               (R_OUT + FIT, TOP + COLLAR_H), (R_OUT + FIT, TOP), (R_IN, TOP), (R_IN, FLOOR), (0, FLOOR)]
    with BuildPart() as t:
        with BuildSketch(Plane.XZ):
            Polygon(*profile, align=None)
        revolve(axis=Axis.Z)
        h = hole_dia(i)
        if h is not None:
            with Locations(*hole_centres(h)):
                Cylinder(h / 2, 3 * FLOOR, mode=Mode.SUBTRACT)
        with BuildSketch(Plane.XY.offset(FLOOR)):
            Text(c.label, LABEL_H, font_path=fonts.path("Noto Sans"))
        extrude(amount=-LABEL_DEPTH, mode=Mode.SUBTRACT)
    return t.part


def coin_flat(c: Coin, x: float, y: float, z: float) -> Part:
    return Pos(x, y, z) * Cylinder(c.dia / 2, c.thick, align=(Align.CENTER, Align.CENTER, Align.MIN))


def name(i: int) -> str:
    return f"cup_{COINS[i].label}" if i == 0 else f"tray_{COINS[i].label}"


class CoinSorter(Project):
    """Stack of sieve trays sorting RSD coins by diameter."""

    @cached_property
    def trays(self) -> list[Part]:
        """Top (largest coin) first."""
        return [tray(i) for i in reversed(range(len(COINS)))]

    def build(self) -> Part:
        return self.trays[0]

    def extra_parts(self) -> list[tuple[str, Part, int]]:
        n = len(COINS)
        return [(name(n - 1 - k), t, 1) for k, t in enumerate(self.trays)][1:]

    def stacked(self, gap: float = 0.0) -> list[Part]:
        """Trays stacked as used (cup on z=0); ``gap`` explodes the stack."""
        n = len(COINS)
        return [Pos(0, 0, (n - 1 - k) * (TOP + gap)) * t for k, t in enumerate(self.trays)]

    # --- checks ------------------------------------------------------------

    def check(self) -> None:
        problems = []
        tol = 1e-3
        for i in range(1, len(COINS)):
            keep, drop = COINS[i], COINS[i - 1]
            h = hole_dia(i) - HOLE_EXTRA  # as printed, if HOLE_EXTRA is right
            if h - drop.dia < PASS_MIN - 1e-6:
                problems.append(f"{name(i)}: {h:.2f} mm holes pass a {drop.label} ({drop.dia}) by only "
                                f"{h - drop.dia:.2f} (need {PASS_MIN})")
            if keep.dia - h < HOLD_MIN - 1e-6:
                problems.append(f"{name(i)}: {h:.2f} mm holes hold a {keep.label} ({keep.dia}) by only "
                                f"{keep.dia - h:.2f} (need {HOLD_MIN})")
            n = len(hole_centres(hole_dia(i)))
            if n < 6:
                problems.append(f"{name(i)}: only {n} holes")
            print(f"{name(i):8s} keeps {keep.label:>2} ({keep.dia} mm): {n} holes of {h:.1f} mm "
                  f"(modelled {hole_dia(i):.1f}); {drop.label} ({drop.dia}) passes by {h - drop.dia:.1f}, "
                  f"{keep.label} held by {keep.dia - h:.1f}")
        # The stack: neighbours touch only by resting (no overlap), and each
        # floor sits inside the collar below with play.
        stack = self.stacked()
        for lower, upper in zip(stack[1:], stack):
            if (lower & upper).volume > tol:
                problems.append("stacked trays overlap")
                break
        if FIT <= 0:
            problems.append("FIT must be > 0")
        print(f"tray {2 * R_COLLAR:.0f} mm across, stack {len(COINS) * TOP + COLLAR_H:.0f} mm tall")
        if problems:
            raise CheckFailed("; ".join(problems))

    # --- previews ----------------------------------------------------------

    def sorted_coins(self, gap: float) -> list[Part]:
        """Sample coins lying on each tray's floor: the ones it kept."""
        n = len(COINS)
        out = []
        for k in range(n):
            i = n - 1 - k
            c = COINS[i]
            z = (n - 1 - k) * (TOP + gap) + FLOOR
            r = R_IN - c.dia / 2 - 6
            spots = [(r * math.cos(a), r * math.sin(a)) for a in (0.3, 1.5, 2.6, 3.9, 5.0)]
            out += [coin_flat(c, x, y, z) for x, y in spots]
        return out

    @cached_property
    def top_coins(self) -> list[Part]:
        """For the top view of the top tray: kept coins resting on the floor,
        plus one of the next size dropping through a hole (1 mm to spare)."""
        n = len(COINS)
        keep, drop = COINS[-1], COINS[-2]
        x, y = hole_centres(hole_dia(n - 1))[0]
        return self.sorted_coins(0.0)[:5] + [coin_flat(drop, x, y, 0.0)]

    def preview(self):
        gap = 40.0
        items = [(name(len(COINS) - 1 - k), t, 1.0) for k, t in enumerate(self.stacked(gap))]
        return items + [("coins", Compound(self.sorted_coins(gap)), 0.8)]

    @cached_property
    def section(self) -> list[Part]:
        """Stack as used, cut in half, with the sorted coins."""
        clip = Box(400, 400, 400, align=(Align.CENTER, Align.MIN, Align.MIN)).moved(Pos(0, 0, -1))
        parts = [*self.stacked(), *self.sorted_coins(0.0)]
        cut = [p & clip for p in parts]
        return [p for p in cut if p.volume > 0]

    def renders(self) -> list[Render]:
        gap = 40.0
        return [
            Render("render.svg", [*self.stacked(gap), *self.sorted_coins(gap)],
                   direction=(-1.0, -1.2, 1.1), width_px=560),
            Render("render_section.svg", self.section, direction=(0, -1, 0.25), width_px=640),
            Render("render_top.svg", [self.trays[0], *self.top_coins],
                   direction=(0, 0, 1), up=(0, 1, 0), width_px=420),
        ]


if __name__ == "__main__":
    CoinSorter.main()
