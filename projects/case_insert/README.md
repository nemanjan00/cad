# Case insert (Plastica Panaro MAX 300)

<img src="render.svg" width="60%" alt="Fit-test frame for the case rim opening, in 8 pieces">

Insert for the Panaro MAX 300 case. Currently: a fit-test frame for
the **rim opening** (seal lip), the narrowest pass-through the insert must
fit through. The full ring (306 x 229 mm) is bigger than the printer's bed,
so it is split into 8 loose pieces — 4 identical corners + 2 long + 2 short
edges — with no connectors: the case lip itself positions them. Print, lay
the pieces into the rim, and confirm the dimensions before the real insert
is designed.

## Case dimensions

From Panaro's official 2D drawing (`MAX300_2D_Draw.pdf` on the
[product page](https://panarocases.com/en/products/max300), tol ±1.5%):

| Feature | Dimension |
|---------|-----------|
| Rim opening (seal lip) | **307 x 230 mm** (corner radius not labeled: R23 rim outer and R24 lid opening aren't concentric, so it can't be derived — measure with radius gauges) |
| Interior just below the rim | 312.9 x 235.9 mm (~R24) |
| Interior at the floor | 304 x 227 mm (walls taper ~4.5 mm/axis over the depth) |
| Base depth | 92.8 mm (rim underside to floor); lid 26.5 mm |
| Exterior | 336 x 300 x ~148 mm |

Observed on the physical case (owner, A4-paper test): the interior is a
square box with **every sharp edge rounded over** — the floor is flat,
but all four wall-to-floor edges carry a fillet and all vertical corners
are rounded. A4 paper (297 x 210) collides with the fillet, so the flat
floor area is smaller than the 304 x 227 floor outline. The drawing
labels none of these radii. Consequences for the real insert: a
flat-bottomed tray works, but its footprint must clear the floor fillet
(stay inside the flat area, or relieve the bottom perimeter edges), and
its corners must match the case's rounded vertical corners. Measure on
the case before designing the insert floor: fillet radius and corner
radius at floor level (radius gauges), flat-floor extents. The fit frame
tests the rim, so it isn't affected.

## What the test shows

The frame is cut to the rim opening minus clearance. Lay the pieces in:

- they should **pass the lip** with light friction — if they stick at the
  lip, the case is off the drawing (±1.5% = ±4.6 mm on 307); caliper it and
  update the parameters
- they then **wedge partway down the taper** — expected, the walls close in
  toward the floor. They are not meant to reach the floor
- the **corners** verify `LIP_R`: flush all around = right; gap at the
  middle of the arc = radius too small; binding at the arc ends = too big.
  Correct `LIP_R` and reprint only the corner pieces (a radius change
  moves the joints by the same amount, so the edges then gap slightly at
  the joints — the lip still positions them; reprint the edges too if the
  change is large)

## Build

```sh
python projects/case_insert/case_insert.py            # check, export, preview
python projects/case_insert/case_insert.py --render   # also update the image above
# -> build/case_insert/case_insert.{step,stl}
#    (+ edge pieces + case_insert_case.step: the owner-confirmed 3D model of
#     the case interior — reference now, boolean fit-check target for the insert)
```

The build fails (exit 1) if the clearance makes the frame bigger than the
case, if the corner radius or frame width is unusable, or if the joints
overlap (`TANGENT` + radius past half the frame).

## Parameters

At the top of `case_insert.py`. Case dimensions (from the drawing; the
radii are estimates to verify on the case):

| Name | Default | Notes |
|------|---------|-------|
| `LIP_L`, `LIP_W` | 307, 230 mm | seal-lip pass-through: the narrowest point |
| `LIP_R` | 21 mm | lip corner radius: ESTIMATE, measure with radius gauges |
| `RIM_L`, `RIM_W` | 312.9, 235.9 mm | interior just below the lip (widest) |
| `FLOOR_L`, `FLOOR_W` | 304, 227 mm | interior at the flat floor |
| `DEPTH` | 92.8 mm | floor to rim top (the lid adds 26.5) |
| `LIP_H` | 6 mm | lip height: estimate from the drawing detail |
| `CORNER_R` | 24 mm | vertical corner radius (lid detail says R24): verify |
| `FLOOR_FILLET` | 10 mm | wall-to-floor fillet: ESTIMATE, measure with radius gauges |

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

- [ ] Case radii measured with radius gauges (`LIP_R`, `CORNER_R`,
      `FLOOR_FILLET` — currently placeholders)
- [x] Printed
- [ ] Frame passes the rim lip — **no**: the assembled frame is a few cm
      longer than the case. That's beyond the drawing's ±1.5%, so the drawing,
      how it was read, or the case model is off; caliper the case (else: caliper the real opening, update
      `INNER_L`/`INNER_W`/`CORNER_R`, reprint)
- [x] Case interior modelled and confirmed against the physical case
      (`case_insert_case.step`)
- [ ] Real insert designed: fits through the rim, max height 92.8 mm in
      the base, footprint clears the floor fillet; needs the gear list
