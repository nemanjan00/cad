"""Base class for projects: build, check, export, render, preview.

A project subclasses ``Project`` and implements ``build()``; everything else
has a default. Running the script does the whole pipeline:

    class PenHolder(Project):
        def build(self) -> Part:
            ...
            return part  # in print orientation

    if __name__ == "__main__":
        PenHolder.main()

    python projects/<name>/<name>.py            # check, export to build/<name>/, preview
    python projects/<name>/<name>.py --render   # also write README renders

The project name and directory come from the script's location
(``projects/<name>/<name>.py``). Geometry is built lazily on first access of
``part``, so importing a project module is cheap.
"""

import argparse
import copy
import sys
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

from build123d import Color, Mesher, Part, Shape, export_step
from build123d import export_stl as export_stl_faces

from cadlib import CadlibError
from cadlib.preview import show
from cadlib.render import ISO, render_svg

REPO = Path(__file__).resolve().parents[1]


def export_stl(part: Shape, path: Path) -> None:
    """STL via Mesher: build123d's export_stl meshes faces separately and
    leaves cracks along shared edges (slicers report open edges); Mesher
    gives a watertight mesh. Mesher refuses a non-manifold shape (e.g.
    solids touching along an edge): then the old way, with a warning."""
    mesher = Mesher()
    try:
        mesher.add_shape(part)
    except RuntimeError as e:
        print(f"  warning: {path.name}: Mesher failed ({e}), exported with open edges")
        export_stl_faces(part, path)
        return
    mesher.write(str(path))


def export_3mf(pieces: list[tuple[str, Part, tuple[float, float, float]]], path: Path) -> None:
    """Multi-colour print as one object with a named, coloured part per piece.
    Mesher puts each shape on the plate as an object of its own: a slicer may
    then move them apart, or one gets left out. Here only their assembly is
    on the plate."""
    mesher = Mesher()
    for name, part, rgb in pieces:
        part = copy.copy(part)
        part.label, part.color = name, Color(*rgb)
        mesher.add_shape(part)
    model, still = mesher.model, mesher.wrapper.GetIdentityTransform()
    items = model.GetBuildItems()
    for item in [items.GetCurrent() for _ in iter(items.MoveNext, False)]:
        model.RemoveBuildItem(item)
    assembly = model.AddComponentsObject()
    assembly.SetName(path.stem)
    for mesh in mesher.meshes:
        assembly.AddComponent(mesh, still)
    model.AddBuildItem(assembly, still)
    mesher.write(str(path))


class CheckFailed(CadlibError):
    """Raised from ``Project.check()`` when the design is not usable."""


@dataclass
class Render:
    """One README image, written next to the project's README."""

    file: str
    shapes: Shape | list[Shape]
    direction: tuple[float, float, float] = ISO
    up: tuple[float, float, float] = (0, 0, 1)
    width_px: int = 480
    hidden: bool = False


class Project:
    _file: Path

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        # The defining script, captured at class creation; works however the
        # module was loaded (run as a script, imported, loaded from a spec).
        # Frame 1 is the class body only while Project is the direct base: an
        # intermediate base with its own __init_subclass__ calling super()
        # would shift it by one and must pass the right file itself.
        cls._file = Path(sys._getframe(1).f_globals["__file__"]).resolve()

    def build(self) -> Part:
        """Return the part to export, in print orientation."""
        raise NotImplementedError

    def check(self) -> None:
        """Validate the design; raise CheckFailed to fail the build (and CI)."""

    def preview(self) -> list[tuple[str, Shape, float]]:
        """What to send to the viewer: (name, shape, alpha)."""
        return [(self.name, self.part, 1.0)]

    def renders(self) -> list[Render]:
        """README images. Default: one isometric view of the part."""
        return [Render("render.svg", self.part)]

    def extra_parts(self) -> list[tuple[str, Part, int]]:
        """Separate prints besides the main part (e.g. glue-in hooks):
        (name, part in print orientation, how many). Exported as
        ``<project>_<name>.step/stl``."""
        return []

    def colours(self) -> list[tuple[str, Part, tuple[float, float, float]]]:
        """Multi-colour print: the part split by filament, as (name, piece,
        RGB 0-1). The pieces together make up ``part``. Exported as one
        ``<project>.3mf`` with a named, coloured object per piece; the slicer
        loads them as parts of one object and assigns a filament to each."""
        return []

    def extra_colours(self) -> dict[str, list[tuple[str, Part, tuple[float, float, float]]]]:
        """``colours()`` for the separate prints: {name in extra_parts():
        pieces}. Each is exported as ``<project>_<name>.3mf``."""
        return {}

    @classmethod
    def add_arguments(cls, parser: argparse.ArgumentParser) -> None:
        """Project-specific command-line options (e.g. a name to engrave)."""

    @classmethod
    def from_args(cls, args: argparse.Namespace) -> "Project":
        """Make the project from the parsed options; see add_arguments()."""
        return cls()

    # --- pipeline ---------------------------------------------------------

    @cached_property
    def part(self) -> Part:
        return self.build()

    @property
    def directory(self) -> Path:
        return self._file.parent

    @property
    def name(self) -> str:
        return self.directory.name

    @property
    def build_dir(self) -> Path:
        return REPO / "build" / self.name

    def check_solids(self) -> None:
        """Every exported part must be one solid: anything else is accidental
        loose geometry (e.g. a mount feature placed outside the part)."""
        for name, part in [(self.name, self.part)] + [(f"{self.name}_{n}", p) for n, p, _ in self.extra_parts()]:
            count = len(part.solids())
            if count != 1:
                raise CheckFailed(f"{name} is {count} separate solids, expected 1")

    def export(self) -> None:
        self.build_dir.mkdir(parents=True, exist_ok=True)
        export_step(self.part, self.build_dir / f"{self.name}.step")
        export_stl(self.part, self.build_dir / f"{self.name}.stl")
        for piece, part, count in self.extra_parts():
            export_step(part, self.build_dir / f"{self.name}_{piece}.step")
            export_stl(part, self.build_dir / f"{self.name}_{piece}.stl")
            print(f"  + {count}x {self.name}_{piece}")
        prints = {self.name: self.colours()} | {f"{self.name}_{n}": c for n, c in self.extra_colours().items()}
        for file, colours in prints.items():
            if not colours:
                continue
            export_3mf(colours, self.build_dir / f"{file}.3mf")
            print(f"  + {file}.3mf: {', '.join(p for p, _, _ in colours)}")
        print(f"exported to {self.build_dir}")

    def render(self) -> None:
        # Writes into the project directory: on request only, since a watcher
        # on that directory would otherwise re-run forever.
        for r in self.renders():
            render_svg(r.shapes, self.directory / r.file, r.direction, r.up, r.width_px, r.hidden)
        print(f"rendered to {self.directory}")

    def show(self) -> None:
        items = self.preview()
        show(*[s for _, s, _ in items], names=[n for n, _, _ in items],
             alphas=[a for _, _, a in items])

    @classmethod
    def main(cls, argv: list[str] | None = None) -> None:
        parser = argparse.ArgumentParser(description=cls.__doc__)
        parser.add_argument("--render", action="store_true", help="write README renders")
        parser.add_argument("--no-show", action="store_true", help="don't send to the viewer")
        cls.add_arguments(parser)
        args = parser.parse_args(argv)

        project = cls.from_args(args)
        try:
            project.check_solids()
            project.check()
            project.export()
            if args.render:
                project.render()
        except CheckFailed as e:
            sys.exit(f"{project.name}: check failed: {e}")
        except CadlibError as e:  # e.g. missing font: one clear line, not a traceback
            sys.exit(f"{project.name}: {type(e).__name__}: {e}")
        if not args.no_show:
            project.show()
