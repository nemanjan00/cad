# Hex bench

<img src="render.svg" width="90%" alt="Demo: two joined panels, the Saleae case wired through a comb stand to a target, J-Link holders at 0° and 120°">

<img src="render_top.svg" width="90%" alt="Demo from above: Saleae, comb and target at 60°, J-Links at 120° (across the seam) and 0°">

A **hardware-hacking bench in one piece**: a thin panel of hex sockets with
device holders dropped into it, like Gridfinity on a hex lattice. A holder's
hex feet sit in the sockets, which stops it sliding or turning but doesn't
lock it in. The lattice maps onto itself every 60°, so **any holder fits in 6
orientations at any cell**, whatever its size. (Octagons would give 8
directions but don't tile.) For the desk only. **Panels clip together** into
a bigger work area.

<img src="render_holder.svg" width="40%" alt="J-Link holder: three walls with lips, USB slot at the back, open front"> <img src="render_bottom.svg" width="35%" alt="Holder underside: hex feet with 45° sides, cut off at the outline"> <img src="render_stand.svg" width="20%" alt="Comb stand: an 8-wire jumper comb on a post, one cell">

<img src="render_joint.svg" width="50%" alt="One panel: zigzag edge along the outer cells, dovetail tabs on the right and top, slots on the left and bottom">

- **Panel**: 4.6 mm thick: a 1.6 mm skin, then 3 mm sockets with 45°
  walls. Holders rest on a 0.8 mm flat ridge on top of the webs, and their
  feet hang 0.4 mm above the skin.
- **Joining panels**: the edge follows the outer cells (a zigzag), so the
  next panel meets it along a web, half from each, and the grid runs on
  across the seam. Holders can stand across it. Dovetail tabs in the skin,
  on the right and top edges, drop into slots on the next panel's left and
  bottom edges (0.15 mm per side), so any panel joins any other in both
  directions. Rows must be even for panels to stack vertically.
- **Holder** (`cadlib.hexbench.DeviceHolder`): a pocket for a box-shaped
  device, walls on three sides with a lip over its top edges (45°
  underneath), the fourth side open: the device slides in under the lips
  and can't lift out. Cable slots are per device (`Device.cutouts`). The
  base is the holder's own outline. Feet at the edge are cut off flush: a
  cut-off foot still sits in its socket, and its cut face is vertical, so
  nothing overhangs. Holders may share a socket. Only a holder smaller than
  a cell gets one whole cell under it, so it stands on a full foot.
- **Comb stand** (`CombStand`): a `cadlib.jumper_comb` comb on a post, wires
  20 mm above the panel, pressed in from the top.
- **U-clip** (optional, owner's design): wraps around a web, the hex edge
  between two sockets. At the middle of each interior hex side the web is
  thinned to a 1.2 mm bridge, with a window either side through the whole
  panel. The clip is pushed up from under the panel: its bar goes into a
  recess under the bridge, and its prongs come up through the windows into
  a hole in the holder above the web (the floor and the two feet's edges).
  In section it is a U with half an arrow on the outside of each end. The
  barbs snap over a 30° ledge in the hole and pull the holder down onto the
  ridges. A firm pull takes it out; a 90° catch would make it permanent.
  The prongs flex toward the bridge, which leaves them room. Strain is 1.5%
  (checked against 2.5%). By hex symmetry every holder has a hole above
  every web it covers, at any of its 6 turns. Edge webs get no clip: the
  joints are there.

  <img src="render_clip.svg" width="60%" alt="Section across a web: U-clip under the thinned web, prongs up into the holder's hole, barbs over the ledge"> <img src="render_clip_part.svg" width="25%" alt="The U-clip">

  <img src="render_underside.svg" width="45%" alt="Coupon underside: window pairs and a bar recess at every interior web">
- **Example**: SEGGER J-Link BASE/EDU, 100 x 53 x 27 mm (datasheet size,
  not measured). JTAG ribbon out of the open end, USB through a slot in the
  far wall.
- **Demo** (renders only): two panels joined. The
  [Saleae Logic Pro 8 case](../saleae_pro8_case/), turned 60°, is wired to a
  dummy target board with 8 jumpers through a comb stand in line with its
  probe header. There are J-Links at 120° (across the seam) and 0°.
  The stand's wires run along Y here (`CombStand(along_y=True)`): 60° turns
  only reach directions 30° off a stand's X, and that's where the probe face points.

**Brainstorm stage.** Nothing is printed yet.

## Build

```sh
python projects/hex_bench/hex_bench.py            # check, export, preview
python projects/hex_bench/hex_bench.py --render   # also update the images above
# -> build/hex_bench/hex_bench.{step,stl}               (10 x 10 panel, 210 x 179 mm)
#    build/hex_bench/hex_bench_jlink.{step,stl}         (J-Link holder)
#    build/hex_bench/hex_bench_comb_8.{step,stl}        (comb stand, 8 wires)
#    build/hex_bench/hex_bench_coupon.{step,stl}        (3 x 2 socket fit coupon; print 2, tests the joint too)
#    build/hex_bench/hex_bench_plug_{10,15,20,25}.*     (1-cell plugs, 0.10-0.25 mm/side, 1-4 dots)
#    build/hex_bench/hex_bench_uclip.{step,stl}         (U-clip, printed flat; 6 for the coupon)
```

The build fails if:

- a device doesn't fit its pocket, can lift past the lips, or can't slide
  out of the open side
- holders in the layout come closer than 0.5 mm or hang off the panels
- two panels overlap when joined, or come apart when pulled (the dovetails
  don't hold)
- the demo jumpers don't pass through the combs' pockets
- a U-clip (on webs at 0°, 60°, 120°) doesn't fit the panel and a
  two-cell holder, pulls out, or lets the holder lift; it strains more than
  2.5%; or a clip near the edge hits the next panel's tab
- a holder on the panel overlaps it, doesn't rest on the ridges, or can
  slide sideways

## Parameters

`HexGrid` in `cadlib/hexbench.py`:

| Field | Default | Notes |
|-------|---------|-------|
| `pitch` | 20 mm | cell to cell = cell across flats |
| `skin` | 1.6 mm | solid layer under the sockets, carries the joints and U-clips |
| `depth` | 3 mm | socket depth |
| `ridge` | 0.8 mm | flat on the webs' tops, what holders rest on |
| `clearance` | 0.15 mm | per side, foot to socket; uncalibrated, print the coupon |
| `foot_lift` | 0.4 mm | feet end above the desk |
| `floor` | 2 mm | holder slab above the feet |
| `tab_neck`, `tab_head`, `tab_len` | 6, 9, 3.5 mm | dovetail tabs joining panels (the top ones run up a web and must stop short of its clip) |
| `joint_clearance` | 0.15 mm | per side, tab to slot and edge to edge |
| `clip_*` | | U-clip: 3 mm wide, 0.8 mm prongs, 0.3 mm barbs with a 30° catch, 0.8 mm bar, web thinned to 1.2 mm, ledge 0.2 mm above the panel's top |

`DeviceHolder`: `clearance` 0.5 per side, `wall` 2, `lip` 3, `lip_t` 1.6, `lip_gap` 0.5.
`PANEL` (10 x 10) and `JLINK` at the top of `hex_bench.py`.

## Printing

- Material: PETG HF. Everything prints as modelled: the panel and the
  holders floor-down, no supports.
- U-clips print flat (profile on the bed), PETG.
- Fit: print the coupon and the four plugs first. The loosest plug that
  doesn't rattle sets `clearance`.

## Status

- [x] Panel, holder component, layout check, fit coupon
- [x] Example holder: J-Link
- [ ] Print the coupon, pick `clearance`
- [ ] Measure the J-Link (100 x 53 x 27 is SEGGER's figure)
- [ ] ChipWhisperer-Husky: countersunk M3 from below into its mount holes (needs hole positions)
- [ ] Logic analyzer, ThunderScope, PCB holder, jumper-comb stand
- [x] Panels joining together (dovetails in the skin)
- [x] U-clip around a thinned web, into a hole in the holder (owner's design)
- [ ] Print the coupon with clips: do they snap in, hold, and come out with a pull? (`clip_catch`, `clip_barb`)
- [ ] Saleae Logic Pro 8 case (therealdreg's fork of the owner's case) on hex feet, M2 socket head screws
