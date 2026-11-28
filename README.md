# cad

Personal scratchpad for parametric CAD designs in [build123d](https://github.com/gumyr/build123d):
3D-printed cases for hardware hacking tools, CNC-milled parts, acrylic front panels,
and enclosures around KiCad boards.

## Requirements

- Python **3.13** (build123d's OCP kernel has no 3.14 wheels yet)
- `uv` (only needed to regenerate the lock file)
- KiCad 10 with `kicad-cli` on `PATH` (only for PCB integration)

## Setup

```sh
python3.13 -m venv .venv
.venv/bin/pip install -r requirements.txt
source .venv/bin/activate
```

## Dependencies

- `requirements.in`: top-level dependencies, edited by hand
- `requirements.txt`: fully pinned lock file, generated, never edited by hand

Add or upgrade a dependency:

```sh
$EDITOR requirements.in
uv pip compile requirements.in -o requirements.txt --python-version 3.13
.venv/bin/pip install -r requirements.txt
```

Upgrade everything: add `--upgrade` to the compile command.

## Preview (headless, over SSH)

[ocp_viewer](https://pypi.org/project/ocp-viewer/) runs as a standalone HTTP
server. Scripts push models to it with `show()` and the browser updates live.

1. Forward the port from your workstation:

   ```sh
   ssh -L 3939:localhost:3939 <host>
   ```

2. Start the viewer on the remote host (leave it running):

   ```sh
   python -m ocp_viewer --host 127.0.0.1 --port 3939
   ```

3. Open <http://localhost:3939> locally.

4. Re-run a design on every save:

   ```sh
   watchfiles 'python path/to/design.py' path/to/
   ```

In the design script:

```python
from build123d import *
from ocp_viewer import show

with BuildPart() as part:
    Box(40, 30, 10)

show(part)
```

The camera position is kept between updates.

## Exports

| Target                   | Format | build123d                     |
|--------------------------|--------|-------------------------------|
| 3D printing (slicer)     | STEP / STL / 3MF | `export_step`, `export_stl`, `Mesher` |
| JLCPCB CNC               | STEP   | `export_step`                 |
| Laser-cut acrylic panels | DXF / SVG | `ExportDXF`, `ExportSVG` (shape must lie on the XY plane) |

## KiCad integration

KiCad's `pcbnew` Python module is built against the system Python and can't
share a venv with build123d. Integration goes through `kicad-cli` instead,
which works headless and in CI:

```sh
kicad-cli pcb export step board.kicad_pcb -o board.step   # board + components into build123d (import_step)
kicad-cli pcb export dxf  board.kicad_pcb -l Edge.Cuts -o outline.dxf
```

In the other direction, a build123d DXF export can be imported into KiCad as an `Edge.Cuts` board outline.

## License

[CC0 1.0](LICENSE): public domain. Do whatever you want with it; no credit required.
