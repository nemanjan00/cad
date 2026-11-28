# SKÅDIS bit holder

<img src="render.svg" width="60%" alt="Bit holder with 64 bits on a SKÅDIS board"> <img src="render_side.svg" width="35%" alt="Side view: four stepped rows tilted toward you">

Holds 64 precision bits with a 4 mm hex drive (Wiha System 4, Facom,
iFixit-style; 28 mm long) on a SKÅDIS board. Four stepped rows of 16, each row
10 mm higher than the one in front and tilted 20° toward you: every bit is
visible and can be pinched out while the holder hangs.

**Crush ribs:** each hex pocket is a little oversize (4.30 mm across flats)
with three small ribs on alternate flats. The ribs deform as a bit goes in, so
the fit comes from the ribs and stays snug whether the bit is 3.94 or 4.00 mm
and whether the printer makes holes 0.15 mm small or large. No tolerance
calibration needed first.

Bit dimensions: ISO 1173 style C4, 28 mm
([Wiha System 4](https://wihatools.com/products/sys-4-hex-micro-bit-4-0mm-x-28mm),
[Wiha micro bit](https://wiha.com/int/en/tools/bits/wiha-micro-bit/1620/micro-bit-28-mm),
[Facom](https://uk.rs-online.com/web/p/screwdriver-bits/1884027)). The ISO
tolerance table isn't public, so the low end of `BIT_AF` (3.94) is assumed.

## Build

```sh
python projects/skadis_bit_holder/skadis_bit_holder.py            # check, export, preview
python projects/skadis_bit_holder/skadis_bit_holder.py --render   # also update the images above
# -> build/skadis_bit_holder/skadis_bit_holder.{step,stl}, skadis_bit_holder_hook.{step,stl} (x3)
```

The build fails (exit 1) unless all of these pass:

- **SKÅDIS mount** on a nominal and a worst-case board (see `cadlib.skadis`)
- **Grip:** rib interference stays within `GRIP` (0.02 to 0.44 mm) for every
  combination of bit size (`BIT_AF`) and hole error (`PRINT_ERR`), and the
  largest bit never touches the flats. Now: 0.04 to 0.40 mm, flats clear by 0.15
- **Walls:** at least `WALL_MIN` of plastic around and below every pocket
  (this caught the back row's pockets breaking through the back face)
- **Bits clear the holder** outside their pockets, and **finger room**:
  at least `COL_GAP_MIN` side to side and `ROW_GAP_MIN` row to row
  (now 4.4 and 10.7 mm), and at least `GRIP_MIN` of bit to pinch (17 mm)

## Parameters

At the top of `skadis_bit_holder.py`:

| Name | Default | Notes |
|------|---------|-------|
| `BIT_AF`, `BIT_L` | 3.94-4.00, 28 mm | across flats (min assumed), length |
| `ROWS`, `COLS` | 4, 16 | |
| `COL_PITCH`, `ROW_PITCH` | 9, 12 mm | |
| `STEP_H`, `TILT` | 10 mm, 20° | row rise, tilt toward you |
| `POCKET_DEPTH` | 11 mm | the remaining 17 mm sticks out |
| `POCKET_AF` | 4.30 mm | hex pocket |
| `RIB_H`, `RIB_R` | 0.55, 0.6 mm | rib height into the pocket, rib radius |
| `PRINT_ERR` | ±0.15 mm | hole size error the fit must survive (**assumed**, not calibrated) |
| `MOUNT` | `GluedHooks()` | 3 hooks in one row, printed flat, glued in: no supports. `IntegratedHooks()`: one print, supports under the tails |

## Printing

- Material: PETG HF
- Holder: upright, as exported (bottom on the bed, back upright). Pockets
  are 20° off vertical: no supports.
- Hooks: **3x** `skadis_bit_holder_hook`, flat as exported; glue in with
  epoxy (cyanoacrylate bonds poorly to PETG).
- The block is solid in the model (~296 g at 100%); normal infill (15%,
  3 walls) prints it at a fraction of that. 150 x 47 x 52 mm (W x D x H)

## Status

- [ ] Printed (holder + 3 hooks)
- [ ] Bits go in with a firm push and don't fall out when the holder is bumped
- [ ] Ribs survive repeated use (if they wear loose: raise `RIB_H`)
