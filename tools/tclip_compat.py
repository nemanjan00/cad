"""Compatibility check: cadlib's T-clip against the reference SKÅDIS T-clip.

Needs the reference clip STL in ref/tclip/ (gitignored: not ours to publish).
Converts it to a solid and compares shapes: cadlib's clip must match it to
the resolution of the STL (MAX_ONLY_*). Volume diffs against a mesh can
miss differences (see docs/stl-reversing.md, step 5): when changing the
clip, also review slice overlays (tools/stl_reverse.py slice ... --model
cadlib.skadis:tclip). Then runs the push-in / turn / hold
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

from cadlib import mesh
from cadlib.skadis import TClips, panel, tclip

REF = Path(__file__).resolve().parents[1] / "ref" / "tclip" / "T-Clip for Unpainted Skadis.stl"
# STL resolution: facets lie ~0.002 mm inside the true curved surfaces, which
# over the clip's curved surfaces adds up to ~1.9 mm³ "only in cadlib".
MAX_ONLY_CADLIB = 2.5  # mm³
MAX_ONLY_REFERENCE = 0.5  # mm³
SHOULDER = 2.81  # reference clip: shoulder above its bounding-box center (measured)


def load_reference(path: Path) -> Solid:
    """Reference clip as a solid, in the tclip() frame (shoulder at y=0)."""
    return Pos(0, -SHOULDER, 0) * mesh.centered(mesh.load_solid(path))


def main() -> int:
    if not REF.exists():
        print(f"skipped: no reference clip at {REF}")
        return 0
    ref = load_reference(REF)
    ours = tclip()
    d = mesh.diff(ours, ref)  # fuzzy booleans: plain ones fail on this mesh
    only_ours, only_ref = d["only_model"], d["only_reference"]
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
