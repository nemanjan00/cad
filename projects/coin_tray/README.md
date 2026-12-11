# Coin tray (RSD)

<img src="render.svg" width="100%" alt="Coin tray with sample coins in all five troughs">

Desk tray for Serbian dinar coins: one sloped trough per denomination
(1, 2, 5, 10, 20, left to right). Coins stand on edge, face to face, like an
unrolled coin roll. The troughs slope 25° down toward you, so the stack
slides forward by itself and the front coin always leans on the same stop.
Take a coin: thumb into the notch in the stop, slide the front coin up and
out. The top of every coin sticks out of its trough (8-11 mm), so you can
also pinch it.

<img src="render_front.svg" width="55%" alt="Front view: troughs, notches and labels"> <img src="render_section.svg" width="43%" alt="Side cut through the 20 dinar trough: coins leaning on the stop, rib below">

The renders show **sample coins** at their real sizes (diameter and
thickness from the table below) to check the fit; the 20 dinar trough
is filled with a full roll of 50 (at numista thicknesses). Left: front view (the
labels sit on a band behind the troughs). Right: cut through the 20 dinar
trough; the coins lean on the stop above the lip, under the notch.

## Build

```sh
python projects/coin_tray/coin_tray.py            # check, export, preview
python projects/coin_tray/coin_tray.py --name "Ana"  # engrave a name on both sides
python projects/coin_tray/coin_tray.py --render   # also update the images above
# -> build/coin_tray/coin_tray.{step,stl}
```

The build fails (exit 1) unless all of these pass:

- **Slide:** `ANGLE` is at least `atan(MU) + SLIDE_MARGIN`
- per trough:
  - a **full stack**, grown by `GAP_MIN` per side, touches nothing (also catches
    the notch, ramp or label cutting into the trough)
  - the **stop** leaves `BEAR_MIN` per side beside the notch, the lip is at
    least 3 mm, the notch is at least 10 mm (a thumb)
  - the coin **sticks out** at least `EXPOSE_MIN`
  - it **holds a roll**: at least `COUNT` (50) coins
- the **name** (if any) lies wholly on the side faces and fits at
  `NAME_H_MIN` or larger

The run prints, per coin, the trough width, capacity, how far it sticks
out, and the notch width.

## Coins

| Coin | Diameter | Thickness | Weight | Holds (`TROUGH_L` 145, from these thicknesses) |
|------|----------|-----------|--------|------------------------|
| 1 | 20 mm | 2.00 | 4.3 g | ~72 |
| 2 | 22 mm | 1.96 | 5.05 g | ~73 |
| 5 | 24 mm | 1.85 | 5.78 g | ~78 |
| 10 | 26 mm | 2.06 | 7.77 g | ~70 |
| 20 | 28 mm | 2.09 | 9.0 g | ~69 |

Diameters and weights: owner. Thicknesses: [numista](https://en.numista.com/)
(not measured); they only change the capacity and the sample coins. A
real roll of 50 did not fit the first print (80 mm troughs, made for ~40),
so on top of the 115 mm for a roll, `EXTRA_L` adds spare length.

## Parameters

At the top of `coin_tray.py`:

| Name | Default | Notes |
|------|---------|-------|
| `COINS` | `RSD` | left to right; reorder the tuple to reorder the troughs |
| `ANGLE` | 25° | slope. Steeper slides more surely but makes the tray taller |
| `MU` | 0.35 | coin-on-PETG static friction: **estimate** (needs ~19°) |
| `COUNT` | 50 | coins per trough (a roll); the build fails if any trough holds fewer |
| `STACK_MARGIN` | 1.10 | `TROUGH_L` = `COUNT` x thickest coin x this + `EXTRA_L` = 145 mm: thicknesses aren't measured, and worn coins or gaps take room |
| `EXTRA_L` | 30 mm | spare length in every trough, just in case (a roll of 50 didn't fit the first print's 80 mm) |
| `NAME` | `""` | engraved on both sides (0.6 mm, low down, read from outside) so trays don't get mixed up; `--name` sets it, empty = none |
| `NAME_H`, `NAME_H_MIN` | 10, 5 mm | font size; a long name shrinks to fit, down to the minimum (else the build fails) |
| `CLEARANCE` | 0.5 mm | per side around the coin |
| `DEPTH` | 0.6 | trough depth / coin diameter |
| `NOTCH_W`, `LIP` | 14 mm, 0.3 | thumb notch in the stop; stop height under it / diameter |
| `WALL`, `FLOOR` | 3, 2 mm | walls (and ribs), floor under the deepest trough |

## Printing

<img src="render_print.svg" width="40%" alt="Print orientation: standing on its front face">

- Material: PETG HF
- **Stand it on its front face**, as exported. No supports:
  - the trough floors are vertical, so the layer lines are smooth walls
    for the coins to slide on. Printed flat, the 25° floors would be a
    staircase of 0.2 mm steps across the slide
  - the back ends of the troughs ramp up at 45° instead of a 30 mm bridge
  - the ribs underneath lean 25° from vertical
- Brim recommended: tall (179 mm) on a 143 x 87 mm footprint.
- Labels are engraved 0.6 mm on the band behind the troughs (a vertical
  wall in print).
- The name (if any) is engraved 0.6 mm on both side faces.
- Slicer (X2D, 0.20 mm Standard: 2 walls, 15 % grid infill), weight
  scales with the solid volume:
  - first version (80 mm troughs, 218 cm³): 120 g, 2 h 58 min in PLA Basic
  - 115 mm troughs (292 cm³): 174 g in PLA Silk (slower: 7 h 43 min)
  - now (145 mm, 362 cm³): 224 g, ~5 h in PLA Silk; tray
    143 x 170 x 93 mm (W x D x H) on the desk

## Status

- [x] Printed (first version, PLA, 80 mm troughs for ~40): a roll of 50
      did **not** fit; troughs now 145 mm, not printed yet
- [ ] A roll of 50 fits in every trough, coins measured (`thick` in `cadlib/coins.py`)
- [ ] Coins slide down to the stop on their own, down to the last one
      (else: raise `ANGLE`, or measure `MU`)
- [ ] Front coin comes out easily through the notch
- [ ] Doesn't slide on the desk when coins are taken (else: TPU feet under the ribs)
