# Mint tin

<img src="render_closed.svg" width="45%" alt="The mint tin, closed"> <img src="render_open.svg" width="45%" alt="The mint tin, lid open">

<img src="render_organiser.svg" width="70%" alt="The open tin with a slotted ring, plates and two stubs inside">

A showcase of the Altoids-size tin in [`cadlib/tins.py`](../../cadlib/tins.py),
closed and open, with a small [slot plates](../slot_plates/) organiser inside:
a slotted ring, 5 x 3 grid, plates and stubs.

<img src="photo_open.jpg" width="45%" alt="Printed black organiser in an open pink mint tin"> <img src="photo_closed.jpg" width="45%" alt="The pink mint tin, closed">

The first print (2026-12-15): the ring fits the tin, its top ends
just below the base's rim and the lid closes. Plates at 0.05 mm were
mallet-tight; now 0.15 mm (see Status).

**A demo, not a fitted insert.** The tin's outside comes from a 3D scan of the
closed tin. Its inside size is derived from a product listing, and the metal
thickness, the height of the base's wall and the organiser's height are
assumptions. Measure the tin before printing anything that goes inside.

## Build

```sh
python projects/mint_tin/mint_tin.py            # check, export, preview
python projects/mint_tin/mint_tin.py --render   # also update the images above
# -> build/mint_tin/mint_tin.{step,stl}               closed tin, solid (fit checks)
#    build/mint_tin/mint_tin_{base,lid}.{step,stl}    hollow
#    build/mint_tin/mint_tin_{ring,stub,plate_N}.*    organiser
```

The build fails if the lid touches the base or the organiser while opening, if
any organiser pieces overlap, or if a plate isn't held by its slots.

## Parameters

| Name | Default | Notes |
|------|---------|-------|
| `TIN` | `MINTS` | the tin, from `cadlib/tins.py` |
| `OPEN` | 110° | how far the lid is open in the pictures |
| `NX`, `NY` | 5, 3 | cells; the pitch (18.6 mm) follows from the tin's inside size |
| `LAYOUT` | | walls: start node, direction, length in cells |
| `HEIGHT` | 18 mm | organiser height; printed: top just below the base's rim, the lid closes |
| `CLEARANCE` | 0.5 mm | per side, ring to the tin's inside; printed, fits |
| `_MINI.clearance` | 0.15 mm | per side, plate heads to slots; 0.05 was mallet-tight |

## Status

- [x] Outside matches the scan (base within 0.22 mm)
- [ ] Inside measured
- [x] Organiser printed (2026-12-15): ring slides into the tin's lip just
      right (0.5 mm larger wouldn't go in); the lid closes. Plates in the ring
      and stubs were mallet-tight and wouldn't come out at 0.05 mm per side
- [ ] Reprint ring, stubs and plates at 0.15 mm per side (old plates don't
      fit the new slots: their heads are 0.1 mm too far apart)
