"""Tools for reverse-engineering STL files (see docs/stl-reversing.md).

Two views of a mesh:

- ``Mesh``: the raw triangles (numpy). Fast, exact to the file: sections,
  line crossings, symmetry. Use it to *measure*.
- ``load_solid()``: the mesh sewn into a build123d Solid. Use it to *compare*
  with a model (booleans), but don't trust booleans between a faceted mesh
  and curved surfaces blindly: they can fail silently and return nothing.
  ``sampled_overlap()`` cross-checks with point sampling.
"""

import struct
from collections.abc import Callable, Iterable
from pathlib import Path

import numpy as np
from build123d import Box, Compound, ExportSVG, Location, Pos, Shape, Solid, Vector
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeSolid, BRepBuilderAPI_Sewing
from OCP.StlAPI import StlAPI_Reader
from OCP.TopAbs import TopAbs_SHELL
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS, TopoDS_Shape

X, Y, Z = 0, 1, 2


class Mesh:
    """Raw triangles of a binary STL, optionally shifted (``offset`` is added)."""

    def __init__(self, path: str | Path, offset: tuple[float, float, float] = (0, 0, 0)):
        data = Path(path).read_bytes()
        n = struct.unpack("<I", data[80:84])[0]
        if len(data) != 84 + 50 * n:
            raise ValueError(f"{path}: not a binary STL (ASCII STL: convert it first)")
        dtype = np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")])
        self.tri = np.frombuffer(data[84:], dtype=dtype, count=n)["v"].reshape(-1, 3, 3).astype(float)
        self.tri += np.array(offset, dtype=float)

    @property
    def vertices(self) -> np.ndarray:
        return self.tri.reshape(-1, 3)

    @property
    def bbox(self) -> tuple[np.ndarray, np.ndarray]:
        return self.vertices.min(0), self.vertices.max(0)

    def centered(self) -> "Mesh":
        """Copy shifted so its bounding box is centered on the origin."""
        lo, hi = self.bbox
        m = object.__new__(Mesh)
        m.tri = self.tri - (lo + hi) / 2
        return m

    def section(self, axis: int, value: float) -> np.ndarray:
        """Segments where the mesh crosses the plane coord[axis] = value: (n, 2, 3)."""
        d = self.tri[:, :, axis] - value
        segs = []
        for tr, dd in zip(self.tri, d):
            pts = []
            for i in range(3):
                a, b, da, db = tr[i], tr[(i + 1) % 3], dd[i], dd[(i + 1) % 3]
                if (da < 0) != (db < 0):
                    pts.append(a + da / (da - db) * (b - a))
            if len(pts) == 2:
                segs.append(pts)
        return np.array(segs)

    @staticmethod
    def crossings(segs: np.ndarray, line_axis: int, coord: float, along: int) -> list[float]:
        """Where a line (coord[line_axis] = coord, inside a section) crosses
        the section outline, as coordinates along ``along``. Sorted."""
        out = []
        for p, q in segs:
            a, b = p[line_axis] - coord, q[line_axis] - coord
            if (a < 0) != (b < 0):
                out.append(p[along] + a / (a - b) * (q[along] - p[along]))
        return sorted(out)

    def profile(self, plane_axis: int, plane_value: float, line_axis: int, along: int,
                values: Iterable[float], pick: Callable[[list[float]], float] = max) -> list[tuple[float, float | None]]:
        """Measure an edge profile: in the section plane_axis = plane_value,
        for each value of line_axis, pick() among the outline crossings along
        ``along``. E.g. how a handle's end x changes across the thickness z:
        profile(Y, 4.4, Z, X, zs)."""
        segs = self.section(plane_axis, plane_value)
        out = []
        for v in values:
            hits = self.crossings(segs, line_axis, v, along)
            try:
                out.append((v, pick(hits)))
            except ValueError:
                out.append((v, None))
        return out

    def levels(self, axis: int = Z, decimals: int = 2) -> np.ndarray:
        """Distinct vertex coordinates along an axis (flat parts show their
        faces and edge treatments here)."""
        return np.unique(self.vertices[:, axis].round(decimals))

    def mirror_error(self, axis: int) -> float:
        """How far the mesh is from mirror-symmetric about coord[axis] = 0
        (max distance from mirrored vertices to the nearest vertex)."""
        v = self.vertices
        m = v.copy()
        m[:, axis] *= -1
        sample = m[:: max(1, len(m) // 2000)]
        d = np.sqrt(((sample[:, None, :] - v[None, :: max(1, len(v) // 4000), :]) ** 2).sum(-1)).min(1)
        return float(d.max())


def load_solid(path: str | Path, tolerance: float = 1e-4) -> Solid:
    """STL -> closed build123d Solid (sewn), oriented outward."""
    shape = TopoDS_Shape()
    if not StlAPI_Reader().Read(shape, str(path)):
        raise RuntimeError(f"can't read {path}")
    sew = BRepBuilderAPI_Sewing(tolerance)
    sew.Add(shape)
    sew.Perform()
    shell = TopExp_Explorer(sew.SewedShape(), TopAbs_SHELL).Current()
    solid = Solid(BRepBuilderAPI_MakeSolid(TopoDS.Shell(shell)).Solid())
    if solid.volume < 0:
        solid = Solid(solid.wrapped.Reversed())
    return solid


def centered(shape: Shape) -> Shape:
    """Shape moved so its bounding box is centered on the origin."""
    c = shape.bounding_box().center()
    return Pos(-c.X, -c.Y, -c.Z) * shape


def cut(a: Shape, b: Shape) -> Shape | None:
    """a - b, robust against mesh solids: retries with a fuzzy tolerance when
    OCC returns a null shape. None if it still fails (the caller must not
    read that as "no difference")."""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
    from OCP.collections import List_TopoDS_Shape as TopTools_ListOfShape

    for fuzzy in (0.0, 1e-5, 1e-4, 1e-3):
        op = BRepAlgoAPI_Cut()
        args, tools = TopTools_ListOfShape(), TopTools_ListOfShape()
        args.Append(a.wrapped)
        tools.Append(b.wrapped)
        op.SetArguments(args)
        op.SetTools(tools)
        if fuzzy:
            op.SetFuzzyValue(fuzzy)
        op.Build()
        if op.IsDone() and not op.Shape().IsNull():
            return Compound(op.Shape())
    return None


def diff(model: Shape, reference: Shape) -> dict:
    """Volumes only in the model / only in the reference, with the pieces
    (largest first) so you can see *where* they differ."""
    def pieces(shape: Shape | None) -> list:
        return sorted(shape.solids(), key=lambda s: -s.volume) if shape else []

    a, b = cut(model, reference), cut(reference, model)
    if a is None or b is None:
        raise RuntimeError("boolean against the mesh failed even with fuzzy tolerance: "
                           "compare with slices/profiles instead")
    only_model, only_ref = pieces(a), pieces(b)
    return {
        "model": model.volume, "reference": reference.volume,
        "only_model": sum(s.volume for s in only_model), "only_reference": sum(s.volume for s in only_ref),
        "only_model_pieces": only_model, "only_reference_pieces": only_ref,
    }


def print_diff(d: dict, top: int = 5) -> None:
    print(f"model {d['model']:.2f} mm³, reference {d['reference']:.2f} mm³")
    for key in ("only_model", "only_reference"):
        pcs = d[f"{key}_pieces"]
        print(f"  {key.replace('_', ' ')}: {d[key]:.3f} mm³ in {len(pcs)} pieces")
        for s in pcs[:top]:
            c, bb = s.center(), s.bounding_box()
            print(f"    {s.volume:8.3f} at ({c.X:6.2f}, {c.Y:6.2f}, {c.Z:6.2f})  "
                  f"size {bb.size.X:.2f} x {bb.size.Y:.2f} x {bb.size.Z:.2f}")


def sampled_overlap(a: Shape, b: Shape, region: Box | None = None, n: int = 12) -> float:
    """Overlap volume estimated by point sampling an n^3 grid over ``region``
    (default: the intersection of the bounding boxes). No booleans: use it to
    cross-check an ``a & b`` that came back empty."""
    ba, bb = a.bounding_box(), b.bounding_box()
    lo = Vector(*(max(p, q) for p, q in zip(ba.min, bb.min)))
    hi = Vector(*(min(p, q) for p, q in zip(ba.max, bb.max)))
    if region is not None:
        rb = region.bounding_box()
        lo, hi = rb.min, rb.max
    size = hi - lo
    if min(size.X, size.Y, size.Z) <= 0:
        return 0.0
    hits = 0
    for i in range(n):
        for j in range(n):
            for k in range(n):
                p = lo + Vector(size.X * (i + 0.5) / n, size.Y * (j + 0.5) / n, size.Z * (k + 0.5) / n)
                hits += a.is_inside(p) and b.is_inside(p)
    return hits / n ** 3 * size.X * size.Y * size.Z


def section_edges(shape: Shape, axis: int, value: float, extent: float = 200.0) -> list:
    """Outline edges of a shape cut by the plane coord[axis] = value."""
    size = [extent] * 3
    size[axis] = 0.002
    loc = [0.0] * 3
    loc[axis] = value
    cut = shape & Box(*size).located(Location(tuple(loc)))
    if not cut:
        return []
    normal = Vector(*(1 if i == axis else 0 for i in range(3)))
    return [e for s in cut.solids() for f in s.faces() if abs(f.normal_at().dot(normal)) > 0.99
            and abs((f.center().X, f.center().Y, f.center().Z)[axis] - value) < 0.002 for e in f.edges()]


def overlay_svg(path: str | Path, layers: list[tuple[str, list, tuple[float, float, float], float]]) -> None:
    """Write an SVG of edge layers: (name, edges, rgb 0-1, line weight)."""
    svg = ExportSVG(margin=1)
    for name, edges, color, weight in layers:
        svg.add_layer(name, line_color=color, line_weight=weight)
        if edges:
            svg.add_shape(edges, layer=name)
    svg.write(str(path))


def diff_svg(path: str | Path, model: Shape, reference: Shape, eye: tuple[float, float, float],
             up: tuple[float, float, float] = (0, 1, 0)) -> None:
    """Hidden-line view of the reference (grey) with material only in the
    model (red) and only in the reference (blue)."""
    d = diff(model, reference)
    layers = [("reference", reference.project_to_viewport(eye, viewport_up=up)[0], (0.7, 0.7, 0.7), 0.04)]
    for name, key, color in (("only_model", "only_model_pieces", (0.85, 0.1, 0.1)),
                             ("only_reference", "only_reference_pieces", (0.1, 0.35, 0.9))):
        if d[key]:
            layers.append((name, Compound(children=d[key]).project_to_viewport(eye, viewport_up=up)[0], color, 0.1))
    overlay_svg(path, layers)
