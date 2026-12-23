# PCB clamp

<img src="render.svg" width="60%" alt="Rail on hex feet, two jaws holding a board by its edges, rubber band round the jaws"> <img src="render_jaw.svg" width="30%" alt="Jaw: ledge and 45° lip on top, dovetail channel underneath, band groove round the back and sides">

A PCB holder for the [hex bench](../hex_bench/). A rail with a dovetail head
(like a small Picatinny rail) stands on hex feet. Two identical jaws slide
on it. A rubber band round both jaws pulls them together: spread them, drop
a board in, let go.

- **Board notch:** a flat ledge under the board and a 45° undercut lip
  over its top corner. The band's pull on the lip turns into a push down,
  so the board is pressed flat on the ledges, from 0.8 to 2.4 mm thick. A
  round notch would only fit one thickness well; a hex (V) notch centres a
  range but lifts the board off its seat.
- **Band groove:** round the jaw's back and sides, 3 mm above the rail's base,
  beside the rail head and under the board. The jaws' back corners are
  rounded for the band.
- **Low:** the board's underside is 6.5 mm above the rail's base (room for
  through-hole pins and SMD parts underneath).
- **Jaws on the rail:** the jaw's channel wraps the head's 45° flanks, so
  a jaw slides but can't lift off. It slides on from a rail end.

<img src="render_section.svg" width="70%" alt="Section through the jaws: board on the ledges, under the lips">

**Draft.** Not printed. Clamping force depends on the band. Roughly: a #64
band (~180 mm round) stretched round a 70 mm board (~260 mm) gives very
roughly 10-15 N on the board. That's an estimate: use a shorter band or two
bands for more.

## Build

```sh
python projects/pcb_clamp/pcb_clamp.py            # check, export, preview
python projects/pcb_clamp/pcb_clamp.py --render   # also update the images
# -> build/pcb_clamp/pcb_clamp.{step,stl}       (rail, 7 cells: 140 mm, on hex feet)
#    build/pcb_clamp/pcb_clamp_jaw.{step,stl}   (jaw, print 2)
```

The build fails if:

- a jaw doesn't fit the rail, lifts off it, or can't slide its whole length
- a 0.8 or 2.4 mm board doesn't fit between the jaws or lifts out from under the lips
- the rail doesn't sit in the bench panel's sockets

## Parameters

| Constant | Default | Notes |
|----------|---------|-------|
| `RAIL_CELLS` | 7 | rail length in cells (odd) |
| `NECK`, `HEAD` | 3.5/2, 5/1 mm | head profile, half widths: 10 mm head, 45° flanks |
| `JAW_L`, `JAW_W` | 14, 30 mm | jaw along and across the rail |
| `SLIDE` | 0.2 mm | per side, channel to head (uncalibrated) |
| `LEDGE_Z` | 6.5 mm | board underside above the rail's base |
| `LIP` | 3 mm | 45° lip: taller than the thickest board |
| `BAND_Z`, `BAND_W`, `BAND_D` | 3, 2.5, 1.2 mm | band groove |

## Printing

PETG HF, as modelled: rail on its feet, jaws upright. No supports: the
head's flanks, the channel and the lips are 45°.

## Status

- [x] Rail on hex feet, jaws, band groove, checks
- [ ] Print: does the band clamp hard enough? Do the jaws slide freely (`SLIDE`)?
- [ ] Maybe: an M3 thumbscrew in each jaw to lock it on the rail
