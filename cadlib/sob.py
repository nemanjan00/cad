"""Sick of Beige (SoB) standard PCB sizes, by Dangerous Prototypes.

Rounded-rectangle boards with an M3 hole in each corner, so any case made
for a size fits every board of that size. Bus Pirate v3.6+ uses DP6037.

Spec: http://dangerousprototypes.com/docs/Sick_of_Beige_standard_PCB_sizes_v1.0
Numbers cross-checked against the CC0 KiCad footprints in
https://github.com/suf-KiCAD/suf_sob.pretty (all sizes: 3.2 mm holes 4 mm
from each edge, 4 mm corner radius, 1.4 mm clearance around holes).

Coordinates are centered on the board, as in the KiCad footprints.

    board = Board("DP6037")
    with BuildPart() as case:
        ...
        with Locations(*board.hole_locations(z=top)):
            ClearanceHole(screw("M3", 10))
"""

from dataclasses import dataclass
from pathlib import Path

from build123d import (
    BuildPart,
    BuildSketch,
    Circle,
    ExportDXF,
    Locations,
    Mode,
    Part,
    Pos,
    RectangleRounded,
    Sketch,
    Unit,
    extrude,
)

HOLE_D = 3.2  # M3 clearance
HOLE_INSET = 4.0  # hole center to board edge
CORNER_R = 4.0  # concentric with the holes
HOLE_KEEPOUT_D = 6.0  # no copper/parts: room for standoffs and screw heads
EDGE_KEEPOUT = 1.7  # no parts this close to the edge (case clearance)
PCB_THICKNESS = 1.6

SIZES: dict[str, tuple[float, float]] = {
    # squares
    "DP3030": (30, 30),
    "DP4040": (40, 40),
    "DP5050": (50, 50),
    "DP6060": (60, 60),
    "DP7070": (70, 70),
    "DP8080": (80, 80),
    # golden rectangles
    "DP5031": (50, 31),
    "DP6037": (60, 37),
    "DP7043": (70, 43),
    "DP8049": (80, 49),
    "DP9056": (90, 56),  # suf_sob.pretty footprint draws 90 x 58; name and retail listings say 56
    "DP10062": (100, 62),
    # other
    "DP10080": (100, 80),
}


@dataclass(frozen=True)
class Board:
    name: str

    @property
    def size(self) -> tuple[float, float]:
        return SIZES[self.name]

    @property
    def width(self) -> float:
        return self.size[0]

    @property
    def height(self) -> float:
        return self.size[1]

    @property
    def hole_spacing(self) -> tuple[float, float]:
        """Center-to-center distance between holes along X and Y."""
        return self.width - 2 * HOLE_INSET, self.height - 2 * HOLE_INSET

    def hole_locations(self, z: float = 0) -> list[Pos]:
        dx, dy = (s / 2 for s in self.hole_spacing)
        return [Pos(x, y, z) for x in (-dx, dx) for y in (-dy, dy)]

    def outline(self, margin: float = 0) -> Sketch:
        """Board outline, optionally grown by ``margin`` (corner radius grows with it)."""
        with BuildSketch() as sk:
            RectangleRounded(self.width + 2 * margin, self.height + 2 * margin, CORNER_R + margin)
        return sk.sketch

    def plate(self, margin: float = 0, hole_d: float = HOLE_D) -> Sketch:
        """Outline with mounting holes: a laser-cut acrylic case plate (SoB style:
        board sandwiched between two plates on M3 standoffs) or a KiCad outline."""
        with BuildSketch() as sk:
            RectangleRounded(self.width + 2 * margin, self.height + 2 * margin, CORNER_R + margin)
            with Locations(*self.hole_locations()):
                Circle(hole_d / 2, mode=Mode.SUBTRACT)
        return sk.sketch

    def pcb(self, thickness: float = PCB_THICKNESS) -> Part:
        """Blank board as a solid, for fit checks and previews. Bottom face at z=0."""
        with BuildPart() as p:
            extrude(self.plate(), amount=thickness)
        return p.part

    def export_dxf(self, path: str | Path, margin: float = 0, holes: bool = True) -> None:
        """2D DXF in mm, e.g. for KiCad Edge.Cuts (holes=False) or the acrylic shop."""
        shape = self.plate(margin) if holes else self.outline(margin)
        ExportDXF(unit=Unit.MM).add_shape(shape).write(str(path))
