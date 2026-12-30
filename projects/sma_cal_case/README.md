# SMA calibration set case

Screw-on cylinder case for an SMA calibration set, 8 pieces: open (O), short
(S), 50 Ω load (L) and thru (T), each in male (M) and female (F).

<img src="photo_open.jpg" width="45%" alt="Printed red base with black letters, all 8 pieces in their slots"> <img src="photo_closed.jpg" width="45%" alt="Closed case: black lid, SMA CAL KIT in red">

<img src="render.svg" width="60%" alt="Case with the lid lifted off, pieces standing in the base">

- **Base:** a pocket per piece in a ring, its letter beside it; males on the
  left half, females on the right. The screw thread runs around the outside.
- **Lid:** a cup that screws down over the pieces, about two turns, and stops
  on the base's grip. Title on top.
- **Style:** flat-topped diamond knurl between smooth rims and a 3 mm pitch 60°
  thread, after a [4 mm bit box](https://makerworld.com/en/models/1491936)
  that prints and turns well. The geometry is our own; the shell is reusable:
  `cadlib/screw_case.py`.
- **Pockets:** males (and the male-male thru) stand nut down in hex
  pockets, so they don't turn. The thru's pocket is round at the top: its two
  nuts can sit at different angles. Females stand thread down in narrow ones, on the thread's end; a
  male doesn't fit in a narrow pocket. The female load's is narrower at the
  top too: above its thread it is a 7.4 mm cylinder, not a nut shape.
- **Same height:** each pocket is sunk so every piece stands 8 mm above the
  base, 1.5 mm under the closed lid: less than any pocket's depth, so nothing
  can leave its pocket in transport.

<img src="render_top.svg" width="45%" alt="Base from above: O S L T, male left, female right">
<img src="render_section.svg" width="50%" alt="Section: threads engaged, pieces under the lid">

Printed twice (2026-12). First with round 0.4 mm slots: fits, but the males
tipped. Then with hex slots at 0.2 mm: upright, but a friction fit. The males'
slots are now hex at 0.5 mm; that version isn't printed. Sized for a real kit: measured heights, 8 mm SMA nuts.
The females' thread length is assumed (7 mm; 5 mm or more works). For another
kit set `MALES` and `FEMALES`.

## Build

```sh
python projects/sma_cal_case/sma_cal_case.py            # check, export, preview
python projects/sma_cal_case/sma_cal_case.py --render   # also update the images
# -> build/sma_cal_case/sma_cal_case.{step,stl}       (base)
#    build/sma_cal_case/sma_cal_case.3mf           (base in two colours)
#    build/sma_cal_case/sma_cal_case_lid.{step,stl}   (lid)
#    build/sma_cal_case/sma_cal_case_lid.3mf       (lid in two colours)
```

The build fails if the threads collide (closed, or while unscrewing) or don't
engage, or if a piece doesn't fit, can leave its pocket under the closed lid,
or is too wide for the ring.

## Parameters

| Constant | Default | Notes |
|----------|---------|-------|
| `MALES`, `FEMALES` | heights measured | per piece: overall height, widest diameter, females' bare thread length |
| `STICK_OUT` | 8 mm | pieces above the base |
| `LID_GAP` | 1.5 mm | lid above the pieces: keep it well under the shallowest pocket (4 mm) |
| `NUT_CLEARANCE` | 0.5 mm | males' hex slots, across the flats: 0.2 is a friction fit |
| `POCKET_CLEARANCE` | 0.2 mm | females' slots, on the diameter |
| `RING_R` | 18 mm | pocket centres |
| `TITLE` | SMA / CAL / KIT | on the lid |

Thread, knurl and walls are `ScrewCase` parameters (`cadlib/screw_case.py`),
e.g. `clearance` (0.25 mm radial): raise it if the lid binds.

## Printing

PETG HF, no supports: base as modelled, lid on its top (exported that way).

**Two colours:** print the `.3mf` files, both of them. Each loads as one object
with two parts: give the second one (`..._2`, the text) its own filament. The
text is flat, level with the face, 0.6 mm deep (3 layers of 0.2), so only
those layers change filament: the base's top ones, the lid's first ones.

**One colour:** the STLs. The base has its letters engraved; the lid is plain,
since an engraved title would be bridged over on the bed and look rough.

## Status

- [x] Base, lid, thread, letters, checks
- [x] Measure the pieces
- [x] Print 1: fits, males tip in round slots (0.4 mm)
- [x] Print 2: mostly good, males' nuts hard to pull out of hex slots (0.2 mm)
- [ ] Males' slots at 0.5 mm: no friction, still upright? If they tip, lower `STICK_OUT` (deeper slots)
