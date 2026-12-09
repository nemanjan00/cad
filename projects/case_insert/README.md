# Case insert (Plastica Panaro MAX300)

<img src="render.svg" width="60%" alt="Fit-test frame for the case's base opening, in 8 pieces">

Insert for the Panaro MAX300 case (base 99 mm deep). Currently: a fit-test
frame for the **top opening of the base**, the narrowest pass-through the
insert must fit through. The full ring (299.6 x 223.2 mm) is bigger than the
printer's bed, so it is split into 8 loose pieces — 4 identical corners +
2 long + 2 short edges — with no connectors: the case walls position them.
Print, lay the pieces in, and confirm the dimensions before the real insert
is designed.

## Case dimensions

From Panaro's official 2D drawing (`MAX300_2D_Draw.pdf` on the
[product page](https://panarocases.com/en/products/max300), tol ±1.5%),
**fitted and checked automatically** by `drawing_check.py` (below):

| Base interior | Length | Width | Drawing label |
|---------------|--------|-------|---------------|
| Wall top, 90 mm up (narrowest pass-through) | **300.2** | **223.8** | 300 x 225 |
| Walls extrapolated to the floor | 295.8 | 217.4 | 296 x 219 |
| Flat floor | 286.4 | 208.8 | 286 x 209 |
| Depth to the lid seam | 99 | | 99 |

**Your case is 2 mm bigger** in length and width, floor to top
(`CASE_GROW_L`, `CASE_GROW_W`; within the drawing's ±1.5%): the first floor
ring sat loose. The model adds it on top of the drawing fit; the table above
and `drawing_check.py` are the drawing alone.

- **Walls** taper 1.4° (length) and 2° (width). The drawn walls bow up to
  ~1 mm outward (most on the front wall); the model takes the straight line
  that stays inside them, so it never claims space the case doesn't have.
- **Vertical corners R14**, the same up the whole wall (the corner centres
  move out with the taper). The check rejects R13 and R15.
- **Floor-to-wall transition**: not a fillet. From the flat floor edge (set
  back 4.7 mm from the long walls, 4.3 mm from the short ones) up to the
  wall 5.6 mm above the floor: nearly a straight chamfer, bowed 0.5 mm toward
  the corner, with a kink where it meets the floor and the wall. At each
  corner it wraps round concentric with the R14 corner (flat floor corners
  ~R9.5), and the drawing shows a **hard cutoff line** where each straight
  run ends and the curved corner piece starts (134 mm and 95 mm from the
  centre).
- **Seal area** (90 to 99 mm): wider than the wall top; modelled as the
  wall top carried straight up, which is conservative.
- Lid: 33 mm deep, wider than the base (303 x 228 at the seam), so it
  doesn't limit the insert; an insert can stand up to 33 mm proud of the base.
- Exterior 336 x 300 x 148 mm.

Page 2's closure detail (319.1 x 242.1, 312.9 x 235.9, **307 x 230**,
304 x 227, 92.8) dimensions the seal groove, not the opening. The first
frame used 307 x 230 as the opening and came out too big for the case.

## Organiser

<img src="render_organiser.svg" width="70%" alt="The organiser in the case: a slotted perimeter with ribs, plates and stubs inside">

The [slot plates](../slot_plates/) system fitted to this case: a 7 x 5 grid of
40 mm cells (280 x 200 mm) centred on the floor, inside a **perimeter** that
takes up the case's odd shape.

<img src="render_organiser_top.svg" width="60%" alt="Top view: T-slots along the perimeter's inner face, ribs out to the case wall">

- **Slotted wall** on the grid's edge: a T-slot at every grid line, so a plate
  from any stub can end in the perimeter, exactly as it would in a stub.
- **Ribs** from behind every slot out to the case wall (following its taper
  and floor curve), and on the diagonal at the corners. The pockets between
  them are closed compartments for thin things (cables, probes).
- **8 pieces**, split mid-cell, joined by dovetails in joint blocks (same
  scheme as the floor ring: corners A and B are mirror images, put A at two
  opposite corners). Printed upside down.
- **Every wall stands on the flat floor**, from z = 0: the slotted wall and
  everything inside it sits inside the flat floor (the curve up the case
  walls starts outside it), so small parts can't slip under a wall.
- Inside: plates and stubs from [slot_plates](../slot_plates/) (same
  `cadlib/slots.py` dimensions). The layout is `LAYOUT` in `case_insert.py`:
  a list of walls, `(start node, "x" or "y", length in pitches)`; every inner
  end gets a stub, outer ends go into the perimeter's slots.

The example layout needs plates 3 x 40, 4 x 80 and 3 x 120 mm and 4 stubs.

| File | Print | Size |
|------|-------|------|
| `case_insert_perimeter_corner_a.stl` | 2 — opposite corners (NE, SW) | 70 x 72 x 60 |
| `case_insert_perimeter_corner_b.stl` | 2 — the other two (NW, SE) | 70 x 72 x 60 |
| `case_insert_perimeter_edge_long.stl` | 2 | 168 x 19 x 60 |
| `case_insert_perimeter_edge_short.stl` | 2 | 17 x 88 x 60 |

~334 cm³ solid for the whole perimeter. The build fails if a perimeter piece
sticks out of the case, if anything in the layout overlaps (a wall that
isn't split where another meets it, a stub where the perimeter has a slot),
if a plate isn't held in a perimeter slot, or if any wall doesn't stand on
the flat floor from z = 0.

## Floor ring (thick, interlocking)

<img src="render_ring.svg" width="60%" alt="Floor ring: 8 pieces joined by dovetails">

The second fit test: a ring that **sits on the floor** with its outer edge
against the floor-to-wall transition and the first 2.4 mm of wall, 0.3 mm
clear all round. 8 mm tall, 12 mm wide, in 8 pieces joined by dovetails
(0.05 mm clearance; 0.15 printed loose), so it assembles into one rigid ring. Lay it on the
floor:

- **sits flat, even small gap all round** = the model is right at the floor
  (transition, R14 corners, floor size)
- **rocks or won't sit down** = the case is smaller somewhere: find where it
  binds
- **loose, big gap** = the case is bigger near the floor than the drawing
  (the flexing top frame hinted at ~1-2 mm): measure the gap and the
  model's floor dimensions grow by it

| File | Print | Size |
|------|-------|------|
| `case_insert_ring_corner_a.stl` | 2 — opposite corners (NE, SW) | 54 x 54 x 8 |
| `case_insert_ring_corner_b.stl` | 2 — the other two (NW, SE) | 54 x 54 x 8 |
| `case_insert_ring_edge_long.stl` | 2 | 198 x 12 x 8 |
| `case_insert_ring_edge_short.stl` | 2 | 12 x 119 x 8 |

Corners A and B are mirror images, not the same piece: the transition is
4.7 mm on the long walls but 4.3 mm on the short ones, and the pieces can't
be flipped (the transition is on one face). Put A at two opposite corners
and B at the other two. Exported **upside down** (the floor face up), so
nothing overhangs; ~83 cm³ solid, much less with sparse infill.

The build fails if any piece sticks out of the case model, if two pieces
overlap, or if the band is too narrow for a dovetail at the floor.

## Drawing check

```sh
python projects/case_insert/drawing_check.py [--pdf PATH]
# -> build/case_insert/drawing_check/{section_AA,section_BB,plan,plan_corner_*}.png
```

Needs `MAX300_2D_Draw.pdf` in `ref/case_insert/` (gitignored; download it
from the product page — the CDN refuses scripted downloads). Pinned by
sha256: a new revision of the drawing fails until the calibration is
redone. Exit 1 if the model doesn't match:

- **Sections A-A and B-B** (vector): rays from inside the cavity find the
  drawn inner surface. One-sided: the model may stick out of it by at
  most 0.3 mm (a false fit), and stay inside it by at most 1.2 mm (wasted
  space; the worst is the bowed front wall, 1.15).
- **Base inner view** (page 2 raster, 0.63 mm/px): every outline edge of
  the model, seen from above, must find a drawn line along its normal —
  at most 0.7 mm outside it, 2 mm inside, 1.3 mm for 95% — and the corner
  cutoff seams must lie on drawn lines within 0.7 mm.

Current result: outside max 0.21 mm (sections), 0.13 mm (plan). The check
fails each of: `CORNER_R` 21 or 12, `OPEN_L` +1 mm, `OPEN_W` −2 mm, a plain
chamfer, a 3.5 mm floor setback.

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

At the top of `case_insert.py`, fitted to the drawing by `drawing_check.py`:

| Name | Default | Notes |
|------|---------|-------|
| `FLOOR_L`, `FLOOR_W` | 295.8, 217.4 mm | wall lines extrapolated to the floor plane |
| `OPEN_L`, `OPEN_W` | 300.2, 223.8 mm | at the wall top: the narrowest pass-through |
| `WALL_H` | 90 mm | wall top; the seal area above it is wider |
| `DEPTH` | 99 mm | floor to the lid seam (the lid adds 33) |
| `CORNER_R` | 14 mm | vertical corners |
| `FLOOR_SETBACK_L`, `_W` | 4.7, 4.3 mm | flat floor edge, inward of the long / short walls |
| `FLOOR_RISE` | 5.6 mm | where the floor-to-wall transition meets the wall |
| `FLOOR_SAG` | 0.5 mm | the transition's bow toward the corner, off a straight chamfer |
| `CASE_GROW_L`, `_W` | 2, 2 mm | your case vs the drawing, added floor to top (total, not per side) |

Frame:

| Name | Default | Notes |
|------|---------|-------|
| `CLEARANCE` | 0.3 mm | per side, so the pieces drop in without force |
| `LAYER_H`, `LAYERS` | 0.2 mm, 3 | piece thickness = 0.6 mm, so the strips lie flat |
| `FRAME_W` | 8 mm | ring width |
| `TANGENT` | 40 mm | straight run on each corner piece past the arc |

Floor ring:

| Name | Default | Notes |
|------|---------|-------|
| `RING_H` | 8 mm | covers the floor transition (5.6) and the first mm of wall |
| `RING_W` | 12 mm | band width, in from the walls |
| `RING_CLEARANCE` | 0.3 mm | per side, to the walls and transition |
| `TAIL_NECK`, `TAIL_HEAD`, `TAIL_DEPTH` | 3, 5, 4 mm | dovetail |
| `TAIL_CLEARANCE` | 0.05 mm | per side, dovetail to socket (0.15 printed loose) |

Organiser:

| Name | Default | Notes |
|------|---------|-------|
| `SLOTS` | `SlotSystem()` | plate system: 40 mm pitch, 60 mm tall (`cadlib/slots.py`, shared with slot_plates) |
| `GRID_NX`, `GRID_NY` | 7, 5 | cells: 280 x 200 mm, centred |
| `PERIM_RIB` | 2.4 mm | ribs out to the case wall |
| `PERIM_JOINT` | 10 mm | joint blocks between perimeter pieces |
| `LAYOUT` | example | the walls inside |

## Printing

- Material: PETG HF
- Print flat as exported, no supports, no brim.
- `case_insert.stl` is one **corner** — print 4. `case_insert_edge_long.stl`
  and `case_insert_edge_short.stl` — print 2 each (flip one of each).
- 3 layers at 0.2 mm; a few cm³ total. Largest piece ~185 mm, fits any bed.

## Status

- [x] Case interior fitted to Panaro's drawing and checked automatically
      (`drawing_check.py`)
- [ ] Case measured against it: wall top opening, flat floor, depth;
      `CORNER_R` with radius gauges
- [x] First frame printed (307 x 230): too big — the seal groove had been
      read as the opening
- [x] Corrected frame (299.6 x 223.2, R13.7) printed: correct per owner.
      It flexes, and got within ~1-2 mm of reaching the floor transition
      (by the drawing a rigid one stops ~80 mm up): the case is probably a
      little bigger near the floor; the floor ring measures it
- [x] Floor ring printed (drawing size): loose by ~2 mm, dovetails loose
      at 0.15 mm -> case +2 mm, dovetails 0.05 mm
- [ ] Floor ring v2 (+2 mm, 0.05 mm dovetails) printing (2026-12-09): sits
      on the floor? dovetails snug?, passes the top edge (else:
      caliper the real opening, update `OPEN_L`/`OPEN_W`/`CORNER_R`, reprint)
- [x] Organiser: slotted perimeter + slot plates, checked against the case
- [ ] Floor ring v2 confirms the case size, then print a perimeter
- [ ] Your own `LAYOUT`
