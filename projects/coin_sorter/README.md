# Coin sorter (RSD)

<img src="render.svg" width="45%" alt="Exploded stack of five sieve trays with sample coins on each"> <img src="render_top.svg" width="45%" alt="Top tray from above: 20 dinar coins resting, a 10 dinar dropping through a hole">

A stack of sieve trays for mixed Serbian dinar coins, with the largest holes
on top. Pour the coins into the top tray, put a hand on top and shake: each
tray keeps one denomination. Lift the trays off one by one and tip each
into its trough of the [coin tray](../coin_tray/).

Each tray's holes are halfway between two coin sizes. A coin can't pass a
hole narrower than its diameter at any angle (the diameter is its widest
chord), so the tray keeps that coin. The next smaller coin passes with
1 mm to spare. Right: the top tray with sample 20 dinar coins resting on
it and a 10 dinar dropping through a 27 mm hole (the thin ring around it is
the 0.5 mm gap per side).

<img src="render_section.svg" width="70%" alt="Stack as used, cut in half, sorted coins on each tray">

| Tray (top to bottom) | Keeps | Holes | Lets through |
|------|-------|-------|--------------|
| `tray_20` | 20 (28 mm) | 14 x 27 mm | 10 (26) and smaller, by 1.0 mm |
| `tray_10` | 10 (26 mm) | 16 x 25 mm | 5 (24), by 1.0 |
| `tray_5` | 5 (24 mm) | 18 x 23 mm | 2 (22), by 1.0 |
| `tray_2` | 2 (22 mm) | 21 x 21 mm | 1 (20), by 1.0 |
| `cup_1` | 1 (20 mm) | none | |

The value each tray keeps is engraved in the middle of its floor. Coin data
is shared with the coin tray (`cadlib/coins.py`).

## Build

```sh
python projects/coin_sorter/coin_sorter.py            # check, export, preview
python projects/coin_sorter/coin_sorter.py --render   # also update the images above
# -> build/coin_sorter/coin_sorter.{step,stl}            (top tray, keeps 20)
#    build/coin_sorter/coin_sorter_tray_10 / _tray_5 / _tray_2 / _cup_1.{step,stl}
```

The build fails (exit 1) unless:

- every tray's holes pass the next smaller coin by `PASS_MIN` and hold
  their own by `HOLD_MIN` (judged on the hole as printed: modelled minus
  `HOLE_EXTRA`)
- every sieve has at least 6 holes
- the stacked trays don't overlap (each floor sits in the collar below)

## Parameters

At the top of `coin_sorter.py`:

| Name | Default | Notes |
|------|---------|-------|
| `COINS` | `RSD` | one tray per coin, holes from neighbouring diameters |
| `HOLE_EXTRA` | 0.2 mm | added to every hole: printed holes come out small. **Uncalibrated**: measure a printed hole and adjust |
| `PASS_MIN`, `HOLD_MIN` | 0.8, 0.8 mm | sorting margins |
| `ID`, `DEPTH_IN` | 130, 20 mm | inside diameter, floor to wall top |
| `FLOOR`, `WALL`, `WEB_MIN` | 2, 2, 2 mm | sieve plate, wall, plastic between holes |
| `FIT` | 0.4 mm | radial play of a floor in the collar below (**uncalibrated**) |
| `COLLAR_W`, `COLLAR_H` | 1.6, 4 mm | collar the next tray sits in |

## Printing

- Material: PETG HF
- Each tray **floor down**, as exported, no supports (the collar's
  underside is a 45° chamfer).
- Turn on elephant's foot compensation: the holes start on the bed, and a
  squashed first layer makes them smaller, which is the wrong way here.
- Approx. 32-34 cm³ per sieve tray, 48 cm³ the cup (~40-60 g each in PETG at
  typical infill; check the slicer); 138 mm across, stack 114 mm tall.

## Status

- [ ] Printed
- [ ] Holes measured: 10s pass the top tray freely, 20s don't (adjust `HOLE_EXTRA`)
- [ ] Trays stack and lift off without binding (adjust `FIT`)
- [ ] A mixed handful sorts cleanly in a few seconds of shaking
