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
is filled to the end (the thicknesses below are too high, so fewer than
50 show; a real roll of 50 fits). Left: front view (the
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
- the **name** (if any) lies wholly on the side faces and fits at
  `NAME_H_MIN` or larger

The run prints, per coin, the trough width, how far it sticks
out, and the notch width.

## Coins

| Coin | Diameter | Thickness | Weight |
|------|----------|-----------|--------|
| 1 | 20 mm | 2.00 | 4.3 g |
| 2 | 22 mm | 1.96 | 5.05 g |
| 5 | 24 mm | 1.85 | 5.78 g |
| 10 | 26 mm | 2.06 | 7.77 g |
| 20 | 28 mm | 2.09 | 9.0 g |

Diameters and weights: owner. Thicknesses: [numista](https://en.numista.com/)
(not measured), and too high: 50 x 2.09 = 104.5 mm, but a real roll of 50
fits in 90 mm (owner). They only change the sample coins in the renders.
The trough length comes from that measurement: a roll of 50 did not fit
the first print's 80 mm, it fits 90.

## Parameters

At the top of `coin_tray.py`:

| Name | Default | Notes |
|------|---------|-------|
| `COINS` | `RSD` | left to right; reorder the tuple to reorder the troughs |
| `ANGLE` | 25° | slope. Steeper slides more surely but makes the tray taller |
| `MU` | 0.35 | coin-on-PETG static friction: **estimate** (needs ~19°) |
| `TROUGH_L` | 90 mm | stack length: a real roll of 50 fits (measured; 80 didn't) |
| `COUNT` | 50 | coins per roll (sample coins in the renders) |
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
- Brim recommended: tall (124 mm) on a 143 x 66 mm footprint.
- Labels are engraved 0.6 mm on the band behind the troughs (a vertical
  wall in print).
- The name (if any) is engraved 0.6 mm on both side faces.
- Slicer (X2D, 0.20 mm Standard: 2 walls, 15 % grid infill), weight
  scales with the solid volume:
  - first version (80 mm troughs, 218 cm³): 120 g, 2 h 58 min in PLA Basic
  - 115 mm troughs (292 cm³): 174 g in PLA Silk (slower: 7 h 43 min)
  - now (90 mm troughs, 238 cm³): ~130 g in PLA Basic, not sliced yet;
    tray 143 x 120 x 69 mm (W x D x H) on the desk

## Status

- [x] Printed (first version, PLA, 80 mm troughs for ~40): a roll of 50
      did **not** fit; troughs now 90 mm (a roll fits in 90), not printed yet
- [ ] A roll of 50 fits in every trough of the 90 mm print; coins measured (`thick` in `cadlib/coins.py`)
- [ ] Coins slide down to the stop on their own, down to the last one
      (else: raise `ANGLE`, or measure `MU`)
- [ ] Front coin comes out easily through the notch
- [ ] Doesn't slide on the desk when coins are taken (else: TPU feet under the ribs)
