# AGENTS.md

Context and rules for AI coding agents working in this repo.

## Ground rules

- **Everything lives in the repo.** Do not use agent-side memory. If
  something is worth remembering (a preference, a decision, a printer quirk),
  add it to this file or the README and commit it.
- **Commit and push after every meaningful change** (a working feature, fix,
  refactor or doc update), without waiting to be asked. One logical change
  per commit; run the affected projects first, and never push something
  that fails. Check the public-repo rules below before every push.
- **Make decisions with the owner.** The owner is learning build123d and wants to
  understand and choose the architecture. When there are real alternatives,
  explain the trade-offs and ask; don't silently pick a layout, framework or
  convention. Record decisions in the log below.
- Headless workflow: the owner uses **Vim over SSH**. No IDE integrations
  (no VS Code extensions, no Jupyter-only workflows). Previews go through an
  HTTP server.
- Reproducible: everything runs from `.venv` built from `requirements.txt`,
  so it can run in CI.
- **This repo is public** and released under CC0 (public domain). Never commit:
  - secrets, tokens, or private hostnames/IPs, including in comments, CI
    config and example commands
  - third-party files whose license is incompatible with CC0 or unclear:
    vendor STEP models, KiCad library 3D models, datasheet drawings. Reference
    them by URL, or fetch them at build time, and ask the owner first.
  - anything the owner hasn't explicitly marked as fine to publish (photos,
    device serials, client or work-related designs)
  - personal details: who a project is for, people in the owner's life,
    their plans or schedules (keep READMEs, notes and commit messages about
    the design)

## Owner profile

- Hacker/tinkerer and DevOps engineer.
- Many prints mount on IKEA SKÅDIS pegboards; also interested in Gridfinity.
- Experienced at 3D *printing*, new to *designing*. Has used OpenSCAD; moved
  to build123d mainly for STEP support.
- Main use: cases for hardware hacking tools (owns many).
- Also learning KiCad; designs enclosures around their own PCBs.

## Manufacturing targets

### 3D printing: Bambu Lab X2D (dual nozzle)

- Materials: **PETG HF** (default), **TPU** (gaskets, bumpers, grips).
- Filament: AMS 2 Pro, plus AMS HT on the secondary nozzle.
- Planned: Y-splitter feeding the AMS HT bypass port, so TPU can run
  through the main nozzle.
- Measured (PETG HF): vertical dovetails at 0.15 mm/side are loose, 0.05
  works (case_insert floor ring v2); slot_plates T-slots at 0.05 mm work; the mini version in `mint_tin`
  (1.2 mm plates, 3 mm heads) at 0.05 needed a mallet -> 0.15.
- White marks on faces printed on the bed (seen on black), not removed by
  soap: a quick pass with a lighter clears them (owner, 2026-12-30), so
  it's scuffed or stressed plastic, not residue. Likely too much bed
  adhesion: let the bed cool before removing the print.
- TODO (owner): build volume, nozzle sizes, and calibrated tolerances
  (press-fit, sliding fit, hole shrinkage) for PETG HF and TPU. Don't guess
  these; ask, or leave them as named parameters.

### CNC milling: JLCPCB

- Deliver as STEP. Respect JLC's CNC design rules (internal corner radii,
  minimum wall thickness); check their current guidelines and don't assume them.

### Acrylic laser cutting: local shop

- Front panels. Deliver as 2D DXF/SVG on the XY plane.

## 3D scanner: Creality Pika

- The owner puts raw scans in `scans/` (gitignored). Never commit them: a
  scan of someone else's product isn't ours to release as CC0.
- Scans are meshes, so the `docs/stl-reversing.md` tooling applies, but they
  are measurements with noise: "identical" matching is for clean reference
  STLs only. Confirm fit-critical dimensions with calipers.
- Calibrated (owner, 2026-12), so trust the scale. Exports binary STL in mm.
  First scan (mint tin, 546k triangles): walls vary 0.1-0.4 mm along their
  length (noise plus real bowing); undercuts such as a rolled rim are the
  least reliable.
- `tools/stl_reverse.py info` didn't finish in 2 minutes on that mesh:
  simplify on export (50-100k triangles) or measure with numpy.

## Tooling decisions log

| Decision | Choice | Why |
|----------|--------|-----|
| License | CC0 1.0 | Most permissive possible: no conditions, no credit required. Unlike the Unlicense/WTFPL, CC0 falls back to an anything-goes license where rights can't be waived (EU) |
| CAD library | build123d | STEP import/export, real B-rep kernel (OCP); OpenSCAD lacked this |
| Python | 3.13, documented in README (no `.tool-versions`) | OCP has no 3.14 wheels |
| Dependency pinning | `requirements.in` → `uv pip compile` → `requirements.txt` | Hand-picked dependencies kept separate from the full pinned lock |
| Preview | `ocp_viewer` standalone HTTP server | One server that stays running; scripts push with `show()`; works over SSH port-forward; camera kept between updates |
| Re-run on save | `watchfiles` | Re-runs a script whenever its files change; works with any viewer |
| KiCad integration | `kicad-cli` only (system install, nothing in the venv) | `pcbnew` is tied to system Python 3.14 (OCP needs 3.13); `kicad-python` needs a running KiCad GUI, which doesn't work headless |
| Repo layout | `cadlib/` installable package (`-e .` in requirements); `projects/<name>/` with `<name>.py` and a README per project | Projects import shared code from anywhere; clean for CI/tests; each project documents its print settings and status |
| Fasteners | bd_warehouse for ISO geometry + `cadlib.fasteners` wrapper | Don't hand-maintain ISO tables; wrapper adds printer tolerances in one place (`cadlib/tolerances.py`) |
| Insert hole size | Vendor's `dc` (hole for printed parts), not `drill` | `drill` is an imperial drill bit for drilled holes and is inconsistent across vendors |
| PCB size standard | Sick of Beige (`cadlib/sob.py`) | Bus Pirate uses it; M3 corner holes match the owner's stock; one case fits every board of a size. Numbers from the CC0 suf_sob.pretty KiCad footprints (spec site blocks automated fetches) |
| DP9056 | 90 x 56 | The suf_sob.pretty footprint draws 90 x 58 (asymmetric, looks like a drawing error); name, retail listings and the golden-ratio series say 56 |
| Mint tin | `cadlib/tins.py`, Altoids size, outside from the owner's scan (kept in `scans/`), flat-sided rim instead of the rolled profile | De facto size, many uses. Simplified where a holder doesn't care; checked that every scan vertex fits inside the default pocket (tightest gap 0.13 mm of the 0.5 mm clearance) |
| Mint tin showcase | `projects/mint_tin`: tin closed and open (`base()`, `lid(angle)`), with a mini `SlotSystem` organiser as a demo | Owner wanted the tin model shown, not a fitted insert; segment sizes left to the agent (5 x 3 grid fills the tin best). Wall-layout code shared as `SlotSystem.assemble()` |
| SKÅDIS | Own module (`cadlib/skadis.py`) | No maintained build123d library exists |
| SKÅDIS hooks | Stadium-shaped front profile, round-bottomed neck | Slots have rounded ends: a flat-bottomed neck digs into them (caught by `check_mount`) and a rectangular hook won't pass straight through |
| Mount verification | `check_mount()` against `panel()` in every SKÅDIS project; script exits non-zero on failure | Fit is checked in CI, not discovered after printing |
| Mount metric | Lift window >= 1.5 mm (`MIN_LIFT_WINDOW`), plus a clean rest position | Zero overlap at one lift isn't usable: the default hook used to mount only within 0.5-0.7 mm of lift. Default `tail_drop` 6 and a round neck top give 4 mm |
| Board variants | `Board` dataclass, `NOMINAL` + `WORST`; projects check (NOMINAL, clearance 0.2) and (WORST, 0) | Real gaps on a nominal board; still fits on a bad one. WORST + clearance is too strict (slot narrower than the hook) |
| Retention | `MIN_RETENTION` 3 mm (lift before the part can come off) | A peg (no tail) or a part with nothing bearing on the board passed the old check but would fall off or be knocked off |
| Rest offset | `MAX_REST_OFFSET` 0.5 mm, on the board the part is designed for | Hooks modelled too high passed while the part hung 3 mm lower than designed; other boards legitimately shift it |
| Expected failures | `cadlib.CadlibError` base (CheckFailed, FontNotFound): one-line message + exit 1 | Tracebacks buried the cause in the watch loop |
| SKÅDIS mounts | `Mount` strategy per project (`IntegratedHooks`, `GluedHooks`, `TClips`) + `SkadisProject` base | Same part, different trade-offs (supports vs gluing vs clips); mount checks, exports and panels live once in the base |
| T-clips | Own model, matching the popular T-clip system's clip to STL resolution: rebuilt from the owner's reference clip and seat (`ref/tclip/`, gitignored). `tools/tclip_compat.py` compares shapes (fuzzy diff) and runs cadlib's clip through cadlib's seat; the reference mesh isn't run through the seat check (mesh booleans unreliable) | Use existing clips and models; publishing their files isn't ours to do |
| T-clip board thickness | Judged as squeeze (bar into board back) = thickness - design thickness + preload, within `TCLIP_SQUEEZE` (-0.05..+0.5 mm); geometry checked with a clip matched to each board | A cam clip's real sensitivity: thinner rattles, thicker won't turn; a rigid collision check can't see either |
| T-clip handle sweep | `TClips.problems()`: each sweep circle must lie inside the part's back outline | add() cuts the sweep; on a too-narrow part it silently cut the side walls |
| T-clip turn tolerance | 2 mm³ per clip (board + seat) while turning; insert and hold strict | The clip's R1 stem fillets bear on slot edges modelled perfectly sharp; at 90°: reference 1.34 mm³ on the board, cadlib 1.03 board + 0.13 seat |
| Reverse-engineering STLs | `docs/stl-reversing.md` + `cadlib/mesh.py` + `tools/stl_reverse.py` | Repeatable method from the T-clip: slice, measure, hypothesise constructions, model, compare by slices (not just volumes) |
| Pen holder mount | `TClips()`, one centred column of two | Handle sweeps (~30 mm) don't fit two columns in a 60 mm cup; no supports anywhere |
| Separate prints | `Project.extra_parts()` -> `build/<name>/<name>_<piece>.*` with counts | Glue-in hooks and clips are printed apart from the part |
| Per-print options | `Project.add_arguments()` + `from_args()` (e.g. coin_tray `--name`); the constant at the top stays the default | One tray per person without editing the script; builds stay reproducible from the defaults |
| Rest height | Found by the check, not assumed | On a board other than the one designed for, the part rests slightly higher or lower; overlap at the modelled position would be a false failure |
| Gridfinity library | Not gfthings | Pins build123d 0.10 (repo uses 0.13) and is CC-BY-NC-SA (conflicts with CC0) |
| Fonts | Noto Sans, resolved to a file by `cadlib.fonts` (hard error if missing), installed from the distro, not committed | Silent font fallback changed geometry on a reviewer's machine; OFL fonts can't go in a CC0 repo |
| CI image | `Dockerfile`: `cad` target (python:3.13-slim) and default `kicad` target (kicad/kicad + uv-installed Python 3.13) | One pinned environment for CI; Noto Sans from the distro gives identical text geometry to local builds |
| RFID dispenser exit slot | Card as a parameter with a thickness *range*; slot = midpoint of t_max and 2 t_min; checked geometrically for every gate (thickest card sweeps out anywhere across the width, two thinnest are caught) | The slot is the one dimension that makes or breaks the part |
| RFID dispenser gate | Separate gate printed flat, slides down grooves, stands on feet on the floor; feet length = slot; value engraved; SLOT -0.2/0/+0.2 exported | First version was hard to pull from: slot sized for 0.76 mm cards (owner's are ~1.8 mm clamshells), no side clearance, slot under a sagging ~54 mm bridge. Flat print = accurate XY edge, no bridge, floor height cancels out; tuning = reprint a 12 g gate, not the body |
| Bit holder fit | Crush ribs (3 on alternate flats of an oversize hex pocket); check that interference stays in range for every bit size x hole error | Insensitive to uncalibrated printer tolerances: the fit is designed to survive +-0.15 mm hole error instead of depending on a calibrated value |
| Coin tray layout | Coins on edge in troughs sloped 25° toward the user, front stop with a thumb notch (owner chose this over top-grab or bottom-dispense tubes) | The next coin is always in the same place; a top-grab tube's top coin sinks as it empties |
| Coin tray print orientation | Standing on its front face, ribs underneath instead of a solid wedge | Trough floors become vertical walls (smooth for sliding) instead of a 25° staircase; no supports or bridges |
| Coin sorter | Stacked sieve trays (holes halfway between neighbouring diameters, rings packed from the wall in), printed floor down; coin data in `cadlib/coins.py` | Sorting by diameter is exact (a coin can't pass a hole narrower than it at any angle); a rolling-ramp sorter would need tighter tolerances for 2 mm steps. Owner asked for "simple" and left the choice to the agent |
| Vendor drawing → model | `projects/case_insert/drawing_check.py`: vector sections ray-cast to the drawn inner surface, raster plan views by distance along edge normals; **one-sided** tolerances (model may sit inside the drawn cavity by a little, never outside); the PDF in gitignored `ref/`, pinned by sha256 | Reading dimensions by eye got the opening wrong twice (seal groove read as the opening; R21 guessed for R14). A fit target must never claim space the case doesn't have, so "inside" and "outside" errors are judged differently. Mutations (wrong radius, ±1 mm walls, plain chamfer) must fail it |
| Case organiser system | `slot_plates`: one plate type (T-head both ends) + one 4-slot stub at the grid points, no screws; plates join only at stubs | Owner rejected Gridfinity (inefficient for many small parts) and wants slots and drawers from interlocking plates of n x 40 mm, small prints. Stubs beat male/female plates: one plate type, nothing goes in backwards, any joint (straight, L, T, cross) |
| Organiser in the case | `case_insert`: a slotted perimeter wall on the grid's edge (T-slot per grid line) + ribs to the case wall, 8 dovetailed pieces; plate system in `cadlib/slots.py` (`SlotSystem`, defaults shared with slot_plates); walls as data (`LAYOUT`) | Owner's choice over solid fill, stubs on the ring, or odd-size edge cells: standard plates everywhere, light, pockets for thin things. Owner: walls must reach the case floor so small parts don't mix - checked (every wall stands on the flat floor from z = 0) |
| Organiser use and drawers | Case stands on its side, handle up; everything up to the lid seam (98.5 mm), the owner's flat plate in the lid closes cells and holds drawers; drawers per region (`DRAWERS`) from outlines (perimeter face, plates as strips, stubs as squares) minus 0.4 mm, open toward +y (handle side) | Owner: drawers slide horizontally with the case on its side, as tall as the case. Outlines, not the exact solids: empty T-slots would otherwise leave recesses and the drawer grows nubs |
| Multi-colour prints | `Project.colours()` -> one `<name>.3mf`, a named, coloured object per filament (build123d `Mesher`); STEP/STL stay the fused single-colour part | Bambu Studio loads the objects as parts of one object and a filament is assigned per part; separate STLs would have to be aligned by hand. First user: `door_plate` |
| Dimensioned drawings | `cadlib/drawing.py` (`Sheet`: orthographic views from `project_to_viewport` + hand-drawn dimension/angle/leader marks, plain SVG); first user `diffuser_clip` (`drawing.svg`, written with `--render`) | `render.py` gives pictures without numbers; a reverse-engineered part needs a drawing the owner can check against calipers |
| Measurements -> construction | `diffuser_clip`: raw construction values (ellipse axes, cut, side ellipse) at the top, plus `MEAS_*` caliper readings that each free one raw value; Newton fit, `None` = the raw value drives. The build prints fitted values and what calipers would read | Owner models the way the original was likely made (ellipse ring, cut, side ellipse) but measures with calipers; neither alone is convenient |
| diffuser_clip construction | Outer minus inner ellipse, cut past the centre (the arms' own curve makes the tips converge), side ellipse intersected for the top, box cut for the flat tips; replaced arc + straight arms + separate tips (in git history) | Owner's call: matches how the original was most likely modelled |
| ISTAD holder | `skadis_istad_holder`: open bin for the whole ISTAD box (owner's: 210 x 90 x 60, measured; the first print used 200 x 80 x 60 from a misread message), front lip with a 45° chamfer, bin 6 mm deeper than the box so it slides back from under the lip and lifts out; T-clips; flat-topped hex holes in the walls, solid around the seats | Owner: box must come out to be replaced but not lift when pulling bags; T-clips; honeycomb walls (back too, around the mount). Other box sizes: change `BOX` (variants if more boxes turn up) |
| Jumper comb | `cadlib/jumper_comb.py` (`JumperComb`: `part()`, `slots()` cutter, `problems()`) + `projects/jumper_comb`; ported 1:1 from the owner's OpenSCAD repo nemanjan00/jumper-comb (MIT, same author, so CC0 here is the owner's call) | Owner asked for it as both a project and a framework component; `slots()` lets any part carry comb slots |
| Gallery website | `site/`: Node generator + Vite/Tailwind bundles with qrp and qrp-shadcdn components (shadcn CLI, `@qrp` registry), three.js STL viewer; published list = the root README "Projects" table (new Tags column) | Owner's pick: static site at cad.nemanja.top on Render, qrp for anything reactive (search, tag filters and viewed piece live in the URL via `query()`); project pages show the README, the renders, a 3D view per piece and STL/STEP/3MF downloads |
| Hex bench | `cadlib/hexbench.py` (`HexGrid` panel + feet, `DeviceHolder`, `Layout`) + `projects/hex_bench`: hex lattice, 20 mm pitch, 1.6 mm skin + 3 mm 45° sockets; optional U-clip around the web at mid-side (web thinned to a 1.2 mm bridge, windows either side, bar in a recess under it, prongs up into a hole in the holder above the web, outward half-arrow barbs on a 30° ledge, 1.5% strain; none on edge webs; tabs 3.5 mm so the top ones stop short of a clip); holders rest on 0.8 mm ridges; holder base = its own outline, edge feet cut off flush (whole cell only when smaller than a cell); layout checked by outlines (0.5 mm gap); panels clip together: edge along the outer cells, dovetail tabs in the skin (+x/+y tabs, -x/-y slots), rows even; desk only | Owner: hex over octagon (octagons don't tile; 6 orientations is fine); no hexes sticking out past the device; panels must clip together; U-clip is the owner's design: a U with half arrows on the outside, wrapping a thinned hex edge and clipping into a hole above (the first try, prongs into a pocket in each foot's centre, was wrong). The skin exists because through-sockets leave nothing that crosses a seam. Brainstorm stage, J-Link as the example |
| Saleae case | `projects/saleae_pro8_case`: port of the owner's `nemanjan00/saleae-case` OpenSCAD + therealdreg's fork changes (front wall open 43 mm, roof notch 45° to 9.9 mm), measured on the fork's STL in gitignored `ref/saleae/` (voxel diff, within 21 mm³); USB pocket end = ruled loft through exact hull sections (support functions; a smooth loft overshoots, a separate prism breaks booleans); M2 socket head into 1.6 mm pilots; bottom floor = hex base slab, floor logo window off | Owner: use the fork; its screw holes were too loose (V3's 2.3 mm is a clearance hole); prefers M2 socket head (hex key, cylindrical head); case must fit the hex bench |
| PCB clamp | `projects/pcb_clamp`: dovetail rail (10 x 3.6 mm head, 45° flanks; low because the band crosses over it behind each jaw) on hex feet, two identical jaws (channel wraps the head), board on a ledge under a 45° undercut lip (not a round or hex notch: presses the board flat, any thickness under the lip), a rubber band per jaw, round its groove and hooked into a dovetail slot across the rail head (every 20 mm), low under the board; board underside 10 mm up (6.4 over the head); M3 insert + screw locks one jaw; channel roof 0.5 mm gap | Owner's idea: rail + mating jaws + band for tension; a band round both jaws was wrong (jaws and board slide as one), each band anchors in the rail; owner asked for a better notch than circle/hex. External review (verified): 6.5 mm left only 2.9 over the head, both-jaws-sprung lets the board drift (lock one), roof bridge needs sag room, slot ends chamfered. Open: band sizes per board width |
| SMA cal case | `projects/sma_cal_case`: low base with 8 pockets in a ring (O S L T, males left, females right), tall cup lid; pockets sunk so all pieces end just under the lid; letters and lid title in a second colour (flush inlay, 3MF) | Owner: single letters per slot, multicolour. Pieces stand above the rim to be grabbed; equal heights keep each in its pocket |
| Screw case | `cadlib/screw_case.py` (`ScrewCase`: `base`, `lid`, `title()`, `problems()`): screw thread round the cylinder (3 mm pitch, 60°, 0.25 mm radial clearance), flat-topped diamond knurl as one polyhedron (no helical cuts), smooth proud rims | Owner: screw thread, not a bayonet; imitate the MakerWorld 4 mm bit box (1491936) they printed; asked for a reusable framework. Style, thread pitch and clearance measured from its STL, geometry our own; the STL isn't committed. Neck 8 mm (reference 4): shorter ones engaged less than a turn after the fade-outs |
| Multi-colour extra parts | `Project.extra_colours()`: like `colours()`, per separate print -> `<name>_<piece>.3mf` | First user: the SMA case's lid title |
| Multi-colour 3MF packing | `export_3mf()` in `cadlib/project.py`: one assembly on the plate, the colours as its parts (checked by importing in OrcaSlicer: one object, two parts, the second named `<file>_2`). A text on a face that prints on the bed is cut only from the 3MF's part, never from the STL | Mesher put each colour on the plate as its own object, easy to lose or move; the owner's lid title printed as rough bridges over engraved letters and wants flat text |
| Exports and CI | `.github/workflows/site.yml`: on push to main, build the `cad` (slim) Docker target, run every `projects/<name>/<name>.py --no-show`, generate the site, force-push `site/dist` as a single commit to the `site` branch; Render serves that branch with no build step. A project whose check fails is published without models and the run fails after publishing, so one broken project doesn't hold back the rest | Owner chose CI over building on Render (no apt there: no Noto Sans, so text geometry could drift) or committing exports (binaries in git history). The single-commit branch keeps old exports out of history |

## Fastener stock

- Hex socket screws, mostly **M2 and M3** (FPV drone stock):
  socket head cap (ISO 4762) and countersunk (ISO 10642).
- Hex nuts (ISO 4032) for captive nut pockets.
- Heat-set brass inserts.

## Gotchas

- bd_warehouse fasteners are build123d part objects: creating one inside
  `BuildPart` *adds it to the part* unless `mode=Mode.PRIVATE`.
  `cadlib.fasteners.screw()/nut()/insert()` default to PRIVATE for that reason.
- ISO 10642 starts at M3: there is no M2 hex countersunk in bd_warehouse. M2
  "ISO 10642" screws sold online aren't standard; measure them before
  modelling.
- `Text(font=...)` silently falls back to another installed font when the
  requested one is missing, changing geometry, exports and renders. Always
  use `Text(..., font_path=cadlib.fonts.path("Noto Sans"))`, which fails if
  the font isn't installed. Don't commit font files (OFL vs CC0).
- System fontconfig may print a flood of warnings when `Text` is used; they
  are harmless and come from the host, not the repo.
- `Plane.XY.reverse()` flips Y as well as Z. Fine for symmetric profiles;
  for anything else sketch on `Plane.XY` and extrude a negative amount.
- Booleans between a mesh solid (from STL) and curved B-rep surfaces can
  fail silently (empty result = "no difference") or return a null shape.
  Use `cadlib.mesh.cut/diff` (fuzzy retry) and verify with slices or
  `mesh.sampled_overlap()`; see docs/stl-reversing.md.
- `build123d.export_stl` meshes each face on its own: shared edges don't
  line up and slicers report open edges (2330 on a named coin tray).
  `Project.export()` writes STLs through `Mesher` (watertight) and falls
  back with a warning when Mesher refuses a non-manifold shape (currently
  `skadis_pen_holder`: 166 edges shared by more than two faces, not fixed).
- `watchfiles` runs its command through `PATH`: activate the venv first or
  `python` is the system one (no build123d).

## Working with the owner

- The owner reviews visually. When geometry is compared or changed, produce
  labelled PNGs (slice overlays: `tools/stl_reverse.py slice ... --model`,
  diff views, renders) and regenerate them on request. Owner's eye beats
  volume numbers: they spotted a stem fillet difference that a boolean diff
  reported as 0.000 mm³.
- Doesn't want copy-paste between projects: shared behaviour goes into
  `cadlib` (`Project`, `SkadisProject`, mounts).
- Likes options as variants (mount strategies) rather than one hard-coded
  choice.
- When reverse-engineering, "identical" means identical: match the
  reference's construction (docs/stl-reversing.md), not just its fit.
- External reviews of commits arrive as pasted text: verify their claims,
  fix what's right, push back with evidence where it isn't.

## Project conventions

- `projects/<name>/<name>.py` + `README.md` (what, build command,
  parameters table, print settings, status checklist).
- Parameters as UPPER_CASE constants at the top of the script.
- One `cadlib.project.Project` subclass per project; the script ends with
  `if __name__ == "__main__": <Class>.main()`. No per-project copies of
  export/render/preview code: shared behaviour goes into `Project`.
- `build()` returns the part in print orientation; intermediate geometry
  (e.g. the part in the SKÅDIS frame, the test panel) as `cached_property`.
- `check()` raises `CheckFailed` for anything that makes the design unusable.
- README images: `renders()`, regenerated with `--render` and committed;
  embedded at the top of the project README.
- Add the project to the table in the root README, with tags (comma
  separated, lower case; reuse existing ones). That row is what publishes
  it on the gallery site; the first local image in its README is the
  gallery thumbnail.
- SKÅDIS projects subclass `cadlib.skadis.SkadisProject`: set `MOUNT`,
  provide `hooks` (slot positions) and `hung` (part in the board frame,
  built with `self.MOUNT.add(self.hooks)`). The base checks mounting,
  exports separate prints (`extra_parts`), shows part and pieces as separate
  objects (`parts`), and provides `self.board`.
- JavaScript (`site/`) follows the owner's `/implement-js` skill: tabs,
  double quotes, CommonJS `require("x").name`, promises chained with
  `.then()`, a folder with `index.js` per module, jest tests in
  `__tests__/`. See `site/README.md` for where it bends (browser ESM,
  `generator/` instead of `src/`, no forever/husky).

## Where we left off (2026-12-20)

- `diffuser_clip` (2026-12-20): from a pasted description of a clear moulded clip (no scan), rebuilt as ellipse ring + cut + side ellipse (owner's spec), fitted to starting estimates (length 20, width 12.5, gap 6, bands 1.8). Side ellipse centred mid-length on the bed (owner's correction), owner: 7 mm max height, 3 mm flat tips; step height 6.6 is the agent's guess (must be >= 6.24 so the ellipse stays >= 3 at the back and tip ends). Hole narrowed to keep 0.4 walls (0.93 on 1.8, 0.63 on 1.5). Band 2.1 strains 2.41% (flagged, kept on the plate). Ask: the owner's measurements (`MEAS_*`, `TIP_CUT_SIDES`), then print the variant plate and pick a band.
- `mint_tin`: organiser printed 2026-12-15. Ring fits the tin's lip just
  right. Print photos published with the owner's OK (`photo_*.jpg`, resized,
  metadata stripped). Lid closes over it; its top ends just below the base's rim (`HEIGHT` 18). Taller would need to reach into the lid. Plates were mallet-tight in ring and stubs at 0.05 mm,
  so the mini system is now 0.15 mm (owner's pick, no test coupon). Ask
  after the reprint (ring, stubs, plates): do plates slide in and lift out
  by hand? Owner said no pull notch/hole is needed if they're free.
  `mint_tin_base`/`mint_tin_lid` aren't printable (0.3 mm walls, no hinge
  pin). Offered: a printable tin, ~1.2 mm walls and a filament-pin hinge.
- The scan `scans/mint.stl` is gitignored, so it exists only on the PC it was
  put on; the measurements are in `cadlib/tins.py`. Offered: a scan-measuring
  tool in `tools/` (numpy; the first one was a throwaway script).
- `sma_cal_case`: printed twice (2026-12-30). Round slots at 0.4 mm: males tip. Hex slots at 0.2 mm across the flats: friction fit, nuts hard to pull out. Now `NUT_CLEARANCE` 0.5 (owner suggested about 0.5 more; kept lower so they don't tip), not printed. Print photos published with the owner's OK (`photo_*.jpg`, cropped, metadata stripped). They show the female load has a nut shape under its cylinder (not modelled; rests on the base) and the female O/S threads are longer than the assumed 7 mm: measure `thread_l` before changing the females' slots. Next if they tip: `STICK_OUT` 6 (slots 2 mm deeper, same case height).
- `skadis_istad_holder` (2026-12-22): built and checked, not printed. Ask: does the box stay put under the lip and not creep back (no detent yet)?
- Projects: `fastener_test` (calibration plate), `skadis_pen_holder` (on
  T-clips), `skadis_sockerbit_bracket`, `rfid-dispenser`, `skadis_bit_holder`, `coin_tray`, `coin_sorter`.
  Printed: `rfid-dispenser` (works, see its README).
- Organiser: perimeter + plates + stubs + drawers with lids in `case_insert`,
  example LAYOUT/DRAWERS, checked. Ring v2 and the stub/plate slot test
  printed and work (2026-12-10). Next: the owner's own LAYOUT/DRAWERS, then
  print the full set (~970 cm3 solid); the lid plate is the owner's.
- `case_insert`: floor ring v1 (drawing size) printed: ~2 mm loose, and
  the dovetails loose at 0.15 mm/side. Now the case model is +2 mm in L and W
  everywhere (`CASE_GROW_*`, on top of the drawing fit) and dovetails are
  0.05 mm/side. Next: ring v2. Ask: flat with a small even gap? dovetails
  snug? Then the insert system (see "Not decided yet").
- `coin_tray`: printed 2026-12-07 in PLA, the first version (80 mm troughs,
  ~40 coins; the 120 g in the README was that one): a roll of 50 did not
  fit. Troughs now 50 x 2.10 mm (20 dinar, measured) = 105 mm, no
  margin (owner's choice), and `--name`
  engraves a name on both sides (several trays). Ask after the reprint:
  roll fits, coins slide to the stop down to the last one (else raise
  `ANGLE`), thumb notch, tray stays put on the desk; measure coin
  thicknesses (numista's look too thin). Note PLA in the README (says PETG HF).
- Owner to do: measure the RFID cards (`CARD` thickness range in
  `rfid-dispenser`); print `fastener_test` (set `INSERT_BRAND` first) and copy the
  results into `cadlib/tolerances.py`; measure the SOCKERBIT box bottom
  (`BOX_BOTTOM`, feet/ribs, rim flange); measure a SKÅDIS board's
  **thickness** (decides whether T-clips turn: WORST 5.2 mm squeezes +0.48
  against the 0.5 limit; a painted ~5.23 mm board would fail), slot width
  and the wall gap; print the pen holder and report how the clips feel.
- T-clip model matches the reference at every slice; only a tiny tick at the
  handle's bottom outer corners at z = ±2.1 remains (not chased).
- Offered, waiting for the owner's choice:
  - animations of the mount checks (viewer keyframes and/or GIF/SVG in READMEs)
  - generic "box cradle" template with a table of IKEA boxes (SOCKERBIT,
    KUGGIS, SAMLA, ...)
  - a "new project" scaffold command with templates (SKÅDIS holder, SoB
    case, box with lid, front panel)
  - CI image: built per run with the GHA layer cache (site workflow);
    publishing it to GHCR is still an option if builds get slow
  - optional 0.3-0.5 mm lead-in chamfer on `InsertHole`

## Not decided yet

- Mint tin (`cadlib/tins.py`): owner to measure (or scan open) the inside
  length, width and height (`inner_l`/`inner_w` are derived from a listing;
  height is missing).
- `case_insert` system (owner: measure the case first, then discuss):
  candidate is a hard-case layout like Unemployed Architect's "Better Than
  Gridfinity?" (https://youtu.be/YSqm821ekR4): no baseplates; a perimeter
  ring (in pieces, since the bed is too small) takes the case's taper,
  floor fillet and corners, and grid-pitch bins sit inside it with the grid
  in their own floors. Pieces go in one at a time, so only each piece has to
  pass the 300 x 225 top opening of the base (the walls taper
  inward below it). Open: grid pitch (20 / 40 / 42 mm), how bins interlock
  (bottom ribs, perimeter only, or a floor plate), the gear list. Design
  our own geometry: the video's Fusion files aren't CC0.

- Insert brand in stock: `INSERT_BRAND` in `cadlib/fasteners.py` is a
  placeholder (CNCKitchen); ask the owner.
- M2 countersunk head dimensions (no ISO data; owner to measure).
- Gridfinity: candidate is Ruudjhuu/gridfinity_build123d (MIT, GitHub only,
  unpinned build123d) as a commit-pinned git dependency. Not yet evaluated:
  installing third-party code needs the owner's approval, and the approved
  command also installed gfthings (which pins build123d 0.10 and would have
  spoiled the test), so it wasn't run. Next: install only
  gridfinity_build123d into a scratch venv. Alternative: own module from the
  Gridfinity spec.
- SKÅDIS: slot size, pitch and 5 mm thickness agree across several
  community sources (IKEA publishes no drawing), so they stand. `WORST` is
  5.0 x 14.8 x 5.2 from evidence (reference T-clips work on real boards:
  stem 5.0 across a slot, bar 14.8 along it; thickness +0.2 from one
  source). Still open: the wall gap (one source: ~20 mm) and a caliper
  reading of slot width (the seat's author used 5.2 x 15.2).
- T-clip turn tolerance (2 mm³) could be replaced by modelling ~0.5 mm
  radii on the board's slot edges in `panel()` with a strict check.
- After measuring a real board, recheck the hook neck length: on WORST
  (5.2 mm) the hook tail clears the board back by only 0.2 mm.
- Mount check speed: ~3 s per board for the pen holder (booleans per hook
  against a local board chunk). If the watch loop gets too slow: a fast mode
  (nominal board only) locally, full check in CI.
- CI workflow: renders are byte-identical between local and the Docker
  image, so CI can run `--render` and fail on `git diff --exit-code projects/`.
- Shared conventions: units (build123d default is mm), parameter style.
