"""Desk coin tray for Serbian dinars: one sloped trough per denomination.

Coins stand on edge, face to face, like an unrolled coin roll. The troughs
slope down toward the user, so the stack slides forward under its own
weight and the front coin always leans on the same stop. A notch in the stop
lets a thumb reach the front coin's face and slide it up and out; the top
of every coin sticks out above the trough, so it can be pinched.

Modelled in the "trough frame" first (troughs along +Y, front stop at y=0,
top surface on z=0), then tilted back by ANGLE and stood on ribs reaching
down to the desk (z=0 in the desk frame). Printed standing on its front
face: the trough floors are then vertical walls whose layer lines run
across the slide, which is far smoother than the staircase a sloped floor
printed flat would get. Nothing needs supports: the trough ends ramp up at
45° and the ribs' desk faces overhang by only ANGLE from vertical.
"""

import math
from functools import cached_property

from build123d import *

from cadlib import fonts
from cadlib.coins import RSD, Coin
from cadlib.project import CheckFailed, Project, Render


# --- Layout ------------------------------------------------------------------
COINS = RSD  # left to right, seen from the front
ANGLE = 25.0  # trough slope (deg). Must beat coin-on-PETG friction, see MU
MU = 0.35  # static friction coin on printed PETG: ESTIMATE, not measured
SLIDE_MARGIN = 3.0  # ANGLE must exceed atan(MU) by this (deg)
COUNT = 50  # coins per trough: they come in rolls of 50
STACK_MARGIN = 1.10  # extra length over COUNT x thickness: thickness not
#                      measured (numista), worn/dirty coins, gaps in the stack
EXTRA_L = 30.0  # added to every trough: a real roll of 50 didn't fit the
#                 115 mm troughs of the first print, so the thickness numbers
#                 can't be trusted; this is spare length, just in case

# --- Trough ------------------------------------------------------------------
CLEARANCE = 0.5  # per side around the coin
GAP_MIN = 0.3  # the stack check fails below this gap per side
DEPTH = 0.6  # trough depth as a fraction of the coin diameter
EXPOSE_MIN = 8.0  # the coin sticks out of the trough at least this much

# --- Front stop --------------------------------------------------------------
FRONT_T = 3.0  # stop thickness (along the trough)
NOTCH_W = 14.0  # thumb notch in the stop; narrowed for small coins
BEAR_MIN = 3.0  # stop face left beside the notch, per side, for the coin to lean on
LIP = 0.3  # stop below the notch, as a fraction of the coin diameter

# --- Body --------------------------------------------------------------------
WALL = 3.0  # between troughs and at the sides; also the rib thickness
FLOOR = 2.0  # under the deepest trough
LABEL_BAND = 12.0  # top surface behind the troughs, carries the labels
LABEL_H = 7.0
LABEL_DEPTH = 0.6

# --- Name on the sides -------------------------------------------------------
NAME = ""  # engraved on both sides so trays don't get mixed up; "" = none. --name
NAME_H = 10.0  # font size; shrunk to fit a long name, down to NAME_H_MIN
NAME_H_MIN = 5.0
NAME_MARGIN = 4.0  # from the desk, the back and the top edge of the side face

# --- Derived -----------------------------------------------------------------
TROUGH_L = math.ceil(COUNT * max(c.thick for c in COINS) * STACK_MARGIN + EXTRA_L)  # stack length
SIN, COS = math.sin(math.radians(ANGLE)), math.cos(math.radians(ANGLE))


def radius(c: Coin) -> float:
    return c.dia / 2 + CLEARANCE


def depth(c: Coin) -> float:
    return DEPTH * c.dia


def notch_w(c: Coin) -> float:
    return min(NOTCH_W, c.dia - 2 * BEAR_MIN)


def capacity(c: Coin) -> int:
    return int(TROUGH_L / c.thick)


H = max(depth(c) for c in COINS) + FLOOR  # slab thickness
WIDTH = sum(2 * radius(c) for c in COINS) + (len(COINS) + 1) * WALL
BAND_Y = TROUGH_L + max(depth(c) for c in COINS) + 2  # label band starts
LENGTH = BAND_Y + LABEL_BAND  # slab, from the front stop's inner face


def centres() -> list[float]:
    """Trough centre X for each coin, left to right."""
    out, x = [], -WIDTH / 2 + WALL
    for c in COINS:
        out.append(x + radius(c))
        x += 2 * radius(c) + WALL
    return out


def walls() -> list[float]:
    """Centre X of each wall (sides included): where the ribs go."""
    xs = centres()
    out = [-WIDTH / 2 + WALL / 2]
    for x, c in zip(xs, COINS):
        out.append(x + radius(c) + WALL / 2)
    return out


def tilt(shape: Part) -> Part:
    """Trough frame -> desk frame: back up by ANGLE, front-bottom edge on z=0."""
    lift = FRONT_T * SIN + H * COS  # front-bottom corner (y=-FRONT_T, z=-H) to z=0
    return Pos(0, 0, lift) * Rot(ANGLE, 0, 0) * shape


def to_desk(y: float, z: float) -> tuple[float, float]:
    """(y, z) of a trough-frame point in the desk frame (same as tilt())."""
    lift = FRONT_T * SIN + H * COS
    return y * COS - z * SIN, y * SIN + z * COS + lift


def trough_cutter(c: Coin, x: float) -> Part:
    """U-shaped trough (half cylinder + straight walls up to the top), from the
    stop at y=0 to TROUGH_L, then ramping up to the top at 45°: printed
    standing, a square end would be a ~30 mm bridge."""
    r, d = radius(c), depth(c)
    zc = -d + r  # axis height: the bottom is at -d
    with BuildPart() as t:
        with BuildSketch(Plane.XZ.offset(0)):  # Plane.XZ normal is -Y
            with Locations((x, zc)):
                Circle(r)
            with Locations((x, zc)):
                Rectangle(2 * r, 2 * (d + 1), align=(Align.CENTER, Align.MIN))
        extrude(amount=-(TROUGH_L + d + 2))
        # 45° ramp: keep y - TROUGH_L <= z + d.
        ramp = Plane(origin=(0, TROUGH_L, -d), z_dir=(0, 1, -1))
        split(bisect_by=ramp, keep=Keep.BOTTOM)
    return t.part


def coin(c: Coin, x: float, y: float) -> Part:
    """One coin standing in its trough (trough frame), back face at y."""
    zc = -depth(c) + c.dia / 2  # resting on the trough bottom
    return Pos(x, y, zc) * Rot(-90, 0, 0) * Cylinder(c.dia / 2, c.thick, align=(Align.CENTER, Align.CENTER, Align.MIN))


def side_left(z: float) -> float:
    """Desk-frame y of the side face's front/top outline at height z: the
    front of the stop up to the top surface, then the top surface going back."""
    (y0, z0), (y1, z1) = to_desk(-FRONT_T, -H), to_desk(-FRONT_T, 0)
    if z > z1:
        (y0, z0), (y1, z1) = (y1, z1), to_desk(LENGTH, 0)
    return y0 + (y1 - y0) * (z - z0) / (z1 - z0)


class CoinTray(Project):
    """Sloped coin tray for RSD dinars: one trough per denomination."""

    def __init__(self, name: str = NAME):
        self.owner = name.strip()

    @classmethod
    def add_arguments(cls, parser):
        parser.add_argument("--name", default=NAME, help="engrave this name on both sides")

    @classmethod
    def from_args(cls, args):
        return cls(args.name)

    @cached_property
    def slab(self) -> Part:
        """The tray in the trough frame, without ribs."""
        part = Pos(0, -FRONT_T, 0) * Box(WIDTH, FRONT_T + LENGTH, H, align=(Align.CENTER, Align.MIN, Align.MAX))
        for c, x in zip(COINS, centres()):
            part -= trough_cutter(c, x)
            # Thumb notch through the stop: stadium from above the top down to the lip.
            bottom = -depth(c) + LIP * c.dia
            w = notch_w(c)
            with BuildPart() as n:
                with BuildSketch(Plane.XZ.offset(FRONT_T + 1)):
                    with Locations((x, bottom + w / 2)):
                        Circle(w / 2)
                        Rectangle(w, H + 5, align=(Align.CENTER, Align.MIN))
                extrude(amount=-(FRONT_T + 2))
            part -= n.part
            # Label on the band behind the trough, read from the front.
            with BuildPart() as lab:
                with BuildSketch(Plane.XY):
                    with Locations((x, BAND_Y + LABEL_BAND / 2)):
                        Text(c.label, LABEL_H, font_path=fonts.path("Noto Sans"))
                extrude(amount=-LABEL_DEPTH)
            part -= lab.part
        return part

    @cached_property
    def body(self) -> Part:
        """The tray on the desk (desk frame: z=0 desk, +Y back, front at -Y)."""
        tray = tilt(self.slab)
        # Ribs: under each wall, from the slab's bottom face down to the desk.
        a = to_desk(-FRONT_T, -H)  # front-bottom edge, on the desk
        b = to_desk(LENGTH, -H)  # back-bottom edge
        for x in walls():
            with BuildPart() as r:
                with BuildSketch(Plane.YZ.offset(x - WALL / 2)):
                    Polygon((a[0], 0), (b[0], b[1]), (b[0], 0), align=None)
                extrude(amount=WALL)
            tray += r.part
        if self.owner:
            tray -= self.name_cutter
        return tray

    @cached_property
    def name_fit(self) -> tuple[float, float, float, float]:
        """(font size, centre y, centre z, room along y) for the name on the
        side face (desk frame), low down where the face is longest."""
        back = to_desk(LENGTH, -H)[0] - NAME_MARGIN
        size = NAME_H
        while True:
            z0 = NAME_MARGIN
            front = side_left(z0 + size) + NAME_MARGIN
            room = back - front
            width = self._name_text(size).bounding_box().size.X
            if width <= room or size <= NAME_H_MIN:
                return size, (front + back) / 2, z0 + size / 2, room
            size = max(NAME_H_MIN, size * room / width)

    def _name_text(self, size: float) -> Sketch:
        return Text(self.owner, size, font_path=fonts.path("Noto Sans"))

    @cached_property
    def name_cutter(self) -> Part:
        """The name, engraved LABEL_DEPTH into both side faces, read from outside."""
        size, y, z, _ = self.name_fit
        text = self._name_text(size)
        out = []
        for sx in (1, -1):
            # x_dir: reading direction seen from outside; z_dir: outward.
            plane = Plane(origin=(sx * WIDTH / 2, y, z), x_dir=(0, sx, 0), z_dir=(sx, 0, 0))
            out.append(extrude(plane * text, amount=-LABEL_DEPTH))
        return out[0] + out[1]

    def build(self) -> Part:
        # Stand it on its front face: undo the tilt, then trough axis (+Y) up.
        part = Rot(90, 0, 0) * Rot(-ANGLE, 0, 0) * self.body
        return part.moved(Pos(0, 0, -part.bounding_box().min.Z))

    # --- checks ------------------------------------------------------------

    def check(self) -> None:
        problems = []
        tol = 1e-3
        need = math.degrees(math.atan(MU)) + SLIDE_MARGIN
        if ANGLE < need:
            problems.append(f"ANGLE {ANGLE}° < {need:.1f}° (atan(MU) + SLIDE_MARGIN): coins may not slide")
        if CLEARANCE < GAP_MIN:
            problems.append(f"CLEARANCE {CLEARANCE} < GAP_MIN {GAP_MIN}")
        for c, x in zip(COINS, centres()):
            name = f"{c.label} dinar"
            # A full stack, centred and grown by GAP_MIN, touches nothing:
            # catches notch, label or ramp cutting into the trough wrong.
            r = c.dia / 2 + GAP_MIN
            zc = -depth(c) + radius(c)
            stack = Pos(x, 0.01, zc) * Rot(-90, 0, 0) * Cylinder(r, TROUGH_L - 0.02,
                                                                  align=(Align.CENTER, Align.CENTER, Align.MIN))
            if (stack & self.slab).volume > tol:
                problems.append(f"{name}: a full stack doesn't fit the trough with {GAP_MIN} mm per side")
            # The front coin leans on the stop beside the notch and above the lip.
            if capacity(c) < COUNT:
                problems.append(f"{name}: holds {capacity(c)}, need {COUNT}")
            if notch_w(c) > c.dia - 2 * BEAR_MIN + 1e-6:
                problems.append(f"{name}: notch leaves less than {BEAR_MIN} mm of stop per side")
            if LIP * c.dia < 3:
                problems.append(f"{name}: lip {LIP * c.dia:.1f} mm too low to hold the front coin")
            if notch_w(c) < 10:
                problems.append(f"{name}: notch {notch_w(c):.1f} mm too narrow for a thumb")
            expose = c.dia - depth(c)
            if expose < EXPOSE_MIN:
                problems.append(f"{name}: sticks out only {expose:.1f} mm (need {EXPOSE_MIN})")
            print(f"{name:9s} trough {2 * radius(c):.1f} mm, holds ~{capacity(c)}, "
                  f"sticks out {expose:.1f} mm, notch {notch_w(c):.1f} mm")
        if self.owner:
            # The whole name lies on the side faces: a letter past an edge
            # would stick out of the tray without the name.
            size, _, _, room = self.name_fit
            cutter = self.name_cutter
            if (cutter & CoinTray().body).volume < cutter.volume * (1 - 1e-6):
                problems.append(f"name {self.owner!r} runs off the side face: shorten it")
            width = self._name_text(size).bounding_box().size.X
            if width > room + 1e-6:
                problems.append(f"name {self.owner!r} too long: {width:.0f} mm at {size:.1f} mm, room {room:.0f} mm")
            print(f"name {self.owner!r} on both sides, {size:.1f} mm font")
        bb = self.body.bounding_box()
        print(f"tray {bb.size.X:.0f} x {bb.size.Y:.0f} x {bb.size.Z:.0f} mm (W x D x H), "
              f"slope {ANGLE}° (slides above ~{math.degrees(math.atan(MU)):.0f}° at MU {MU})")
        if problems:
            raise CheckFailed("; ".join(problems))

    # --- previews ----------------------------------------------------------

    @cached_property
    def coins(self) -> list[Part]:
        """Sample coins (desk frame), leaning on the stop: a full roll of
        COUNT in the 20s (the thickest, the one that sets TROUGH_L), the
        others partly used."""
        fill = (0.8, 0.6, 0.5, 0.35, None)
        out = []
        for c, x, f in zip(COINS, centres(), fill):
            n = COUNT if f is None else max(2, int(COUNT * f))
            out += [tilt(coin(c, x, i * c.thick)) for i in range(n)]
        return out

    def preview(self):
        return [(self.name, self.body, 1.0), ("coins", Compound(self.coins), 0.8)]

    @cached_property
    def section(self) -> list[Part]:
        """Cut through the middle of the 20 dinar trough, seen from the side:
        coins leaning on the stop, the lip under the notch, a rib beyond."""
        x = centres()[-1]
        clip = Pos(x, 0, -1) * Box(WIDTH, 400, 400, align=(Align.MIN, Align.CENTER, Align.MIN))
        cut = [s & clip for s in [self.body, *self.coins]]
        return [s for s in cut if s.volume > 0]

    def renders(self) -> list[Render]:
        both = [self.body, *self.coins]
        return [
            Render("render.svg", both, direction=(-0.6, -1.3, 1.1), width_px=640),
            Render("render_front.svg", both, direction=(0, -1, 0.35), width_px=640),
            Render("render_section.svg", self.section, direction=(-1, 0, 0), up=(0, 0, 1), width_px=560),
            Render("render_print.svg", self.part),
        ]


if __name__ == "__main__":
    CoinTray.main()
