"""Saleae Logic Pro 8 case that locks the micro-USB 3.0 plug, on hex-bench feet.

Ported from the owner's OpenSCAD case (https://github.com/nemanjan00/saleae-case,
same author), with the changes from therealdreg's fork
(https://github.com/therealdreg/saleae-8-case-usb-lock, MIT): no front wall
between the corner screws (Dupont wires plug in easily) and the top cut back
over the probe headers (the channel numbers show). Rebuilt from measurements
of the fork's published STL; none of its files are used.

Two halves split through the USB plug's centre. The plug's overmold sits in
a closed shroud whose end wall only passes the cable, so pulling or wiggling
the cable can't work it out. Six M2 socket head screws (hex key) go in from
the top: 4 corners and 2 at the shroud, cutting their thread in pilot holes
in the bottom half (the fork's 2.3 mm holes were too loose to hold).

The bottom half stands on cadlib.hexbench feet, so the case drops into the
hex bench and takes U-clips. Modelled in the owner's frame: x across the
probe face, y from the probe face (y = 0) toward the USB, z up from the
case's floor; the feet are below z = 0.
"""

import math
from functools import cached_property

import numpy as np

from build123d import *

from cadlib.hexbench import HexGrid, Layout
from cadlib.project import CheckFailed, Project, Render

GRID = HexGrid()

# --- Device (Saleae Logic Pro 8), measured by the owner ------------------------
DEV_W = 54.62  # x, along the probe and USB faces
DEV_D = 54.62  # y, probe face to USB face (it's square)
DEV_H = 12.88  # z, including feet
DEV_FEET = 1.0  # the body starts this far above the floor
DEV_R = 12.0  # vertical corner radius (radius gauge)

DEV_CLEAR = 0.25  # per side, x/y
DEV_CLEAR_Z = 0.3  # total, above the device

# --- Case --------------------------------------------------------------------
CASE_WALL = 3.0
CASE_FLOOR = 2.0  # = the hex base's floor slab
CASE_ROOF = 2.0
CASE_R = 2.0  # outer corners; smaller than the pocket's, leaving room for the screws

# --- therealdreg's changes (measured on his STL) ------------------------------------
OPEN_FRONT = True  # no front wall between the corner screws
FRONT_OPEN_W = 43.0  # the front wall's opening, both halves, and the roof notch's front edge
FRONT_OPEN_D = 4.5  # how far back the opening goes (through the wall, past the pocket's corners)
TOP_NOTCH_D = 9.9  # top cut back over the headers: 45° sides from the opening's corners to this depth

# --- Screws: M2 socket head (ISO 4762), from the top, thread into the bottom -----
SCREW_PILOT_D = 1.6  # bottom half: M2 cuts its thread in PETG; the fork's 2.3 is a clearance hole
SCREW_CLEAR_D = 2.3  # top half
SCREW_LEN = 12.0
SCREW_DEPTH = 6.5  # pilot hole depth below the split
SCREW_HEAD = (3.8, 2.0)  # ISO 4762 M2: head diameter and height (preview only)

# --- Probe cutout (front wall; inside the front opening when OPEN_FRONT) ------
PROBE_W, PROBE_H = 26.2, 7.3
PROBE_TOP_OFF = 1.0  # device top to connector top
PROBE_CLEAR = 0.4
PROBE_R = 1.0

# --- Micro-USB 3.0 plug (back wall); overmold measured on the owner's cable ----
USB_MOLD_W, USB_MOLD_H, USB_MOLD_L = 15.1, 7.54, 21.0
USB_MOLD_R = 1.5  # end-on corner radius
USB_MOLD_END_R = 4.0  # rounding of the cable-side end (capped at half the height vertically)
USB_MOLD_GAP = 0.2  # device face to overmold, fully inserted
USB_CABLE_D = 7.6  # strain relief: sets the exit hole

USB_CLEAR = 0.3  # per side around the overmold
USB_CLEAR_LEN = 0.6  # behind the overmold (tuned on the prototype)
USB_SHROUD_WALL = 1.5  # overmold pocket to shroud screw hole
USB_SHROUD_SIDE = 1.5  # shroud screw hole to outside
USB_SHROUD_END = 3.0  # end wall: what stops the plug
USB_SHROUD_R = 2.0
USB_CABLE_CLEAR = 0.1  # around the strain relief. With the rounded pocket end and
# USB_CLEAR_LEN this pinches the strain relief and holds the cable (verified on
# the owner's print): re-test after changing any of them.
USB_FLARE_R = 1.5  # bell mouth at the cable exit
USB_SCREW_INSET = 3.0  # shroud screws: this far from the overmold's back toward the device

# --- Windows -----------------------------------------------------------------
LED_OFF = (12.0, 12.0)  # from the device's front-right corner
LED_D = 3.0
LOGO_TOP = 36.0  # roof window, big enough to show the LED
LOGO_BOTTOM = 0.0  # floor window (the owner's was 32); off: the floor is the hex base
LOGO_R = 3.0

# --- Derived -----------------------------------------------------------------
PK_W, PK_D, PK_H, PK_R = DEV_W + 2 * DEV_CLEAR, DEV_D + 2 * DEV_CLEAR, DEV_H + DEV_CLEAR_Z, DEV_R + DEV_CLEAR
CASE_W, CASE_D = PK_W + 2 * CASE_WALL, PK_D + 2 * CASE_WALL
CASE_H = CASE_FLOOR + PK_H + CASE_ROOF
DEV_X0 = DEV_Y0 = CASE_WALL + DEV_CLEAR
SPLIT = CASE_FLOOR + DEV_FEET + (DEV_H - DEV_FEET) / 2  # through the plug's centre

SCREW_OFF = (CASE_R * (1 - 1 / math.sqrt(2)) + CASE_WALL + PK_R * (1 - 1 / math.sqrt(2))) / 2  # on the diagonal
USB_X, USB_Y, USB_Z = CASE_W / 2, DEV_Y0 + DEV_D, SPLIT
USB_MOLD_END = USB_Y + USB_MOLD_GAP + USB_MOLD_L
USB_POCKET_END = USB_MOLD_END + USB_CLEAR_LEN
USB_SHROUD_Y1 = USB_POCKET_END + USB_SHROUD_END
USB_SCREW_DX = USB_MOLD_W / 2 + USB_CLEAR + USB_SHROUD_WALL + SCREW_CLEAR_D / 2
USB_SHROUD_W = 2 * (USB_SCREW_DX + SCREW_CLEAR_D / 2 + USB_SHROUD_SIDE)

SCREWS = [(x, y) for x in (SCREW_OFF, CASE_W - SCREW_OFF) for y in (SCREW_OFF, CASE_D - SCREW_OFF)] + \
         [(USB_X + sx * USB_SCREW_DX, USB_MOLD_END - USB_SCREW_INSET) for sx in (-1, 1)]

CENTRE = (CASE_W / 2, CASE_D / 2)  # on a cell centre on the bench


def rounded_box(x0: float, y0: float, z0: float, w: float, d: float, h: float, r: float) -> Part:
    """The OpenSCAD original's rounded_box: corner at (x0, y0, z0), vertical edges rounded."""
    return Pos(x0 + w / 2, y0 + d / 2, z0) * extrude(Sketch() + RectangleRounded(w, d, r), h)


def _from_support(h: np.ndarray, th: np.ndarray) -> np.ndarray:
    """Convex outline from its support function h(θ): neighbouring support
    lines intersected."""
    d = np.column_stack([np.cos(th), np.sin(th)])
    d2 = np.roll(d, -1, axis=0)
    h2 = np.roll(h, -1)
    det = d[:, 0] * d2[:, 1] - d[:, 1] * d2[:, 0]
    x = (h * d2[:, 1] - h2 * d[:, 1]) / det
    z = (d[:, 0] * h2 - d2[:, 0] * h) / det
    return np.column_stack([x, z])


def _resample(poly: np.ndarray, n: int) -> np.ndarray:
    """n points evenly along a closed polygon's length, from where it crosses
    z = 0 on the +x side (the same place on every section: a loft through
    them doesn't twist)."""
    closed = np.vstack([poly, poly[:1]])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(closed, axis=0), axis=1))])
    start = 0.0
    for i in range(len(poly)):
        (x0, z0), (x1, z1) = closed[i], closed[i + 1]
        if x0 > 0 and z0 <= 0 < z1:
            start = s[i] + (s[i + 1] - s[i]) * (-z0) / (z1 - z0)
            break
    t = (start + np.linspace(0, s[-1], n, endpoint=False)) % s[-1]
    return np.column_stack([np.interp(t, s, closed[:, i]) for i in (0, 1)])


def mold(c: float, y0: float, y1: float) -> Part:
    """The plug's overmold along +Y from y0 to y1 (centred on x = z = 0), grown
    by c per side, as the original builds it: the hull of a prism (end-on a
    rounded rectangle) and, at its end, an ellipsoid (rh across, rl along,
    rv up) swept along a segment across. The hull's rounded end is lofted
    through exact cross-sections: at each y, the 2D hull of the prism's end
    face blended toward the swept ellipsoid's sections beyond it."""
    w, h = USB_MOLD_W + 2 * c, USB_MOLD_H + 2 * c
    r = USB_MOLD_R + c
    rh = min(USB_MOLD_END_R, USB_MOLD_W / 2 - 0.01) + c
    rv = min(USB_MOLD_END_R, USB_MOLD_H / 2 - 0.01) + c
    rl = USB_MOLD_END_R + c
    sx, sz = w / 2 - rh, h / 2 - rv  # the swept segment's half extents (sz: the original's 0.01-ish sliver)
    yj = y1 - rl

    th = np.linspace(0, 2 * np.pi, 360, endpoint=False)
    c_, s_ = np.cos(th), np.sin(th)
    # support functions: the prism's end face, and the swept ellipsoid's section at scale k
    h_rect = np.abs(c_) * (w / 2 - r) + np.abs(s_) * (h / 2 - r) + r

    def h_swept(k: float) -> np.ndarray:
        return np.abs(c_) * sx + np.abs(s_) * sz + k * np.sqrt((rh * c_) ** 2 + (rv * s_) ** 2)

    sections = []
    ts = rl * (1 - np.cos(np.linspace(0, np.pi / 2, 18)))[:-1]  # denser toward the tip
    ts = np.append(ts, rl - 0.02)
    for t in ts:
        best = h_swept(math.sqrt(max(0.0, 1 - (t / rl) ** 2)))
        for u in np.linspace(t, rl, 200)[1:]:  # ellipsoid sections further out, blended with the end face
            lam = t / u
            best = np.maximum(best, (1 - lam) * h_rect + lam * h_swept(math.sqrt(max(0.0, 1 - (u / rl) ** 2))))
        poly = _resample(_from_support(best, th), 96)
        if t == 0:  # the prism: the end face's section at its start too
            sections.append(Face(Wire([Edge.make_spline([Vector(x, y0, z) for x, z in poly], periodic=True)])))
        y = yj + t
        wire = Wire([Edge.make_spline([Vector(x, y, z) for x, z in poly], periodic=True)])
        sections.append(Face(wire))
    # One ruled loft, prism and end: a smooth loft overshoots by millimetres
    # near the flat tip, and a separate prism shares near-coincident faces with
    # the end that break booleans.
    return loft(sections, ruled=True)


class SaleaePro8Case(Project):
    """Saleae Logic Pro 8 case (USB lock, open front) on hex-bench feet."""

    # --- the shell, both halves together -------------------------------------

    @cached_property
    def shroud(self) -> Part:
        y0 = CASE_D - CASE_WALL
        return rounded_box(USB_X - USB_SHROUD_W / 2, y0, 0, USB_SHROUD_W, USB_SHROUD_Y1 - y0, CASE_H, USB_SHROUD_R)

    @cached_property
    def usb_cavity(self) -> Part:
        rc = USB_CABLE_D / 2 + USB_CABLE_CLEAR
        pocket = mold(USB_CLEAR, USB_Y - 1, USB_POCKET_END)
        exit_ = Pos(0, USB_POCKET_END - 1, 0) * Rot(-90, 0, 0) * Cylinder(
            rc, USB_SHROUD_Y1 + 1 - (USB_POCKET_END - 1), align=(Align.CENTER, Align.CENTER, Align.MIN))
        flare = Pos(0, USB_SHROUD_Y1 - USB_FLARE_R, 0) * Rot(-90, 0, 0) * (
            Cylinder(rc + USB_FLARE_R, USB_FLARE_R + 0.01, align=(Align.CENTER, Align.CENTER, Align.MIN))
            - Torus(rc + USB_FLARE_R, USB_FLARE_R))
        return Pos(USB_X, 0, USB_Z) * (pocket + exit_ + flare)

    @cached_property
    def probe_cut(self) -> Part:
        w, h = PROBE_W + 2 * PROBE_CLEAR, PROBE_H + 2 * PROBE_CLEAR
        cz = CASE_FLOOR + DEV_H - PROBE_TOP_OFF - PROBE_H / 2
        sk = Plane.XZ * (Sketch() + RectangleRounded(w, h, PROBE_R))
        return Pos(CASE_W / 2, CASE_WALL + 1, cz) * extrude(sk, CASE_WALL + 2)

    @cached_property
    def front_open(self) -> Part:
        """The fork's front opening: the wall (and the floor under it) between
        the corner screws, and above the floor back past the pocket's corners."""
        x = CASE_W / 2 - FRONT_OPEN_W / 2
        roof = CASE_FLOOR + PK_H  # the roof only gets the notch (top_notch)
        wall = rounded_box(x, -1, -GRID.foot_h - 1, FRONT_OPEN_W, CASE_WALL + 1, roof + GRID.foot_h + 1, 0.01)
        above = rounded_box(x, -1, CASE_FLOOR, FRONT_OPEN_W, FRONT_OPEN_D + 1, PK_H, 0.01)
        return wall + above

    @cached_property
    def top_notch(self) -> Part:
        """The fork's cut-back over the probe headers, through the roof: 45°
        sides from the opening's width at the front edge, back to TOP_NOTCH_D."""
        h = FRONT_OPEN_W / 2
        d = TOP_NOTCH_D
        sk = Sketch() + Polygon((-h - 1, -1), (h + 1, -1), (h, 0), (h - d, d), (-(h - d), d), (-h, 0), align=None)
        return Pos(CASE_W / 2, 0, SPLIT - 0.01) * extrude(sk, CASE_H)

    @cached_property
    def shell(self) -> Part:
        body = rounded_box(0, 0, 0, CASE_W, CASE_D, CASE_H, CASE_R) + self.shroud
        body -= rounded_box(CASE_WALL, CASE_WALL, CASE_FLOOR, PK_W, PK_D, PK_H, PK_R)
        body -= self.probe_cut
        body -= self.usb_cavity
        if OPEN_FRONT:
            body -= self.front_open
        return body

    def _cut(self, z0: float, z1: float) -> Part:
        return Pos(-1, -1, z0) * Box(CASE_W + 2, USB_SHROUD_Y1 + 2, z1 - z0, align=Align.MIN)

    def logo(self, z0: float, t: float, size: float) -> Part:
        return rounded_box(CASE_W / 2 - size / 2, CASE_D / 2 - size / 2, z0 - 1, size, size, t + 2, LOGO_R)

    # --- hex base ---------------------------------------------------------------

    @cached_property
    def outline(self) -> Sketch:
        """The case's footprint, holder frame (CENTRE on cell (0, 0))."""
        y0 = CASE_D - CASE_WALL
        sk = Pos(0, 0) * RectangleRounded(CASE_W, CASE_D, CASE_R)
        sk += Pos(USB_X - CENTRE[0], (y0 + USB_SHROUD_Y1) / 2 - CENTRE[1]) * RectangleRounded(
            USB_SHROUD_W, USB_SHROUD_Y1 - y0, USB_SHROUD_R)
        if OPEN_FRONT:
            sk -= Pos(0, -CASE_D / 2 + (CASE_WALL - 1) / 2) * Rectangle(FRONT_OPEN_W, CASE_WALL + 1)
        return Sketch() + sk

    @cached_property
    def _footprint(self):
        return GRID.footprint_of(self.outline)

    @property
    def footprint(self) -> Sketch:
        return self._footprint[0]

    @property
    def cells(self):
        return self._footprint[1]


    def to_holder(self, shape: Part) -> Part:
        """Owner's frame -> holder frame: CENTRE on the origin, the case's floor on the base's slab."""
        return Pos(-CENTRE[0], -CENTRE[1], GRID.foot_h) * shape

    # --- halves ------------------------------------------------------------------

    @cached_property
    def bottom(self) -> Part:
        """Bottom half with its hex base, holder frame (feet at z = 0), as printed."""
        half = self.shell & self._cut(-1, SPLIT)
        half -= Part() + [Pos(x, y, SPLIT - SCREW_DEPTH) * Cylinder(SCREW_PILOT_D / 2, SCREW_DEPTH + 1,
                                                                     align=(Align.CENTER, Align.CENTER, Align.MIN))
                          for x, y in SCREWS]
        if LOGO_BOTTOM:
            half -= self.logo(-GRID.foot_h, CASE_FLOOR + GRID.foot_h, LOGO_BOTTOM)
        part = self.to_holder(half) + GRID.base_in(self.footprint, self.cells)
        if (holes := GRID.clip_holes(self.footprint, self.cells)) is not None:
            part -= holes
        if OPEN_FRONT:  # the opening runs through the base too
            part -= self.to_holder(self.front_open)
        return part

    @cached_property
    def top(self) -> Part:
        """Top half, assembled position, owner's frame."""
        half = self.shell & self._cut(SPLIT, CASE_H + 1)
        half -= Part() + [Pos(x, y, SPLIT - 1) * Cylinder(SCREW_CLEAR_D / 2, CASE_H, align=(Align.CENTER, Align.CENTER, Align.MIN))
                          for x, y in SCREWS]
        led = (DEV_X0 + DEV_W - LED_OFF[0], DEV_Y0 + LED_OFF[1])
        half -= Pos(*led, CASE_FLOOR + PK_H - 1) * Cylinder(LED_D / 2, CASE_ROOF + 2, align=(Align.CENTER, Align.CENTER, Align.MIN))
        half -= self.logo(CASE_FLOOR + PK_H, CASE_ROOF, LOGO_TOP)
        if OPEN_FRONT:
            half -= self.top_notch
        return half

    def build(self) -> Part:
        return self.bottom

    def extra_parts(self):
        # Roof on the bed.
        top = Rot(0, 180, 0) * self.top
        return [("top", top.moved(Pos(0, 0, -top.bounding_box().min.Z)), 1)]

    # --- reference shapes ----------------------------------------------------------

    @cached_property
    def device(self) -> Part:
        return rounded_box(DEV_X0, DEV_Y0, CASE_FLOOR, DEV_W, DEV_D, DEV_H, DEV_R)

    def plug(self, back: float = 0.0) -> Part:
        """The plug's overmold, pulled ``back`` out of the device."""
        y0 = USB_Y + USB_MOLD_GAP + back
        return Pos(USB_X, 0, USB_Z) * mold(0, y0, y0 + USB_MOLD_L)

    @cached_property
    def relief(self) -> Part:
        """The cable's strain relief, from the overmold's end (preview: a
        cylinder; the real one's shape is what the pocket's end grips)."""
        y = USB_Y + USB_MOLD_GAP + USB_MOLD_L
        return Pos(USB_X, y, USB_Z) * Rot(-90, 0, 0) * Cylinder(
            USB_CABLE_D / 2, 6, align=(Align.CENTER, Align.CENTER, Align.MIN))

    @cached_property
    def screws(self) -> list[Part]:
        out = []
        for x, y in SCREWS:
            head = Pos(x, y, CASE_H) * Cylinder(SCREW_HEAD[0] / 2, SCREW_HEAD[1], align=(Align.CENTER, Align.CENTER, Align.MIN))
            shank = Pos(x, y, CASE_H - SCREW_LEN) * Cylinder(1.0, SCREW_LEN, align=(Align.CENTER, Align.CENTER, Align.MIN))
            out.append(head + shank)
        return out

    def check(self) -> None:
        problems = []
        top = self.to_holder(self.top)

        def hits(a: Part, b: Part) -> float:
            c = a & b
            return c.volume if c is not None else 0.0

        device, plug = self.to_holder(self.device), self.to_holder(self.plug())
        for name, shape in (("device", device), ("USB plug", plug)):
            if (v := hits(shape, self.bottom) + hits(shape, top)) > 1e-3:
                problems.append(f"{name} doesn't fit the case ({v:.2f} mm³)")
        if hits(self.to_holder(self.plug(back=1.0)), self.bottom + top) < 1e-3:
            problems.append("USB plug can back out: the shroud doesn't stop it")
        wall_in = math.hypot(CASE_WALL + PK_R - SCREW_OFF, CASE_WALL + PK_R - SCREW_OFF) - PK_R - SCREW_CLEAR_D / 2
        wall_out = SCREW_OFF - SCREW_CLEAR_D / 2
        if wall_in < 0.8 or wall_out < 0.4:
            problems.append(f"corner screws too close to the pocket ({wall_in:.2f}) or outside ({wall_out:.2f})")
        if SCREW_LEN > CASE_H - SPLIT + SCREW_DEPTH:
            problems.append("screws longer than the pilot holes")
        # On the bench: in the panel's sockets without overlap, resting on the ridges, clipped by a U-clip.
        panel = GRID.panel(6, 6)
        at = (2, 2)
        placed = GRID.place(self.bottom, at)
        if hits(placed, panel) > 1e-3:
            problems.append("hex base overlaps the panel")
        if hits(Pos(0, 0, -0.05) * placed, panel) < 1e-3:
            problems.append("hex base doesn't rest on the ridges")
        if not GRID.clip_holes(self.footprint, self.cells):
            problems.append("no U-clip holes in the base")
        if (layout := Layout(GRID, 6, 6, [(self, at, 0)]).problems()):
            problems += layout
        if problems:
            raise CheckFailed("; ".join(problems))
        print(f"case {CASE_W:.2f} x {USB_SHROUD_Y1:.2f} x {CASE_H:.2f} mm (+ {GRID.foot_h:.1f} mm feet), split at "
              f"{SPLIT:.2f}; screw walls {wall_in:.2f} to the pocket, {wall_out:.2f} outside; "
              f"base on {len(self.cells)} cells; cable exit {USB_CABLE_CLEAR} mm per side around the strain relief")

    def preview(self):
        return [("bottom", self.bottom, 1.0), ("top", self.to_holder(self.top), 0.6),
                ("device", self.to_holder(self.device), 0.3), ("plug", self.to_holder(self.plug()), 0.5), ("cable", self.to_holder(self.relief), 0.5)] + \
               [(f"screw {i}", self.to_holder(s), 1.0) for i, s in enumerate(self.screws)]

    def renders(self) -> list[Render]:
        top = self.to_holder(self.top)
        screws = [self.to_holder(s) for s in self.screws]
        return [
            Render("render.svg", [self.bottom, top, *screws, self.to_holder(self.plug()), self.to_holder(self.relief)],
                   direction=(-0.8, -1.4, 1.1), width_px=520),
            Render("render_open.svg", [self.bottom, self.to_holder(self.device), self.to_holder(self.plug()), self.to_holder(self.relief)],
                   direction=(-0.8, -1.4, 1.3), width_px=520),
            Render("render_bottom.svg", self.bottom, direction=(0.8, -1.0, -1.3)),
        ]


if __name__ == "__main__":
    SaleaePro8Case.main()
