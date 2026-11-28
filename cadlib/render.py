"""Line-drawing renders for project READMEs.

Hidden-line-removed SVG via build123d's own projection: no extra
dependencies, identical locally and in Docker/CI, and GitHub shows SVG in
READMEs. A white background keeps it readable in dark mode.

    render_svg(part, "projects/foo/render.svg")
    render_svg([part, board], "...", direction=(1, 0.6, 1.6), up=(0, 1, 0))
"""

import re
from collections.abc import Iterable
from pathlib import Path

from build123d import Compound, ExportSVG, LineType, Shape, Vector

ISO = (-1.0, -1.2, 0.9)  # from front-left, above; for parts in print orientation (Z up)


def render_svg(
    shapes: Shape | Iterable[Shape],
    path: str | Path,
    direction: tuple[float, float, float] = ISO,
    up: tuple[float, float, float] = (0, 0, 1),
    width_px: int = 480,
    hidden: bool = False,
) -> None:
    """Project ``shapes`` as seen from ``direction`` (pointing from the model
    towards the camera) and write an SVG ``width_px`` wide. ``hidden`` adds
    hidden edges as faint dotted lines."""
    shape = shapes if isinstance(shapes, Shape) else Compound(children=list(shapes))
    bb = shape.bounding_box()
    center = bb.center()
    size = max(bb.size.X, bb.size.Y, bb.size.Z)
    eye = center + Vector(*direction).normalized() * size * 3
    visible, hidden_edges = shape.project_to_viewport(eye, viewport_up=up, look_at=center)

    lw = size / 350
    svg = ExportSVG(margin=size / 30)
    svg.add_layer("visible", line_color=(0.16, 0.16, 0.16), line_weight=lw)
    svg.add_shape(visible, layer="visible")
    if hidden:
        svg.add_layer("hidden", line_color=(0.67, 0.67, 0.67), line_weight=lw * 0.6,
                      line_type=LineType.ISO_DOT)
        svg.add_shape(hidden_edges, layer="hidden")
    svg.write(str(path))
    _finish(Path(path), width_px)


def _finish(path: Path, width_px: int) -> None:
    """Pixel size instead of mm (sensible README size) and a white background."""
    # Depends on ExportSVG's exact output; fail loudly if an upgrade changes it.
    text = path.read_text()
    viewbox = re.search(r'viewBox="([^"]+)"', text)
    assert viewbox, f"{path}: no viewBox in ExportSVG output"
    x, y, w, h = map(float, viewbox.group(1).split())
    height_px = round(width_px * h / w)
    text, n_size = re.subn(r'width="[^"]+mm" height="[^"]+mm"',
                           f'width="{width_px}" height="{height_px}"', text, count=1)
    text, n_bg = re.subn(r"(<svg[^>]*>)",
                         rf'\1\n  <rect x="{x}" y="{y}" width="{w}" height="{h}" fill="white" />',
                         text, count=1)
    assert n_size == 1 and n_bg == 1, f"{path}: unexpected ExportSVG output format"
    path.write_text(text)
