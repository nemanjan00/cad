# Door plate

<img src="render.svg" width="100%" alt="Door plate, front: number 8 on the left, a divider, the name on the right, inside a border">

A flat plate with a number and one or more names raised on it, printed in
two colours: the plate in one, the border, number, divider and names in the
other. The back is flat for double-sided tape (no screw holes).

## Build

```sh
python projects/door_plate/door_plate.py                                  # demo: 8, nemanjan00
python projects/door_plate/door_plate.py --number 12 --names Alice Bob   # one name per line
python projects/door_plate/door_plate.py --render                         # also update the images
# -> build/door_plate/door_plate.{step,stl,3mf}
```

Pass real names on the command line rather than editing `NAMES`: this repo
is public, `build/` is not committed.

The build fails (exit 1) unless the number fits its column, every name fits
the names column at `NAME_H_MIN` or larger, the name lines fit the plate's
height, and nothing runs off the plate.

## Parameters

At the top of `door_plate.py`:

| Name | Default | Notes |
|------|---------|-------|
| `NUMBER` | `"8"` | `--number` |
| `NAMES` | `("nemanjan00",)` | one per line, top to bottom; `--names` |
| `WIDTH`, `HEIGHT`, `THICK`, `CORNER_R` | 150, 70, 4, 6 mm | plate |
| `RELIEF_H` | 1.2 mm | how far the second colour stands up |
| `BORDER_INSET`, `BORDER_W` | 3, 2 mm | border line; `BORDER_W` is also the divider width |
| `FONT` | Noto Sans Bold | resolved by `cadlib.fonts` (error if missing) |
| `NUMBER_H`, `NUMBER_COL` | 40, 40 mm | number font size, its column width |
| `NAME_H`, `NAME_H_MIN` | 11, 6 mm | names font size; long names shrink to fit, down to the minimum |
| `LINE_PITCH` | 1.5 | name line spacing, in font sizes |

## Printing

<img src="render_iso.svg" width="50%" alt="Isometric view: flat plate with the raised relief">

- Back down, as exported. No supports.
- Two colours: open `door_plate.3mf`: it loads as **one object with two
  parts** (first the plate, then the relief); give each part a filament.
  The STL/STEP are the plate and relief fused, for a single colour.
- Single nozzle alternative: the relief starts at exactly `THICK` (4 mm),
  so a filament change at that layer does the same.

## Status

- [ ] Printed
- [ ] Double-sided tape holds on the door
