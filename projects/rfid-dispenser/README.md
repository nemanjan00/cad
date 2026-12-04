# RFID card dispenser

<img src="render.svg" width="55%" alt="Dispenser on a SKÅDIS board, bottom card half out"> <img src="render_bottom.svg" width="40%" alt="Underside with the thumb notch">

Gravity-feed (FIFO) magazine for RFID cards on a SKÅDIS board. Load cards at
the open top; the stack drops under its own weight. Push the bottom card out
forward with your thumb through the notch in the floor. It leaves under a
**gate** whose gap is taller than one card and shorter than two, so the next
card stays behind. A window in the gate shows the fill level.

## The gate

The gate is a separate plate (~12 g) that slides down grooves at the front
and stands on two feet on the floor. **The feet set the exit slot**, and its
value is engraved on the gate (`2.65`):

- printed flat, the slot edge is drawn by XY moves: accurate, and no bridge
  to sag
- the feet and the cards stand on the same floor surface, so the floor's
  printed height cancels out
- tight or loose? Print another gate, not another body. Three are exported
  by default: `SLOT` -0.2, +0, +0.2 mm, and every one is checked

Why: the first (OpenSCAD) version was hard to pull cards out of. Its slot was
sized for 0.76 mm cards (1.14 mm, under a ~54 mm bridge) while the cards are
~1.8 mm clamshells, and the slot was exactly card-width with no side
clearance. Here the card exits across the full magazine width (0.5 mm per side).

## Build

```sh
python projects/rfid-dispenser/rfid-dispenser.py            # check, export, preview
python projects/rfid-dispenser/rfid-dispenser.py --render   # also update the images above
# -> build/rfid-dispenser/rfid-dispenser.{step,stl}
#    build/rfid-dispenser/rfid-dispenser_gate_2.45 / _2.65 / _2.85.{step,stl}
#    build/rfid-dispenser/rfid-dispenser_slot_test.{step,stl}
```

The build fails (exit 1) unless all of these pass:

- **SKÅDIS mount** on a nominal and a worst-case board (see `cadlib.skadis`)
- for **every gate**:
  - **one card out:** a card of `t_max + EXIT_MIN`, anywhere across the
    magazine width, slides all the way out without touching body or gate
  - **no doubles:** two stacked `t_min` cards: the gate overlaps the upper
    one by at least `BLOCK_MIN`
  - the gate fits its grooves
- **Stack fit:** `CAPACITY` cards of `t_max`, grown by `GAP_MIN` per side,
  fit the magazine
- the card sweeps run against the slot test coupon (everything they can
  touch is in it; ~10x faster than the full body)
- **Thumb reach:** the floor notch reaches at least `THUMB_REACH_MIN` under
  the bottom card

The run prints the numbers, e.g. `gate_2.65: one 1.9 mm card clears by 0.75,
two 1.7 mm caught by 0.75`.

## Parameters

At the top of `rfid-dispenser.py`:

| Name | Default | Notes |
|------|---------|-------|
| `CARD` | `CLAMSHELL` | 86 x 54 mm, 1.7-1.9 mm: **estimate**, measure a few cards and set the range. `ISO_ID1`: 85.6 x 53.98, 0.76-0.84 mm |
| `STACK_H` | 68.4 mm | 3x the first version (30 x 0.76 mm); 36 clamshells at 1.9 mm (~40 at 1.7) |
| `SLOT` | auto (2.65 mm) | halfway between `t_max` and `2 x t_min`, in 0.05 mm steps |
| `GATE_VARIANTS` | -0.2, 0, +0.2 | extra gates to print for tuning |
| `EXIT_MIN`, `BLOCK_MIN` | 0.15, 0.2 mm | slot margins: one card free, two caught |
| `CLEARANCE` | 0.5 mm | per side around the card |
| `GATE_T`, `GROOVE`, `GATE_PLAY` | 3, 2, 0.25 mm | gate thickness, groove depth, play per side (**uncalibrated** sliding fit) |
| `LINTEL`, `WINDOW_W`, `TAB` | 6, 20, 5 mm | gate below the window, window width, pull tab above the body |
| `THUMB_W`, `THUMB_DEPTH` | 18, 28 mm | floor notch |
| `MOUNT` | `IntegratedHooks()` | 2x2 hooks. `GluedHooks()`: no supports, back wall grows to 7.5 mm for the sockets. `TClips()` won't work: the handles would sit inside the full magazine |

## Printing

- Material: PETG HF
- **Body:** upright, as exported (floor on the bed). Supports **under the
  hook tails only**: use paint-on supports or a blocker, because "on build
  plate" auto supports would also fill the thumb notch. The floor's top
  surface is what the cards slide on; ironing helps.
- **Gates:** flat as exported (the card-side face down, label up), no
  supports. Turn on elephant's foot compensation: the slot edge starts on
  the bed. Start with the middle one (`_2.65`).
- **Slot test first** (`_slot_test`): the bottom 12 mm of the body (floor,
  grooves, lips, thumb notch; ~22 g), upright, no supports. Drop each gate in and
  push real cards through: checks `GATE_PLAY` and picks the gate before the
  full print. Things the checks can't see:
  - **Does the gate stay down?** Only its weight (~12 g) and friction hold
    it. Pull cards out at an upward angle too: if the gate's edge rides up,
    the slot opens and you get doubles. Fix: less `GATE_PLAY`, or a small
    detent in one groove.
  - **Feet:** 1.5 mm wide (`GROOVE - 2 x GATE_PLAY`). Check the slicer
    preview doesn't thin or drop them.
- Approx. 77 g body + 12 g per gate; body 61 x 102 x 72 mm (W x D x H)

## Use

<img src="render_gate.svg" width="35%" alt="Gate lifted above the body, arrow showing it sliding down into the grooves"> <img src="render_section.svg" width="60%" alt="Section through the exit: bottom card sliding out under the gate, the next ones held back">

1. **Gate in:** slide it down the grooves from the top (label facing out)
   until its feet stand on the floor. Pull it out by the tab to swap it.
2. Hang the body, load cards at the top.
3. **Take a card:** thumb up through the floor notch onto the bottom card,
   push it forward. It passes under the gate (right: slice through the
   middle); the gate's lower edge catches the next card. The gap between
   the bottom card and that edge is the clearance the checks report.

## Status

- [ ] Card thickness measured (`CARD` range): several cards, and for
      `t_max` the thickest point *across* the card (clamshells bulge in the
      middle), not just the edge
- [ ] Slot test printed: gates slide, best gate picked
- [x] Printed (body)
- [x] One card at a time, no doubles, no jams; note which gate works best:
      **`_2.45`** (the tighter one)
- [x] Last few cards still drop (no follower weight needed)
