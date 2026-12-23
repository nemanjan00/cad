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
4. Lock one jaw: an M3 x 10 socket head screw in its heat-set insert presses
   on the rail head. The other jaw stays on its band. With both jaws on
   bands the board floats and can shift when you push on it with a probe or
   an iron; with one locked it can't. Loading is easier too: lock one jaw,
   pull the other back, drop the board in.

**Band choice.** The band's stretch, and so the grip, depends on the
board's width. A small board barely stretches a band that suits a wide one.
A slot further on, past the middle, stretches it more, but only for boards
over about 50 mm (on smaller ones the other jaw covers those slots). So
keep two or three band sizes. The widest board is 117 mm (140 mm rail).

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
- **Band slots:** across the rail head every 20 mm (one per cell, 7 on the
  rail): 2 mm wide at the top, 4 mm at the bottom (room for both bands),
  45° undercuts. Their ends are chamfered 1 mm where the band bends round
  them. The jaws slide over them: the head carries on between slots.
- **Lock:** an M3 heat-set insert (`M3-0.5-5.7`) down through the solid part
  of each jaw behind the lip. An M3 x 10 screw in it presses on the rail head.
- **Room underneath:** the board's underside is 10 mm above the rail's base:
  6.4 mm over the rail head (a 10 mm strip under the board's middle) and
  4.4 mm over the bands near the jaws. Clear of trimmed through-hole pins
  and most parts underneath.
- **Edge keep-out**, for a 1.6 mm board: the lip covers 1.4 mm of the top
  surface from the edge, the ledge 2.9 mm underneath. Keep parts out of
  those strips on the clamped edges.
- **Jaws on the rail:** the jaw's channel wraps the head's 45° flanks, so
  a jaw slides but can't lift off. It slides on from a rail end. The
  channel's roof is a 10.4 mm bridge; it has 0.5 mm above the head (the
  sides 0.2) so a sagging bridge doesn't bind.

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
- the lock insert comes within 0.8 mm of the band groove or the notch, or 1 mm of the channel, or the M3 x 10 screw doesn't reach the head
- a band runs through the rail, the board, a jaw or the other band, pulls out of its slot, or its groove comes within 0.4 mm of the ledge
- the rail doesn't sit in the bench panel's sockets

## Parameters

| Constant | Default | Notes |
|----------|---------|-------|
| `RAIL_CELLS` | 7 | rail length in cells (odd) |
| `NECK`, `HEAD` | 3.5/1.5, 5/0.6 mm | head profile, half widths: 10 mm wide, 3.6 mm tall (the band crosses over it), 45° flanks |
| `JAW_L`, `JAW_W` | 14, 30 mm | jaw along and across the rail |
| `SLIDE` | 0.2 mm | per side, channel to head (uncalibrated) |
| `LEDGE_Z` | 10 mm | board underside above the rail's base |
| `ROOF_GAP` | 0.5 mm | channel roof above the head (bridge sag) |
| `LOCK_INSERT`, `LOCK_SCREW_L` | M3-0.5-5.7, 10 mm | jaw lock |
| `LIP` | 3 mm | 45° lip: taller than the thickest board |
| `BAND_W`, `BAND_D` | 2.5, 1.2 mm | band groove; its height follows the head (`BAND_Z`) |
| `SLOT_PITCH`, `SLOT_TOP`, `SLOT_BOTTOM` | 20, 2, 4 mm | band slots across the rail |

## Printing

PETG HF, as modelled: rail on its feet, jaws upright. No supports: the
head's flanks, the channel's sides, the lips and the slot undercuts are
45°; the channel's roof is a short bridge. Set the insert (`M3-0.5-5.7`)
in each jaw after printing.

## Status

- [x] Rail on hex feet, jaws, band groove, checks
- [ ] Print: does the band clamp hard enough? Do the jaws slide freely (`SLIDE`)?
- [x] M3 lock in each jaw (lock one, band on the other)
