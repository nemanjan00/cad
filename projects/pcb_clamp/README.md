# PCB clamp

<img src="render.svg" width="60%" alt="Rail on hex feet, two jaws holding a board by its edges, rubber band round the jaws"> <img src="render_jaw.svg" width="30%" alt="Jaw: ledge and 45° lip on top, dovetail channel underneath, band groove round the back and sides">

A PCB holder for the [hex bench](../hex_bench/). A rail with a dovetail head
(like a small Picatinny rail) stands on hex feet. Two identical jaws slide
on it. Each jaw has its own rubber band, hooked into a slot across the
rail, so the jaws are pulled toward the rail's slots, not just toward each
other. A band round both jaws would only squeeze them together, and jaws
and board could slide along the rail as one.

**Using it:**

1. Put a band round each jaw, in the groove round its back and sides.
2. Pull each band's other end along both sides of the rail and push it
   down into a slot across the rail head. A slot is narrow at the top and
   undercut at 45° below, so the band pulls against the undercut and stays
   down. Slots are every 20 mm. Both bands in the middle slot centre the
   board on the rail; a slot further on gives more tension.
3. Pull the jaws apart, lay the board on the two ledges, let go. Each band
   pulls its jaw back toward its slot until the lips close over the board's
   edges.

<img src="render_band.svg" width="55%" alt="Board left out: each jaw's band round its back, along both sides of the rail, down into the middle slot"> <img src="render_top.svg" width="40%" alt="From above: the two bands, each round its jaw, meeting in the middle slot"> <img src="render_slot.svg" width="20%" alt="Section along the rail: both bands at the bottom of the middle slot, under its 45° undercuts">

- **Board notch:** a flat ledge under the board and a 45° undercut lip
  over its top corner. The band's pull on the lip turns into a push down,
  so the board is pressed flat on the ledges, from 0.8 to 2.4 mm thick. A
  round notch would only fit one thickness well; a hex (V) notch centres a
  range but lifts the board off its seat.
- **Band groove:** round the jaw's back and sides, 4.7 mm above the rail's
  base. Behind the jaw the band crosses over the rail head, which is kept low
  (3.6 mm) for that. In front, it runs along both sides of the rail, under
  the board, and dips into a slot. The jaws' back corners are rounded for
  the band.
- **Band slots:** across the rail head every 20 mm (one per cell): 2 mm wide
  at the top, 4 mm at the bottom (room for both bands), 45° undercuts. The
  jaws slide over them: the head carries on between slots.
- **Low:** the board's underside is 6.5 mm above the rail's base (room for
  through-hole pins and SMD parts underneath).
- **Jaws on the rail:** the jaw's channel wraps the head's 45° flanks, so
  a jaw slides but can't lift off. It slides on from a rail end.

<img src="render_section.svg" width="70%" alt="Section through the jaws: board on the ledges, under the lips">

**Draft.** Not printed. Clamping force depends on the bands: an estimate only.
Hook into a slot further on, or use a shorter band, for more.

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
- a band runs through the rail, the board, a jaw or the other band, pulls out of its slot, or its groove comes within 0.4 mm of the ledge
- the rail doesn't sit in the bench panel's sockets

## Parameters

| Constant | Default | Notes |
|----------|---------|-------|
| `RAIL_CELLS` | 7 | rail length in cells (odd) |
| `NECK`, `HEAD` | 3.5/1.5, 5/0.6 mm | head profile, half widths: 10 mm wide, 3.6 mm tall (the band crosses over it), 45° flanks |
| `JAW_L`, `JAW_W` | 14, 30 mm | jaw along and across the rail |
| `SLIDE` | 0.2 mm | per side, channel to head (uncalibrated) |
| `LEDGE_Z` | 6.5 mm | board underside above the rail's base |
| `LIP` | 3 mm | 45° lip: taller than the thickest board |
| `BAND_W`, `BAND_D` | 2.5, 1.2 mm | band groove; its height follows the head (`BAND_Z`) |
| `SLOT_PITCH`, `SLOT_TOP`, `SLOT_BOTTOM` | 20, 2, 4 mm | band slots across the rail |

## Printing

PETG HF, as modelled: rail on its feet, jaws upright. No supports: the
head's flanks, the channel and the lips are 45°.

## Status

- [x] Rail on hex feet, jaws, band groove, checks
- [ ] Print: does the band clamp hard enough? Do the jaws slide freely (`SLIDE`)?
- [ ] Maybe: an M3 thumbscrew in each jaw to lock it on the rail
