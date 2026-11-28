# Fastener tolerance test

<img src="render.svg" width="60%" alt="Fastener tolerance test plate">

Calibration plate for the values in `cadlib/tolerances.py`. Each row tests
one cavity type at five diameter adjustments, engraved under each hole (mm):

| Row | Tests | Good fit | Sets |
|-----|-------|----------|------|
| M3 hole, M2 hole | screw clearance holes | screw slides through freely, no wobble | `CLEARANCE_HOLE` |
| M3 nut, M2 nut | hex nut pockets (ISO 4032) | nut presses in by hand and stays | `NUT_TRAP` |
| M3 ins, M2 ins | heat-set insert holes | insert melts in straight, holds torque | `INSERT_HOLE` |

Insert sizes come from `INSERT_BRAND` in `cadlib/fasteners.py` (placeholder:
CNC Kitchen, M3x5.7 and M2x3). Set it to the inserts in stock first.

## Build

```sh
python projects/fastener_test/fastener_test.py            # export, preview
python projects/fastener_test/fastener_test.py --render   # also update the image above
# -> build/fastener_test/fastener_test.{step,stl}
```

## Printing

- Material: PETG HF (the material being calibrated)
- Orientation: as exported, flat
- Supports: none
- 75 x 90 x 8 mm, approx. 35 g

## Status

- [ ] Insert brand set
- [ ] Printed
- [ ] Tolerances copied into `cadlib/tolerances.py`
