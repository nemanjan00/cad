# cad

Personal scratchpad for parametric CAD designs in [build123d](https://github.com/gumyr/build123d):
3D-printed cases for hardware hacking tools, CNC-milled parts, acrylic front panels,
and enclosures around KiCad boards.

## Requirements

- Python **3.13** (build123d's OCP kernel has no 3.14 wheels yet)
- `uv` (only needed to regenerate the lock file)
- KiCad 10 with `kicad-cli` on `PATH` (only for PCB integration)
- Noto Sans and fontconfig (for engraved text: `noto-fonts` on Arch,
  `fonts-noto-core` on Debian/Ubuntu); a missing font is an error

## Setup

```sh
python3.13 -m venv .venv
.venv/bin/pip install -r requirements.txt
source .venv/bin/activate
```

This also installs the repo's own `cadlib` package in editable mode, so designs
can `import cadlib` from anywhere.

## Layout

```
cadlib/          shared library (installable package, see pyproject.toml)
  fasteners.py   screws, nuts, heat-set inserts and their cavities
  tolerances.py  printer/material fit adjustments; the one place to tune
  preview.py     show() that's a no-op when the viewer isn't running
  project.py     Project base class: build/check/export/render/preview pipeline
  render.py      SVG line-drawing renders for READMEs
  drawing.py     dimensioned plan/side drawings as SVG (dimensions, angles, notes)
  fonts.py       font name -> file, error if missing (no silent fallback)
  mesh.py        STL reverse-engineering helpers (sections, profiles, diffs)
  coins.py       coin dimensions (RSD), shared by the coin projects
  tins.py        Altoids-size mint tin: outside shape, holder pockets, insert outlines
  screw_case.py  round knurled case with a screw-on lid: base, lid, title, thread checks
  jumper_comb.py comb for Dupont jumper wires: the comb, or its slots as a cutter
tools/           stl_reverse.py (inspect/slice/measure/diff an STL), tclip_compat.py,
                 skadis_drawing.py (writes docs/skadis.svg)
docs/            stl-reversing.md: how to rebuild an STL as a parametric model;
                 skadis.svg: SKÅDIS reference drawing (generated)
  sob.py         Sick of Beige standard PCB sizes (outlines, holes, DXF)
  skadis.py      IKEA SKÅDIS pegboard grid and hooks
projects/<name>/ one directory per project: <name>.py + README.md; exports to build/<name>/
build/           generated STEP/STL output (gitignored)
site/            gallery website generator (cad.nemanja.top), see site/README.md
scans/           raw 3D scans from a Creality Pika (gitignored, create it yourself)
```

## Fasteners

Thin layer over [bd_warehouse](https://github.com/gumyr/bd_warehouse) that adds
printer tolerances. Cavities work like `build123d.Hole`: place them with
`Locations` on the face the fastener enters; they cut along -Z.

```python
from build123d import *
from cadlib.fasteners import ClearanceHole, InsertHole, NutTrap, insert, nut, screw

with BuildPart() as part:
    Box(40, 20, 10)
    with Locations((-10, 0, 5)):
        ClearanceHole(screw("M3", 12))                 # counterbored for the head
    with Locations((0, 0, 5)):
        ClearanceHole(screw("M3", 8, "countersunk"))   # countersunk, ISO 10642
    with Locations((10, 0, 5)):
        InsertHole(insert("M3-0.5-5.7"))               # heat-set insert
    with Locations(Rot(180, 0, 0) * Pos(-10, 0, 5)):   # bottom face, cutting up
        NutTrap(nut("M3"), side_slot=8)                # nut slides in from +X
```

Every cavity takes `extra=` to override the tolerance for one feature.

### Calibrating tolerances

The values in `cadlib/tolerances.py` are uncalibrated starting points. Print the
test plate and copy the best-fitting values back:

```sh
python projects/fastener_test/fastener_test.py   # -> build/fastener_test/*.step, *.stl
```

## Sick of Beige boards

[Sick of Beige](http://dangerousprototypes.com/docs/Sick_of_Beige_standard_PCB_sizes_v1.0)
(Dangerous Prototypes) standard PCB sizes: rounded rectangles with an M3 hole
4 mm in from each corner. Bus Pirate v3.6+ uses DP6037. Design a KiCad board to
a SoB size and every case for that size fits it.

```python
from cadlib.sob import Board

board = Board("DP6037")                       # 60 x 37 mm
board.hole_locations(z=10)                    # -> Locations for screws/standoffs
board.pcb()                                   # blank 1.6 mm board for fit checks
board.export_dxf("edge.dxf", holes=False)     # KiCad Edge.Cuts outline
board.export_dxf("plate.dxf", margin=2)       # acrylic plate for the laser shop
```

Sizes: DP3030, DP4040, DP5050, DP6060, DP7070, DP8080, DP5031, DP6037,
DP7043, DP8049, DP9056, DP10062, DP10080.

## Screw cases

A round, knurled case with a screw-on lid. `ScrewCase` makes the base and the
lid; cut your own pockets into the base. First user: `projects/sma_cal_case`.

```python
from cadlib.screw_case import ScrewCase

case = ScrewCase(neck_r=20, base_h=15, room=25)  # pockets within neck_r, 25 mm above the base's top
base = case.base - pockets                       # base's top at z = base_h
title = case.title("DRILL", "BITS")              # flush text: second colour, or leave engraved
lid = case.lid - title
case.problems(base, lid)                         # thread jams, engagement, wall thickness
case.lid_print * lid                             # upside down, to print
```

## Mint tins

The Altoids-size hinged tin (about 95 x 60 x 21 mm), for holders and inserts.
It's a de facto size and makers differ by about a millimetre.

```python
from build123d import *
from cadlib.tins import MINTS

block = Pos(0, 0, -3) * extrude(RectangleRounded(106, 71, 18), amount=18)
holder = block - MINTS.pocket(depth=15)                # closed tin drops in from above
insert = extrude(MINTS.insert_outline(), amount=1.6)   # a PCB or tray for the inside
MINTS.closed()                                         # the tin itself, solid, for fit checks
MINTS.base(), MINTS.lid(angle=110)                     # hollow, to show it open
```

`pocket()` follows the base and widens where the hinges and rim start
(z = 11 mm). Default clearance is 0.5 mm per side. The outside comes from a
3D scan (calibrated scanner). The inside wasn't scanned: it is derived from a product listing, so measure your tin before
making an insert. There is no inside height for the same reason.

## SKÅDIS

Hooks for parts that hang on an IKEA SKÅDIS pegboard. The back of the part is
the XY plane at z=0, +Y is up; hooks stick out along -Z.

```python
from cadlib.skadis import MAX_REST_OFFSET, Hook, check_mount, panel, slot_positions

with BuildPart() as holder:
    Box(60, 40, 4, align=(Align.CENTER, Align.CENTER, Align.MIN))
    with Locations(*slot_positions(cols=2)):   # two slots, 40 mm apart
        Hook()

result = check_mount(holder.part, panel(120, 80, anchor=(20, 0), clearance=0.2))
print(result)    # lift window 6.00..9.78 mm (width 3.78 mm), retention 6.00 mm, rests at +0.00 mm
assert result.ok(max_rest=MAX_REST_OFFSET), result.problems()
```

- `Board` holds the board dimensions; `NOMINAL` and `WORST` (swollen board,
  undersized slots) are provided, and `panel()`, `Hook` and `slot_positions()`
  take one.
- `slot_positions(cols, rows, row_step=2)` gives a rectangular hook grid with
  rows 40 mm apart; `row_step=1` uses the staggered rows in between.
- `panel()` is a board section with rounded slots plus the wall behind it, in
  the same frame as the part, so a part modelled with hooks is already hung on
  it. `clearance=c` grows the obstacles by c (slots narrower and lower, board
  and wall closer) but keeps the surfaces the part rests on, so passing means
  real gaps, not just touching.
- `check_mount()` simulates lift, push in, slide down. It reports the **lift
  window** (the range of lifts that mount cleanly: the usability margin when
  hanging the part by hand), the **retention** (lift needed before the part
  can come off: resistance to bumps) and where the part comes to rest. Fails
  if nothing reaches into the board or nothing bears on it (the part would
  fall). Projects check a nominal board with clearance and a worst-case board,
  and exit non-zero if either fails.
- `Hook` front profile is two stadiums (neck and tail), so it passes through
  the rounded slots; shorter `tail_drop` widens the lift window
  (window = 10 - tail_drop with the defaults).

### Mount variants and `SkadisProject`

How a part attaches is a `Mount`, chosen per project:

| Mount | The part gets | Separate prints | Supports |
|-------|---------------|-----------------|----------|
| `IntegratedHooks()` | hooks | none | under the tails if printed upright; none if printed on its side |
| `GluedHooks()` | sockets (+ bosses for thin walls) | hooks, printed flat, glued in (keyed: only fit the right way up) | none |
| `TClips()` | a seat per clip (needs a ~30 mm clear circle in front for the handle) | T-clips, printed flat; compatible with the popular SKÅDIS T-clip system | none |

A SKÅDIS project subclasses `SkadisProject`, sets `MOUNT`, and provides
`hooks` (slot positions) and `hung` (the part in the board frame, built with
`self.MOUNT.add(self.hooks)`). The base checks mounting (hooks: lift, push in, drop; T-clips:
push in upright, turn 90°, hold, squeeze within range for the board's
thickness; handle sweeps inside the part) with the separate pieces in place, exports them
(`build/<name>/<name>_hook.*`), and provides `self.board` for previews.

<img src="docs/skadis.svg" width="100%" alt="SKÅDIS reference drawing: front view with slot size, pitch, stagger and row pitch; section with board thickness and wall gap; table of values, sources and how to measure each">

[`docs/skadis.svg`](docs/skadis.svg) is the reference drawing, generated from
`cadlib/skadis.py` by `python tools/skadis_drawing.py`. Each value is tagged
with its source (`SOURCES` in skadis.py): to replace one with a caliper
measurement, change it in `Board`, set its source to `"measured"` and
re-run the script. Printed at 100 % it is 1.5:1 (check the scale bar).

Board dimensions in `cadlib/skadis.py` are community-measured. Confirmed on
a real board (2026-12): `IntegratedHooks()` with default `Hook()` arguments
(`rfid-dispenser`, 2x2 hooks, PETG HF, printed upright) fits perfectly.
`GluedHooks()` and `TClips()` are not yet print-tested.

## Writing a project

Subclass `cadlib.project.Project`; only `build()` is required:

```python
from build123d import *
from cadlib.project import CheckFailed, Project, Render

class Thing(Project):
    """One-line description (shown in --help)."""

    def build(self) -> Part:          # the part to export, in print orientation
        ...

    def check(self):                  # optional: raise CheckFailed -> exit 1
        ...

    def preview(self):                # optional: [(name, shape, alpha)] for the viewer
        ...

    def renders(self):                # optional: README images (default: one iso view)
        return [Render("render.svg", self.part)]

if __name__ == "__main__":
    Thing.main()
```

Running the script checks, exports STEP/STL to `build/<name>/` and previews;
a project with `colours()` (pieces per filament) also gets a `<name>.3mf`;
`--render` also writes the README images next to the project's README
(only on request: writing into a watched directory would make watchfiles
loop); `--no-show` skips the viewer.

## Projects

| Project | Tags | What |
|---------|------|------|
| [fastener_test](projects/fastener_test/) | calibration | tolerance calibration plate for M2/M3 holes, nuts, inserts |
| [skadis_pen_holder](projects/skadis_pen_holder/) | skadis, t-clips, desk | pen cup for SKÅDIS, on two T-clips |
| [skadis_sockerbit_bracket](projects/skadis_sockerbit_bracket/) | skadis, ikea | cradle brackets holding an IKEA SOCKERBIT box on SKÅDIS |
| [skadis_istad_holder](projects/skadis_istad_holder/) | skadis, t-clips, ikea | honeycomb bin on SKÅDIS (T-clips) for a box of IKEA ISTAD bags; front lip holds the box down, slide back to swap it |
| [rfid-dispenser](projects/rfid-dispenser/) | skadis, dispenser | gravity-feed RFID card dispenser on SKÅDIS; swappable gate sets the exit slot, checked against the card thickness |
| [skadis_bit_holder](projects/skadis_bit_holder/) | skadis, tools | 64 precision bits (4 mm hex) in stepped, tilted rows on SKÅDIS; crush-rib pockets |
| [coin_tray](projects/coin_tray/) | coins, desk | desk tray for RSD coins: a 25° trough per denomination, coins on edge slide to a stop with a thumb notch |
| [coin_sorter](projects/coin_sorter/) | coins | stack of sieve trays sorting mixed RSD coins by diameter (1 mm margins) |
| [case_insert](projects/case_insert/) | organiser, case | Plastica Panaro MAX300 case: interior fitted to the vendor drawing, fit-test frame and floor ring, and a slotted perimeter holding a slot-plate organiser |
| [slot_plates](projects/slot_plates/) | organiser | organiser of vertical plates whose T-head ends slide into 4-slot stubs on a 40 mm grid (draft) |
| [mint_tin](projects/mint_tin/) | organiser, tin | showcase of the Altoids-size tin from `cadlib.tins`, closed and open, with a mini slot-plate organiser |
| [door_plate](projects/door_plate/) | multicolour, sign | door plate: number and names raised on a flat plate, two colours (3MF with a part per filament) |
| [diffuser_clip](projects/diffuser_clip/) | clip, drawing | U-shaped spring clip holding a light diffuser in its channel: ellipse ring, cut and side ellipse fitted to caliper measurements; dimensioned drawing, spring-strain check, band-width variant plate |
| [hex_bench](projects/hex_bench/) | desk, hardware-hacking | hex-socket desk panels that clip together, with drop-in holders in 6 orientations: J-Link holder with lips, jumper-comb stand, fit coupon (draft) |
| [saleae_pro8_case](projects/saleae_pro8_case/) | hardware-hacking, case | Saleae Logic Pro 8 case that locks the USB plug (port of the owner's OpenSCAD case with therealdreg's open front and cut-back top), M2 socket head screws, on hex-bench feet |
| [pcb_clamp](projects/pcb_clamp/) | hardware-hacking, electronics | PCB holder for the hex bench: dovetail rail on hex feet, two sliding jaws (ledge + 45° lip) pulled together by a rubber band (draft) |
| [sma_cal_case](projects/sma_cal_case/) | hardware-hacking, electronics | Screw-on cylinder case for an SMA calibration set: open, short, load and thru, male and female (draft) |
| [jumper_comb](projects/jumper_comb/) | electronics, cables | comb holding N Dupont jumper wires at 2.54 mm: snap-in pockets with lead-in flares; comb slots reusable from `cadlib.jumper_comb` |

## Gallery website

<https://cad.nemanja.top> shows every project in the table above, with its
README, renders, an interactive 3D view of each piece and STL/STEP/3MF
downloads. On every push to `main`, `.github/workflows/site.yml` builds all
projects in the Docker image, generates the site from `site/` and
publishes it to the `site` branch, which Render serves. The table row
publishes a project: its Tags column feeds the gallery's filters. Local
preview and details: [`site/README.md`](site/README.md).

## Docker / CI

The `Dockerfile` builds the same pinned environment, plus the Noto Sans font
(so engraved text is identical everywhere) and, by default, `kicad-cli`:

```sh
docker build -t cad .                    # with KiCad 10 (~3.8 GB)
docker build -t cad:slim --target cad .  # build123d only (~1.4 GB)

docker run --rm -u "$(id -u):$(id -g)" -v "$PWD:/work" cad \
    python projects/fastener_test/fastener_test.py
```

The repo is mounted, not baked in; `PYTHONPATH=/work` makes `cadlib`
importable. Pass `--build-arg KICAD_TAG=10.0.7-full` to include KiCad's 3D
model libraries (needed to export boards with components as STEP).

## Dependencies

- `requirements.in`: top-level dependencies, edited by hand
- `pyproject.toml`: `cadlib`'s own dependencies (build123d, bd_warehouse)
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

4. Re-run a project on every save (with the venv activated: watchfiles runs
   the command through `PATH`, so `python` must be the venv's):

   ```sh
   watchfiles 'python projects/<name>/<name>.py' projects/<name>/ cadlib/
   ```

In the design script:

```python
from build123d import *
from cadlib.preview import show

with BuildPart() as part:
    Box(40, 30, 10)

show(part)
```

`cadlib.preview.show` does nothing when the viewer isn't running, so the same
script runs quietly in CI. Set `OCP_PORT` if the viewer uses a different port.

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
