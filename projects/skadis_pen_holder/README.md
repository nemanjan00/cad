# SKÅDIS pen holder

Open-top cup that hangs on an IKEA SKÅDIS pegboard. Four hooks: 2 slots wide,
2 rows 40 mm apart, so it hangs straight without tilting.

First project in the repo; mainly a test of the toolchain and of
`cadlib.skadis` hooks.

## Build

```sh
python projects/skadis_pen_holder/skadis_pen_holder.py
# -> build/skadis_pen_holder/skadis_pen_holder.{step,stl}
```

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

## Printing

- Material: PETG HF
- Orientation: upright, as exported (opening up)
- Supports: **needed for the hook tails only**. Tree supports, build plate
  only; the tails start in mid-air behind the back wall.
- Approx. 52 g

## Status

- [ ] Printed
- [ ] Hooks fit the SKÅDIS slots (dimensions in `cadlib/skadis.py` are
      community-measured, not yet checked against a real board)
