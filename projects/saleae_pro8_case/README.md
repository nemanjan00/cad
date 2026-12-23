# Saleae Logic Pro 8 case

<img src="render.svg" width="55%" alt="Assembled case: open front, top cut back over the probe headers, six M2 socket head screws, logo window"> <img src="render_open.svg" width="40%" alt="Bottom half with the Logic Pro 8 and its USB plug in the shroud">

A two-part case for the **Saleae Logic Pro 8** that **locks the micro-USB 3.0
plug**, standing on [hex bench](../hex_bench/) feet. It's the owner's
[saleae-case](https://github.com/nemanjan00/saleae-case) (OpenSCAD), ported
to build123d. It carries the changes from therealdreg's fork,
[saleae-8-case-usb-lock](https://github.com/therealdreg/saleae-8-case-usb-lock)
(MIT):

- **No front wall** between the corner screws, so Dupont wires plug in easily.
- **The top is cut back** over the probe headers with 45° sides, so the
  channel numbers show.

The fork only publishes STLs. Its changes were measured on them
(`ref/saleae/`, gitignored: voxelised and diffed against the original), and
none of its files are used.

How it works:

- **Split.** The halves split through the USB plug's centre. The plug's
  overmold sits in a closed shroud whose end wall only lets the cable
  through, so pulling or wiggling the cable can't work the plug out. The
  rounded pocket end, the cable exit and the 0.6 mm behind the overmold grip
  the strain relief. The owner verified that on a print; re-test after
  changing `USB_*`.
- **Screws.** Six **M2 socket head screws** (ISO 4762, hex key), M2 x 12, go in
  from the top: 4 corners and 2 on the shroud. They cut their thread in
  1.6 mm pilot holes in the bottom half. The fork's 2.3 mm bottom holes (its
  V3) are a clearance hole and were too loose to hold.
- **Hex base.** The bottom half's floor is the hex base's slab. The case drops
  into the bench in 6 orientations, and U-clips fit its webs (every foot has
  holes). The floor's logo window from the original is off (`LOGO_BOTTOM`),
  since the base is under it. The roof window stays.

<img src="render_bottom.svg" width="45%" alt="Underside: hex feet with U-clip holes, cut to the case's outline">

## Port check

With the hex base left off and the floor window on, the port matches the
fork's V1 STL within 21 mm³ of 25,297 mm³, at 0.2 mm voxels. The remaining
difference is single voxel rows along the edges. The fork's front opening is
about 0.3 mm off centre; this one is centred.

Two changes from how OpenSCAD builds it:

- **Pocket end.** The original rounds the USB pocket's end with `hull()` of a
  prism and an ellipsoid swept across. Here that's a ruled loft through
  exact cross-sections of the same hull, from support functions.
- **Screws.** M2 socket head screws into 1.6 mm pilot holes, as above.

## Build

```sh
python projects/saleae_pro8_case/saleae_pro8_case.py            # check, export, preview
python projects/saleae_pro8_case/saleae_pro8_case.py --render   # also update the images
# -> build/saleae_pro8_case/saleae_pro8_case.{step,stl}       (bottom half with hex feet, as printed)
#    build/saleae_pro8_case/saleae_pro8_case_top.{step,stl}   (top half, roof on the bed)
```

The build fails if:

- the device or the plug's overmold doesn't fit
- the plug can back out of the shroud
- a corner screw comes within 0.8 mm of the pocket or 0.4 mm of the outside
- the screws are longer than the pilot holes
- the base overlaps the panel, doesn't rest on its ridges, or has no U-clip holes

## Parameters

Device and plug values are the owner's measurements, from the original.

| Constant | Value | Notes |
|----------|-------|-------|
| `DEV_W/D/H`, `DEV_R` | 54.62 x 54.62 x 12.88, R12 | device, measured |
| `DEV_CLEAR` | 0.25 mm | per side |
| `CASE_WALL/FLOOR/ROOF` | 3 / 2 / 2 mm | floor = the hex base's slab |
| `FRONT_OPEN_W`, `TOP_NOTCH_D` | 43 mm, 9.9 mm | the fork's front opening and notch |
| `SCREW_PILOT_D` | 1.6 mm | M2 thread-forming into PETG; raise it if the screws are too hard to drive |
| `SCREW_CLEAR_D` | 2.3 mm | top half |
| `USB_MOLD_*` | 15.1 x 7.54 x 21, end R4 | overmold, measured on the owner's cable |
| `USB_CLEAR`, `USB_CLEAR_LEN`, `USB_CABLE_CLEAR` | 0.3, 0.6, 0.1 mm | the grip on the cable, tuned on the prototype |
| `OPEN_FRONT` | True | False: the original front wall with the probe cut-out |

## Printing

- PETG HF, 0.2 mm layers, 3-4 perimeters, no supports.
- Bottom half: feet on the bed. Top half: exported roof down.

## Status

- [x] Ported, with the fork's changes; matches the fork's STL
- [x] Hex-bench feet and U-clip holes
- [ ] Print: do the M2 screws bite in 1.6 mm pilots, without splitting the corners?
- [ ] Does the cable grip still work (same pocket as the owner's printed original)?
