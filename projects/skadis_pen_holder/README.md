# SKÅDIS pen holder

<img src="render.svg" width="45%" alt="Pen holder hanging on a SKÅDIS board"> <img src="render_back.svg" width="45%" alt="Back of the pen holder with its hooks">

Open-top cup that hangs on an IKEA SKÅDIS pegboard. Four hooks: 2 slots wide,
2 rows 40 mm apart, so it hangs straight without tilting.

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
| `MOUNT` | `IntegratedHooks()` | `GluedHooks()`: no supports, 4 hooks printed flat and glued in. `TClips()` doesn't fit: the handle sweeps (~30 mm) would cut the 60 mm cup's side walls (the check refuses) |

## Printing

- Material: PETG HF
- Orientation: upright, as exported (opening up)
- Supports (`IntegratedHooks`): **needed for the hook tails only**. Tree supports, build plate
  only; the tails start in mid-air behind the back wall.
- Approx. 52 g

## Status

- [ ] Printed
- [ ] Hooks fit the SKÅDIS slots (dimensions in `cadlib/skadis.py` are
      community-measured, not yet checked against a real board)
