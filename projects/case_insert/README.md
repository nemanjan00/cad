# Case insert (Plastica Panaro MAX 235H105S)

<img src="render.svg" width="60%" alt="Fit-test plate for the case rim opening">

Insert for the Panaro MAX 235H105S case. Currently: a fit-test plate for
the **rim opening** (seal lip), the narrowest pass-through the insert must
fit through. Two layers thick, hex mesh inside a solid test frame; print it
and drop it into the case to confirm the dimensions before the real insert
is designed.

## Case dimensions

From Panaro's official 2D drawing (`MAX235H105_2D_Draw.pdf` on the
[product page](https://panarocases.com/en/products/max235h105), tol ±1.5%):

| Feature | Dimension |
|---------|-----------|
| Rim opening (seal lip) | **227 x 172 mm, corners R6.5** |
| Interior just below the rim | 235 x 180 mm |
| Interior at the floor | ~224 x 169 mm (walls taper ~3 mm/axis over the depth) |
| Base depth | 81.4 mm (rim underside to floor); lid 25 mm |
| Wall-to-floor transition | R26.5 sweep all around; floor is flat, no ribs |
| Interior features | Ø2 panel-kit pilot holes on the side walls (50.7/39.3 spacing), 2 slots at the hinge-side rim, 112 apart |

## What the test shows

The plate is cut to the rim opening minus clearance. Drop it in:

- it should **pass the lip** with light friction — if it sticks at the lip,
  the case is off the drawing (±1.5% = ±3.4 mm on 227); caliper it and
  update the parameters
- it then **wedges partway down the taper** — expected, the walls close in
  toward the floor. It is not meant to reach the floor.

The half-round notch in one edge is for prying the plate back out.

## Build

```sh
python projects/case_insert/case_insert.py            # check, export, preview
python projects/case_insert/case_insert.py --render   # also update the image above
# -> build/case_insert/case_insert.{step,stl}
```

The build fails (exit 1) if the clearance makes the plate bigger than the
case, if the corner radius is unusable, if the finger notch reaches the
corners, or if the mesh parameters leave no room for a single hole.

## Parameters

At the top of `case_insert.py`:

| Name | Default | Notes |
|------|---------|-------|
| `INNER_L`, `INNER_W` | 227, 172 mm | rim opening, from the Panaro 2D drawing |
| `CORNER_R` | 6.5 mm | rim opening corner radius, from the drawing |
| `CLEARANCE` | 0.3 mm | per side, so the plate drops in without force |
| `LAYER_H`, `LAYERS` | 0.2 mm, 2 | plate thickness = 0.4 mm |
| `FINGER_NOTCH_R` | 10 mm | half-round notch in one long edge |
| `FRAME_W` | 8 mm | solid border that carries the test outline |
| `HOLE_R` | 10 mm | hex hole circumradius (pointy-top hexes) |
| `RIB` | 3 mm | material between holes, equal in all 3 directions |

## Printing

- Material: PETG HF
- Print flat as exported, no supports, no brim.
- 2 layers at 0.2 mm; ~7.5 cm³ (76 hex holes).

## Status

- [ ] Printed
- [ ] Plate passes the rim lip (else: caliper the real opening, update
      `INNER_L`/`INNER_W`/`CORNER_R`, reprint)
- [ ] Real insert designed: fits through the rim, corner relief for the
      R26.5 floor fillet, max height 81.4 mm in the base
