# Diffuser clip

<img src="render.svg" width="60%" alt="Isometric view: U-shaped clip, tall curved back, two lower angled tips with slotted holes">

<img src="drawing.svg" width="100%" alt="Plan and side view with the main dimensions">

A flat U-shaped spring clip that holds a light diffuser in its channel:
squeeze the arms together, put it in, and the curved back pushes them out
against the channel. A notch on each arm's outer edge is a retention
shoulder that catches the channel's lip; the lower tips have a ramp on top
to slide in, and a slotted hole for a pin or bump.

**Rebuilt from a description and photo estimates, not a scan.** Every
`[VERIFY]` parameter is a guess: measure the original and replace it.

## Build

```sh
python projects/diffuser_clip/diffuser_clip.py            # check, export, preview
python projects/diffuser_clip/diffuser_clip.py --render   # also update render.svg, render_plate.svg, drawing.svg
# -> build/diffuser_clip/diffuser_clip.{step,stl}              default clip
#    build/diffuser_clip/diffuser_clip_band_{1.5,1.8,2.1}.*    stiffness variants, one each
#    build/diffuser_clip/diffuser_clip_plate.{3mf,step,stl}    the three variants on one plate
```

The build prints the resolved dimensions and a spring check for every
variant, and fails if the default clip would strain past `MAX_STRAIN` at
`SPRING_TRAVEL` (it then suggests a band width), or if a feature gets
thinner than `MIN_FEATURE`, the tips would collide before full travel, or
the hole runs into the notch, taper or ramp.

## Over-constrained estimates

The description's numbers don't fit together, so one of each set is
derived. Leave it `None` to derive it, or set it to drive the model (the
other value follows):

| Set | Drives by default | Derived (default) | Spec estimate |
|-----|-------------------|-------------------|---------------|
| length | `OVERALL_LENGTH` 20 | base section 7.75 | `BASE_SECTION_LENGTH` 12 (6.25 + 12 + 6 = 24.25 > 20) |
| width | `OVERALL_WIDTH` 12.5 | inner radius 4.45 | `BACK_INNER_RADIUS` 4.5 |
| tips | `TIP_INWARD_ANGLE` 8° | tip gap 7.30 | `TIP_GAP` 5 (would need 19°) |

Overall length and width drive because they're the easiest to measure
with calipers. For the tips the angle drives: in the photos they run almost
straight on from the arms (a 5 mm gap would need 19°, which looked wrong
next to them). Set exactly one of `TIP_INWARD_ANGLE` and `TIP_GAP`.

Measure the original in this order: tip gap, tip angle, band width, the
two heights. Those decide whether it fits and holds.

## Parameters

All at the top of `diffuser_clip.py`, in mm:

| Name | Default | Notes |
|------|---------|-------|
| `OVERALL_LENGTH`, `OVERALL_WIDTH` | 20, 12.5 | relaxed; width across the base sections (the tips stick out up to 0.4 more per side) |
| `TIP_INWARD_ANGLE`, `TIP_GAP` | 8°, None | set one, the other is derived |
| `BAND_WIDTH` | 1.8 | band at the back and base sections |
| `TIP_SECTION_LENGTH` | 6 | notch start to tip point |
| `BASE_SECTION_LENGTH`, `BACK_INNER_RADIUS` | None | see above |
| `HEIGHT_BACK`, `HEIGHT_TIP` | 3.5, 2 | step on the top side |
| `APEX_THICKENING` | 0 | extra band at the apex, fading to 0 at the arms |
| `FILLET_R` | 0.3 | sharp vertical plan corners |
| `NOTCH_SHAPE`, `NOTCH_DEPTH`, `NOTCH_WIDTH` | rect, 0.5, 0.4 | `"v"` also works, but 0.4 mm wide won't print as a V |
| `TIP_WIDTH`, `TIP_TAPER_LENGTH`, `TIP_POINT_RADIUS` | 2.2, 4.0, 0.3 | the outer edge narrows like a blade over most of the tip |
| `TIP_RAMP_ANGLE`, `TIP_RAMP_END_H` | 30°, 0.6 | ramp on the top face |
| `HOLE` | `"through"` | `"blind"` (dimple from the top, `HOLE_DEPTH` 0.8) or `"none"` |
| `HOLE_LENGTH`, `HOLE_WIDTH`, `HOLE_OFFSET` | 1.6, 1.0, 1.4 | offset: shoulder to hole centre; see below |
| `SPRING_TRAVEL`, `MAX_STRAIN`, `E_MODULUS` | 1.5, 2 %, 2000 MPa | spring check |
| `VARIANT_BANDS` | 1.5, 1.8, 2.1 | variant plate |

## Spring check

Half the clip as a beam clamped at the apex (by symmetry), pushed inward
at the shoulder by `SPRING_TRAVEL`; bending along the whole centreline
(curve, base arm, a bit of tip), peak strain at the apex's inner fibre
with the curved-beam factor. The strain depends only on the plan shape,
not on the material or the height; the force uses `E_MODULUS`.

| Band | Peak strain at 1.5 mm | Force per arm (PETG, E = 2 GPa) |
|------|----------------------|-------------------------------|
| 1.5 | 1.23 % | 2.1 N |
| 1.8 | 1.55 % | 3.9 N |
| 2.1 | 1.91 % | 6.4 N |

All under 2 %, but 2.1 is close. If a clip whitens or takes a set: a
narrower band, or a longer base section (strain falls roughly with the
cube of the arm length). The force scales with height and E.

## Printing

<img src="render_plate.svg" width="70%" alt="Three clips side by side, with 3, 2 and 1 dots on one arm">

- Flat as exported, no supports: back, base and tips all on the bed; the
  height step and the ramp are on top.
- Variant plate: `diffuser_clip_plate.3mf` (three objects). Band 1.5 has
  1 dot on its arm, 1.8 two, 2.1 three.
- PETG (or PC). Layers lie in the plane the clip bends in, so bending
  runs along the perimeters, not across layer lines.

## Assumptions beyond the spec

- Overall width is across the base sections; the tips are 2.2 wide from
  the arm's inner edge, so they stand 0.4 mm proud of the base's outer edge
  per side. That step behind the notch is the retention shoulder.
- The notch starts where the base section ends and is cut into the tip
  section's start; its depth is from the base's outer edge.
- The tip's inner edge runs straight from the arm's inner edge to the
  point; the outer edge keeps `TIP_WIDTH` (in y) and tapers to the point
  over the last `TIP_TAPER_LENGTH`. Taper length isn't in the spec.
- The hole is centred between the tip's edges at its position (taper
  included), along the tip's direction, `HOLE_OFFSET` from the shoulder
  (not the notch's start). The spec's ~2 mm and a 4-4.5 mm taper don't fit
  together: the wall beside the hole would be 0.23-0.28 mm, under the
  nozzle width. The hole moved 0.6 mm toward the notch (1.4, wall 0.42)
  and the taper is 4.0, the short end of the suggested range. The build
  measures this wall and fails under `MIN_FEATURE`. If the original's hole
  really is at 2 mm, its tip is wider or tapers later than these values. A blind dimple
  opens on top (from the bottom it would need a bridge).
- The ramp runs along the clip's long axis and leaves 0.6 mm at the point.
- The curve is a semicircle, tangent to the arms (the original's looks a
  little longer and more oval; not modelled for the test print), so it has no sharp
  vertical edges to fillet: `FILLET_R` goes on the tip's two sharp corners.
  The notch and the shoulder corners stay sharp (too small, and the
  shoulder has to catch).
- Variant plate: the overall width stays fixed, so a wider band means a
  smaller inner radius (and a slightly different tip angle).
- Spring check: load at the shoulder (the stiffest point to push from;
  pushing at the tip strains it less for the same travel).

## Status

- [ ] Measure the original (`[VERIFY]` values, especially the tip angle)
- [ ] Print the variant plate; pick a band width
- [ ] Fit in the channel: goes in, shoulder catches, holds the diffuser
