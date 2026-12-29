# SMA calibration set case

Screw-on cylinder case for an SMA calibration set, 8 pieces: open (O), short
(S), 50 Ω load (L) and thru (T), each in male (M) and female (F).

<img src="render.svg" width="60%" alt="Case with the lid lifted off, pieces standing in the base">

- **Base:** a pocket per piece in a ring, its letter beside it; males on the
  left half, females on the right. The screw thread runs around the outside.
- **Lid:** a cup that screws down over the pieces, about two turns, and stops
  on the base's grip. Both are diamond knurled.
- **Pockets:** males (and the male-male thru) stand nut down in wide
  pockets. Females stand thread down in narrow ones and rest on their
  shoulder; a male doesn't fit in a pocket with no wide part.
- **Same height:** each pocket is sunk so every piece stands 8 mm above the
  base, 3 mm under the closed lid: less than any pocket's depth, so nothing
  can leave its pocket in transport.

<img src="render_top.svg" width="45%" alt="Base from above: O S L T, male left, female right">
<img src="render_section.svg" width="50%" alt="Section: threads engaged, pieces under the lid">

**Draft.** Not printed. The piece sizes are generic (8 mm hex bodies), not
measured on a real kit. Pieces up to 3 mm taller still fit under the lid; for
an exact fit set `MALES` and `FEMALES` to the kit's sizes.

## Build

```sh
python projects/sma_cal_case/sma_cal_case.py            # check, export, preview
python projects/sma_cal_case/sma_cal_case.py --render   # also update the images
# -> build/sma_cal_case/sma_cal_case.{step,stl}       (base)
#    build/sma_cal_case/sma_cal_case.3mf           (base in two colours)
#    build/sma_cal_case/sma_cal_case_lid.{step,stl}   (lid)
```

The build fails if the threads collide (closed, or while unscrewing) or don't
engage, or if a piece doesn't fit, can leave its pocket under the closed lid,
or is too wide for the ring.

## Parameters

| Constant | Default | Notes |
|----------|---------|-------|
| `MALES`, `FEMALES` | generic | per piece: overall height, widest diameter, females' bare thread length |
| `STICK_OUT` | 8 mm | pieces above the base |
| `LID_GAP` | 3 mm | above the pieces; 1 mm is enough once they are measured |
| `POCKET_CLEARANCE` | 0.4 mm | on the diameter (uncalibrated) |
| `RING_R` | 18 mm | pocket centres |
| `PITCH`, `THREAD_DEPTH` | 4, 1.2 mm | trapezoid thread, 45° flanks |
| `THREAD_CLEARANCE` | 0.3 mm | radial and axial, per side (uncalibrated): raise it if the lid binds |
| `LID_WALL`, `LID_TOP` | 2.8, 2 mm | wall measured to the knurl's points |
| `KNURLS`, `KNURL_DEPTH` | 40, 1 mm | diamonds around, groove depth |

## Printing

PETG HF, no supports: base as modelled, lid on its top (exported that way).

**Two colours:** print the base from `sma_cal_case.3mf`. It loads as one object
with two parts, `base` and `letters`: give each its filament. The letters fill
their engraving flush, 0.6 mm deep (3 layers of 0.2), so only the top layers
change filament. The STL is the one-colour version, letters engraved.
The lid is one colour.

## Status

- [x] Base, lid, thread, letters, checks
- [ ] Measure the pieces: overall heights, widest diameters, females' bare thread length
- [ ] Print: does the lid turn freely (`THREAD_CLEARANCE`)? Do the pieces lift out easily?
