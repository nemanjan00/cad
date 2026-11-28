# SKÅDIS pen holder

<img src="render.svg" width="45%" alt="Pen holder hanging on a SKÅDIS board"> <img src="render_back.svg" width="45%" alt="Back of the pen holder with its hooks">

Open-top cup that mounts on an IKEA SKÅDIS pegboard with two **T-clips**
(compatible with the popular SKÅDIS T-clip system), one centred column, 40 mm
apart.

**Mounting:** put a clip in each seat (bar upright), push the cup flat
against the board so the clips go through the slots, then reach into the cup
and turn each clip **clockwise** 90° until the bar locks across the slot.

Hand access isn't checked: the lower clip sits ~60 mm down inside the
56 x 41 mm opening. Fingers should reach it; if not, use a tool (e.g. a flat
stick across the handle).

First project in the repo; mainly a test of the toolchain and of
`cadlib.skadis` hooks.

## Build

```sh
python projects/skadis_pen_holder/skadis_pen_holder.py            # check fit, export, preview
python projects/skadis_pen_holder/skadis_pen_holder.py --render   # also update the images above
# -> build/skadis_pen_holder/skadis_pen_holder.{step,stl}
```

Fails (exit 1) unless it mounts cleanly on a nominal board with 0.2 mm clearance
and on a worst-case board: enough lift window to hang it by hand, enough
retention that a bump doesn't knock it off, and (on the nominal board)
resting where modelled. The run prints the actual numbers; limits are in
`cadlib/skadis.py`.

## Parameters

At the top of `skadis_pen_holder.py`:

| Name | Default | Notes |
|------|---------|-------|
| `WIDTH` | 60 mm | along the board |
| `HEIGHT` | 90 mm | |
| `DEPTH` | 45 mm | away from the board |
| `WALL` | 2 mm | walls and floor |
| `CORNER_R` | 8 mm | front vertical edges |
| `HOOK_ROWS` | 2 | 1 is enough for light loads |
| `MOUNT` | `TClips()` | one centred column (handle sweeps are ~30 mm; two columns would cut the side walls). `IntegratedHooks()`: 2x2 hooks, supports under the tails. `GluedHooks()`: 2x2 hooks printed flat and glued in |

## Printing

- Material: PETG HF
- Cup: upright, as exported (opening up). No supports needed for the
  T-clip seats (45° cone, short overhangs); check the seat discs' undersides
  in the slicer.
- Clips: **2x** `skadis_pen_holder_tclip`, flat as exported, no supports.

## Status

- [ ] Printed (cup + 2 clips)
- [ ] Clips go through the slots and turn clockwise to lock
- [ ] Squeeze feels right (tight, no rattle) on the owner's boards
- [ ] Lower clip reachable by hand
