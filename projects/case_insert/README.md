# Case insert (Plastica Panaro MAX300)

<img src="render.svg" width="60%" alt="Fit-test frame for the case's base opening, in 8 pieces">

Insert for the Panaro MAX300 case (base 99 mm deep). Currently: a fit-test
frame for the **top opening of the base**, the narrowest pass-through the
insert must fit through. The full ring (299.4 x 224.4 mm) is bigger than the
printer's bed, so it is split into 8 loose pieces — 4 identical corners +
2 long + 2 short edges — with no connectors: the case walls position them.
Print, lay the pieces in, and confirm the dimensions before the real insert
is designed.

## Case dimensions

From Panaro's official 2D drawing (`MAX300_2D_Draw.pdf` on the
[product page](https://panarocases.com/en/products/max300), tol ±1.5%),
page 1, sections A-A (length) and B-B (width):

| Base interior | Length | Width |
|---------------|--------|-------|
| Top edge, where the lid closes (narrowest) | **300** | **225** |
| At the floor, wall to wall | 296 | 219 |
| Flat part of the floor | 286 | 209 |
| Depth | 99 | |

- Walls taper ~2 mm per side on the length, ~3 mm on the width.
- Wall-to-floor fillet ~5 mm: (296 − 286) / 2 and (219 − 209) / 2.
- Corner radius: not labelled for the base (the lid's inner opening is
  R24); `CORNER_R` 21 is an estimate.
- Lid: 33 mm deep, wider than the base (303 x 228 at the seam), so it
  doesn't limit the insert; an insert can stand up to 33 mm proud of the base.
- Exterior 336 x 300 x 148 mm.

Page 2's closure detail (319.1 x 242.1, 312.9 x 235.9, **307 x 230**,
304 x 227, 92.8) dimensions the seal groove, not the opening. The first
frame used 307 x 230 as the opening and came out too big for the case.

Observed on the physical case (owner, A4-paper test): flat floor, all
wall-to-floor edges filleted, all vertical corners rounded — consistent with
the drawing.

## What the test shows

The frame is cut to the top opening minus clearance. Lay the pieces in:

- they should **pass the top edge** with light friction — if they stick,
  the case is off the drawing (±1.5% = ±4.5 mm on 300); caliper it and
  update the parameters
- they then **wedge partway down the taper** — expected, the walls close in
  toward the floor. They are not meant to reach the floor
- the **corners** verify `CORNER_R`: flush all around = right; gap at the
  middle of the arc = radius too small; binding at the arc ends = too big.
  Correct `CORNER_R` and reprint only the corner pieces (a radius change
  moves the joints by the same amount, so the edges then gap slightly at
  the joints; reprint the edges too if the change is large)

## Build

```sh
python projects/case_insert/case_insert.py            # check, export, preview
python projects/case_insert/case_insert.py --render   # also update the image above
# -> build/case_insert/case_insert.{step,stl}
#    (+ edge pieces + case_insert_case.step: the 3D model of the base
#     interior — reference now, boolean fit-check target for the insert)
```

The build fails (exit 1) if the clearance makes the frame bigger than the
case, if the corner radius or frame width is unusable, or if the joints
overlap (`TANGENT` + radius past half the frame).

## Parameters

At the top of `case_insert.py`. Case dimensions (from the drawing; the
corner radius is an estimate to verify on the case):

| Name | Default | Notes |
|------|---------|-------|
| `OPEN_L`, `OPEN_W` | 300, 225 mm | top edge of the base: the narrowest point |
| `FLOOR_L`, `FLOOR_W` | 296, 219 mm | at the floor, wall to wall |
| `FLAT_L` | 286 mm | flat part of the floor; sets `FLOOR_FILLET` (~5 mm) |
| `DEPTH` | 99 mm | floor to top edge (the lid adds 33) |
| `CORNER_R` | 21 mm | vertical corner radius: ESTIMATE, measure with radius gauges |

Frame:

| Name | Default | Notes |
|------|---------|-------|
| `CLEARANCE` | 0.3 mm | per side, so the pieces drop in without force |
| `LAYER_H`, `LAYERS` | 0.2 mm, 3 | piece thickness = 0.6 mm, so the strips lie flat |
| `FRAME_W` | 8 mm | ring width |
| `TANGENT` | 40 mm | straight run on each corner piece past the arc |

## Printing

- Material: PETG HF
- Print flat as exported, no supports, no brim.
- `case_insert.stl` is one **corner** — print 4. `case_insert_edge_long.stl`
  and `case_insert_edge_short.stl` — print 2 each (flip one of each).
- 3 layers at 0.2 mm; a few cm³ total. Largest piece ~185 mm, fits any bed.

## Status

- [ ] Case measured: top opening, floor, flat floor, depth; `CORNER_R` and
      the floor fillet with radius gauges
- [x] First frame printed (307 x 230): too big — the seal groove had been
      read as the opening
- [ ] Corrected frame (300 x 225) printed, passes the top edge (else:
      caliper the real opening, update `OPEN_L`/`OPEN_W`/`CORNER_R`, reprint)
- [x] Case interior modelled from the drawing (`case_insert_case.step`)
- [ ] Real insert designed: fits through the top opening, max height 99 mm in
      the base, footprint clears the floor fillet; needs the gear list
