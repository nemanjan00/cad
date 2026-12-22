# Jumper comb

<img src="render.svg" width="60%" alt="A 6-wire jumper comb">

Holds **N jumper (Dupont) wires** side by side, parallel and 2.54 mm apart.
Each wire **snaps into a round pocket** through a narrower mouth, so it
presses in and stays put; a flared lead-in at the top edge guides it into
its slot. The wires run *through* the comb (perpendicular to its face),
keeping a ribbon of loose jumpers flat at a fixed pitch: for breadboards,
bench wiring and cable management.

<img src="render_front.svg" width="70%" alt="Front view of the 8-wire comb: pockets, snap mouths and lead-in flares">

Ported from the owner's OpenSCAD original,
[nemanjan00/jumper-comb](https://github.com/nemanjan00/jumper-comb): same
parameters and geometry (volumes within 0.04 %, OpenSCAD's facets). The
geometry is a cadlib component, `cadlib.jumper_comb.JumperComb`, so other
parts can carry comb slots too:

```python
from cadlib.jumper_comb import JumperComb

comb = JumperComb(n=4)
comb.part()                          # the comb on its own
wall -= Pos(x, y, z) * comb.slots()  # comb slots cut into any part, wires along Z
```

## Build

```sh
python projects/jumper_comb/jumper_comb.py            # check, export, preview
python projects/jumper_comb/jumper_comb.py --n 12     # main part for 12 wires
python projects/jumper_comb/jumper_comb.py --render   # also update the images above
# -> build/jumper_comb/jumper_comb.{step,stl}            (N wires, default 8)
#    build/jumper_comb/jumper_comb_n{3..6}.{step,stl}   (the bundled set)
```

The build fails if the mouth isn't narrower than the wire (nothing holds
it), if neighbouring pockets or lead-in flares merge at the pitch, or if the
flare reaches the pocket through the top wall.

## Parameters

`N` and `SIZES` at the top of `jumper_comb.py`; the rest are fields of
`JumperComb` (`cadlib/jumper_comb.py`):

| Field | Default | Notes |
|-------|---------|-------|
| `n` | 8 | wires to hold |
| `pitch` | 2.54 mm | centre to centre; 2.54 = Dupont/breadboard |
| `wire_d` | 1.6 mm | wire outer diameter incl. insulation |
| `clearance` | 0.2 mm | radial slack so wires slide, not bind |
| `mouth_ratio` | 0.72 | mouth width / `wire_d` (< 1: snap retention) |
| `lead_in` | 0.6 mm | mouth flare per side at the top edge |
| `thickness` | 6 mm | along the wire axis |
| `bottom_wall` | 2 mm | below each pocket |
| `top_wall` | 1.4 mm | above each pocket, around the mouth |
| `side_margin` | 2 mm | left/right of the outer wires |

## Printing

- Material: PETG HF
- Flat as exported, mouths in the plane, no supports.
- Fit too tight or loose? Jumper insulation varies (~1.3-1.8 mm): change
  `wire_d`, or `mouth_ratio`/`clearance`. Lower `mouth_ratio` for a firmer
  snap, toward 1.0 for easy in and out.
- The wall between pockets is thin at 2.54 mm pitch (0.54 mm with the
  defaults): about one line of a 0.4 mm nozzle.

## Status

- [x] Ported from OpenSCAD, matches the original STLs
- [ ] Printed from this repo
