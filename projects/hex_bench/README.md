# Hex bench

<img src="render.svg" width="75%" alt="Panel of hex sockets with two J-Link holders, one turned 60°">

A **hardware-hacking bench in one piece**: a thin panel of hex sockets with
device holders dropped into it, like Gridfinity on a hex lattice. A holder's
hex feet sit in the sockets, which stops it sliding or turning but doesn't
lock it in. The lattice maps onto itself every 60°, so **any holder fits in 6
orientations at any cell**, whatever its size. (Octagons would give 8
directions but don't tile.) For the desk only.

<img src="render_holder.svg" width="45%" alt="J-Link holder: three walls with lips, USB slot at the back, open front"> <img src="render_bottom.svg" width="40%" alt="Holder underside: hex feet with 45° sides">

- **Panel**: 3 mm thick, sockets go through with 45° walls; holders rest on
  a 0.8 mm flat ridge on top of the webs, and their feet hang 0.4 mm clear
  of the desk.
- **Holder** (`cadlib.hexbench.DeviceHolder`): a pocket for a box-shaped
  device, walls on three sides with a lip over its top edges (45°
  underneath), the fourth side open: the device slides in under the lips
  and can't lift out. Cable slots are per device (`Device.cutouts`). The
  base covers whole cells, so it sticks out past the walls in a hex zigzag.
  That way nothing overhangs, and holders on neighbouring cells don't touch.
- **Example**: SEGGER J-Link BASE/EDU, 100 x 53 x 27 mm (datasheet size,
  not measured). JTAG ribbon out of the open end, USB through a slot in the
  far wall.

**Brainstorm stage.** Nothing is printed yet.

## Build

```sh
python projects/hex_bench/hex_bench.py            # check, export, preview
python projects/hex_bench/hex_bench.py --render   # also update the images above
# -> build/hex_bench/hex_bench.{step,stl}               (10 x 10 panel, 217 x 186 mm)
#    build/hex_bench/hex_bench_jlink.{step,stl}         (J-Link holder)
#    build/hex_bench/hex_bench_coupon.{step,stl}        (3 x 2 socket fit coupon)
#    build/hex_bench/hex_bench_plug_{10,15,20,25}.*     (1-cell plugs, 0.10-0.25 mm/side, 1-4 dots)
```

The build fails if:

- a device doesn't fit its pocket, can lift past the lips, or can't slide
  out of the open side
- holders in the layout share a cell or hang off the panel
- a holder on the panel overlaps it, doesn't rest on the ridges, or can
  slide sideways

## Parameters

`HexGrid` in `cadlib/hexbench.py`:

| Field | Default | Notes |
|-------|---------|-------|
| `pitch` | 20 mm | cell to cell = cell across flats |
| `depth` | 3 mm | panel thickness = socket depth |
| `ridge` | 0.8 mm | flat on the webs' tops, what holders rest on |
| `clearance` | 0.15 mm | per side, foot to socket; uncalibrated, print the coupon |
| `foot_lift` | 0.4 mm | feet end above the desk |
| `floor` | 2 mm | holder slab above the feet |
| `rim` | 4 mm | solid border of the panel |

`DeviceHolder`: `clearance` 0.5 per side, `wall` 2, `lip` 3, `lip_t` 1.6, `lip_gap` 0.5.
`PANEL` (10 x 10) and `JLINK` at the top of `hex_bench.py`.

## Printing

- Material: PETG HF. Everything prints as modelled: the panel and the
  holders floor-down, no supports.
- Fit: print the coupon and the four plugs first. The loosest plug that
  doesn't rattle sets `clearance`.

## Status

- [x] Panel, holder component, layout check, fit coupon
- [x] Example holder: J-Link
- [ ] Print the coupon, pick `clearance`
- [ ] Measure the J-Link (100 x 53 x 27 is SEGGER's figure)
- [ ] ChipWhisperer-Husky: countersunk M3 from below into its mount holes (needs hole positions)
- [ ] Logic analyzer, ThunderScope, PCB holder, jumper-comb stand
- [ ] Panels joining together (bigger than the bed)
