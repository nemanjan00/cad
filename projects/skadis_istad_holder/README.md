# SKÅDIS ISTAD holder

<img src="render.svg" width="55%" alt="ISTAD box in the bin on a SKÅDIS board"> <img src="render_empty.svg" width="40%" alt="Empty bin: honeycomb walls, front lip, two T-clips">

<img src="render_side.svg" width="45%" alt="Side view: box under the front lip, space behind it to slide back"> <img src="render_back.svg" width="45%" alt="Back: T-clip seats in solid discs, honeycomb around them">

Open-top bin that holds a whole box of IKEA ISTAD resealable bags
(210 x 90 x 60 mm, the box the owner uses; its 200 mm side along the board)
on SKÅDIS. Take bags out of the box while it hangs. A **lip** along the front
wall reaches 5 mm over the box's top front edge, so pulling a bag doesn't lift
the box.

**Swapping the box:** slide it back toward the board (the bin is 6 mm deeper
than the box, behind the lip), lift it out, drop the new one in at the back
and push it forward under the lip. The back wall is lower (45 mm) and the
side walls slope up to the front, so the box's back is easy to grab.

**Mounting:** two **T-clips** (compatible with the SKÅDIS T-clip system), in
the outer slots of a 4-slot row (120 mm apart). With the box out, put a clip in
each seat, push the bin flat against the board and turn each clip
**clockwise** 90°. The box's back stays 1 mm clear of the clip handles.

**Honeycomb:** flat-topped hex holes (10 mm across flats, 2.4 mm webs) in
all four walls, with a 4 mm solid frame along every edge and around the clip
seats. The floor is solid.

## Build

```sh
python projects/skadis_istad_holder/skadis_istad_holder.py            # check, export, preview
python projects/skadis_istad_holder/skadis_istad_holder.py --render   # also update the images above
# -> build/skadis_istad_holder/skadis_istad_holder.{step,stl}, skadis_istad_holder_tclip.{step,stl}
```

The build fails (exit 1) unless all of these pass:

- **SKÅDIS mount:** clips insert, turn and hold on a nominal and a worst-case
  board; each handle sweep stays inside the back wall (see `cadlib.skadis`)
- **Box fits** pushed forward under the lip, and **can't lift** there
  (lifting it 1.5 mm hits the lip)
- **Swap path:** the box slides back along the floor, then lifts straight out
  past the lip

## Parameters

At the top of `skadis_istad_holder.py`:

| Name | Default | Notes |
|------|---------|-------|
| `BOX` | 210 x 90 x 60 mm | along the board, depth, height (owner's box). Another box size = change this |
| `CLEARANCE` | 1 mm | per side around the box |
| `WALL`, `FLOOR` | 2.4 mm | |
| `BACK_H` | 45 mm | back wall; side walls slope up from it to the front |
| `LIP` | 6 mm | in from the front wall (5 mm over the box) |
| `LIP_T`, `LIP_GAP` | 2, 1 mm | lip thickness above the chamfer; gap over the box top |
| `HEX_AF`, `HEX_WEB`, `HEX_MARGIN` | 10, 2.4, 4 mm | honeycomb; `HEX_AF = 0` gives solid walls |
| `MOUNT` | `TClips()` | 2 clips at `CLIP_Y` (half the back wall) |

Outside: 216.8 x 110.3 x 70.4 mm, about 126 cm³.

## Printing

- Material: PETG HF
- Bin: upright, as exported (floor on the bed). No supports: hex holes are
  flat-topped (5.8 mm bridges, sides at 60°), the lip's underside is a 45°
  chamfer. Check the seat discs' undersides in the slicer.
- Clips: **2x** `skadis_istad_holder_tclip`, flat as exported, no supports.
- The STL is exported with open edges (Mesher refuses the T-clip seats, same
  as `skadis_pen_holder`); slice the STEP if the slicer complains.

## Status

- [ ] Printed (bin + 2 clips)
- [ ] Box goes in at the back and slides under the lip; doesn't lift when pulling bags
- [ ] Box doesn't creep back while in use (it can slide 6 mm back; if it does, add a detent)
- [ ] Clips lock on the owner's board
