# Diffuser clip

<img src="render.svg" width="60%" alt="Isometric view: oval U-shaped clip, top arched highest mid-length, lower flat tips with slotted holes">

<img src="drawing.svg" width="100%" alt="Plan and side view with the main dimensions; the ellipses, cut lines and side-ellipse centre as construction lines">

A flat U-shaped spring clip that holds a light diffuser in its channel:
squeeze the arms together, put it in, and the curved back pushes them out
against the channel. A notch on each arm's outer edge, at the step, catches
the channel's lip; the lower tips have a slotted hole for a pin or bump.

**Rebuilt from photos and estimates, not a scan.** Every `[VERIFY]` value is
a guess: measure the original and replace it.

## Construction

Modelled the way the original most likely was (orange in the drawing):

1. **Plan ring**: outer ellipse minus inner ellipse, long axis along X,
   back at x = 0. They needn't be concentric or the same shape
   (`INNER_OFFSET_X`), so the band width varies around the ring.
2. **Open the U**: cut at `CUT_X`, past the ellipse centre. The arms have
   already curved back inward there, which is what makes the tips converge
   (no separate inward angle).
3. **Extrude** by `HEIGHT_MAX`.
4. **Side profile**: an ellipse in XZ centred in the middle of the
   length, through the whole part, intersected with it. The top is an
   elliptical arc, tallest in the middle and falling toward the back and
   the tips; the bottom stays flat on the bed.
5. **Tip step**: a box from `TIP_CUT_X` (= `CUT_X - TIP_SECTION_LENGTH`)
   above `TIP_HEIGHT` leaves each tip flat. `TIP_CUT_SIDES` = `both`,
   `upper` or `lower`, in case the original has it on one tip only.
6. **Notches**: one per arm on the outer edge, at the step, full height.
7. **Hole**: oval, through, blind or none, centred in the tip's band and
   along it.

## Build

```sh
python projects/diffuser_clip/diffuser_clip.py            # check, export, preview
python projects/diffuser_clip/diffuser_clip.py --render   # also update render.svg, render_plate.svg, drawing.svg
# -> build/diffuser_clip/diffuser_clip.{step,stl}              default clip
#    build/diffuser_clip/diffuser_clip_band_{1.5,1.8,2.1}.*    stiffness variants, one each
#    build/diffuser_clip/diffuser_clip_plate.{3mf,step,stl}    the three variants on one plate
```

The build prints the fitted ellipses; the tip gap, band widths and heights
at the apex, the widest point and the cut; and a spring check for each
variant. It fails if:
- the default clip strains past `MAX_STRAIN` (it then suggests a band)
- the cut isn't past the centre or doesn't open the U
- the band (thinnest, at the cut, in the notch) or the tip height is under
  `MIN_FEATURE`
- the side ellipse is under `TIP_HEIGHT` before the step or at a cut tip's
  end
- the tips collide before `SPRING_TRAVEL`
- there's no room for the hole

## Measurements and the fit

Measure with calipers and fill in the `MEAS_*` values. Each one fits one
raw construction value (all at once, Newton's method); set it to `None`
and the raw parameter drives instead.

| Measurement | Fits | Starting value |
|-------------|------|----------------|
| `MEAS_LENGTH` (back to tip ends) | `CUT_X` | 20 |
| `MEAS_MAX_WIDTH` (outer, widest) | `OUTER_B` | 12.5 |
| `MEAS_TIP_GAP` (inner, at the cut) | `OUTER_A` | 6 |
| `MEAS_BAND_BACK` (at the apex) | `INNER_A` | 1.8 |
| `MEAS_BAND_SIDE` (at the widest point, in y) | `INNER_B` | 1.8 |
| `MEAS_HEIGHT_MAX` (in the middle of the length) | `SIDE_B` | 7 |
| `MEAS_HEIGHT_AT_STEP` (just before the step) | `SIDE_A` | 6.6 (my guess, see below) |

`INNER_OFFSET_X`, `SIDE_CX` (None = middle of the length) and `SIDE_CZ`
(0 = on the bed) are raw only. With the starting values the fit gives an
outer ellipse A 12.27 B 6.25, inner A 10.47 B 4.45 (concentric), side
ellipse A 15.01 B 7 centred at (10, 0). The raw defaults are set to
these, so both routes build the same clip.

**The step height is a guess.** With the side ellipse centred in the
middle, the back (10 mm from the centre) is lower than the step (5 mm),
and the tip ends are as high as the back. Your earlier 2.5 at the step
doesn't fit that shape: the ellipse wouldn't reach the back. With 7 max
and 3 mm flat tips, the step must be at least 6.24, or the ellipse drops
under the tips' 3 mm at their ends (and at the back). 6.6 keeps the earlier
proportion (3.3 of 3.5); the back is then 5.22. Measure it.

Other values (not fitted): `TIP_SECTION_LENGTH` 5, `TIP_HEIGHT` 3,
`NOTCH_WIDTH` x `NOTCH_DEPTH` 0.4 x 0.5, hole 1.6 x 1.0 (`HOLE_LENGTH`,
`HOLE_WIDTH`, `HOLE_DEPTH` 0.8 for blind), `HEIGHT_MAX` 10.

## Spring check

Half the clip as a curved beam clamped at the apex (by symmetry), pushed
sideways at the notch by `SPRING_TRAVEL`. Its centreline comes from the real
ring: each outer-edge point is paired with its nearest inner-edge point
(width = their distance), and the height comes from the side ellipse. Bending
is integrated along it, with the curved-beam factor on the inner fibre from
the local curvature. Peak strain and where it is are printed; E only sets
the force.

| Band | Peak strain at 1.5 mm | Where | Force per arm (PETG) | Tip end moves |
|------|----------------------|-------|----------------------|---------------|
| 1.5 | 1.83 % | apex | 5.1 N | 2.63 |
| 1.8 | 2.41 % | apex | 9.1 N | 2.65 |
| 2.1 | **3.12 %** | apex | 15.0 N | 2.67 |

The elongated ring curves tightly at the apex (curved-beam factor
1.3-1.4), and the apex is also where the clip is lowest (5.22 of 7), so that's
where it strains most. Strain depends on how the height
varies, not on the overall height: doubling every height doubled the
force and left the strain as it was. A lower back means more strain. The limit (`MAX_STRAIN`) is 2.5 %, below PETG's ~4 % yield; it was 2 % until the 7 mm tip section put the default 1.8 band at 2.41 %. 2.1 is over it. It's on the plate as the
stiff end of the test, and the build only flags it; if it whitens or takes
a set, that's the answer. The tips close by 2 x 2.65 against a 6 mm gap:
no collision.

## Printing

<img src="render_plate.svg" width="70%" alt="Three oval clips side by side, with 3, 2 and 1 dots on one arm">

- Flat as exported, no supports. Everything sits on the bed; the arc and
  the step are on top.
- Variant plate: `diffuser_clip_plate.3mf` (three objects). Band 1.5 has
  1 dot on its arm, 1.8 two, 2.1 three. Each variant sets both band
  measurements and is refitted; length, width and tip gap stay.
- PETG (or PC). The clip bends in the plane of the layers, so the bending
  runs along the perimeters, not across layer lines.

## Assumptions beyond the spec

- The back of the clip is at x = 0 (not -X): `CUT_X` is then the length,
  and the side ellipse's centre (the middle of the length) is `CUT_X / 2`.
- "Band at the widest point" is measured in y at the outer ellipse's
  centre; "band at the cut" is the cut face's width (in y).
- The notch runs from `TIP_CUT_X` toward the tip (`NOTCH_WIDTH`), its depth
  from the outer edge at its middle.
- The hole sits midway along the tip section past the notch. **It's
  narrowed where its walls would be under `MIN_FEATURE`**: 0.93 wide on the
  1.8 band, 0.63 on 1.5 (the build prints it). A 1.0 wide hole in a ~1.8 mm
  band leaves 0.37 mm walls.
- A blind hole opens on top, `HOLE_DEPTH` below the tip's top.
- The spring check loads the arm at the notch, on the centreline, and
  ignores the notch's own small cut (it's at the load point, where the
  bending moment is zero).

## Status

- [ ] Measure the original: tip gap, then the bands, the two heights; check
      `TIP_CUT_SIDES` (step on one tip or both)
- [ ] Print the variant plate; pick a band width
- [ ] Fit in the channel: goes in, notch catches, holds the diffuser
