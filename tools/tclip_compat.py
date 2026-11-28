"""Compatibility check: cadlib's T-clip against the reference SKÅDIS T-clip.

Needs the reference clip STL in ref/tclip/ (gitignored: not ours to publish).
Converts it to a solid and compares shapes: cadlib's clip must match it to
the resolution of the STL (MAX_ONLY_*). Then runs the push-in / turn / hold
check with cadlib's clip in cadlib's seat.

The reference itself isn't run through the seat check: booleans between the
faceted mesh solid and the seat's curved surfaces can fail silently (they
returned "no overlap" where point sampling shows ~0.36 mm³), so a matching
shape is the reliable evidence. Exits 1 on failure, 0 (with a note) if the
reference isn't there.

    python tools/tclip_compat.py
"""

import sys
from pathlib import Path

from build123d import Align, Box, BuildPart, Pos, Solid
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeSolid, BRepBuilderAPI_Sewing
from OCP.StlAPI import StlAPI_Reader
from OCP.TopAbs import TopAbs_SHELL
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS, TopoDS_Shape

from cadlib.skadis import TClips, panel, tclip

REF = Path(__file__).resolve().parents[1] / "ref" / "tclip" / "T-Clip for Unpainted Skadis.stl"
# STL resolution: facets lie ~0.002 mm inside the true curved surfaces, which
# over the handle alone adds up to ~0.95 mm³ "only in cadlib".
MAX_ONLY_CADLIB = 1.5  # mm³
MAX_ONLY_REFERENCE = 0.5  # mm³
SHOULDER = 2.81  # reference clip: shoulder above its bounding-box center (measured)


def load_reference(path: Path) -> Solid:
    shape = TopoDS_Shape()
    if not StlAPI_Reader().Read(shape, str(path)):
        raise RuntimeError(f"can't read {path}")
    sew = BRepBuilderAPI_Sewing(1e-4)
    sew.Add(shape)
    sew.Perform()
    shell = TopExp_Explorer(sew.SewedShape(), TopAbs_SHELL).Current()
    solid = Solid(BRepBuilderAPI_MakeSolid(TopoDS.Shell(shell)).Solid())
    if solid.volume < 0:
        solid = Solid(solid.wrapped.Reversed())
    bb = solid.bounding_box()  # to the tclip() frame
    return Pos(-bb.center().X, -(bb.center().Y + SHOULDER), -bb.center().Z) * solid


def main() -> int:
    if not REF.exists():
        print(f"skipped: no reference clip at {REF}")
        return 0
    ref = load_reference(REF)
    ours = tclip()
    only_ours = sum(s.volume for s in (ours - ref).solids())
    only_ref = sum(s.volume for s in (ref - ours).solids())
    shape_ok = only_ours <= MAX_ONLY_CADLIB and only_ref <= MAX_ONLY_REFERENCE
    print(f"shape: only in cadlib {only_ours:.2f} mm³ (max {MAX_ONLY_CADLIB}), only in reference "
          f"{only_ref:.2f} mm³ (max {MAX_ONLY_REFERENCE}), of {ref.volume:.0f}: "
          f"{'match' if shape_ok else 'DIFFERENT'}")

    mount, pos = TClips(), [Pos()]
    with BuildPart() as plate:
        Box(40, 40, 3, align=(Align.CENTER, Align.CENTER, Align.MIN))
        mount.add(pos)
    result = mount.check(plate.part, pos, panel(60, 60))
    print(f"cadlib clip in cadlib seat: {result}")
    ok = shape_ok and result.ok()
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
