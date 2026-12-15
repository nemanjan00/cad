# Mint tin

<img src="render_closed.svg" width="45%" alt="The mint tin, closed"> <img src="render_open.svg" width="45%" alt="The mint tin, lid open">

<img src="render_organiser.svg" width="70%" alt="The open tin with a slotted ring, plates and two stubs inside">

A showcase of the Altoids-size tin in [`cadlib/tins.py`](../../cadlib/tins.py),
closed and open, with a small [slot plates](../slot_plates/) organiser inside:
a slotted ring, 5 x 3 grid, plates and stubs.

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
| `HEIGHT` | 18 mm | organiser height, an estimate |
| `CLEARANCE` | 0.5 mm | per side, ring to the tin's inside |

## Status

- [x] Outside matches the scan (base within 0.22 mm)
- [ ] Inside measured
- [ ] Organiser printed: sent to print 2026-12-15, fit not known yet (1.2 mm
      plates and 3 mm T-heads are untested)
