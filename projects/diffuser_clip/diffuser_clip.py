"""Diffuser clip: a flat U-shaped spring clip that holds a light diffuser in
its channel by pushing outward.

Rebuilt from photos and estimates of a clear injection-moulded original (no
scan), the way it was most likely modelled:

1. Plan ring: an outer ellipse minus an inner one (not necessarily
   concentric or the same shape, so the band width varies around the ring).
2. Cut at CUT_X, past the ellipse centre: the arms have already curved back
   inward there, which is what makes the tips converge.
3. Extrude, then 4. intersect with a side ellipse (in XZ) through the whole
   part: the top falls in an elliptical arc from the back toward the tips;
   the bottom stays flat on the bed.
5. A box cut from TIP_CUT_X leaves each tip ("the tip that clips in") at a
   constant TIP_HEIGHT, 6. a notch on each arm's outer edge at the step,
   7. an oval hole or dimple in each tip.

Print orientation: plan in XY, the back of the clip at x = 0, the tips at
x = CUT_X, symmetric about y = 0, Z = height.

The ellipses can be given raw (OUTER_A, ...) or fitted to caliper
measurements (MEAS_*): a MEAS_ value that is None leaves its raw parameter
driving. Every [VERIFY] value is an estimate.
"""

import math
from dataclasses import dataclass, replace
from functools import cached_property

import numpy as np
from build123d import *

from cadlib.drawing import CONSTRUCTION, Sheet
from cadlib.project import CheckFailed, Project, Render, export_stl

# --- Caliper measurements (None = the raw parameter below drives) ------------
MEAS_LENGTH = 20.0  # back of the curve to the tip ends -> CUT_X [VERIFY]
MEAS_MAX_WIDTH = 12.5  # outer width at the widest point -> OUTER_B [VERIFY]
MEAS_TIP_GAP = 6.0  # inner gap between the tips at the cut -> OUTER_A [VERIFY]
MEAS_BAND_BACK = 1.8  # band width at the apex -> INNER_A [VERIFY]
MEAS_BAND_SIDE = 1.8  # band width at the widest point (in y) -> INNER_B [VERIFY]
MEAS_HEIGHT_MAX = 7.0  # height in the middle of the length (the tallest point) -> SIDE_B [VERIFY]
MEAS_HEIGHT_AT_STEP = 6.86  # height just before the tip step -> SIDE_A [VERIFY]

# --- Raw construction (used where the MEAS_ value is None; fitted otherwise) -
# Plan ring: ellipses with their long axis along X, the outer one's back at x = 0.
OUTER_A = 12.27  # outer ellipse, half-length along X [VERIFY]
OUTER_B = 6.25  # outer ellipse, half-width along Y [VERIFY]
INNER_A = 10.47  # inner ellipse, half-length [VERIFY]
INNER_B = 4.45  # inner ellipse, half-width [VERIFY]
INNER_OFFSET_X = 0.0  # inner centre minus outer centre, along X (raw only) [VERIFY]
CUT_X = 20.0  # everything past this is cut away; must be past the centre [VERIFY]
# Side profile: ellipse in XZ, its top arc is the clip's top edge.
SIDE_A = 15.01  # half-length along X [VERIFY]
SIDE_B = 7.0  # half-height along Z [VERIFY]
SIDE_CX = None  # centre x; None = middle of the length (CUT_X / 2), tallest there (raw only) [VERIFY]
SIDE_CZ = 0.0  # centre z; 0 = on the bed (raw only) [VERIFY]
HEIGHT_MAX = 10.0  # stock extruded before the side profile; above the tallest point

# --- Tips --------------------------------------------------------------------
TIP_SECTION_LENGTH = 7.0  # TIP_CUT_X = CUT_X - this [VERIFY]
TIP_HEIGHT = 3.0  # constant height of the tip section [VERIFY]
TIP_CUT_SIDES = "both"  # "both", "upper" (+y) or "lower" (-y): which tips get the step [VERIFY]

# --- Notches (at the step, on the arms' outer edges) -------------------------
NOTCH_WIDTH = 0.4  # along X, from TIP_CUT_X toward the tip [VERIFY]
NOTCH_DEPTH = 0.5  # into the band, in Y [VERIFY]

# --- Hole / dimple in each tip -----------------------------------------------
HOLE = "through"  # "through", "blind" (dimple from the top) or "none"
HOLE_LENGTH = 1.6  # along the band [VERIFY]
HOLE_WIDTH = 1.0  # across the band; narrowed (and reported) where the walls would be under MIN_FEATURE [VERIFY]
HOLE_DEPTH = 0.8  # blind only

# --- Spring check ------------------------------------------------------------
SPRING_TRAVEL = 1.5  # inward deflection per side at the notch, must not yield
MAX_STRAIN = 0.025  # peak bending strain allowed at full travel (PETG yields ~4%)
E_MODULUS = 2000.0  # MPa, PETG; for the reported force only

# --- Printing ----------------------------------------------------------------
MIN_FEATURE = 0.4  # nozzle width: smallest wall/feature

# --- Variant plate (stiffness test) ------------------------------------------
VARIANT_BANDS = (1.5, 1.8, 2.1)  # MEAS_BAND_BACK and MEAS_BAND_SIDE for each, refitted
VARIANT_SPACING = 4.0  # gap between clips on the plate
ID_DOT_D = 0.6  # n dots on top of variant n's arm, to tell them apart
ID_DOT_DEPTH = 0.4


# --- Construction values and what they measure -------------------------------

@dataclass(frozen=True)
class Raw:
    outer_a: float = OUTER_A
    outer_b: float = OUTER_B
    inner_a: float = INNER_A
    inner_b: float = INNER_B
    inner_off: float = INNER_OFFSET_X
    cut_x: float = CUT_X
    side_a: float = SIDE_A
    side_b: float = SIDE_B
    side_cx: float | None = SIDE_CX
    side_cz: float = SIDE_CZ

    @property
    def inner_cx(self) -> float:
        return self.outer_a + self.inner_off

    @property
    def cx(self) -> float:
        """Side ellipse centre x."""
        return self.cut_x / 2 if self.side_cx is None else self.side_cx

    @property
    def tip_cut_x(self) -> float:
        return self.cut_x - TIP_SECTION_LENGTH

    def outer_y(self, x: float) -> float:
        return self.outer_b * math.sqrt(max(0.0, 1 - ((x - self.outer_a) / self.outer_a) ** 2))

    def inner_y(self, x: float) -> float:
        return self.inner_b * math.sqrt(max(0.0, 1 - ((x - self.inner_cx) / self.inner_a) ** 2))

    def top_z(self, x: float) -> float:
        """Top edge from the side ellipse (before the tip step)."""
        return self.side_cz + self.side_b * math.sqrt(max(0.0, 1 - ((x - self.cx) / self.side_a) ** 2))

    def measured(self) -> dict[str, float]:
        """What calipers would read on this construction."""
        return dict(
            length=self.cut_x,
            max_width=2 * self.outer_b,
            tip_gap=2 * self.inner_y(self.cut_x),
            band_back=self.inner_cx - self.inner_a,
            band_side=self.outer_b - self.inner_y(self.outer_a),
            height_max=self.top_z(min(max(self.cx, 0.0), self.cut_x)),
            height_at_step=self.top_z(self.tip_cut_x),
        )


# Measurement -> the raw value it frees in the fit.
FIT = {"length": "cut_x", "max_width": "outer_b", "tip_gap": "outer_a", "band_back": "inner_a",
       "band_side": "inner_b", "height_max": "side_b", "height_at_step": "side_a"}
MEASURED = {"length": MEAS_LENGTH, "max_width": MEAS_MAX_WIDTH, "tip_gap": MEAS_TIP_GAP,
            "band_back": MEAS_BAND_BACK, "band_side": MEAS_BAND_SIDE,
            "height_max": MEAS_HEIGHT_MAX, "height_at_step": MEAS_HEIGHT_AT_STEP}


def fit(measured: dict[str, float | None]) -> Raw:
    """Raw construction matching the given measurements (Newton's method on
    the freed raw values, starting from the raw parameters)."""
    targets = {k: v for k, v in measured.items() if v is not None}
    if not targets:
        return Raw()
    names = [FIT[k] for k in targets]
    raw = Raw()

    def residual(r: Raw) -> np.ndarray:
        m = r.measured()
        return np.array([m[k] - v for k, v in targets.items()])

    for _ in range(60):
        f = residual(raw)
        if np.max(np.abs(f)) < 1e-10:
            return raw
        x = np.array([getattr(raw, n) for n in names])
        jac = np.empty((len(f), len(x)))
        for j, n in enumerate(names):
            h = 1e-6 * max(1.0, abs(x[j]))
            jac[:, j] = (residual(replace(raw, **{n: x[j] + h})) - f) / h
        step = np.linalg.solve(jac, -f)
        step *= min(1.0, 2.0 / max(np.max(np.abs(step)), 1e-12))  # at most 2 mm per iteration
        raw = replace(raw, **dict(zip(names, x + step)))
    bad = {k: round(v, 4) for k, v in zip(targets, residual(raw))}
    raise CheckFailed(f"can't fit the ellipses to the measurements (left over: {bad})")


class Clip:
    """Geometry of one clip. ``band`` overrides both band measurements."""

    def __init__(self, band: float | None = None, id_dots: int = 0):
        m = dict(MEASURED)
        if band is not None:
            m["band_back"] = m["band_side"] = band
        self.r = fit(m)
        self.band = band
        self.id_dots = id_dots

    @property
    def tip_sides(self) -> list[int]:
        return {"both": [1, -1], "upper": [1], "lower": [-1]}[TIP_CUT_SIDES]

    # --- plan --------------------------------------------------------------

    @cached_property
    def ring(self) -> Face:
        """Steps 1-2: outer ellipse minus inner, cut open at CUT_X."""
        r = self.r
        outer = Pos(r.outer_a, 0) * Ellipse(r.outer_a, r.outer_b)
        inner = Pos(r.inner_cx, 0) * Ellipse(r.inner_a, r.inner_b)
        keep = Pos(-1, 0) * Rectangle(r.cut_x + 1, 4 * r.outer_b, align=(Align.MIN, Align.CENTER))
        return ((outer - inner) & keep).face()

    def _notch(self, sy: int) -> Face:
        r = self.r
        x0 = r.tip_cut_x
        y0 = r.outer_y(x0 + NOTCH_WIDTH / 2) - NOTCH_DEPTH
        return Pos(x0, sy * (y0 + r.outer_b) / 2 + sy * 0.5) * Rectangle(
            NOTCH_WIDTH, r.outer_b - y0 + 1, align=(Align.MIN, Align.CENTER))

    @cached_property
    def plan(self) -> Face:
        """Ring with the notches (step 6: full height, so cut in plan)."""
        face = self.ring
        for sy in (1, -1):
            face -= self._notch(sy)
        return face.face()

    # --- solid -------------------------------------------------------------

    @cached_property
    def part(self) -> Part:
        r = self.r
        big = 4 * r.outer_b
        part = extrude(self.plan, HEIGHT_MAX)  # step 3
        side = Plane.XZ * Pos(r.cx, r.side_cz) * Ellipse(r.side_a, r.side_b)
        part &= extrude(side, big, both=True)  # step 4
        for sy in self.tip_sides:  # step 5
            box = Box(r.cut_x - r.tip_cut_x + 1, big, HEIGHT_MAX, align=(Align.MIN, Align.MIN, Align.MIN))
            part -= Pos(r.tip_cut_x, 0 if sy > 0 else -big, TIP_HEIGHT) * box
        if HOLE != "none":  # step 7
            for sy in (1, -1):
                x, y, angle = self.hole_at(sy)
                slot = Pos(x, y) * Rot(0, 0, angle) * SlotOverall(HOLE_LENGTH, self.hole_width)
                z = -1 if HOLE == "through" else self.tip_top(sy, x) - HOLE_DEPTH
                part -= Pos(0, 0, z) * extrude(slot, HEIGHT_MAX + 2)
        if self.id_dots:
            pitch = ID_DOT_D * 2
            xc = r.outer_a
            y = (r.outer_y(xc) + r.inner_y(xc)) / 2
            for i in range(self.id_dots):
                x = xc + (i - (self.id_dots - 1) / 2) * pitch
                part -= Pos(x, y, r.top_z(x) - ID_DOT_DEPTH) * extrude(Circle(ID_DOT_D / 2), HEIGHT_MAX)
        return part

    def tip_top(self, sy: int, x: float) -> float:
        return TIP_HEIGHT if sy in self.tip_sides else self.r.top_z(x)

    def hole_at(self, sy: int) -> tuple[float, float, float]:
        """Hole centre (x, y) and direction (deg): middle of the tip section
        past the notch, centred across the band, along the band."""
        r = self.r
        x = (r.tip_cut_x + NOTCH_WIDTH + r.cut_x) / 2
        mid = lambda x: (r.outer_y(x) + r.inner_y(x)) / 2
        h = 0.01
        angle = math.degrees(math.atan2(mid(x + h) - mid(x - h), 2 * h))
        return x, sy * mid(x), sy * angle

    def hole_wall(self, width: float | None = None) -> float:
        """Thinnest material between a hole and the outline, in plan."""
        x, y, angle = self.hole_at(1)
        slot = Pos(x, y) * Rot(0, 0, angle) * SlotOverall(HOLE_LENGTH, width or self.hole_width)
        return slot.face().outer_wire().distance_to(self.plan.outer_wire())

    @cached_property
    def hole_width(self) -> float:
        """HOLE_WIDTH, narrowed until the walls beside it are MIN_FEATURE
        (the slot runs along the band, so the wall grows 1:1 with the
        half-width it loses)."""
        w = HOLE_WIDTH
        for _ in range(5):
            short = MIN_FEATURE - self.hole_wall(w)
            if short <= 1e-4:
                break
            w -= 2 * short + 1e-3
        return w

    # --- band and spring ---------------------------------------------------

    @cached_property
    def stations(self) -> dict[str, np.ndarray]:
        """The band's centreline from the apex along the upper arm to the cut:
        each outer-edge point paired with its nearest inner-edge point;
        width = their distance, centre = their midpoint, height from the side
        ellipse. Ordered from the apex."""
        r = self.r
        t = np.linspace(np.pi, 0, 500)
        o = np.stack([r.outer_a + r.outer_a * np.cos(t), r.outer_b * np.sin(t)], 1)
        o = o[o[:, 0] <= r.cut_x]
        u = np.linspace(np.pi, 0, 6000)
        inner = np.stack([r.inner_cx + r.inner_a * np.cos(u), r.inner_b * np.sin(u)], 1)
        seg_a, seg_b = inner[:-1], inner[1:]
        d = seg_b - seg_a
        near = np.empty_like(o)
        for i, p in enumerate(o):  # nearest point on the inner polyline
            s = np.clip(np.einsum("ij,ij->i", p - seg_a, d) / np.einsum("ij,ij->i", d, d), 0, 1)
            q = seg_a + d * s[:, None]
            near[i] = q[np.argmin(np.einsum("ij,ij->i", q - p, q - p))]
        c = (o + near) / 2
        w = np.linalg.norm(o - near, axis=1)
        h = np.array([min(r.top_z(x), HEIGHT_MAX) for x in c[:, 0]])
        return dict(c=c, w=w, h=h)

    def spring(self, travel: float = SPRING_TRAVEL) -> dict:
        """Half the clip as a curved beam clamped at the apex (symmetry),
        pushed sideways at the notch on its centreline. Width and height
        vary along it; bending energy gives the force, strain per station
        includes the curved-beam (Winkler) factor on the inner fibre."""
        r, st = self.r, self.stations
        c, w, h = st["c"], st["w"], st["h"]
        xp, xe = r.tip_cut_x, r.cut_x
        seg = np.diff(c, axis=0)
        ds = np.linalg.norm(seg, axis=1)
        theta = np.unwrap(np.arctan2(seg[:, 1], seg[:, 0]))
        mid = (c[:-1] + c[1:]) / 2
        wm, hm = (w[:-1] + w[1:]) / 2, (h[:-1] + h[1:]) / 2
        on = mid[:, 0] < xp  # load at the notch: no bending past it
        inertia = hm * wm ** 3 / 12
        arm = np.where(on, xp - mid[:, 0], 0.0)
        j = np.sum(arm ** 2 / inertia * ds)
        je = np.sum(arm * (xe - mid[:, 0]) / inertia * ds)  # tip end deflection (Maxwell)
        kappa = np.abs(np.gradient(theta, np.cumsum(ds)))
        k = np.ones_like(wm)
        curved = kappa * wm > 1 / 50
        rho = 1 / np.maximum(kappa[curved], 1e-9)
        ri, ro = rho - wm[curved] / 2, rho + wm[curved] / 2
        rn = wm[curved] / np.log(ro / ri)
        k[curved] = (rn - ri) * wm[curved] / (6 * (rho - rn) * ri)
        strain = travel * arm * (wm / 2) * k / (inertia * j)
        i = int(np.argmax(strain))
        s_from_apex = float(np.sum(ds[:i]) + ds[i] / 2)
        return dict(force=travel * E_MODULUS / j, strain=float(strain[i]), k=float(k[i]),
                    at=(float(mid[i, 0]), float(mid[i, 1])), s=s_from_apex,
                    tip_travel=travel * je / j)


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
            w = 2 * v.r.outer_b
            out.append((f"band_{v.band:.1f}", Pos(0, y + w / 2, 0) * v.part))
            y += w + VARIANT_SPACING
        return out

    def build(self) -> Part:
        return self.clip.part

    def extra_parts(self):
        return [(f"band_{v.band:.1f}", v.part, 1) for v in self.variants]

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

    def problems(self, c: Clip, label: str) -> list[str]:
        r, out = c.r, []
        if r.cut_x <= r.outer_a:
            out.append(f"{label}: CUT_X {r.cut_x:.2f} isn't past the ellipse centre ({r.outer_a:.2f})")
        if r.cut_x >= r.inner_cx + r.inner_a:
            out.append(f"{label}: the cut misses the inner ellipse, the U isn't open")
        if r.tip_cut_x <= r.outer_a:
            out.append(f"{label}: the tip step is before the widest point")
        band_min = float(np.min(c.stations["w"]))
        if band_min < MIN_FEATURE:
            out.append(f"{label}: band {band_min:.2f} mm at its thinnest")
        at_cut = r.outer_y(r.cut_x) - r.inner_y(r.cut_x)
        if at_cut < MIN_FEATURE:
            out.append(f"{label}: band {at_cut:.2f} mm at the cut")
        xn = r.tip_cut_x + NOTCH_WIDTH / 2
        in_notch = r.outer_y(xn) - NOTCH_DEPTH - r.inner_y(xn)
        if in_notch < MIN_FEATURE:
            out.append(f"{label}: {in_notch:.2f} mm left at the notch")
        if NOTCH_WIDTH < MIN_FEATURE:
            out.append(f"{label}: notch {NOTCH_WIDTH} mm wide")
        if TIP_HEIGHT < MIN_FEATURE:
            out.append(f"{label}: tip height {TIP_HEIGHT}")
        low = min(r.top_z(0.0), r.top_z(r.tip_cut_x))  # the arc is lowest at an end of the span
        if low < TIP_HEIGHT:
            out.append(f"{label}: the side ellipse is {low:.2f} high before the step (back "
                       f"{r.top_z(0.0):.2f}, step {r.top_z(r.tip_cut_x):.2f}), under TIP_HEIGHT {TIP_HEIGHT}")
        end = r.top_z(r.cut_x)
        if c.tip_sides and end < TIP_HEIGHT:
            out.append(f"{label}: the side ellipse drops to {end:.2f} at the tip end, under TIP_HEIGHT "
                       f"{TIP_HEIGHT}: the tip isn't flat (a longer SIDE_A, or a lower TIP_HEIGHT)")
        if len(c.tip_sides) < 2 and end < MIN_FEATURE:
            out.append(f"{label}: the uncut tip ends {end:.2f} high")
        if HEIGHT_MAX < r.side_cz + r.side_b:
            out.append(f"{label}: HEIGHT_MAX {HEIGHT_MAX} flattens the top ({r.side_cz + r.side_b:.2f})")
        if HOLE != "none":
            wall = c.hole_wall()
            if wall < MIN_FEATURE - 1e-3 or c.hole_width < MIN_FEATURE:
                out.append(f"{label}: no room for the hole ({c.hole_width:.2f} wide, {wall:.2f} mm walls)")
            if HOLE == "blind" and min(c.tip_top(s, c.hole_at(s)[0]) for s in (1, -1)) - HOLE_DEPTH < MIN_FEATURE:
                out.append(f"{label}: blind hole leaves under {MIN_FEATURE} mm floor")
        s = c.spring()
        gap = 2 * r.inner_y(r.cut_x)
        if gap < 2 * s["tip_travel"]:
            out.append(f"{label}: tips ({gap:.2f} apart) collide: each moves {s['tip_travel']:.2f} "
                       f"at {SPRING_TRAVEL} mm travel")
        return out

    def check(self) -> None:
        r = self.clip.r
        f = lambda v: f"{v:.2f}"
        print(f"outer ellipse A {f(r.outer_a)} B {f(r.outer_b)}; inner A {f(r.inner_a)} B {f(r.inner_b)} "
              f"offset {f(r.inner_off)}; cut {f(r.cut_x)}, step {f(r.tip_cut_x)}")
        print(f"side ellipse A {f(r.side_a)} B {f(r.side_b)} centre ({f(r.cx)}, {f(r.side_cz)})")
        xw = r.outer_a
        print(f"  tip gap {f(2 * r.inner_y(r.cut_x))}; band apex {f(r.measured()['band_back'])}, "
              f"widest {f(r.outer_b - r.inner_y(xw))}, cut {f(r.outer_y(r.cut_x) - r.inner_y(r.cut_x))} (in y)")
        print(f"  height apex {f(r.top_z(0))}, middle {f(r.top_z(r.cx))}, widest {f(r.top_z(xw))}, step {f(r.top_z(r.tip_cut_x))}, "
              f"tip {TIP_HEIGHT} ({TIP_CUT_SIDES}), ellipse at the cut {f(r.top_z(r.cut_x))}")
        for k, v in MEASURED.items():
            if v is None:
                print(f"  {k} from raw parameters: {f(r.measured()[k])}")
        problems = self.problems(self.clip, "default")
        for v in [self.clip] + self.variants:
            s = v.spring()
            name = "default" if v is self.clip else f"band {v.band:.1f}"
            flag = "  <-- over" if s["strain"] > MAX_STRAIN else ""
            print(f"  {name}: {SPRING_TRAVEL} mm at the notch -> peak strain {100 * s['strain']:.2f}% "
                  f"at ({s['at'][0]:.1f}, {s['at'][1]:.1f}), {s['s']:.1f} mm from the apex "
                  f"(curved-beam x{s['k']:.2f}); {s['force']:.2f} N per arm; tip end moves "
                  f"{s['tip_travel']:.2f}{flag}")
            if HOLE != "none" and v.hole_width < HOLE_WIDTH:
                print(f"    hole narrowed to {v.hole_width:.2f} (HOLE_WIDTH {HOLE_WIDTH}) for "
                      f"{MIN_FEATURE} mm walls")
            if v is not self.clip:
                problems += self.problems(v, name)
        s = self.clip.spring()
        if s["strain"] > MAX_STRAIN:
            b = MEASURED["band_back"] or self.clip.r.measured()["band_back"]
            while b > MIN_FEATURE and Clip(b).spring()["strain"] > MAX_STRAIN:
                b -= 0.05
            problems.append(f"peak strain {100 * s['strain']:.2f}% > {100 * MAX_STRAIN:.0f}% at "
                            f"{SPRING_TRAVEL} mm: bands <= {b:.2f}, or a longer ring")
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
        """Plan and side view, main dimensions, the ellipses as construction lines."""
        c, r = self.clip, self.clip.r
        sh = Sheet(text_h=0.65)
        plan = sh.view(c.part, direction=(0, 0, 1), up=(0, 1, 0), origin=(0, 0))
        side_y = -r.outer_b - 9 - (r.side_cz + r.side_b)  # clear of the plan notes, whatever the height
        side = sh.view(c.part, direction=(0, -1, 0), up=(0, 0, 1), origin=(0, side_y))
        P = lambda x, y: plan.at((x, y, 0))
        S = lambda x, z: side.at((x, 0, z))
        f = lambda v: f"{v:.2f}".rstrip("0").rstrip(".")
        ellipse = lambda view, cx, cy, a, b, t0=0, t1=2 * math.pi: [
            view(cx + a * math.cos(t0 + (t1 - t0) * i / 120), cy + b * math.sin(t0 + (t1 - t0) * i / 120))
            for i in range(121)]

        # Plan: construction
        sh.polyline(ellipse(P, r.outer_a, 0, r.outer_a, r.outer_b), CONSTRUCTION, dash=True)
        sh.polyline(ellipse(P, r.inner_cx, 0, r.inner_a, r.inner_b), CONSTRUCTION, dash=True)
        sh.cross(P(r.outer_a, 0), colour=CONSTRUCTION)
        for x, label in ((r.cut_x, "CUT_X"), (r.tip_cut_x, "TIP_CUT_X")):
            sh.line(P(x, -r.outer_b - 0.6), P(x, r.outer_b + 0.6), CONSTRUCTION, dash=True)
            sh.text(P(x, -r.outer_b - 1.5), label, colour=CONSTRUCTION)
        sh.note(P(r.outer_a + r.outer_a * math.cos(2.2), r.outer_b * math.sin(2.2)),
                P(r.outer_a - 6.5, r.outer_b + 2.2),
                f"outer ellipse A {f(r.outer_a)} B {f(r.outer_b)}", anchor="end")
        t = 2.0
        sh.note(P(r.inner_cx + r.inner_a * math.cos(t), r.inner_b * math.sin(t)),
                P(r.outer_a - 1.0, 1.8), f"inner A {f(r.inner_a)} B {f(r.inner_b)}"
                + (f" offset {f(r.inner_off)}" if r.inner_off else ""))

        # Plan: dimensions
        sh.title(P(0, r.outer_b + 6.0), "Diffuser clip: plan (top)")
        sh.dim(P(0, r.outer_b), P(r.cut_x, r.outer_b), 4.0, f"length {f(r.cut_x)}")
        y_tip = r.outer_y(r.tip_cut_x)
        sh.dim(P(r.tip_cut_x, y_tip), P(r.cut_x, y_tip), r.outer_b - y_tip + 1.6,
               f"tip {f(TIP_SECTION_LENGTH)}")
        sh.dim(P(r.outer_a, r.outer_b), P(r.outer_a, -r.outer_b), -r.outer_a - 2.0,
               f"width {f(2 * r.outer_b)}", vertical=True)
        gap = r.inner_y(r.cut_x)
        sh.dim(P(r.cut_x, gap), P(r.cut_x, -gap), 2 * r.outer_a - r.cut_x + 1.2, f"gap {f(2 * gap)}",
               vertical=True, text_side=-1)  # clear of the outer construction ellipse
        bb = r.measured()["band_back"]
        sh.dim(P(0, 0), P(bb, 0), 0, "")
        sh.text(P(bb + 0.6, -0.25), f"band {f(bb)}", anchor="start")
        yi = r.inner_y(r.outer_a)
        sh.dim(P(r.outer_a + 1.2, -yi), P(r.outer_a + 1.2, -r.outer_b), 0, "", vertical=True)
        sh.text(P(r.outer_a + 1.2, -yi + 0.9), f"band {f(r.outer_b - yi)}")
        xh, yh, _ = c.hole_at(-1)
        hole = {"through": "through", "blind": f"blind {f(HOLE_DEPTH)}", "none": "none"}[HOLE]
        sh.note(P(xh, yh), P(xh - 4.5, -r.outer_b - 3.6), f"slot {f(HOLE_LENGTH)}x{f(c.hole_width)} {hole}",
                anchor="end")
        xn = r.tip_cut_x + NOTCH_WIDTH / 2
        sh.note(P(xn, -(r.outer_y(xn) - NOTCH_DEPTH)), P(xn - 4.0, -r.outer_b - 2.4),
                f"notch {f(NOTCH_WIDTH)} w x {f(NOTCH_DEPTH)} d", anchor="end")

        # Side: construction
        x0, x1 = -1.0, r.cut_x + 3
        x0, x1 = max(x0, r.cx - r.side_a), min(x1, r.cx + r.side_a)
        t0 = math.acos(max(-1, min(1, (x1 - r.cx) / r.side_a)))
        t1 = math.acos(max(-1, min(1, (x0 - r.cx) / r.side_a)))
        sh.polyline(ellipse(S, r.cx, r.side_cz, r.side_a, r.side_b, t0, t1), CONSTRUCTION, dash=True)
        sh.cross(S(r.cx, r.side_cz), colour=CONSTRUCTION)
        sh.line(S(r.cx, r.side_cz), S(r.cx, r.side_cz + r.side_b), CONSTRUCTION, dash=True)
        sh.text(S(r.cx, min(r.side_cz, 0) - 1.6),
                f"side ellipse centre ({f(r.cx)}, {f(r.side_cz)}), A {f(r.side_a)} B {f(r.side_b)}",
                colour=CONSTRUCTION)

        # Side: dimensions
        top = r.top_z(r.cx)
        sh.title(S(0, top + 2.4), "side (from -Y)")
        sh.dim(S(0, 0), S(0, r.top_z(0)), -1.8, f(r.top_z(0)), vertical=True)
        sh.dim(S(r.cx, 0), S(r.cx, top), 0, "", vertical=True)
        sh.text(S(r.cx + 0.4, top * 0.45), f"max {f(top)}", anchor="start")
        hs = r.top_z(r.tip_cut_x)
        sh.dim(S(r.tip_cut_x, 0), S(r.tip_cut_x, hs), -1.2, f(hs), vertical=True)
        tip_h = TIP_HEIGHT if c.tip_sides else r.top_z(r.cut_x)
        sh.dim(S(r.cut_x, 0), S(r.cut_x, tip_h), 4.0, f(tip_h), vertical=True, text_side=-1)
        sh.dim(S(r.tip_cut_x, hs), S(r.cut_x, hs), 1.2, f"tip {f(TIP_SECTION_LENGTH)}")
        sh.write(path)


if __name__ == "__main__":
    DiffuserClip.main()
