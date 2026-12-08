# Case insert (Plastica Panaro MAX 235H105S)

<img src="render.svg" width="60%" alt="Fit-test base plate">

Fit-test base plate for the Panaro MAX 235H105S case (interior nominally
235 x 180 x 106 mm). Two layers thick; print it and drop it into the case
to confirm the interior dimensions before the real insert is designed.
The inside is a hex mesh (8.4 cm³ instead of 16.8 cm³ solid): the solid
8 mm frame carries the test outline, the mesh just holds it together.

The listing gives no corner radius, wall taper or floor detail, so the
plate tests them: if it doesn't drop flat to the floor, the walls taper
inward or the corners are rounder than `CORNER_R`. Caliper the real floor,
update the parameters and reprint (~8.4 cm³, a few minutes). The half-round
notch in one edge is for prying the plate back out.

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
| `INNER_L`, `INNER_W` | 235, 180 mm | interior at **floor** level; nominal from the listing, measure the real case |
| `CORNER_R` | 8 mm | interior corner radius: **placeholder**, caliper the case |
| `CLEARANCE` | 0.3 mm | per side, so the plate drops in without force |
| `LAYER_H`, `LAYERS` | 0.2 mm, 2 | plate thickness = 0.4 mm |
| `FINGER_NOTCH_R` | 10 mm | half-round notch in one long edge |
| `FRAME_W` | 8 mm | solid border that carries the test outline |
| `HOLE_R` | 10 mm | hex hole circumradius (pointy-top hexes) |
| `RIB` | 3 mm | material between holes, equal in all 3 directions |

## Printing

- Material: PETG HF
- Print flat as exported, no supports, no brim.
- 2 layers at 0.2 mm; ~8.4 cm³ (80 hex holes).

## Status

- [ ] Printed
- [ ] Plate drops flat to the case floor (else: measure wall taper /
      corner radius, update `INNER_L`/`INNER_W`/`CORNER_R`, reprint)
- [ ] Interior dims confirmed; real insert designed on them
