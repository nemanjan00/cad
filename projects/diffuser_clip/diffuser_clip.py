"""Diffuser clip: a flat U-shaped spring clip that holds a light diffuser in
its channel by pushing outward.

Rebuilt from a description and photo estimates of a clear injection-moulded
original (no scan), so every [VERIFY] value is a guess to replace with a
caliper reading.

Plan view in XY, print orientation (Z = height, everything on the bed):
the back of the curve at x = 0, the tip points at x = OVERALL_LENGTH,
symmetric about y = 0. Each arm runs from the curve (base section, full
height) past a notch on its outer edge into a lower tip section that bends
inward to a blunt point. Squeezing the arms closes the curve like a spring.

The description over-constrains the plan: overall length, base length and
tip length don't add up (6.25 + 12 + 6 > 20), nor do width, band and inner
radius, nor tip gap and inward angle. One value of each set is derived:
leave it at None (the default) to derive it, or set it to drive the model
and the other one follows. The build prints both.
"""

import math
from dataclasses import dataclass
from functools import cached_property

from build123d import *

from cadlib.drawing import Sheet
from cadlib.project import CheckFailed, Project, Render, export_stl

# --- Plan (relaxed, mm) ------------------------------------------------------
OVERALL_LENGTH = 20.0  # back of the curve to the tip points [VERIFY]
OVERALL_WIDTH = 12.5  # across the base sections' outer edges [VERIFY]
BAND_WIDTH = 1.8  # in-plane width of the band, back curve and base sections [VERIFY]
TIP_SECTION_LENGTH = 6.0  # notch (start) to tip point [VERIFY]
# Over-constrained trio: None = derived (see docstring). Spec estimates noted.
BASE_SECTION_LENGTH = None  # curve end to notch; spec 12.0 [VERIFY]; set -> drives OVERALL_LENGTH
BACK_INNER_RADIUS = None  # inner radius of the U; spec 4.5 [VERIFY]; set -> drives OVERALL_WIDTH
# Tips: set exactly one of these two; the other is derived. The photos show
# tips running almost straight on from the arms, so the angle drives.
TIP_INWARD_ANGLE = 8.0  # tip inner edge vs the arm, degrees [VERIFY]
TIP_GAP = None  # between the two tip points; spec 5.0 (gives ~19 deg) [VERIFY]

# --- Heights -----------------------------------------------------------------
HEIGHT_BACK = 3.5  # curved back and base sections [VERIFY]
HEIGHT_TIP = 2.0  # tip sections; the step is on the top side [VERIFY]

# --- Curved back (the spring) ------------------------------------------------
APEX_THICKENING = 0.0  # extra band width at the apex, fading to 0 where the arms start
FILLET_R = 0.3  # vertical edges at sharp plan corners (the curve itself is tangent-smooth)

# --- Notch / retention shoulder ----------------------------------------------
NOTCH_SHAPE = "rect"  # "rect" or "v"
NOTCH_DEPTH = 0.5  # into the base section's outer edge
NOTCH_WIDTH = 0.4  # along the arm; starts where the base section ends

# --- Tip sections ------------------------------------------------------------
TIP_WIDTH = 2.2  # across the tip (in y), from the continuous inner edge outward
TIP_TAPER_LENGTH = 4.0  # outer edge tapers to the point over this length (x); blade-like
TIP_POINT_RADIUS = 0.3  # blunt point
TIP_RAMP_ANGLE = 30.0  # degrees; top face slopes down to the point (prints as a top surface)
TIP_RAMP_END_H = 0.6  # height left at the point

# --- Hole / dimple in each tip -----------------------------------------------
HOLE = "through"  # "through", "blind" (dimple from the top) or "none"
HOLE_LENGTH = 1.6  # along the tip
HOLE_WIDTH = 1.0  # across the tip
HOLE_DEPTH = 0.8  # blind only
HOLE_OFFSET = 1.4  # shoulder to the hole's centre, along x; spec ~2, but a 4 mm taper leaves 0.28 mm wall there

# --- Spring check ------------------------------------------------------------
SPRING_TRAVEL = 1.5  # inward deflection per side at the shoulder, must not yield
MAX_STRAIN = 0.02  # peak bending strain allowed at full travel
E_MODULUS = 2000.0  # MPa, PETG; for the reported force only (strain doesn't depend on it)

# --- Printing ----------------------------------------------------------------
MIN_FEATURE = 0.4  # nozzle width: smallest wall/feature

# --- Variant plate (stiffness test) ------------------------------------------
VARIANT_BANDS = (1.5, 1.8, 2.1)
VARIANT_SPACING = 4.0  # gap between clips on the plate
ID_DOT_D = 0.6  # n dots on the top of variant n's back, to tell them apart
ID_DOT_DEPTH = 0.4


@dataclass(frozen=True)
class Dims:
    """Resolved plan dimensions for one band width (see the docstring for
    which values are derived)."""

    band: float
    r_in: float  # inner radius of the curve (and inner edge of the base arms, |y|)
    r_out: float  # outer radius of the curve (outer edge of the base arms, |y|)
    length: float  # back to tip points
    x_notch: float  # base section ends, notch starts
    gap: float  # between tip points
    angle: float  # tip inward angle, degrees

    @property
    def c(self) -> float:  # curve centre, where the straight arms start
        return self.r_out

    @property
    def base_length(self) -> float:
        return self.x_notch - self.c

    @property
    def x_shoulder(self) -> float:
        return self.x_notch + NOTCH_WIDTH

    def inner_y(self, x: float) -> float:
        """Tip inner edge, upper arm."""
        return self.r_in - (x - self.x_notch) * math.tan(math.radians(self.angle))

    @property
    def point_centre(self) -> tuple[float, float]:
        return (self.length - TIP_POINT_RADIUS, self.gap / 2 + TIP_POINT_RADIUS)


def resolve(band: float = BAND_WIDTH) -> Dims:
    if BACK_INNER_RADIUS is None:
        r_in = OVERALL_WIDTH / 2 - band
    else:
        r_in = BACK_INNER_RADIUS
    r_out = r_in + band
    if BASE_SECTION_LENGTH is None:
        length = OVERALL_LENGTH
        x_notch = length - TIP_SECTION_LENGTH
    else:
        x_notch = r_out + BASE_SECTION_LENGTH
        length = x_notch + TIP_SECTION_LENGTH
    rp = TIP_POINT_RADIUS
    cx = length - rp
    # The inner edge runs from (x_notch, r_in) tangent to the point's circle:
    # A sin(a) + B cos(a) = rp, with the circle centre (cx, cy).
    if (TIP_INWARD_ANGLE is None) == (TIP_GAP is None):
        raise ValueError("set exactly one of TIP_INWARD_ANGLE and TIP_GAP")
    if TIP_INWARD_ANGLE is None:
        cy = TIP_GAP / 2 + rp
        A, B = cx - x_notch, cy - r_in
        angle = math.degrees(math.asin(rp / math.hypot(A, B)) - math.atan2(B, A))
        gap = TIP_GAP
    else:
        a = math.radians(TIP_INWARD_ANGLE)
        cy = r_in + (rp - (cx - x_notch) * math.sin(a)) / math.cos(a)
        angle, gap = TIP_INWARD_ANGLE, 2 * (cy - rp)
    return Dims(band, r_in, r_out, length, x_notch, gap, angle)


def _tangent_from(q, c, r) -> tuple[float, float]:
    """Tangent point on circle (c, r) from external point q, on the side
    reached first going clockwise from q (the outer side of the tip)."""
    dx, dy = q[0] - c[0], q[1] - c[1]
    d = math.hypot(dx, dy)
    t = math.atan2(dy, dx) - math.acos(r / d)
    return (c[0] + r * math.cos(t), c[1] + r * math.sin(t))


class Clip:
    """Geometry of one clip, for one band width."""

    def __init__(self, band: float = BAND_WIDTH, id_dots: int = 0):
        self.d = resolve(band)
        self.id_dots = id_dots

    # --- plan --------------------------------------------------------------

    def _band(self) -> Face:
        """Back curve + base arms (full, both sides), up to the notch."""
        d, t = self.d, APEX_THICKENING
        outer = Pos(d.c, 0) * Circle(d.r_out) + Rectangle(
            d.x_notch - d.c, 2 * d.r_out, align=(Align.MIN, Align.CENTER)).moved(Location((d.c, 0)))
        inner = Pos(d.c + t, 0) * Circle(d.r_in) + Rectangle(
            d.length, 2 * d.r_in, align=(Align.MIN, Align.CENTER)).moved(Location((d.c + t, 0)))
        keep = Rectangle(d.x_notch, 4 * d.r_out, align=(Align.MIN, Align.CENTER))
        return (outer - inner) & keep

    def _tip(self, sy: int) -> Face:
        """Tip section (upper for sy = 1), notch to point, before the notch is cut."""
        d = self.d
        rp = TIP_POINT_RADIUS
        cc = d.point_centre
        a = math.radians(d.angle)
        n = (math.sin(a), math.cos(a))  # inner edge normal, into the material
        p0 = (d.x_notch, d.r_in)
        t1 = (cc[0] - rp * n[0], cc[1] - rp * n[1])
        q, t2 = self.taper
        r = (d.x_notch, d.r_in + TIP_WIDTH)
        th1 = math.atan2(t1[1] - cc[1], t1[0] - cc[0])
        th2 = math.atan2(t2[1] - cc[1], t2[0] - cc[0])
        mid = (th1 + th2) / 2
        m = (cc[0] + rp * math.cos(mid), cc[1] + rp * math.sin(mid))
        r, p0, t1, m, t2, q = [(x, sy * y) for x, y in (r, p0, t1, m, t2, q)]
        with BuildSketch() as s:
            with BuildLine():
                Polyline(r, p0, t1)
                ThreePointArc(t1, m, t2)
                Polyline(t2, q, r)
            make_face()
        return s.sketch.face()

    def _notch(self, sy: int) -> Face:
        d = self.d
        top = d.r_out + TIP_WIDTH
        x0, x1 = d.x_notch, d.x_shoulder
        if NOTCH_SHAPE == "rect":
            pts = [(x0, d.r_out - NOTCH_DEPTH), (x1, d.r_out - NOTCH_DEPTH), (x1, top), (x0, top)]
        elif NOTCH_SHAPE == "v":
            pts = [(x0, d.r_out), ((x0 + x1) / 2, d.r_out - NOTCH_DEPTH), (x1, d.r_out), (x1, top), (x0, top)]
        else:
            raise ValueError(f"NOTCH_SHAPE {NOTCH_SHAPE!r}")
        return Polygon(*[(x, sy * y) for x, y in pts], align=None).face()

    @cached_property
    def corners(self) -> list[tuple[float, float]]:
        """Sharp plan corners that get FILLET_R (upper side): where the tip's
        inner edge turns inward and where its outer edge starts to taper.
        Not the notch (too small) or the shoulder (it has to catch)."""
        d = self.d
        x_t = d.length - TIP_TAPER_LENGTH
        return [(d.x_notch, d.r_in), (x_t, d.inner_y(x_t) + TIP_WIDTH)]

    @cached_property
    def plan(self) -> Face:
        face = self._band()
        for sy in (1, -1):  # not mirror(): a mirrored face is flipped and doesn't fuse
            face += self._tip(sy) - self._notch(sy)
        face = face.face() if isinstance(face, Sketch) else face
        if FILLET_R > 0:
            pts = self.corners + [(x, -y) for x, y in self.corners]
            verts = [v for v in face.vertices()
                     if any(math.hypot(v.X - x, v.Y - y) < 1e-4 for x, y in pts)]
            assert len(verts) == len(pts), f"found {len(verts)} of {len(pts)} fillet corners"
            face = fillet(verts, FILLET_R)
        return face.face() if not isinstance(face, Face) else face

    # --- solid -------------------------------------------------------------

    @cached_property
    def part(self) -> Part:
        d = self.d
        big = 4 * d.r_out + 2 * TIP_WIDTH
        base_half = Rectangle(d.x_notch, big, align=(Align.MIN, Align.CENTER))
        tip_half = Pos(d.x_notch, 0) * Rectangle(d.length, big, align=(Align.MIN, Align.CENTER))
        part = extrude(self.plan & base_half, HEIGHT_BACK) + extrude(self.plan & tip_half, HEIGHT_TIP)

        # Ramp: the top face slopes down to the point (a top surface, no overhang).
        slope = math.tan(math.radians(TIP_RAMP_ANGLE))
        x_r = d.length - (HEIGHT_TIP - TIP_RAMP_END_H) / slope
        far = d.length + 1
        wedge = Polygon((x_r, HEIGHT_TIP), (far, HEIGHT_TIP - (far - x_r) * slope),
                        (far, HEIGHT_BACK + 1), (x_r, HEIGHT_BACK + 1), align=None)
        part -= extrude(Plane.XZ * wedge, big, both=True)

        if HOLE != "none":
            depth = HEIGHT_TIP if HOLE == "through" else HOLE_DEPTH
            for sy in (1, -1):
                x, y = self.hole_centre
                slot = Pos(x, sy * y) * Rot(0, 0, -sy * d.angle) * SlotOverall(HOLE_LENGTH, HOLE_WIDTH)
                part -= Pos(0, 0, HEIGHT_TIP - depth) * extrude(slot, depth + 1)
        if self.id_dots:
            pitch = ID_DOT_D * 2
            y = (d.r_in + d.r_out) / 2
            x0 = d.c + d.base_length / 2 - (self.id_dots - 1) * pitch / 2
            for i in range(self.id_dots):
                part -= Pos(x0 + i * pitch, y, HEIGHT_BACK - ID_DOT_DEPTH) * extrude(
                    Circle(ID_DOT_D / 2), ID_DOT_DEPTH + 1)
        return part

    @property
    def taper(self) -> tuple[tuple[float, float], tuple[float, float]]:
        """Upper outer edge's taper: from where it starts to its tangent
        point on the tip's point."""
        d = self.d
        x_t = d.length - TIP_TAPER_LENGTH
        q = (x_t, d.inner_y(x_t) + TIP_WIDTH)
        return q, _tangent_from(q, d.point_centre, TIP_POINT_RADIUS)

    def outer_y(self, x: float) -> float:
        """Tip outer edge, upper arm (straight, then the taper)."""
        (qx, qy), (tx, ty) = self.taper
        if x <= qx:
            return self.d.inner_y(x) + TIP_WIDTH
        return qy + (x - qx) * (ty - qy) / (tx - qx)

    @property
    def hole_centre(self) -> tuple[float, float]:
        """Centred between the tip's edges where it is, taper included."""
        x = self.d.x_shoulder + HOLE_OFFSET
        return (x, (self.d.inner_y(x) + self.outer_y(x)) / 2)

    def hole_wall(self) -> float:
        """Thinnest material between the hole and the outline, in plan."""
        x, y = self.hole_centre
        slot = Pos(x, y) * Rot(0, 0, -self.d.angle) * SlotOverall(HOLE_LENGTH, HOLE_WIDTH)
        return slot.face().outer_wire().distance_to(self.plan.outer_wire())

    @property
    def ramp_start(self) -> float:
        return self.d.length - (HEIGHT_TIP - TIP_RAMP_END_H) / math.tan(math.radians(TIP_RAMP_ANGLE))

    # --- spring ------------------------------------------------------------

    def spring(self, travel: float = SPRING_TRAVEL) -> dict:
        """Half the clip as a beam clamped at the apex (symmetry), loaded
        sideways at the shoulder. Bending energy along the centreline gives
        the force for ``travel``; peak strain at the apex, with the curved-beam
        (Winkler) factor on the inner fibre. Strain doesn't depend on E or on
        the height: only on the plan shape."""
        d = self.d
        xp = d.x_shoulder
        h_back, h_tip = HEIGHT_BACK, HEIGHT_TIP
        integral = 0.0  # integral of (xp - x)^2 / I ds
        n = 400
        for i in range(n):  # curve: apex (th = 0) to the arm (th = 90 deg)
            th = (i + 0.5) / n * math.pi / 2
            w = d.band + APEX_THICKENING * math.cos(th)
            rc = d.r_out - w / 2
            x = d.c - rc * math.cos(th)
            ds = rc * (math.pi / 2) / n
            integral += (xp - x) ** 2 / (h_back * w ** 3 / 12) * ds
        integral += (xp - d.c) ** 3 / 3 / (h_back * d.band ** 3 / 12)  # base arm
        tip_w = TIP_WIDTH * math.cos(math.radians(d.angle))
        integral += (xp - d.x_notch) ** 3 / 3 / (h_tip * tip_w ** 3 / 12)  # notch to load (small)
        force = travel * E_MODULUS / integral  # N
        w0 = d.band + APEX_THICKENING
        m = force * (xp - w0 / 2)  # lever from the apex centreline (x = w0 / 2)
        straight = m * (w0 / 2) / (E_MODULUS * h_back * w0 ** 3 / 12)
        ro, ri = d.r_out, d.r_out - w0
        rn = w0 / math.log(ro / ri)
        e = (ro + ri) / 2 - rn
        k = (rn - ri) * w0 / (6 * e * ri)  # curved inner-fibre stress / straight-beam stress
        return dict(force=force, strain=straight * k, k=k, lever=xp)


class DiffuserClip(Project):
    """U-shaped spring clip holding a light diffuser in its channel."""

    @cached_property
    def clip(self) -> Clip:
        return Clip()

    @cached_property
    def variants(self) -> list[Clip]:
        return [Clip(b, i + 1) for i, b in enumerate(VARIANT_BANDS)]

    @cached_property
    def plate(self) -> list[tuple[str, Part]]:
        """Variants side by side along y, for one print plate."""
        out, y = [], 0.0
        for v in self.variants:
            w = 2 * v.d.r_out
            out.append((f"band_{v.d.band:.1f}", Pos(0, y + w / 2, 0) * v.part))
            y += w + VARIANT_SPACING
        return out

    def build(self) -> Part:
        return self.clip.part

    def extra_parts(self):
        return [(f"band_{v.d.band:.1f}", v.part, 1) for v in self.variants]

    def export(self) -> None:
        super().export()
        mesher = Mesher()
        for name, part in self.plate:
            part.label = name
            mesher.add_shape(part)
        mesher.write(str(self.build_dir / f"{self.name}_plate.3mf"))
        plate = Compound(children=[p for _, p in self.plate])
        export_step(plate, self.build_dir / f"{self.name}_plate.step")
        export_stl(plate, self.build_dir / f"{self.name}_plate.stl")
        print(f"  + {self.name}_plate.3mf/.step/.stl: {', '.join(n for n, _ in self.plate)}")

    # --- checks ------------------------------------------------------------

    def report(self, c: Clip, problems: list[str], label: str) -> None:
        d = c.d
        if d.base_length <= 0:
            problems.append(f"{label}: no base section ({d.base_length:.2f} mm)")
        if d.r_in <= 0:
            problems.append(f"{label}: inner radius {d.r_in:.2f}")
        if d.angle <= 0:
            problems.append(f"{label}: tips point outward ({d.angle:.1f} deg)")
        if d.band - NOTCH_DEPTH < MIN_FEATURE:
            problems.append(f"{label}: {d.band - NOTCH_DEPTH:.2f} mm left at the notch")
        if d.gap < 2 * SPRING_TRAVEL:
            problems.append(f"{label}: tips ({d.gap:.2f} apart) collide before {SPRING_TRAVEL} mm travel")
        x, y = c.hole_centre
        if HOLE != "none":
            wall = c.hole_wall()
            if wall < MIN_FEATURE - 1e-6:
                problems.append(f"{label}: {wall:.2f} mm wall beside the hole (HOLE_OFFSET, "
                                f"TIP_TAPER_LENGTH or the hole size)")
            if x + HOLE_LENGTH / 2 > c.ramp_start:
                problems.append(f"{label}: hole runs into the ramp")
        if c.ramp_start < d.x_shoulder:
            problems.append(f"{label}: ramp starts before the tip section")
        if HEIGHT_TIP > HEIGHT_BACK:
            problems.append(f"{label}: tip taller than the back")

    def check(self) -> None:
        problems: list[str] = []
        d = self.clip.d
        spec = [("BASE_SECTION_LENGTH", BASE_SECTION_LENGTH, d.base_length, 12.0),
                ("BACK_INNER_RADIUS", BACK_INNER_RADIUS, d.r_in, 4.5),
                ("TIP_INWARD_ANGLE", TIP_INWARD_ANGLE, d.angle, 8.0),
                ("TIP_GAP", TIP_GAP, d.gap, 5.0)]
        print(f"clip {d.length:.2f} x {2 * d.r_out:.2f} mm (tips {2 * (d.r_in + TIP_WIDTH):.2f} wide), "
              f"height {HEIGHT_BACK}/{HEIGHT_TIP}, tip gap {d.gap:.2f}")
        for name, value, got, estimate in spec:
            if value is None:
                print(f"  {name} derived: {got:.2f} (spec estimate {estimate})")
        self.report(self.clip, problems, "default")
        for v in [self.clip] + self.variants:
            s = v.spring()
            flag = "  <-- over" if s["strain"] > MAX_STRAIN else ""
            print(f"  band {v.d.band:.1f}: {SPRING_TRAVEL} mm travel at x={s['lever']:.1f} -> "
                  f"peak strain {100 * s['strain']:.2f}% (curved-beam x{s['k']:.2f}), "
                  f"{s['force']:.2f} N per arm at E={E_MODULUS:.0f} MPa{flag}")
            if v is not self.clip:
                self.report(v, problems, f"band {v.d.band}")
        s = self.clip.spring()
        if s["strain"] > MAX_STRAIN:
            b = self.clip.d.band
            while b > MIN_FEATURE and Clip(b).spring()["strain"] > MAX_STRAIN:
                b -= 0.05
            problems.append(f"peak strain {100 * s['strain']:.2f}% > {100 * MAX_STRAIN:.0f}% "
                            f"at {SPRING_TRAVEL} mm: BAND_WIDTH <= {b:.2f}, or lengthen the arms")
        if problems:
            raise CheckFailed("; ".join(problems))

    # --- pictures ----------------------------------------------------------

    def preview(self):
        return [(self.name, self.part, 1.0)] + [(n, Pos(0, 20, 0) * p, 1.0) for n, p in self.plate]

    def renders(self) -> list[Render]:
        return [
            Render("render.svg", self.part, width_px=560),
            Render("render_plate.svg", [p for _, p in self.plate], direction=(0, 0, 1),
                   up=(1, 0, 0), width_px=480),
        ]

    def render(self) -> None:
        super().render()
        self.drawing(self.directory / "drawing.svg")

    def drawing(self, path) -> None:
        """Plan and side view with the main dimensions."""
        c, d = self.clip, self.clip.d
        sh = Sheet(text_h=0.65)
        plan = sh.view(c.part, direction=(0, 0, 1), up=(0, 1, 0), origin=(0, 0))
        side_y = -d.r_out - 11
        side = sh.view(c.part, direction=(0, -1, 0), up=(0, 0, 1), origin=(0, side_y), hidden=True)
        P = lambda x, y: plan.at((x, y, HEIGHT_BACK))
        S = lambda x, z: side.at((x, 0, z))
        f = lambda v: f"{v:.2f}".rstrip("0").rstrip(".")

        sh.title(P(0, d.r_out + 4.2), "Diffuser clip: plan (top)")
        sh.dim(P(0, d.r_out), P(d.length, d.r_out), 3.2, f"overall {f(d.length)}")
        sh.dim(P(d.c, d.r_out), P(d.x_notch, d.r_out), 1.4, f"base {f(d.base_length)}")
        sh.dim(P(d.x_notch, d.r_out + 0.4), P(d.length, d.r_out + 0.4), 1.0, f"tip {f(TIP_SECTION_LENGTH)}")
        sh.dim(P(0, d.r_out), P(0, -d.r_out), -2.0, f"width {f(2 * d.r_out)}", vertical=True)
        sh.dim(P(d.length, d.gap / 2), P(d.length, -d.gap / 2), 2.0, f"gap {f(d.gap)}",
               vertical=True, text_side=-1)
        xm = d.c + d.base_length / 2
        sh.dim(P(xm, -d.r_in), P(xm, -d.r_out), 0, "", vertical=True)
        sh.text(P(xm, -d.r_in + 0.9), f"band {f(d.band)}")
        sh.note(P(d.c - d.r_in * 0.7071, d.r_in * 0.7071), P(d.c + 1.0, 1.2), f"R{f(d.r_in)} inner")
        xh, yh = c.hole_centre
        hole = {"through": "through", "blind": f"blind {f(HOLE_DEPTH)}", "none": "none"}[HOLE]
        sh.note(P(xh, -yh), P(xh - 3.0, -d.r_out - 2.2), f"slot {f(HOLE_LENGTH)}x{f(HOLE_WIDTH)} {hole}",
                anchor="end")
        sh.note(P(d.x_notch + NOTCH_WIDTH / 2, -(d.r_out - NOTCH_DEPTH)), P(d.x_notch - 1.0, -d.r_out - 1.0),
                f"notch {f(NOTCH_WIDTH)} w x {f(NOTCH_DEPTH)} d", anchor="end")
        sh.note(P(d.x_shoulder + 0.8, d.inner_y(d.x_shoulder + 0.8) + TIP_WIDTH), P(d.length + 0.6, d.r_out),
                f"tip width {f(TIP_WIDTH)}")
        v = P(d.x_notch, d.r_in)
        sh.angle(v, -d.angle, 0, 1.3, "")
        sh._line(v, (v[0] + 1.8, v[1]), dash=True)
        a = math.radians(-d.angle / 2)
        sh.note((v[0] + 1.3 * math.cos(a), v[1] + 1.3 * math.sin(a)), P(d.x_notch - 2.5, d.r_in - 2.0),
                f"tip inward {f(d.angle)}°", anchor="end")

        sh.title(S(0, HEIGHT_BACK + 2.4), "side (from -Y)")
        sh.dim(S(0, 0), S(0, HEIGHT_BACK), -1.8, f(HEIGHT_BACK), vertical=True)
        sh.dim(S(d.x_notch + 1.0, 0), S(d.x_notch + 1.0, HEIGHT_TIP), 0, f(HEIGHT_TIP), vertical=True,
               text_side=-1)
        sh.dim(S(d.length, 0), S(d.length, TIP_RAMP_END_H), 2.2, f(TIP_RAMP_END_H), vertical=True,
               text_side=-1)
        r0 = S(c.ramp_start, HEIGHT_TIP)
        sh._line(r0, (r0[0] + 2.8, r0[1]), dash=True)
        sh.angle(r0, -TIP_RAMP_ANGLE, 0, 2.4, f"{f(TIP_RAMP_ANGLE)}°")
        sh.dim(S(0, 0), S(d.length, 0), -1.6, f(d.length), text_side=-1)
        sh.write(path)


if __name__ == "__main__":
    DiffuserClip.main()
