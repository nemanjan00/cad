"""Fasteners and fastener cavities tuned for 3D printing.

Geometry and nominal dimensions come from bd_warehouse; this module adds the
printer tolerances from ``cadlib.tolerances`` and short constructors for the
fasteners actually in stock (M2/M3 hex socket screws, hex nuts, heat-set
inserts).

Cavities are build123d part operations: use them inside ``BuildPart`` and
place them with ``Locations``. Like ``build123d.Hole`` they start at the
location and cut along -Z, so locate them on the face the fastener enters.

    with BuildPart() as lid:
        Box(40, 30, 6)
        with Locations((0, 0, 3)):
            ClearanceHole(screw("M3", 10))
"""

from typing import Literal

from bd_warehouse.fastener import (
    CounterSunkScrew,
    HeatSetNut,
    HexNut,
    Screw,
    SocketHeadCapScrew,
)
from build123d import (
    Align,
    BasePartObject,
    BuildPart,
    BuildSketch,
    Mode,
    Plane,
    Rectangle,
    RegularPolygon,
    Solid,
    extrude,
)

from cadlib import tolerances as tol

ScrewKind = Literal["socket", "countersunk"]
Fit = Literal["Close", "Normal", "Loose"]

_SCREW_TYPES = {
    "socket": (SocketHeadCapScrew, "iso4762"),
    "countersunk": (CounterSunkScrew, "iso10642"),  # ISO 10642 starts at M3
}

# Short size names -> bd_warehouse thread designations (coarse pitch).
_THREADS = {"M2": "M2-0.4", "M2.5": "M2.5-0.45", "M3": "M3-0.5"}

# TODO(owner): set to the brand of inserts in stock. Options and sizes:
#   HeatSetNut.types(), HeatSetNut.sizes("<brand>")
INSERT_BRAND = "CNCKitchen"


def _thread(size: str) -> str:
    return _THREADS.get(size, size)


def screw(
    size: str, length: float, kind: ScrewKind = "socket", simple: bool = True,
    mode: Mode = Mode.PRIVATE,
) -> Screw:
    """Hex socket screw, e.g. ``screw("M3", 10)`` or ``screw("M3", 8, "countersunk")``.

    Like ``nut()`` and ``insert()`` it defaults to Mode.PRIVATE, so creating one
    inside BuildPart (e.g. to size a hole) doesn't add it to the part. Pass
    ``mode=Mode.ADD`` to place the fastener itself, e.g. in an assembly.
    """
    cls, iso = _SCREW_TYPES[kind]
    return cls(_thread(size), length, iso, simple=simple, mode=mode)


def nut(size: str, simple: bool = True, mode: Mode = Mode.PRIVATE) -> HexNut:
    """ISO 4032 hex nut, e.g. ``nut("M3")``."""
    return HexNut(_thread(size), "iso4032", simple=simple, mode=mode)


def insert(size: str, brand: str = INSERT_BRAND, mode: Mode = Mode.PRIVATE) -> HeatSetNut:
    """Heat-set insert, size as the vendor names it, e.g. ``insert("M3-0.5-5.7")``."""
    return HeatSetNut(size, brand, mode=mode)


def _depth_or_through(obj, depth: float | None) -> float:
    if depth is not None:
        return depth
    context = BuildPart._get_context(obj)
    if context is None:
        raise ValueError("depth is required outside of BuildPart")
    return 2 * context.max_dimension


_DOWN = Plane.XY.reverse()  # extrude along -Z from the location


class ClearanceHole(BasePartObject):
    """Clearance hole for a screw, with a counterbore (socket head) or a
    countersink (countersunk head) so the head sits flush.

    Args:
        fastener: screw from ``screw()``
        depth: hole depth from the surface; None cuts through the part
        fit: ISO 273 clearance class
        head: cut the head pocket; False for a plain through hole
        extra: diameter adjustment for the shank hole, default from tolerances
        head_extra: diameter adjustment for the head pocket, default from tolerances
    """

    _applies_to = [BuildPart._tag]

    def __init__(
        self,
        fastener: Screw,
        depth: float | None = None,
        fit: Fit = "Normal",
        head: bool = True,
        extra: float | None = None,
        head_extra: float | None = None,
        mode: Mode = Mode.SUBTRACT,
    ):
        extra = tol.CLEARANCE_HOLE if extra is None else extra
        head_extra = tol.SCREW_HEAD if head_extra is None else head_extra
        depth = _depth_or_through(self, depth)

        hole_d = fastener.clearance_hole_diameters[fit] + extra
        hole = Solid.make_cylinder(hole_d / 2, depth, _DOWN)
        if head:
            head_d = fastener.screw_data["dk"] + head_extra
            if isinstance(fastener, CounterSunkScrew):
                # Cone from head diameter at the surface down to the shank hole,
                # plus a short straight section so the head can sink slightly.
                cone_h = (head_d - hole_d) / 2  # 90 degree countersink
                pocket = Solid.make_cylinder(head_d / 2, tol.POCKET_DEPTH, _DOWN).fuse(
                    Solid.make_cone(
                        head_d / 2, hole_d / 2, cone_h,
                        Plane.XY.offset(-tol.POCKET_DEPTH).reverse(),
                    )
                )
            else:
                pocket = Solid.make_cylinder(
                    head_d / 2, fastener.head_height + tol.POCKET_DEPTH, _DOWN
                )
            hole = hole.fuse(pocket)
        super().__init__(part=hole, align=None, mode=mode)


class NutTrap(BasePartObject):
    """Hex pocket for a captive nut. Combine with a ``ClearanceHole`` for the screw.

    Args:
        fastener: nut from ``nut()``
        depth: pocket depth, default nut thickness + POCKET_DEPTH
        side_slot: length of a slot along +X to slide the nut in from the side;
            0 for a pocket loaded from the face
        rotation_deg: rotates the hex (and the slot) around Z
        extra: across-flats adjustment, default from tolerances
    """

    _applies_to = [BuildPart._tag]

    def __init__(
        self,
        fastener: HexNut,
        depth: float | None = None,
        side_slot: float = 0,
        rotation_deg: float = 0,
        extra: float | None = None,
        mode: Mode = Mode.SUBTRACT,
    ):
        extra = tol.NUT_TRAP if extra is None else extra
        depth = fastener.nut_data["m"] + tol.POCKET_DEPTH if depth is None else depth
        flats = fastener.nut_data["s"] + extra

        with BuildSketch(_DOWN) as profile:
            # Corners on X, flats facing +-Y: the slot along X is as wide as the
            # nut across flats, which is what the nut needs to slide in.
            RegularPolygon(flats / 2, 6, major_radius=False)
            if side_slot:
                Rectangle(side_slot, flats, align=(Align.MIN, Align.CENTER))
        pocket = extrude(profile.sketch, amount=depth)
        super().__init__(part=pocket, rotation=(0, 0, rotation_deg), align=None, mode=mode)


class InsertHole(BasePartObject):
    """Hole for a heat-set insert: the vendor's recommended hole diameter for
    printed parts, plus a tolerance.

    Args:
        fastener: insert from ``insert()``
        depth: hole depth, default insert length + INSERT_DEPTH (room for
            displaced plastic); None is not "through" here, pass a number
        extra: diameter adjustment, default from tolerances
    """

    _applies_to = [BuildPart._tag]

    def __init__(
        self,
        fastener: HeatSetNut,
        depth: float | None = None,
        extra: float | None = None,
        mode: Mode = Mode.SUBTRACT,
    ):
        extra = tol.INSERT_HOLE if extra is None else extra
        depth = fastener.nut_data["m"] + tol.INSERT_DEPTH if depth is None else depth
        hole_d = fastener.nut_data["dc"] + extra
        super().__init__(part=Solid.make_cylinder(hole_d / 2, depth, _DOWN), align=None, mode=mode)
