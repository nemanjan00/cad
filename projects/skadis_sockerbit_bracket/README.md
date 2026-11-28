# SKÅDIS SOCKERBIT bracket

<img src="render.svg" width="55%" alt="SOCKERBIT box on two brackets on a SKÅDIS board"> <img src="render_bracket.svg" width="40%" alt="One bracket">

Cradle bracket that holds an IKEA SOCKERBIT box (white, 26 x 19 x 15 cm,
[503.161.82](https://www.ikea.com/rs/sr/p/50316182)) on a SKÅDIS board, its
26 cm side along the board. **Print two.** The box stands on the arms with its
rim against the board; a lip at the front keeps it from sliding out, and it
lifts straight out.

Each bracket hangs from one slot column on two hooks 40 mm apart; mount the
two brackets in the same row, 4 columns (160 mm) apart.

> **Measure the box before printing.** IKEA lists only the outer size and the
> sides taper: `BOX_BOTTOM` (outside of the bottom, width x depth) is an
> estimate, and it sets the arm length and lip position. Set `BOX_MEASURED`
> once it's real; until then the script warns.

## Build

```sh
python projects/skadis_sockerbit_bracket/skadis_sockerbit_bracket.py            # check, export, preview
python projects/skadis_sockerbit_bracket/skadis_sockerbit_bracket.py --render   # also update the images
# -> build/skadis_sockerbit_bracket/skadis_sockerbit_bracket.{step,stl}  (one bracket)
```

Checks: both brackets mount cleanly on nominal and worst-case SKÅDIS boards
(lift window, retention, rest height; see `cadlib.skadis`), and the box
(modelled as a tapered solid) stands on the arms without hitting the lips,
back plates or board.

## Parameters

At the top of `skadis_sockerbit_bracket.py`:

| Name | Default | Notes |
|------|---------|-------|
| `BOX_TOP` | 260 x 190 mm | rim, from IKEA |
| `BOX_BOTTOM` | 245 x 175 mm | **estimate**: measure |
| `BOX_HEIGHT` | 150 mm | from IKEA |
| `THICKNESS` | 10 mm | bracket width; print height |
| `ARM_H`, `PLATE_T` | 8, 6 mm | arm height, back plate |
| `LIP_H`, `LIP_T` | 10, 4 mm | front lip |
| `CLEARANCE` | 2 mm | box bottom to lip |
| `COLUMN_SPACING` | 4 | slot columns between the brackets (x 40 mm) |

## Printing

- Material: PETG HF
- Orientation: **on its side**, as exported (the face flush with the hooks on
  the bed). The profile and hooks lie in the layer plane: no supports, and
  the bending load runs along the layers.
- Supports: none
- Approx. 61 g each, 196 x 76 x 10 mm

## Status

- [ ] Box bottom measured (`BOX_BOTTOM`, `BOX_MEASURED`)
- [ ] Printed (x2)
- [ ] Hung and loaded

## Notes

- **Measuring the box:** besides the bottom size, check whether the bottom
  has feet or ribs that land on a 10 mm arm, and whether the rim has a
  flange where it touches the board; either changes `BOX_SETBACK`.
- **Load (rough):** 3 kg in the box is ~15 N per bracket, centre of mass
  ~95 mm out: ~35 N pull on the upper hook and ~2 MPa in the arm beyond the
  brace (PETG: 30-50 MPa). Large margins; no creep concern.
- **Wobble:** each bracket hangs from one slot column, and 4.4 mm hooks in
  5 mm slots let it yaw a little. The box across both brackets mostly
  stops that; if it still wobbles, use two hook columns per bracket
  (wider back plate).
