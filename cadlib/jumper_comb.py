"""Jumper-wire comb: holds N Dupont jumper wires side by side at a pitch.

Each wire snaps into a round pocket through a narrower mouth (so it stays
put), with a flared lead-in at the top edge so it self-guides in. The wires
run *through* the comb, along Z; the profile lies in XY, mouths toward +Y.
Prints flat as modelled, no supports.

Ported from the owner's OpenSCAD original
(https://github.com/nemanjan00/jumper-comb, MIT, same author), same
parameters and geometry.

    c = JumperComb(n=6)
    c.part()                       # the comb, z = 0 .. thickness
    box - Pos(x, y, z) * c.slots() # comb slots in any other part (cutter)
"""

from dataclasses import dataclass

from build123d import Circle, Location, Part, Polygon, Pos, Rectangle, RectangleRounded, Sketch, extrude


@dataclass(frozen=True)
class JumperComb:
    n: int = 8  # wires to hold
    pitch: float = 2.54  # centre to centre; 2.54 = Dupont/breadboard
    wire_d: float = 1.6  # wire outer diameter incl. insulation
    clearance: float = 0.2  # radial slack so wires slide, not bind
    mouth_ratio: float = 0.72  # mouth width / wire_d (< 1: snap retention)
    lead_in: float = 0.6  # mouth flare per side at the top edge
    thickness: float = 6.0  # along the wire axis
    bottom_wall: float = 2.0  # below each pocket
    top_wall: float = 1.4  # above each pocket, around the mouth
    side_margin: float = 2.0  # left/right of the outer wires

    @property
    def hole_r(self) -> float:
        return self.wire_d / 2 + self.clearance

    @property
    def mouth_w(self) -> float:
        return self.wire_d * self.mouth_ratio

    @property
    def flare_h(self) -> float:
        """Depth of the lead-in flare below the top edge."""
        return self.lead_in * 1.6

    @property
    def width(self) -> float:
        return (self.n - 1) * self.pitch + 2 * (self.hole_r + self.side_margin)

    @property
    def height(self) -> float:
        return self.bottom_wall + 2 * self.hole_r + self.top_wall

    @property
    def y_centre(self) -> float:
        """Pocket centres, from the bottom edge."""
        return self.bottom_wall + self.hole_r

    def centres(self) -> list[float]:
        """Pocket x positions, from the left edge."""
        x0 = self.hole_r + self.side_margin
        return [x0 + i * self.pitch for i in range(self.n)]

    def slots_profile(self) -> Sketch:
        """The cut-outs in XY (pocket, mouth, flare per wire), in the comb's
        frame: left edge x = 0, bottom edge y = 0, top edge y = height."""
        h, m, f = self.height, self.mouth_w / 2, self.lead_in
        sketch = Sketch()
        for x in self.centres():
            sketch += Pos(x, self.y_centre) * Circle(self.hole_r)
            # mouth: pocket centre up through the top edge (+1 to clear it)
            mouth_h = h - self.y_centre + 1
            sketch += Pos(x, self.y_centre + mouth_h / 2) * Rectangle(2 * m, mouth_h)
            sketch += Pos(x, h) * Polygon((-(m + f), 0), (m + f, 0), (m, -self.flare_h), (-m, -self.flare_h),
                                          align=None)
        return sketch

    def profile(self) -> Sketch:
        r = min(1.2, self.side_margin * 0.8)
        bar = Pos(self.width / 2, self.height / 2) * RectangleRounded(self.width, self.height, r)
        return bar - self.slots_profile()

    def part(self) -> Part:
        """The comb: profile in XY, extruded z = 0 .. thickness."""
        return extrude(self.profile(), amount=self.thickness)

    def slots(self, depth: float | None = None) -> Part:
        """Cutter for comb slots in another part: the cut-outs extruded
        z = -1 .. depth + 1 (default: the comb's thickness), so the wires run
        along Z through a wall whose top edge is at y = height."""
        depth = self.thickness if depth is None else depth
        return extrude(self.slots_profile(), amount=depth + 2).moved(Location((0, 0, -1)))

    def problems(self) -> list[str]:
        """Why this comb won't work, empty if it's fine."""
        out = []
        if self.mouth_w >= self.wire_d:
            out.append(f"mouth {self.mouth_w:.2f} mm not narrower than the {self.wire_d} mm wire: nothing holds it")
        if self.pitch <= 2 * self.hole_r:
            out.append(f"pockets ({2 * self.hole_r:.2f} mm) merge at {self.pitch} mm pitch")
        if self.pitch <= self.mouth_w + 2 * self.lead_in:
            out.append(f"lead-in flares ({self.mouth_w + 2 * self.lead_in:.2f} mm) merge at {self.pitch} mm pitch: "
                       "no teeth at the top edge")
        if self.flare_h >= self.top_wall:
            out.append(f"flare ({self.flare_h:.2f} mm deep) reaches the pocket through a {self.top_wall} mm top wall")
        return out
