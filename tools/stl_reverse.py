"""Reverse-engineering helper for STL files (see docs/stl-reversing.md).

    python tools/stl_reverse.py info    ref/foo/part.stl
    python tools/stl_reverse.py slice   ref/foo/part.stl --axis z --at 0 -2.1 2.1 [--model mod:func]
    python tools/stl_reverse.py profile ref/foo/part.stl --plane y=4.4 --line z --along x --from -2.4 --to 2.4
    python tools/stl_reverse.py diff    ref/foo/part.stl --model mod:func [--align center]

All coordinates are in the mesh's own frame, or centered with --center.
Outputs (SVG/PNG) go to build/stl_reverse/<stl name>/.
"""

import argparse
import importlib
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from build123d import Pos  # noqa: E402

from cadlib import mesh  # noqa: E402

AXES = {"x": mesh.X, "y": mesh.Y, "z": mesh.Z}


def out_dir(stl: Path) -> Path:
    d = REPO / "build" / "stl_reverse" / stl.stem.replace(" ", "_")
    d.mkdir(parents=True, exist_ok=True)
    return d


def to_png(svg: Path) -> Path | None:
    png = svg.with_suffix(".png")
    try:
        subprocess.run(["rsvg-convert", "-b", "white", "-w", "900", str(svg), "-o", str(png)], check=True)
        return png
    except (FileNotFoundError, subprocess.CalledProcessError):
        return None


def load_model(spec: str):
    """'module.path:function' -> the shape the function returns (no args)."""
    module, func = spec.split(":")
    return getattr(importlib.import_module(module), func)()


def reference(args):
    solid = mesh.load_solid(args.stl)
    if args.center:
        solid = mesh.centered(solid)
    if args.shift:
        solid = Pos(*args.shift) * solid
    return solid


def cmd_info(args):
    m = mesh.Mesh(args.stl)
    lo, hi = m.bbox
    print(f"triangles {len(m.tri)}")
    print(f"bbox min {lo.round(3)} max {hi.round(3)} size {(hi - lo).round(3)} center {((lo + hi) / 2).round(3)}")
    c = m.centered()
    for name, ax in AXES.items():
        print(f"mirror error about the {name} mid-plane: {c.mirror_error(ax):.3f} mm")
    for name, ax in AXES.items():
        lv = m.levels(ax)
        print(f"{name}: {len(lv)} distinct vertex levels (few = flat faces; many = curves/roundings)")
    s = mesh.load_solid(args.stl)
    print(f"as solid: valid {s.is_valid}, volume {s.volume:.2f} mm³")


def cmd_slice(args):
    ref = reference(args)
    model = load_model(args.model) if args.model else None
    ax = AXES[args.axis]
    d = out_dir(args.stl)
    for v in args.at:
        layers = [("reference", mesh.section_edges(ref, ax, v), (0.1, 0.35, 0.9), 0.14)]
        if model is not None:
            layers.append(("model", mesh.section_edges(model, ax, v), (0.85, 0.1, 0.1), 0.07))
        svg = d / f"slice_{args.axis}{v:+.2f}.svg"
        mesh.overlay_svg(svg, layers)
        png = to_png(svg)
        print(f"{svg}" + (f"  ({png.name})" if png else ""))


def cmd_profile(args):
    m = mesh.Mesh(args.stl)
    if args.center:
        m = m.centered()
    pa, pv = args.plane.split("=")
    n = args.steps
    values = [args.start + (args.stop - args.start) * i / (n - 1) for i in range(n)]
    pick = {"max": max, "min": min}[args.pick]
    print(f"section {pa}={pv}: {args.pick} {args.along} along {args.line}")
    for v, r in m.profile(AXES[pa], float(pv), AXES[args.line], AXES[args.along], values, pick):
        print(f"  {args.line}={v:+8.3f}: {args.along}=" + ("-" if r is None else f"{r:.3f}"))


def cmd_diff(args):
    ref = reference(args)
    model = load_model(args.model)
    d = mesh.diff(model, ref)
    mesh.print_diff(d)
    out = out_dir(args.stl)
    for i, eye in enumerate(((25, 15, 40), (-25, -12, -40))):
        svg = out / f"diff_view{i + 1}.svg"
        mesh.diff_svg(svg, model, ref, eye)
        to_png(svg)
        print(svg)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(sp):
        sp.add_argument("stl", type=Path)
        sp.add_argument("--center", action="store_true", help="center the reference on its bounding box")
        sp.add_argument("--shift", type=float, nargs=3, help="then move it by dx dy dz")

    sp = sub.add_parser("info", help="bbox, symmetry, levels, volume")
    sp.add_argument("stl", type=Path)
    sp.set_defaults(func=cmd_info)

    sp = sub.add_parser("slice", help="section outlines (optionally overlaid with a model)")
    common(sp)
    sp.add_argument("--axis", choices=AXES, default="z")
    sp.add_argument("--at", type=float, nargs="+", default=[0.0])
    sp.add_argument("--model", help="module:function returning the model, e.g. cadlib.skadis:tclip")
    sp.set_defaults(func=cmd_slice)

    sp = sub.add_parser("profile", help="measure an edge across a direction")
    common(sp)
    sp.add_argument("--plane", required=True, help="section plane, e.g. y=4.4")
    sp.add_argument("--line", choices=AXES, required=True, help="vary this coordinate")
    sp.add_argument("--along", choices=AXES, required=True, help="report outline position along this")
    sp.add_argument("--from", dest="start", type=float, required=True)
    sp.add_argument("--to", dest="stop", type=float, required=True)
    sp.add_argument("--steps", type=int, default=13)
    sp.add_argument("--pick", choices=("max", "min"), default="max")
    sp.set_defaults(func=cmd_profile)

    sp = sub.add_parser("diff", help="model vs reference: volumes, pieces, views")
    common(sp)
    sp.add_argument("--model", required=True)
    sp.set_defaults(func=cmd_diff)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
