# Case insert (Plastica Panaro MAX 300)

<img src="render.svg" width="60%" alt="Fit-test plate for the case rim opening">

Insert for the Panaro MAX 300 case. Currently: a fit-test plate for
the **rim opening** (seal lip), the narrowest pass-through the insert must
fit through. Two layers thick, hex mesh inside a solid test frame; print it
and drop it into the case to confirm the dimensions before the real insert
is designed.

## Case dimensions

From Panaro's official 2D drawing (`MAX300_2D_Draw.pdf` on the
[product page](https://panarocases.com/en/products/max300), tol ±1.5%):

| Feature | Dimension |
|---------|-----------|
| Rim opening (seal lip) | **307 x 230 mm**, corners ~R21 (not labeled: estimated from the R24 lid opening, fit test confirms) |
| Interior just below the rim | 312.9 x 235.9 mm (~R24) |
| Interior at the floor | 304 x 227 mm (walls taper ~4.5 mm/axis over the depth) |
| Base depth | 92.8 mm (rim underside to floor); lid 29.5 mm |
| Exterior | 336 x 300 x ~148 mm |

Observed on the physical case (owner, A4-paper test): the floor has a
wall-to-floor radius all around and **all corners are rounded** — A4 paper
(297 x 210) collides with both, so the flat floor area is smaller than the
304 x 227 floor outline. The drawing doesn't label these radii; measure
them on the case before designing the insert floor. The fit plate tests
the rim, so it isn't affected.

## What the test shows

The plate is cut to the rim opening minus clearance. Drop it in:

- it should **pass the lip** with light friction — if it sticks at the lip,
  the case is off the drawing (±1.5% = ±4.6 mm on 307); caliper it and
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
| `INNER_L`, `INNER_W` | 307, 230 mm | rim opening, from the Panaro 2D drawing |
| `CORNER_R` | 21 mm | lip corner radius: estimate, the fit test confirms it |
| `CLEARANCE` | 0.3 mm | per side, so the plate drops in without force |
| `LAYER_H`, `LAYERS` | 0.2 mm, 2 | plate thickness = 0.4 mm |
| `FINGER_NOTCH_R` | 10 mm | half-round notch in one long edge |
| `FRAME_W` | 8 mm | solid border that carries the test outline |
| `HOLE_R` | 10 mm | hex hole circumradius (pointy-top hexes) |
| `RIB` | 3 mm | material between holes, equal in all 3 directions |

## Printing

- Material: PETG HF
- Print flat as exported, no supports, no brim.
- 2 layers at 0.2 mm; ~12.4 cm³ (149 hex holes). At 306.4 x 229.4 mm the
  plate needs a bed at least that big.

## Status

- [ ] Printed
- [ ] Plate passes the rim lip (else: caliper the real opening, update
      `INNER_L`/`INNER_W`/`CORNER_R`, reprint)
- [ ] Real insert designed: fits through the rim, max height 92.8 mm in
      the base (floor fillet radius not on the drawing: measure the case)
