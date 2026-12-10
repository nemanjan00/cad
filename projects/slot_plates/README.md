# Slot plates

<img src="render.svg" width="70%" alt="Example layout: plates joined by 4-slot stubs on a 40 mm grid">

An organiser built from **vertical plates that lock into stubs** — for small
parts (PCB antennas on edge, RF connectors, adapters) in a case. Like the
dividers of a Parkside organiser box, a plate's ends thicken and slide down
a slot; here the slots are in small **stubs** at the points of a 40 mm grid,
each a short piece of 4-slot profile like a 2020 aluminium extrusion. A
plate's ends are T-heads that slide down a T-slot from above — no screws —
so plates join straight, in an L, a T or a cross, with **one plate type and
one stub**.

<img src="render_joint.svg" width="40%" alt="A cross: one stub, four plates"> <img src="render_stub_top.svg" width="35%" alt="Top view: T-heads in the stub's T-slots">

- **Plates join only at stubs**: a wall is split into plates wherever
  another wall meets it (the example's front wall is 2 + 2 + 3 units).
- **Everything prints standing up**, as assembled: heads and slots are
  vertical prisms, so nothing overhangs. The longest piece is 5 x 40 mm.
- The example is the Panaro MAX300's floor grid, 7 x 5 cells (280 x 200 mm);
  see [case_insert](../case_insert/).

**Draft, for a first look.** Open: pitch, plate height, slots along the case
walls instead of stubs at the edge, drawers.

## Build

```sh
python projects/slot_plates/slot_plates.py            # check, export, preview
python projects/slot_plates/slot_plates.py --render   # also update the images above
# -> build/slot_plates/slot_plates.{step,stl}            (the stub)
#    build/slot_plates/slot_plates_plate_{1..5}.{step,stl} (40..200 mm plates)
```

The build fails if anything in the example layout overlaps, if a plate can
be pulled or pushed out of its slots sideways, or if it can't slide up out
of them.

## Parameters

The plate system is `cadlib/slots.py`'s `SlotSystem`; this project uses its
defaults (60 mm tall, a demo and slot-fit test). [case_insert](../case_insert/)
uses the same slot profile at the case's full depth (98.5 mm) and exports its
own plates, stubs and drawers.

| Field | Default | Notes |
|-------|---------|-------|
| `pitch` | 40 mm | grid: node to node |
| `height` | 60 mm | plates and stubs |
| `t` | 2.4 mm | plate thickness: 6 lines of a 0.4 mm nozzle |
| `head_w`, `head_d` | 5.5, 2 mm | the T-head on each plate end |
| `clearance` | 0.05 mm | per side, head and neck to slot (0.15 was loose on the case_insert ring's dovetails) |
| `lip` | 1.2 mm | the slot's lips, between the face and the head |
| `wall` | 1.2 mm | between a stub's chambers, behind a wall's; sets the stub size (14.6 mm) |

`MAX_UNITS` (5) in `slot_plates.py`: the longest plate exported.

## Printing

- Material: PETG HF
- Stand every piece up as exported, no supports.

## Status

- [x] Owner's first look at the concept
- [ ] Pitch and height decided
- [x] A stub and plates printed: work (owner, 2026-12-10; PETG HF, 0.05 mm)
- [x] Case edge: a slotted perimeter with ribs ([case_insert](../case_insert/))
- [ ] Drawers
