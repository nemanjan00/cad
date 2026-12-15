# Reverse-engineering an STL into build123d

How the SKÅDIS T-clip (`cadlib.skadis.tclip`) was rebuilt from a reference
STL, as a repeatable method. Tools: `cadlib/mesh.py` and
`tools/stl_reverse.py`.

The goal is **your own parametric model** that matches the reference, not a
converted mesh: measure the interface, model it yourself, keep the reference
out of git.

## 0. Setup and licensing

- Put reference files in `ref/<name>/`, own 3D scans in `scans/` (both gitignored). The repo is CC0; other
  people's models usually aren't, so they never get committed. Only
  dimensions you measured and geometry you modelled go in.
- Binary STL only (`Mesh` refuses ASCII; convert first).

## 1. First look: `info`

```sh
python tools/stl_reverse.py info ref/foo/part.stl
```

- **Bounding box**: overall size, and the print orientation (a flat part
  lies flat: its thin axis is Z).
- **Mirror error per axis**: 0 = mirror-symmetric. Not symmetric in X or Z
  but small? Look for rotational symmetry instead (the T-clip is symmetric
  under 180° about its own axis, because of its cam corners).
- **Distinct vertex levels per axis**: few = flat faces; many = curves or
  edge roundings. Many Z levels on a flat part means the edges are treated
  (chamfers, rounds, cones).

Also compare the overall size with things it must fit: the T-clip's 28.28 mm
width turned out to be the seat diameter (20√2).

## 2. Sections: `slice`

```sh
python tools/stl_reverse.py slice ref/foo/part.stl --center --at 0 0.3 1.5 2.1 -2.1
```

Writes outline SVG/PNGs to `build/stl_reverse/<name>/`.

- Slice at the **mid-plane** and **near each face**. The mid-plane is the
  2D profile; the differences near the faces are the edge treatments.
- Slices at several heights through anything interesting (on the T-clip:
  z = 0, 0.3, 0.8, 1.5, ±2.1).
- Look at both faces: features that differ between +z and -z (the clip's
  cam corners and ramps) are easy to miss on one side.
- **Don't slice exactly on a construction boundary** (e.g. z = 0 when your
  model cuts quadrants at z = 0): you'll see artefacts and may dismiss a
  real difference as one. Use z = ±0.05 too.

## 3. Measure: `profile`

```sh
# how a handle's end x changes across the thickness z, in the section y = 4.4
python tools/stl_reverse.py profile ref/foo/part.stl --center --plane y=4.4 --line z --along x --from -2.4 --to 2.4
```

Numbers, not pictures. Then test hypotheses against them:

| You see | Test | Example (T-clip) |
|---------|------|------------------|
| a straight edge with a slope | two points give the slope; extend it to find where it starts | ramp: drop 0.6 per mm, starting at z = 1.4 |
| 45° chamfer | linear, slope 1 | handle face chamfers 0.5 x 45° |
| fillet radius R between two lines | inset at distance d from the corner: `R - sqrt(R² - (R-d)²)`; fit R to 3-4 points | stem fillets: R1.0 fits all points |
| a curved edge across the thickness of a flat part | **solid of revolution**: `x = sqrt(r² - z²)` for one r | handle ends: cylinder R14.142; tapered section: cone r = 8.09 + 0.845y |
| curve centred off-axis | revolution about a *different* axis: find the centre from the curve | bar ends: R2.4 rounding centred at x = ±5; their lead-in a 45° cone about that axis |
| a blend that varies across the thickness | a 3D fillet applied *after* other cuts | stem-to-bar R1 radius following the ramped bar face |

Flat parts made in OpenSCAD/BOSL2 or CAD are often "2D profile extruded,
intersected with solids of revolution, then edge treatments". When a feature
doesn't fit one test, check whether it's the *combination* of two (a fillet
on top of a ramp, a cone on top of a rounding).

## 4. Model it

Build the hypothesis in build123d, in the same frame as the reference
(centre it, shift so a functional datum sits at a round coordinate: the
clip's shoulder at y = 0).

Construction lessons:

- Intersect the extruded profile with revolved solids for the curved
  features (`revolve(axis=...)` of a profile sketch).
- **OCC fillets and chamfers fail on messy edges.** If a chamfer/fillet
  fails, either build it as an envelope (loft between the outline at the
  chamfer start and the face) or into the cutter (a revolved cutter whose
  profile has the rounding). Overlapping roundings (two 0.75 fillets 0.9 mm
  apart) can't be done as edge fillets at all.
- **Build curves from real arcs, not polylines.** A ramp built from 25
  segments split one junction edge into 54 pieces, and OCC couldn't fillet
  it; one arc and one line made the same fillet trivial.
- Order matters: a blend that follows a cut surface is a fillet applied
  after that cut.
- `Plane.XY.reverse()` flips Y too; sketch on `Plane.XY` and extrude a
  negative amount instead.

## 5. Compare: `diff`, and don't trust it blindly

```sh
python tools/stl_reverse.py diff ref/foo/part.stl --center --shift 0 -2.81 0 --model cadlib.skadis:tclip
```

Prints the volume only in the model / only in the reference, the largest
pieces with location and size, and writes two 3D views (red: only model,
blue: only reference).

**Booleans between a faceted mesh solid and curved surfaces can fail
silently.** On the T-clip, `reference - model` returned 0.000 mm³ in a box
where point sampling found 0.332 mm³ of real difference, and a seat check
saw "no overlap" where there was 0.36 mm³. So:

1. Use `diff` to find where to look, not as the verdict.
2. Re-slice those places (step 2) and compare numbers (step 3).
3. Cross-check suspicious zeros with `mesh.sampled_overlap()` (point
   sampling, no booleans; slow, so sample small zones).
4. A piece covering the whole part with hundreds of faces and ~0.002 mm
   average thickness is the STL's facets lying inside the true curves:
   that's the resolution limit, not a difference.

When the outlines lie on top of each other at every slice and the remaining
volume is facet skin, it's as identical as the STL can tell.

## 6. Fit parameters

For a feature you've identified but whose numbers are fuzzy (a cone's
radius and slope, corner radii), do a small grid search: build the model
with candidate values, compare in a zone around that feature only, keep the
best. Prefer round, consistent numbers when the fit is equally good (the
clip's junction radius came out R1.0, the same as its other fillets).

## 7. Check function, not just shape

The shape match is the evidence; then test what the part *does* with your
own model (not the mesh: see step 5): the T-clip goes through
`check_tclips` (push in, turn 90°, hold) in `cadlib`'s seat on `cadlib`'s
board. References may contain deliberate interference (the clip squeezes the
board by 0.28 mm): model it as a parameter, not as geometry to check rigidly.

## Checklist

- [ ] Reference in `ref/<name>/`, nothing from it committed
- [ ] `info`: size, orientation, symmetry, edge treatments?
- [ ] Slices at the mid-plane, near both faces, and through every feature
- [ ] Every feature measured and explained by a construction (table above)
- [ ] Model in the reference's frame, built from real arcs and revolutions
- [ ] Slices overlaid: lines on top of each other everywhere
- [ ] `diff` pieces explained; suspicious zeros point-sampled
- [ ] Function checked with the model
- [ ] A `tools/<name>_compat.py` that re-runs the comparison when the
      reference is present (and skips when it isn't, so CI passes without it)
