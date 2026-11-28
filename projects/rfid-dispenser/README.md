# RFID card dispenser

<img src="render.svg" width="55%" alt="Dispenser on a SKÅDIS board, bottom card half out"> <img src="render_bottom.svg" width="40%" alt="Underside with the thumb notch">

Gravity-feed (FIFO) magazine for RFID cards on a SKÅDIS board. Load cards at
the open top; the stack drops under its own weight. Push the bottom card out
forward with your thumb through the notch in the floor. The exit slot is
taller than one card and shorter than two, so the next card stays behind.
A window in the front wall shows the fill level.

Rebuild of an earlier OpenSCAD version (30 cards, slot fixed at 1.5 x card
thickness, no checks). This one holds 3x as many cards, and the exit slot is
derived from the card's thickness range and checked.

## Build

```sh
python projects/rfid-dispenser/rfid-dispenser.py            # check, export, preview
python projects/rfid-dispenser/rfid-dispenser.py --render   # also update the images above
# -> build/rfid-dispenser/rfid-dispenser.{step,stl}
```

The build fails (exit 1) unless all of these pass:

- **SKÅDIS mount** on a nominal and a worst-case board (see `cadlib.skadis`)
- **One card out:** a card of `t_max + EXIT_MIN` slides all the way out
  through the slot without touching anything
- **No doubles:** two stacked `t_min` cards hit the front wall with at least
  `BLOCK_MIN` of overlap
- **Layer grid:** `FLOOR` and `FLOOR + SLOT` are multiples of `LAYER_H`,
  so the slicer doesn't round the slot
- **Stack fit:** `CAPACITY` cards of `t_max`, grown by `GAP_MIN` per side,
  fit the magazine
- **Thumb reach:** the floor notch reaches at least `THUMB_REACH_MIN` under
  the bottom card

The run prints the numbers, e.g. `slot 1.20 mm, one card clears by 0.36,
two caught by 0.32`.

## Parameters

At the top of `rfid-dispenser.py`:

| Name | Default | Notes |
|------|---------|-------|
| `CARD` | `ISO_ID1` | 85.6 x 53.98 mm, 0.76-0.84 mm thick. `CLAMSHELL`: ~1.7-1.9 mm, **estimate**. Measure your cards and set the range |
| `CAPACITY` | 90 | cards of `t_max` (~99 at 0.76 mm); sets the height |
| `SLOT` | auto (1.2 mm) | halfway between `t_max` and `2 x t_min`, on the layer grid |
| `LAYER_H` | 0.2 mm | slicer layer height |
| `EXIT_MIN`, `BLOCK_MIN` | 0.15, 0.2 mm | slot margins: one card free, two caught |
| `CLEARANCE` | 0.5 mm | per side around the card |
| `WALL`, `FLOOR` | 2, 2 mm | |
| `LINTEL` | 4 mm | front wall between the slot and the window |
| `WINDOW_W` | 20 mm | fill-level window |
| `THUMB_W`, `THUMB_DEPTH` | 18, 28 mm | floor notch |
| `MOUNT` | `IntegratedHooks()` | 2x2 hooks. `GluedHooks()`: no supports, and the back wall grows to 7.5 mm for the sockets. `TClips()` won't work: the handles would sit inside the full magazine |

## Printing

- Material: PETG HF
- Orientation: upright, as exported (floor on the bed)
- Supports: **under the hook tails only.** Use paint-on supports or a
  support blocker: auto supports "on build plate" also fill the thumb notch
  under the slot lintel.
- The floor's top surface is the card's sliding surface; ironing it helps.
- The slot lintel is a ~55 mm bridge. If it sags, the slot gets lower and
  cards jam: check the slot with a card before loading.
- Approx. 67 g, 59 x 99 x 80 mm (W x D x H)

## Status

- [ ] Card thickness measured (`CARD` range)
- [ ] Printed
- [ ] One card at a time, no doubles, no jams
- [ ] Last few cards still drop (if not: a printed follower weight)
